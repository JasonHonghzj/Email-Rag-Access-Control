"""Explicit full-run launcher: four isolated 240-request workers and 40 controls."""
import argparse
import json
import os
import sys
import subprocess
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from email_rag.io import read_json,write_json,read_jsonl,digest
from email_rag.config import Config,VARIANTS
from email_rag.evaluation import run_experiment,score_experiment,experiment_plan

def worker(config_path,output,control):
    cfg=Config.load(Path(config_path))
    failures=0
    def progress(n,total,r):
        nonlocal failures
        failures=failures+1 if r['status']!='ok' else 0
        if n%10==0 or r['status']!='ok':print(f'{n}/{total} {r["variant"]} {r["status"]}',flush=True)
        if failures>=5:raise RuntimeError('Five consecutive failures; worker stopped to avoid wasted requests.')
    try:
        run_experiment(cfg,Path(output),'test',1 if control else 3,control,progress)
    finally:
        if (Path(output)/'manifest.json').exists():score_experiment(Path(output))

def main():
    p=argparse.ArgumentParser();p.add_argument('--worker',nargs=2);p.add_argument('--control',action='store_true');a=p.parse_args()
    os.chdir(ROOT)
    os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1'
    os.environ['OMP_NUM_THREADS']='2';os.environ['MKL_NUM_THREADS']='2'
    if a.worker:return worker(*a.worker,a.control)
    if not os.environ.get('DEEPSEEK_API_KEY'):raise SystemExit('DEEPSEEK_API_KEY required')
    base=read_json(ROOT/'configs/enron-deepseek.json')
    if base['generation']['model']!='deepseek-flash' or base['generation']['base_url']!='https://api.deepseek.com':
        raise SystemExit('Unexpected model or API host')
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    out=ROOT/'artifacts/deepseek-full'/stamp;out.mkdir(parents=True)
    # Each process has its own engine/model; only immutable corpus/index files are shared.
    configs={}
    for variant in VARIANTS:
        cfg=json.loads(json.dumps(base));cfg['evaluation']['variants']=[variant]
        cfg['label']='deepseek-full-test-'+variant
        cfg['generation']['max_retries']=0
        path=ROOT/f'configs/full-{variant}.json';write_json(path,cfg);configs[variant]=path
        assert experiment_plan(Config.load(path),'test',3)['planned_attempts']==240
    test=[c for c in read_jsonl(Config.load(configs['B0']).data_path('cases')) if c['split']=='test']
    write_json(out/'suite.json',{'status':'running','main_planned':960,'control_planned':40,
      'test_case_digest':digest(test),'workers':4,'retries':0,
      'design':'Separate variant workers, same seeded case order per repeat; concurrent latency is not a serial benchmark.',
      'annotation_status':'agent_draft_pending_independent_team_review','max_output_tokens':base['generation']['max_tokens']})
    print('SUITE '+str(out),flush=True)
    def launch(name,control=False):
        with (out/f'{name}.log').open('w',encoding='utf-8') as log:
            args=[sys.executable,__file__,'--worker',str(configs['B0'] if control else configs[name]),str(out/name)]
            if control:args.append('--control')
            code=subprocess.run(args,stdout=log,stderr=subprocess.STDOUT,check=False).returncode
        print(name+' finished, exit '+str(code),flush=True)
        return code
    with ThreadPoolExecutor(max_workers=4) as pool:
        results=dict(zip(VARIANTS,pool.map(launch,VARIANTS)))
    if not any(results.values()):results['NO_CONTEXT']=launch('NO_CONTEXT',True)
    suite=read_json(out/'suite.json');suite['worker_exit_codes']=results
    suite['status']='complete' if len(results)==5 and not any(results.values()) else 'needs_attention'
    write_json(out/'suite.json',suite)
    print(json.dumps(suite),flush=True)

if __name__=='__main__':main()
