#!/usr/bin/env python3
"""Price original witnessed functions that write fixed scalar fields in owned buffers."""
import os,sys
from pathlib import Path
here=Path(__file__).resolve().parent
os.execv(sys.executable,[sys.executable,str(here.parent/'witnessed-pure-20261020/run.py'),'--owned-writes','--report-dir',str(here),*sys.argv[1:]])
