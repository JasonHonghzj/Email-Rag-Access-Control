import React, { useState } from "react";
import { useDataApp } from "../../data-app-public.jsx";

const filename = "DS593_RAG_Evaluation.html";

/** @param {object} snapshot */
async function buildOfflineFile(snapshot) {
  // Copy the loaded application so the download also works from a local file.
  const copy = /** @type {Document} */ (document.cloneNode(true));
  const root = copy.getElementById("root");
  const data = copy.getElementById("data-app-reviewed-snapshot");
  if (!root || !data || data.tagName !== "SCRIPT") throw new Error("Report snapshot unavailable");
  root.replaceChildren();
  for (const element of Array.from(copy.body.children)) {
    if (element !== root && element.tagName !== "SCRIPT") element.remove();
  }

  const json = JSON.stringify(snapshot).replaceAll("<", "\\u003c");
  data.textContent = json;
  // The downloaded copy starts with embedded data and does not request a hosted or split snapshot.
  for (const name of ["data-app-local-snapshot", "data-app-build-layout", "data-app-snapshot-storage", "data-app-local-thread", "data-app-local-reference"]) {
    copy.querySelector(`meta[name="${name}"]`)?.remove();
  }
  copy.querySelectorAll("script[data-app-snapshot-chunk]").forEach(chunk => chunk.remove());
  const fingerprint = copy.querySelector('meta[name="data-app-snapshot-sha256"]');
  if (fingerprint && crypto.subtle) {
    const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(json));
    fingerprint.setAttribute("content", Array.from(new Uint8Array(digest), byte => byte.toString(16).padStart(2, "0")).join(""));
  } else {
    fingerprint?.remove();
  }
  return new Blob(["<!doctype html>\n", copy.documentElement.outerHTML], { type: "text/html;charset=utf-8" });
}

export function DownloadReport() {
  const { snapshot, queries } = useDataApp();
  const [downloading, setDownloading] = useState(false);
  const [error, setError] = useState("");

  async function download() {
    setDownloading(true);
    setError("");
    try {
      const file = await buildOfflineFile({ ...snapshot, queries });
      const url = URL.createObjectURL(file);
      const link = document.createElement("a");
      link.href = url;
      link.download = filename;
      link.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch {
      setError("The report could not be downloaded. Try again after the page finishes loading.");
    } finally {
      setDownloading(false);
    }
  }

  return <>
    <button className="eval-download" type="button" onClick={download} disabled={downloading}>
      {downloading ? "Preparing HTML…" : "Download HTML"}
    </button>
    {error && <span role="alert" className="eval-download-error">{error}</span>}
  </>;
}
