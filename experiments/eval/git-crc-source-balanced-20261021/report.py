#!/usr/bin/env python3
"""Read complete balanced source-pack jobs through the common CRC reader."""
import argparse,gzip,importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent
def report(raw,destination=None):
 spec=importlib.util.spec_from_file_location('source_balanced_reader',HERE.parent/'git-crc-balanced-20261021/report.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base);base.report(raw,Path(destination)if destination else HERE);(raw/'executed-source-report.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
