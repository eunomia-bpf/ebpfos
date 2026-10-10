#!/usr/bin/env python3
"""Stored callback bits retain logical types, effects and extracted call ABIs."""
import argparse
import csv
import json
import re
import subprocess
from pathlib import Path

SOURCE = r'''
typedef unsigned long long word;
typedef void (*callback)(void);
callback saved;
volatile word effects;
struct record { callback slot; };
__attribute__((noinline)) callback produce(word bits) { effects++; return (callback)bits; }
__attribute__((noinline)) void save(callback p) { saved = p; }
__attribute__((noinline)) void relay(callback p) { save(p); }
__attribute__((noinline)) void chain(callback p) { relay(p); }
void forward_selected(callback p, callback q, word choose) { relay(choose ? p : q); }
void field(struct record *r, callback p) { r->slot = p; }
word selected(callback p, callback q, word choose) {
 callback value = choose ? p : q;
 saved = value;
 return value == p;
}
void caller(word bits) { save(produce(bits)); }
void *data;
void data_store(void *p) { data = p; }
__attribute__((noinline)) void invoke(callback p) { p(); }
void forward_invocation(callback p) { invoke(p); }
__attribute__((noinline)) void dereference(callback p) { *(volatile char *)p = 7; }
void forward_memory(callback p) { dereference(p); }
extern void unknown(callback);
void forwarded(callback p) { unknown(p); }
void contract(callback p __attribute__((btf_decl_tag("arg:ctx")))) { saved = p; }
void atomic_store(callback p) { __atomic_store_n(&saved, p, __ATOMIC_SEQ_CST); }
void escaped(callback p) { saved = p; }
void (*held)(callback) = escaped;
'''


def main():
    parser = argparse.ArgumentParser(__doc__)
    for name in ('plugin', 'units', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    a = parser.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv):
        argv = list(map(str, argv))
        r = subprocess.run(argv, capture_output=True, text=True)
        (a.out / (label + '.log')).write_text(r.stdout + r.stderr)
        commands.append(dict(label=label, argv=argv, rc=r.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        r.check_returncode()
        return r.stdout

    def definition(text, name):
        return next(line for line in text.splitlines()
                    if line.startswith('define ') and '@' + name + '(' in line)

    (a.out / 'source.c').write_text(SOURCE)
    run('compile', ['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm', '-c',
                    a.out / 'source.c', '-o', a.out / 'source.bc'])
    opt = ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
           '-passes=ebpfos-scalar-arg-packets,verify']
    run('lower', [*opt, a.out / 'source.bc', '-o', a.out / 'fixed.bc'])
    run('repeat', [*opt, a.out / 'fixed.bc', '-o', a.out / 'twice.bc'])
    assert (a.out / 'fixed.bc').read_bytes() == (a.out / 'twice.bc').read_bytes()
    text = run('fixed-ir', ['llvm-dis-18', a.out / 'fixed.bc', '-o', '-'])
    for name in ('save', 'field', 'selected', 'relay', 'chain', 'forward_selected'):
        assert 'scalar_tail' in definition(text, name), definition(text, name)
    for name in ('data_store', 'invoke', 'forwarded', 'contract', 'atomic_store', 'escaped',
                 'forward_invocation', 'dereference', 'forward_memory'):
        assert 'scalar_tail' not in definition(text, name), definition(text, name)
        assert 'ptr ' in definition(text, name)
    assert 'ebpfos.source.value-abi' in text
    assert 'call ptr @produce' in text and 'store ptr' in text and 'icmp eq ptr' in text
    run('native', ['clang-18', '-O2', '-g', '-emit-llvm', '-c', a.out / 'source.c', '-o', a.out / 'native.bc'])
    run('native-pass', [*opt, a.out / 'native.bc', '-o', a.out / 'native-fixed.bc'])
    assert (a.out / 'native.bc').read_bytes() == (a.out / 'native-fixed.bc').read_bytes()
    run('prepare', [a.units.resolve(), '--prepare', '--input', a.out / 'source.bc', '--out', a.out / 'prepared'])
    run('extract', [a.units.resolve(), '--input', a.out / 'prepared/linked.bc', '--out', a.out / 'units'])
    rows = list(csv.DictReader((a.out / 'units/functions-0.tsv').open(), delimiter='\t'))
    ident = next(row['id'] for row in rows if row['function'] == 'caller')
    run('caller', [*opt, a.out / f'units/{ident}.bc', '-o', a.out / 'caller.bc'])
    caller = run('caller-ir', ['llvm-dis-18', a.out / 'caller.bc', '-o', '-'])
    declaration = next(line for line in caller.splitlines() if line.startswith('declare ') and '@save(' in line)
    group = re.search(r'#([0-9]+)', declaration).group(1)
    assert '"ebpfos.scalar-tail"' in next(line for line in caller.splitlines() if line.startswith('attributes #' + group + ' =')), declaration
    assert 'call ptr @produce' in caller and 'call void @save(ptr' in caller
    ident = next(row['id'] for row in rows if row['function'] == 'chain')
    run('chain', [*opt, a.out / f'units/{ident}.bc', '-o', a.out / 'chain.bc'])
    chain = run('chain-ir', ['llvm-dis-18', a.out / 'chain.bc', '-o', '-'])
    assert 'scalar_tail' in definition(chain, 'chain')
    assert 'call void @relay(ptr' in chain
    prepared = run('prepared-ir', ['llvm-dis-18', a.out / 'prepared/linked.bc', '-o', '-'])
    start = prepared.index(definition(prepared, 'save'))
    end = prepared.index('\n}', start)
    body = prepared[start:end]
    # A prepared profile cannot authorize a newly added dereference.
    (a.out / 'changed.ll').write_text(prepared[:start] + body.replace(
        'ret void', 'store volatile i8 7, ptr %0\n  ret void') + prepared[end:])
    run('changed', [*opt, a.out / 'changed.ll', '-o', a.out / 'changed.bc'])
    changed = run('changed-ir', ['llvm-dis-18', a.out / 'changed.bc', '-o', '-'])
    assert 'scalar_tail' not in definition(changed, 'save')
    assert 'scalar_tail' not in definition(changed, 'relay')
    assert 'scalar_tail' not in definition(changed, 'chain')
    assert 'store volatile i8 7' in changed
    # Exercise an actual LLVM type tag. Clang 18 did not emit the tag for
    # the attempted function-pointer attribute placements; those diagnostics
    # are front-end observations, not exclusion coverage.
    source_ir = run('source-ir', ['llvm-dis-18', a.out / 'source.bc', '-o', '-'])
    # Both caller-first and callee-first module order need the original graph
    # facts. Rewriting a leaf must not suppress a later relay's conversion.
    bodies = re.findall(r'^define [^\n]*\{\n.*?^\}', source_ir, re.MULTILINE | re.DOTALL)
    reversed_ir = source_ir
    for body in bodies:
        reversed_ir = reversed_ir.replace(body, '', 1)
    position = reversed_ir.index('attributes #')
    reversed_ir = reversed_ir[:position] + '\n'.join(reversed(bodies)) + '\n' + reversed_ir[position:]
    (a.out / 'reversed.ll').write_text(reversed_ir)
    run('reversed', [*opt, a.out / 'reversed.ll', '-o', a.out / 'reversed.bc'])
    reversed_text = run('reversed-ir', ['llvm-dis-18', a.out / 'reversed.bc', '-o', '-'])
    for name in ('save', 'relay', 'chain', 'forward_selected'):
        assert 'scalar_tail' in definition(reversed_text, name)
    relay_body = next(body for body in bodies if '@relay(' in body.splitlines()[0])
    for label, call in [('musttail', 'musttail call void @save(ptr noundef %0)'),
                        ('bundle', 'tail call void @save(ptr noundef %0) ["deopt"(i32 1)]')]:
        revised = relay_body.replace('tail call void @save(ptr noundef %0)', call)
        assert revised != relay_body
        (a.out / (label + '.ll')).write_text(source_ir.replace(relay_body, revised))
        run(label, [*opt, a.out / (label + '.ll'), '-o', a.out / (label + '.bc')])
        revised = run(label + '-ir', ['llvm-dis-18', a.out / (label + '.bc'), '-o', '-'])
        assert 'scalar_tail' not in definition(revised, 'relay')
        assert 'scalar_tail' not in definition(revised, 'chain')
    callback = next(line for line in source_ir.splitlines() if 'name: "callback"' in line)
    pointer_id = re.search(r'baseType: (![0-9]+)', callback).group(1)
    pointer = next(line for line in source_ir.splitlines() if line.startswith(pointer_id + ' ='))
    tagged = source_ir.replace(pointer, pointer[:-1] + ', annotations: !90000)')
    tagged += '\n!90000 = !{!90001}\n!90001 = !{!"btf_type_tag", !"code_kind"}\n'
    (a.out / 'tagged.ll').write_text(tagged)
    run('tagged', [*opt, a.out / 'tagged.ll', '-o', a.out / 'tagged.bc'])
    tagged_ir = run('tagged-ir', ['llvm-dis-18', a.out / 'tagged.bc', '-o', '-'])
    assert 'code_kind' in tagged_ir and 'scalar_tail' not in definition(tagged_ir, 'save')
    # A stale code descriptor on a data-pointer declaration must not scalarize it.
    source_ir = run('source-ir', ['llvm-dis-18', a.out / 'source.bc', '-o', '-'])
    (a.out / 'stale.ll').write_text('''
target triple = "bpf"
target datalayout = "e-p:64:64-i64:64-n32:64"
declare !dbg !0 void @data_store(ptr "ebpfos.address.value"="code")
!llvm.module.flags = !{!5}
!0 = !DISubprogram(name: "data_store", scope: !1, file: !1, line: 1, type: !2, spFlags: 0)
!1 = !DIFile(filename: "stale", directory: ".")
!2 = !DISubroutineType(types: !3)
!3 = !{null, !4}
!4 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !6, size: 64)
!5 = !{i32 2, !"Debug Info Version", i32 3}
!6 = !DIBasicType(name: "word", size: 64, encoding: DW_ATE_unsigned)
''')
    run('stale', [*opt, a.out / 'stale.ll', '-o', a.out / 'stale.bc'])
    stale_ir = run('stale-ir', ['llvm-dis-18', a.out / 'stale.bc', '-o', '-'])
    declaration = next(line for line in stale_ir.splitlines() if line.startswith('declare ') and '@data_store(' in line)
    assert '"ebpfos.scalar-tail"' not in stale_ir
    summary = dict(lowered=6, excluded=10, idempotent=True, native_unchanged=True,
                   extracted_declaration_consistent=True, changed_body_rechecked=True,
                   transitive_body_rechecked=True, extracted_forwarding_consistent=True,
                   module_order_independent=True, constrained_calls_excluded=True,
                   stale_data_pointer_descriptor_excluded=True, producer_effect_retained=True)
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
