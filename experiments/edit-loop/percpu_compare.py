"""Focused old/new per-CPU byte comparison in the persistent tree.

Baseline uses the installed old compiler before it is rebuilt. Candidate
replays exactly the same source units using the new compiler and transient
image binding. Both keep raw objects for whole-file and ELF section comparison.
"""
import argparse
import collections
import json
import os
import re
from pathlib import Path
import subprocess

from tools.aot.lower_unit import lower
from tools.aot.lower_stage import runner, stages
from tools.aot.elf import ELF, BTF_HEADER, btf_dump, btf_records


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



def btf_order_difference(tree, left_path, right_path):
    """Explain only a bijective FWD/type-tag ordering change, keeping all facts.

    Every JSON type field and reference must match after the reported
    permutation; raw info words retain flags omitted by bpftool's JSON.
    The complete object outside .BTF must still be byte-identical.
    """
    previous = os.environ.get('PATH', '')
    os.environ['PATH'] = str(tree/'features.capture/bpftool')+os.pathsep+previous
    try:
        a, b = [btf_dump(path) for path in (left_path, right_path)]
        images = [ELF(path, machine=247) for path in (left_path, right_path)]
        data, outside = [], []
        for path, image in zip((left_path, right_path), images):
            section = next(s for s in image.sections if s.name == '.BTF')
            raw = path.read_bytes()
            outside.append(raw[:section.header[4]]+raw[section.header[4]+len(section.data):])
            data.append(section.data)
        if (outside[0] != outside[1] or len(a) != len(b) or
                data[0][:BTF_HEADER.size] != data[1][:BTF_HEADER.size]):
            return None
        wire = [btf_records(raw)[1] for raw in data]
        mapping = {row['id']: row['id'] for row in a}

        def rewrite(value):
            if isinstance(value, list):
                return [rewrite(item) for item in value]
            if isinstance(value, dict):
                return {key: mapping[item] if (key == 'id' or key.endswith('type_id')) and item
                        else rewrite(item) for key, item in value.items()}
            return value

        for kind in ('FWD', 'TYPE_TAG'):
            used = set()
            for row in a:
                if row['kind'] != kind:
                    continue
                expected = {k: v for k, v in rewrite(row).items() if k != 'id'}
                candidates = [item['id'] for item in b if item['id'] not in used and
                              {k: v for k, v in item.items() if k != 'id'} == expected]
                if not candidates:
                    return None
                mapping[row['id']] = row['id'] if row['id'] in candidates else min(candidates)
                used.add(mapping[row['id']])
        if len(set(mapping.values())) != len(a):
            return None
        for row in a:
            target = mapping[row['id']]
            if (rewrite(row) != b[target-1] or
                    wire[0][row['id']-1][1] != wire[1][target-1][1]):
                return None
        return [dict(before=old, after=new, kind=a[old-1]['kind'], name=a[old-1]['name'])
                for old, new in mapping.items() if old != new]
    finally:
        os.environ['PATH'] = previous

def symbol_spelling_difference(left_path, right_path):
    """Explain Native's generated string renames without ignoring object facts.

    A shared Native rebuild can change LLVM's numeric string suffixes. Keep
    symbol order, binding, section, extent, data and every instruction and
    relocation byte; accept only the two string tables and their offsets.
    """
    a, b = [ELF(path, machine=247) for path in (left_path, right_path)]
    if a.header != b.header or len(a.symbols) != len(b.symbols):
        return None
    renames = {}
    for x, y in zip(a.symbols, b.symbols):
        if x[1:] != y[1:]:
            return None
        old, new = a.symbol_name(x), b.symbol_name(y)
        if old == new:
            continue
        if (x[1] != 0x21 or not re.fullmatch(r'\.str(?:\.\d+)+', old) or
                not re.fullmatch(r'\.str(?:\.\d+)+', new) or len(old) != len(new)):
            return None
        renames[old] = new
    if not renames or len(set(renames.values())) != len(renames):
        return None

    def spelling(data):
        # Replace whole NUL-terminated names, never instruction immediates.
        return b'\0'.join(renames.get(item.decode(), item.decode()).encode()
                          for item in data.split(b'\0'))

    allowed = {'.BTF', '.strtab', '.symtab'}
    raw = [bytearray(path.read_bytes()) for path in (left_path, right_path)]
    for x, y in zip(a.sections, b.sections):
        if x.header != y.header or x.name != y.name:
            return None
        if x.name == '.strtab':
            if sorted(spelling(x.data).split(b'\0')) != sorted(y.data.split(b'\0')):
                return None
        elif x.name == '.symtab':
            # st_name is the sole field excluded above; every resolved name
            # must match the reported rename, including unchanged local names.
            if any(renames.get(a.symbol_name(v), a.symbol_name(v)) != b.symbol_name(w)
                   for v, w in zip(a.symbols, b.symbols)):
                return None
        elif x.name == '.BTF':
            header = BTF_HEADER.unpack_from(x.data)
            strings = header[3]+header[6]
            if x.data[:strings]+spelling(x.data[strings:]) != y.data:
                return None
        elif x.data != y.data:
            return None
        if x.name in allowed:
            for data, section in zip(raw, (x, y)):
                start = section.header[4]
                data[start:start+len(section.data)] = bytes(len(section.data))
    return renames if raw[0] == raw[1] else None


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
            source = tree/'src'/(row['id']+'.bc')
            planned = None
            if mode == 'candidate':
                # The shared extractor can refresh src while other lanes
                # build Native. Compare from the retained offset-free input
                # immediately before assembly, not a moving source symlink.
                source = output/'baseline'/row['id']/'idioms.bc'
                planned = stages(runner(tree, tree/'inputs/native.vmlinux'), tree/'compiler')
                first = next(i for i, stage in enumerate(planned) if stage[0] == 'idioms')
                planned = planned[first+1:]
            lower(tree/'compiler', tree/'inputs/native.vmlinux',
                  source, unit, bind_cpu=mode != 'baseline', planned=planned)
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
            result['instruction_bytes_equal'] = all(
                left[section.name] == right[section.name]
                for section in a.sections if section.header[2] & 4)
            result['explained'] = result['object_equal']
            if result['different_sections'] == ['.BTF']:
                permutation = btf_order_difference(tree, old, new)
                result['btf_type_order'] = permutation
                result['explained'] = permutation is not None
            if result['different_sections'] == ['.BTF', '.strtab', '.symtab']:
                renames = symbol_spelling_difference(old, new)
                result['native_string_spellings'] = renames
                result['explained'] = renames is not None
        results.append(result)
        print(json.dumps(result), flush=True)
    (output/(mode+'.json')).write_text(json.dumps(results, indent=2)+'\n')
    if mode == 'candidate' and any(not row['explained'] for row in results):
        raise RuntimeError('old/new object differences require explanation before a full relower')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tree', type=Path)
    parser.add_argument('mode', choices=('baseline', 'candidate'))
    args = parser.parse_args()
    compare(args.tree.resolve(), args.mode)


if __name__ == '__main__':
    main()
