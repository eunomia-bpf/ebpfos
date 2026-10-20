#!/usr/bin/env python3
"""Price page scans/sparse reads and check the retained sharing protocol."""
import argparse
import csv
import importlib.util
from pathlib import Path

spec=importlib.util.spec_from_file_location('shared_report',
    Path(__file__).resolve().parents[1]/'shared-batch-views-20261020/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous)


def report(raw,destination):
    previous.report(raw,destination)
    with destination.open()as stream:rows=list(csv.DictReader(stream))
    for row in rows:
        row['metric']=row['metric'].replace('checked_queries','checked_mapped_reads')
        row['metric']=row['metric'].replace('nonroot_CLI_processes','unprivileged_readers')
        row['metric']=row['metric'].replace('nonroot_CLI_compiled_entries','unprivileged_reader_entries')
        row['kind']=row['kind'].replace('nonroot CLI entry','unprivileged reader entry')
        row['detail']=row['detail'].replace('SQLite pair','page-reader pair')
    with destination.open('w')as stream:
        writer=csv.DictWriter(stream,list(rows[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(rows)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--raw',type=Path,default=Path('results/rt-page-reader-views-20261020-01'))
    parser.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'))
    args=parser.parse_args();report(args.raw,args.out)
