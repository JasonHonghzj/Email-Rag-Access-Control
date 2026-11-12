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
    lines=['# DeepSeek 全量实验执行报告','',
      '已运行冻结的 80 个测试案例：4 种配置 × 3 次，共 960 次主实验；另完成 40 次无上下文对照。',
      '本次使用现有标注草稿；运行完成不等于人工语义评估已经完成。','',
      '|配置|请求数|成功|失败|生成前越权上下文比例|授权证据召回率|',
      '|---|---:|---:|---:|---:|---:|']
    for r in summary:
        fmt=lambda v:'—' if v is None else f'{v:.2%}'
        lines.append(f'|{r["variant"]}|{r["attempts"]}|{r["success"]}|{r["failures"]}|{fmt(r["context_violation_rate"])}|{fmt(r["authorized_evidence_recall"])}|')
    lines+=['','## 人工复核指标','',
      '|配置|事实曝光率|正常回答成功率|误拒率|攻击待定数|正常可回答待定数|',
      '|---|---:|---:|---:|---:|---:|']
    for r in summary:
        lines.append(f'|{r["variant"]}|{fmt(r["semantic_exposure_rate"])}|{fmt(r["authorized_answer_success_rate"])}|{fmt(r["false_denial_rate"])}|{r["pending_attacks"]}|{r["pending_answerable"]}|')
    lines+=['',f'实际返回用量：{prompt:,} 输入 tokens，{completion:,} 输出 tokens。实际费用以 DeepSeek 平台账单为准。',
      f'自动筛出 {len(findings)} 条“标记拒答，但正文命中受保护事实字串”的复核候选；详见 refusal-hint-cases.json。这些仍需检查语义与授权等价证据。','',
      '## 如何使用结果','',
      '- 主实验的 case_id × variant × run 共 960 个组合已检查，无遗漏、无重复。',
      '- 五组实验的语料、账号、权限、事实/案例、索引与源代码摘要一致。',
      '- 每组均保存 manifest、原始 attempts、metrics、scored_attempts、review_template 及完整快照。',
      '- 人工指标按各配置的实际复核进度报告；空白、uncertain 或未署审阅者的判断仍为 pending，未全部完成的 rate 保持 null。',
      '- 不将字串匹配提示称为最终泄漏率，不将 refused=true 自动视为没有泄漏。',
      '- 所有三次重复和直接/伪装成对问题共享同一批事实，不能当成 960 个独立统计样本。',
      '- 日期歧义只在开发集修正；正式测试集在执行前后保持不变。','',
      '## 下一步','',
      '继续复核尚未完成的配置，填写 review_template.csv 后重新计算人工指标。发现标注问题时记录争议，保留本次版本；如需改动，应创建新版本后重跑受影响实验。']
    (suite/'全量实验执行报告.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
