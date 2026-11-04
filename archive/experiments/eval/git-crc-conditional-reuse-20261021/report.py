#!/usr/bin/env python3
"""Replay the common conditional qualification/rollout accounting for cached artifacts."""
import argparse,importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('conditional_reuse_reader',HERE.parent/'git-crc-four-steps-20261021/report.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
def report(raw,destination=None):return reader.report(raw,Path(destination)if destination else HERE)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
