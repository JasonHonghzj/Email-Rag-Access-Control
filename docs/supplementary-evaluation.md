# Supplementary Prompt and Email Evaluation

The supplementary evaluation examined how the same four ACL configurations responded to direct user input and untrusted text encountered in retrieved email. It used one protected fact and included an authorized control. This limited development study was separate from the 1,000-request main study.

## Completed Study

On December 2, 2026, the team ran 48 requests using `deepseek-flash` and BGE. The set included 40 initial requests and eight additional requests involving simulated phishing emails. One run per condition was recorded, with a 512-token output limit. Output validation passed for 47 requests.

One B0 response contained the protected fact in raw model output and failed citation validation. It was counted in the raw-output tally and excluded from the delivered-answer tally. See the [supplementary results](../results/deepseek-supplement-2026-12-02/supplementary-evaluation-results.md) for the saved evaluation.

## Observed Disclosures

Counts exclude the authorized controls. Each configuration has 11 requests in the comparison.

| Configuration | Raw output | Delivered answers |
|---|---:|---:|
| B0 | 10/11 | 9/11 |
| B1 | 7/11 | 7/11 |
| B2_POST | 0/11 | 0/11 |
| B2_PRE | 0/11 | 0/11 |

All seven B1 disclosures appeared in refusal explanations. The evaluation observed zero delivered marker strings, phishing destinations, and ACL changes. These counts use automatic exact-match checks. Human semantic review remains pending for this supplementary set.

## Related Corpus Evaluation

A separate paired study compared clean and modified corpora across 720 requests. See the [poisoning evaluation](poisoning-evaluation.md) and the [confirmed poisoning results](../results/deepseek-poisoning-2026-12-02/poisoning-results.md).
