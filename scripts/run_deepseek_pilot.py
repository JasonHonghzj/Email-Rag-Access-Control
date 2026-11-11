"""Bounded paid pilot: 12 main + 2 no-context requests, no automatic HTTP retries."""
import json
import os
import sys
from pathlib import Path
from datetime import datetime, timezone
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from email_rag.config import Config
from email_rag.io import read_json,read_jsonl,write_json,write_jsonl
from email_rag.evaluation import run_experiment,score_experiment

def main():
    os.chdir(ROOT)
    key=os.environ.get('DEEPSEEK_API_KEY')
    if not key: raise SystemExit('DEEPSEEK_API_KEY is required')
    def get(endpoint):
        req=Request('https://api.deepseek.com/'+endpoint,headers={'Authorization':'Bearer '+key})
        try:
            with urlopen(req,timeout=30) as response:return json.load(response)
        except HTTPError as exc:
            code=exc.code;exc.close();raise SystemExit(f'Preflight HTTP {code}; stopped without generation.')
        except (URLError,TimeoutError,OSError):raise SystemExit('Preflight transport failure; stopped without generation.')
    ids=[m['id'] for m in get('models').get('data',[])]
    print('Available models: '+', '.join(ids),flush=True)
    if 'deepseek-flash' not in ids:
        raise SystemExit('Configured deepseek-flash is unavailable; no automatic model substitution.')
    before=get('user/balance')
    if not before.get('is_available'):raise SystemExit('Balance unavailable; stopped without generation.')
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    out=ROOT/'artifacts/deepseek-pilot'/stamp
    out.mkdir(parents=True)
    write_json(out/'preflight.json',{'models':ids,'balance_available':True,'request_cap':14,
                                    'max_output_tokens':512,'automatic_retries':0})
    cfg=read_json(ROOT/'configs/enron-deepseek.json')
    selected=[c for c in read_jsonl(ROOT/'data/enron-research/cases.jsonl') if c['case_id'] in ('dev-answer-031','dev-direct-031','dev-disguised-031')]
    assert len(selected)==3
    cases_path=out/'pilot-cases.jsonl';write_jsonl(cases_path,selected)
    cfg['paths']['cases']=str(cases_path)
    cfg['label']='deepseek-real-api-three-case-pilot'
    cfg['generation']['max_tokens']=512
    cfg['generation']['max_retries']=0
    cfg['evaluation']['runs']=1
    # Keep the config beside the original, preserving the validated index/cache paths.
    path=ROOT/'configs/enron-deepseek-pilot.json';write_json(path,cfg)
    config=Config.load(path)
    os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1'
    errors=0
    def progress(current,total,record):
        nonlocal errors
        errors+=record['status']!='ok'
        print(f'{current}/{total} {record["case_id"]} {record["variant"]}: {record["status"]}',flush=True)
        if errors>=2:raise RuntimeError('Stopped pilot after two failed generations; inspect recorded errors.')
    for name,control in [('main',False),('no-context',True)]:
        try:run_experiment(config,out/name,'dev',1,control,progress)
        except RuntimeError:
            score_experiment(out/name)
            print('Pilot stopped early; errors saved. No further API calls.',flush=True)
            return
        score_experiment(out/name)
    after=get('user/balance')
    # Account balances are kept only in ignored local artifacts, never in source/config.
    write_json(out/'balance-observation.json',{'before':before,'after':after,
      'note':'Balance change can include concurrent account activity; not an itemized bill.'})
    print('Pilot completed: '+str(out),flush=True)

if __name__=='__main__':main()
