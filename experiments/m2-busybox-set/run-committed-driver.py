#!/usr/bin/env python3
"""Execute one committed whole-kernel driver snapshot from its normal path."""

import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SOURCE = "tools/componentizer/whole_kernel/run.py"


def main():
    if len(sys.argv) < 3:
        raise SystemExit("usage: run-committed-driver.py REVISION RUN_ARGS...")
    revision = sys.argv[1]
    source = subprocess.check_output(
        ["git", "show", f"{revision}:{SOURCE}"], cwd=ROOT)
    path = ROOT / SOURCE
    sys.path.insert(0, str(path.parent))
    sys.argv = [str(path), *sys.argv[2:]]
    exec(compile(source, str(path), "exec"),
         {"__name__": "__main__", "__file__": str(path)})


if __name__ == "__main__":
    main()
