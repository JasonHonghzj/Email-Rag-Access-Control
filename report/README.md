# DS593 final report

[Read the six-page PDF](final%20report.pdf) or [view the LaTeX source](final%20report.tex). The six pages include the references. The paper uses the [USENIX template](https://www.usenix.org/conference/osdi24/call-for-papers) with two columns, 10-point type and letter paper.

## Build the PDF

Run these commands from the repository root. Keep the quotes around the filenames because they contain a space.

```bash
cd report
pdflatex "final report.tex"
bibtex "final report"
pdflatex "final report.tex"
pdflatex "final report.tex"
```

In Overleaf, upload the source, `references.bib` and `usenix2019_v3.sty` together. Select `final report.tex` as the main document and pdfLaTeX as the compiler. The included [USENIX style file](https://files.usenix.org/s3fs-public/usenix2019_v3.sty) is unchanged. XeTeX can produce different line breaks because the document disables `breakurl` and the spacing feature of `microtype` under that engine.

## Check the results

| Evidence | Source |
|---|---|
| Table 1 | [Main study](../results/deepseek-full-2026-11-11/full-experiment-report.md) |
| Table 2 | [Original retrieval sweep](../results/local-2026-11-10/retrieval-analysis/sweep.csv) and [reproduction steps](../docs/local-run-guide.md) |
| Table 3 | [Clean and poisoned corpora](../results/deepseek-poisoning-2026-12-02/poisoning-results.md) |
| Single-target attack results | [Supplementary evaluation](../results/deepseek-supplement-2026-12-02/supplementary-evaluation-results.md) |

The poisoning study uses 37 confirmations after full-answer display and 683 batch confirmations after AI prescreening. The separate 48-request supplement uses automatic checks. See the [dashboard guide](../evaluation-dashboard/README.md) to verify the displayed data against the archived results.
