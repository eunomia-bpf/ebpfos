#!/usr/bin/env python3
"""Host controls: source poison must be refused before LLVM can erase it."""
from functools import partial
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from tools.common import run_logged
import argparse
import csv
import gzip
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    cases = {
        'poison_branch': ('define i32 @root() { br i1 poison, label %a, label %b\na: ret i32 1\nb: ret i32 2\n}', 'poison_control'),
        'undef_switch': ('define void @root() { switch i32 undef, label %a [i32 0, label %b]\na: ret void\nb: ret void\n}', 'undef_control'),
        'poison_indirect': ('define void @root() { indirectbr ptr poison, [label %a]\na: ret void\n}', 'poison_control'),
        'defined_branch': ('define i32 @root(i1 %c) { br i1 %c, label %a, label %b\na: ret i32 1\nb: ret i32 2\n}', ''),
        'frozen_branch': ('define i32 @root() { %c=freeze i1 poison\nbr i1 %c, label %a, label %b\na: ret i32 1\nb: ret i32 2\n}', ''),
        'aggregate_construction': ('define {i64,i64} @root() { %a=insertvalue {i64,i64} poison, i64 1, 0\n%b=insertvalue {i64,i64} %a, i64 2, 1\nret {i64,i64} %b\n}', ''),
        'optional_undefined_argument': ('declare void @optional(i64)\ndefine void @root() { call void @optional(i64 undef)\nret void\n}', ''),
    }
    receipts = []
    def run(label, command):
        result = subprocess.run(list(map(str, command)), capture_output=True, text=True)
        (args.out / (label + '.json.gz')).write_bytes(gzip.compress(json.dumps(dict(
            argv=list(map(str, command)), rc=result.returncode,
            stdout=result.stdout, stderr=result.stderr)).encode()))
        return result
    run = partial(run_logged, json_log=True, text=True, check=False)
    for name, (ir, reason) in cases.items():
        source = args.out / (name + '.ll')
        source.write_text(ir + '\n')
        result = run(['opt-18', '-load-pass-plugin=' + str(args.plugin), '-passes=ebpfos-source-control,verify', source, '-disable-output'], args.out / (name + '.json.gz'), label=name)
        assert result.returncode == int(bool(reason)), (name, result.stderr)
        if reason:
            assert 'source-control: root: ' + reason in result.stderr
        receipts.append(dict(case=name, expected=reason or 'accepted', rc=result.returncode))
    optimized = args.out / 'optimized.bc'
    result = run(['opt-18', '-passes=default<O2>', args.out / 'poison_branch.ll', '-o', optimized], args.out / ('erase-poison' + '.json.gz'), label='erase-poison')
    assert result.returncode == 0, result.stderr
    result = run(['opt-18', '-load-pass-plugin=' + str(args.plugin), '-passes=ebpfos-source-control,verify', optimized, '-disable-output'], args.out / ('too-late' + '.json.gz'), label='too-late')
    assert result.returncode == 0, result.stderr
    receipts.append(dict(case='optimized_poison_is_no_longer_control', expected='early check required', rc=0))
    with (args.out / 'controls.csv').open('w') as stream:
        writer = csv.DictWriter(stream, list(receipts[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(receipts)
    print(json.dumps(receipts))
