# When does TypeCare fix a wrong type prediction?

Team VAS rehearsal script from the December 7 results deck. Target duration: 6:55.

## 1. When does TypeCare fix a wrong type prediction? | Arya | 0:00–0:35

Our project replicates TypeCare, which improves Python type inference without retraining the original models. Type annotations are optional, and the models can rank the wrong type first or miss the right type completely. TypeCare uses static analysis and code context to reorder predictions and add candidates. We ask whether the reported gains reproduce, which components help each model, and which mistakes are actually fixed or introduced.

## 2. What we ran: TIGER + TypeGen + TypeT5 | Arya | 0:35–1:15

We reran the authors’ implementation on three models. TIGER and TypeGen use ManyTypes4Py, with 2,687 cases each. TypeT5 uses BetterTypes4Py, with 7,293 signatures and 15,224 annotations. We reused released predictions, similarity models and original-candidate Pyright diagnostics, but generated new rankings. Top-k exact match measures whether the correct type appears in the first one, three or five candidates. We also compare component configurations and analyze TIGER rank transitions.

## 3. TIGER: released vs rerun | Arya | 1:15–1:45

For TIGER, the left chart shows the authors’ released results and the right shows our rerun. Every cutoff improves. Top-1 rises from 67.8 to 81.3 percent, a gain of 13.5 points compared with the released gain of 10.3. We generated rankings for every case. The direction agrees with the paper, but our gain is larger.

## 4. TypeGen: released vs rerun | Sricharan | 1:45–2:20

TypeGen also improves at all three cutoffs. However, our Top-1 gain is only 4.4 points compared with 8.2 in the released results. Our final Top-3 and Top-5 accuracies are higher than the released values. We keep the full benchmark denominator; 51 cases without final rankings in the ablation runs are counted as incorrect, rather than dropping them and inflating accuracy.

## 5. TypeT5: released vs rerun | Sricharan | 2:20–2:50

For TypeT5, individual parameter and return annotations improve from 71.36 to 80.04 percent at Top-1, close to the released result. Our Top-3 and Top-5 gains are positive as well. Benchmark identities match, but the loaded Top-3 and Top-5 baselines differ slightly from the released artifacts. We calculate gains against our actual loaded baseline.

## 6. TypeT5: full-signature accuracy | Sricharan | 2:50–3:15

Full-signature accuracy is stricter because every annotated position must match. Our Top-1 rises from about 59 to 73 percent, a gain of nearly 14 points. This agrees with the overall trend of the released results. We keep this metric separate from individual annotations because the denominators differ.

## 7. Replication: accuracy gains | Sricharan | 3:15–3:35

Putting the gains together, every reported evaluation group improves at all three cutoffs. TIGER exceeds the released gains, TypeT5 is close, and TypeGen has a smaller Top-1 gain but stronger gains at higher cutoffs. This is directional reproduction, not exact numerical agreement.

## 8. Ablation: re-ranking vs augmentation | Vishal | 3:35–4:20

We next approximate the paper’s ablations using the repository switches. Blue is the published accuracy, orange is ours, and the dashed line is the original model without TypeCare. At Top-1, combining both components works best for TIGER and TypeT5. TypeGen behaves differently: re-ranking alone reduces accuracy slightly, while augmentation alone reaches 76.18 percent, over six points higher than the combined result. Component effectiveness therefore depends on the model. These switches do not guarantee perfect isolation. Methodology note (not part of the timed script): The TypeT5 combined configuration uses the earlier full replication; exact environment equivalence has not been verified. Eight ablations were independently completed; summary artifacts were recovered from execution logs.

## 9. Ablation: Top-3 accuracy | Vishal | 4:20–4:40

At Top-3, augmentation alone leads for TIGER and TypeGen, whereas the combined configuration leads for TypeT5. The higher cutoff shows that augmentation can put useful candidates in the list even when they do not reach the first position.

## 10. Ablation: Top-5 accuracy | Vishal | 4:40–5:00

The Top-5 chart shows the same ordering of the best configurations. In particular, TypeGen augmentation reaches 83.62 percent, above the published result. TypeT5 remains close to the paper. We do not claim that these patterns establish a causal explanation.

## 11. Ablation: complete numerical comparison | Vishal | 5:00–5:10

This table gives the exact values for all three cutoffs. It consolidates the comparisons we just discussed.

## 12. Which predictions did TypeCare help or hurt? | Arya | 5:10–6:15

Our extension asks which predictions improve or worsen, beyond aggregate accuracy. We group TIGER cases by the original rank of the correct type. Most initially correct predictions stay correct, but 40 lose their first position. For ranks two through three, 218 of 273 improve. All 64 cases in ranks six through ten improve, although that group is small. Of 469 cases where the correct type is absent from the original top ten, 237 are recovered somewhere in the updated ranking. Recovery does not necessarily mean rank one. Overall, 403 Top-1 errors are fixed and 40 correct predictions are lost, for a net gain of 363. This explains why aggregate accuracy can hide regressions. We still need to validate the original rank extraction against candidate-list mutations, so we interpret the rank breakdown with that limitation.

## 13. What we learned from the replication | Vishal | 6:15–6:55

Overall, we reproduced the direction of the accuracy improvements across all three models. Component effects differ by model, and our extension reveals both recovered types and regressions. Threats include imperfect ablation isolation, missing rankings, baseline differences and possible environment variation. Replication taught us that pinned dependencies, exact experimental configurations and persistent checkpoints matter. An additional prediction model and another static checker are future work. Thank you.
