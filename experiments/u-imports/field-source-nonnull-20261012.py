#!/usr/bin/env python3
"""Actual nullable producers, guarded pointer stores and checked global calls."""
from pathlib import Path
import gzip
import importlib.util
import sys
ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('u_field_nonnull_differential',
    ROOT / 'experiments/u-imports/address-equality-20261012.py')
runner = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = runner
spec.loader.exec_module(runner)
runner.BUILD = ROOT / '.build/u-field-source-nonnull/differential'
runner.RAW = ROOT / 'results/u-field-source-nonnull-20261012'
if __name__ == '__main__':
    runner.main('field_nonnull_source.c', 'field-source-nonnull',
                expected_arguments=3, return_only=True)
    (runner.RAW / (Path(__file__).name + '.gz')).write_bytes(gzip.compress(Path(__file__).read_bytes()))
