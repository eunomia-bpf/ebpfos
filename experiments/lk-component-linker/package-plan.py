#!/usr/bin/env python3
"""Orchestrate the C++ selected-package planner for historical LK diagnostics.

No code generation or source/IR/BTF text parsing belongs here. This compatibility
API keeps the old runner usable; it does not establish the L1 direct-entry path.
"""
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]


def _resolve(paths, image_btf=None):
    linker = Path(os.environ.get('LK_LINKER', ROOT / '.build/lk-component-linker/link'))
    if not linker.is_file():
        raise ValueError(f'build the C++ component linker first: {linker}')
    with tempfile.TemporaryDirectory(prefix='lk-selected-packages-') as directory:
        work = Path(directory)
        packages, result = work / 'packages.txt', work / 'plan.json'
        packages.write_text(''.join(str(Path(path).resolve()) + '\n' for path in paths))
        command = [str(linker), '--packages', str(packages), '--plan-out', str(result)]
        if image_btf is not None:
            command += ['--image-btf', str(image_btf)]
        completed = subprocess.run(command, text=True, capture_output=True)
        if completed.returncode:
            raise ValueError(completed.stderr or completed.stdout)
        return json.loads(result.read_text())


def plan(paths):
    return _resolve(paths)


def verify_image(paths, image_btf, bpftool=None):
    # bpftool remains an ignored compatibility argument for the historical runner.
    # libbpf's binary C API performs all signature and layout checks in link.cpp.
    return _resolve(paths, image_btf)
