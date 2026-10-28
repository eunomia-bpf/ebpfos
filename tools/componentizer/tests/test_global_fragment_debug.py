#!/usr/bin/env python3
"""Check source-field global BTF against actual storage and executable bytes."""
import argparse
from pathlib import Path
import subprocess
import tempfile
from tools.componentizer.tests.test_abi_frame_types import btf_types
from tools.componentizer.tests.test_elf_types import sections

ROOT = Path(__file__).resolve().parents[3]


def run(*args):
    p = subprocess.run(list(map(str, args)), capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(p.stdout + p.stderr)
    return p


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    a = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='global-fragments-') as temporary:
        out = Path(temporary)
        fixture = ROOT / 'tools/componentizer/idioms/fixtures/global_fragments.c'
        run('clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm', '-c',
            fixture, '-o', out / 'before.bc')
        before = run('llvm-dis-18', out / 'before.bc', '-o', '-').stdout
        assert before.count('DW_OP_LLVM_fragment') == 4
        result = run('opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
                     '-passes=ebpfos-abi-debug,verify', out / 'before.bc', '-o', out / 'after.bc')
        assert result.stderr.count('global_fragment_abi ') == 4
        twice = run('opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
                    '-passes=ebpfos-abi-debug,verify', out / 'after.bc', '-o', out / 'twice.bc')
        assert 'global_fragment_abi ' not in twice.stderr
        after = run('llvm-dis-18', out / 'after.bc', '-o', '-').stdout
        assert after.count('!ebpfos.source.global-fragment') == 4
        for name in ('before', 'after', 'twice'):
            run('llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                out / (name + '.bc'), '-o', out / (name + '.o'))
        original = sections((out / 'before.o').read_bytes())[1]
        revised = sections((out / 'after.o').read_bytes())[1]
        for name, (header, data) in original.items():
            if header[2] & 4 or (name.startswith('.rel') and
                    name[4:] in original and original[name[4:]][0][2] & 4):
                assert revised[name][1] == data, name
        assert revised['.BTF'][1] == sections((out / 'twice.o').read_bytes())[1]['.BTF'][1]
        types = btf_types(out / 'after.o')
        variables = [t for t in types.values() if t['kind'] == 14]
        assert len(variables) == 4
        for variable in variables:
            t = types[variable['target']]
            while t['kind'] in (8, 9, 10, 11):
                t = types[t['target']]
            assert t['kind'] == 1 and t['target'] == 8, variable
        # These invalid source bindings must not be projected merely because
        # their storage is an eight-byte scalar. Other globals remain eligible.
        fragment = 'DW_OP_LLVM_fragment, 0, 64'
        cases = {'interior': 'DW_OP_LLVM_fragment, 8, 64',
                 'partial': 'DW_OP_LLVM_fragment, 0, 32',
                 'whole_expression': ''}
        for name, replacement in cases.items():
            (out / (name + '.ll')).write_text(before.replace(fragment, replacement, 1))
            p = run('opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
                    '-passes=ebpfos-abi-debug,verify', out / (name + '.ll'), '-disable-output')
            assert p.stderr.count('global_fragment_abi ') == 3, (name, p.stderr)
        # A union's alternative does not identify a unique source field.
        root = next(line for line in before.splitlines() if 'name: "record"' in line)
        union = before.replace(root, root.replace('DW_TAG_structure_type', 'DW_TAG_union_type'))
        (out / 'union.ll').write_text(union)
        p = run('opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
                '-passes=ebpfos-abi-debug,verify', out / 'union.ll', '-disable-output')
        assert 'global_fragment_abi ' not in p.stderr
        member = next(line for line in before.splitlines() if 'name: "first"' in line)
        flagged = member[:-1] + ', flags: DIFlagBitField)'
        (out / 'bitfield.ll').write_text(before.replace(member, flagged))
        p = run('opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
                '-passes=ebpfos-abi-debug,verify', out / 'bitfield.ll', '-disable-output')
        assert 'global_fragment_abi ' not in p.stderr
        (out / 'pointers.c').write_text("""
static struct pointers { long (*code)(long); long *data; } pointers;
__attribute__((noinline)) void pointer_configure(long (*code)(long), long *data) {
  pointers.code = code; pointers.data = data;
}
long (*code_observe(void))(long) { return pointers.code; }
long *data_observe(void) { return pointers.data; }
""")
        run('clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm', '-c',
            out / 'pointers.c', '-o', out / 'pointers.bc')
        p = run('opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
                '-passes=ebpfos-abi-debug,verify', out / 'pointers.bc', '-o', out / 'pointer-fixed.bc')
        assert p.stderr.count('global_fragment_abi ') == 2, p.stderr
        run('llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
            out / 'pointer-fixed.bc', '-o', out / 'pointer-fixed.o')
        types = btf_types(out / 'pointer-fixed.o')
        targets = []
        for variable in types.values():
            if variable['kind'] != 14:
                continue
            pointer = types[variable['target']]
            assert pointer['kind'] == 2
            targets.append(types[pointer['target']]['kind'])
        assert sorted(targets) == [1, 13], targets
        print('6 exact global fields; nested offsets; BTF storage sizes; code/data pointer types retained; unchanged instructions/relocations; idempotent; 5 excluded bindings')
