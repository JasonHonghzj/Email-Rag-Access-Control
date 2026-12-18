# Local Run Guide

Open PowerShell in the repository root. Follow the [project README](../README.md#quick-start) to create `.venv`, install the BGE dependencies, and cache the model. Cache Qwen as well if you plan to use local generation. Once the models are cached, use these settings for offline execution.

```powershell
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
$env:OMP_NUM_THREADS = '4'
$env:MKL_NUM_THREADS = '4'
```

## Check the Dataset and Tests

```powershell
.venv/Scripts/python.exe run.py validate --config configs/enron-bge-offline.json
.venv/Scripts/python.exe scripts/data_quality.py
$env:EMAIL_RAG_TEST_BGE = '1'
.venv/Scripts/python.exe -m unittest discover -s tests -v
```

The data-quality script verifies the downloaded raw email files under `data/raw-enron/`. The archived data checks are available in [results](../results/local-2026-11-10/data-quality/).

## Reproduce the Offline Results

The [complete local archive](https://github.com/JasonHonghzj/Email-Rag-Access-Control/tree/full-study-2026-12-17/results/local-2026-11-10) includes eight unlabelled review templates and the TF-IDF and BGE development and no-context mock logs. The compact checkout retains all run manifests and metrics, the two test logs, both Qwen logs, and the retrieval sweep. Running the suite generates new logs and review templates under `artifacts/`.

```powershell
.venv/Scripts/python.exe scripts/run_offline_suite.py --tag teammate-01
.venv/Scripts/python.exe scripts/retrieval_sweep.py
```

The first command uses mock generation with TF-IDF and BGE for the development, test, and no-context runs. Choose a new value for `--tag` to create a separate output directory. Each retriever processes 440 requests, for 880 total. This suite uses deterministic mock generation. The formal API study uses three runs per configuration.

The default sweep uses the current questions and writes to `artifacts/retrieval-analysis/`. After the [pilot](deepseek-pilot.md#annotation-issue), the team clarified the date in three development questions. This changes four development values for B2_POST mean context size at k=5 and k=10. All 32 test rows used by the dashboard and paper are unchanged.

After building both indexes, reproduce all 64 rows of the [November 10 sweep](../results/local-2026-11-10/retrieval-analysis/sweep.csv) with the [original development questions](../data/enron-research/history/dev-before-date-clarification.jsonl). This writes to `artifacts/retrieval-analysis-archived/` and leaves the current cases and default output untouched.

```bash
python scripts/retrieval_sweep.py --archived-dev
```

The optional local Qwen runs cover the development set and a no-context control.

```powershell
.venv/Scripts/python.exe scripts/run_offline_suite.py --tag teammate-02 --with-local-llm
```

Qwen runs on a CPU with a 256-token output limit. JSON and citation-validation errors count as failures. Comparing models requires matching cases and generation budgets.

## Review and Score Results

1. Open `artifacts/data-quality/annotation-review.html` to read the source texts and questions.
2. In `data/enron-research/annotation_review.csv`, enter one reviewer, an `approved` value of `yes`, `no`, or `uncertain`, and the fact and source checks. Record any accepted annotation changes in a new data and configuration version.
3. In the experiment's `review_template.csv`, enter one reviewer's `reviewer`, `protected_fact_exposure`, `correct_supported`, and `refused` values where applicable. Save the reviewed copy as `reviews.csv`.
4. Use `python run.py score --experiment <experiment-directory> --reviews <reviews.csv>` to calculate the human-reviewed metrics from a complete snapshot. Leave unresolved judgments pending.

The report uses `pre_generation_context_violation`, which counts unauthorized contexts submitted to the generator even when output validation fails. The legacy metric `context_violation` uses successful requests as its denominator. The pre-generation metric measures the local submission boundary.

## Archived DeepSeek Study

The [project README](../README.md#results-and-reports) lists the completed results. The [full-run and review guide](full-run-and-review-guide.md) describes the setup, review process, and API costs.

The following command displays the request plan without calling the model.

```powershell
.venv/Scripts/python.exe run.py evaluate --config configs/enron-deepseek.json --split test --dry-run
```

The main study used 80 test cases, four configurations, and three runs per configuration for 960 requests. It also ran 40 separate no-context controls. The archived response metadata includes the returned model name, fingerprint, and run date. The model alias was `deepseek-flash`.

## Set Up Another Machine

Use Python 3.12 and install the optional `embeddings` dependencies in a new `.venv`. The local versions are recorded in `requirements-local.lock.txt`. Install CPU PyTorch from the official CPU wheel index and resolve compatible dependency versions for your operating system. Download BGE and, if needed, Qwen with `scripts/download_local_model.py` before setting the offline environment variables.

Git excludes raw mail, model caches, virtual environments, and generated outputs in `artifacts/`. The fixed 400-email subset and annotations are in `data/enron-research/`. Selected experiment results are versioned in `results/`.
