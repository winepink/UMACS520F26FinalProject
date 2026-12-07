"""Opt-in Linux/Colab setup and data download, copied from executed cells 4, 6, 8, 39."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path.home() / 'TypeCare'
TYPET5 = Path.home() / 'TypeT5'
VENV = Path('/content/typecare_py310')
PY = VENV / 'bin' / 'python'
RESULTS = Path('/content/vas_typecare_results')
RESULTS.mkdir(parents=True, exist_ok=True)


def run(command, cwd=None, env=None):
    command = [str(part) for part in command]
    print('$', ' '.join(command), flush=True)
    result = subprocess.run(
        command, cwd=cwd, env=env, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT
    )
    if result.stdout:
        print(result.stdout[-6000:])
    result.check_returncode()


if not (ROOT / 'analysis' / 'run.py').exists():
    run(['git', 'clone', '--depth', '1', 'https://github.com/kupl/TypeCare.git', ROOT])

if not (TYPET5 / 'src' / 'typet5').exists():
    run(['git', 'clone', '--depth', '1', 'https://github.com/utopia-group/TypeT5.git', TYPET5])

uv = shutil.which('uv')
if uv is None:
    run([sys.executable, '-m', 'pip', 'install', '-q', 'uv'])
    uv = shutil.which('uv')
if uv is None:
    raise RuntimeError('uv was not installed')

if not PY.exists():
    run([uv, 'python', 'install', '3.10'])
    run([uv, 'venv', '--python', '3.10', VENV])

ENV = os.environ.copy()
ENV['PATH'] = str(VENV / 'bin') + os.pathsep + ENV.get('PATH', '')
ENV['PYTHONPATH'] = str(ROOT) + os.pathsep + str(TYPET5 / 'src')

print('Python:', subprocess.check_output([PY, '--version'], text=True).strip())
print('Free disk:', round(shutil.disk_usage('/content').free / 1e9, 1), 'GB')

packages = [
    'numpy==1.26.4',
    'scipy==1.13.1',
    'pandas==2.3.1',
    'scikit-learn==1.6.1',
    'gensim==4.3.3',
    'libcst==0.4.2',
    'transformers==4.55.2',
    'tokenizers==0.21.4',
    'huggingface-hub==0.34.4',
    'pyrsistent==0.20.0',
    'Levenshtein==0.27.1',
    'hityper==1.0.3',
    'pyright',
    'dateparser',
    'colorlog',
    'tabulate',
    'rapidfuzz',
    'GitPython',
    'astunparse',
    'networkx',
    'sentencepiece',
    'zstandard',
    'hf-xet',
    'ipywidgets',
    'tqdm',
    'matplotlib',
    'PyCG==0.0.8',
]

marker = VENV / '.typecare_ready'
if not marker.exists():
    run([uv, 'pip', 'install', '--python', PY,
         '--index-url', 'https://download.pytorch.org/whl/cpu', 'torch==2.6.0'])
    run([uv, 'pip', 'install', '--python', PY, *packages])
    run([uv, 'pip', 'install', '--python', PY, '--no-deps', '-e', TYPET5])

if not shutil.which('zstd'):
    run(['bash', '-lc', 'apt-get update -qq && apt-get install -qq -y zstd'])

run([PY, '-m', 'analysis.run', '--help'], cwd=ROOT, env=ENV)
marker.write_text('ready')

release_url = 'https://github.com/kupl/TypeCare/releases/download/v1.0.2/pre_computed.tar.zst'
archive = ROOT / 'pre_computed.tar.zst'
required = [
    ROOT / 'prediction' / 'Tiger' / 'transformed_result.json',
    ROOT / 'prediction' / 'typesim_model' / 'many_random_forest_model.pkl',
    ROOT / 'prediction' / 'typesim_model' / 'many_ret_random_forest_model.pkl',
    ROOT / 'data' / 'Tiger',
    ROOT / 'output' / 'tiger_result.pkl',
]

if not all(item.exists() for item in required):
    if not archive.exists():
        run(['wget', '-c', '--progress=dot:giga', '-O', archive, release_url])
    run(['tar', '-I', 'zstd', '-xf', archive, '-C', ROOT])
    missing = [str(item) for item in required if not item.exists()]
    if missing:
        raise FileNotFoundError(missing)
    archive.unlink(missing_ok=True)

benchmark = ROOT / 'ManyTypes4Py' / 'repos'
if not benchmark.exists():
    hf = VENV / 'bin' / 'hf'
    if not hf.exists():
        hf = VENV / 'bin' / 'huggingface-cli'
    run([
        hf, 'download', 'marinelay/TypeCare-Datasets', 'ManyTypes4Py.tar.zst',
        '--repo-type', 'dataset', '--local-dir', ROOT
    ], cwd=ROOT, env=ENV)
    dataset_archive = ROOT / 'ManyTypes4Py.tar.zst'
    run(['tar', '-I', 'zstd', '-xf', dataset_archive, '-C', ROOT])
    if not benchmark.exists():
        raise FileNotFoundError(benchmark)
    dataset_archive.unlink(missing_ok=True)

print('TIGER predictions, saved Pyright results, and ManyTypes4Py: ready')

# Run after Sections 2.1-2.3. Reuse ROOT, PY, VENV, ENV, RESULTS and run().
typet5_required = [
    ROOT / 'prediction/TypeT5/transformed_result.json',
    ROOT / 'data/TypeT5',
    ROOT / 'output/typet5_result.pkl',
    ROOT / 'prediction/typesim_model/random_forest_model.pkl',
    ROOT / 'prediction/typesim_model/ret_random_forest_model.pkl',
]
if not all(p.exists() for p in typet5_required):
    archive = ROOT / 'pre_computed.tar.zst'
    if not archive.exists():
        run(['wget', '-c', '--progress=dot:giga', '-O', archive,
             'https://github.com/kupl/TypeCare/releases/download/v1.0.2/pre_computed.tar.zst'])
    run(['tar', '-I', 'zstd', '-xf', archive, '-C', ROOT])
    missing = [str(p) for p in typet5_required if not p.exists()]
    if missing:
        raise FileNotFoundError('Missing TypeT5 release files: ' + str(missing))
    archive.unlink(missing_ok=True)

better_test = ROOT / 'BetterTypes4Py/repos/test'
if not better_test.exists() or not any(better_test.iterdir()):
    hf = VENV / 'bin/hf'
    if not hf.exists():
        hf = VENV / 'bin/huggingface-cli'
    if not hf.exists():
        raise FileNotFoundError('Hugging Face CLI missing in the TypeCare virtual environment')
    run([hf, 'download', 'marinelay/TypeCare-Datasets',
         'BetterTypes4Py.tar.zst', '--repo-type', 'dataset', '--local-dir', ROOT],
        cwd=ROOT, env=ENV)
    better_archive = ROOT / 'BetterTypes4Py.tar.zst'
    run(['tar', '-I', 'zstd', '-xf', better_archive, '-C', ROOT])
    if not better_test.exists() or not any(better_test.iterdir()):
        raise FileNotFoundError('Expected BetterTypes4Py/repos/test after extraction')
    better_archive.unlink(missing_ok=True)

print('TypeT5 predictions, saved diagnostics, similarity models, BetterTypes4Py: ready')
print('Free disk (GB):', round(shutil.disk_usage('/content').free / 1e9, 1))
