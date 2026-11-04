#!/usr/bin/env python3
"""Price signal classification over valid, invalid and boundary code classes."""
import os,sys
from pathlib import Path
here=Path(__file__).resolve().parent
os.execv(sys.executable,[sys.executable,str(here.parent/'witnessed-pure-20261020/run.py'),'--signal-inputs','--functions',str(here/'functions.txt'),'--report-dir',str(here),*sys.argv[1:]])
