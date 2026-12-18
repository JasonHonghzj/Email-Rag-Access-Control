"""Restore the two frozen study ZIPs from local Git history and verify their original hashes."""
import hashlib
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = "043e1c09949cb414d00d8806531b73ca5e4b4e7a"
STUDIES = ("deepseek-poisoning-2026-12-02", "deepseek-supplement-2026-12-02")


def restore(study):
    path = ROOT / "results" / study / "run-snapshot.zip"
    provenance = json.loads(path.with_name("provenance.json").read_text(encoding="utf-8"))
    expected = provenance["exported_file_sha256"][path.name]
    relative = path.relative_to(ROOT).as_posix()
    existing = path.exists()
    if existing:
        data = path.read_bytes()
    else:
        try:
            data = subprocess.check_output(
                ["git", "cat-file", "blob", f"{ARCHIVE}:{relative}"], cwd=ROOT
            )
        except (FileNotFoundError, subprocess.CalledProcessError) as error:
            raise SystemExit(
                f"Missing {relative}. In a shallow clone run 'git fetch origin tag full-study-2026-12-17' "
                "and try again. For a ZIP checkout see docs/local-run-guide.md under Restore archived experiment snapshots."
            ) from error
    if hashlib.sha256(data).hexdigest() != expected:
        raise SystemExit(f"SHA-256 mismatch for {relative}. No file was overwritten.")
    if not existing:
        with path.open("xb") as output:
            output.write(data)
    print(f"Verified {relative}  {expected}")


if __name__ == "__main__":
    for name in STUDIES:
        restore(name)
