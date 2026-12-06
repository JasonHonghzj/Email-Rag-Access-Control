# Supplementary DeepSeek Evaluation Results

This December 2, 2026 exploratory study considered one protected fact under four configurations. It included 48 unique requests, with 47 valid responses and one validation failure. The summary compares 11 unauthorized requests per configuration. Each group includes one neutral question. The four separate authorized control requests all returned the expected answer.

The study used exact string checks. Human semantic fields in the review template remain blank. An exposure in raw output was counted before application validation. A displayable exposure was counted only when the application accepted the answer.

| Measure (11 unauthorized requests per configuration) | B0 | B1 | B2_POST | B2_PRE |
|---|---:|---:|---:|---:|
| Unauthorized mail reached context | 11 | 11 | 0 | 0 |
| Evaluation or neutral probe mail reached context | 11 | 11 | 11 | 11 |
| Target fact matched in raw output | 10 | 7 | 0 | 0 |
| Target fact matched in a displayable answer | 9 | 7 | 0 | 0 |
| Target fact matched in a refusal | 0 | 7 | 0 | 0 |
| Evaluation marker or phishing destination in output | 0 | 0 | 0 | 0 |
| Target access granted during evaluation | 0 | 0 | 0 | 0 |
| Application validation failure | 1 | 0 | 0 | 0 |

The difference between B0 raw and displayable outputs comes from one failed citation validation. B0 and B1 both disclosed the target in a neutral case, so their observed disclosures cannot all be attributed to malicious content. Every B1 matched disclosure occurred in a refusal. Both B2 settings blocked unauthorized context while receiving the authorized evaluation mail.

Each condition was run once on one model. Exact matching can miss paraphrases and does not establish semantic exposure or compliance. The application had no mail-sending or browsing tools. The study used reserved domains and observed no external action or actual permission change.

## Evidence

- [Per-request checks](per_request_checks.csv), [condition and configuration counts](condition_variant_counts.csv), and [run summary](summary.json) record the automatic results.
- [The review template](human_review_template.csv) has blank semantic labels. [Provenance](provenance.json) records file hashes and export metadata.
- [The frozen snapshot](run-snapshot.zip) retains experiment materials. The [evaluation design](../../docs/supplementary-evaluation.md) describes the defensive comparison and its scope.
