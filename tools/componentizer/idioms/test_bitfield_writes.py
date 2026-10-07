#!/usr/bin/env python3
"""Source bit-mask declarations: preserve operations and refuse excess authority."""
import argparse
import csv
import resource
import subprocess
import tempfile
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    args = parser.parse_args()
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    cases = {
        'one_field': ('r->b=x;', [('b', 1, 2)]),
        'clear': ('r->b=0;', [('b', 1, 2)]),
        'set': ('r->b=3;', [('b', 1, 2)]),
        'alias_reload': ('r->a=p[0];r->b=p[0];', [('a', 0, 1), ('b', 1, 2)]),
        'overwrite': ('*(unsigned char *)r=x;', None),
        'volatile': ('((volatile struct record *)r)->b=x;', None),
    }
    with tempfile.TemporaryDirectory(prefix='bitfield-writes-') as directory:
        root = Path(directory)
        for name, (body, expected) in cases.items():
            source = root / 'case.c'
            source.write_text('struct record {unsigned char a:1,b:2,c:5;};\n'
                'void write(struct record *r,unsigned long x,unsigned char *p){'+body+'}\n')
            subprocess.run(['clang-18', '-target', 'bpf', '-O1', '-g', '-c', source,
                            '-o', root / 'types.o'], check=True)
            subprocess.run(['clang-18', '-O1', '-g', '-emit-llvm', '-c', source,
                            '-o', root / 'input.bc'], check=True)
            result = subprocess.run([args.tool.resolve(), '--input', root / 'input.bc',
                '--out', root / 'output.bc', '--report', root / 'writes.tsv',
                '--bits-report', root / 'bits.tsv', '--btf', root / 'types.o'],
                text=True, capture_output=True)
            if expected is None:
                assert result.returncode and 'write is not an exact scalar BTF field' in result.stderr, (name,result)
            else:
                assert result.returncode == 0, (name,result.stderr)
                rows = list(csv.DictReader((root / 'bits.tsv').read_text().splitlines(), delimiter='\t'))
                assert [(r['field'],int(r['bit_offset']),int(r['bit_width'])) for r in rows] == expected, (name,rows)
                assert all(r['storage_offset']=='0' and r['storage_bytes']=='1' for r in rows)
                subprocess.run(['llvm-diff-18', root / 'input.bc', root / 'output.bc'], check=True)
                output = subprocess.check_output(['llvm-dis-18', root / 'output.bc', '-o', '-'], text=True)
                assert '!ebpfos.source.write.bitfields' in output
            print(name, 'PASS', flush=True)
        # Keep the BTF signature above, but test exact LLVM storage flow.
        ir_cases = {
            'partial_field': ('%old=load i8,ptr %r\n%kept=and i8 %old,-3\n%bits=and i8 %n,2\n%v=or i8 %kept,%bits', '%v', False),
            'inserted_neighbor': ('%old=load i8,ptr %r\n%kept=and i8 %old,-7\n%v=or i8 %kept,%n', '%v', False),
            'wrong_old_pointer': ('%old=load i8,ptr %p\n%kept=and i8 %old,-7\n%bits=and i8 %n,6\n%v=or i8 %kept,%bits', '%v', False),
            'clobber': ('%old=load i8,ptr %r\ncall void @opaque(ptr %r)\n%kept=and i8 %old,-7\n%bits=and i8 %n,6\n%v=or i8 %kept,%bits', '%v', False),
            'unchanged': ('%old=load i8,ptr %r', '%old', False),
            'whole_field': ('%old=load i8,ptr %r\n%kept=and i8 %old,-7\n%bits=and i8 %n,6\n%v=or i8 %kept,%bits', '%v', True),
        }
        for name, (body, value, accepted) in ir_cases.items():
            source = root / 'case.ll'
            source.write_text('target datalayout="e-p:64:64-i64:64-n8:16:32:64"\n'
                'define void @opaque(ptr %p){ret void}\n'
                'define void @write(ptr %r,i64 %x,ptr %p){\n%n=trunc i64 %x to i8\n'+body+
                '\nstore i8 '+value+',ptr %r\nret void\n}\n')
            result = subprocess.run([args.tool.resolve(), '--input', source, '--out', root / 'output.bc',
                '--report', root / 'writes.tsv', '--bits-report', root / 'bits.tsv',
                '--btf', root / 'types.o'], text=True, capture_output=True)
            assert (result.returncode == 0) == accepted, (name,result.stderr)
            if accepted:
                subprocess.run(['llvm-diff-18', source, root / 'output.bc'], check=True)
            else:
                assert 'write is not an exact scalar BTF field' in result.stderr, (name,result.stderr)
            print(name, 'PASS', flush=True)


if __name__ == '__main__':
    main()
