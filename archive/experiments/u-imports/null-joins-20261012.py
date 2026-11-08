#!/usr/bin/env python3
"""A source NULL check on a nullable pointer join, with separate native execution."""
from pathlib import Path
import gzip
import importlib.util
import sys
ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('u_null_join_differential',
    ROOT / 'experiments/u-imports/address-equality-20261012.py')
runner = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = runner
spec.loader.exec_module(runner)
runner.BUILD = ROOT / '.build/u-null-joins/differential'
runner.RAW = ROOT / 'results/u-null-joins-20261012'
if __name__ == '__main__':
    runner.main('null_join_source.c', 'null-joins', return_only=True)
    (runner.RAW / (Path(__file__).name + '.gz')).write_bytes(
        gzip.compress(Path(__file__).read_bytes()))
