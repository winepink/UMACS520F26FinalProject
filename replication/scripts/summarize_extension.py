"""Extension tables (accuracy, paired test, difficulty) from results/extension."""
import argparse
import csv
import json
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / 'results' / 'extension'
CHECKERS = ['pyright', 'mypy', 'pyrefly']
MODES = ['rerank', 'both']


def load_results(folder):
    return {p.stem: json.loads(p.read_text()) for p in sorted(folder.glob('*.json'))}


def write_csv(path, rows):
    with open(path, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print('Wrote', path.relative_to(ROOT.parents[1]))


def accuracy_rows(results):
    rows = []
    for name, r in results.items():
        row = {'Run': name, 'n': r['n'], 'No final ranking': r['no_final_ranking']}
        for k in ('1', '3', '5'):
            row[f'Top-{k} before'] = r['before'][k]
            row[f'Top-{k} after'] = r['after'][k]
            row[f'Top-{k} gain'] = round(r['after'][k] - r['before'][k], 2)
        rows.append(row)
    return rows


def binom_two_sided(k, n):
    if n == 0:
        return 1.0
    k = min(k, n - k)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


def paired_top1(a, b):
    """Exact McNemar test on Top-1."""
    ra = {e['key']: e['new_rank'] == 1 for e in a['examples']}
    rb = {e['key']: e['new_rank'] == 1 for e in b['examples']}
    keys = ra.keys() & rb.keys()
    only_a = sum(ra[k] and not rb[k] for k in keys)
    only_b = sum(rb[k] and not ra[k] for k in keys)
    return only_a, only_b, binom_two_sided(only_a, only_a + only_b)


def difficulty(rank):
    if rank is None:
        return 'Not in top 10'
    return 'Rank 1' if rank == 1 else 'Ranks 2-3' if rank <= 3 else 'Ranks 4-5' if rank <= 5 else 'Ranks 6-10'


def difficulty_rows(results):
    rows = []
    for name, r in results.items():
        if not name.endswith('_both'):
            continue
        groups = {}
        for e in r['examples']:
            g = groups.setdefault(difficulty(e['original_rank']), [0, 0, 0, 0])
            old = e['original_rank'] or 99
            new = e['new_rank'] or 99
            g[0] += 1
            g[1] += new < old
            g[2] += new > old
            g[3] += new == 1
        for group in ['Rank 1', 'Ranks 2-3', 'Ranks 4-5', 'Ranks 6-10', 'Not in top 10']:
            if group in groups:
                n, up, down, top1 = groups[group]
                rows.append({'Model': name.removesuffix('_both'), 'Original rank': group, 'Targets': n,
                             'Improved': up, 'Worsened': down, 'Top-1 after (%)': round(100 * top1 / n, 1)})
    return rows


INVALID_RULES = {'reportUndefinedVariable', 'reportAttributeAccessIssue'}


def strip(d):
    return json.dumps({k: v for k, v in d.items() if k != 'file'}, sort_keys=True)


def signal_quality(workspaces, checker):
    data = workspaces / f'checker_{checker}' / 'data' / 'Tiger'
    counts = {'correct': [0, 0, 0], 'incorrect': [0, 0, 0]}
    failed = 0
    for info_path in data.rglob('info.json'):
        folder = info_path.parent
        info = json.loads(info_path.read_text())
        try:
            removed = {strip(d) for d in json.loads((folder / 'removed.json').read_text())['generalDiagnostics']}
        except (OSError, ValueError):
            continue
        for label, idxs in (('correct', info['correct']), ('incorrect', info['incorrect'])):
            for i in idxs:
                try:
                    diags = json.loads((folder / f'modified_{i}.json').read_text())['generalDiagnostics']
                except (OSError, ValueError):
                    failed += 1
                    continue
                new = [d for d in diags if strip(d) not in removed]
                c = counts[label]
                c[0] += 1
                c[1] += bool(new)
                c[2] += any(d['rule'] in INVALID_RULES for d in new)
    pct = lambda a, b: round(100 * a / b, 1) if b else None
    cor, inc = counts['correct'], counts['incorrect']
    row = {'Checker': checker, 'Candidates': cor[0] + inc[0], 'Failed runs': failed,
           'Correct flagged (%)': pct(cor[1], cor[0]), 'Wrong flagged (%)': pct(inc[1], inc[0]),
           'Correct flagged invalid (%)': pct(cor[2], cor[0]), 'Wrong flagged invalid (%)': pct(inc[2], inc[0])}
    row['Separation (pp)'] = round(row['Wrong flagged (%)'] - row['Correct flagged (%)'], 1)
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--workspaces', type=Path)
    args = ap.parse_args()

    rq2 = load_results(ROOT / 'rq2')
    write_csv(ROOT / 'rq2' / 'accuracy.csv', accuracy_rows(rq2))

    rows = []
    for mode in MODES:
        for checker in CHECKERS[1:]:
            base, other = rq2.get(f'pyright_{mode}'), rq2.get(f'{checker}_{mode}')
            if base and other:
                only_p, only_c, p = paired_top1(base, other)
                rows.append({'Mode': mode, 'Checker': checker, 'Top-1 only with Pyright': only_p,
                             'Top-1 only with this checker': only_c, 'p (exact McNemar)': f'{p:.3g}'})
    write_csv(ROOT / 'paired.csv', rows)
    for r in rows:
        print(f"  {r['Mode']:6} {r['Checker']:8} only Pyright {r['Top-1 only with Pyright']:3}  "
              f"only {r['Checker']} {r['Top-1 only with this checker']:3}  p = {r['p (exact McNemar)']}")

    rq1 = {**{f'tiger_{m}': rq2[f'pyright_{m}'] for m in MODES if f'pyright_{m}' in rq2},
           **load_results(ROOT / 'rq1')}
    write_csv(ROOT / 'rq1' / 'accuracy.csv', accuracy_rows(rq1))
    write_csv(ROOT / 'difficulty.csv', difficulty_rows(rq1))

    if args.workspaces:
        write_csv(ROOT / 'rq2' / 'signal_quality.csv', [signal_quality(args.workspaces, c) for c in CHECKERS])


if __name__ == '__main__':
    main()
