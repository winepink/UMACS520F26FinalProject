# When Does TypeCare Fix a Wrong Type Prediction?

**Team VAS · CS 520 · UMass Amherst**

We replicated [TypeCare](https://prl.korea.ac.kr/papers/icse26typecare.pdf) on three Python type prediction models. All three improved. On TIGER, TypeCare fixed 403 wrong first choices and displaced 40 correct ones. On TypeGen, adding candidates alone worked better than adding and re-ranking them together.

## Main results

### How much did TypeCare improve type prediction accuracy for each model?

In our rerun, first-choice accuracy rose by 13.5 percentage points for TIGER, 4.4 for TypeGen, and 8.68 for individual TypeT5 annotations. For entire TypeT5 function signatures, the gain was 13.86 points.

![Accuracy gains for TIGER, TypeGen and both TypeT5 evaluation units](replication/results/slide-graphs/accuracy-gains.png)

### Was each model’s first guess more accurate with re-ranking, augmentation, or both?

Re-ranking changes the order of the types a model already suggests. Augmentation adds candidate types from the surrounding code. We compared how often the first suggestion exactly matched the benchmark type under each setting (Top-1 accuracy).

In the paper, using both steps gave the best result for all three models. In our runs, **both steps worked best for TIGER (81.28%) and TypeT5 (80.04%)**. **TypeGen did best with augmentation alone (76.18%)**, 6.36 percentage points higher than using both steps (69.82%).

![Top-1 accuracy for re-ranking, augmentation and both](replication/results/slide-graphs/ablation-top1.png)

The separate TypeT5 run with both steps was interrupted, so the “Both” scores for TypeT5 in all three charts come from the earlier full run.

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

The [shared 500-target extension summary](replication/results/extension-summary.csv) is also included, along with its [scripts and per-target results](replication/README.md#shared-500-target-extension).

## Final files

- [Report PDF](submission/Team_VAS_Final_Report.pdf)
- [Slides PDF](submission/Team_VAS_Final_Slides.pdf)
- [Editable slides](submission/Team_VAS_Final_Slides.pptx)

## Project files

- [Analyze the TypeCare results](replication/analyze_typecare_results.ipynb) to explore model accuracy, component comparisons and TIGER rank changes.
- [Results](replication/results) for the tables, figure and paired test.
- [Reproduction instructions](replication/README.md) to check the results or run an experiment.
