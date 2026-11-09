"""Focused old/new per-CPU byte comparison in the persistent tree.

Baseline uses the installed old compiler before it is rebuilt. Candidate
replays exactly the same source units using the new compiler and transient
image binding. Both keep raw objects for whole-file and ELF section comparison.
"""
import argparse
import collections
import json
import re
from pathlib import Path
import subprocess

from tools.aot.lower_unit import lower
from tools.aot.elf import ELF


def select(tree):
    rows = json.loads((tree/'units/compilation.json').read_text())
    selected, found = [], set()
    kinds = {'gs-read', 'gs-write', 'gs-rmw', 'gs-cmpxchg', 'constant-pool',
             'cpu.selected.member', 'cpu.field', 'source.cpu.field', 'kernel.cpu.field'}
    for row in rows:
        unit = tree/'units'/row['id']
        if row['stage'] != 'compiled' or not (unit/'lowered.bc').is_file():
            continue
        # The string table offers a cheap candidate filter; LLVM disassembles
        # each selected module before it supplies any claimed access class.
        if b'percpu' not in (unit/'lowered.bc').read_bytes():
            continue
        text = subprocess.check_output(['llvm-dis-18', unit/'lowered.bc', '-o', '-'], text=True)
        covered = {kind for kind in kinds if kind not in
                   {'gs-read', 'gs-write', 'gs-rmw', 'gs-cmpxchg', 'constant-pool'} and kind in text}
        for line in text.splitlines():
            if ' asm ' in line and '%gs:' in line:
                if re.search(r'cmpxchg', line):
                    covered.add('gs-cmpxchg')
                elif re.search(r'(?:add|sub|inc|dec|and|or|xor|xadd|bts|btr|btc)[bwlq]? ', line):
                    covered.add('gs-rmw')
                elif re.search(r'mov[bwlq]? %gs:', line):
                    covered.add('gs-read')
                elif re.search(r'mov[bwlq]? .*%gs:', line):
                    covered.add('gs-write')
            if line.startswith('@') and '@__percpu_area' in line and 'getelementptr' in line:
                covered.add('constant-pool')
        if covered - found:
            selected.append(dict(id=row['id'], function=row['function'], kinds=sorted(covered)))
            found.update(covered)
        if found == kinds:
            break
    if not selected:
        raise RuntimeError('existing compiled tree supplies no per-CPU comparison units')
    return selected


def compare(tree, mode):
    output = tree/'raw/percpu-comparison'
    output.mkdir(exist_ok=True)
    manifest = output/'units.json'
    if mode == 'baseline':
        rows = select(tree)
        manifest.write_text(json.dumps(rows, indent=2)+'\n')
    else:
        rows = json.loads(manifest.read_text())
    results = []
    for row in rows:
        unit = output/mode/row['id']
        if not (mode == 'baseline' and (unit/'result.json').is_file()):
            lower(tree/'compiler', tree/'inputs/native.vmlinux',
                  tree/'src'/(row['id']+'.bc'), unit, bind_cpu=mode != 'baseline')
        status = json.loads((unit/'result.json').read_text())
        if status['stage'] != 'compiled':
            raise RuntimeError(row['function']+': '+status['error'])
        result = dict(row)
        if mode == 'candidate':
            old = output/'baseline'/row['id']/'program.o'
            new = unit/'program.o'
            result['object_equal'] = old.read_bytes() == new.read_bytes()
            a, b = ELF(old, machine=247), ELF(new, machine=247)
            left, right = collections.defaultdict(list), collections.defaultdict(list)
            for section in a.sections:
                left[section.name].append(section.data)
            for section in b.sections:
                right[section.name].append(section.data)
            result['different_sections'] = [name for name in sorted(left.keys() | right.keys())
                                            if left[name] != right[name]]
        results.append(result)
        print(json.dumps(result), flush=True)
    (output/(mode+'.json')).write_text(json.dumps(results, indent=2)+'\n')
    if mode == 'candidate' and any(not row['object_equal'] for row in results):
        raise RuntimeError('old/new object differences require explanation before a full relower')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tree', type=Path)
    parser.add_argument('mode', choices=('baseline', 'candidate'))
    args = parser.parse_args()
    compare(args.tree.resolve(), args.mode)


if __name__ == '__main__':
    main()
