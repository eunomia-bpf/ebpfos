#!/usr/bin/env python3
"""Closed source pointer cells and actual compiler pointer forwarding."""
from pathlib import Path
import importlib.util
import gzip
import sys

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('u_global_cell_differential',
    ROOT / 'experiments/u-imports/address-equality-20261012.py')
runner = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = runner
spec.loader.exec_module(runner)
runner.BUILD = ROOT / '.build/u-global-pointer-cells'
runner.RAW = ROOT / 'results/u-global-pointer-cells-20261012'

if __name__ == '__main__':
    runner.main('image_global_cell_source.c', 'global-pointer-cells', optimize=True)
    (runner.RAW / (Path(__file__).name + '.gz')).write_bytes(gzip.compress(Path(__file__).read_bytes()))
