# When Does TypeCare Fix a Wrong Type Prediction?

**Team VAS · CS 520 · UMass Amherst**

We replicated [TypeCare](https://prl.korea.ac.kr/papers/icse26typecare.pdf) on three Python type prediction models. All three improved. On TIGER, TypeCare fixed 403 wrong first choices and displaced 40 correct ones. On TypeGen, adding candidates alone worked better than adding and re-ranking them together.

## Main results

### How much did accuracy improve?

![Accuracy gains for TIGER, TypeGen and both TypeT5 evaluation units](replication/results/slide-graphs/accuracy-gains.png)

### Which component helped most?

![Top-1 accuracy for re-ranking, augmentation and both](replication/results/slide-graphs/ablation-top1.png)

TypeGen reached 76.18% Top-1 accuracy with augmentation alone and 69.82% with both components. In all three ablation charts, TypeT5 “Both” reuses the earlier full replication.

<details>
<summary>Model-by-model results and Top-3 / Top-5 ablations</summary>

**TIGER**

![TIGER accuracy before and after TypeCare](replication/results/slide-graphs/tiger.png)

**TypeGen**

![TypeGen accuracy before and after TypeCare](replication/results/slide-graphs/typegen.png)

**TypeT5 annotations**

![TypeT5 individual annotation accuracy](replication/results/slide-graphs/typet5-annotations.png)

**TypeT5 full signatures**

![TypeT5 full-signature accuracy](replication/results/slide-graphs/typet5-signatures.png)

**Top-3 ablation**

![Top-3 accuracy by component setting](replication/results/slide-graphs/ablation-top3.png)

**Top-5 ablation**

![Top-5 accuracy by component setting](replication/results/slide-graphs/ablation-top5.png)

</details>

## Project files

- [Report](report.pdf) and [presentation slides](slides.pdf) for Canvas.
- [Notebook walkthrough](replication/walkthrough.ipynb) to explore the study.
- [Results](replication/results) for the tables, figure and paired test.
- [Reproduction instructions](replication/README.md) to check the results or run an experiment.

The [editable Word and PowerPoint files](editable) are for team revisions. The [executed Colab notebook](replication/evidence/executed.ipynb) preserves the original outputs.
