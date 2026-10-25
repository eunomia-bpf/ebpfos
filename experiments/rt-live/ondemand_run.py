#!/usr/bin/env python3
"""Compatibility entry: use python3 tools/rt.py batch."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from runtime.link.batch import main,sample_functions,build_runtime
if __name__=="__main__":main()
