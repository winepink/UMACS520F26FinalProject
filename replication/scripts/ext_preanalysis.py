"""Run TypeCare's pre-analysis (checker on every candidate) one target at a time, resumably."""
import argparse, functools, json, multiprocessing, os, sys, time
from pathlib import Path
sys.path.insert(0, os.getcwd())
import pre_analysis.run as pa

BENCH = {'Tiger': Path('ManyTypes4Py/repos'), 'Example': Path('.')}


class OneTiger(pa.TigerPreAnalysis):
    entry = None
    def load_data(self):
        return [dict(self.entry)]


class OneExample(pa.ExamplePreAnalysis):
    entry = None
    def load_data(self):
        return [dict(self.entry)]


CLASSES = {'Tiger': OneTiger, 'Example': OneExample}


def key(e):
    return f"{e['repo_name']}|{e['file_path']}|{e['target']}|{e['params'][0]}"


def out_dir(tool, e):
    project = BENCH[tool] / e['repo_name']
    fp = e['file_path']
    if not (project / fp).exists():
        fp = 'src/' + fp
    if not (project / fp).exists():
        return None
    folder = str(e['repo_name'] + '_' + fp)[:-3].replace('/', '_')
    return Path('data') / tool / folder / e['target'].replace('.', '_') / e['params'][0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tool', default='Tiger')
    ap.add_argument('--subset')
    ap.add_argument('--workers', type=int, default=0)
    args = ap.parse_args()
    if args.workers:
        pa.Pool = functools.partial(multiprocessing.Pool, args.workers)

    entries = json.loads((Path('prediction') / args.tool / 'transformed_result.json').read_text())
    if args.subset:
        wanted = set(json.loads(Path(args.subset).read_text()))
        entries = [e for e in entries if key(e) in wanted]
    start, done, skipped, missing, failed = time.time(), 0, 0, 0, 0
    for i, e in enumerate(entries, 1):
        od = out_dir(args.tool, e)
        if od is None:
            missing += 1
            continue
        if (od / '.ext_done').exists():
            skipped += 1
            continue
        worker = CLASSES[args.tool]()
        worker.entry = e
        worker.run()
        if (od / 'removed.json').exists() and (od / 'removed.json').stat().st_size > 0:
            (od / '.ext_done').write_text('ok')
            done += 1
        else:
            failed += 1
        if done and done % 25 == 0:
            rate = (time.time() - start) / done
            left = len(entries) - i
            print(f'[{i}/{len(entries)}] {rate:.1f}s per target, about {rate * left / 60:.0f} min left', flush=True)
    print(json.dumps({'targets': len(entries), 'ran': done, 'already_done': skipped,
                      'missing_source': missing, 'failed': failed,
                      'minutes': round((time.time() - start) / 60, 1)}))


if __name__ == '__main__':
    main()
