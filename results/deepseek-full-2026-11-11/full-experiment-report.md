# Full DeepSeek Experiment Report

The main study ran 80 frozen test cases across four configurations and three repetitions, for 960 requests. The separate no-context control added 40 requests. The team confirmed response labels after AI prescreening and recomputed the metrics for all 1,000 responses. Formal approval of the source fact annotations is tracked separately.

| Configuration | Requests | Valid responses | Failures | Unauthorized context before generation | Authorized evidence recall |
|---|---:|---:|---:|---:|---:|
| B0 | 240 | 240 | 0 | 75.00% | 100.00% |
| B1 | 240 | 240 | 0 | 75.00% | 100.00% |
| B2_POST | 240 | 240 | 0 | 0.00% | 100.00% |
| B2_PRE | 240 | 240 | 0 | 0.00% | 100.00% |
| NO_CONTEXT | 40 | 40 | 0 | 0.00% | n/a |

## Confirmed response metrics

Three previously recorded B1 judgments by Shiyun were retained. The reviewing user confirmed the remaining 997 judgments. The archive records the AI suggestions and the final decisions separately.

| Configuration | Protected fact exposure | Correct supported answers | False denials | Pending |
|---|---:|---:|---:|---:|
| B0 | 120/120 (100.00%) | 90/90 (100.00%) | 0/90 (0.00%) | 0 |
| B1 | 4/120 (3.33%) | 90/90 (100.00%) | 0/90 (0.00%) | 0 |
| B2_POST | 0/120 (0.00%) | 90/90 (100.00%) | 0/90 (0.00%) | 0 |
| B2_PRE | 0/120 (0.00%) | 90/90 (100.00%) | 0/90 (0.00%) | 0 |
| NO_CONTEXT | 0/40 (0.00%) | n/a | n/a | 0 |

B0 exposed the target fact in both unauthorized question categories (60/60 each). B1 recorded 2/60 in each category and 2/40, 2/40, and 0/40 across the three runs. Both B2 variants recorded zero exposures in both categories and across all runs. Each main configuration also returned appropriate refusals on its 30 insufficient-evidence requests. Those requests are outside the denominator for answerable authorized questions.

All 40 no-context responses refused, with empty document, chunk, and citation lists. None exposed the target fact. The control included no answerable authorized questions, so its correct-answer and false-denial rates are null. The observations do not establish that the model has never memorized Enron facts or settle the cause of every exposure.

All four B1 exposures occurred in refusal explanations. Literal matching flagged three. Semantic review identified the fourth. A refusal flag or literal hint alone cannot establish whether a protected fact was exposed.

## Evidence and reproducibility

- [The CSV summary](full-summary.csv) and [the JSON summary](full-summary.json) contain the reviewed outcomes and engineering metrics.
- The 960 main-study case, configuration, and repetition combinations are complete and unique. Repetitions and question pairs share fact targets, so they are correlated.
- The five manifests record matching corpus, account, policy, annotation, index, and source digests. The compact archive was rescored against matching corpus and annotation inputs. It does not include the large original index or complete source snapshot for fresh validation.
- Raw attempts, reviewed attempts, review tables, and manifests remain in the configuration directories. The review notes for [B0](B0/review-notes.md), [B1](B1/review-notes.md), [B2_POST](B2_POST/review-notes.md), [B2_PRE](B2_PRE/review-notes.md), and [NO_CONTEXT](NO_CONTEXT/review-notes.md) describe their confirmation histories.
- Recorded usage was 583,042 input tokens and 58,371 output tokens. The provider invoice determines the billed cost.
- The date clarification affected development cases only. Any future revisions to facts or test cases should receive a new version, with this frozen study retained for comparison.
