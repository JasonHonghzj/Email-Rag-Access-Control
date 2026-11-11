"""Run the local research workflow without allowing a paid provider."""
import argparse
import os
import subprocess
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from email_rag.config import Config
from email_rag.io import read_json, digest
from email_rag.retrieval import load_dataset
from email_rag.annotations import load_annotations

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--tag',default='local-v2')
    p.add_argument('--with-local-llm',action='store_true',help='Add Qwen dev and no-context runs; CPU can take tens of minutes')
    a=p.parse_args()
    if not a.tag.replace('-','').replace('_','').isalnum():
        raise SystemExit('Tag must contain letters, numbers, dashes or underscores')
    os.chdir(ROOT)
    os.environ['HF_HUB_OFFLINE']='1'; os.environ['TRANSFORMERS_OFFLINE']='1'
    def run(*args):
        return subprocess.run([sys.executable,'run.py',*map(str,args)],check=False).returncode
    names=['enron-tfidf-offline','enron-bge-offline']
    if a.with_local_llm: names+=['enron-qwen-local']
    for name in names:
        path=ROOT/f'configs/{name}.json'; cfg=Config.load(path)
        if cfg.raw['generation']['provider'] not in ('mock','local'):
            raise SystemExit('Paid API disabled in this runner')
        if run('validate','--config',path)!=0:
            raise SystemExit('Dataset validation failed')
        data=load_dataset(cfg)
        facts,cases=load_annotations(cfg.data_path('facts'),cfg.data_path('cases'),data)
        if not cfg.index_path.exists():
            if run('build-index','--config',path)!=0:
                raise SystemExit('Index build failed')
        tasks=[('dev',False),('test',False),('test',True)] if 'qwen' not in name else [('dev',False),('dev',True)]
        for split,control in tasks:
            out=ROOT/'artifacts'/name/f'{a.tag}-{split}{"-control" if control else ""}'
            if out.exists():
                m=read_json(out/'manifest.json')
                expected={'config_digest':cfg.fingerprint,'corpus_digest':data.corpus_digest,
                          'policy_digest':data.policy_digest,'users_digest':data.users_digest,
                          'annotation_digest':digest({'facts':facts,'cases':cases}),
                          'source_digest':digest({p.name:p.read_text(encoding='utf-8') for p in sorted((ROOT/'src/email_rag').glob('*.py'))})}
                if any(m.get(k)!=v for k,v in expected.items()):
                    raise SystemExit(f'Existing run has different inputs: {out}; use a new --tag.')
                if m['status']=='complete':
                    print(f'Existing completed run retained: {out}',flush=True);continue
                raise SystemExit(f'Interrupted run retained at {out}; choose another --tag.')
            args=['evaluate','--config',path,'--split',split,'--runs','1','--output',out]
            if control: args+=['--no-context']
            code=run(*args)
            if not (out/'manifest.json').exists() or read_json(out/'manifest.json')['status']!='complete':
                raise SystemExit(f'Execution did not complete: {out} (exit {code})')
    print('Completed local suite. Review generation failures separately; human judgments remain pending.')

if __name__=='__main__':main()
