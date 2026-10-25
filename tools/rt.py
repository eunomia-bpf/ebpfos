#!/usr/bin/env python3
"""The shared compile, verify, link/switch and differential entry point."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from runtime.link.pipeline import main
if __name__=='__main__':main()
