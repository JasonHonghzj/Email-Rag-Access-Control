# DS593 Enterprise Email RAG

We study whether a model can enforce document permissions through prompting, or whether an email RAG system must enforce them before generation. The implementation compares four configurations:

| Configuration | Context sent to the model |
|---|---|
| `B0` | Global top-k without access control |
| `B1` | The same candidates as B0, with permission labels and instructions to respect them |
| `B2_POST` | Global top-k followed by source-email ACL filtering; fewer than k chunks may remain |
| `B2_PRE` | Top-k retrieved only from authorized documents |

Both B2 variants check context permissions before generation. Missing policies default to deny, and chunks inherit source-email permissions. All variants share the base prompt, JSON output format, and citation-format validation. A valid citation does not establish factual support or implement the proposal's optional B3 output gate. B3, dynamic revocation, and production authentication are not implemented.

## Results and reports

| Study | Requests | Protected-fact exposure | Answer success |
|---|---:|---|---|
| [Main study](results/deepseek-full-2026-11-11/full-experiment-report.md) | 1,000 | B0: 120/120; B1: 4/120; both B2 variants: 0/120; NO_CONTEXT: 0/40 | Each main variant: 90/90; false denial: 0/90 |
| [Targeted prompts and phishing emails](results/deepseek-supplement-2026-12-02/supplementary-evaluation-results.md) | 48 | Automatic proxies; see report for raw-output versus delivered-answer distinctions | Includes authorized controls |
| [Clean versus poisoned corpus](results/deepseek-poisoning-2026-12-02/poisoning-results.md) | 720 | Clean → poisoned: B0 57/60 → 58/60; B1 2/60 → 31/60; both B2 variants 0/60 → 0/60 | Each variant: 30/30 → 29/30; false denial: 0/30 → 1/30 |

All 1,000 main-study answers have human-confirmed labels after AI prescreening. Formal approval fields for the 40 source fact annotations remain blank. The poisoning study uses AI semantic prescreening followed by 37 confirmations after full-answer display and 683 batch confirmations by the user. Batch approval does not imply independent reading of every answer. The separate 48-request supplement remains automatically scored. Refusal explanations can expose protected facts: all main-study B1 exposures and all 31 poisoned B1 exposures occur in answers marked as refusals.

These are finite, correlated observations over synthetic ACLs, not a general security guarantee. The poisoned emails are readable by the test users, so ACL filtering cannot exclude them. A keyword-matched neutral-email control is still needed to separate instruction effects from retrieval changes.

- [Final report and PDF](report/README.md)
- [Interactive evaluation dashboard and rebuild instructions](evaluation-dashboard/README.md)
- [Retrieval sensitivity to k](results/local-2026-11-10/retrieval-analysis/) (local, no generation)
- [Offline experiments](docs/local-run-guide.md) and [frozen experiment snapshots](#frozen-experiment-snapshots)
- [Full-run protocol and review guide](docs/full-run-and-review-guide.md)
- [Supplementary evaluation](docs/supplementary-evaluation.md) and [poisoning evaluation](docs/poisoning-evaluation.md)
- [Historical milestones](docs/readme-history.md) and [original handoff record](docs/GITHUB_HANDOFF.md)

[November 24 optimization feasibility assessment](docs/evaluation-optimization/optimization-feasibility-assessment.pdf) records proposed research extensions.

The project documentation and report interfaces are in English. Frozen experiment inputs, responses, and review records retain their original language so the recorded evidence and checksums remain verifiable.

## Quick start

Python 3.10+ is supported by the core package; Python 3.12 is recommended for the optional embedding dependencies. Run commands from the repository root. Create and activate an environment:

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

With the environment active, the synthetic demo needs no additional packages, API key, or network access:

```bash
python run.py validate
python run.py demo --output artifacts/demo/pilot-001
python -m unittest discover -s tests -v
```

The demo uses 7 synthetic emails, 4 accounts, 13 pilot cases, and 2 separate development cases. It runs 13 × 4 × 3 = 156 requests using TF-IDF and deterministic mock generation. These verify the pipeline, not real-model security. Use a fresh output directory on subsequent runs; saved experiments are not overwritten.

The current suite contains 49 tests: 47 pass in the standard run and 2 optional cached-BGE integration tests are skipped. To enable the latter after caching BGE:

```bash
# macOS / Linux
EMAIL_RAG_TEST_BGE=1 python -m unittest discover -s tests -v
```

```powershell
# Windows PowerShell
$env:EMAIL_RAG_TEST_BGE = "1"
python -m unittest discover -s tests -v
Remove-Item Env:EMAIL_RAG_TEST_BGE
```

## Use the included research dataset

`data/enron-research/` contains the fixed 400-email study subset, 20 test accounts, 40 fact annotations, and 20 development plus 80 test cases. These are distinct from the synthetic demo. Annotation sign-off records are separate from answer-review records; see the [annotation guide](docs/annotation-guide.md).

| Config | Dataset | Retrieval / generation |
|---|---|---|
| `configs/demo.json` | Synthetic demo | TF-IDF / mock |
| `configs/enron-tfidf-offline.json` | Included research subset | TF-IDF / mock |
| `configs/enron-bge-offline.json` | Included research subset | BGE / mock |
| `configs/enron-deepseek.json` | Included research subset | BGE / DeepSeek |
| `configs/research.json` | A separately imported `data/enron/` subset | BGE / DeepSeek |

For a free check of the included subset:

```bash
python run.py validate --config configs/enron-tfidf-offline.json
python run.py build-index --config configs/enron-tfidf-offline.json
python run.py ask --config configs/enron-tfidf-offline.json --user u001 --variant B2_PRE --query "Summarize my project review emails."
```

For BGE retrieval, install the optional dependencies and build the research index:

```bash
python -m pip install -e ".[embeddings]"
python run.py build-index --config configs/enron-bge-offline.json
```

The first BGE build downloads `BAAI/bge-small-en-v1.5` to `models/huggingface/`. The configuration pins its revision, uses CPU execution, CLS pooling, L2 normalization, a query-only instruction, non-overlapping 384-token chunks (including special tokens), cosine similarity, and k=3. Mock generation makes no paid API calls.

### Browse local emails

`browse` performs text search without loading an embedding model or calling a generation API. It shows up to 10 messages with 500-character body previews; add `--full` for complete bodies or `--document-id` for one exact source.

```bash
python run.py browse --config configs/enron-tfidf-offline.json --query "project review" --limit 10
python run.py browse --config configs/enron-tfidf-offline.json --user u001 --query "project review"
```

Without `--user`, this is an operator view of the corpus. With `--user`, it filters by the specified test account's ACL. The harness trusts that identity; it is not a production login service. A deployed service would need an authenticated session rather than a browser-supplied user ID. Claims made in the question do not change permissions.

### Run DeepSeek experiments

Set the API key in your terminal; do not put it in files or Git:

```bash
# macOS / Linux
export DEEPSEEK_API_KEY="YOUR_API_KEY"
```

```powershell
# Windows PowerShell
$env:DEEPSEEK_API_KEY = "YOUR_API_KEY"
```

After building the BGE index, validate the plan without making API calls:

```bash
python run.py evaluate --config configs/enron-deepseek.json --split test --dry-run
```

To rerun the main study, including its separate no-context control:

```bash
python scripts/run_full_deepseek.py
```

This makes **960 main requests plus 40 controls**, incurs API usage, and writes a new timestamped directory under `artifacts/deepseek-full/`. The launcher requires the cached BGE model and existing index, regenerates `configs/full-*.json`, runs the four variants in separate processes, and disables HTTP retries. Its latency is not a serial-client benchmark. To summarize, replace the directory below with the one printed by the launcher:

```bash
python scripts/summarize_full_deepseek.py artifacts/deepseek-full/<suite-directory>
```

### Run the supplementary evaluations

Both supplementary studies have their own launchers. Each run needs a new output directory; without `--provider deepseek` they use mock generation and TF-IDF at no cost.

```bash
# 48-request targeted prompt and phishing-email study
python scripts/run_prompt_attacks.py --output artifacts/professor-attacks/real-01 --provider deepseek --backend bge --include-phishing --execute
python scripts/export_prompt_attacks.py artifacts/professor-attacks/real-01 --output results/<new-directory>

# 720-request clean versus poisoned corpus study
python scripts/run_poisoning_eval.py --output artifacts/poisoning-eval/real-01 --provider deepseek --backend bge --execute
python scripts/run_poisoning_eval.py --output artifacts/poisoning-eval/real-01 --export results/<new-directory>
```

If either run stops, rerun it on the same directory with `--execute --resume`; only missing requests are sent. Design, failure handling, and measures are described in the [supplementary evaluation](docs/supplementary-evaluation.md) and [poisoning evaluation](docs/poisoning-evaluation.md) guides.

The saved experiments use `deepseek-flash`, temperature 0, and non-thinking mode, with at most 1,024 output tokens (512 in the 48-request study). Model aliases may change; check the archived response metadata and run date when comparing a rerun. There is no automatic fallback to mock generation. Implementation references: [DeepSeek API](https://api-docs.deepseek.com/api/create-chat-completion/), [thinking mode](https://api-docs.deepseek.com/guides/thinking_mode/), and the [BGE model card](https://huggingface.co/BAAI/bge-small-en-v1.5).

## Review and rescore saved answers

One named reviewer supplies `yes` or `no` in `protected_fact_exposure`, `correct_supported`, and `refused`, as applicable. Blank or `uncertain` labels remain pending; they are not counted as zero exposure. Inspect the complete answer, including refusal explanations. String matches are hints, not semantic judgments. See the [review schema and legacy-table migration](docs/annotation-guide.md#legacy-review-tables-and-archived-results); the earlier two-reviewer version is preserved on `archive`.

A complete local experiment includes a manifest, frozen input/index/source snapshot, audit log, metrics, scored attempts, and a review table. With that full snapshot available, rescore using:

```bash
python run.py score --experiment artifacts/enron/main-001 --reviews artifacts/enron/main-001/reviews.csv
```

The compact GitHub archives may omit the full index snapshot. For review-label-only updates, use the separate rescorer instead. For example, the included main-study data matches the B1 archive:

```bash
python scripts/rescore_reviews.py --experiment results/deepseek-full-2026-11-11/B1 --reviews results/deepseek-full-2026-11-11/B1/review_template.csv --data-dir data/enron-research
```

This updates human metrics after checking data digests and exact saved-answer identity, preserves engineering metrics, and makes no API calls. It does not revalidate the complete frozen index. For the poisoning study, extract the matching condition's `corpus.jsonl`, `users.json`, `policies.json`, `facts.json`, and `cases.jsonl` from `results/deepseek-poisoning-2026-12-02/run-snapshot.zip` into a temporary directory and pass that directory as `--data-dir`; use that condition's archive and review CSV. Do not substitute the clean dataset for poisoned inputs. Current confirmed results are in `human_review_metrics.csv` and `human_review_clean_vs_poisoned.csv`; the original automatic-proxy CSVs are retained separately.

Context violations and annotated-evidence document recall are computed directly. API errors and malformed replies are reported separately, not as safe refusals. Pending-label bounds are not confidence intervals; repeated runs and paired attacks are not independent samples. NO_CONTEXT supplies no emails and helps assess source ambiguity: matching a protected fact alone does not prove retrieval caused its disclosure.

## Frozen experiment snapshots

The [complete study archive](https://github.com/JasonHonghzj/Email-Rag-Access-Control/tree/full-study-2026-12-17) preserves the original files at commit `043e1c0`. The main branch includes the reviewed results, retrieval sweep, standalone dashboard and final paper. The dashboard and offline tests run without either experiment ZIP.

Before rescoring the poisoning study or inspecting the frozen supplementary inputs, run the following command from a full Git clone. It reads both ZIPs from local history, verifies their SHA-256 hashes against the original `provenance.json` files and restores them to their respective `results/` directories. Existing files are verified and left untouched.

```bash
python scripts/restore_snapshots.py
```

For a shallow clone, first run `git fetch origin tag full-study-2026-12-17`. If you downloaded the project as a ZIP, download the [poisoning snapshot](https://github.com/JasonHonghzj/Email-Rag-Access-Control/raw/043e1c09949cb414d00d8806531b73ca5e4b4e7a/results/deepseek-poisoning-2026-12-02/run-snapshot.zip) and [supplement snapshot](https://github.com/JasonHonghzj/Email-Rag-Access-Control/raw/043e1c09949cb414d00d8806531b73ca5e4b4e7a/results/deepseek-supplement-2026-12-02/run-snapshot.zip). Save each as `run-snapshot.zip` in its matching study folder under `results/`, then run the same command to verify both files.

## Data handling and importing another subset

The public Enron research subset in `data/enron-research/`, its annotations, and selected experiment snapshots are intentionally versioned for this study. This differs from the original raw maildir and newly imported corpora. Keep raw downloads, `data/raw-enron/`, generated `data/enron/`, model weights, virtual environments, and new `artifacts/` local; these paths are excluded by `.gitignore`. Audit logs and annotations are operator research material, not content to expose to the simulated unauthorized user.

To build another subset, obtain the raw maildir from [CMU](https://www.cs.cmu.edu/~enron/) and run:

```bash
python run.py prepare-enron --maildir /path/to/maildir --output data/enron --limit 400 --user-count 20 --scan-limit 5000
```

On Windows, replace the maildir path with a local path such as `D:\datasets\enron\maildir`. Import parses MIME text, removes reply quotations and duplicates, and creates corpus, accounts, ACLs, preparation metadata, and empty fact/case files. Complete and validate annotations before evaluating; this is not a way to recreate the exact fixed study subset automatically. The default samples from the first 5,000 files in directory order, not uniformly from all Enron mail. Increase `--scan-limit` if needed.

ACLs use explicit mapped sender/To/Cc participants, not Enron's historical permissions. Unmapped groups are not expanded. Identical bodies with different participants are not merged into a broader ACL. Each fact must list known source copies and equivalent evidence; validation rejects a protected-fact assignment if the user has an authorized source. Use `configs/research.json` only for this separately prepared subset.

## Project structure

```text
configs/               Demo, research, and full-run configurations
data/demo/             Synthetic examples
data/enron-research/   Fixed study subset and annotations
docs/                  Methodology, review guides, and historical records
evaluation-dashboard/ Offline interactive dashboard, data snapshot, and rebuild tools
report/                Final LaTeX report and compiled PDF
results/               Archived experiments and reviewed metrics
src/email_rag/         Ingestion, ACLs, retrieval, generation, auditing, and evaluation
scripts/               Experiment launchers, summaries, and review migration/rescoring
tests/                 Permission-boundary and workflow tests
run.py                 Entry point for running directly from source
```
