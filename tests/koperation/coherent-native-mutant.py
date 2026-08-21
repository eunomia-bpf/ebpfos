#!/usr/bin/env python3
"""Create a coherent generator mutant for the pre-native KVM negative gate."""

from __future__ import annotations

import argparse
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    original = '"write": bytes.fromhex("0f22d8"),'
    mutated = '"write": bytes.fromhex("900f22d8"),'
    source = args.source.read_text()
    if source.count(original) != 1 or mutated in source:
        raise SystemExit("expected one clean CR3 write lowering")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(source.replace(original, mutated))
    args.output.chmod(0o755)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
