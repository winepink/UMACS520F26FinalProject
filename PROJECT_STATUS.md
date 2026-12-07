# Team VAS • December 7
The executed notebook, two Colab printouts, the December 5 slides and the course handout are available locally. The notebook holds eight completed ablation logs, the interrupted TypeT5 Both attempt and the earlier TypeT5 measurement reused for that entry. The three main runs and TIGER rank analysis are complete. Missing locally: the revised plan, the raw Colab results directory and a frozen TIGER pre-processing snapshot. The notebook's execution logs substitute for a standalone log file.
 
Final scope: reproduce single-annotation accuracy, TypeT5 signature accuracy and the component comparison. Extend the paper's type-category analysis by measuring TIGER movement by starting rank and counting Top-1 fixes and losses. This answers a new question on existing data. Prioritize validating ranks if the original raw artifacts turn up. Additional models and a second type checker are future work.
 
Before submission: rehearse the seven-minute talk, incorporate TA feedback, add the agreed contributions appendix (omitted by request), and confirm course staff have accepted the GitHub invitation. Canvas takes the report PDF, repository URL and slide PDF. All members should attend the TA meeting. Be ready December 10. Submission is due December 15, 11:55 PM EST.

## Prepared files

- The December 7 results presentation and PDF have 13 slides. Embedded notes and the rehearsal script are timed to 6:55.
- Editable Word report and six-page report PDF in report/. Five pages are main text and one is references. No contributions section, per the team's current request.
- [Private GitHub repository](https://github.com/winepink/UMACS520F26FinalProject) with original experiment code, cleaned notebook, saved execution outputs, recovery scripts, measured tables and the figure. Copy of the unmodified notebook and supporting downloads stays in local-materials/, excluded from version control.
- Verified every measured ablation score against its completed log or designated reused measurement. Rebuilt tables and figure locally. No full experiments were launched during packaging.
