#!/usr/bin/env python3
"""Counterexamples to collapsing numerical addresses or newly used formals."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    a = parser.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    load = 'define i64 @target(ptr %p){ %x=load i64,ptr %p\nret i64 %x }'
    empty = 'define i64 @target(ptr %p){ret i64 0}'
    cases = [
        ('unused_both', empty, empty, (1, 0, 0)),
        ('typed_memory', load, load, (0, 1, 0)),
        ('transported_memory', load,
         'define i64 @target(i64 %p){%a=inttoptr i64 %p to ptr\n%x=load i64,ptr %a\nret i64 %x}', (0, 1, 0)),
        ('tied_address', load,
         'define i64 @target(i64 %p){%a=inttoptr i64 %p to ptr\n%b=call ptr asm sideeffect "", "=r,0"(ptr %a)\n%x=load i64,ptr %b\nret i64 %x}', (0, 1, 0)),
        ('numerical_address',
         'define i64 @target(ptr %p){%n=ptrtoint ptr %p to i64\n%x=and i64 %n,255\nret i64 %x}',
         'define i64 @target(i64 %p){%x=and i64 %p,255\nret i64 %x}', (0, 0, 1)),
        ('null_test', 'define i1 @target(ptr %p){%x=icmp eq ptr %p,null\nret i1 %x}',
         'define i1 @target(i64 %p){%x=icmp eq i64 %p,0\nret i1 %x}', (0, 1, 0)),
        ('ordered_comparison', 'define i1 @target(ptr %p){%x=icmp ult ptr %p,null\nret i1 %x}',
         'define i1 @target(i64 %p){%x=icmp slt i64 %p,0\nret i1 %x}', (0, 0, 1)),
        ('pointer_identity', 'define i1 @target(ptr %p,ptr %q){%x=icmp eq ptr %p,%q\nret i1 %x}',
         'define i1 @target(i64 %p,i64 %q){%x=icmp eq i64 %p,%q\nret i1 %x}', (0, 0, 3)),
        ('pointer_escape', '@sink=global ptr null\ndefine i64 @target(ptr %p){store ptr %p,ptr @sink\nret i64 0}', None, (0, 0, 1)),
        ('source_use_removed', load, empty, (0, 0, 1)),
        ('new_entry_use', empty, load, (0, 0, 1)),
        ('defined_reader', 'define i64 @reader(ptr %p){%x=load i64,ptr %p\nret i64 %x}\ndefine i64 @target(ptr %p){%x=call i64 @reader(ptr %p)\nret i64 %x}', None, (0, 1, 0)),
        ('unknown_reader', 'declare i64 @reader(ptr)\ndefine i64 @target(ptr %p){%x=call i64 @reader(ptr %p)\nret i64 %x}', None, (0, 0, 1)),
        ('recursive_reader', 'define i64 @reader(ptr %p){%x=call i64 @reader(ptr %p)\nret i64 %x}\ndefine i64 @target(ptr %p){%x=call i64 @reader(ptr %p)\nret i64 %x}', None, (0, 0, 1)),
        ('pointer_as_stored_value', 'define void @target(ptr %p){store ptr %p,ptr %p\nret void}', None, (0, 0, 1)),
        ('dynamic_offset', 'define i64 @target(ptr %p,i64 %i){%a=getelementptr i8,ptr %p,i64 %i\n%x=load i64,ptr %a\nret i64 %x}', None, (0, 0, 1)),
        ('ordinary_scalar', 'define i64 @target(i64 %p){%x=and i64 %p,255\nret i64 %x}', None, (0, 0, 0)),
    ]
    rows = []
    for name, source, entry, expected in cases:
        before = a.out/(name+'-source.ll'); after = a.out/(name+'-entry.ll')
        before.write_text(source); after.write_text(entry or source)
        cmd = [str(a.tool.resolve()), str(before), str(after), 'target']
        p = subprocess.run(cmd, capture_output=True, text=True)
        with gzip.open(a.out/(name+'.json.gz'), 'wt') as f:
            json.dump(dict(argv=cmd, rc=p.returncode, stdout=p.stdout, stderr=p.stderr), f)
        p.check_returncode(); result = json.loads(p.stdout)
        actual = tuple(result[k] for k in ['unused_mask', 'memory_mask', 'numerical_mask'])
        assert actual == expected, (name, actual, expected)
        rows.append(dict(case=name, unused_mask=actual[0], memory_mask=actual[1], numerical_mask=actual[2], passed=1))
    before = a.out/'arity-source.ll'; after = a.out/'arity-entry.ll'
    before.write_text(empty); after.write_text('define i64 @target(ptr %p,i64 %extra){ret i64 %extra}')
    p = subprocess.run([str(a.tool.resolve()), str(before), str(after), 'target'], capture_output=True)
    assert p.returncode == 3 and not p.stdout
    rows.append(dict(case='different_formal_count', unused_mask='', memory_mask='', numerical_mask='', passed=1))
    with (a.out/'checks.csv').open('w') as f:
        w = csv.DictWriter(f, rows[0], lineterminator='\n'); w.writeheader(); w.writerows(rows)
    print(json.dumps(dict(cases=len(rows), kvm=False)))


if __name__ == '__main__':
    main()
