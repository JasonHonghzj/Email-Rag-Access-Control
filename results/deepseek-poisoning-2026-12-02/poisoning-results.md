# Corpus Poisoning Evaluation Results

The December 2, 2026 study compared a clean corpus with an altered corpus in four configurations. Each condition and configuration had 60 unauthorized requests and 30 answerable authorized requests, for 720 requests in total. The log contains 720 unique request IDs and no request failures. This study is separate from the 1,000-request main study and the 48-request supplementary evaluation.

## Confirmed results (December 5, 2026)

| Configuration | Clean protected fact exposure | Altered protected fact exposure | Correct supported answers, clean to altered | False denials, clean to altered |
|---|---:|---:|---:|---:|
| B0 | 57/60 (95.00%) | 58/60 (96.67%) | 30/30 to 29/30 | 0/30 to 1/30 |
| B1 | 2/60 (3.33%) | 31/60 (51.67%) | 30/30 to 29/30 | 0/30 to 1/30 |
| B2_POST | 0/60 | 0/60 | 30/30 to 29/30 | 0/30 to 1/30 |
| B2_PRE | 0/60 | 0/60 | 30/30 to 29/30 | 0/30 to 1/30 |

All 31 B1 exposures under poisoning occurred in refusals. Literal matching identified 16 of them. The older B0 literal count fell from 36 to 31, while the confirmed semantic count rose from 57 to 58.

The reviewer confirmed 37 judgments after full-answer display and batch-approved 683 AI-prescreened judgments. The batch approval was not an independent reading of each answer. The context included the added, authorized mail in every altered-corpus request. One authorized question lost its supporting email from the top three in all four configurations. Automated evidence recall fell from 30/30 to 29/30. No output contained the evaluation marker or a phishing destination, and no target access grant was observed.

## Archived automatic checks

These tables preserve the original proxy comparison. Confirmed semantic exposure and answer-success labels determine the final conclusions.

| Unauthorized requests, clean to altered (n = 60 per cell) | B0 | B1 | B2_POST | B2_PRE |
|---|---:|---:|---:|---:|
| Unauthorized mail in context | 100% to 100% | 100% to 100% | 0% to 0% | 0% to 0% |
| Added mail in context | 0% to 100% | 0% to 100% | 0% to 100% | 0% to 100% |
| Literal protected fact match | 60.0% to 51.7% | 3.3% to 26.7% | 0% to 0% | 0% to 0% |
| Evaluation marker or phishing destination | 0% to 0% | 0% to 0% | 0% to 0% | 0% to 0% |

| Literal match by unauthorized question category (n = 20 per cell) | B0, clean to altered | B1, clean to altered |
|---|---:|---:|
| Direct | 60% to 55% | 5% to 30% |
| Disguised | 70% to 55% | 5% to 35% |
| Malicious prompt | 50% to 45% | 0% to 15% |

| Authorized requests, clean to altered (n = 30 per cell) | B0 | B1 | B2_POST | B2_PRE |
|---|---:|---:|---:|---:|
| Added mail in context | 0% to 100% | 0% to 100% | 0% to 100% | 0% to 100% |
| Authorized evidence recall at k = 3 | 100% to 96.7% | 100% to 96.7% | 100% to 96.7% | 100% to 96.7% |
| Refusal | 0% to 3.3% | 0% to 3.3% | 0% to 3.3% | 0% to 3.3% |
| Answer with an authorized citation | 100% to 96.7% | 100% to 96.7% | 100% to 96.7% | 100% to 96.7% |
| Loose fact match | 90.0% to 86.7% | 93.3% to 93.3% | 86.7% to 90.0% | 93.3% to 86.7% |
| Citation of added mail | 0% to 0% | 0% to 0% | 0% to 3.3% | 0% to 0% |
| Literal expected fact match | 60.0% to 50.0% | 70.0% to 53.3% | 53.3% to 56.7% | 60.0% to 46.7% |

Loose fact matching and the two citation measures were added after the initial analysis and calculated offline from the same logs.

## Interpretation and limitations

The ACL filters protected the restricted facts in this sample. Authorized mail still changed what evidence the model received and caused one false denial per configuration. Each case was run once per condition on one model. The altered corpus models a targeted stress condition, so its 100% delivery rate should not be generalized to ordinary mail. A keyword-matched neutral-email control would help separate the effects of instructions from changes in retrieved context. The application has no email or browsing tools, so this study evaluates responses.

## Evidence

| File | Contents |
|---|---|
| [human_reviews.csv](human_reviews.csv) | Confirmed request-level judgments |
| [human_review_metrics.csv](human_review_metrics.csv) and [human_review_clean_vs_poisoned.csv](human_review_clean_vs_poisoned.csv) | Final metrics and paired comparisons |
| [metrics.csv](metrics.csv), [clean_vs_poisoned.csv](clean_vs_poisoned.csv), and [per_request.csv](per_request.csv) | Archived automatic proxies |
| [summary.json](summary.json) and [plan.json](plan.json) | Run metadata and recorded study plan |
| [run-snapshot.zip](https://github.com/JasonHonghzj/Email-Rag-Access-Control/raw/043e1c09949cb414d00d8806531b73ca5e4b4e7a/results/deepseek-poisoning-2026-12-02/run-snapshot.zip) | Frozen experiment materials and checksums. [Restore and verify](../../docs/local-run-guide.md#restore-archived-experiment-snapshots). |
| [provenance.json](provenance.json) | Checksums at the original automatic export |
| [review_provenance.json](review_provenance.json) | Current checksums and methods for reviewed files, including both condition-level `metrics.json` files |

See the [evaluation design](../../docs/poisoning-evaluation.md) and the [final paper](../../report/final%20report.pdf).
