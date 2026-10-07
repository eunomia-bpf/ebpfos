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
        def generate(target, *, manifest=None, before=old, reverse=False):
            command = [binary, '--old-btf', before, '--new-btf', target, '--old-type', 'object',
                       '--new-type', 'object', '--elf', before, '--out', work/'layout.h',
                       '--llvm-out', work/'migration.bc', '--observe-field', 'value']
            if manifest:
                command += ['--component-manifest', manifest]
            if reverse:
                command += ['--reverse-llvm-out', work/'reverse.bc']
            return subprocess.run(command, capture_output=True, text=True)
        result = generate(new, reverse=True)
        assert result.returncode == 0, result.stderr
        plan = json.loads(result.stdout)
        assert plan['old_size'] == 16 and plan['new_size'] == 24
        assert plan['added'] == [['added', 16, 8], ['epoch', 4, 4]]
        assert plan['from'] != plan['to']
        inverse = plan['reverse_projection']
        assert inverse['from'] == plan['to'] and inverse['to'] == plan['from']
        assert inverse['source_size'] == 24 and inverse['target_size'] == 16
        assert inverse['omitted_fields'] == [['added',16,8],['epoch',4,4]]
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
        subprocess.run(['llc', '-relocation-model=pic', '-filetype=obj', work/'reverse.bc',
                        '-o', work/'reverse.o'], check=True)
        subprocess.run(['cc','-shared',work/'reverse.o','-o',work/'reverse.so'],check=True)
        reverse = ctypes.CDLL(str(work/'reverse.so')).gm_migrate_reverse_generated
        reverse.argtypes, reverse.restype = migrate.argtypes, migrate.restype
        # Current retained fields change after forward migration. Projection
        # must preserve those values, not return the original snapshot; omitted
        # fields intentionally differ too. No arbitrary deletion is authorized.
        next_state = ctypes.create_string_buffer(bytes(range(24)),24)
        previous = ctypes.create_string_buffer(b'\xff'*24,24)
        assert reverse(next_state,24,previous,16) == 0
        assert previous.raw == bytes(range(4))+b'\0'*4+bytes(range(8,16))+b'\xff'*8
        unchanged = previous.raw
        for a,an,b,bn in [(None,24,previous,16),(next_state,23,previous,16),
                          (next_state,24,None,16),(next_state,24,previous,15),
                          (previous,24,previous,16),
                          (previous,24,ctypes.addressof(previous)+8,16),
                          (ctypes.addressof(previous)+8,24,previous,16)]:
            assert reverse(a,an,b,bn) == -22 and previous.raw == unchanged
        for source_offset,target_offset in [(0,24),(16,0)]:
            region=ctypes.create_string_buffer(bytes(range(40)),40)
            assert reverse(ctypes.addressof(region)+source_offset,24,
                           ctypes.addressof(region)+target_offset,16) == 0
            assert region.raw[target_offset:target_offset+16] == (
                bytes(range(source_offset,source_offset+4))+b'\0'*4+
                bytes(range(source_offset+8,source_offset+16)))
        # Retained fields may move: projection must reverse each field's
        # offsets, rather than assume the old layout is a prefix of the new.
        reordered = fixture('reordered',
            'unsigned long added; unsigned long token; unsigned value; unsigned epoch;')
        result = generate(reordered,reverse=True)
        assert result.returncode == 0, result.stderr
        moved = json.loads(result.stdout)
        assert moved['observed']['old_offset'] == 0 and moved['observed']['new_offset'] == 16
        subprocess.run(['llc','-relocation-model=pic','-filetype=obj',work/'reverse.bc',
                        '-o',work/'moved.o'],check=True)
        subprocess.run(['cc','-shared',work/'moved.o','-o',work/'moved.so'],check=True)
        projection = ctypes.CDLL(str(work/'moved.so')).gm_migrate_reverse_generated
        projection.argtypes, projection.restype = migrate.argtypes, migrate.restype
        result_buffer = ctypes.create_string_buffer(b'\xff'*24,24)
        assert projection(next_state,24,result_buffer,16) == 0
        assert result_buffer.raw == bytes(range(16,20))+b'\0'*4+bytes(range(8,16))+b'\xff'*8
        # A reorder with no additions is a genuine retained-state migration.
        pure = fixture('pure-reorder','unsigned long token; unsigned value;')
        result = generate(pure,reverse=True)
        assert result.returncode == 0, result.stderr
        pure_plan=json.loads(result.stdout)
        assert pure_plan['added']==[] and pure_plan['reverse_projection']['omitted_fields']==[]
        assert pure_plan['observed']['old_offset']==0 and pure_plan['observed']['new_offset']==8
        for mode in ['migration','reverse']:
            subprocess.run(['llc','-relocation-model=pic','-filetype=obj',work/(mode+'.bc'),
                            '-o',work/(mode+'-pure.o')],check=True)
            subprocess.run(['cc','-shared',work/(mode+'-pure.o'),'-o',work/(mode+'-pure.so')],check=True)
        forward=ctypes.CDLL(str(work/'migration-pure.so')).gm_migrate_generated
        backward=ctypes.CDLL(str(work/'reverse-pure.so')).gm_migrate_reverse_generated
        for call in [forward,backward]:call.argtypes,call.restype=migrate.argtypes,migrate.restype
        before=ctypes.create_string_buffer(bytes(range(16)),16)
        evolved=ctypes.create_string_buffer(b'\xff'*16,16)
        restored=ctypes.create_string_buffer(b'\xff'*16,16)
        assert forward(before,16,evolved,16)==0
        assert evolved.raw==bytes(range(8,16))+bytes(range(4))+b'\0'*4
        # Preserve current progress, including full-width changed high bits.
        evolved[0]=b'\xff'; evolved[8]=b'\x80'
        assert backward(evolved,16,restored,16)==0
        assert restored.raw==b'\x80'+bytes(range(1,4))+b'\0'*4+b'\xff'+bytes(range(9,16))
        for label, body in [('changed', 'unsigned long value; unsigned long token; unsigned added;'),
                            ('removed', 'unsigned value; unsigned added;'),
                            ('bitfield', 'unsigned value:16; unsigned long token; unsigned added;'),
                            ('overlap', 'union { unsigned value; unsigned alias; }; unsigned long token; unsigned added;')]:
            rejected = fixture(label, body)
            assert generate(rejected).returncode != 0, label
            assert generate(rejected,reverse=True).returncode != 0, label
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
    print('LLVM migration: retained-field forward/reverse, current-state projection, range checks, refused changes and version binding: OK')


if __name__ == '__main__':
    main()
