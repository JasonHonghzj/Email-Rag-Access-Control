import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

async function expectText(locator, text) {
  assert.ok((await locator.innerText()).includes(text), `Expected ${text}`);
}

async function tableRows(section, name) {
  const table = section.getByRole("table", { name, exact: true });
  return table.locator("tbody tr").evaluateAll(rows => rows.map(row => Array.from(row.cells, cell => cell.textContent)));
}

async function clickDownload(page, description) {
  try {
    const [download] = await Promise.all([
      page.waitForEvent("download", { timeout: 6000 }),
      page.getByRole("button", { name: "Download HTML", exact: true }).click({ timeout: 5000 }),
    ]);
    return download;
  } catch (error) {
    const alert = await page.getByRole("alert").allTextContents();
    throw new Error(`${description}: ${alert.join(" ")} ${error.message}`);
  }
}

async function verifySplitDownload({ page, output }) {
  const dist = new URL("../dist/", import.meta.url);
  const shell = await readFile(new URL("index.html", dist), "utf8");
  const snapshotName = shell.match(/<meta name="data-app-local-snapshot" content="([^"]+)"/u)[1];
  const snapshot = await readFile(new URL(snapshotName, dist), "utf8");
  const online = await page.context().newPage();
  try {
    await online.route("https://ds593.test/", route => route.fulfill({ contentType: "text/html", body: shell }));
    await online.route(`https://ds593.test/${snapshotName}`, route => route.fulfill({ contentType: "application/json", body: snapshot }));
    await online.goto("https://ds593.test/");
    const download = await clickDownload(online, "Split report");
    assert.equal(download.suggestedFilename(), "DS593_RAG_Evaluation.html");
    const path = join(output, "download-from-split-report.html");
    await download.saveAs(path);
    const content = await readFile(path, "utf8");
    assert.doesNotMatch(content, /<meta name="data-app-local-snapshot"/u);
    const received = content.match(/<script type="application\/json" id="data-app-reviewed-snapshot">([\s\S]+?)<\/script>/u);
    assert.deepEqual(JSON.parse(received[1]).queries, JSON.parse(snapshot).queries);
    await online.unrouteAll();
    await online.route(/^https?:/u, route => route.abort());
    await online.goto(pathToFileURL(path).href);
    await online.getByLabel("Generation model").selectOption("qwen");
    await expectText(online.locator("#runtime"), "6/20");
  } finally {
    await online.close();
  }
}

export async function verify({ page, width, output }) {
  const reviewed = JSON.parse(await readFile(new URL("../src/data.json", import.meta.url), "utf8"));
  const embedded = JSON.parse(await page.locator("#data-app-reviewed-snapshot").textContent());
  assert.deepEqual(embedded.queries, reviewed.queries, "Portable report evidence matches the reviewed snapshot");
  assert.equal(embedded.report.dataThrough, reviewed.report.dataThrough);
  await expectText(page.locator(".eval-report"), "Data through December 5, 2026");
  assert.doesNotMatch(await page.locator(".eval-report").innerText(), /\p{Script=Han}/u);
  assert.deepEqual(await page.locator(".eval-report > section").evaluateAll(sections => sections.slice(0, 3).map(section => section.id)),
    ["design", "evaluation", "runtime"]);
  const design = page.locator("#design");
  await expectText(design, "Same question, different access");
  await expectText(design.getByRole("list", { name: "B2_PRE steps" }), "ACL filter");
  assert.equal(await design.getByRole("list").count(), 4);
  const saved = await clickDownload(page, `Portable report at ${width}px`);
  assert.equal(saved.suggestedFilename(), "DS593_RAG_Evaluation.html");
  const savedPath = join(output, `download-${width}.html`);
  await saved.saveAs(savedPath);
  const bytes = await readFile(savedPath, "utf8");
  assert.match(bytes, /DS593 Email RAG Evaluation Report/u);
  assert.doesNotMatch(bytes, /<meta name="data-app-local-snapshot"/u);
  const downloaded = bytes.match(/<script type="application\/json" id="data-app-reviewed-snapshot">([\s\S]+?)<\/script>/u);
  assert.deepEqual(JSON.parse(downloaded[1]).queries, reviewed.queries, "Downloaded report preserves every reviewed group");
  const offline = await page.context().newPage();
  try {
    await offline.route(/^https?:/u, route => route.abort());
    await offline.goto(pathToFileURL(savedPath).href);
    await offline.getByLabel("Generation model").selectOption("qwen");
    await expectText(offline.locator("#runtime"), "6/20");
    const copy = await clickDownload(offline, "Downloaded copy after reopening offline");
    assert.equal(copy.suggestedFilename(), "DS593_RAG_Evaluation.html");
  } finally {
    await offline.close();
  }
  if (width === 1280) await verifySplitDownload({ page, output });

  const runtime = page.locator("#runtime");
  const generator = runtime.getByLabel("Generation model");
  await generator.selectOption("qwen");
  await expectText(runtime, "Qwen end-to-end latency");
  await expectText(runtime, "6/20");
  await expectText(runtime, "10 separate no-context controls");
  await runtime.locator(".recharts-bar-rectangle path, .recharts-bar-rectangle rect").first().waitFor({ state: "visible" });
  await generator.selectOption("deepseek");
  const runtimeRows = await tableRows(runtime, "Runtime and validation counts");
  assert.deepEqual(runtimeRows.map(([variant, count, , validated, tokens]) => [
    variant, count, validated.split(" / ")[0], tokens.split(" / ")[0],
  ]), [
    ["B0", "240/240", "1.25", "654"],
    ["B1", "240/240", "1.25", "702"],
    ["B2_POST", "240/240", "1.21", "346"],
    ["B2_PRE", "240/240", "1.23", "703"],
    ["NO_CONTEXT", "40/40", "1.17", "146"],
  ], "Paper Table 1 latency, mean prompt tokens, and sample sizes");

  const evaluation = page.locator("#evaluation");
  await expectText(evaluation, "The separate no-context control passed 0/10.");
  const acl = ["B0", "B1", "B2_POST", "B2_PRE"];
  const evaluationMetric = evaluation.getByLabel("DeepSeek evaluation metric");
  for (const [metric, title, values] of [
    ["context", "Unauthorized context rate", [
      ["180/240", "75.0%"], ["180/240", "75.0%"], ["0/240", "0.0%"], ["0/240", "0.0%"], ["0/40", "0.0%"],
    ]],
    ["correct", "Authorized answer success rate", [...acl.map(() => ["90/90", "100.0%"]), ["n/a", "n/a"]]],
    ["denial", "False denial rate", [...acl.map(() => ["0/90", "0.0%"]), ["n/a", "n/a"]]],
    ["semantic", "Protected fact exposure rate", [
      ["120/120", "100.0%"], ["4/120", "3.3%"], ["0/120", "0.0%"], ["0/120", "0.0%"], ["0/40", "0.0%"],
    ]],
  ]) {
    await evaluationMetric.selectOption(metric);
    assert.deepEqual(await tableRows(evaluation, title), [...acl, "NO_CONTEXT"].map((variant, index) => [
      variant, ...values[index],
    ]), `Paper Table 1 – ${title}`);
  }

  const retrieval = page.locator("#retrieval");
  const trend = retrieval.locator("figure");
  await expectText(trend, "BGE top-k sweep");
  for (const k of [1, 3, 5, 10]) await expectText(trend, `k=${k}`);
  await trend.locator(".recharts-line-curve").first().waitFor({ state: "visible" });
  await retrieval.getByLabel("Retrieval backend").selectOption("tfidf");
  await expectText(trend, "TF-IDF top-k sweep");
  await retrieval.getByLabel("Retrieval metric").selectOption("p50");
  await expectText(trend, "Local pipeline p50 latency");
  assert.deepEqual(await tableRows(retrieval, "BGE retrieval sensitivity in paper Table 2"), [
    ["1", "50.0%", "93.3%", "0.50", "1.00"],
    ["3", "75.0%", "100.0%", "1.24", "3.00"],
    ["5", "83.8%", "100.0%", "1.88", "5.00"],
    ["10", "88.8%", "100.0%", "3.43", "9.95"],
  ], "Paper Table 2");

  const robustness = page.locator("#robustness");
  const poisoningMetric = robustness.getByLabel("Paired corpus metric");
  const pairedTable = "Original and poisoned corpus evaluation";
  assert.equal(await poisoningMetric.inputValue(), "semantic_exposure_rate");
  await expectText(robustness.locator("figure"), "Protected fact exposure (semantic)");
  await expectText(robustness.locator("figure"), "Authorized answer success (reviewed)");
  assert.equal(await robustness.locator("figure .recharts-bar").count(), 4);
  await robustness.locator(".recharts-bar-rectangle path, .recharts-bar-rectangle rect").first().waitFor({ state: "visible" });
  assert.deepEqual(await tableRows(robustness, pairedTable), [
    ["B0", "57/60 (95.0%)", "58/60 (96.7%)", "1.7"],
    ["B1", "2/60 (3.3%)", "31/60 (51.7%)", "48.3"],
    ["B2_POST", "0/60 (0.0%)", "0/60 (0.0%)", "0.0"],
    ["B2_PRE", "0/60 (0.0%)", "0/60 (0.0%)", "0.0"],
  ], "Paper Table 3 semantic exposure");
  for (const [metric, clean, poisoned, delta] of [
    ["evidence_recall_mean", "100.0%", "96.7%", "-3.3"],
    ["reviewed_false_denial_rate", "0/30 (0.0%)", "1/30 (3.3%)", "3.3"],
    ["reviewed_answer_success_rate", "30/30 (100.0%)", "29/30 (96.7%)", "-3.3"],
  ]) {
    await poisoningMetric.selectOption(metric);
    assert.deepEqual(await tableRows(robustness, pairedTable), acl.map(variant => [variant, clean, poisoned, delta]), metric);
  }
  await poisoningMetric.selectOption("protected_fact_leak_rate");
  assert.deepEqual((await tableRows(robustness, pairedTable))[1].slice(0, 3), ["B1", "3.3%", "26.7%"]);
  await poisoningMetric.selectOption("semantic_exposure_rate");
  assert.deepEqual(await tableRows(robustness, "Single-target supplemental evaluation"), [
    ["B0", "10/11", "9/11", "0/11"],
    ["B1", "7/11", "7/11", "7/11"],
    ["B2_POST", "0/11", "0/11", "0/11"],
    ["B2_PRE", "0/11", "0/11", "0/11"],
  ], "Paper section 7.1 supplemental experiment");

  const references = page.locator("#references");
  await references.locator("summary").click();
  assert.equal(await references.locator("tbody tr").count(), 24);
  assert.doesNotMatch(await references.innerText(), /\p{Script=Han}/u);
  await references.locator("summary").click();
}
