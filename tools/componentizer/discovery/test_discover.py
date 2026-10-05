#!/usr/bin/env python3
"""Discover components from real Clang IR/BTF through the E2 and P passes."""
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def main():
    compiler, ownership, planner, publisher = (Path(arg).resolve() for arg in sys.argv[1:])
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        src = work/'objects.c'
        src.write_text('''
struct child;
struct ops { int (*read)(struct child *); };
struct child { unsigned value; const struct ops *ops; unsigned words[2]; };
int get(struct child *p) { return p->value; }
void put(struct child *p) { p->value = 7; }
const struct ops dispatch = {get};
void initialize(struct child *p) { p->ops = &dispatch; }
void clear(struct child *p) { __builtin_memset(p, 0, sizeof(*p)); }
int caller(struct child *p) { return get(p); }
''')
        ir, btf = work/'objects.bc', work/'objects.o'
        subprocess.run(['clang', '-g', '-O0', '-Xclang', '-disable-O0-optnone',
                        '-emit-llvm', '-c', src, '-o', ir], check=True)
        subprocess.run(['clang', '-target', 'bpf', '-g', '-O0', '-c', src, '-o', btf], check=True)
        e2, p = work/'ownership', work/'ops'
        e2.mkdir(); p.mkdir()
        env = dict(os.environ, E2_WHOLE_IR='1', E2_OWNERSHIP_DIR=str(e2), P_PLAN_DIR=str(p))
        for plugin in (ownership, planner):
            subprocess.run(['opt', '-load-pass-plugin='+str(plugin), '-passes=default<O0>',
                            '-disable-output', ir], env=env, check=True)
        busy = work/'busy.tsv'
        busy.write_text('function\nget\nput\ninitialize\ncaller\nmissing\n')
        output = work/'manifest.json'
        command = [compiler, '--ownership', e2, '--ops', p, '--btf', btf,
                   '--elf', btf, '--busybox', busy, '--out', output]
        subprocess.run(command, check=True, stdout=subprocess.DEVNULL)
        manifest = json.loads(output.read_text())
        child = next(c for c in manifest['components'] if c['object_type'] == 'child')
        assert child['ownership'] == 'single_source_candidate'
        assert {'put', 'initialize', 'get'} <= set(child['member_functions']), child['member_functions']
        table = next(t for t in child['ops_tables'] if t['symbol'] == 'dispatch')
        assert table['btf_type'] == 'ops' and table['assignment_basis'] == 'typed_store'
        assert table['registration_sites'][0]['typed_target']['field'] == 'ops'
        assert child['field_accesses']['value']['writers']
        assert child['owned_type_version'] == child['write_type_versions']['child']
        busy_rows = {r['function']: r['components'] for r in manifest['busybox']}
        assert busy_rows['get'] == ['struct:child'] and not busy_rows['missing']
        # Emitted facts can contain wrapped negative offsets (unsigned i64).
        # Keep them outside BTF size and out of named field ownership.
        with (e2/'edge.tsv').open('w') as stream:
            csv.writer(stream, delimiter='\t', lineterminator='\n').writerow([
                'E2IR', 'access', 'fixture', 'put', 'child', '@bit18446744073709551608',
                'W', 'exact', '', '', ''])
        subprocess.run(command, check=True, stdout=subprocess.DEVNULL)
        manifest = json.loads(output.read_text())
        assert manifest['out_of_bounds_offset_accesses'][0]['bit_offset'] == 18446744073709551608
        child = next(c for c in manifest['components'] if c['object_type'] == 'child')
        assert '@bit18446744073709551608' not in child['field_accesses']
        assert 'unknown' not in manifest['type_versions'] and '' not in manifest['type_versions']
        fields, summary = work/'fields.tsv', work/'fields.json'
        subprocess.run([publisher, '--manifest', output, '--btf', btf, '--elf', btf,
                        '--out', fields, '--summary', summary], check=True, stdout=subprocess.DEVNULL)
        with fields.open() as stream:
            rows = list(csv.DictReader(stream, delimiter='\t'))
        assert all(row['owning_component'] == 'struct:child' for row in rows if row['field'] == 'value')
        # A typedef around the table pointer must retain the same typed store.
        src.write_text(src.read_text().replace(
            'struct child { unsigned value; const struct ops *ops;',
            'typedef const struct ops *ops_ref;\nstruct child { unsigned value; ops_ref ops;'))
        subprocess.run(['clang', '-g', '-O0', '-Xclang', '-disable-O0-optnone',
                        '-emit-llvm', '-c', src, '-o', ir], check=True)
        subprocess.run(['clang', '-target', 'bpf', '-g', '-O0', '-c', src, '-o', btf], check=True)
        for plugin in (ownership, planner):
            subprocess.run(['opt', '-load-pass-plugin='+str(plugin), '-passes=default<O0>',
                            '-disable-output', ir], env=env, check=True)
        subprocess.run(command, check=True, stdout=subprocess.DEVNULL)
        manifest = json.loads(output.read_text())
        child = next(c for c in manifest['components'] if c['object_type'] == 'child')
        table = next(t for t in child['ops_tables'] if t['symbol'] == 'dispatch')
        assert table['assignment_basis'] == 'typed_store', table['assignment_basis']
        assert table['registration_sites'][0]['typed_target']['field'] == 'ops'
    print('C++ discovery: E2/P IR facts, typed registration, member/version sets and unsigned offset bounds: OK')


if __name__ == '__main__':
    main()
