#!/usr/bin/env python3
"""Price the unchanged witnessed baud encoder with original constant tables."""
import os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
os.execv(sys.executable,[sys.executable,str(HERE.parent/'witnessed-tables-20261020/run.py'),'--functions',str(HERE/'functions.txt'),'--report-dir',str(HERE),*sys.argv[1:]])
