# Reproduction instructions

## Reproduce the tables and figure

Run these commands from the replication folder with Python 3.10 or newer. They read the saved outputs in the [original Colab run](original_colab_run.ipynb).

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/recover_results.py
python scripts/generate_figures.py
```

| Report result | Generated file |
| --- | --- |
| Table 1. Accuracy before and after TypeCare | [replication.csv](results/replication.csv) |
| Table 2. Re-ranking, augmentation and both | [ablation.csv](results/ablation.csv) |
| Table 3. TIGER outcomes by starting rank | [difficulty.csv](results/difficulty.csv) |
| Figure 1. First-choice accuracy | [top1.png](results/top1.png) |
| TIGER first-choice fixes and losses | [paired.json](results/paired.json) |

Eight component runs finished independently. We recovered their scores from execution logs. The **TypeT5 Both** entry uses the earlier full run because its separate run was interrupted. See the [source for each result](results/SOURCES.md) and the [experiment logs](results/logs).

## Run a fresh experiment

<details>
<summary>Setup and commands for Linux or Colab</summary>

Start in the replication folder in a fresh Linux shell with a writable `/content` directory. Setup installs the experiment dependencies and downloads the [predictions, models and Pyright diagnostics](https://github.com/kupl/TypeCare/releases/tag/v1.0.2) and [benchmark source code](https://huggingface.co/datasets/marinelay/TypeCare-Datasets). The original runs used Python 3.10.22 and CPU PyTorch 2.6.0.

```sh
PKG="$PWD"
python3 scripts/setup_colab.py
cd "$HOME/TypeCare"
export PATH="/content/typecare_py310/bin:$PATH"
export PYTHONPATH="$HOME/TypeCare:$HOME/TypeT5/src"
```

In the same shell, run the command for the model you want.

```sh
python "$PKG/scripts/replicate_tiger.py"
python "$PKG/scripts/replicate_typegen.py"
python "$PKG/scripts/replicate_typet5.py"
```

For one component run, choose a model (`Tiger`, `TypeGen`, `TypeT5`) and a setting (`ReRank`, `Augment`, `Both`). For example:

```sh
python "$PKG/scripts/replicate_ablation.py" --model TypeGen --mode Augment
```

To repeat the difficulty analysis after a fresh TIGER run:

```sh
out=/content/vas_typecare_results
python "$PKG/scripts/analyze_rank_difficulty.py" "$out/replication.json" "$out/fresh_difficulty.csv"
```

Full runs can take hours. Copy each completed result from `/content/vas_typecare_results` to persistent storage along with its console log. If Colab disconnects, rerun only the unfinished configuration.

</details>

## Shared 500-target extension

The report compares Qwen and Type4Py with TIGER, then compares Pyright, mypy and Pyrefly on the same 500 targets. The reported Top-1 values are in [extension-summary.csv](results/extension-summary.csv). The report's vector graphs are [Figure 2](results/model-gains.pdf) and [Figure 3](results/checker-gains.pdf). The targets, per-target results, predictions and logs are in [results/extension](results/extension).

To rebuild the report figures from the saved CSV files after installing `requirements.txt`:

```sh
python scripts/generate_report_figures.py
```

To rebuild the extension tables from the saved results:

```sh
python scripts/summarize_extension.py
```

To rerun the extension after `setup_colab.py`, start the Type4Py and Ollama servers for RQ1, then run:

```sh
python scripts/run_extension.py smoke rq2 predict rq1
```
