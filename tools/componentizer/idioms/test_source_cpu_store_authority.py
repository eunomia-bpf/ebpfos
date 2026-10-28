from tests.compiler.ir import scalar_subspans
#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Source GS stores use the same decoded destinations as instruction lowering."""
import argparse
import csv
import hashlib
import json
import subprocess
from pathlib import Path

PREFIX = '''struct state { unsigned char byte, neighbor; unsigned short half;
unsigned int word; unsigned long full; void *pointer;
union { unsigned int word; unsigned short half; } overlay; };
struct state cpu_data __attribute__((section(".data..percpu")));
'''

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--tool', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    commands = []
    def run(label, argv):
        result = subprocess.run(list(map(str, argv)), capture_output=True)
        commands.append(dict(label=label, argv=list(map(str, argv)), rc=result.returncode))
        (out / (label+'.log')).write_bytes(result.stdout+result.stderr)
        (out / 'commands.json').write_text(json.dumps(commands))
        result.check_returncode()
    source = PREFIX
    expected = {}
    for bits, member, offset in [(8,'byte',0),(16,'half',2),(32,'word',4),(64,'full',8)]:
        opcode = {8:'b',16:'w',32:'l',64:'q'}[bits]
        ctype = {8:'unsigned char',16:'unsigned short',32:'unsigned int',64:'unsigned long'}[bits]
        for mode in ['immediate', 'register']:
            name = f'{mode}{bits}'
            if mode == 'immediate':
                body = f'asm volatile("mov{opcode} $7,%%gs:%0":"=m"(cpu_data.{member}));'
            else:
                body = f'asm volatile("mov{opcode} %1,%%gs:%0":"=m"(cpu_data.{member}):"r"(x));'
            source += f'void {name}({ctype} x){{{body}}}\n'
            expected[name] = [(offset,bits//8)]
    source += '''void pointer_null(void){asm volatile("movq $0,%%gs:%0":"=m"(cpu_data.pointer));}
void pointer_bits(void){asm volatile("movq $7,%%gs:%0":"=m"(cpu_data.pointer));}
void ordinary(void){asm volatile("movb $7,%0":"=m"(cpu_data.byte));}
void other_segment(void){asm volatile("movb $7,%%fs:%0":"=m"(cpu_data.byte));}
void displaced(void){asm volatile("movb $7,%%gs:1+%0":"=m"(cpu_data.byte));}
void doubled(void){asm volatile("movb $7,%%gs:%0;movb $8,%%gs:%0":"=m"(cpu_data.byte));}
void union_store(void){asm volatile("movl $7,%%gs:%0":"=m"(cpu_data.overlay.word));}
void crosses_fields(void){asm volatile("movw $7,%%gs:%0":"=m"(cpu_data.byte));}
void outside(void){asm volatile("movb $7,%%gs:%0":"=m"(((unsigned char *)&cpu_data)[sizeof(cpu_data)]));}
void negative(void){asm volatile("movb $7,%%gs:%0":"=m"(((unsigned char *)&cpu_data)[-1]));}
void read_only(void){unsigned char v;asm volatile("movb %%gs:%1,%0":"=r"(v):"m"(cpu_data.byte));}
void unknown_base(struct state *p){asm volatile("movb $7,%%gs:%0":"=m"(p->byte));}
'''
    expected['pointer_null'] = expected['pointer_bits'] = [(16,8)]
    expected['ordinary'] = [(0,1)]
    expected['union_store'] = [(24,4)]
    native = 'typedef unsigned char byte_t; typedef unsigned int word_t;\n' + PREFIX.replace('unsigned char byte, neighbor;', 'byte_t byte; unsigned char neighbor;').replace('unsigned int word;', 'word_t word;', 1)
    (out/'native.c').write_text(native)
    (out/'source.c').write_text(source)
    run('btf',['clang-18','-target','bpf','-O1','-g','-c',out/'native.c','-o',out/'native.o'])
    run('source',['clang-18','-O1','-g','-emit-llvm','-c',out/'source.c','-o',out/'source.bc'])
    original = hashlib.sha256((out/'source.bc').read_bytes()).hexdigest()
    for label in ['first','repeat']:
        run(label,[args.tool.resolve(),'--input',out/'source.bc','--btf',out/'native.o',
            '--table',out/(label+'.scalar'),'--load-table',out/(label+'.fields'),
            '--report',out/(label+'.sites'),'--pointer-table',out/(label+'.pointers'),
            '--nullability',out/(label+'.nullability')])
    rows = list(csv.DictReader((out/'first.fields').open(),delimiter='\t'))
    actual = {}
    for row in rows:
        actual.setdefault(row['function'],[]).append((int(row['offset']),int(row['size'])))
    expected = {name:sorted(spans if name in ('pointer_null','pointer_bits') else scalar_subspans(spans)) for name,spans in expected.items()}
    assert actual == expected, actual
    for suffix in ['scalar','fields','sites','pointers','nullability']:
        assert (out/('first.'+suffix)).read_bytes() == (out/('repeat.'+suffix)).read_bytes()
    assert hashlib.sha256((out/'source.bc').read_bytes()).hexdigest() == original
    facts = list(csv.DictReader((out/'first.nullability').open(),delimiter='\t'))
    pointer = next(row for row in facts if row['field']=='pointer')
    assert int(pointer['nulls']) == 2 and int(pointer['integer_addresses']) == 1, pointer
    assert pointer['effective_nullable']=='1',pointer
    (out/'wrong-layout.c').write_text(native.replace('typedef unsigned int word_t;', 'typedef unsigned long word_t;'))
    run('wrong-layout-btf',['clang-18','-target','bpf','-O1','-g','-c',out/'wrong-layout.c','-o',out/'wrong-layout.o'])
    run('wrong-layout',[args.tool.resolve(),'--input',out/'source.bc','--btf',out/'wrong-layout.o','--table',out/'wrong-layout.scalar','--load-table',out/'wrong-layout.fields','--report',out/'wrong-layout.sites'])
    assert len((out/'wrong-layout.fields').read_text().splitlines()) == 1
    print(json.dumps(dict(controls=21,source_stores=12,exclusions=9,
        source_ir_unchanged=True,repeat_tables_equal=True,pointer_facts_not_promoted=True)))
