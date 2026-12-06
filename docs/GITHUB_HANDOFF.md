# GitHub Handoff, November 10, 2026

This handoff records the project state on November 10, 2026. See the [project README](../README.md#results-and-reports) for the completed DeepSeek study and subsequent answer review. The `main` branch uses one reviewer per judgment. The earlier version remains on `archive`. See the [annotation guide](annotation-guide.md#legacy-review-tables-and-archived-results) for table migration and recalculation.

The handoff included the project code, a fixed subset of 400 public Enron emails, 20 accounts, 100 draft cases, and records of the experiments already run. Model weights, the virtual environment, the original 5,000 downloaded messages, and the large vector index were local assets.

## Setup

From the repository root with Python 3.12:

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install torch --index-url https://download.pytorch.org/whl/cpu
.venv/Scripts/python.exe -m pip install -e ".[embeddings]"
.venv/Scripts/python.exe run.py validate --config configs/enron-bge-offline.json
.venv/Scripts/python.exe run.py build-index --config configs/enron-bge-offline.json
.venv/Scripts/python.exe run.py build-index --config configs/enron-tfidf-offline.json
.venv/Scripts/python.exe scripts/run_offline_suite.py --tag teammate-01
```

The first BGE build needs network access to download the model. The offline suite uses the cached model and mock generation. `requirements-local.lock.txt` records the versions installed on the development machine.

For optional local Qwen generation, use `scripts/download_local_model.py` and `configs/enron-qwen-local.json`. The 0.5B model had frequent output-format failures in this batch. Its archived run serves as an interface check.

## Reading the Results

- [Local experiments](../results/local-2026-11-10/) contain 440 mock requests each for BGE and TF-IDF, plus 80 Qwen development requests and 10 no-context requests.
- [Annotation review page](../results/local-2026-11-10/data-quality/annotation-review.html) lists facts and searchable source text.
- [Retrieval sweep](../results/local-2026-11-10/retrieval-analysis/) covers sensitivity to k.
- [Verification records](../results/local-2026-11-10/verification/) record the original development environment and tests.
- [Fact review table](../data/enron-research/annotation_review.csv) records the source annotation sign-off.

The compact archive omits the large `snapshot/index.json`. Full index verification needs the original frozen snapshot. For label-only updates, use `scripts/rescore_reviews.py`; see the [annotation guide](annotation-guide.md#legacy-review-tables-and-archived-results). Original absolute paths in manifests describe the development machine.

The ACLs model access for the experiment. Formal review of the 40 facts and 100 cases was pending at this handoff. The public fixed subset was versioned. Raw downloads and caches were excluded from Git.

The handoff covered B0 through B2. The initial implementation used test accounts and left production authentication, streaming, and dynamic revocation for future work. This local milestone incurred zero paid API requests.
