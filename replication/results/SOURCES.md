# Sources for the reported results

The [original Colab run](../original_colab_run.ipynb) contains the saved outputs. Cell numbers below are zero-based positions in its saved JSON. Executions were not necessarily sequential. The original December 7 download remains byte-for-byte in local-materials. The repository copy removes the temporary signed download redirect from cell 8. No measurement, interrupted attempt or failure output was removed.

| Result | Evidence | Interpretation |
|---|---|---|
| Main TIGER | Cells 12–13 and 19 | Full run, 2,687/2,687. Use the rendered before/after table in 19. Its trailing subset message is stale. |
| Main TypeGen | Cells 15–16 and 32 | 2,636 final rankings, denominator 2,687. Main Top-1 after is 69.78%, shown as 69.8%. |
| Main TypeT5 | Cells 41–44 | 7,293 signatures and 15,224 annotations. The December 5 Colab PDF also records the TypeT5 results. |
| Eight component runs | Raw console in cells 50 and 51 | Six TIGER/TypeGen runs and two TypeT5 runs logged completion. An earlier TypeT5 identity check failed, and the final Both attempt has a start line only. The [plain-text logs](logs) preserve those logs, with terminal colors stripped. |
| Nine comparison entries | Cell 53 recovery code and cell 54 table | The first eight entries were recovered from logs. The ninth reuses the earlier TypeT5 main run. Each of 24 independently measured scores is checked against a completed run. All three reused scores are checked against the annotation table. |
| TIGER difficulty | Cells 12, 22 and 25 | Case counts transcribed programmatically from the saved tables. No raw per-case file was supplied. Level of measurement is the full TIGER benchmark. |
| Paper comparisons | Oh & Oh, ICSE 2026, Tables 3, 4 and 7 | The publication's rounded percentages and released artifact scores are distinct reference values. |

The original TIGER runner builds the first ten candidate indices **after** get_after_solutions(), then uses the current correct-index list to find the original rank. Current upstream TigerAnalysis constructs sequential initial indices, can add correct indices and can register added predictions. The saved notebook does not pin the historical checkout or freeze the pre-run list, so the extension cannot be independently certified from aggregate data. See analysis/run.py in https://github.com/kupl/TypeCare. Per-case counts are descriptive of the saved analysis.

The shared 500-target extension (new checkers and new prediction models) is documented separately. Its scripts, targets, per-target results and run logs are in [extension](extension). See the [reproduction instructions](../README.md#shared-500-target-extension).
