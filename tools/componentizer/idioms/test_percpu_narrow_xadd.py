#!/usr/bin/env python3
"""Scoped GS XADD decoding and exact writer widths; no admission claim."""
import argparse, csv, json, os, subprocess
from pathlib import Path

p = argparse.ArgumentParser()
for name in ('bindings', 'assembly', 'field-tool', 'out'):
    p.add_argument('--' + name, type=Path, required=True)
a = p.parse_args()
a.out.mkdir(parents=True, exist_ok=True)

def run(name, args, env=None):
    r = subprocess.run(list(map(str, args)), capture_output=True, env=env)
    (a.out / (name + '.log')).write_bytes(r.stdout + r.stderr)
    r.check_returncode()

record = 'struct sample { unsigned long before; unsigned char byte, neighbor; unsigned short half; unsigned word; unsigned long full, after; };\n'
source = record
reference = record
cases = []
for bits, typ, field, suffix, constraint in (
        (8, 'unsigned char', 'byte', 'b', 'q'),
        (16, 'unsigned short', 'half', 'w', 'r'),
        (32, 'unsigned', 'word', 'l', 'r'),
        (64, 'unsigned long', 'full', 'q', 'r')):
    name = 'gs' + str(bits)
    source += f'{typ} {name}(struct sample *p, {typ} v) {{ asm volatile("xadd{suffix} %0,%%gs:%1":"+{constraint}"(v),"+m"(p->{field})::"memory","cc"); return v; }}\n'
    reference += f'{typ} {name}(struct sample *p, {typ} v) {{ return v; }}\n'
    reference += f'unsigned long bpf_ebpfos_kop_percpu_area_xadd{bits}(void *p, unsigned long v) {{ return 0; }}\n'
    cases.append((name, True))
    if bits < 32:
        for prefix, segment in (('locked', 'gs'), ('ordinary', ''), ('fs', 'fs')):
            name = prefix + str(bits)
            address = ('%%' + segment + ':') if segment else ''
            lock = 'lock ' if prefix == 'locked' else ''
            source += f'{typ} {name}(struct sample *p, {typ} v) {{ asm volatile("{lock}xadd{suffix} %0,{address}%1":"+{constraint}"(v),"+m"(p->{field})::"memory","cc"); return v; }}\n'
            cases.append((name, False))
source += 'unsigned char numeric(unsigned long address, unsigned char v) { asm volatile("xaddb %0,%%gs:%1":"+q"(v),"+m"(*(unsigned char *)address)::"memory"); return v; }\n'
source += 'unsigned char negative(struct sample *p, unsigned char v) { asm volatile("xaddb %0,%%gs:%1":"+q"(v),"+m"(*((unsigned char *)p-1))::"memory"); return v; }\n'
source += 'unsigned char space(unsigned char __attribute__((address_space(1))) *p, unsigned char v) { asm volatile("xaddb %0,%%gs:%1":"+q"(v),"+m"(*p)::"memory"); return v; }\n'
cases += [(name, False) for name in ('numeric', 'negative', 'space')]
for name, text in (('source', source), ('reference', reference)):
    (a.out / (name + '.c')).write_text(text)
    if name == 'source':
        run(name, ['clang-18', '-O1', '-g', '-emit-llvm', '-c', a.out / 'source.c', '-o', a.out / 'source.bc'])
    else:
        run(name, ['clang-18', '-target', 'bpf', '-O1', '-g', '-c', a.out / 'reference.c', '-o', a.out / 'reference.o'])
env = dict(os.environ, EBPFOS_TYPE_BTF=str((a.out / 'reference.o').resolve()))
passes = ['opt-18', '-load-pass-plugin=' + str(a.bindings.resolve()),
          '-load-pass-plugin=' + str(a.assembly.resolve()),
          '-passes=ebpfos-koperation-bindings,p-x86-lower,verify']
run('lower', passes + [a.out / 'source.bc', '-o', a.out / 'lower.bc'], env)
run('disassemble', ['llvm-dis-18', a.out / 'lower.bc', '-o', a.out / 'lower.ll'])
ir = (a.out / 'lower.ll').read_text()
for name, expected in cases:
    body = ir.split('@' + name + '(', 1)[1].split('\n}', 1)[0]
    assert ('!ebpfos.koperation.percpu-rmw' in body) == expected, (name, body)
    if expected:
        assert ' asm ' not in body or 'xadd' not in body, (name, body)
        assert 'atomicrmw' not in body and 'br i1' not in body and '@llvm.assume' not in body, (name, body)
run('fields', [a.field_tool, '--input', a.out / 'lower.bc', '--btf', a.out / 'reference.o',
               '--table', a.out / 'scalar.tsv', '--load-table', a.out / 'fields.tsv',
               '--report', a.out / 'sites.tsv'])
fields = list(csv.DictReader((a.out / 'fields.tsv').open(), delimiter='\t'))
assert sorted((r['function'], r['offset'], r['size']) for r in fields) == [
    ('gs16', '10', '2'), ('gs32', '12', '4'), ('gs64', '16', '8'), ('gs8', '8', '1')], fields
run('repeat', passes + [a.out / 'lower.bc', '-o', a.out / 'repeat.bc'], env)
run('compare', ['llvm-diff-18', a.out / 'lower.bc', a.out / 'repeat.bc'])
(a.out / 'summary.json').write_text(json.dumps(dict(cases=cases, exact_widths=True, idempotent=True)))
print('GS_XADD_HOST cases=' + str(len(cases)) + ' exact_widths=1 idempotent=1')
