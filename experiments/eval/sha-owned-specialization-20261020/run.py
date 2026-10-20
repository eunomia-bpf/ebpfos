#!/usr/bin/env python3
"""Probe a component-local source-helper specialization using existing LLVM IPO."""
import os,sys
from pathlib import Path
here=Path(__file__).resolve().parent
os.execv(sys.executable,[sys.executable,str(here.parent/'sha-no-unroll-20261020/run.py'),'--owned-specialize','--repeats','2','--report-dir',str(here),*sys.argv[1:]])
