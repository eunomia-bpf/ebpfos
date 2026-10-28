from tests.compiler.ir import assert_same_ir
#!/usr/bin/env python3
"""Mandatory typed-object accesses impose caller checks, not LLVM promises."""
import argparse
import json
import os
import re
import subprocess
from pathlib import Path
from tools.componentizer.tests.test_abi_frame_types import btf_types


def tags(path):
    types = btf_types(path)
    return {(types[t["target"]]["name"], t["name"],
             int.from_bytes(t["payload"], "little", signed=True))
            for t in types.values() if t["kind"] == 17}

SOURCE = r'''
typedef unsigned long word;
struct node { struct node *next; word value; };
void required(struct node *d,word v) { d->next->value=v; }
extern void observe(void);
word alternatives(struct node *d,word v) {
 if(v) { d->value=v; observe(); return 1; }
 d->next->value=4; return 2;
}
void optional(struct node *d,word v) { if(d)d->next->value=v; }
void conditional(struct node *d,word v) { if(v)d->next->value=v; }
void indexed(struct node *d,word n,word v) { d[n].next->value=v; }
void explicit_nullable(struct node *d __attribute__((btf_decl_tag("arg:trusted"),btf_decl_tag("arg:nullable"))),word v) { d->next->value=v; }
void explicit_untrusted(struct node *d __attribute__((btf_decl_tag("arg:untrusted"))),word v) { d->next->value=v; }
'''


def main():
    parser = argparse.ArgumentParser(__doc__)
    for key in ['after', 'out']:
        parser.add_argument('--' + key, type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, command, env=None):
        command = list(map(str, command))
        result = subprocess.run(command, capture_output=True, text=True, env=env)
        (args.out / (label + '.log')).write_text(result.stdout + result.stderr)
        commands.append(dict(argv=command, returncode=result.returncode))
        (args.out / 'commands.json').write_text(json.dumps(commands, indent=2))
        result.check_returncode()
        return result.stdout

    (args.out / 'source.c').write_text(SOURCE)
    flags = ['clang-18', '-target', 'bpf', '-O1', '-g', '-fno-delete-null-pointer-checks']
    run('source', [*flags, '-emit-llvm', '-c', args.out / 'source.c', '-o', args.out / 'source.bc'])
    run('image', [*flags, '-c', args.out / 'source.c', '-o', args.out / 'image.o'])
    env = dict(os.environ, EBPFOS_TYPE_BTF=str((args.out / 'image.o').resolve()))
    profiles = {}
    for arm, plugin in [('after', args.after)]:
        command = ['opt-18', '-load-pass-plugin=' + str(plugin.resolve()),
                   '-passes=ebpfos-btf-native-object-arguments,ebpfos-btf-call-types,verify']
        run(arm, [*command, args.out / 'source.bc', '-o', args.out / (arm + '.bc')], env)
        run(arm + '-object', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                             args.out / (arm + '.bc'), '-o', args.out / (arm + '.o')])
        found = tags(args.out / (arm + '.o'))
        profiles[arm] = sorted(found)
        for name in ['required', 'alternatives']:
            assert (name, 'arg:trusted', 0) in found, (arm,name)
            assert (name, 'arg:nullable', 0) not in found, (arm,name)
            assert (name, 'arg:nonnull', 0) not in found, (arm,name)
        for name in ['optional', 'conditional', 'indexed', 'explicit_nullable']:
            assert (name, 'arg:trusted', 0) in found, (arm, name)
            assert (name, 'arg:nullable', 0) in found, (arm, name)
        assert ('explicit_untrusted', 'arg:untrusted', 0) in found
        assert ('explicit_untrusted', 'arg:trusted', 0) not in found
        text = run(arm + '-ir', ['llvm-dis-18', args.out / (arm + '.bc'), '-o', '-'])
        for name in ['required', 'alternatives']:
            line = next(s for s in text.splitlines() if s.startswith('define ') and '@' + name + '(' in s)
            assert not re.search(r'\bnonnull\b|\bdereferenceable\(', line), line
    run('same-instructions', ['llvm-diff-18', args.out / 'source.bc', args.out / 'after.bc'])
    run('repeat', ['opt-18', '-load-pass-plugin=' + str(args.after.resolve()),
                   '-passes=ebpfos-btf-native-object-arguments,ebpfos-btf-call-types,verify', args.out / 'after.bc',
                   '-o', args.out / 'twice.bc'], env)
    assert assert_same_ir(args.out / 'after.bc', args.out / 'twice.bc') is None
    summary = dict(required=2, excluded=5, identical_instructions=True,
                   no_llvm_nonnull_promises_added=True, idempotent=True, profiles=profiles,
                   admission_claim=False, execution_claim=False)
    (args.out / 'summary.json').write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary))
