#!/usr/bin/env python3
"""Compare a private-helper-inline SHA component against native OpenSSL jobs."""
import os,sys
from pathlib import Path
here=Path(__file__).resolve().parent
os.execv(sys.executable,[sys.executable,str(here.parent/'openssl-stream-20261020/run.py'),'--protocol','size-curve','--report-dir',str(here),*sys.argv[1:]])
