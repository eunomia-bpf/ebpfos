#!/usr/bin/env python3
"""Finish the interrupted compiled arm using its preserved framework inputs."""
import argparse
import gzip
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from runtime.link.pipeline import check_plan, guest

p = argparse.ArgumentParser()
p.add_argument('--work', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
p.add_argument('--phase', default='write-only-keep')
a = p.parse_args()
w, r = a.work.resolve(), a.out.resolve() / a.phase
assert gzip.decompress((r / 'native/launch.rc.gz').read_bytes()).strip() == b'0'
assert not (r / 'compiled/launch.rc.gz').exists(), 'compiled output already exists'
plan = json.loads(gzip.decompress((r / 'plan.json.gz').read_bytes()))
fs = w / (a.phase + '-task-guests/compiled-guest/fs')
init = (fs / 'init').read_text()
prefix = 'if [ "$current" = tsc ]; then\n(\n'
suffix = '\n)\nrt_launch_result=$?'
assert init.count(prefix) == init.count(suffix) == 1
launch = init.split(prefix, 1)[1].split(suffix, 1)[0]
files = {path.name: path for path in fs.iterdir() if path.is_file() and path.name != 'init'}
original = r / 'compiled-command.json.gz'
original.rename(r / 'interrupted-compiled-command.json.gz')
guest(w / (a.phase + '-resumed'), r, Path(plan['image']), files, launch,
      'compiled', memory_mib=plan.get('memory_mib', 2048),
      timeout_seconds=plan.get('timeout_seconds', 300), retire_staging=True)
check_plan(plan, r)
