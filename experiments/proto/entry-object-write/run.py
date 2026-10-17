#!/usr/bin/env python3
"""Reuse the committed field-control build and KVM transport for this input."""
import gzip
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIBRARY = HERE / '../archive/typed-memory/entry-object-fields/run.py'

if __name__ == '__main__':
    spec = importlib.util.spec_from_file_location('prototype_runner', LIBRARY)
    runner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runner)
    runner.HERE = HERE
    # The shared runner snapshots and builds this directory's actual C/C++ input.
    saved = LIBRARY.read_bytes()
    try:
        runner.main()
    finally:
        if '--out' in sys.argv:
            out = Path(sys.argv[sys.argv.index('--out') + 1])
            if out.is_dir():
                (out / 'runner-library.py.gz').write_bytes(gzip.compress(saved))
