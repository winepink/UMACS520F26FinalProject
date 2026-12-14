"""Shared 500-target extension: RQ2 (checkers) and RQ1 (new models). Run after setup_colab.py."""
import csv
import json
import multiprocessing
import os
import random
import shutil
import stat
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path.home() / 'TypeCare'
VENV = Path(os.environ.get('TYPECARE_VENV', '/content/typecare_py310'))
PY = VENV / 'bin' / 'python'
RESULTS = Path(os.environ.get('TYPECARE_RESULTS', '/content/vas_typecare_results'))

EXT = RESULTS / 'extensions'
SHIM = EXT / 'shim'
WS_ROOT = EXT / 'workspaces'
RQ1 = EXT / 'rq1'
RQ2 = EXT / 'rq2'
PRED_DIR = EXT / 'predictions'
CHECKERS = ['pyright', 'mypy', 'pyrefly']
MODES = ['ReRank', 'Both']

PYRIGHT_VERSION = '1.1.390'
MYPY_VERSION = '2.4.1'
PYREFLY_VERSION = '1.5.3'
PYREFLY_PRESET = 'default'
PYRIGHT_REAL = VENV / 'bin' / 'pyright'
MYPY_CONFIG = EXT / 'mypy.ini'

SUBSET_SIZE = 500
SEED = 520
SUBSET_FILE = EXT / 'subset_tiger.json'
SUBSET_ENTRIES = EXT / 'subset_tiger_entries.json'
CHUNK = 100

LLM_MODEL = 'qwen2.5-coder:7b'
TYPE4PY_URL = os.environ.get('TYPE4PY_URL', 'http://localhost:5001')
OLLAMA_URL = os.environ.get('OLLAMA_URL', 'http://localhost:11434')

WORKERS = int(os.environ.get('TYPECARE_WORKERS', max(1, (os.cpu_count() or 2) - 2)))

ENV = os.environ.copy()
ENV['PATH'] = str(VENV / 'bin') + os.pathsep + ENV.get('PATH', '')
ENV['PYTHONPATH'] = str(ROOT)

# macOS workers must fork to keep TypeCare's module switches.
FORK = '''
import multiprocessing, sys
if sys.platform == 'darwin':   # match Linux: workers must inherit module switches
    try:
        multiprocessing.set_start_method('fork')
    except RuntimeError:
        pass
'''


def run(command, cwd=None, env=None):
    command = [str(part) for part in command]
    print('$', ' '.join(command), flush=True)
    result = subprocess.run(command, cwd=cwd, env=env, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if result.stdout:
        print(result.stdout[-6000:])
    result.check_returncode()


def run_live(command, cwd=None, env=None, quiet=('Processing ', ' - DEBUG - ', ' - INFO - (')):
    command = [str(part) for part in command]
    print('$', ' '.join(command), flush=True)
    proc = subprocess.Popen(command, cwd=cwd, env=env, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    for line in proc.stdout:
        if not any(q in line for q in quiet):
            print(line, end='', flush=True)
    if proc.wait():
        raise subprocess.CalledProcessError(proc.returncode, command)


def setup():
    if not PY.exists() or not (ROOT / 'analysis' / 'run.py').exists():
        raise SystemExit('Run scripts/setup_colab.py first (or set TYPECARE_VENV and TYPECARE_RESULTS).')
    for d in (EXT, SHIM, WS_ROOT, RQ1, RQ2, PRED_DIR):
        d.mkdir(parents=True, exist_ok=True)
    uv = shutil.which('uv')
    if uv is None:
        raise SystemExit('uv not found; setup_colab.py installs it')
    run([uv, 'pip', 'install', '--python', PY, f'pyright=={PYRIGHT_VERSION}',
         f'mypy=={MYPY_VERSION}', f'pyrefly=={PYREFLY_VERSION}'])

    versions = {}
    for tool, cmd in [('pyright', [VENV / 'bin' / 'pyright', '--version']),
                      ('mypy', [PY, '-m', 'mypy', '--version']),
                      ('pyrefly', [VENV / 'bin' / 'pyrefly', '--version'])]:
        versions[tool] = subprocess.run([str(c) for c in cmd], capture_output=True, text=True).stdout.strip()
    print(json.dumps(versions, indent=2))
    (EXT / 'versions.json').write_text(json.dumps(versions, indent=2))

    MYPY_CONFIG.write_text('[mypy]\ncheck_untyped_defs = True\nfollow_imports = silent\n'
                           'ignore_missing_imports = True\nexplicit_package_bases = True\n')

    # Stand-in `pyright` that converts mypy and Pyrefly output
    shim = SHIM / 'pyright'
    shim.write_text(f'#!{PY}\n' + (HERE / 'checker_adapter.py').read_text())
    shim.chmod(shim.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    if sys.platform == 'darwin':
        site = Path(subprocess.check_output(
            [PY, '-c', 'import sysconfig; print(sysconfig.get_paths()["purelib"])'], text=True).strip())
        (site / 'sitecustomize.py').write_text(FORK)
        os.environ['OBJC_DISABLE_INITIALIZE_FORK_SAFETY'] = 'YES'
        ENV['OBJC_DISABLE_INITIALIZE_FORK_SAFETY'] = 'YES'
    print('Workers:', WORKERS)


WS_EXCLUDE = {'data', 'output', 'prediction', 'ManyTypes4Py', 'BetterTypes4Py', '.git', '.cache'}


def make_workspace(name, predictions=None):
    """Copy of TypeCare with its own data/ and output/; `predictions` replaces a tool's predictions."""
    ws = WS_ROOT / name
    if not (ws / 'config.py').exists():
        def ignore(folder, names):
            skip = {n for n in names if n == '__pycache__' or n.endswith('.tar.zst')}
            if Path(folder) == ROOT:
                skip |= {n for n in names if n in WS_EXCLUDE}
            return skip
        shutil.copytree(ROOT, ws, ignore=ignore, symlinks=True)
        config = (ws / 'config.py').read_text()
        config = config.replace('ours = HOME_PATH / "TypeCare"', 'ours = Path(__file__).resolve().parent')
        assert 'Path(__file__)' in config, 'config.py layout changed'
        (ws / 'config.py').write_text(config)
    for d in ('ManyTypes4Py', 'BetterTypes4Py'):
        if (ROOT / d).exists() and not (ws / d).exists():
            (ws / d).symlink_to(ROOT / d)
    (ws / 'data').mkdir(exist_ok=True)
    (ws / 'output').mkdir(exist_ok=True)
    pred = ws / 'prediction'
    pred.mkdir(exist_ok=True)
    predictions = predictions or {}
    for child in (ROOT / 'prediction').iterdir():
        target = pred / child.name
        if child.name in predictions:
            target.mkdir(exist_ok=True)
            dest = target / 'transformed_result.json'
            if dest.is_symlink() or dest.exists():
                dest.unlink()
            shutil.copy(predictions[child.name], dest)
        elif not target.exists():
            target.symlink_to(child)
    return ws


def checker_env(checker, ws):
    assert checker in CHECKERS
    env = dict(ENV)
    env['PYTHONPATH'] = str(ws)
    env['PATH'] = f"{SHIM}{os.pathsep}{VENV / 'bin'}{os.pathsep}{env.get('PATH', '')}"
    env.update({
        'TYPECARE_CHECKER': checker,
        'TYPECARE_REAL_PYRIGHT': str(PYRIGHT_REAL),
        'TYPECARE_MYPY_CONFIG': str(MYPY_CONFIG),
        'TYPECARE_MYPY_CACHE': str(EXT / 'mypy_cache'),
        'TYPECARE_PYREFLY': str(VENV / 'bin' / 'pyrefly'),
        'TYPECARE_PYREFLY_PRESET': PYREFLY_PRESET,
        'TYPECARE_CHECKER_LOG': str(EXT / f'{checker}_failures.log'),
        'PYRIGHT_PYTHON_IGNORE_WARNINGS': '1',
    })
    return env


def clean_benchmark(dry_run=True):
    """Remove candidate files that earlier TypeCare runs left in ManyTypes4Py."""
    archive = ROOT / 'ManyTypes4Py.tar.zst'
    snapshot_file = EXT / 'manytypes4py_original_files.json'
    if not snapshot_file.exists():
        if not archive.exists():
            run([VENV / 'bin' / 'hf', 'download', 'marinelay/TypeCare-Datasets', 'ManyTypes4Py.tar.zst',
                 '--repo-type', 'dataset', '--local-dir', ROOT])
        lister = ('import sys, tarfile, zstandard\n'
                  'r = zstandard.ZstdDecompressor().stream_reader(open(sys.argv[1], "rb"))\n'
                  'for m in tarfile.open(fileobj=r, mode="r|"):\n'
                  '    print(m.name)\n')
        listing = subprocess.run([str(PY), '-c', lister, str(archive)], capture_output=True, text=True, check=True)
        original = sorted(n.removeprefix('./') for n in listing.stdout.splitlines() if n.endswith('.py'))
        snapshot_file.write_text(json.dumps(original))
    original_files = set(json.loads(snapshot_file.read_text()))

    extra, backups = [], []
    for p in (ROOT / 'ManyTypes4Py' / 'repos').rglob('*'):
        if not p.is_file():
            continue
        rel = str(p.relative_to(ROOT))
        if p.suffix == '.py' and rel not in original_files:
            extra.append(p)
        elif p.name.endswith(('.py.bak', '.py.backup')):
            backups.append(p)
    print(f'{len(extra)} extra .py files, {len(backups)} backup files in ManyTypes4Py')
    for p in extra[:10]:
        print('  extra:', p.relative_to(ROOT))
    if len(extra) > max(1000, 0.05 * len(original_files)):
        print('Too many extra files: the archive paths probably do not match the folder layout. Not deleting.')
        return
    if not dry_run:
        for b in backups:
            shutil.move(b, Path(str(b).rsplit('.', 1)[0]))
        for p in extra:
            p.unlink(missing_ok=True)
        print('Cleaned.')


def smoke():
    for checker in CHECKERS:
        ws = make_workspace(f'smoke_{checker}')
        env = checker_env(checker, ws)
        print(f'\n===== {checker} =====')
        run([PY, '-m', 'pre_analysis.run', '--tool=example'], cwd=ws, env=env)
        run([PY, '-m', 'analysis.run', '--tool=example'], cwd=ws, env=env)
        sample = next((ws / 'data' / 'Example').rglob('modified_0.json'))
        diags = json.loads(sample.read_text())['generalDiagnostics']
        print(checker, 'diagnostics in modified_0.json:', [(d['rule'], d['message'].split('\n')[0]) for d in diags])


def target_key(e):
    return f"{e['repo_name']}|{e['file_path']}|{e['target']}|{e['params'][0]}"


def make_subset():
    tiger_all = json.loads((ROOT / 'prediction' / 'Tiger' / 'transformed_result.json').read_text())
    repos = ROOT / 'ManyTypes4Py' / 'repos'

    def source_exists(e):
        project = repos / e['repo_name']
        return (project / e['file_path']).is_file() or (project / 'src' / e['file_path']).is_file()

    usable = [e for e in tiger_all if source_exists(e)]
    subset = random.Random(SEED).sample(usable, SUBSET_SIZE)
    SUBSET_FILE.write_text(json.dumps([target_key(e) for e in subset], indent=1))
    SUBSET_ENTRIES.write_text(json.dumps(subset, indent=1))
    print(f'{len(usable)} usable TIGER targets; sampled {len(subset)} from {len({e["repo_name"] for e in subset})} repos')
    reported = HERE.parent / 'results' / 'extension' / 'subset_tiger.json'
    if reported.exists():
        same = json.loads(reported.read_text()) == [target_key(e) for e in subset]
        print('Subset matches the reported 500 targets:', same)
        if not same:
            print('WARNING: different targets; results will not be comparable with the report')

    split = {}
    with open(ROOT / 'manytypes4py_dataset_split.csv') as f:
        for row in csv.reader(f):
            if len(row) == 2:
                split[row[1]] = row[0]
    print('Dataset split of subset files:',
          Counter(split.get(f"repos/{e['repo_name']}/{e['file_path']}", 'not listed') for e in subset))


def run_typecare(ws, env, label, out_dir):
    keys = json.loads(SUBSET_FILE.read_text())
    chunk_dir = EXT / 'chunks'
    chunk_dir.mkdir(exist_ok=True)
    for start in range(0, len(keys), CHUNK):
        part = chunk_dir / f'subset_{start // CHUNK}.json'
        part.write_text(json.dumps(keys[start:start + CHUNK]))
        print(f'\n===== {label}: pre-analysis, targets {start + 1}-{min(start + CHUNK, len(keys))} =====')
        run_live([PY, HERE / 'ext_preanalysis.py', '--tool', 'Tiger',
                  '--subset', part, '--workers', WORKERS], cwd=ws, env=env)
    for mode in MODES:
        out = out_dir / f'{label}_{mode.lower()}.json'
        if out.exists():
            print('Already done:', out.name)
            continue
        print(f'\n===== {label}: {mode} =====')
        run_live([PY, HERE / 'ext_analysis.py', '--tool', 'Tiger', '--mode', mode,
                  '--subset', SUBSET_FILE, '--label', label, '--out', out,
                  '--workers', WORKERS], cwd=ws, env=env)


def rq2():
    for checker in CHECKERS:
        ws = make_workspace(f'checker_{checker}')
        run_typecare(ws, checker_env(checker, ws), checker, RQ2)
        log = EXT / f'{checker}_failures.log'
        if log.exists():
            print(f'{checker}: {len(log.read_text().splitlines())} checker failures, see {log.name}')


def predict():
    import urllib.request
    pred_env = dict(ENV)
    pred_env['PYTHONPATH'] = str(ROOT)

    def up(url):
        try:
            urllib.request.urlopen(url, timeout=5).close()
            return True
        except OSError as exc:
            return getattr(exc, 'code', None) is not None

    probe = os.environ.get('PROBE') == '1'
    jobs = []
    if up(TYPE4PY_URL):
        jobs.append(['--backend', 'type4py', '--out', PRED_DIR / 'type4py.json', '--url', TYPE4PY_URL])
    if up(f'{OLLAMA_URL}/api/tags'):
        name = 'llm_' + LLM_MODEL.replace(':', '_').replace('.', '_')
        jobs.append(['--backend', 'ollama', '--model', LLM_MODEL, '--out', PRED_DIR / f'{name}.json',
                     '--url', OLLAMA_URL])
    if not jobs:
        raise SystemExit(f'No model server answered at {TYPE4PY_URL} or {OLLAMA_URL}')
    for job in jobs:
        run_live([PY, HERE / 'ext_predict.py', '--entries', SUBSET_ENTRIES, *job] + (['--probe'] if probe else []),
                 cwd=ROOT, env=pred_env)


def rq1():
    models = {f.stem: f for f in sorted(PRED_DIR.glob('*.json'))}
    print('Models:', list(models) or 'none yet: run the predict stage first')
    for name, pred_file in models.items():
        ws = make_workspace(f'model_{name}', predictions={'Tiger': pred_file})
        run_typecare(ws, checker_env('pyright', ws), name, RQ1)


STAGES = {'clean': lambda: (clean_benchmark(dry_run=False), clean_benchmark(dry_run=True)),
          'smoke': smoke, 'rq2': rq2, 'predict': predict, 'rq1': rq1}

if __name__ == '__main__':
    stages = sys.argv[1:] or ['smoke', 'rq2']
    unknown = [s for s in stages if s not in STAGES]
    if unknown:
        raise SystemExit(f'Unknown stage(s) {unknown}; choose from {list(STAGES)}')
    if sys.platform == 'darwin':
        try:
            multiprocessing.set_start_method('fork')
        except RuntimeError:
            pass
    setup()
    make_subset()
    for stage in stages:
        print(f'\n######## {stage}', flush=True)
        STAGES[stage]()
