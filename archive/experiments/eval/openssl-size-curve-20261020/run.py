#!/usr/bin/env python3
"""Price hook-free OpenSSL jobs across message sizes against separate native arms."""
import os,sys
from pathlib import Path
here=Path(__file__).resolve().parent
os.execv(sys.executable,[sys.executable,str(here.parent/'openssl-stream-20261020/run.py'),'--protocol','size-curve','--report-dir',str(here),*sys.argv[1:]])
