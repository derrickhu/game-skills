#!/usr/bin/env python3
"""
One-shot orchestrator for game-softcopyright-pipeline:
Runs build_source_pdf -> build_doc_pdf -> build_info_and_audit in sequence.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python3 run_pipeline.py <manifest.json> [--render-pages <dir>]")
        sys.exit(1)

    scripts_dir = Path(__file__).resolve().parent
    manifest = sys.argv[1]
    extra = sys.argv[2:]

    steps = [
        [sys.executable, str(scripts_dir / "build_source_pdf.py"), manifest],
        [sys.executable, str(scripts_dir / "build_doc_pdf.py"), manifest],
        [sys.executable, str(scripts_dir / "build_info_and_audit.py"), manifest, *extra],
    ]
    for cmd in steps:
        res = subprocess.run(cmd)
        if res.returncode != 0:
            sys.exit(res.returncode)


if __name__ == "__main__":
    main()
