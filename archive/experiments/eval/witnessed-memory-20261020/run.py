#!/usr/bin/env python3
"""Price witnessed bodies over owned bounded read-only input buffers."""
import os,sys
from pathlib import Path
here=Path(__file__).resolve().parent
os.execv(sys.executable,[sys.executable,str(here.parent/'witnessed-pure-20261020/run.py'),'--owned-memory','--report-dir',str(here),*sys.argv[1:]])
