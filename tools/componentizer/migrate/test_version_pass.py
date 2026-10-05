#!/usr/bin/env python3
"""Test LLVM migration emission against real Clang BTF and native memory."""
import ctypes
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def main():
    binary = Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        def fixture(label, body):
            src, obj = work / (label + '.c'), work / (label + '.o')
            src.write_text('struct object { ' + body + ' }; struct object instance;\n')
            subprocess.run(['clang', '-target', 'bpf', '-O2', '-g', '-c', src, '-o', obj], check=True)
            return obj
        old = fixture('old', 'unsigned value; unsigned long token;')
        new = fixture('new', 'unsigned value; unsigned epoch; unsigned long token; unsigned long added;')
        def generate(target, *, manifest=None, before=old):
            command = [binary, '--old-btf', before, '--new-btf', target, '--old-type', 'object',
                       '--new-type', 'object', '--elf', before, '--out', work/'layout.h',
                       '--llvm-out', work/'migration.bc', '--observe-field', 'value']
            if manifest:
                command += ['--component-manifest', manifest]
            return subprocess.run(command, capture_output=True, text=True)
        result = generate(new)
        assert result.returncode == 0, result.stderr
        plan = json.loads(result.stdout)
        assert plan['old_size'] == 16 and plan['new_size'] == 24
        assert plan['added'] == [['added', 16, 8], ['epoch', 4, 4]]
        assert plan['from'] != plan['to']
        subprocess.run(['llc', '-relocation-model=pic', '-filetype=obj', work/'migration.bc',
                        '-o', work/'migration.o'], check=True)
        subprocess.run(['cc', '-shared', work/'migration.o', '-o', work/'migration.so'], check=True)
        library = ctypes.CDLL(str(work/'migration.so'))
        migrate = library.gm_migrate_generated
        migrate.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t]
        migrate.restype = ctypes.c_int
        source = ctypes.create_string_buffer(bytes(range(1, 17)), 16)
        target = ctypes.create_string_buffer(b'\xff' * 32, 32)
        assert migrate(source, 16, target, 24) == 0
        assert target.raw == source.raw[:4] + b'\0'*4 + source.raw[8:] + b'\0'*8 + b'\xff'*8
        before = target.raw
        for a, an, b, bn in [(None, 16, target, 24), (source, 15, target, 24),
                            (source, 16, target, 23), (source, 16, None, 24),
                            (target, 16, target, 24), (target, 16, ctypes.addressof(target)+8, 24),
                            (ctypes.addressof(target)+8, 16, target, 24)]:
            assert migrate(a, an, b, bn) == -22
            assert target.raw == before
        # Exact adjacency is permitted; neither range is modified outside target.
        adjacent = ctypes.create_string_buffer(bytes(range(40)), 40)
        assert migrate(adjacent, 16, ctypes.addressof(adjacent)+16, 24) == 0
        assert adjacent.raw[:16] == bytes(range(16))
        for label, body in [('changed', 'unsigned long value; unsigned long token; unsigned added;'),
                            ('removed', 'unsigned value; unsigned added;'),
                            ('bitfield', 'unsigned value:16; unsigned long token; unsigned added;'),
                            ('overlap', 'union { unsigned value; unsigned alias; }; unsigned long token; unsigned added;')]:
            assert generate(fixture(label, body)).returncode != 0, label
        assert generate(old).returncode != 0
        tagged_old = fixture('tagged-old',
            'unsigned value; unsigned long __attribute__((btf_type_tag("user"))) *token;')
        for tag in ('user', 'rcu'):
            tagged_new = fixture('tagged-'+tag,
                'unsigned value; unsigned long __attribute__((btf_type_tag("'+tag+'"))) *token; unsigned long added;')
            result = generate(tagged_new, before=tagged_old)
            if tag == 'user':
                assert result.returncode == 0, result.stderr
            else:
                assert result.returncode != 0 and 'changed field needs migration policy: token' in result.stderr
        manifest = work/'manifest.json'
        component = dict(id='struct:object', object_type='object', owned_type_version=plan['from'])
        manifest.write_text(json.dumps(dict(components=[component])))
        accepted = generate(new, manifest=manifest)
        assert accepted.returncode == 0 and json.loads(accepted.stdout)['component'] == 'struct:object'
        component['owned_type_version'] = plan['to']
        manifest.write_text(json.dumps(dict(components=[component])))
        assert generate(new, manifest=manifest).returncode != 0
    print('LLVM migration: copied fields, zero additions, range checks, ambiguity and version binding: OK')


if __name__ == '__main__':
    main()
