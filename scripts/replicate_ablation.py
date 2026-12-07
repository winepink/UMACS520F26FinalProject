
import argparse
import importlib
import json
import pickle
import subprocess

from collections import Counter
from pathlib import Path

from analysis.run import (
    TigerAnalysis,
    TypeGenAnalysis,
    TypeT5Analysis
)
from evaluation.eval import ProblemList

ROOT = Path.home() / 'TypeCare'
RESULTS = Path('/content/vas_typecare_results/ablations')
RESULTS.mkdir(parents=True, exist_ok=True)

CLASSES = {
    'Tiger': TigerAnalysis,
    'TypeGen': TypeGenAnalysis,
    'TypeT5': TypeT5Analysis
}

OUTPUTS = {
    'Tiger': 'tiger_result.pkl',
    'TypeGen': 'typegen_result.pkl',
    'TypeT5': 'typet5_result.pkl'
}

SWITCHES = {
    'ReRank': {
        'STATIC_ANALYSIS': True,
        'CONTEXT_SCORE': True,
        'CONTEXT_CANDIDATE': False
    },
    'Augment': {
        'STATIC_ANALYSIS': False,
        'CONTEXT_SCORE': False,
        'CONTEXT_CANDIDATE': True
    },
    'Both': {
        'STATIC_ANALYSIS': True,
        'CONTEXT_SCORE': True,
        'CONTEXT_CANDIDATE': True
    },
}


class SavedResultLoader(pickle.Unpickler):
    def find_class(self, module, name):
        if module == '__main__' and name in {
            'TypeT5Analysis',
            'TigerAnalysis',
            'TypeGenAnalysis'
        }:
            module = 'analysis.run'

        return super().find_class(module, name)


# Normalize paths across all three benchmarks
def problem_key(p, model):
    repo = str(p.repo_name)

    file = str(p.file_path).replace(
        '\\', '/'
    ).removeprefix('./')

    marker = f'/{repo}/'

    if marker in file:
        file = file.split(marker, 1)[1]
    elif file.startswith(f'{repo}/'):
        file = file[len(repo) + 1:]

    if model == 'TypeT5':
        project = ROOT / 'BetterTypes4Py/repos/test' / repo
    else:
        project = ROOT / 'ManyTypes4Py/repos' / repo

    # Resolve the src/ fallback used by TypeCare
    if not (project / file).is_file():
        if (project / 'src' / file).is_file():
            file = 'src/' + file

    return (
        repo,
        file,
        str(p.target),
        tuple(map(str, p.params))
    )


def evaluate(problems, model):
    if not problems:
        raise RuntimeError('No examples')

    group = ProblemList()

    for p in problems:
        group.add_problem(p)

    if model == 'TypeT5':
        # Paper Table 7 uses individual annotation accuracy
        exact = group.return_arg_ret_top_k()['Exact']['Total']

        n = sum(len(p.expects) for p in problems)

        before = exact[0]
        after = exact[2]

    else:
        n = len(problems)
        before = group.calc_before_top_k()
        after = group.calc_after_top_k()

    return {
        'n': n,
        'before': {
            str(k): round(100 * before[k-1] / n, 2)
            for k in (1, 3, 5)
        },
        'after': {
            str(k): round(100 * after[k-1] / n, 2)
            for k in (1, 3, 5)
        },
    }


def run(model, mode):

    # Configure TypeCare before performing any computation
    rerank = importlib.import_module('run.rerank')

    config = SWITCHES[mode]

    for name, value in config.items():
        setattr(rerank, name, value)

    rerank.STATIC_CLASSIFICATION = False
    rerank.ONLY_STATIC_ANALYSIS = False
    rerank.USE_CACHE = False

    print(
        'Configuration:', model, mode, config,
        'USE_CACHE=False',
        flush=True
    )

    # Load authors' released results
    with open(ROOT / 'output' / OUTPUTS[model], 'rb') as f:
        reference = SavedResultLoader(f).load()

    ref_problems = reference.problem_list.get_problem_list()
    ref_stat = evaluate(ref_problems, model)

    # Load fresh predictions for this configuration
    fresh = CLASSES[model]()
    problems = list(fresh.problem_list.get_problem_list())

    print('Released problems:', len(ref_problems))
    print('Loaded problems:', len(problems))

    # Compare normalized benchmark identities
    fresh_keys = Counter(
        problem_key(p, model) for p in problems
    )

    released_keys = Counter(
        problem_key(p, model) for p in ref_problems
    )

    missing = released_keys - fresh_keys
    extra = fresh_keys - released_keys

    print('Missing examples:', sum(missing.values()))
    print('Extra examples:', sum(extra.values()))

    if missing or extra:
        print('Sample missing:', list(missing.items())[:5])
        print('Sample extra:', list(extra.items())[:5])

        raise ValueError(
            'Benchmark identities differ after path normalization.'
        )

    print('Benchmark examples matched successfully.')

    # Capture actual baseline before running TypeCare
    baseline_stat = evaluate(problems, model)
    baseline = baseline_stat['before'].copy()

    if len(problems) != len(ref_problems):
        raise ValueError('Benchmark problem count mismatch')

    if baseline_stat['n'] != ref_stat['n']:
        raise ValueError('Evaluation denominator mismatch')

    print('Released baseline:', ref_stat['before'])
    print('Loaded baseline:', baseline)

    baseline_differences = {}

    for k in (1, 3, 5):
        key = str(k)

        diff = round(
            baseline[key] - ref_stat['before'][key], 2
        )

        baseline_differences[key] = diff

        print(f'Top-{k} baseline difference: {diff:+.2f} pp')

        if abs(diff) > 0.02:
            print(
                f'WARNING: Top-{k} baseline differs '
                'from released results.'
            )

    print(
        'Running', len(problems), 'full benchmark cases,',
        baseline_stat['n'], 'evaluated annotations',
        flush=True
    )

    # Actually execute TypeCare with this configuration
    fresh.problem_list.problem_list = problems

    fresh.get_after_solutions()

    # Evaluate all examples, including missing final rankings
    measured = evaluate(problems, model)

    # Restore the untouched original baseline
    measured['before'] = baseline

    rev = subprocess.check_output(
        ['git', 'rev-parse', 'HEAD'],
        cwd=ROOT,
        text=True
    ).strip()

    try:
        pyright_version = subprocess.check_output(
            ['pyright', '--version'],
            text=True
        ).strip()
    except Exception:
        pyright_version = 'unknown'

    result = {
        'model': model,
        'mode': mode,
        'flags': config,
        'use_cache': False,
        'git_commit': rev,
        'pyright': pyright_version,
        'n_problems': len(problems),
        'n_completed': sum(
            bool(p.after_solutions) for p in problems
        ),
        'n_evaluated': measured['n'],
        'before': measured['before'],
        'after': measured['after'],
        'authors_before': ref_stat['before'],
        'authors_full_after': ref_stat['after'],
        'baseline_difference_pp': baseline_differences,
    }

    path = RESULTS / f'{model.lower()}_{mode.lower()}.json'

    with open(path, 'w') as f:
        json.dump(result, f, indent=2)

    print('\nSaved:', path)

    print(
        'Completed:',
        result['n_completed'],
        '/',
        result['n_problems']
    )

    for k in (1, 3, 5):
        s = str(k)

        b = measured['before'][s]
        a = measured['after'][s]

        print(
            f'Top-{k}: {b:.2f}% -> {a:.2f}% '
            f'({a-b:+.2f} pp)',
            flush=True
        )


if __name__ == '__main__':

    parser = argparse.ArgumentParser()

    parser.add_argument(
        '--model',
        required=True,
        choices=list(CLASSES)
    )

    parser.add_argument(
        '--mode',
        required=True,
        choices=list(SWITCHES)
    )

    args = parser.parse_args()

    run(args.model, args.mode)