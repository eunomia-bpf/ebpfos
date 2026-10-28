#!/usr/bin/env python3
"""Orchestrate the C++ BTF report tool; all type analysis stays in libbpf/C++."""
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_TOOL = ROOT / '.build/m3-cpp-port/btf-versions'


def read_btf(path, *, elf=None, tool=DEFAULT_TOOL):
    tool = Path(tool)
    if tool == DEFAULT_TOOL and not tool.exists():
        subprocess.run(['sh', ROOT/'tools/componentizer/btf/build-btf-tools.sh', tool.parent], check=True)
    command = [tool, '--btf', Path(path), '--out', '-']
    if elf is not None:
        command += ['--elf', Path(elf)]
    return json.loads(subprocess.check_output(command, text=True))
