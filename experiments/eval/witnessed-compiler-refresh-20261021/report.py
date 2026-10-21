#!/usr/bin/env python3
"""Replay the unchanged cohort reader for the frozen compiler comparison."""
import argparse,importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent
def report(raw,destination=None):
 spec=importlib.util.spec_from_file_location('compiler_refresh_cohort',HERE.parent/'witnessed-linked-cohort-20261021/report.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base);base.report(raw,Path(destination)if destination else HERE)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
