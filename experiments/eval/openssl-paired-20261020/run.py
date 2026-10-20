#!/usr/bin/env python3
"""Interleave complete native-source and BPF OpenSSL processes in each KVM guest."""
import os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
os.execv(sys.executable,[sys.executable,str(HERE.parent/'openssl-stream-20261020/run.py'),'--protocol','paired','--source-run',str(HERE.parents[2]/'results/wk-sha-compiler-refresh-20261020-03/build'),'--report-dir',str(HERE),*sys.argv[1:]])
