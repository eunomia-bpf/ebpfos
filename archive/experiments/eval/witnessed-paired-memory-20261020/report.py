#!/usr/bin/env python3
"""Read the shared paired-call fixture using its actual function and call window."""
import os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
os.execv(sys.executable,[sys.executable,str(HERE.parent/'witnessed-paired-scale-20261020/report.py'),'--report-dir',str(HERE),*sys.argv[1:]])
