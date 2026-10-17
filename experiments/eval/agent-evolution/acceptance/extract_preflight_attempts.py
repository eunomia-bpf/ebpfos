#!/usr/bin/env python3
"""Extract the latest study's actual launch/clock records before raw retirement."""
import argparse
import gzip
import json
from pathlib import Path
from report import read, write, HERE


def extract(raw, out):
    def data(path):
        return gzip.decompress(path.read_bytes()).decode().strip()
    rows = []
    for arm in (r['arm'] for r in read('task-agent-preflight', 'arm-counts')):
        command = json.loads(data(raw / (arm + '-command.json.gz')))
        summary = json.loads(data(raw / arm / 'summary.json.gz'))
        rows.append(dict(stage='KVM', arm=arm,
                         rc=int(data(raw / arm / 'controller.rc.gz')),
                         image_sha256=command['image_sha256'], clock=summary['clock'],
                         actual_before=data(raw / arm / 'clock-before.gz'),
                         actual_after=data(raw / arm / 'clock-after.gz')))
    write(out, 'preflight-attempts', rows)
    return rows


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--raw', type=Path, required=True)
    p.add_argument('--out', type=Path, default=HERE)
    a = p.parse_args()
    extract(a.raw, a.out)
