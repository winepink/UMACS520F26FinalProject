import json
import pickle
from pathlib import Path

from analysis.run import TigerAnalysis
from evaluation.eval import ProblemList

ROOT = Path.home() / 'TypeCare'
RESULTS = Path('/content/vas_typecare_results')
SUBSET_SIZE = None


class SavedResultLoader(pickle.Unpickler):
    def find_class(self, module, name):
        if module == '__main__' and name in {'TigerAnalysis', 'TypeGenAnalysis', 'TypeT5Analysis'}:
            module = 'analysis.run'
        return super().find_class(module, name)


def statistics(problems):
    group = ProblemList()
    for problem in problems:
        group.add_problem(problem)

    n = len(group.get_problem_list())
    if not n:
        raise ValueError('No examples to evaluate')

    before = group.calc_before_top_k()
    after = group.calc_after_top_k()
    return {
        'n': n,
        'before': {str(k): round(100 * before[k - 1] / n, 2) for k in (1, 3, 5)},
        'after': {str(k): round(100 * after[k - 1] / n, 2) for k in (1, 3, 5)},
    }


def correct_rank(order, correct_candidates):
    correct = set(correct_candidates)
    return next((rank for rank, index in enumerate(order, 1) if index in correct), None)


with open(ROOT / 'output' / 'tiger_result.pkl', 'rb') as f:
    released = SavedResultLoader(f).load()
reference = statistics(released.problem_list.get_problem_list())

fresh = TigerAnalysis()
chosen = []
for problem in fresh.problem_list.get_problem_list():
    project = ROOT / 'ManyTypes4Py' / 'repos' / problem.repo_name
    source = project / problem.file_path
    if not source.is_file():
        source = project / 'src' / problem.file_path

    diagnostics = problem.proj_result_path
    if (source.is_file() and diagnostics is not None
            and (diagnostics / 'removed.json').exists()
            and (diagnostics / 'modified_0.json').exists()):
        chosen.append(problem)
    if SUBSET_SIZE is not None and len(chosen) >= SUBSET_SIZE:
      break

if not chosen:
    raise RuntimeError('No TIGER examples found with source files and Pyright results')

fresh.problem_list.problem_list = chosen
print('Running TypeCare on', len(chosen), 'TIGER examples', flush=True)
fresh.get_after_solutions()

with open(RESULTS / 'tiger_fresh_subset.pkl', 'wb') as f:
    pickle.dump(fresh, f)

completed = [p for p in chosen if p.after_solutions]
if not completed:
    raise RuntimeError('TypeCare did not produce any new rankings')

rerun = statistics(completed)
examples = []
for p in completed:
    original_order = range(min(10, len(p.preds)))
    examples.append({
        'repo': p.repo_name,
        'file': p.file_path,
        'target': p.target,
        'original_rank': correct_rank(original_order, p.correct_num_list),
        'new_rank': correct_rank(p.after_solutions, p.correct_num_list),
    })

with open(RESULTS / 'replication.json', 'w') as f:
    json.dump({
        'reference': reference,
        'rerun': rerun,
        'selected': len(chosen),
        'completed': len(completed),
        'examples': examples,
    }, f, indent=2)

print('Saved:', RESULTS / 'replication.json')
print('Completed:', len(completed), '/', len(chosen))