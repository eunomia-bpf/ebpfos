#!/usr/bin/env python3
"""Run the C++ KOperation data tests (--plugin PATH required)."""
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[3]
if __name__ == '__main__':
    runpy.run_path(str(ROOT / 'tools/componentizer/plan/test_koperation_data.py'),
                   run_name='__main__')
