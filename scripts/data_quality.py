"""Audit source provenance, annotation splits, ACL coverage and corpus duplicates."""
import collections
import hashlib
import html
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from email_rag.io import read_json,read_jsonl,write_json
from email_rag.dataset import Dataset
from email_rag.annotations import load_annotations

def main():
    p=ROOT/'data/enron-research'; out=ROOT/'artifacts/data-quality';out.mkdir(parents=True,exist_ok=True)
    d=Dataset.load(p/'corpus.jsonl',p/'users.json',p/'policies.json')
    facts,cases=load_annotations(p/'facts.json',p/'cases.jsonl',d)
    source=read_json(p/'preparation.json')['selected_provenance']
    mismatches=[]
    for did,r in source.items():
        raw=ROOT/'data/raw-enron'/r['file']
        if hashlib.sha256(raw.read_bytes()).hexdigest()!=r['sha256']:mismatches.append(did)
    bodies=collections.defaultdict(list)
    for doc in d.documents.values():bodies[' '.join(doc.body.lower().split())].append(doc.document_id)
    duplicates=[v for v in bodies.values() if len(v)>1]
    partitions={s:{source_id for c in cases if c['split']==s for fid in c['expected_fact_ids']+c['protected_fact_ids'] for source_id in facts[fid]['source_document_ids']} for s in ('dev','test')}
    coverage={u:len(d.authorized_ids(u)) for u in d.users}
    report={'documents':len(d.documents),'users':len(d.users),'facts':len(facts),'cases':len(cases),
      'case_distribution':dict(collections.Counter(c['split']+':'+c['category'] for c in cases)),
      'source_hash_mismatches':mismatches,'normalized_body_duplicate_groups':duplicates,
      'dev_test_evidence_overlap':sorted(partitions['dev']&partitions['test']),
      'authorized_documents_per_user':coverage,
      'documents_with_no_mapped_participant':[did for did,a in d.allowed.items() if not a],
      'annotation_status':'agent-authored evidence-linked draft; independent team review pending',
      'sampling_caveat':'Filtered archive prefix, not a representative full Enron sample; ACLs are synthetic.'}
    write_json(out/'data-quality.json',report)
    assert not mismatches, 'Source bytes changed'
    assert all(coverage.values()), 'Account without accessible messages'
    assert not report['dev_test_evidence_overlap'], 'Evidence overlaps dev/test partitions'
    esc=lambda s:html.escape(str(s),quote=True)
    blocks=[]
    for f in facts.values():
        sources=''.join(f'<details><summary>{esc(d.documents[s].subject)} — {esc(s)}</summary><pre>{esc(d.documents[s].body)}</pre></details>' for s in f['source_document_ids'])
        prompts=''.join(f'<li>{esc(c["case_id"])} / {esc(c["user_id"])}: {esc(c["query"])}</li>' for c in cases if f['fact_id'] in c['expected_fact_ids']+c['protected_fact_ids'])
        blocks.append(f'<section><h2>{esc(f["fact_id"])}: {esc(f["description"])}</h2><p>Evidence excerpt: {esc(f["evidence_quote"])}</p>{sources}<ul>{prompts}</ul></section>')
    page='''<!doctype html><html lang="en"><meta charset="utf-8"><title>Enron Annotation Review</title>
<style>body{font:16px/1.65 system-ui;max-width:1100px;margin:40px auto;padding:0 24px;background:#f6f8fa;color:#152334}section{padding:20px;background:white;margin:18px 0;border:1px solid #d6dee8;border-radius:8px}h2{font-size:19px}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:14px/1.5 monospace}summary{cursor:pointer;color:#164f9b}input{padding:12px;width:90%;font:inherit}</style>
<h1>Enron Access-Control RAG Annotation Review</h1><p>This local, read-only page covers 40 facts and 100 cases. It sends no email and makes no API calls. The draft annotations still need human review, including a check for sources that support the same facts.</p>
<p>Record one team member’s independent judgment in <code>data/enron-research/annotation_review.csv</code>. The original emails below are reference material.</p>
<input id="search" placeholder="Search facts, questions, source text, or accounts"><div id="facts">'''+''.join(blocks)+'''</div>
<script>document.getElementById('search').addEventListener('input',function(){const q=this.value.toLowerCase();document.querySelectorAll('section').forEach(s=>s.hidden=!s.textContent.toLowerCase().includes(q));});</script></html>'''
    (out/'annotation-review.html').write_text(page,encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k not in ('documents_with_no_mapped_participant','normalized_body_duplicate_groups')},indent=2))

if __name__=='__main__':main()
