#!/usr/bin/env python3
"""Report reappearing Python paths from the generator cleanup; never gate a run."""

import argparse
import csv
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def restored_paths(root, removed):
    return [{"path": path, "role": "test" if Path(path).name.startswith(
                ("test_", "test-")) else "implementation"}
            for path in removed if (root / path).is_file()]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--removed-by", default="bf36c005")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    def git(*arguments):
        return subprocess.check_output(["git", *arguments], cwd=ROOT, text=True).strip()

    removed = [path for path in git("show", "--format=", "--name-only",
                                   "--diff-filter=D", args.removed_by).splitlines()
               if Path(path).suffix == ".py"]
    restored = restored_paths(ROOT, removed)
    summary = {"cleanup_commit": git("rev-parse", args.removed_by),
               "inspected_revision": git("rev-parse", "HEAD"),
               "removed_python_paths": len(removed), "present": len(restored),
               "implementation_paths": sum(r["role"] == "implementation" for r in restored),
               "test_paths": sum(r["role"] == "test" for r in restored),
               "note": "Filesystem snapshot only; presence does not establish runtime use."}
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / "restored.tsv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=("path", "role"),
                                delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(restored)
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
