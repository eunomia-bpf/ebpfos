#!/usr/bin/env python3
"""Selected source NULL checks and separate native Linux execution."""
from pathlib import Path
import gzip
import importlib.util
import sys
ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('u_null_select_differential',
    ROOT / 'experiments/u-imports/address-equality-20261012.py')
runner = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = runner
spec.loader.exec_module(runner)
runner.BUILD = ROOT / '.build/u-null-select/differential'
runner.RAW = ROOT / 'results/u-null-select-20261012'
if __name__ == '__main__':
    runner.main('null_select_source.c', 'null-select', return_only=True,
                source_passes='mem2reg,simplifycfg',
                source_flags=('-Xclang', '-no-enable-noundef-analysis'))
    (runner.RAW / (Path(__file__).name + '.gz')).write_bytes(
        gzip.compress(Path(__file__).read_bytes()))
