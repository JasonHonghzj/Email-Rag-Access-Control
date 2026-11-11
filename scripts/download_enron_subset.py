"""Download a bounded archive prefix from CMU; never extract arbitrary paths."""
import hashlib
import json
import tarfile
import urllib.request
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'data' / 'raw-enron'
URL = 'https://www.cs.cmu.edu/~enron/enron_mail_20150507.tar.gz'

def main():
    if (DEST / 'source-manifest.json').exists():
        raise SystemExit('A completed source download already exists; refusing to overwrite it.')
    DEST.mkdir(parents=True, exist_ok=True)
    records = []
    with urllib.request.urlopen(URL, timeout=120) as response:
        with tarfile.open(fileobj=response, mode='r|gz') as archive:
            for member in archive:
                if not member.isfile() or member.size > 1024 * 1024:
                    continue
                parts = member.name.replace('\\', '/').split('/')
                if '..' in parts or not parts or parts[0] != 'maildir':
                    continue
                # Numbered filenames avoid Windows reserved names and trailing dots.
                payload = archive.extractfile(member).read()
                path = DEST / f'{len(records):06d}.eml'
                path.write_bytes(payload)
                records.append({'file': path.name, 'archive_member': member.name,
                                'sha256': hashlib.sha256(payload).hexdigest()})
                if len(records) % 500 == 0:
                    print(f'Downloaded {len(records)} messages', flush=True)
                if len(records) >= 5000:
                    break
    (DEST / 'source-manifest.json').write_text(json.dumps({
        'url': URL, 'retrieved_at': datetime.now(timezone.utc).isoformat(),
        'sampling': 'first 5000 regular messages in archive order; not uniform corpus sampling',
        'files': records}, indent=2), encoding='utf-8')
    print(f'Saved {len(records)} messages to {DEST}', flush=True)

if __name__ == '__main__':
    main()
