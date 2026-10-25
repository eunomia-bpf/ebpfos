"""Compatibility import for the shared runtime measurement builder."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from runtime.measure.measurement_build import build_measurement
