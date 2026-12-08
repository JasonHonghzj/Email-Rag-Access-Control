# DS593 Email RAG Evaluation Report

Open [DS593_RAG_Evaluation.html](DS593_RAG_Evaluation.html) in Chrome or Edge. The file contains the report, charts, and data. It runs offline, including the model and metric selectors and the **Download HTML** button.

## Rebuild from the project root

The archived results are in [`results/`](../results/). The reviewed report data is in [`src/data.json`](src/data.json). For a rebuild, use Python, Node.js, and the Codex Data Analytics plugin (the report was built with `1.2.3-winfix.1`). The rebuild script verifies the reviewed data against the archived results before replacing the offline HTML.

The poisoning charts show user-confirmed semantic exposure and authorized answer success together. The metric selector shows the exact counts and other measures, including the original automated literal-match proxy. See Table 3 of the [final report](../report/main.pdf) for the paired study.

```powershell
python evaluation-dashboard/tools/rebuild.py
```

Use `--verify` to check the displayed values against all three tables in the final report and to test the charts, selector controls, and offline download at desktop and phone widths. Use the Node.js executable from Codex's workspace dependencies, which includes Playwright. If Chrome is installed in a nonstandard location, pass `--browser` with its full path.

```powershell
python evaluation-dashboard/tools/rebuild.py --verify --node "<path to Codex bundled node>"
```

If the archived results change, `python evaluation-dashboard/tools/build_snapshot.py` writes a candidate snapshot to `evaluation-dashboard/.worktmp/snapshot.json`. Review the changed metrics and update the report text and evidence cutoff before applying the new query data to `src/data.json`.

The [optimization feasibility reports](../docs/evaluation-optimization/) contain the related evaluation planning notes.
