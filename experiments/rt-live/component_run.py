#!/usr/bin/env python3
"""Compatibility import; KVM transport and entry point live in runtime.link.pipeline."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from runtime.link.pipeline import guest,packed,write_serial_artifact

def main():
 from runtime.link.pipeline import main as framework
 framework(["admit",*sys.argv[1:]])
if __name__=="__main__":main()
