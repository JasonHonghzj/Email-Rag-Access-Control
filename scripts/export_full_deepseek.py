"""Export a complete local experiment archive and compact GitHub results."""
import argparse
import hashlib
import json
import shutil
import zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def main():
    p=argparse.ArgumentParser();p.add_argument('suite',type=Path);a=p.parse_args();suite=a.suite.resolve()
    report=json.loads((suite/'full-summary.json').read_text(encoding='utf-8'))
    if report['main_attempts']!=960 or report['control_attempts']!=40:
        raise SystemExit('Full-run coverage has not been verified')
    if not (suite/'full-experiment-report.md').is_file():
        raise SystemExit('Generate full-experiment-report.md with summarize_full_deepseek.py before exporting')
    target=ROOT/'results/deepseek-full-2026-11-11'
    if target.exists():raise SystemExit('Published result directory exists; refusing overwrite')
    target.mkdir(parents=True)
    for name in ['suite.json','full-summary.json','full-summary.csv','refusal-hint-cases.json','full-experiment-report.md']:
        shutil.copy2(suite/name,target/name)
    for variant in ['B0','B1','B2_POST','B2_PRE','NO_CONTEXT']:
        (target/variant).mkdir()
        for name in ['manifest.json','metrics.json','attempts.jsonl','review_template.csv']:
            shutil.copy2(suite/variant/name,target/variant/name)
    output=ROOT.parent/'output';output.mkdir(exist_ok=True)
    archive=output/'DeepSeek-Full-2026-11-11.zip'
    files=sorted(p for p in suite.rglob('*') if p.is_file())
    hashes={p.relative_to(suite).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for f in files:z.write(f,'deepseek-full/'+f.relative_to(suite).as_posix())
        z.writestr('deepseek-full/SHA256.json',json.dumps(hashes,indent=2))
    with zipfile.ZipFile(archive) as z:
        if z.testzip() is not None:raise SystemExit('Archive verification failed')
    print(json.dumps({'github_results':str(target),'archive':str(archive),'bytes':archive.stat().st_size}))

if __name__=='__main__':main()
