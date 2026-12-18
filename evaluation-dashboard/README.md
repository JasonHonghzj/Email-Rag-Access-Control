# DS593 Email RAG Evaluation Report

Open [DS593_RAG_Evaluation.html](DS593_RAG_Evaluation.html) in Chrome or Edge. The file contains the report, charts, and data. It runs offline, including the model and metric selectors and the **Download HTML** button.

## What is in this folder

Viewing the results needs only `DS593_RAG_Evaluation.html`. Rebuilding it is optional and is not needed to reproduce any number in the paper.

| Part | Contents |
|---|---|
| `DS593_RAG_Evaluation.html` | The self-contained report: data, charts, and code in one file. It loads no external resources. |
| `src/data.json` | The reviewed data shown in the report, checked against `results/` by the tools below |
| `src/content/` | The project-specific report and dashboard pages |
| `tools/` | Snapshot, rebuild, and verification scripts for this project |
| `dashboard-runtime.zip` | Unmodified plugin files, including the UI kit, build configuration, integrity checks and component references |

The rebuild script checks the ZIP's SHA-256 digest, unpacks it into a temporary directory and adds the current project content, theme and data. The original `protected-runtime.json` and its checks stay intact. The [expanded project](https://github.com/JasonHonghzj/Email-Rag-Access-Control/tree/full-study-2026-12-17/evaluation-dashboard) preserves the full authoring layout and plugin instructions. The report's follow-up buttons open ChatGPT or Codex only when clicked.

## Rebuild from the project root

Use Python alone to check [the reviewed data](src/data.json) against the [archived results](../results/). Neither large experiment ZIP is needed.

```bash
python evaluation-dashboard/tools/build_snapshot.py --check
```

Rebuilding the HTML also requires Node.js and the Codex Data Analytics plugin. The original build used `1.2.3-winfix.1`. The compact layout was verified with `1.2.3-hosted.2`. For another installation path, pass `--plugin-root`. The script checks the data before building and replaces the offline HTML only after the selected checks pass.

The poisoning charts show user-confirmed semantic exposure and authorized answer success together. The metric selector shows the exact counts and other measures, including the original automated literal-match proxy. See Table 3 of the [final report](../report/final%20report.pdf) for the paired study.

```powershell
python evaluation-dashboard/tools/rebuild.py
```

Use `--verify` to check the displayed values against all three tables in the final report and to test the charts, selector controls, and offline download at desktop and phone widths. Use the Node.js executable from Codex's workspace dependencies, which includes Playwright. If Chrome is installed in a nonstandard location, pass `--browser` with its full path.

```powershell
python evaluation-dashboard/tools/rebuild.py --verify --node "<path to Codex bundled node>"
```

If the archived results change, `python evaluation-dashboard/tools/build_snapshot.py` writes a candidate snapshot to `evaluation-dashboard/.worktmp/snapshot.json`. Review the changed metrics and update the report text and evidence cutoff before applying the new query data to `src/data.json`.

The [optimization feasibility reports](../docs/evaluation-optimization/) contain the related evaluation planning notes.
