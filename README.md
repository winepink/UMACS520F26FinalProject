# When Does TypeCare Fix a Wrong Type Prediction?

**Team VAS · CS 520 · UMass Amherst**

We replicated [TypeCare](https://prl.korea.ac.kr/papers/icse26typecare.pdf) on three Python type prediction models. All three improved. On TIGER, TypeCare fixed 403 wrong first choices and displaced 40 correct ones. On TypeGen, adding candidates alone worked better than adding and re-ranking them together.

[Report (PDF)](report/final_report.pdf) · [Slides (PDF)](presentation/final_presentation.pdf)

Open [final.ipynb](notebooks/final.ipynb) for the walkthrough. The second notebook, [executed.ipynb](notebooks/executed.ipynb), preserves the original Colab outputs that the table script reads.

## Reproduce the tables and figure

Run these commands from the repository root with Python 3.10 or newer. They read the saved experiment outputs without downloading the benchmarks.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/recover_results.py
python scripts/generate_figures.py
```

| Report result | Generated file |
| --- | --- |
| Table 1. Accuracy before and after TypeCare | [replication.csv](tables/replication.csv) |
| Table 2. Re-ranking, augmentation and both | [ablation.csv](tables/ablation.csv) |
| Table 3. TIGER outcomes by starting rank | [difficulty.csv](tables/difficulty.csv) |
| Figure 1. First-choice accuracy | [top1.png](figures/top1.png) |
| Paired test for TIGER fixes and losses | [paired.json](results/paired.json) |

Eight component runs finished independently. We recovered their scores from execution logs. The **TypeT5 Both** entry uses the earlier full run because its separate run was interrupted. The [evidence map](evidence/provenance.md) identifies the source of each result and explains the limits of the TIGER rank analysis.

## Run a fresh experiment

<details>
<summary>Setup and commands for Linux or Colab</summary>

Start in the repository root in a fresh Linux shell with a writable `/content` directory. Setup installs the experiment dependencies and downloads the [predictions, models and Pyright diagnostics](https://github.com/kupl/TypeCare/releases/tag/v1.0.2) and [benchmark source code](https://huggingface.co/datasets/marinelay/TypeCare-Datasets). The original runs used Python 3.10.22 and CPU PyTorch 2.6.0.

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
