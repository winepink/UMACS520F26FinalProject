"""Build the editable US-letter report after recover_results.py and generate_figures.py."""
import csv
import json
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH

root = Path(__file__).resolve().parents[1]
def rows(name):
    with (root/"results"/(name+".csv")).open() as f:
        return list(csv.DictReader(f))
doc=Document()
section=doc.sections[0]
section.page_width,section.page_height=Inches(8.5),Inches(11)
section.left_margin=section.right_margin=section.top_margin=section.bottom_margin=Inches(1)
normal=doc.styles["Normal"]
normal.font.name="Cambria"
normal.font.size=Pt(11)
normal.paragraph_format.space_after=Pt(6)
normal.paragraph_format.line_spacing=1.1
for name,size in [("Title",23),("Heading 1",15),("Heading 2",12)]:
    s=doc.styles[name]
    s.font.name="Calibri"
    s.font.size=Pt(size)
    s.font.color.rgb=RGBColor.from_string("173C51")
    s.paragraph_format.space_before=Pt(7)
    s.paragraph_format.space_after=Pt(4)
footer=section.footer.paragraphs[0]
footer.alignment=WD_ALIGN_PARAGRAPH.RIGHT
footer.add_run("Team VAS     •     ").font.size=Pt(9)
field=OxmlElement("w:fldSimple")
field.set(qn("w:instr"),"PAGE")
footer._p.append(field)
p=doc.add_paragraph
h=doc.add_heading
def caption(s):
    par=p()
    run=par.add_run(s)
    run.italic=True
    run.font.size=Pt(9.5)
def table(headers,data,widths):
    t=doc.add_table(rows=0,cols=len(headers))
    t.autofit=False
    for col,w in zip(t.columns,widths):
        col.width=Inches(w)
    for i,row in enumerate([headers,*data]):
        for j,(cell,val) in enumerate(zip(t.add_row().cells,row)):
            cell.width=Inches(widths[j])
            par=cell.paragraphs[0]
            par.paragraph_format.space_after=Pt(3)
            par.paragraph_format.space_before=Pt(3)
            run=par.add_run(str(val));run.font.name="Calibri";run.font.size=Pt(10);run.bold=i==0
            if i==0 or i%2:
                fill=OxmlElement("w:shd");fill.set(qn("w:fill"),"DAE8F0" if i==0 else "F2F5F7")
                cell._tc.get_or_add_tcPr().append(fill)
h("When Does TypeCare Fix a Wrong Type Prediction?",0)
p("Sricharan Ramesh, Arya Krishnan and Vishal Hanuman\nUniversity of Massachusetts Amherst  •  CS 520  •  December 2026")
h("1   Introduction",1)
p("A Python editor can offer several plausible annotations for a missing return type. For a developer who accepts the first suggestion, moving the correct answer from fifth to second still leaves the job unfinished. Moving an already correct answer down costs the developer a working suggestion. These two outcomes are easy to miss in a single accuracy score.")
p("We replicated the exact-match evaluation and component study in TypeCare [1]. We ask three questions. RQ1: Do its accuracy gains reproduce for TIGER, TypeGen and TypeT5? RQ2: Which component accounts for the gains in each model? RQ3: For TIGER, how does the outcome depend on the correct type’s starting position, and how often does refinement displace a correct first choice?")
p("First-choice accuracy rose for all three models. TIGER gained about 13.5 percentage points, TypeGen gained 4.4, and TypeT5 gained 8.68 per annotation. The best component setting varied: on TypeGen, augmentation alone beat the combined configuration by 6.36 points. For TIGER, 403 first choices became correct and 40 became incorrect. Recovery was hardest when the answer began outside the first ten: only 20.7% of those cases finished first.")
h("2   Background and related work",1)
p("TIGER generates candidates and ranks them alongside visible project types using learned similarity [2]. TypeGen uses examples and code slices to prompt a language model [3]. TypeT5 treats missing annotations as a code-infilling problem, using static analysis to bring caller and callee context into the prediction [4]. These approaches produce different lists even when the desired output is the same kind of annotation.")
p("TypeCare [1] operates on those lists. Re-ranking uses checker feedback and contextual similarity to prioritize candidates. Augmentation brings additional types into consideration. A better ordering can rescue a type already on the list. Recovering a genuinely absent type requires an additional candidate. The paper compares accuracy by annotation position and type category. Our extension follows individual predictions grouped by their initial rank, so a gain for one example cannot hide a loss for another.")
h("3   Replication",1).paragraph_format.page_break_before=True
h("3.1   Methodology",2)
p("We reproduced the exact-match portions of Tables 3 and 4 and the component comparison in Table 7 of Oh and Oh [1]. For TIGER and TypeGen, ManyTypes4Py supplied 2,687 targets each. BetterTypes4Py supplied 7,293 TypeT5 signatures, containing 15,224 annotated parameters and returns. We applied the released post-processor to saved predictions, similarity models and Pyright diagnostics. We did not retrain the prediction models.")
p("The Colab runner created a separate Python 3.10 environment, installed TypeT5 as an editable dependency, and mapped analysis classes when reading released pickles. It checked source paths, including a src/ fallback. An early TypeT5 component run stopped on mismatched path keys. Normalizing the repository-relative paths let the runner compare repository, file, function and parameter identities before scoring. Matching identities still left small differences in baseline accuracy.")
p("A Top-k hit requires an exact match among the first k candidates, for k = 1, 3 or 5. A signature hit requires a whole matching candidate signature. We used all targets in each denominator. TIGER produced 2,687 rankings and TypeGen produced 2,636. The other 51 TypeGen cases count as misses after processing. TypeT5 produced 7,293 signature rankings. Our reference calculations use the released outputs. We compare those separately with the rounded values in the publication.")
h("3.2   Results",2)
main=rows("replication")
def triple(group,key,precision):
    return " / ".join(f"{float(r[key]):.{precision}f}" for r in group)
summary=[]
for name in dict.fromkeys(r["model"] for r in main):
    group=[r for r in main if r["model"]==name]
    prec=2 if "TypeT5" in name else 1
    for prefix,lab in [("released","Release"),("our","Rerun")]:
        summary.append([name,lab,triple(group,prefix+"_before",prec),triple(group,prefix+"_after",prec)])
table(["Evaluation unit","Source","Before (%)","After (%)"],summary,[1.55,.75,2.1,2.1])
caption("Table 1. Exact match at Top-1 / Top-3 / Top-5. Display precision follows the saved notebook tables.")
p("TIGER’s rerun exceeded the release at every cutoff. TypeGen finished 3.8 points below the release at Top-1 but above it at Top-3 and Top-5. A longer candidate list therefore gave a different impression of replication success than the first suggestion alone.")
h("Replication results across evaluation units",2).paragraph_format.page_break_before=True
doc.add_picture(str(root/"results/top1.png"),width=Inches(6.5))
caption("Figure 1. First-choice accuracy in the main reruns. The two TypeT5 rows score the same functions at different levels.")
p("TypeT5 gained more at the signature level (+13.86 points) than at the annotation level (+8.68). Its final Top-1 values were 72.96% and 80.04%, respectively. The paper reports 74.5% and 81.0%. The release differs slightly from the printed annotation scores, particularly at Top-1 and Top-3. Even before refinement our annotation Top-3/5 baselines were 0.18/0.22 points higher than the release. We retained the observed baselines.")
h("Component comparison",2)
p("ReRank enabled static analysis and context scoring. Augment enabled context candidates alone. Both enabled all three. Static classification, static-only mode and caching were disabled in the ablation runner. These public switches approximate Table 7. Return-type adjustment can remain active during ReRank, and candidate insertion can affect ordering during Augment.")
abl=rows("ablation")
comp=[]
for key in dict.fromkeys((r["model"],r["configuration"]) for r in abl):
    g=[r for r in abl if (r["model"],r["configuration"])==key]
    comp.append([key[0].replace("Tiger","TIGER"),key[1],triple(g,"paper",1),triple(g,"observed",2)])
table(["Model","Setting","Paper (%)","Our result (%)"],comp,[.85,1.25,2.1,2.3])
caption("Table 2. Table 7 comparison [1], in Top-1 / Top-3 / Top-5 order. Eight settings ran separately. TypeT5 Both reuses the earlier main replication after an interruption. Environment equivalence is unverified.")
p("Both led TIGER at Top-1, while Augment led at Top-3 and Top-5. For TypeGen, ReRank fell from 65.39% to 64.76% at Top-1. Augment reached 76.18%, ahead of Both at 69.82%. The main TypeGen run reached 69.78% before display rounding. Across TypeT5’s nine comparison values the largest absolute gap from the paper was 0.96 points, in the reused entry.")
h("4   Extension",1).paragraph_format.page_break_before=True
h("4.1   Methodology",2)
p("The paper groups types by category, including parameterized and user-defined types. We instead ask what a developer would have seen before and after refinement. On the same 2,687 TIGER targets we paired the first position of a correct candidate in the original top ten with its position in the updated ranking. We used five starting-rank groups. Missing ranks sort after any finite rank. An absent answer that appears anywhere counts as improved, even when another answer stays first.")
p("The historical code reconstructs the initial order as candidate indices zero through nine (or the end of a shorter list) after calling the post-processor. It uses the problem’s correct-index list for both scores. These rank groups therefore rely on the original candidate indices retaining their meaning. Their first-choice totals agree with the main table, but that aggregate check cannot establish per-example identity. The raw rankings and an independent pre-processing snapshot were unavailable for this audit.")
h("4.2   Results",2)
ranks=rows("difficulty")
table(["Starting position","Cases","Up","Same","Down","First after"],[[r[k] for k in r] for r in ranks],[1.55,.8,.75,.85,.85,1.7])
caption("Table 3. TIGER outcomes by reconstructed starting rank. The last column is the share of the entire row ending at rank one.")
p("Among the 273 cases starting second or third, 218 moved up and 74.0% ended first. All 64 cases starting sixth through tenth improved, but only 87.5% ended first. The small group size matters when comparing that rate with neighboring rows. Among the 469 cases missing from the original top ten, 237 became visible somewhere in the final ranking. Only 20.7% of the 469 reached first place.")
stats=json.loads((root/"results/paired.json").read_text())
p(f"Of 1,822 originally correct first choices, 1,782 stayed correct. The 403 fixes and 40 losses gave a net gain of 363/2,687, or 13.51 points. Conditional on the 443 discordant pairs, a two-sided exact binomial test of equally likely gains and losses gives p = {stats['two_sided_exact_p']:.2e}. This measures imbalance under an independence assumption. Several functions can come from one repository, so we interpret the counts and effect size as the primary result.")
h("5   Discussion and threats to validity",1).paragraph_format.page_break_before=True
p("The practical choice depends on what the user sees. TIGER’s combined setting gave the best first suggestion, yet the augmentation-only setting placed more correct answers in the first five. TypeGen showed an even larger disagreement with the paper: the published combined setting led at Top-1, while our combined setting trailed augmentation alone. A one-point rounding convention cannot explain a six-point reversal. Without a trace of which candidates were inserted, displaced or rescored, we cannot attribute it to one internal step.")
p("Eight component summaries were recovered from saved execution logs after Colab storage was lost. We checked each recovered score against the corresponding completion output. The independent TypeT5 Both attempt started but never produced a recorded result. Reusing the full run answers how both components performed together in that environment, but it gives no independent estimate of repeatability under the ablation runner.")
p("Benchmark identity checks reduce the chance that differences arise from evaluating different functions. They cannot fix candidate-level differences, dependency drift or shared code paths across component settings. The historical setup cloned moving branches, and some dependencies were unpinned. We observed small differences between separate runs. We have no controlled version or seed comparison that would explain them.")
p("The extension covers TIGER on one benchmark. Starting rank measures candidate-list difficulty and can vary by model even for the same annotation. Missing-from-ten pools answers at deeper positions with genuinely new candidates. We cannot infer which individual recoveries required augmentation. An independent pass would freeze candidate strings, their indices and accepted ground truths before refinement, then compare paired outcomes and uncertainty by repository.")
h("6   Conclusion and lessons learned",1)
p("We reproduced the direction of the paper’s main accuracy gains across all three models. The component ordering proved less stable, especially for TypeGen. Our extension found a concrete cost alongside the TIGER benefit: 403 first choices were repaired and 40 were lost. A recovered candidate also need not become a useful first suggestion.")
p("Released predictions and checker diagnostics made full-benchmark evaluation feasible without training models. Matching old pickles to the current code and recovering results after runtime loss took more work than computing the final tables. A versioned Table 7 command, locked dependencies and immutable per-example before/after exports would make the comparison easier to repeat. We would next trace the TypeGen reversals and replicate the rank analysis across repositories. A new model or a different checker would be a separate experiment.")
h("References",1).paragraph_format.page_break_before=True
for ref in [
"[1] Wonseok Oh and Hakjoo Oh. TypeCare: Boosting Python Type Inference Models via Context-Aware Re-Ranking and Augmentation. ICSE, 2026. https://doi.org/10.1145/3744916.3773213",
"[2] Chong Wang, Jian Zhang, Yiling Lou, Mingwei Liu, Weisong Sun, Yang Liu and Xin Peng. TIGER: A Generating-Then-Ranking Framework for Practical Python Type Inference. ICSE, 2025. https://arxiv.org/abs/2407.02095",
"[3] Yun Peng, Chaozheng Wang, Wenxuan Wang, Cuiyun Gao and Michael R. Lyu. Generative Type Inference for Python. ASE, 2023. https://doi.org/10.1109/ASE56229.2023.00031",
"[4] Jiayi Wei, Greg Durrett and Isil Dillig. TypeT5: Seq2seq Type Inference using Static Analysis. ICLR, 2023. https://openreview.net/forum?id=4TyNEhI2GdN"]:
    p(ref)
doc.core_properties.author="Team VAS"
doc.core_properties.title="When Does TypeCare Fix a Wrong Type Prediction?"
(root.parent/"editable").mkdir(exist_ok=True)
doc.save(root.parent/"editable/report.docx")
