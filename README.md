# When Does TypeCare Fix a Wrong Type Prediction?

Team VAS | CS 520 | UMass Amherst

We reran TypeCare on the released TIGER, TypeGen and TypeT5 predictions, compared component settings, and grouped TIGER rank changes by starting difficulty. The main runs gained 13.5, 4.4 and 8.68 percentage points, respectively, in first-choice single-annotation accuracy. TypeGen augmentation alone beat the combined setting by 6.36 points. On TIGER, 403 incorrect first choices became correct and 40 correct ones were displaced.

Read [the report](report/final_report.pdf), [the slides](presentation/final_presentation.pdf), or [the evidence map](evidence/provenance.md). All paths below start at the root of this repository unless a command changes directory.

## A. Rebuild the published displays from saved observations

This workflow reads existing notebook outputs. No TypeCare computation, network access or benchmark downloads are needed after installing the small authoring dependencies. Use Python 3.10+.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/recover_results.py
python scripts/generate_figures.py
python scripts/build_report.py
soffice --headless --convert-to pdf --outdir report report/final_report.docx
```

The first script uses only the standard library. It validates the three cutoffs, units, denominators, monotonicity, gains and provenance and regenerates report Tables 1, 2 and 3 in `tables/` and the exact paired test in `results/paired.json`. Table 2 is cross-checked against all eight completed component logs and the earlier TypeT5 annotation run. The figure script renders Figure 1 into `figures/top1.png`. The final two commands rebuild the editable report and export its PDF. The PDF conversion requires LibreOffice or an equivalent Word PDF export. For the slide PDF, open the supplied editable presentation or use the same LibreOffice command on `presentation/final_presentation.pptx` with `--outdir presentation`.

For an interactive view, open `notebooks/final.ipynb` in Jupyter or Colab with this package checked out. Start the kernel inside the checkout. Its quick cells read the saved measurements. Its last cell defaults to doing nothing. The separate `notebooks/executed.ipynb` preserves the historical run, stale midpoint prose and interruption logs.

## B. Full computational replication on Linux / Colab

Use a fresh runtime with an available /content directory, a Linux shell, git, wget, tar, and apt access for zstd if needed. Put the package in /content/CS520-TypeCare or substitute its actual location for PKG. Setup creates ~/TypeCare, ~/TypeT5, a dedicated /content/typecare_py310 environment and /content/vas_typecare_results. It downloads the benchmarks, release artifacts and CPU PyTorch. It does not execute the full benchmarks.

```sh
PKG=/content/CS520-TypeCare
python3 "$PKG/scripts/setup_colab.py"
cd "$HOME/TypeCare"
export PATH="/content/typecare_py310/bin:$PATH"
export PYTHONPATH="$HOME/TypeCare:$HOME/TypeT5/src"
```

The original environment used Python 3.10.22, CPU torch 2.6.0 and the package list in `requirements-experiments.txt`. Setup uses the original notebook commands, including PyCG and editable TypeT5. Some historical package versions and Git commits were not captured. A checkout of today's default branches may differ from the historical one. Record both commit IDs and pip freeze for a new run.

Setup obtains the [TypeCare software](https://github.com/kupl/TypeCare), [TypeT5 library](https://github.com/utopia-group/TypeT5), [v1.0.2 precomputed artifact](https://github.com/kupl/TypeCare/releases/tag/v1.0.2) and [ManyTypes4Py / BetterTypes4Py data](https://huggingface.co/datasets/marinelay/TypeCare-Datasets). The precomputed archive provides the prediction files, similarity models, released output pickles and saved Pyright data. The benchmark archives supply the source trees at ManyTypes4Py/repos and BetterTypes4Py/repos/test. The published model training is outside this experiment.

Optional smoke check from ~/TypeCare:

```sh
python -m pre_analysis.run --tool=example
python -m analysis.run --tool=example
```

Run one of the following commands at a time. Each main command processes its full benchmark and writes its own outputs under /content/vas_typecare_results. Historical filenames containing “subset” do not imply sampling.

```sh
python "$PKG/scripts/replicate_tiger.py"
python "$PKG/scripts/replicate_typegen.py"
python "$PKG/scripts/replicate_typet5.py"
```

For a single component experiment choose one model (Tiger, TypeGen, TypeT5) and one mode (ReRank, Augment, Both). The flags and checks are in the runner. For example:

```sh
python "$PKG/scripts/replicate_ablation.py" --model TypeGen --mode Augment
```

A fresh TypeT5 Both run would be an independent ninth measurement. Keep that new measurement separate from the historical reuse. Do not run the historical notebook's recovery cell on top of fresh outputs.

For a case-level rebuild of the extension after a fresh TIGER run:

```sh
python "$PKG/scripts/analyze_rank_difficulty.py" /content/vas_typecare_results/replication.json /content/vas_typecare_results/fresh_difficulty.csv
```

This follows the historical rank definition. To independently validate initial ranks, capture immutable candidate strings, accepted indices and initial ordering before the call to get_after_solutions() in a separate instrumented run. The downloadable package contains the saved aggregate extension outputs. Individual historical case records were unavailable.

### Runtime and interruption recovery

The original CPU setup reported 242.3 GB free. That is observed free space, not a minimum. The compressed precomputed release alone was about 153 MiB, plus the benchmark archives, extracted source trees and environments. Allow hours for component runs: recorded TypeT5 processing spans evening into the next morning. Exact hardware, peak RAM and complete per-setting durations were not captured. No model retraining is needed.

After each completed command, copy its JSON, any per-case CSVs and its console log to persistent storage. Use a separate folder for each environment and run. Check the evaluated and completed counts, configuration, and final score lines before treating a run as finished. A start line without saved results is incomplete. Resume by selecting unfinished configurations individually. The runners do not checkpoint progress inside one configuration. Restore a missing *summary* from a completed log only and label it as recovered. Never promote an interrupted attempt into a measurement.

## Interpretation

TypeGen's missing 51 rankings stay in the denominator. TypeT5 signature and annotation scores describe different events. Component switches can share internal processing. Exact environment equivalence for the reused entry is unknown. TIGER's starting ranks were reconstructed after refinement. Repository clustering limits the interpretation of the nominal paired-test p-value. Full details and known differences are in the report and evidence map.

The December 5 PowerPoint is retained under presentation/source for the team’s editing history. Its pending statuses predate the submitted results. The final deck contains the updated comparisons and embedded notes. With Node.js and @oai/artifact-tool available, the optional authoring script `node scripts/update_slides.mjs presentation/rebuilt.pptx` applies the text and notes to the earlier deck. The checked-in PPTX can be edited directly in PowerPoint.
