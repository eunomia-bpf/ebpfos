#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Finite data-address results preserve bytes, effects, and source imports."""
import argparse
import csv
import json
import re
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser()
for name in ['before', 'after', 'linker', 'units', 'out']:
    parser.add_argument('--' + name, type=Path, required=True)
args = parser.parse_args()
args.out.mkdir(parents=True, exist_ok=True)
commands = []

def run(label, argv, fails=False):
    argv = list(map(str, argv))
    result = subprocess.run(argv, capture_output=True, text=True)
    (args.out / (label + '.log')).write_text(result.stdout + result.stderr)
    commands.append(dict(label=label, argv=argv, rc=result.returncode))
    (args.out / 'commands.json').write_text(json.dumps(commands, indent=2))
    assert (result.returncode != 0) == fails, (label, result.stderr)
    return result.stdout

source = r'''
typedef unsigned long word;
char external_bytes[16]="external bytes";
const char constant_bytes[16]="constant bytes";
__attribute__((noinline)) char *external(word n) {
  external_bytes[0]^=(char)n;
  return n&1 ? external_bytes+3 : external_bytes;
}
__attribute__((noinline)) const char *table(word n) {
  return n&1 ? constant_bytes+2 : constant_bytes+5;
}
__attribute__((noinline)) const char *literal(word n) {
  return n&1 ? "literal-one"+2 : "literal-two"+3;
}
__attribute__((noinline)) const char *mixed(const char *p,word n) {
  return n&1 ? p : (n&2 ? 0 : "mixed-literal");
}
enum scalar_kind {SCALAR_ZERO,SCALAR_ONE};
__attribute__((noinline)) const char *promoted(enum scalar_kind n) {return n==SCALAR_ONE ? "one" : "zero";}
static char private_bytes[8]="private";
char *private_state(void) {return private_bytes;}
static const char significant_bytes[8]="address";
const char *volatile visible_address=significant_bytes;
const char *private_address(void) {return significant_bytes;}
_Thread_local char tls_bytes[8];
char *tls_result(void) {return tls_bytes;}
char percpu_bytes[8] __attribute__((section(".data..percpu")));
char *percpu_result(void) {return percpu_bytes;}
const char *address_taken(void) {return "callback";}
const char *(*callback)(void)=address_taken;
const char *offset(const char *p) {return p+1;}
const char *unused_pointer(void *p) {return "unused-formal";}
__attribute__((noinline)) word observe(word n) {
 const char *a=external(n),*b=table(n),*c=literal(n),*d=mixed(c,n);
 word v=(a==external(0))+(unsigned char)promoted((enum scalar_kind)n)[0]; /* existing external object identity */
 for(word i=0;i<5;i++)v=v*131+(unsigned char)a[i]+(unsigned char)b[i]+(unsigned char)c[i];
 if(d)v=v*131+(unsigned char)d[0];
 return v;
}
'''
(args.out / 'source.c').write_text(source)
# Clang's BPF target refuses TLS before a pass can see it. Compile source IR
# for the host, then change only target layout/triple for this LLVM control.
run('source', ['clang-18', '-O1', '-g', '-fno-delete-null-pointer-checks', '-emit-llvm', '-S', args.out/'source.c', '-o', args.out/'source.ll'])
text = (args.out/'source.ll').read_text()
text = re.sub(r'^target datalayout = .*$', 'target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"', text, flags=re.M)
text = re.sub(r'^target triple = .*$', 'target triple = "bpf"', text, flags=re.M)
(args.out/'input.ll').write_text(text)
positive = ['external', 'table', 'literal', 'mixed', 'promoted']
excluded = ['private_state', 'private_address', 'tls_result', 'percpu_result', 'address_taken', 'offset']
indices = {}
outputs = []
(args.out/'host.c').write_text('#include <stdio.h>\nextern unsigned long observe(unsigned long);int main(void){for(unsigned long n=0;n<4097;n++)printf("%lu:%lu\\n",n,observe(n*0x9e3779b97f4a7c15UL));}\n')
for arm, plugin in [('before', args.before), ('after', args.after)]:
    run(arm, ['opt-18', '-load-pass-plugin='+str(plugin.resolve()), '-passes=ebpfos-abi-debug,verify', args.out/'input.ll', '-o', args.out/(arm+'.bc')])
    ir = run(arm+'-ir', ['llvm-dis-18', args.out/(arm+'.bc'), '-o', '-'])
    for name in positive + excluded:
        line = next(l for l in ir.splitlines() if l.startswith('define ') and '@'+name+'(' in l)
        assert ('i32 @'+name+'(' in line) == (arm == 'after' and name in positive), (arm, name, line)
    run(arm+'-host', ['clang-18', '-O2', '-Wno-override-module', '-target', 'x86_64-linux-gnu', args.out/(arm+'.bc'), args.out/'host.c', '-o', args.out/(arm+'.host')])
    outputs.append(run(arm+'-execute', [args.out/(arm+'.host')]))
    run(arm+'-units', [args.units.resolve(), '--input', args.out/(arm+'.bc'), '--out', args.out/(arm+'-units')])
    indices[arm] = {x['function']:x['id'] for x in csv.DictReader(open(args.out/(arm+'-units/functions-0.tsv')), delimiter='\t')}
assert outputs[0] == outputs[1]
# Mixed old caller/new providers; the source caller has no selector decoder.
providers = {n:args.out/'after-units'/(indices['after'][n]+'.bc') for n in positive}
caller = args.out/'before-units'/(indices['before']['observe']+'.bc')
(args.out/'members').write_text('\n'.join(['observe', *providers])+'\n')
(args.out/'units.tsv').write_text('function\tunit\nobserve\t'+str(caller.resolve())+'\n'+''.join(n+'\t'+str(p.resolve())+'\n' for n,p in providers.items()))
run('mixed-link', [args.linker.resolve(), '--compiled-units', '--units', args.out/'units.tsv', '--members', args.out/'members', '--entry', 'observe', '--out', args.out/'mixed.bc', '--graph', args.out/'mixed.tsv'])
run('mixed-verify', ['opt-18', '-passes=verify', args.out/'mixed.bc', '-disable-output'])
run('mixed-host', ['clang-18', '-O2', '-Wno-override-module', '-target', 'x86_64-linux-gnu', args.out/'mixed.bc', args.out/'host.c', '-o', args.out/'mixed.host'])
assert run('mixed-execute', [args.out/'mixed.host']) == outputs[0]
# Malformed or forged descriptors cannot make missing state or private
# address-sensitive data available through this ABI.
provider = run('literal-provider-ir', ['llvm-dis-18', providers['literal'], '-o', '-'])
for label, changed in [
    ('missing-global', re.sub(r'"ebpfos.symbol.results"="[^"]*"', '"ebpfos.symbol.results"="7:missing:0;"', provider)),
    ('outside-global', re.sub(r'(:)\d+;', r'\g<1>999999;', provider)),
    ('significant-address', provider.replace('dso_local unnamed_addr constant', 'private constant')),
    ('mutable-private', provider.replace('dso_local unnamed_addr constant', 'private unnamed_addr global')),
    ('malformed-length', re.sub(r'"ebpfos.symbol.results"="[^"]*"', '"ebpfos.symbol.results"="999999:short:0;"', provider)),
]:
    (args.out/(label+'.ll')).write_text(changed)
    run(label+'-parse', ['opt-18', '-passes=verify', args.out/(label+'.ll'), '-o', args.out/(label+'.bc')])
    table = 'function\tunit\nobserve\t'+str(caller.resolve())+'\n'+''.join(n+'\t'+str((args.out/(label+'.bc')).resolve() if n=='literal' else p.resolve())+'\n' for n,p in providers.items())
    (args.out/(label+'.tsv')).write_text(table)
    run(label+'-link', [args.linker.resolve(), '--compiled-units', '--units', args.out/(label+'.tsv'), '--members', args.out/'members', '--entry', 'observe', '--out', args.out/(label+'-out.bc'), '--graph', args.out/(label+'-graph.tsv')], fails=True)
# An actual private unnamed constant sequence remains safe to copy; no
# initializer with addresses or writable state is duplicated.
private = provider.replace('dso_local unnamed_addr constant', 'private unnamed_addr constant')
assert private != provider
(args.out/'private-sequence.ll').write_text(private)
run('private-sequence-parse', ['opt-18', '-passes=verify', args.out/'private-sequence.ll', '-o', args.out/'private-sequence.bc'])
(args.out/'private-sequence.tsv').write_text('function\tunit\nobserve\t'+str(caller.resolve())+'\n'+''.join(n+'\t'+str((args.out/'private-sequence.bc').resolve() if n=='literal' else p.resolve())+'\n' for n,p in providers.items()))
run('private-sequence-link', [args.linker.resolve(), '--compiled-units', '--units', args.out/'private-sequence.tsv', '--members', args.out/'members', '--entry', 'observe', '--out', args.out/'private-sequence-out.bc', '--graph', args.out/'private-sequence-graph.tsv'])
run('private-sequence-host', ['clang-18', '-O2', '-Wno-override-module', '-target', 'x86_64-linux-gnu', args.out/'private-sequence-out.bc', args.out/'host.c', '-o', args.out/'private-sequence.host'])
assert run('private-sequence-execute', [args.out/'private-sequence.host']) == outputs[0]
# An earlier physical input erasure must not silently compose with a new
# result ABI while source callback declarations can still retain that input.
erased = run('erased-source-ir', ['llvm-dis-18', args.out/'before-units'/(indices['before']['unused_pointer']+'.bc'), '-o', '-'])
line = next(l for l in erased.splitlines() if l.startswith('define ') and '@unused_pointer(' in l)
changed = re.sub(r'@unused_pointer\(ptr[^%]*%0\)', '@unused_pointer(i64 %0)', line)
assert changed != line
transport = erased.replace(line, changed).replace('metadata ptr %0', 'metadata i64 %0')
(args.out/'erased-input.ll').write_text(transport)
run('erased-input', ['opt-18', '-load-pass-plugin='+str(args.after.resolve()), '-passes=ebpfos-abi-debug,verify', args.out/'erased-input.ll', '-o', args.out/'erased-input.bc'])
erased = run('erased-input-ir', ['llvm-dis-18', args.out/'erased-input.bc', '-o', '-'])
line = next(l for l in erased.splitlines() if l.startswith('define ') and '@unused_pointer(' in l)
assert 'ptr @unused_pointer(i64' in line, line
# Widened scalar registers keep their role even though their logical enum
# prototype has fewer bits; this must not be confused with erased pointers.
promoted = run('promoted-source-ir', ['llvm-dis-18', args.out/'before-units'/(indices['before']['promoted']+'.bc'), '-o', '-'])
line = next(l for l in promoted.splitlines() if l.startswith('define ') and '@promoted(' in l)
changed = re.sub(r'@promoted\(i32[^%]*%0\)', '@promoted(i64 %0)', line)
assert changed != line
promoted = promoted.replace(line, changed).replace('i32 %0', 'i64 %0')
(args.out/'promoted-input.ll').write_text(promoted)
run('promoted-input', ['opt-18', '-load-pass-plugin='+str(args.after.resolve()), '-passes=ebpfos-abi-debug,verify', args.out/'promoted-input.ll', '-o', args.out/'promoted-input.bc'])
promoted = run('promoted-input-ir', ['llvm-dis-18', args.out/'promoted-input.bc', '-o', '-'])
line = next(l for l in promoted.splitlines() if l.startswith('define ') and '@promoted(' in l)
assert 'i32 @promoted(i64' in line, line
run('repeat', ['opt-18', '-load-pass-plugin='+str(args.after.resolve()), '-passes=ebpfos-abi-debug,verify', args.out/'after.bc', '-o', args.out/'twice.bc'])
run('repeat-diff', ['llvm-diff-18', args.out/'after.bc', args.out/'twice.bc'])
summary = dict(positive=len(positive), excluded=len(excluded), negative_imports=5, host_pairs=12291, private_sequence=True, mixed_units=True, idempotent=True, erased_input_preserved=True, scalar_widening=True)
(args.out/'summary.json').write_text(json.dumps(summary, indent=2))
print(summary)
