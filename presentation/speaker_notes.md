# When does TypeCare fix a wrong type prediction?

Seven-minute rehearsal script. Suggested speaking order, subject to team confirmation. The times include handoffs. Aim to finish the last sentence a few seconds early.

## 1. Problem | Arya | 0:00–0:38

If your editor offers five possible types for a missing annotation, the correct type might already be on the list. Moving it to the top would save you work. But what happens when the first suggestion was right to begin with? We replicated the TypeCare paper by Oh and Oh. We asked whether its gains hold across three models, which components help, and which TIGER predictions change. All three models gained accuracy, but the averages hid both fixes and regressions.

## 2. Design | Arya | 0:38–1:24

We started where the original prediction models finish. We took their saved candidates, the benchmark source code, the authors’ similarity models and saved Pyright diagnostics. TypeCare uses that context to change the order and suggest additional types. TIGER and TypeGen each cover 2,687 problems. TypeT5 uses a different benchmark, so we evaluated it separately. Our metric is exact match. Top three means that at least one of the first three suggestions matches the benchmark answer. We compared each run with the authors’ released output, and compared the component runs with the published ablation table.

## 3. TIGER | Arya | 1:24–2:02

TIGER is the clearest gain. We got a final ranking for every problem. Both runs start at about 68 percent Top one. The authors’ released result ends at 78 percent and ours ends just above 81. The advantage also shows up at the longer cutoffs. That reproduces the direction, while leaving a difference of about three points at the first suggestion. We kept that difference visible. Sricharan will show why the same comparison looks different for TypeGen.

## 4. TypeGen | Sricharan | 2:02–2:46

With TypeGen, the first suggestion improved from 65.4 to 69.8 percent. That’s a real gain on this benchmark, although smaller than the released gain. At the third and fifth suggestions, our run actually finished above the release. One detail matters here. TypeCare returned a ranking for 2,636 of the 2,687 problems. We counted the other 51 as misses after processing, so both runs use the same denominator. If we had dropped them, the reported accuracy would make the system look better precisely because it failed to give an answer.

## 5. TypeT5 annotations | Sricharan | 2:46–3:24

For TypeT5 we first counted each parameter or return type separately. Across 15,224 annotations, the first suggestion improved from 71.36 to 80.04 percent. The released result was 80.91. Matching the benchmark took some care because one loader kept a source directory prefix that another dropped. After normalizing the paths we matched the function identities, but the starting Top three and Top five values still differed slightly. That’s why we report both starting points.

## 6. TypeT5 signatures | Sricharan | 3:24–3:55

Now each observation is a whole function. To count as correct, all its annotated positions have to match in the same candidate signature. That is a harder target. Of the 7,293 functions, the share correct on the first suggestion rose from about 59 to 73 percent. The published figure after processing was 74.5. So the improvement survives the stricter test. Vishal will take us through the cases behind those averages.

## 7. Prediction difficulty | Vishal | 3:55–5:01

For our extension we grouped TIGER examples by where the correct answer started. Look at the first row. Of 1,822 first choices that were already correct, 40 were lost. Now look at the last row. The correct type was missing from the first ten choices in 469 cases. It appeared in the updated ranking in 237 of them, but only about one in five of the 469 ended at rank one. Those are different outcomes for someone using autocomplete. Overall, 403 wrong first choices became correct and 40 went the other way. That explains the net gain of 363. One limitation is that the notebook reconstructed the initial ranks after processing. The counts agree with baseline accuracy, but we lack the original per-example snapshots to rule out changes in candidate indexing.

## 8. Components | Vishal | 5:01–6:15

The paper asks what happens when you turn each component on by itself. Our biggest departure is TypeGen. Augmentation alone reached 76.18 percent Top one. Turning both components on gave 69.82, more than six points lower. Re-ranking alone even fell below the starting accuracy. TIGER behaved differently. Both components together gave it the best first suggestion, while augmentation alone led at the longer cutoffs. For TypeT5, each comparison is within one point of the published value. There are two qualifications. We approximated the paper’s configurations with public code switches, which still share some processing. And we completed eight independent runs. The last TypeT5 run was interrupted, so the Both entry uses the earlier full replication. We can describe the differences, but these runs cannot tell us exactly why re-ranking hurt TypeGen.

## 9. Conclusions | Vishal | 6:15–7:00

Our answer is that TypeCare helped all three models, and the choice of component mattered. The rank analysis makes the practical tradeoff visible. A tool can recover suggestions the model missed and still displace an answer a developer could already use. If we repeated the study, we’d save an immutable candidate list before processing and checkpoint every completed configuration outside Colab. A released ablation command and a pinned environment would also make comparisons easier. The next question we’d test is whether those TypeGen losses cluster in particular repositories or kinds of annotations.
