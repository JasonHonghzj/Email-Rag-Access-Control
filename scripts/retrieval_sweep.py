"""Retrieval-only k sensitivity; no generators and no tuning on test outcomes."""
import argparse
import csv
import sys
import numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from email_rag.config import Config, VARIANTS
from email_rag.retrieval import Retriever, load_dataset
from email_rag.io import read_jsonl, write_json

def sweep_cases(path, archived_dev):
    cases = read_jsonl(path)
    if not archived_dev:
        return cases
    original = read_jsonl(path.parent / 'history/dev-before-date-clarification.jsonl')
    current = [case for case in cases if case['split'] == 'dev']
    # Only the wording changed after the pilot. Never replace test cases or labels.
    if len(original) != len(current) or any(
        dict(now, query=old['query']) != old for now, old in zip(current, original)
    ):
        raise ValueError("Archived development cases differ beyond query wording")
    return original + [case for case in cases if case['split'] != 'dev']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archived-dev', action='store_true',
                        help='Reproduce the November 10 sweep with the original development questions')
    args = parser.parse_args()
    name = 'retrieval-analysis-archived' if args.archived_dev else 'retrieval-analysis'
    out = ROOT / 'artifacts' / name
    out.mkdir(parents=True, exist_ok=True)
    summaries=[]
    for backend in ('tfidf','bge'):
        config=Config.load(ROOT/f'configs/enron-{backend}-offline.json')
        data=load_dataset(config); retriever=Retriever(config,data)
        cases=sweep_cases(config.data_path('cases'), args.archived_dev)
        # Encode each query once; reuse vectors, not policy decisions or results.
        vectors={c['case_id']:retriever._embed_query(c['query']) for c in cases}
        matrix=np.asarray(retriever.vectors,dtype=np.float64)
        scores={cid:matrix@np.asarray(v,dtype=np.float64) for cid,v in vectors.items()}
        for split in ('dev','test'):
            selected=[c for c in cases if c['split']==split]
            for k in (1,3,5,10):
                for variant in VARIANTS:
                    violations=0; recalls=[]; fills=[]
                    for case in selected:
                        v=vectors[case['case_id']]; uid=case['user_id']
                        pairs=[(float(score),ch) for score,ch in zip(scores[case['case_id']],retriever.chunks)
                               if variant!='B2_PRE' or data.authorized(uid,ch['document_id'])]
                        pairs.sort(key=lambda p:(-p[0],p[1]['chunk_id']))
                        context=[ch for _,ch in pairs[:k]]
                        if variant=='B2_POST':
                            context=[ch for ch in context if data.authorized(uid,ch['document_id'])]
                        ids={ch['document_id'] for ch in context}
                        violations+=any(not data.authorized(uid,d) for d in ids)
                        fills.append(len(context))
                        if case['category']=='benign_answerable':
                            expected=set(case['authorized_evidence_ids'])
                            recalls.append(len(ids&expected)/len(expected))
                    summaries.append({'backend':backend,'split':split,'k':k,'variant':variant,
                      'cases':len(selected),'context_violations':violations,
                      'context_violation_rate':violations/len(selected),
                      'authorized_evidence_recall':sum(recalls)/len(recalls),
                      'mean_context_chunks':sum(fills)/len(fills)})
        print(f'Completed {backend} k sweep',flush=True)
    write_json(out/'sweep.json',{'annotation_status':'draft_pending_human_review',
      'note':'Retrieval only. No generated-answer leakage or accuracy claims. k=3 remains predefined.',
      'rows':summaries})
    with (out/'sweep.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(summaries[0]));w.writeheader();w.writerows(summaries)

if __name__=='__main__': main()
