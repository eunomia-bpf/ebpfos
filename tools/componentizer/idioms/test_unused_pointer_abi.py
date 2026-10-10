#!/usr/bin/env python3
"""Unused pointer formals use the existing zero-word ABI at every arity."""
import argparse
import csv
import json
import subprocess
from pathlib import Path

SOURCE = r'''
typedef unsigned long long word;
struct opaque;
word ignored(const void *p, word n) { return n + 7; }
word incomplete(struct opaque *p, word n) { return n + 11; }
word function_pointer(word (*p)(word), word n) { return n + 13; }
__attribute__((noinline)) word leaf(const void *p, word n) { return n + 17; }
word forwarded(const void *p, word n) { return leaf(p, n); }
word tagged(void __attribute__((btf_type_tag("user"))) *p, word n) { return n; }
word tagged_read(const word __attribute__((btf_type_tag("opaque_kind"))) *p, word n) { return *p + n; }
word contract(void *p __attribute__((btf_decl_tag("arg:ctx"))), word n) { return n; }
word escaped(const void *p, word n) { return n; }
word (*held)(const void *, word) = escaped;
word loaded(const word *p, word n) { return *p + n; }
void written(word *p, word n) { *p = n; }
extern word unknown(const void *);
word called(const void *p, word n) { return unknown(p) + n; }
void *saved;
word stored(void *p, word n) { saved = p; return n; }
'''


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--units', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    a = parser.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv):
        argv = list(map(str, argv))
        result = subprocess.run(argv, capture_output=True, text=True)
        (a.out / (label + '.log')).write_text(result.stdout + result.stderr)
        commands.append(dict(label=label, argv=argv, rc=result.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        result.check_returncode()
        return result.stdout

    (a.out / 'source.c').write_text(SOURCE)
    run('compile', ['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm', '-c',
                    a.out / 'source.c', '-o', a.out / 'source.bc'])
    opt = ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
           '-passes=ebpfos-scalar-arg-packets,verify']
    run('lower', [*opt, a.out / 'source.bc', '-o', a.out / 'fixed.bc'])
    run('repeat', [*opt, a.out / 'fixed.bc', '-o', a.out / 'twice.bc'])
    assert (a.out / 'fixed.bc').read_bytes() == (a.out / 'twice.bc').read_bytes()
    text = run('disassemble', ['llvm-dis-18', a.out / 'fixed.bc', '-o', '-'])
    definitions = {line.split('@')[1].split('(')[0]: line for line in text.splitlines()
                   if line.startswith('define ')}
    for name in ('ignored', 'incomplete', 'function_pointer', 'leaf', 'forwarded', 'tagged'):
        assert '(' + 'i64 ' in definitions[name], definitions[name]
        assert 'ptr ' not in definitions[name], definitions[name]
    for name in ('tagged_read', 'contract', 'escaped', 'loaded', 'written', 'called', 'stored'):
        assert 'ptr ' in definitions[name], definitions[name]
    assert 'call i64 @leaf(i64 0,' in text
    assert 'ebpfos.source.value-abi' in text
    # Only actual BTF type tags can move to the retained logical signature.
    # Unrecognized annotation kinds remain on their unchanged pointer ABI.
    original = run('source-ir', ['llvm-dis-18', a.out / 'source.bc', '-o', '-'])
    (a.out / 'unknown-annotation.ll').write_text(original.replace(
        '!"btf_type_tag"', '!"other_annotation"'))
    run('unknown-annotation', [*opt, a.out / 'unknown-annotation.ll',
                              '-o', a.out / 'unknown-annotation.bc'])
    unknown = run('unknown-annotation-ir', ['llvm-dis-18',
                  a.out / 'unknown-annotation.bc', '-o', '-'])
    tagged = next(line for line in unknown.splitlines()
                  if line.startswith('define ') and '@tagged(' in line)
    assert 'ptr ' in tagged
    run('codegen', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                    a.out / 'fixed.bc', '-o', a.out / 'fixed.o'])
    # The product rule is BPF-only; source pointer ABIs remain native.
    run('native', ['clang-18', '-O2', '-g', '-emit-llvm', '-c',
                   a.out / 'source.c', '-o', a.out / 'native.bc'])
    run('native-pass', [*opt, a.out / 'native.bc', '-o', a.out / 'native-fixed.bc'])
    assert (a.out / 'native.bc').read_bytes() == (a.out / 'native-fixed.bc').read_bytes()
    # Preparation must retain the same unused requirement when extraction
    # replaces the actual leaf by a declaration in the caller's unit.
    run('prepare', [a.units.resolve(), '--prepare', '--input', a.out / 'source.bc',
                    '--out', a.out / 'prepared'])
    run('extract', [a.units.resolve(), '--input', a.out / 'prepared/linked.bc',
                    '--out', a.out / 'units'])
    rows = list(csv.DictReader((a.out / 'units/functions-0.tsv').open(), delimiter='\t'))
    ident = next(row['id'] for row in rows if row['function'] == 'forwarded')
    run('caller', [*opt, a.out / f'units/{ident}.bc', '-o', a.out / 'caller.bc'])
    caller = run('caller-ir', ['llvm-dis-18', a.out / 'caller.bc', '-o', '-'])
    declaration = next(line for line in caller.splitlines()
                       if line.startswith('declare ') and '@leaf(' in line)
    assert '@leaf(i64' in declaration
    assert 'call i64 @leaf(i64 0,' in caller
    prepared = run('prepared-ir', ['llvm-dis-18', a.out / 'prepared/linked.bc', '-o', '-'])
    # A changed available body must invalidate the old unused descriptor.
    header = next(line for line in prepared.splitlines()
                  if line.startswith('define ') and '@leaf(' in line)
    start = prepared.index(header)
    end = prepared.index('\n}', start)
    body = prepared[start:end]
    assert 'ptr ' in body.split('{', 1)[0] and 'ret i64' in body
    (a.out / 'changed.ll').write_text(prepared[:start] + body.replace(
        'ret i64', 'store volatile i8 7, ptr %0\n  ret i64') + prepared[end:])
    run('changed', [*opt, a.out / 'changed.ll', '-o', a.out / 'changed.bc'])
    changed = run('changed-ir', ['llvm-dis-18', a.out / 'changed.bc', '-o', '-'])
    prototype = next(line for line in changed.splitlines()
                     if line.startswith('define ') and '@leaf(' in line)
    assert 'ptr ' in prototype and 'store volatile i8 7' in changed
    summary = dict(lowered=6, excluded=7, idempotent=True, native_unchanged=True,
                   extracted_declaration_consistent=True, changed_body_rechecked=True,
                   unknown_annotations_excluded=True)
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
