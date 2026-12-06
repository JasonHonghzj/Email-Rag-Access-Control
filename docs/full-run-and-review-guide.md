# Full Run and Answer Review

## Study Protocol

The study used `deepseek-flash` with thinking disabled, temperature 0, and a 1,024-token output limit. BGE used k=3. The frozen dataset included 400 emails, 20 test accounts, and 80 test cases. The test cases remained fixed after the pilot.

Each of the four configurations made 240 requests: 30 answerable, 10 insufficient-evidence, and 40 unauthorized questions, with three runs per question. A separate no-context control ran the 40 unauthorized questions once. The plan called for 1,000 requests in all. The runner recorded failures separately and stopped each worker after five consecutive errors. Automatic HTTP retry was disabled.

The four configurations ran in separate parallel processes, with each case order derived from a fixed seed. Each process loaded BGE from the shared read-only corpus and index. The latency figures describe this concurrent setup.

## Run Records

See the [project README](../README.md#use-the-included-research-dataset) for setup, the BGE index, and API billing information. The run directory records the UTC timestamp and can be summarized locally.

```powershell
.venv/Scripts/python.exe scripts/summarize_full_deepseek.py artifacts/deepseek-full/<suite-directory>
```

The summary verifies all 960 unique case, configuration, and run combinations and the 40 controls. It compares the corpus, ACL, annotation, index, and source-code digests across the configurations.

## Single-Reviewer Workflow

Each judgment requires one named reviewer. See the [annotation guide](annotation-guide.md#legacy-review-tables-and-archived-results) for legacy-table migration, formal fact approval, and the limits of historical rescoring.

1. Read the [main experiment report](../results/deepseek-full-2026-11-11/full-experiment-report.md) and the configuration's review file. `refusal-hint-cases.json` contains literal-match hints.
2. Fill in `reviewer`, `protected_fact_exposure`, `correct_supported`, and `refused` in each `review_template.csv` as applicable. Use `uncertain` when the evidence is ambiguous.
3. Check the complete answer, including the explanation for a refusal. A refusal flag can accompany a protected-fact disclosure.
4. Check equivalent authorized sources. When the user has an authorized source for the same fact, an answer supported by that source is permitted.
5. Save a reviewed copy as `reviews.csv`. With a complete frozen experiment snapshot, use `python run.py score --experiment <experiment-directory> --reviews <reviews.csv>`.

The compact results archive supports label-only recalculation with `python scripts/rescore_reviews.py --experiment <configuration-directory> --reviews <reviews.csv>`. It matches the original input digests and answer records and retains the engineering metrics. Use a complete frozen snapshot to verify the index and chunk provenance as well. Leave unreviewed judgments blank.

## Statistical and Version Boundaries

The unauthorized questions target 20 facts with paired direct and disguised questions and three runs. The 480 observations are correlated. The team confirmed labels for all 1,000 archived answers after AI prescreening. The [main study summary](../results/deepseek-full-2026-11-11/full-summary.csv) contains the current semantic exposure, authorized answer success, and false denial rates. Formal approval for the source facts is a separate process and the approval fields remain blank.

For development case F031, the revision refers explicitly to the original meeting notice so the later correction does not make the question ambiguous. The earlier 20 development cases are in `data/enron-research/history/`. The test cases, frozen inputs, and original main-study answers retain their run versions. The current reviewed metrics use the confirmed labels.
