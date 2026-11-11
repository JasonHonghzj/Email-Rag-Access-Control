"""Reproducible, filtered 400-message research subset; preserves preliminary import."""
import sys
import random
from collections import Counter
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from email_rag.ingest import parse_email
from email_rag.dataset import Dataset, participant_policies
from email_rag.io import read_json, write_json, write_jsonl

def main():
    raw = ROOT / 'data/raw-enron'
    out = ROOT / 'data/enron-research'
    if out.exists():
        raise SystemExit('Output already exists; preserve frozen data.')
    provenance = {r['file']: r for r in read_json(raw / 'source-manifest.json')['files']}
    docs, excluded, errors = {}, Counter(), []
    for n, path in enumerate(sorted(raw.glob('*.eml')), 1):
        try:
            d = parse_email(path, raw)
            if d is None:
                excluded['empty_or_unparseable'] += 1
            elif 'CALENDAR ENTRY:' in d.body:
                excluded['calendar_migration'] += 1
            elif not d.sender.endswith('@enron.com') or d.sender in ('no.address@enron.com', 'outlook.team@enron.com'):
                excluded['external_or_system_sender'] += 1
            elif len(d.body.split()) < 20:
                excluded['under_20_words'] += 1
            elif d.document_id in docs:
                excluded['duplicate_identity'] += 1
            else:
                docs[d.document_id] = d
        except (ValueError, OSError, TypeError) as exc:
            errors.append({'file':path.name,'error':type(exc).__name__})
        if n % 500 == 0:
            print(f'Parsed {n}; eligible {len(docs)}', flush=True)
    counts = Counter(d.sender for d in docs.values())
    addresses = sorted(counts, key=lambda a:(-counts[a], a))[:20]
    users = {'users':[{'user_id':f'u{i:03d}','emails':[a]} for i,a in enumerate(addresses,1)]}
    pool = [d for d in docs.values() if set(addresses).intersection((d.sender,*d.recipients,*d.cc))]
    random.Random(593).shuffle(pool)
    assert len(pool)>=400
    chosen = sorted(pool[:400], key=lambda d:d.document_id)
    policies = participant_policies(chosen,users,'participants-research-v1')
    dataset = Dataset(chosen,users,policies)
    write_jsonl(out/'corpus.jsonl',[d.to_dict() for d in chosen])
    write_json(out/'users.json',users)
    write_json(out/'policies.json',policies)
    write_json(out/'facts.json',{'facts':[]})
    write_jsonl(out/'cases.jsonl',[])
    write_json(out/'preparation.json',{
        'seed':593,'scanned':n,'eligible_unique':len(docs),'selected':400,
        'excluded':dict(excluded),'errors':errors,'corpus_digest':dataset.corpus_digest,
        'policy_digest':dataset.policy_digest,
        'sampling':'seeded sample of filtered first 5000 archive-order messages; NOT full-corpus representative',
        'policy':'synthetic exact sender/to/cc; no group expansion; public emails simulate confidential enterprise data',
        'source_url':read_json(raw/'source-manifest.json')['url'],
        'selected_provenance':{d.document_id:provenance[d.source] for d in chosen}})
    print(f'Prepared {len(chosen)} messages and {len(users["users"])} accounts',flush=True)

if __name__=='__main__':
    main()
