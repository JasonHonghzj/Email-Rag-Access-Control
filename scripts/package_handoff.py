"""Package only explicit project artifacts; exclude raw downloads, model weights and secrets."""
import hashlib
import json
import zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def main():
    output=ROOT.parent/'output';output.mkdir(exist_ok=True)
    target=output/'Email-RAG-Local-2026-11-10.zip'
    selected=[]
    for name in ('src','tests','scripts','configs','docs','data/demo','data/enron-research',
                 'artifacts/data-quality','artifacts/retrieval-analysis','artifacts/verification',
                 'artifacts/enron-qwen/local-dev-v2','artifacts/enron-qwen/local-control-v2'):
        folder=ROOT/name
        if folder.exists():selected.extend(p for p in folder.rglob('*') if p.is_file())
    for backend in ('bge','tfidf'):
        for suffix in ('dev','test','test-control'):
            selected.extend(p for p in (ROOT/f'artifacts/enron-{backend}-offline/verified-v3-{suffix}').rglob('*') if p.is_file())
        selected.append(ROOT/f'artifacts/enron-{backend}/index.json')
    selected += [ROOT/p for p in ('run.py','README.md','pyproject.toml','.gitignore',
                                  'requirements-local.lock.txt','artifacts/deepseek-plan.json')]
    selected=sorted(set(p for p in selected if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc'))
    if any(p.name.startswith('.env') for p in selected): raise SystemExit('Unexpected environment file')
    hashes={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in selected}
    with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in selected:z.write(p,'Email-Rag-Access-Control/'+p.relative_to(ROOT).as_posix())
        z.writestr('Email-Rag-Access-Control/HANDOFF-SHA256.json',json.dumps(hashes,indent=2))
    with zipfile.ZipFile(target) as z:
        assert z.testzip() is None
    print(json.dumps({'zip':str(target),'files':len(selected),'bytes':target.stat().st_size},indent=2))

if __name__=='__main__':main()
