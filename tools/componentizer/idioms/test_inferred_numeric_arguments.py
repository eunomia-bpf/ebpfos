#!/usr/bin/env python3
"""Inferred nominal roles do not pin a closed address-only value ABI (host)."""
import argparse
import ctypes
import gzip
import json
import re
import subprocess
from pathlib import Path

SOURCE = r'''
typedef unsigned long word;
struct node { struct node *next; word value; };
struct opaque;
struct node sentinel;
__attribute__((noinline)) word equal(struct node *p __attribute__((btf_decl_tag("arg:untrusted")))) { return p == &sentinel; }
__attribute__((noinline)) word opaque_bits(struct opaque *p __attribute__((btf_decl_tag("arg:untrusted"))), word salt) { return ((word)p >> 3) ^ salt; }
__attribute__((noinline)) word null_bits(struct node *p __attribute__((btf_decl_tag("arg:untrusted")))) { return p == 0; }
word equal_view(word which) { return equal(which ? &sentinel : 0); }
word opaque_view(word bits, word salt) { return opaque_bits((struct opaque *)bits,salt); }
word null_view(word bits) { return null_bits((struct node *)bits); }
word read_value(struct node *p) { return p->value; }
void write_value(struct node *p, word n) { p->value=n; }
struct node *published;
word escape(struct node *p) { published=p; return p == &sentinel; }
extern void unknown(struct node *);
word forward(struct node *p) { unknown(p); return p == 0; }
word trusted(struct node *p __attribute__((btf_decl_tag("arg:trusted")))) { return (word)p; }
word nonnull(struct node *p __attribute__((btf_decl_tag("arg:nonnull")))) { return (word)p; }
word nullable(struct node *p __attribute__((btf_decl_tag("arg:nullable")))) { return (word)p; }
word custom(struct node *p __attribute__((btf_decl_tag("custom")))) { return (word)p; }
'''


def main():
    p = argparse.ArgumentParser(__doc__)
    for name in ('plugin', 'baseline', 'out'):
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True); commands = []

    def run(label, argv):
        argv = list(map(str, argv)); q = subprocess.run(argv, capture_output=True)
        commands.append(dict(label=label, argv=argv, rc=q.returncode))
        (a.out / (label + '.log.gz')).write_bytes(gzip.compress(q.stdout + q.stderr))
        (a.out / 'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
        q.check_returncode(); return q.stdout.decode()

    (a.out / 'source.c').write_text(SOURCE)
    run('compile', ['clang-18', '-target', 'bpf', '-O1', '-g', '-emit-llvm', '-c',
                    a.out / 'source.c', '-o', a.out / 'source.bc'])
    text = run('text', ['llvm-dis-18', a.out / 'source.bc', '-o', '-'])
    names = ['equal', 'opaque_bits', 'null_bits', 'read_value', 'write_value',
             'escape', 'forward', 'trusted', 'nonnull', 'nullable', 'custom']
    for name in names:
        text, n = re.subn(r'(^define[^\n]*@' + name + r'\(ptr)',
                         r'\1 "ebpfos.typed.object" "ebpfos.inferred.read.object"',
                         text, flags=re.M)
        assert n == 1, name
    (a.out / 'marked.ll').write_text(text)
    outputs = {}
    for arm, plugin in [('before', a.baseline), ('after', a.plugin)]:
        output = a.out / (arm + '.bc'); outputs[arm] = output
        run(arm, ['opt-18', '-load-pass-plugin=' + str(plugin.resolve()),
                  '-passes=ebpfos-scalar-arg-packets,verify', a.out / 'marked.ll', '-o', output])
        outputs[arm + '_text'] = run(arm + '-text', ['llvm-dis-18', output, '-o', '-'])
    controls = []
    for name in names:
        for arm in ('before', 'after'):
            definition = next(l for l in outputs[arm + '_text'].splitlines()
                              if l.startswith('define ') and '@' + name + '(' in l)
            scalar = name in names[:3] and arm == 'after'
            assert ('%scalar_tail' in definition) == scalar, definition
            controls.append(dict(function=name, arm=arm, scalar=scalar))
    for name in names[3:]:
        run(name + '-unchanged', ['llvm-diff-18', outputs['before'], outputs['after'], name])
    # An unrelated string promise must still prevent the representation rewrite.
    extra = text.replace('"ebpfos.inferred.read.object"', '"ebpfos.inferred.read.object" "owner"="x"')
    (a.out / 'extra.ll').write_text(extra)
    extra = run('extra', ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
                         '-passes=ebpfos-scalar-arg-packets,verify', a.out / 'extra.ll', '-S', '-o', '-'])
    assert all(re.search('@' + n + r'\(ptr', extra) for n in names[:3])
    run('idempotent', ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
                      '-passes=ebpfos-scalar-arg-packets,verify', outputs['after'], '-o', a.out / 'twice.bc'])
    run('idempotent-diff', ['llvm-diff-18', outputs['after'], a.out / 'twice.bc'])
    # Compare defined numeric observations after ordinary host code generation.
    for arm in ('before', 'after'):
        host = outputs[arm + '_text'].replace('target triple = "bpf"', 'target triple = "x86_64-pc-linux-gnu"')
        host = re.sub(r'^target datalayout = .*\n', '', host, flags=re.M)
        (a.out / (arm + '-host.ll')).write_text(host)
        run(arm + '-host', ['clang-18', '-shared', '-fPIC', '-O2', a.out / (arm + '-host.ll'),
                           '-o', a.out / (arm + '.so')])
    libs = [ctypes.CDLL(str((a.out / (arm + '.so')).resolve()), mode=1) for arm in ('before', 'after')]
    pairs = 0
    for name in ('opaque_view', 'null_view', 'equal_view'):
        for lib in libs:
            f = getattr(lib, name); f.restype = ctypes.c_ulong
            f.argtypes = [ctypes.c_ulong] + ([ctypes.c_ulong] if name == 'opaque_view' else [])
        for bits in [0, 1, 8, 0x12345678, (1 << 63), (1 << 64)-1]:
            for salt in range(17):
                args = [bits] + ([salt] if name == 'opaque_view' else [])
                assert getattr(libs[0], name)(*args) == getattr(libs[1], name)(*args)
                pairs += 1
    result = dict(controls=controls, host_pairs=pairs, differences=0, KVM=False)
    (a.out / 'summary.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(dict(controls=len(controls)+5, host_pairs=pairs, differences=0)))


if __name__ == '__main__':
    main()
