#!/usr/bin/env python3
"""Attribute the actual entry logs with the shared scoped-entry reporter."""
import importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('entry_report',HERE.parent/'ready-entry-round3/report.py')
report=importlib.util.module_from_spec(spec);spec.loader.exec_module(report)
report.HERE=HERE
if __name__=='__main__':report.main()
