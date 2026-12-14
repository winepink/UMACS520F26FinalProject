"""Ranked type predictions from a new model, in TypeCare's transformed_result.json format."""
import argparse, ast, json, os, sys, time, urllib.request
from pathlib import Path
sys.path.insert(0, os.getcwd())
from pre_analysis.run import TigerPreAnalysis, ExamplePreAnalysis
from typet5.type_check import parse_type_str

BENCH = {'Tiger': (Path('ManyTypes4Py/repos'), TigerPreAnalysis), 'Example': (Path('.'), ExamplePreAnalysis)}


def post(url, body, timeout=300, content_type='application/json'):
    # Always label the body: without a Content-Type, urllib sends form encoding and
    # Flask (Type4Py's server) then hands the app an empty request body.
    req = urllib.request.Request(url, data=body, method='POST', headers={'Content-Type': content_type})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def split_target(target):
    parts = target.split('.')
    return ('global', parts[0]) if len(parts) == 1 else (parts[0], parts[1])


def removed_code(tool, e):
    bench, cls = BENCH[tool]
    path = bench / e['repo_name'] / e['file_path']
    if not path.exists():
        path = bench / e['repo_name'] / 'src' / e['file_path']
    code = path.read_text()
    annotator = cls()
    annotator.make_annotator(code, e['target'], e['params'])
    return annotator.annotate(None, is_removed=True)


# ---------- Type4Py ----------
def type4py_predict(code, e, url, probe=False):
    resp = post(f'{url}/api/predict?tc=0', code.encode(), content_type='text/plain; charset=utf-8')
    if probe:
        print(json.dumps(resp, indent=1)[:4000])
    if resp.get('error'):
        raise RuntimeError(resp['error'])
    body = resp.get('response') or {}
    cls_name, method = split_target(e['target'])
    if cls_name == 'global':
        funcs = body.get('funcs', [])
    else:
        funcs = next((c.get('funcs', []) for c in body.get('classes', []) if c.get('name') == cls_name), [])
    func = next((f for f in funcs if f.get('name') == method), None)
    if func is None:
        raise KeyError(f'{e["target"]} not in Type4Py response')
    param = e['params'][0]
    ranked = func.get('ret_type_p', []) if param == '__RET__' else func.get('params_p', {}).get(param, [])
    return [t for t, *_ in ranked]


# ---------- Ollama ----------
# The model is asked SAMPLES times for its single best annotation, each time with a
# different fixed seed. Distinct types are ranked by how many answers named them,
# so the list is as long as the model's real uncertainty (like TypeGen's), not padded.
PROMPT = """You are a Python type inference engine.

Imports in this file:
{imports}

Classes defined in this file: {classes}

Target function:
```python
{source}
```

Predict the type annotation of {slot}.
Answer with JSON of the form {{"type": "..."}} giving the single most likely annotation.
Use Python typing syntax (for example int, Optional[str], List[int], Dict[str, Any])
and only names that are builtins, from typing, or visible in this file."""

ANSWER_SCHEMA = {'type': 'object', 'required': ['type'], 'properties': {'type': {'type': 'string'}}}


def normalized(t):
    try:
        return str(parse_type_str(t).normalized())
    except Exception:
        return None


def find_target(tree, e):
    """The target's function node, searching nested scopes (decorator wrappers, inner functions).

    ast.walk goes breadth first, so top-level definitions win. When several nested
    functions share the name, prefer one that has the target parameter.
    """
    cls_name, method = split_target(e['target'])
    root = tree
    if cls_name != 'global':
        root = next((n for n in ast.walk(tree) if isinstance(n, ast.ClassDef) and n.name == cls_name), tree)
    funcs = [n for n in ast.walk(root)
             if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == method]
    param = e['params'][0]
    if param != '__RET__':
        def names(f):
            a = f.args
            return {x.arg for x in a.posonlyargs + a.args + a.kwonlyargs} | {x.arg for x in (a.vararg, a.kwarg) if x}
        funcs = [f for f in funcs if param in names(f)] or funcs
    if not funcs:
        raise LookupError(f"{e['target']} not found in file")
    return funcs[0]


def llm_predict(code, e, url, model, probe=False, samples=10, temperature=0.8):
    """Return (types ranked by votes, {type: votes})."""
    tree = ast.parse(code)
    cls_name, method = split_target(e['target'])
    node = find_target(tree, e)
    source = ast.get_source_segment(code, node) or ast.unparse(node)
    imports = '\n'.join(ast.unparse(n) for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))) or '(none)'
    classes = ', '.join(n.name for n in tree.body if isinstance(n, ast.ClassDef)) or '(none)'
    param = e['params'][0]
    slot = f'the return value of `{method}`' if param == '__RET__' else f'the parameter `{param}` of `{method}`'
    prompt = PROMPT.format(imports=imports[:3000], classes=classes[:1000], source=source[:12000], slot=slot)
    votes, first, answers = {}, {}, []
    for seed in range(samples):
        body = {'model': model, 'prompt': prompt, 'stream': False, 'format': ANSWER_SCHEMA,
                'options': {'temperature': temperature, 'seed': seed, 'num_ctx': 8192, 'num_predict': 64}}
        text = post(f'{url}/api/generate', json.dumps(body).encode())['response']
        try:
            t = json.loads(text).get('type')
        except ValueError:
            t = None
        answers.append(t)
        norm = normalized(t) if isinstance(t, str) else None
        if norm is None:
            continue
        first.setdefault(norm, t)   # keep the first spelling seen
        votes[norm] = votes.get(norm, 0) + 1
    ranked = sorted(votes, key=lambda n: -votes[n])   # stable: ties keep first-seen order
    if probe:
        print(prompt, '\n--- sampled answers ---\n', answers)
    return [first[n] for n in ranked], {first[n]: votes[n] for n in ranked}


def clean(types, limit=10):
    seen, out = set(), []
    for t in types:
        try:
            norm = str(parse_type_str(t).normalized())
        except Exception:
            continue
        if norm not in seen:
            seen.add(norm)
            out.append(t)
        if len(out) == limit:
            break
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--backend', choices=['type4py', 'ollama'], required=True)
    ap.add_argument('--entries', required=True, help='JSON list of transformed_result entries to predict')
    ap.add_argument('--out', required=True)
    ap.add_argument('--tool', default='Tiger')
    ap.add_argument('--url', default=None)
    ap.add_argument('--model', default='qwen2.5-coder:7b')
    ap.add_argument('--samples', type=int, default=10, help='Ollama: answers sampled per target')
    ap.add_argument('--temperature', type=float, default=0.8, help='Ollama: sampling temperature')
    ap.add_argument('--probe', action='store_true', help='print the raw response for the first target and stop')
    args = ap.parse_args()
    url = args.url or ('http://localhost:5001' if args.backend == 'type4py' else 'http://localhost:11434')

    entries = json.loads(Path(args.entries).read_text())
    cache_path = Path(args.out + '.cache.jsonl')
    cache = {}
    if cache_path.exists():
        for line in cache_path.read_text().splitlines():
            rec = json.loads(line)
            cache[rec['key']] = rec
    start = time.time()
    with open(cache_path, 'a') as cache_file:
        for i, e in enumerate(entries, 1):
            key = f"{e['repo_name']}|{e['file_path']}|{e['target']}|{e['params'][0]}"
            if key in cache and not args.probe:
                continue
            rec = {'key': key, 'types': [], 'error': None}
            try:
                code = removed_code(args.tool, e)
                if args.backend == 'type4py':
                    raw = type4py_predict(code, e, url, args.probe)
                else:
                    raw, rec['votes'] = llm_predict(code, e, url, args.model, args.probe,
                                                    args.samples, args.temperature)
                rec['raw_count'] = len(raw)
                rec['types'] = clean(raw)
            except Exception as exc:
                rec['error'] = f'{type(exc).__name__}: {exc}'[:300]
            if args.probe:
                print(json.dumps(rec, indent=1))
                return
            cache[key] = rec
            cache_file.write(json.dumps(rec) + '\n')
            cache_file.flush()
            if i % 25 == 0:
                print(f'[{i}/{len(entries)}] {(time.time() - start) / 60:.1f} min', flush=True)

    out, empty, errors = [], 0, 0
    for e in entries:
        key = f"{e['repo_name']}|{e['file_path']}|{e['target']}|{e['params'][0]}"
        rec = cache[key]
        types = rec['types']
        errors += rec['error'] is not None
        if not types:            # TypeCare needs at least one candidate
            empty += 1
            types = ['Any']
        out.append({**e, 'predictions': [[t] for t in types], 'total_predictions': None})
    Path(args.out).write_text(json.dumps(out, indent=1))
    print(json.dumps({'targets': len(out), 'errors': errors, 'no_valid_prediction': empty,
                      'mean_candidates': round(sum(len(o['predictions']) for o in out) / len(out), 2)}))


if __name__ == '__main__':
    main()
