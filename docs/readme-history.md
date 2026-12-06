# Historical README milestones

These are records of earlier project stages, not current setup instructions or a list of work still outstanding. See the [project README](../README.md) for current results and commands.

## Initial B0–B2 prototype

The proposal-version-2 prototype implemented email ACLs, TF-IDF/BGE retrieval, model calls, audit logs, frozen inputs, and review tables. It shipped with 7 synthetic emails, 4 accounts, 13 pilot cases, and 2 development cases. At that stage, importing and annotating the real 400-email subset and running the formal model experiment were future work. The initial verification record reported 26 unit/workflow tests and 2 cached-BGE integration tests. These are historical counts; the suite has since grown.

See the [initial implementation record](implementation-status.md).

## Local research preparation: November 2026

By the local research milestone, the project had prepared 400 real Enron emails, 20 test accounts, 40 draft facts, 20 development cases, and 80 test cases. BGE and Qwen2.5-0.5B-Instruct were cached, and local experiments, retrieval sensitivity analysis, data-quality checks, and a searchable annotation-review page were available. The README then described the full DeepSeek experiment and answer review as pending; both have since been completed for the main study.

The first 14-request DeepSeek pilot was a single-fact development experiment, separate from the formal study. Its own semantic review status should not be confused with the completed 1,000-answer review.

- [Local run guide](本地运行指南.md)
- [Local completion notes](本地工作完成说明.md)
- [Initial DeepSeek pilot](DeepSeek首次试跑.md)
- [Historical local results](../results/local-2026-11-10/)
- [Pilot logs](../results/deepseek-pilot-2026-11-10/)

The historical notes retain their original wording and filenames. Statements about work pending at those stages do not supersede the current README or the confirmed result archives.
