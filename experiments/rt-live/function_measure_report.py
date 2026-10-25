"""Compatibility import for the shared runtime measurement reader."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from runtime.measure.measurement import *
if __name__=='__main__':main()
