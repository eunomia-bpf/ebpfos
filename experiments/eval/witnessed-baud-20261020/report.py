#!/usr/bin/env python3
"""Read the retained baud-encoder compiler outcome."""
import os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
os.execv(sys.executable,[sys.executable,str(HERE.parent/'witnessed-tables-20261020/report.py'),*sys.argv[1:],*([]if '--report-dir'in sys.argv else ['--report-dir',str(HERE)])])
