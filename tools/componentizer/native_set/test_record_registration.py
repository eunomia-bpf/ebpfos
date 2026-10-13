#!/usr/bin/env python3
"""Host selector controls for opaque records and unsized buffers, using BTF."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--selector', type=Path, required=True)
    parser.add_argument('--pahole', type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        source = work / 'records.c'
        source.write_text('''
struct tail { unsigned count; unsigned char bytes[]; };
union nested { struct tail tail; unsigned long word; };
struct enclosing { union nested body; };
struct fixed { unsigned count; unsigned bytes[2]; };
void direct(struct tail *object) {}
void nested(struct enclosing *object) {}
void fixed(struct fixed *object) {}
void buffer(void *bytes, unsigned long count) {}
void string(char *bytes) {}
void scalar_array(unsigned *bytes, unsigned count) {}
void union_pointer(union nested *object) {}
''')
        image = work / 'records.o'
        subprocess.run(['clang-18', '-O0', '-g', '-c', source, '-o', image], check=True)
        subprocess.run([args.pahole, '-J', '-j1', image], check=True)
        names = ['direct', 'nested', 'fixed', 'buffer', 'string',
                 'scalar_array', 'union_pointer']
        plan = work / 'plan.md'
        plan.write_text('## Entries\n' + ''.join('| `' + name + '` |\n' for name in names))
        base, capture = work / 'base.def', work / 'capture.c'
        base.write_text('')
        capture.write_text('')
        output = work / 'selected.def'
        result = subprocess.run([args.selector, plan, base, capture, image, image,
                                 image, output], capture_output=True, text=True, check=True)
        rows = {row['function']: row for row in json.loads(result.stdout)['entries']}
        for name in ('direct', 'nested', 'fixed'):
            assert rows[name]['status'] == 'selected', rows[name]
            assert 'KF_DESTRUCTIVE' in output.read_text()
        assert rows['direct']['typed_object_arguments'] == [0]
        assert rows['nested']['typed_object_arguments'] == [0]
        assert rows['fixed']['typed_object_arguments'] == []
        for name in ('buffer', 'string', 'scalar_array', 'union_pointer'):
            assert rows[name]['status'] == 'failed', rows[name]
            assert 'NATIVE_FUNCTION(' + name + ',' not in output.read_text()
        print('PASS: 3 record selections; 4 untyped/array/pointee refusals; original BTF ABI')


if __name__ == '__main__':
    main()
