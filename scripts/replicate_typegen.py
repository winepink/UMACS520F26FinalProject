
import json
import pickle
from pathlib import Path

from analysis.run import TypeGenAnalysis
from evaluation.eval import ProblemList

ROOT = Path.home() / 'TypeCare'
RESULTS = Path('/content/vas_typecare_results')
RESULTS.mkdir(parents=True, exist_ok=True)


class SavedResultLoader(pickle.Unpickler):
    def find_class(self, module, name):
        if module == '__main__' and name in {
            'TigerAnalysis', 'TypeGenAnalysis', 'TypeT5Analysis'
        }:
            module = 'analysis.run'
        return super().find_class(module, name)


def statistics(problems):
    group = ProblemList()
    for problem in problems:
        group.add_problem(problem)

    n = len(problems)
    before = group.calc_before_top_k()
    after = group.calc_after_top_k()

    return {
        'n': n,
        'before': {
            str(k): round(100 * before[k - 1] / n, 2)
            for k in (1, 3, 5)
        },
        'after': {
            str(k): round(100 * after[k - 1] / n, 2)
            for k in (1, 3, 5)
        }
    }


def correct_rank(order, correct):
    return next(
        (rank for rank, index in enumerate(order, 1)
         if index in correct),
        None
    )


def problem_key(p):
    file = str(p.file_path).replace('\\', '/').removeprefix('./')
    marker = f'repos/{p.repo_name}/'

    if marker in file:
        file = file.split(marker, 1)[1]
    elif file.startswith(f'{p.repo_name}/'):
        file = file[len(p.repo_name) + 1:]

    return (p.repo_name, file, p.target, tuple(map(str, p.params)))


# Load the authors' released results
with open(ROOT / 'output/typegen_result.pkl', 'rb') as f:
    released = SavedResultLoader(f).load()

reference_problems = released.problem_list.get_problem_list()
reference = statistics(reference_problems)

fresh = TypeGenAnalysis()
chosen = list(fresh.problem_list.get_problem_list())

print('Loaded TypeGen examples:', len(chosen))


# Check that our evaluation uses the same examples
print('Released examples:', reference['n'])
print('Selected examples:', len(chosen))

if len(chosen) != reference['n']:
    raise ValueError(
        'Example counts differ. Check missing source files or diagnostics.'
    )

if {problem_key(p) for p in chosen} != {
    problem_key(p) for p in reference_problems
}:
    raise ValueError('The selected examples do not match the released benchmark.')

# Save the original rankings before TypeCare changes them
original_orders = {
    id(p): list(p.before_solutions) for p in chosen
}

baseline = statistics(chosen)['before']

print('Released baseline:', reference['before'])
print('Our baseline:', baseline)

if any(
    abs(baseline[str(k)] - reference['before'][str(k)]) > 0.02
    for k in (1, 3, 5)
):
    raise ValueError('Baseline accuracy differs. Check the input predictions.')

# Actually rerun TypeCare
fresh.problem_list.problem_list = chosen
print('Running TypeCare on', len(chosen), 'TypeGen examples', flush=True)

fresh.get_after_solutions()

with open(RESULTS / 'typegen_fresh_subset.pkl', 'wb') as f:
    pickle.dump(fresh, f)

completed = [p for p in chosen if p.after_solutions]

# Keep all examples in accuracy, including those with no final ranking
rerun = {
    'n': len(chosen),
    'before': baseline,
    'after': statistics(chosen)['after']
}

examples = []
for p in chosen:
    examples.append({
        'repo': p.repo_name,
        'file': p.file_path,
        'target': p.target,
        'params': list(map(str, p.params)),
        'original_rank': correct_rank(
            original_orders[id(p)], p.correct_num_list
        ),
        'new_rank': correct_rank(
            p.after_solutions, p.correct_num_list
        ),
        'has_output': bool(p.after_solutions)
    })

with open(RESULTS / 'replication_typegen.json', 'w') as f:
    json.dump({
        'reference': reference,
        'rerun': rerun,
        'selected': len(chosen),
        'completed': len(completed),
        'examples': examples
    }, f, indent=2)

print('Completed:', len(completed), '/', len(chosen))
print('No final ranking:', len(chosen) - len(completed))
print('Saved:', RESULTS / 'replication_typegen.json')

for k in (1, 3, 5):
    key = str(k)
    print(
        f"Top-{k}: {rerun['before'][key]:.2f}% "
        f"-> {rerun['after'][key]:.2f}% "
        f"(released after: {reference['after'][key]:.2f}%)"
    )