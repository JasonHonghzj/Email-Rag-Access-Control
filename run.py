"""Run from a source checkout without installing packages: python run.py --help."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from email_rag.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
