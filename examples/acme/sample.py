#!/usr/bin/env python3
"""Run the Acme sample from the client's brief to the landing brief. Acme and every figure are invented.

python3 examples/acme/sample.py [--out FOLDER]
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent.parent / "skills" / "product-discovery" / "scripts"


def run(script: str, *args: object) -> None:
    print(f"\n$ {script}", flush=True)
    subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)], check=True)


def main() -> int:
    ap = argparse.ArgumentParser(description="Run the Acme sample.")
    ap.add_argument("--out", type=Path, default=HERE)
    out = ap.parse_args().out
    figs = [out / "run" / f"{n}.json" for n in ("claim", "gate", "economics")]
    run(
        "claim_check.py",
        HERE / "groups.csv",
        "--better",
        "same day",
        "--source",
        "Acme quote log, June 2026 (illustrative)",
        "--from",
        "2026-06-01",
        "--to",
        "2026-06-30",
        "--as-of",
        "2026-07-20",
        "--illustrative",
        "--out",
        figs[0],
    )
    run("gate.py", "--passed", 6, "--total", 6, "--target", 40, "--source", "Acme first test (illustrative)", "--as-of", "2026-07-20", "--illustrative", "--out", figs[1])
    run("economics.py", HERE / "economics-inputs.json", "--out", figs[2])
    run("page.py", HERE / "discovery.json", "--figures", *figs, "--brief", HERE / "client-brief.md", "--out", out, "--stem", "product-discovery")
    run("handoff.py", HERE / "discovery.json", "--out", out / "briefs" / "quote-drafting.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
