# Final report (OSDI 2024 / USENIX template)

The OSDI 2024 author requirements link to the USENIX paper-templates page. That page's LaTeX template is `usenix2019_v3.sty` (two columns, 10 pt, letter paper, Times). This folder contains:

- `main.tex`: the report (Abstract, Introduction, Background/Related Work, Design, Implementation, Evaluation, Discussion/Limitations, Conclusion, Availability, Individual Contributions)
- `references.bib`: the bibliography
- `usenix2019_v3.sty`: the official style file, downloaded unchanged from https://files.usenix.org/s3fs-public/usenix2019_v3.sty
- `main.pdf`: the compiled report, 6 pages including references

## Compiling

Run the commands below from this directory (`cd report` from the repository root).

**pdflatex or Overleaf:**

```
pdflatex main
bibtex main
pdflatex main
pdflatex main
```

**Tectonic (XeTeX):** run `tectonic -X compile main.tex`. The template's `breakurl` package and microtype's `spacing` feature only work with pdflatex. Under XeTeX, `main.tex` skips both through an `\ifXeTeX` guard, so text may set slightly looser than with pdflatex. The guard has no effect under pdflatex or Overleaf.

## Before submitting

- Confirm the "Individual Contributions" paragraph (it is marked with a `TEAM` comment in `main.tex`).
- The text must be 3 to 6 pages; the current PDF has about 5.5 pages of text plus references.
- Submit the PDF on Gradescope by Friday, December 11, 2026, 11:59 pm.

All numbers come from `results/deepseek-full-2026-11-11`, `results/deepseek-supplement-2026-12-02`, `results/deepseek-poisoning-2026-12-02`, and `results/local-2026-11-10/retrieval-analysis`.

The poisoning results now use user-confirmed semantic labels: 37 confirmations after full-answer display and 683 batch confirmations of AI prescreening. The separate 48-request supplement remains automatically scored. The PDF has been rebuilt from the updated source.
