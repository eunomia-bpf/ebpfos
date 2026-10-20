#!/usr/bin/env python3
"""Recheck a read-only witnessed syscall whose earlier separate-guest ratio was below1."""
import os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
os.execv(sys.executable,[sys.executable,str(HERE.parent/'witnessed-paired-scale-20261020/run.py'),'--function','__x64_sys_sched_get_priority_max','--fixture','memory','--maximum-calls','1024','--source-run',str(ROOT/'results/wk-witnessed-scale-20261020-01/memory-small'),'--report-dir',str(HERE),*sys.argv[1:]])
