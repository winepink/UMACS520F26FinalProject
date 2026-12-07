
import json
import pickle
from pathlib import Path
from collections import Counter

from analysis.run import TypeT5Analysis
from evaluation.eval import ProblemList

ROOT = Path.home() / 'TypeCare'
RESULTS = Path('/content/vas_typecare_results')
RESULTS.mkdir(parents=True, exist_ok=True)


class SavedResultLoader(pickle.Unpickler):
    def find_class(self, module, name):
        if module == '__main__' and name in {
            'TypeT5Analysis', 'TigerAnalysis', 'TypeGenAnalysis'
        }:
            module = 'analysis.run'
        return super().find_class(module, name)


def statistics(problems):
    if not problems:
        raise ValueError('No TypeT5 examples loaded')

    group = ProblemList()
    for p in problems:
        group.add_problem(p)

    n_signatures = len(problems)

    # Function signature accuracy
    sig_before = group.calc_before_top_k()
    sig_after = group.calc_after_top_k()

    # Individual parameter and return-type accuracy
    single = group.return_arg_ret_top_k()['Exact']['Total']
    n_annotations = sum(len(p.expects) for p in problems)

    return {
        'signatures': {
            'n': n_signatures,
            'before': {
                str(k): round(100 * sig_before[k-1] / n_signatures, 2)
                for k in (1, 3, 5)
            },
            'after': {
                str(k): round(100 * sig_after[k-1] / n_signatures, 2)
                for k in (1, 3, 5)
            },
        },
        'single_variable': {
            'n': n_annotations,
            'before': {
                str(k): round(100 * single[0][k-1] / n_annotations, 2)
                for k in (1, 3, 5)
            },
            'after': {
                str(k): round(100 * single[2][k-1] / n_annotations, 2)
                for k in (1, 3, 5)
            },
        },
    }


# Normalize paths before comparing example identities
def problem_key(p):
    repo = str(p.repo_name)
    file = str(p.file_path).replace('\\', '/').removeprefix('./')

    marker = f'/{repo}/'

    if marker in file:
        file = file.split(marker, 1)[1]
    elif file.startswith(f'{repo}/'):
        file = file[len(repo) + 1:]

    # Resolve the src/ fallback used by TypeT5Analysis
    project = ROOT / 'BetterTypes4Py/repos/test' / repo

    if not (project / file).is_file():
        if (project / 'src' / file).is_file():
            file = 'src/' + file

    return (
        repo,
        file,
        str(p.target),
        tuple(map(str, p.params))
    )


def correct_rank(order, correct):
    correct = set(correct)
    return next(
        (rank for rank, idx in enumerate(order, 1)
         if idx in correct),
        None
    )


# Load authors' released results
with open(ROOT / 'output/typet5_result.pkl', 'rb') as f:
    released = SavedResultLoader(f).load()

reference_problems = released.problem_list.get_problem_list()
reference = statistics(reference_problems)


# Load fresh TypeT5 predictions
fresh = TypeT5Analysis()

# Keep all examples, including those without final rankings
chosen = list(fresh.problem_list.get_problem_list())

print('Released signatures:', len(reference_problems))
print('Loaded signatures:', len(chosen))
print('Released annotations:', reference['single_variable']['n'])
print('Loaded annotations:', sum(len(p.expects) for p in chosen))


# Validate benchmark identities
fresh_keys = Counter(map(problem_key, chosen))
released_keys = Counter(map(problem_key, reference_problems))

missing = released_keys - fresh_keys
extra = fresh_keys - released_keys

print('Missing examples:', sum(missing.values()))
print('Extra examples:', sum(extra.values()))

if missing or extra:
    print('\nSample missing examples:')
    for key, count in list(missing.items())[:5]:
        print(key, 'Count:', count)

    print('\nSample extra examples:')
    for key, count in list(extra.items())[:5]:
        print(key, 'Count:', count)

    raise ValueError('TypeT5 example identity mismatch')

print('Benchmark examples matched successfully.')


# Capture original ranks before TypeCare mutates predictions
original_ranks = {
    id(p): correct_rank(
        p.before_solutions,
        p.correct_num_list
    )
    for p in chosen
}

baseline = statistics(chosen)


# Validate baseline accuracy
for metric in ('single_variable', 'signatures'):
    print(f'\n{metric}:')
    print('Released baseline:', reference[metric]['before'])
    print('Loaded baseline:', baseline[metric]['before'])

    if baseline[metric]['n'] != reference[metric]['n']:
        raise ValueError(f'TypeT5 {metric} example count mismatch')

    for k in (1, 3, 5):
        key = str(k)
        diff = (
            baseline[metric]['before'][key]
            - reference[metric]['before'][key]
        )

        print(f'Top-{k} baseline difference: {diff:+.2f} pp')

        if abs(diff) > 0.02:
            print(
                f'WARNING: Top-{k} baseline differs '
                'from released results.'
            )

print('\nBenchmark identities and counts verified.')
print('Proceeding with our actual loaded baseline.')


# Actually rerun TypeCare
print(
    '\nBaseline verified. Running original TypeT5Analysis.get_after_solutions()',
    flush=True
)

fresh.get_after_solutions()


# Save fresh output
with open(RESULTS / 'typet5_fresh.pkl', 'wb') as f:
    pickle.dump(fresh, f)


# Evaluate all examples, not just completed ones
rerun = statistics(chosen)

# Preserve the original baseline
for metric in ('single_variable', 'signatures'):
    rerun[metric]['before'] = baseline[metric]['before']


# Record individual signature rank changes
examples = [{
    'repo': p.repo_name,
    'file': p.file_path,
    'target': p.target,
    'params': list(map(str, p.params)),
    'original_rank_signature': original_ranks[id(p)],
    'new_rank_signature': correct_rank(
        p.after_solutions,
        p.correct_num_list
    ),
    'has_output': bool(p.after_solutions),
} for p in chosen]


result = {
    'reference': reference,
    'rerun': rerun,
    'selected': len(chosen),
    'completed': sum(bool(p.after_solutions) for p in chosen),
    'examples': examples,
}

with open(RESULTS / 'replication_typet5.json', 'w') as f:
    json.dump(result, f, indent=2)


print('\nCompleted:', result['completed'], '/', result['selected'])
print('No final ranking:', result['selected'] - result['completed'])
print('Saved:', RESULTS / 'replication_typet5.json')


for metric in ('single_variable', 'signatures'):
    print('\n' + metric + ':')

    for k in (1, 3, 5):
        key = str(k)

        print(
            f"  Top-{k}: {rerun[metric]['before'][key]:.2f}% -> "
            f"{rerun[metric]['after'][key]:.2f}% "
            f"(authors: {reference[metric]['after'][key]:.2f}%)"
        )