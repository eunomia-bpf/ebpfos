#!/usr/bin/env python3
"""Read pointer/countdown source qualification with the shared fixed decision rule."""
import argparse,importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('pointer_loop_qualification_report',HERE.parent/'git-crc-four-steps-20261021/report.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();reader.report(a.raw.resolve(),a.report_dir or HERE)
