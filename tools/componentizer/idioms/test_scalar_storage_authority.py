"""Exact source write spans, with pointer overlays and padding refused."""

from pathlib import Path

import argparse

import csv

import hashlib

import re

import subprocess

source = r'''
struct flags {unsigned char live:1, mode:2;};
union words {unsigned long all; struct {unsigned int lo,hi;} parts;};
union mixed {unsigned long all; void *pointer;};
struct object {union words words;struct flags flags;unsigned long count;void *pointer;unsigned long tail;};
void union_low(struct object *p,unsigned long x){p->words.parts.lo=x;}
void union_high(struct object *p,unsigned long x){p->words.parts.hi=x;}
void union_all(struct object *p,unsigned long x){p->words.all=x;}
void mixed_write(union mixed *p,unsigned long x){p->all=x;}
void bitfield_clear(struct object *p,unsigned long x){p->flags.mode=0;}
void bitfield_insert(struct object *p,unsigned long x){p->flags.mode=x;}
void bitfield_overwrite(struct object *p,unsigned long x){*(unsigned char *)&p->flags=x;}
void opaque(void *p);
void bitfield_stale(struct object *p,unsigned long x){unsigned char old=*(unsigned char *)&p->flags;opaque(p);*(unsigned char *)&p->flags=old&~6;}
void zero_fields(struct object *p,unsigned long x){__builtin_memset(&p->pointer,0,16);}
void zero_partial_pointer(struct object *p,unsigned long x){__builtin_memset(&p->pointer,0,4);}
void zero_padding(struct object *p,unsigned long x){__builtin_memset(&p->flags,0,2);}
void zero_dynamic(struct object *p,unsigned long x){__builtin_memset(&p->pointer,0,x);}
void locked_set(struct object *p,unsigned long x){asm volatile("lock btsq $20,%0":"+m"(p->count)::"cc","memory");}
void locked_clear(struct object *p,unsigned long x){asm volatile("lock btrl $3,%0":"+m"(p->words.parts.lo)::"cc","memory");}
void locked_toggle(struct object *p,unsigned long x){asm volatile("lock btcq $7,%0":"+m"(p->count)::"cc","memory");}
void locked_register(struct object *p,unsigned long x){asm volatile("lock btsq %1,%0":"+m"(p->count):"r"(20UL):"cc","memory");}
void locked_outside(struct object *p,unsigned long x){asm volatile("lock btsq %1,%0":"+m"(p->count):"r"(65UL):"cc","memory");}
void locked_dynamic(struct object *p,unsigned long x){asm volatile("lock btsq %1,%0":"+m"(p->count):"r"(x):"cc","memory");}
'''

def run(label, argv):
    result = subprocess.run(list(map(str, argv)), capture_output=True)
    (out / (label + '.log')).write_bytes(result.stdout + result.stderr)
    result.check_returncode()

expected = {
    'union_low': {(0, 4)}, 'union_high': {(4, 4)}, 'union_all': {(0, 8)},
    'mixed_write': set(), 'bitfield_clear': {(8, 1)}, 'bitfield_insert': {(8, 1)},
    'bitfield_overwrite': set(), 'bitfield_stale': set(),
    # The existing literal-zero rule retains the complete pointer slot and
    # the scalar tail's supported partitions; partial pointers stay refused.
    'zero_fields': {(24, 8), (32, 8), (32, 4), (36, 4),
                    (32, 2), (34, 2), (36, 2), (38, 2),
                    (32, 1), (33, 1), (34, 1), (35, 1),
                    (36, 1), (37, 1), (38, 1), (39, 1)},
    'zero_partial_pointer': set(),
    'zero_padding': set(), 'zero_dynamic': set(),
    'locked_set': {(16, 8)}, 'locked_clear': {(0, 4)}, 'locked_toggle': {(16, 8)},
    'locked_register': {(16, 8)}, 'locked_outside': set(), 'locked_dynamic': set(),
}


def main():
    global actual, args, arm, byte, covered, name, offset, original, out, parser, row, rows, size, spans
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    (out / 'source.c').write_text(source)
    (out / 'reference.c').write_text(re.sub(r'(void \w+\([^)]*\))\{[^}]*\}', r'\1{}', source))
    run('reference', ['clang-18', '-target', 'bpf', '-O1', '-g', '-c', out / 'reference.c', '-o', out / 'reference.o'])
    run('source', ['clang-18', '-O1', '-g', '-emit-llvm', '-c', out / 'source.c', '-o', out / 'source.bc'])
    original = hashlib.sha256((out / 'source.bc').read_bytes()).hexdigest()
    for arm in ['first', 'repeat']:
        run(arm, [args.tool.resolve(), '--input', out / 'source.bc', '--btf', out / 'reference.o',
                  '--table', out / (arm + '.scalar'), '--load-table', out / (arm + '.fields'),
                  '--report', out / (arm + '.sites')])
        rows = list(csv.DictReader((out / (arm + '.fields')).open(), delimiter='\t'))
        for name, spans in expected.items():
            actual = {(int(row['offset']), int(row['size'])) for row in rows if row['function'] == name}
            # Machine widths may differ; the original operations and exactly their
            # source-authorized bytes remain. Pointer slots retain indivisibility.
            covered=lambda fields:{byte for offset,size in fields for byte in range(offset,offset+size)}
            assert spans<=actual and covered(actual)==covered(spans),(name,actual,spans)
            if name=='zero_fields':
                assert {(offset,size)for offset,size in actual if offset<32 and offset+size>24}=={(24,8)}
        assert {row['function'] for row in rows} <= set(expected)
    assert (out / 'first.fields').read_bytes() == (out / 'repeat.fields').read_bytes()
    assert hashlib.sha256((out / 'source.bc').read_bytes()).hexdigest() == original
    print(f'SCALAR_STORAGE_AUTHORITY cases={len(expected)} instructions_preserved=1 tables_repeated=1')
