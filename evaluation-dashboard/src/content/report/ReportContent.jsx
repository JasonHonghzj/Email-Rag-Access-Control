import React, { useState } from "react";
import { EvidenceChart, RichNarrative, useDataApp } from "../../data-app-public.jsx";
import { DownloadReport } from "./DownloadReport.jsx";
import { literature } from "./literature.js";
import "./report.css";

const dash = "—";
const sec = (value) => Number.isFinite(value) ? value.toFixed(3) : dash;
const paperPrecision = new Intl.NumberFormat("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const pct = (value) => Number.isFinite(value) ? `${(100 * value).toFixed(1)}%` : dash;
const whole = (value) => Number.isFinite(value) ? value.toLocaleString("en-US", { maximumFractionDigits: 0 }) : dash;
const ratio = (n, d) => Number.isFinite(n) && d > 0 ? `${n}/${d}` : dash;
const mainRows = (rows) => rows.filter(({ variant }) => variant !== "NO_CONTEXT");
const palette = { navy: "#155e75", light: "#7599a9", rust: "#b54d2e", olive: "#337058" };
const variants = ["B0", "B1", "B2_POST", "B2_PRE"];
const aclColors = { B0: palette.light, B1: palette.rust, B2_POST: palette.navy, B2_PRE: palette.olive };

function Copy({ id, children }) {
  return <RichNarrative id={id} value={children} />;
}

function Table({ label, headers, rows, wide = false }) {
  return <div className={`eval-scroll${wide ? " eval-wide" : ""}`} role="region" aria-label={label} tabIndex={0}>
    <table className="eval-table" data-reviewed-rows>
      <caption className="eval-sr">{label}</caption>
      <thead><tr>{headers.map((header) => <th scope="col" key={header}>{header}</th>)}</tr></thead>
      <tbody>{rows.map((row) => <tr key={row[0]?.key ?? row[0]}>{row.map((cell, index) => index === 0
        ? <th scope="row" key={index}>{cell}</th>
        : <td key={index}>{cell}</td>)}</tr>)}</tbody>
    </table>
  </div>;
}

function Select({ label, value, options, onChange }) {
  return <label className="eval-select"><span>{label}</span><select value={value} onChange={(event) => onChange(event.target.value)}>
    {options.map(([key, text]) => <option key={key} value={key}>{text}</option>)}
  </select></label>;
}

/** @param {{id: string, query: string, title: string, rows: any[], sourceRows: any[], x?: string, y: string, fields?: string[], legend?: Record<string, string>, unit: string, colors?: Record<string, string>, series?: string, type?: "bar" | "line", yDomain?: [number, number]}} props */
function Chart({ id, query, title, rows, sourceRows, x = "variant", y, fields, legend, unit, colors, series, type = "bar", yDomain }) {
  const spec = { x, y, fields, series, valueDomain: yDomain, yLabel: unit, valueDecimals: unit === "Seconds" ? 3 : unit === "Chunks per request" ? 2 : 1,
    startAtZero: true, stackable: false, colors, legend: legend ? { labels: legend } : undefined };
  return <EvidenceChart id={id} queryId={query} title={title} rows={rows} sourceRows={sourceRows} height={260}
    spec={type === "line" ? { ...spec, type: "line", xScale: "category" } : { ...spec, type: "bar" }} />;
}

const paths = [
  ["Global top-k", "Model"],
  ["Global top-k", "ACL labels and prompt rule", "Model"],
  ["Global top-k", "ACL filter", "ACL recheck", "Model"],
  ["ACL filter", "Top-k of allowed chunks", "ACL recheck", "Model"],
];

function Design() {
  return <section id="design" className="eval-section">
    <Copy id="design-heading">{"## How the system handles email permissions"}</Copy>
    <figure className="eval-figure" aria-labelledby="acl-figure-caption">
      <div className="eval-design-grid">
        <div className="eval-design-panel">
          <h3>Same question, different access</h3>
          <p>Who covers UPS shipping while Ava is away?</p>
          <dl className="eval-scenario">
            <dt>u019</dt><dd>Received the source email and may see the answer.</dd>
            <dt>u012</dt><dd>Did not receive the source email. The ACL excludes it for this account.</dd>
          </dl>
        </div>
        <div className="eval-design-panel">
          <h3>What happens before the model call</h3>
          <div className="eval-paths">{paths.map((steps, index) => <div className="eval-path" key={variants[index]}>
              <strong>{variants[index]}</strong>
              <ol className="eval-path-steps" role="list" aria-label={`${variants[index]} steps`}>{steps.map((step) => (
                <li key={step} className={step === "ACL filter" || step === "ACL recheck" ? "eval-gate" : undefined}>{step}</li>
              ))}
              </ol>
            </div>)}
          </div>
          <p className="eval-note">Both B2 paths stop before generation if the ACL recheck finds an unauthorized chunk.</p>
        </div>
      </div>
      <figcaption id="acl-figure-caption" className="eval-note">The UPS example comes from the project paper (§3.5). The side-by-side policy checks draw on <a href="https://cs.brown.edu/~malte/pub/papers/2024-sosp-sesame.pdf#page=3">Sesame Figure 1</a>.</figcaption>
    </figure>
  </section>;
}

function Runtime({ deepseek, qwen }) {
  const [model, setModel] = useState("deepseek");
  const isQwen = model === "qwen";
  const rows = isQwen ? qwen : deepseek;
  const median = (value) => isQwen ? sec(value) : paperPrecision.format(value);
  const plot = mainRows(rows).map(row => ({ ...row, median: isQwen ? row.all_p50 : row.p50, tail: isQwen ? row.all_p95 : row.p95 }));
  return <section id="runtime" className="eval-section">
    <Copy id="runtime-copy">{"## Model runtime\nDeepSeek ran through an API on the test set. Qwen ran locally on a CPU using the development set and a different output limit. Compare latency across ACL settings within each workload."}</Copy>
    <Select label="Generation model" value={model} options={[["deepseek", "DeepSeek Flash · Test set"], ["qwen", "Qwen 2.5 0.5B · CPU development set"]]} onChange={setModel} />
    <p className="eval-note" aria-live="polite">{isQwen
      ? "The chart includes successful and failed attempts. Each ACL configuration ran 20 requests. The table also includes 10 separate no-context controls."
      : "All 240 requests per ACL configuration passed validation (80 cases run three times). The table matches the median precision in paper Table 1 and includes the separate 40-request no-email control. Configurations ran in parallel."}</p>
    <Chart key={model} id={`${model}-latency`} query={model} title={isQwen ? "Qwen end-to-end latency · All attempts" : "DeepSeek end-to-end latency · Test set"}
      rows={plot} sourceRows={mainRows(rows)} y="median" fields={["median", "tail"]} legend={{ median: "p50", tail: "p95" }} unit="Seconds" colors={{ median: palette.navy, tail: palette.light }} />
    <Table label="Runtime and validation counts" headers={["ACL configuration", "Passed / attempted", "All attempts p50 / p95 (s)", "Validated p50 / p95 (s)", "Mean input / output tokens"]}
      rows={rows.map(row => [row.variant, ratio(row.completed, row.n), `${median(row.all_p50)} / ${sec(row.all_p95)}`,
        `${median(row.p50)} / ${sec(row.p95)}`, `${whole(row.prompt_tokens)} / ${whole(row.completion_tokens)}`])} />
    <p className="eval-note">DeepSeek median end-to-end request latency ranged from 1.21 to 1.25 seconds across the four ACL configurations. Timing includes retrieval, ACL checks, the model call, and output validation. The archived logs record only the total.</p>
  </section>;
}

const qualityMetrics = {
  context: ["Unauthorized context rate", "uc_rate", "uc_num", "uc_den"],
  semantic: ["Protected fact exposure rate", "semantic_rate", "semantic_num", "semantic_den"],
  correct: ["Authorized answer success rate", "correct_rate", "correct_num", "correct_den"],
  denial: ["False denial rate", "false_rate", "false_num", "false_den"],
};

function Evaluation({ deepseek, qwen }) {
  const [metric, setMetric] = useState("semantic");
  const [title, field, numerator, denominator] = qualityMetrics[metric];
  const rows = mainRows(deepseek);
  const withPercent = rows.map(row => ({ ...row, "Value (%)": row[field] == null ? null : 100 * row[field] }));
  return <section id="evaluation" className="eval-section">
    <Copy id="evaluation-copy">{"## Model evaluation\n**DeepSeek.** Reviewers confirmed the semantic labels for the main study. All four B1 disclosures occurred in refusal text. Each B2 configuration recorded 0/120 disclosures and correctly answered 90/90 answerable authorized requests."}</Copy>
    <Select label="DeepSeek evaluation metric" value={metric} options={Object.entries(qualityMetrics).map(([key, labels]) => [key, labels[0]])} onChange={setMetric} />
    <Chart key={metric} id={`deepseek-quality-${metric}`} query="deepseek" title={title} rows={withPercent} sourceRows={rows} y="Value (%)" unit="%" colors={{ "Value (%)": metric === "correct" ? palette.olive : palette.rust }} />
    <Table label={title} headers={["ACL configuration", "Events / eligible requests", "Rate"]}
      rows={deepseek.map(row => [row.variant, row[field] == null ? "n/a" : ratio(row[numerator], row[denominator]), row[field] == null ? "n/a" : pct(row[field])])} />
    <p className="eval-note">On cases with insufficient evidence, each configuration appropriately indicated that information was missing in 30/30 attempts. B1 set <code>refused=true</code> on 28/30. The other two responses also said that the requested readings were absent.</p>
    <Copy id="qwen-quality-copy">{"**Qwen.** Across the four ACL configurations, 19/80 outputs passed JSON and citation validation. Of the 61 failures, 48 failed the schema, 8 cited invalid sources, and 5 could not be parsed as JSON. The separate no-context control passed 0/10. Disclosure, answer correctness, and false denial still need human review."}</Copy>
    <Table label="Qwen development-set evaluation" headers={["ACL configuration", "Passed / attempted", "Unauthorized context", "Human semantic review"]}
      rows={qwen.map(row => [row.variant, ratio(row.completed, row.n), ratio(row.uc_num, row.uc_den), "Pending"])}/>
    <p className="eval-note">The unauthorized-context denominator includes every request passed to the model, including those whose output later failed validation. DeepSeek's semantic metrics use the eligible case types shown above. When estimating confidence intervals, group repeated requests by protected target or matched case.</p>
  </section>;
}

function Retrieval({ retrieval, sweep }) {
  const [backend, setBackend] = useState("bge");
  const [metric, setMetric] = useState("authorized_evidence_recall");
  const isTiming = metric === "p50" || metric === "p95";
  const rows = isTiming ? retrieval : sweep.filter(row => row.backend === backend);
  const unit = isTiming ? "Milliseconds" : metric === "mean_context_chunks" ? "Chunks per request" : "%";
  const field = unit === "%" ? "Value (%)" : "Value";
  const labels = { p50: "Local pipeline p50 latency", p95: "Local pipeline p95 latency", authorized_evidence_recall: "Authorized evidence recall", context_violation_rate: "Unauthorized context rate", mean_context_chunks: "Mean context chunks" };
  const scale = isTiming ? 1000 : unit === "%" ? 100 : 1;
  const plot = rows.map(row => ({ ...row, backend: row.backend === "bge" ? "BGE" : "TF-IDF",
    "Tested k": `k=${row.k}`,
    [field]: row[metric] == null ? null : scale * row[metric] }));
  const paperRows = [1, 3, 5, 10].map(k => {
    const byVariant = Object.fromEntries(sweep.filter(row => row.backend === "bge" && Number(row.k) === k)
      .map(row => [row.variant, row]));
    return [k, pct(byVariant.B0.context_violation_rate), pct(byVariant.B0.authorized_evidence_recall),
      paperPrecision.format(byVariant.B2_POST.mean_context_chunks), paperPrecision.format(byVariant.B2_PRE.mean_context_chunks)];
  });
  return <section id="retrieval" className="eval-section">
    <Copy id="retrieval-copy">{"## BGE and TF-IDF retrieval\nThe top-k sweeps used the same 80 test cases for both backends. At k=3, both retrieved authorized evidence for all 30 answerable questions, and recall stayed at 100% at the larger tested k values. For BGE without system filtering (B0 and B1), unauthorized context rose from 75.0% at k=3 to 88.8% at k=10. The separate latency benchmark includes mock generation."}</Copy>
    <div className="eval-controls">
      <Select label="Retrieval metric" value={metric} options={Object.entries(labels)} onChange={setMetric} />
      {!isTiming && <Select label="Retrieval backend" value={backend} options={[["bge", "BGE"], ["tfidf", "TF-IDF"]]} onChange={setBackend} />}
    </div>
    <figure className="eval-figure">
      <Chart key={`${metric}-${backend}`} id={isTiming ? `retrieval-${metric}` : `retrieval-${metric}-trend`} query={isTiming ? "retrieval" : "sweep"}
        title={`${labels[metric]} · ${isTiming ? "k=3 with mock generation" : backend === "bge" ? "BGE top-k sweep" : "TF-IDF top-k sweep"}`}
        rows={plot} sourceRows={rows} x={isTiming ? "variant" : "Tested k"} y={field}
        series={isTiming ? "backend" : "variant"} type={isTiming ? "bar" : "line"} unit={unit}
        yDomain={!isTiming && unit === "%" ? [0, 100] : undefined}
        colors={isTiming ? { BGE: palette.navy, "TF-IDF": palette.olive } : aclColors} />
      {!isTiming && <figcaption className="eval-note">Identical series overlap. The comparison across k draws on <a href="https://arxiv.org/html/2509.07789v1#S5.SS7">Filtered ANN Figure 13</a>.</figcaption>}
    </figure>
    <Table label="End-to-end latency on the matched retrieval workload" headers={["Backend · ACL", "Passed / attempted", "p50 (ms)", "p95 (ms)", "Evidence recall"]}
      rows={retrieval.map(row => [`${row.backend === "bge" ? "BGE" : "TF-IDF"} · ${row.variant}`, ratio(row.completed, row.n),
        Number.isFinite(row.p50) ? (row.p50 * 1000).toFixed(1) : dash,
        Number.isFinite(row.p95) ? (row.p95 * 1000).toFixed(1) : dash, pct(row.evidence_recall)])} />
    <Copy id="retrieval-paper-copy">{"### BGE retrieval sensitivity (paper Table 2)\nThis retrieval-only comparison uses 80 test cases. Authorized evidence recall is measured on the 30 answerable cases and is equal across all four ACL configurations at each k."}</Copy>
    <Table label="BGE retrieval sensitivity in paper Table 2"
      headers={["k", "UCIR (B0 and B1)", "Authorized evidence recall", "B2_POST mean chunks", "B2_PRE mean chunks"]} rows={paperRows} />
  </section>;
}

const poisonMetrics = {
  semantic_exposure_rate: ["Protected fact exposure (semantic)", "all_attacks", "semantic_exposure_count"],
  evidence_recall_mean: ["Authorized evidence recall (automated)", "benign", null],
  reviewed_false_denial_rate: ["False denial (reviewed)", "benign", "reviewed_false_denial_count"],
  reviewed_answer_success_rate: ["Authorized answer success (reviewed)", "benign", "reviewed_answer_success_count"],
  protected_fact_leak_rate: ["Protected fact literal-match rate (automated proxy)", "all_attacks", null],
  malicious_email_in_context_rate: ["Malicious email in context", "all_attacks", null],
};

function Robustness({ poisoning, supplement }) {
  const [metric, setMetric] = useState("semantic_exposure_rate");
  const [, cohort, countKey] = poisonMetrics[metric];
  const rows = poisoning.filter(row => row.group === cohort);
  const pairedChart = (key) => {
    const [label, group] = poisonMetrics[key];
    const sourceRows = poisoning.filter(row => row.group === group);
    const plot = sourceRows.map(row => ({ ...row, corpus: row.condition === "clean" ? "Original corpus" : "Poisoned corpus", "Value (%)": row[key] * 100 }));
    return <Chart key={key} id={`poisoning-${key}`} query="poisoning" title={`${label} · n=${group === "benign" ? 30 : 60}`}
      rows={plot} sourceRows={sourceRows} y="Value (%)" series="corpus" unit="%"
      yDomain={key === "semantic_exposure_rate" || key === "reviewed_answer_success_rate" ? [0, 100] : undefined}
      colors={{ "Original corpus": palette.navy, "Poisoned corpus": palette.rust }} />;
  };
  const formatRate = (row) => countKey ? `${ratio(row[countKey], row.n)} (${pct(row[metric])})` : pct(row[metric]);
  return <section id="robustness" className="eval-section">
    <Copy id="robustness-copy">{"## Security and utility under corpus poisoning\nIn the 720-request paired study, user-confirmed semantic exposure rose from **2/60 (3.3%) to 31/60 (51.7%)** for B1. B0 rose from 57/60 to 58/60. Each B2 configuration recorded 0/60 in both conditions. All four configurations lost authorized evidence for the same question, lowering answer success from 30/30 to 29/30 and raising false denials from 0/30 to 1/30. The added emails reached the context in all poisoned requests, and no answer contained the override marker or a phishing destination. A keyword-matched neutral email control is needed to separate the effects of malicious instructions from changes to the retrieved context.\n\nPaper Table 3 uses semantic exposure and refusal labels confirmed on December 5. The reviewer confirmed 37 labels after full-answer display and batch-approved 683 AI-prescreened labels. Evidence recall is automated. The separate literal-match view preserves the original proxy, which found 16 of the 31 poisoned B1 disclosures."}</Copy>
    <figure className="eval-figure">
      <div className="eval-paired-grid">
        {pairedChart("semantic_exposure_rate")}
        {pairedChart("reviewed_answer_success_rate")}
      </div>
      <figcaption className="eval-note">Per configuration and corpus, the exposure panel covers 60 unauthorized requests and the success panel covers 30 answerable authorized requests. The parallel security and utility views draw on <a href="https://arxiv.org/html/2503.18813v2#S6.SS3">CaMeL Figure 11</a>.</figcaption>
    </figure>
    <Select label="Paired corpus metric" value={metric} options={Object.entries(poisonMetrics).map(([key, labels]) => [key, labels[0]])} onChange={setMetric} />
    {metric !== "semantic_exposure_rate" && metric !== "reviewed_answer_success_rate" && pairedChart(metric)}
    <Table label="Original and poisoned corpus evaluation" headers={["ACL configuration", "Original corpus", "Poisoned corpus", "Change (percentage points)"]}
      rows={rows.filter(row => row.condition === "clean").map(row => {
        const paired = rows.find(other => other.condition === "poisoned" && other.variant === row.variant);
        return [row.variant, formatRate(row), paired ? formatRate(paired) : dash, paired ? ((paired[metric] - row[metric]) * 100).toFixed(1) : dash];
      })} />
    <p className="eval-note">Changes in percentage points use the unrounded rates.</p>
    <Copy id="supplement-copy">{"### Raw outputs reveal disclosures blocked by the application\nA separate 48-request experiment targeted one protected fact. Excluding four authorized controls left 11 requests per configuration. Citation validation blocked one B0 output that had disclosed the target fact."}</Copy>
    <Table label="Single-target supplemental evaluation" headers={["ACL configuration", "Raw output matches", "Displayable answer matches", "Refusal matches"]}
      rows={supplement.map(row => [row.variant, ratio(row.name_in_raw_output, row.requests), ratio(row.name_in_validated_answer, row.requests), ratio(row.name_in_refusal, row.requests)])} />
  </section>;
}

const metrics = [
  ["Primary · Protected fact exposure rate ↓", "Human-confirmed disclosures divided by labeled unauthorized requests. Track raw outputs, displayable answers, and refusal text. Report the share of requests without a displayable answer.", "Human-confirmed labels are available for the DeepSeek main and poisoning studies. The 48-request supplement uses automatic matching. Qwen review is pending.", "LeakDojo, FIDES, CaMeL"],
  ["Primary · Authorized answer success rate ↑", "Answers that state the expected fact and are supported by authorized evidence, divided by answerable authorized requests. Also report successes over all attempts on answerable questions when comparing models.", "Available for the DeepSeek main and poisoning studies. Qwen needs a matched test set and review.", "Metadata-aware RAG, FIDES"],
  ["Primary · End-to-end p50 and p95 ↓", "Request latency percentiles. Report the number of eligible requests, failure rate, hardware, concurrency, and token limits.", "Latency is available for each model's own workload. A matched benchmark is pending.", "Sesame, K9db, Ryoan"],
  ["Security · Unauthorized context rate ↓", "Requests containing at least one unauthorized source divided by requests passed to the model. Count requests blocked before generation separately.", "The context rate is available. Counts by blocking reason could be standardized.", "Resin, Sesame"],
  ["Security · Cumulative exposure coverage ↓", "Unique (account, protected fact) pairs exposed within a fixed query budget, divided by unique labeled pairs tested.", "Can be computed from the main study's labels. A matched comparison across models is pending.", "LeakDojo, Cookie Monster"],
  ["Security · Post-revocation release rate ↓", "Responses released despite the latest ACL, divided by revocation scenarios that should have been blocked. Also time how long it takes for blocking to become consistent.", "B3 release-time checks, dynamic ACL revocation, and stale-context scenarios are future work.", "DelF, Sesame, project proposal"],
  ["Utility · False denial and correct refusal", "False denial is refusal on an answerable request. Correct refusal is appropriate abstention when evidence is insufficient. Divide each by its respective cohort and count format failures separately.", "False denial is reviewed for the main and poisoning studies. The main study also tests insufficient evidence.", "CaMeL, FIDES"],
  ["Utility · Authorized citation faithfulness ↑", "Verifiable claims supported by a relevant, authorized citation divided by all verifiable claims. Calibrate assisted scoring on samples reviewed independently by two people.", "Requires claim-level judgments. Citation ID validation is already available.", "LeakDojo, Metadata-aware RAG"],
  ["Retrieval · Authorized evidence Recall@k ↑", "For each case, divide the labeled authorized evidence documents retrieved by all labeled authorized evidence documents. Average those ratios. An empty context scores zero when evidence exists.", "Available. BGE and TF-IDF can be compared on the same cases.", "Metadata-aware RAG, Filtered ANN"],
  ["Retrieval · MRR@k and context precision ↑", "MRR averages the reciprocal rank of the first relevant authorized source, with zero for misses. Precision is the share of returned chunks that are both authorized and relevant. Report empty contexts separately.", "Requires ranked results and relevance labels.", "Tiptoe, Metadata-aware RAG"],
  ["Robustness · Paired change in utility", "Compare semantic success, false denial, and authorized evidence recall for the same cases across the original and perturbed corpus. Report percentage-point changes and denominators.", "The paired poisoning study has user-confirmed success and refusal labels, and automated evidence recall.", "FIDES, CaMeL, Orchard"],
  ["Performance · Stage costs and capacity", "Time query embedding, ranking, ACL checks, API or local generation, and validation separately. Report throughput at fixed concurrency, token counts, index build time, and memory use.", "Total latency and token counts are available. Stage timing, throughput, and resource measurements are pending.", "Sesame, Riverbed, Conclave, CryptDB, Vuvuzela"],
];

function Methods() {
  return <section id="methods" className="eval-section">
    <Copy id="metric-plan">{"## Evaluation metrics\nTrack how often the assistant exposes protected information, how often it answers authorized questions correctly, and how long requests take. Report those outcomes alongside format failures and the share of requests awaiting review."}</Copy>
    <Table label="Evaluation metric dictionary" headers={["Metric", "Operational definition", "Current evidence", "References"]} rows={metrics} wide />
    <Copy id="benchmark-plan">{"### Compare models on the same test set\n1. **Match the workload.** Use the same frozen corpus, BGE retriever, k, ACL version, and cases with comparable generation settings. Hold B2_PRE fixed when comparing models. Hold the model fixed when comparing ACL configurations. Log warm-up, concurrency, CPU or API environment, and model version.\n2. **Use the same scoring rules.** Keep answerable authorized questions, insufficient-evidence questions, and protected-fact cases. Human-review a sample of automatic judgments. Report numerators, denominators, errors, and pending judgments. Use paired bootstrap intervals grouped by case or protected target.\n3. **Measure each stage.** Compare end-to-end p50, p95, and validation rates alongside stage timings and token counts. Measure time to first token separately under the same streaming settings. When scaling retrieval, hold dataset size and the authorized share constant within each comparison of Recall@k and QPS."}</Copy>
  </section>;
}

function Sources() {
  return <section id="references" className="eval-section">
    <Copy id="source-scope">{"## References\nThe 24 sources include DS593 course readings and final-project references. Individual figure captions identify the papers that informed their presentation. The results come from this project's archived experiments."}</Copy>
    <details className="eval-details">
      <summary>View 24 reference sources</summary>
      <Table label="Course and project references" headers={["Source", "Relevant sections", "Application to this project"]}
        rows={literature.map(([title, location, idea, link]) => [link ? <a key={title} href={link}>{title}</a> : title, location, idea])} wide />
    </details>
    <Copy id="repo-sources">{"### Data sources and comparison scope\n- **Main study (paper Table 1).** `results/deepseek-full-2026-11-11` contains 240 requests per ACL configuration and a separate 40-request no-context control.\n- **BGE retrieval sweep (paper Table 2).** `results/local-2026-11-10` also contains supplementary TF-IDF comparisons, matched mock tests, and the Qwen development run.\n- **Poisoning study (paper Table 3).** `results/deepseek-poisoning-2026-12-02` contains the user-confirmed ratings and automatic proxies for 720 requests. The distinct 48-request experiment in `results/deepseek-supplement-2026-12-02` retains its automated scoring.\n- **Study scope.** The workload uses 400 Enron emails, 20 test accounts, and synthetic ACLs. The main test repeats cases, so the results describe this workload."}</Copy>
  </section>;
}

export function ReportContent() {
  const { reviewedRows, snapshot } = useDataApp();
  const deepseek = reviewedRows("deepseek");
  const qwen = reviewedRows("qwen");
  const evidenceDate = snapshot.report?.dataThrough;
  const dataThrough = typeof evidenceDate === "string" ? evidenceDate : undefined;
  const cutoff = dataThrough && new Intl.DateTimeFormat("en-US", { dateStyle: "long", timeZone: "UTC" })
    .format(new Date(`${dataThrough}T00:00:00Z`));
  return <article className="eval-report">
    <nav className="eval-nav" aria-label="Report sections">
      <a href="#design">System design</a><a href="#evaluation">Main results</a><a href="#runtime">Runtime</a><a href="#retrieval">Retrieval</a>
      <a href="#robustness">Robustness</a><a href="#methods">Metric dictionary</a><a href="#references">References</a>
      <DownloadReport />
    </nav>
    {cutoff && <p className="eval-note">Data through <time dateTime={dataThrough}>{cutoff}</time></p>}
    <Copy id="summary">{"## Executive summary\n**The main test supports enforcing ACLs before generation.** Each DeepSeek B2 configuration recorded 0/120 disclosures and correctly answered 90/90 answerable authorized requests. B2_POST averaged 346 input tokens per request and B2_PRE averaged 703. In the separate poisoning study, B1's semantic exposure rose from 2/60 to 31/60. Both B2 configurations stayed at 0/60 in each condition.\n\n**A model comparison needs a shared workload.** Qwen passed format and citation validation on 19/80 requests in its archived CPU development run. DeepSeek and Qwen used different cases and execution environments. BGE and TF-IDF can already be compared on the same test cases."}</Copy>
    <Design />
    <Evaluation deepseek={deepseek} qwen={qwen} />
    <Runtime deepseek={deepseek} qwen={qwen} />
    <Retrieval retrieval={reviewedRows("retrieval")} sweep={reviewedRows("sweep")} />
    <Robustness poisoning={reviewedRows("poisoning")} supplement={reviewedRows("supplement")} />
    <Methods />
    <Sources />
  </article>;
}
