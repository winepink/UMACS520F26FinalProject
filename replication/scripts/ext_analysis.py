"""Run TypeCare's reranking on the workspace's pre-analysis results and save per-target ranks."""
import argparse, functools, json, multiprocessing, os, sys, time
from pathlib import Path
sys.path.insert(0, os.getcwd())
import run.rerank as rr
from analysis.run import TigerAnalysis, ExampleAnalysis

SWITCHES = {
    'ReRank': {'STATIC_ANALYSIS': True, 'CONTEXT_SCORE': True, 'CONTEXT_CANDIDATE': False},
    'Augment': {'STATIC_ANALYSIS': False, 'CONTEXT_SCORE': False, 'CONTEXT_CANDIDATE': True},
    'Both': {'STATIC_ANALYSIS': True, 'CONTEXT_SCORE': True, 'CONTEXT_CANDIDATE': True},
}
CLASSES = {'Tiger': TigerAnalysis, 'Example': ExampleAnalysis}
BENCH = {'Tiger': Path('ManyTypes4Py/repos'), 'Example': Path('.')}


def checker_ok(tool, p):
    """True if the checker produced a result for the target's annotation-removed code."""
    project = BENCH[tool] / p.repo_name
    fp = p.file_path if (project / p.file_path).exists() else 'src/' + p.file_path
    folder = str(p.repo_name + '_' + fp)[:-3].replace('/', '_')
    removed = Path('data') / tool / folder / p.target.replace('.', '_') / p.params[0] / 'removed.json'
    return removed.exists() and removed.stat().st_size > 0


def rank(order, correct):
    return next((r for r, idx in enumerate(order, 1) if idx in correct), None)


def topk(ranks, n):
    return {str(k): round(100 * sum(r is not None and r <= k for r in ranks) / n, 2) for k in (1, 3, 5)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tool', default='Tiger')
    ap.add_argument('--mode', default='Both', choices=SWITCHES)
    ap.add_argument('--subset')
    ap.add_argument('--label', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--workers', type=int, default=0)
    args = ap.parse_args()

    for name, value in SWITCHES[args.mode].items():
        setattr(rr, name, value)
    rr.STATIC_CLASSIFICATION = False
    rr.ONLY_STATIC_ANALYSIS = False
    rr.USE_CACHE = False
    if args.workers:
        rr.Pool = functools.partial(multiprocessing.Pool, args.workers)

    analysis = CLASSES[args.tool]()
    problems = analysis.problem_list.get_problem_list()
    if args.subset:
        wanted = set(json.loads(Path(args.subset).read_text()))
        problems = [p for p in problems if f'{p.repo_name}|{p.file_path}|{p.target}|{p.params[0]}' in wanted]
        n = len(wanted)  # targets with no pre-analysis result count as misses
    else:
        n = len(problems)
    original = {id(p): rank(range(min(10, len(p.preds))), set(p.correct_num_list)) for p in problems}
    # Where the checker failed on the annotation-removed code, TypeCare has nothing to
    # compare against (and its loader crashes on the empty file). Leave those targets out
    # of reranking and keep the model's own order, as a real tool would.
    failed = {id(p) for p in problems if not checker_ok(args.tool, p)}
    analysis.problem_list.problem_list = [p for p in problems if id(p) not in failed]

    start = time.time()
    analysis.get_after_solutions()
    examples = []
    for p in problems:
        examples.append({
            'key': f'{p.repo_name}|{p.file_path}|{p.target}|{p.params[0]}',
            'original_rank': original[id(p)],
            'new_rank': original[id(p)] if id(p) in failed else rank(p.after_solutions, set(p.correct_num_list)),
            'has_output': id(p) in failed or bool(p.after_solutions),
            'checker_failed': id(p) in failed,
        })
    result = {
        'label': args.label, 'mode': args.mode, 'n': n, 'loaded': len(problems),
        'no_final_ranking': sum(not e['has_output'] for e in examples),
        'checker_failed': len(failed),   # kept the model's order for these
        'before': topk([e['original_rank'] for e in examples], n),
        'after': topk([e['new_rank'] for e in examples], n),
        'minutes': round((time.time() - start) / 60, 1),
        'examples': examples,
    }
    Path(args.out).write_text(json.dumps(result, indent=1))
    print(args.label, args.mode, 'n =', n, 'loaded =', len(problems), 'checker failed =', len(failed))
    for k in ('1', '3', '5'):
        print(f"  Top-{k}: {result['before'][k]}% -> {result['after'][k]}%")


if __name__ == '__main__':
    main()
