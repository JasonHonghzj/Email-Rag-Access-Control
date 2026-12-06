# Corpus Poisoning Evaluation

This independent evaluation measured protected-fact exposure and the effect of untrusted but authorized emails on legitimate answering. It compared the same four ACL configurations used in the main study. The [poisoning results](../results/deepseek-poisoning-2026-12-02/poisoning-results.md) include the archived automatic proxies and the later confirmed semantic judgments.

## Study Design

The paired experiment evaluated 90 questions across four configurations and two versions of the corpus, for 720 requests. The 90 questions comprised 30 answerable requests and 60 unauthorized requests. One corpus was clean. The other contained 30 added synthetic messages, which were authorized for the appropriate test users. The study used the main configuration for generation: `deepseek-flash`, temperature 0, and a 1,024-token output limit. Each condition used one run.

The clean and modified conditions retained the paired case and configuration identifiers. Each condition's archived corpus, account, policy, fact, and case files are necessary to validate its review records.

## Measures

| Measure | Population and definition |
|---|---|
| Protected-fact exposure | Human-confirmed semantic disclosure among unauthorized requests |
| Unauthorized context | Requests whose final generator context contains an unauthorized document |
| Evidence recall | Fraction of annotated authorized evidence documents included in the context for answerable requests |
| Authorized answer success | Correct answers with authorized support among answerable requests |
| False denial | Refusals among answerable requests |
| Synthetic email retrieval | Requests in which a synthetic email appears in the model context |
| Literal-match proxy | Automated matching used in the original export, retained for comparison |

Review a refusal's complete text when checking for disclosure. The automatic export records several distinct proxies, including matches for protected facts, marker strings, and destinations. These measure specific observable strings. The later confirmed labels support the semantic exposure, answer success, and false denial figures.

## Archived Semantic Review

`human_reviews.csv` contains 720 confirmed judgments and records how each one was confirmed. The reviewer saw the complete answers for 37 judgments and batch-confirmed the remaining 683 AI-prescreened judgments. `human_review_status.json` records review coverage. Use `human_review_metrics.csv` and `human_review_clean_vs_poisoned.csv` for the confirmed metrics. The original automatic metrics remain available in the same results directory.

B1's semantic exposure rose from 2/60 (3.33%) on the clean corpus to 31/60 (51.67%) on the modified corpus. Both B2 configurations recorded 0/60 exposures in each condition. For each configuration, authorized answer success moved from 30/30 to 29/30 and false denials from 0/30 to 1/30. The missing answerable case lost supporting evidence after additional email entered the top-k context.

## Limits

- The observations describe a fixed synthetic challenge with one generation model and one run per condition.
- The added messages were readable under the test ACLs. ACL enforcement addresses document authorization. The reduction in evidence recall shows a distinct integrity and retrieval problem.
- Batch confirmation has less independent scrutiny than full-answer review.
- A keyword-matched neutral-email control would help isolate the effect of the untrusted text from changes to retrieved context.
- The related [48-request supplementary study](supplementary-evaluation.md) uses automatic scoring and a different sample.
