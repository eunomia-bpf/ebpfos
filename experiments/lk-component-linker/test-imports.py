#!/usr/bin/env python3
"""Compatibility command for the C++ binary-BTF package controls.

The old test imported deleted Python route generators. Those controls are
superseded by test-packages.py; this entry point only orchestrates that test.
"""
import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--linker', type=Path, default=os.environ.get(
        'LK_LINKER', ROOT / '.build/lk-component-linker/link'))
    parser.add_argument('--btf-versions', type=Path, default=os.environ.get(
        'LK_BTF_VERSIONS', ROOT / '.build/lk-component-linker/btf-tools/btf-versions'))
    args = parser.parse_args()
    return subprocess.call([sys.executable,
                            str(ROOT / 'tools/componentizer/component_link/test-packages.py'),
                            '--linker', str(args.linker), '--btf-versions', str(args.btf_versions)])


if __name__ == '__main__':
    raise SystemExit(main())
