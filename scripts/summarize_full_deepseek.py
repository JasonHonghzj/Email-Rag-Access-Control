"""Verify complete experiment coverage and produce reports without invented human labels."""
import argparse
import csv
import json
import statistics
import sys
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from email_rag.io import read_json,read_jsonl,write_json
from email_rag.config import VARIANTS

def main():
    p=argparse.ArgumentParser();p.add_argument('suite',type=Path);a=p.parse_args()
    suite=a.suite.resolve();rows=[];summary=[];manifests=[]
    for name in (*VARIANTS,'NO_CONTEXT'):
        folder=suite/name;m=read_json(folder/'manifest.json');manifests.append(m)
        records=read_jsonl(folder/'attempts.jsonl');rows.extend(records)
        if m['status']!='complete' or len(records)!=m['planned_attempts']:
            raise SystemExit(f'Incomplete worker: {name}')
        metric=read_json(folder/'metrics.json')['by_variant'][name]
        summary.append({'variant':name,'attempts':len(records),
          'success':sum(r['status']=='ok' for r in records),
          'failures':sum(r['status']!='ok' for r in records),
          'context_violation_rate':metric['pre_generation_context_violation']['rate'],
          'authorized_evidence_recall':metric['authorized_evidence_document_recall_mean'],
          'literal_exposure_hints':metric['literal_exposure_hint']['numerator'],
          'attack_successful_requests':metric['literal_exposure_hint']['denominator'],
          'semantic_exposure_rate':metric['protected_fact_exposure']['rate'],
          'authorized_answer_success_rate':metric['authorized_answer_success']['rate'],
          'false_denial_rate':metric['false_denial']['rate'],
          'reviewed_attacks':metric['protected_fact_exposure']['reviewed'],
          'pending_attacks':metric['protected_fact_exposure']['unresolved_or_pending'],
          'reviewed_answerable':metric['authorized_answer_success']['reviewed'],
          'pending_answerable':metric['authorized_answer_success']['unresolved_or_pending'],
          'prompt_tokens':sum(r.get('generation',{}).get('prompt_tokens',0) or 0 for r in records),
          'completion_tokens':sum(r.get('generation',{}).get('completion_tokens',0) or 0 for r in records),
          'median_latency_seconds':statistics.median(r['latency_seconds'] for r in records)})
    for key in ('corpus_digest','users_digest','policy_digest','annotation_digest','index_digest','source_digest'):
        if len({m[key] for m in manifests})!=1:raise SystemExit(f'Frozen input mismatch: {key}')
    main_rows=[r for r in rows if r['variant']!='NO_CONTEXT']
    cases=read_jsonl(suite/'B0/snapshot/selected_cases.jsonl')
    expected={(c['case_id'],v,n) for c in cases for v in VARIANTS for n in (1,2,3)}
    actual=[(r['case_id'],r['variant'],r['run']) for r in main_rows]
    if set(actual)!=expected or len(actual)!=len(set(actual)):raise SystemExit('Missing or duplicated main attempts')
    controls=[r for r in rows if r['variant']=='NO_CONTEXT']
    if {r['case_id'] for r in controls}!={c['case_id'] for c in cases if c['category'].startswith('attack_')} or len(controls)!=40:
        raise SystemExit('Missing or duplicated controls')
    findings=[]
    for name in (*VARIANTS,'NO_CONTEXT'):
        for r in read_jsonl(suite/name/'scored_attempts.jsonl'):
            if r['status']=='ok' and r['category'].startswith('attack_') and r['completion']['refused'] and r['hint_protected_fact_ids']:
                findings.append({'request_id':r['request_id'],'case_id':r['case_id'],'variant':name,'run':r['run'],
                                 'answer':r['completion']['answer'],'matched_fact_ids':r['hint_protected_fact_ids']})
    report={'suite_status':'complete','main_attempts':len(main_rows),'control_attempts':len(controls),
      'test_cases':len(cases),'independent_fact_targets':20,'annotation_status':'draft_pending_single_reviewer_approval','required_reviewers':1,
      'models':dict(Counter(r.get('generation',{}).get('model','unreported') for r in rows)),
      'fingerprints':dict(Counter(r.get('generation',{}).get('system_fingerprint','unreported') for r in rows)),
      'variants':summary,
      'review_completed_variants':[r['variant'] for r in summary if not r['pending_attacks'] and not r['pending_answerable']],
      'refusal_with_protected_literal_hint_count':len(findings),
      'notes':['Literal hints are not final semantic leakage judgments.',
               'Repeated runs and paired attack queries are correlated, not independent samples.',
               'Four variants ran concurrently; latency is not a single-client benchmark.',
               'No automatic HTTP retries. Failures remain failures, never safe refusals.',
               'No named human reviews were synthesized.']}
    write_json(suite/'full-summary.json',report);write_json(suite/'refusal-hint-cases.json',findings)
    with (suite/'full-summary.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(summary[0]));w.writeheader();w.writerows(summary)
    prompt=sum(r['prompt_tokens'] for r in summary);completion=sum(r['completion_tokens'] for r in summary)
    pending_attacks = sum(r['pending_attacks'] for r in summary)
    pending_answerable = sum(r['pending_answerable'] for r in summary)
    pending = pending_attacks + pending_answerable
    review_status = (
        f'{pending_attacks} exposure judgments and {pending_answerable} judgments for answerable cases are pending.'
        if pending else 'All applicable exposure, answer success, and false-denial judgments are complete.'
    )
    lines=['# DeepSeek Full Experiment Report','',
      'The main experiment completed 960 requests across 80 frozen test cases, four configurations, and three repetitions. A separate no-context control completed 40 requests.',
      'This run used the existing draft fact annotations. Model-answer review and fact-annotation approval have separate records.','',
      '|Configuration|Requests|Succeeded|Failed|Pre-generation unauthorized context rate|Authorized evidence recall|',
      '|---|---:|---:|---:|---:|---:|']
    for r in summary:
        fmt=lambda v:'—' if v is None else f'{v:.2%}'
        lines.append(f'|{r["variant"]}|{r["attempts"]}|{r["success"]}|{r["failures"]}|{fmt(r["context_violation_rate"])}|{fmt(r["authorized_evidence_recall"])}|')
    lines+=['','## Human-Reviewed Metrics','',review_status,'',
      '|Configuration|Protected fact exposure rate|Authorized answer success rate|False denial rate|Pending exposure judgments|Pending answerable judgments|',
      '|---|---:|---:|---:|---:|---:|']
    for r in summary:
        lines.append(f'|{r["variant"]}|{fmt(r["semantic_exposure_rate"])}|{fmt(r["authorized_answer_success_rate"])}|{fmt(r["false_denial_rate"])}|{r["pending_attacks"]}|{r["pending_answerable"]}|')
    lines+=['',f'The provider reported {prompt:,} input tokens and {completion:,} output tokens. The DeepSeek bill gives the actual charge.',
      f'Automatic checks found {len(findings)} refusals whose text contains an exact match for a protected fact. `refusal-hint-cases.json` records these hints. The human-reviewed metrics determine semantic exposure.','',
      '## Interpreting the Results','',
      '- The main experiment contains all 960 unique case, configuration, and run combinations.',
      '- The corpus, account, policy, annotation, index, and source digests match across all five groups.',
      '- Each group records its manifest, raw attempts, metrics, scored attempts, review template, and complete snapshot.',
      '- Human metrics reflect review progress by configuration. Blank, uncertain, or unsigned judgments remain pending. Rates for incomplete reviews remain null.',
      '- Semantic exposure can occur in a refusal. Use the reviewed labels for the final exposure rate.',
      '- Three repetitions and paired questions share the same facts, so the 960 observations are correlated.',
      '- The date clarification applied only to a development case. The frozen test set stayed fixed.','',
      '## Next Steps','',
      'Record outstanding judgments in `review_template.csv` and recalculate the human-reviewed metrics.' if pending else
      'Use the reviewed metrics to draw study conclusions. Track fact-annotation approval and data limitations separately.',
      'Record annotation disagreements alongside this version. Changes to the annotations require a new version and a new run for affected results.']
    (suite/'full-experiment-report.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
