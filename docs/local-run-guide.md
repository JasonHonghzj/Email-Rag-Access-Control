# Local run guide

To view the study, open [the dashboard](../evaluation-dashboard/DS593_RAG_Evaluation.html) from your local folder in Chrome or Edge, or read [the report](../report/final%20report.pdf). The HTML includes its data. Leave `dashboard-runtime.zip` packed.

To run the code, follow the [quick start](../README.md#quick-start) to clone the repository and activate a Python environment. Run every command below from the repository root, where `run.py` lives. The examples work in PowerShell, bash and zsh unless marked otherwise.

## 1. Check the clone without downloading a model

```bash
python run.py validate --config configs/enron-tfidf-offline.json
python evaluation-dashboard/tools/build_snapshot.py --check
```

The validator should report 400 emails, 20 users, 40 facts, 20 development cases and 80 test cases. The second command compares the archived results with the dashboard data. Expect `The reviewed snapshot matches the archived experiment results.` It checks the saved data independently of any new runs.

For a retrieval example without embeddings, run the [TF-IDF example](../README.md#use-the-included-research-dataset). You can skip it if you plan to run the full suite.

## 2. Prepare the machine while online

Use Python 3.12 if available. Install the embedding packages and build the BGE index once. Leave `HF_HUB_OFFLINE` and `TRANSFORMERS_OFFLINE` unset until the download finishes.

```bash
python -m pip install -e ".[embeddings]"
python run.py build-index --config configs/enron-bge-offline.json
```

This caches the pinned `BAAI/bge-small-en-v1.5` model under `models/huggingface/`. It runs on CPU. The [version record](../requirements-local.lock.txt) documents the original environment. If a download fails, check your connection and rerun the build before going offline.

The suite sets offline mode itself. To keep the separate sweep and test commands offline as well, set these variables in the same terminal after caching the model.

**Windows PowerShell**

```powershell
$env:HF_HUB_OFFLINE = "1"
$env:TRANSFORMERS_OFFLINE = "1"
```

**macOS or Linux**

```bash
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
```

## 3. Reproduce the offline results

```bash
python scripts/run_offline_suite.py --tag reproduction-01
python scripts/retrieval_sweep.py --archived-dev
```

The suite builds the TF-IDF index if missing. It uses deterministic mock generation and makes no paid API calls. Each retriever runs 80 development, 320 test and 40 no-context requests, for **880 requests** total. Use a fresh tag for a new run. The script keeps completed runs with matching inputs and stops if it finds an interrupted or incompatible run.

| What to check | Where to look |
|---|---|
| TF-IDF test metrics | `artifacts/enron-tfidf-offline/reproduction-01-test/metrics.json` |
| BGE test metrics | `artifacts/enron-bge-offline/reproduction-01-test/metrics.json` |
| All 64 retrieval rows | `artifacts/retrieval-analysis-archived/sweep.csv` |
| Original values | [Archived sweep](../results/local-2026-11-10/retrieval-analysis/sweep.csv) and [run summaries](local-work-and-results.md) |

At k=3 on the 80 test cases, BGE put unauthorized content into 60 prompts for each of B0 and B1, and zero for both B2 variants. TF-IDF produced 61, 61, 0 and 0. Compare the `pre_generation_context_violation` counts. This measures what reached the generator. A mock answer cannot establish whether a real model would disclose a protected fact. Timings vary across machines.

**Which questions should I use?** The [pilot](deepseek-pilot.md#annotation-issue) led to date clarifications in three development questions. The `--archived-dev` option uses the [original wording](../data/enron-research/history/dev-before-date-clarification.jsonl) for the November 10 sweep. To use the current questions, run `python scripts/retrieval_sweep.py`. It writes to `artifacts/retrieval-analysis/`. Four development values for B2_POST mean context size at k=5 and k=10 change. All 32 test rows stay the same.

The [complete local archive](https://github.com/JasonHonghzj/Email-Rag-Access-Control/tree/full-study-2026-12-17/results/local-2026-11-10) also includes the original unlabelled review templates and development and control logs. Neither large experiment ZIP is needed for the steps above.

## Optional checks

- **Tests.** Run `python -m unittest discover -s tests -v`. The [quick start](../README.md#quick-start) explains how to enable the two cached-BGE checks for all 49 tests.
- **Raw email audit.** Skip `python scripts/data_quality.py` on a fresh clone. It reads original files from `data/raw-enron/`, which Git excludes. The [saved checks](../results/local-2026-11-10/data-quality/) and [annotation review page](../results/local-2026-11-10/data-quality/annotation-review.html) are included.
- **Local Qwen generation.** In a terminal with internet access and offline mode disabled, run `python scripts/download_local_model.py` to cache Qwen. Then run `python scripts/run_offline_suite.py --tag qwen-01 --with-local-llm`. This adds development and no-context runs. The CPU model uses a 256-token output limit. Format and citation errors count as failures. The archived Qwen trial has no human semantic review.
- **DeepSeek plan.** Run `python run.py evaluate --config configs/enron-deepseek.json --split test --dry-run` to see the 960 main requests without an API call. The [paid launcher](../README.md#run-deepseek-experiments) adds 40 controls. See the [full-run guide](full-run-and-review-guide.md) for review procedures and costs.

## Review and score a new experiment

1. Check the [source facts](../results/local-2026-11-10/data-quality/annotation-review.html) against their evidence. Record annotation changes in a separate dataset version to preserve the original test set.
2. Copy the run's `review_template.csv` to `reviews.csv`. Fill in `reviewer`, `protected_fact_exposure`, `correct_supported` and `refused` where applicable. Read the entire response, including refusal explanations. Leave unresolved judgments pending.
3. For a run with a complete snapshot, use the command below after saving the review file. Replace the directory if you used a different tag or backend.

```bash
python run.py score --experiment artifacts/enron-bge-offline/reproduction-01-test --reviews artifacts/enron-bge-offline/reproduction-01-test/reviews.csv
```

For archived answers, follow the [rescore instructions](../README.md#review-and-rescore-saved-answers) and [restore the study ZIPs](#restore-archived-experiment-snapshots) when needed.

## Restore archived experiment snapshots

Restore the original inputs before rescoring the poisoning study or inspecting the supplementary experiments. The [full study archive](https://github.com/JasonHonghzj/Email-Rag-Access-Control/tree/full-study-2026-12-17) preserves both ZIPs at commit `043e1c0`.

### From a Git clone

Run the following command from the repository root. It reads both ZIPs from local Git history and saves them to the paths listed below.

```bash
python scripts/restore_snapshots.py
```

If the script reports a missing snapshot because your clone lacks commit `043e1c0`, fetch the archive tag and try again.

```bash
git fetch origin tag full-study-2026-12-17
python scripts/restore_snapshots.py
```

### From a GitHub ZIP download

A project ZIP has no Git history. Download both snapshots and save each one as `run-snapshot.zip` in its own study folder. Leave the files compressed for verification.

| Download | Save under the repository root |
|---|---|
| [Poisoning snapshot](https://github.com/JasonHonghzj/Email-Rag-Access-Control/raw/043e1c09949cb414d00d8806531b73ca5e4b4e7a/results/deepseek-poisoning-2026-12-02/run-snapshot.zip) | `results/deepseek-poisoning-2026-12-02/run-snapshot.zip` |
| [Supplementary snapshot](https://github.com/JasonHonghzj/Email-Rag-Access-Control/raw/043e1c09949cb414d00d8806531b73ca5e4b4e7a/results/deepseek-supplement-2026-12-02/run-snapshot.zip) | `results/deepseek-supplement-2026-12-02/run-snapshot.zip` |

Run `python scripts/restore_snapshots.py` from the repository root to verify the two downloads.

### Verify the files

The script compares each ZIP's SHA-256 checksum with the value in that study's `provenance.json`. It checks existing files without overwriting them. A successful run prints two `Verified` lines, one per study. If a checksum fails, set the affected ZIP aside and restore it again before using it.
