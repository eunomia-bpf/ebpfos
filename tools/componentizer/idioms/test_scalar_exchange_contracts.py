#!/usr/bin/env python3
"""Source-required address exchanges keep their bounded writable-memory ABI."""
import argparse
import json
import os
import re
import subprocess
from pathlib import Path

SOURCE = r'''
typedef unsigned long word;
struct slot { unsigned lock; void *next; void *owner; };
struct owned { unsigned lock; void *next; void *owner __attribute__((btf_decl_tag("owner"))); };
struct frozen { unsigned lock; void *next; void *const owner; };
struct domain { unsigned lock; void *next; void __attribute__((btf_type_tag("user"))) *owner; };
void *escaped;
__attribute__((noinline)) void init(struct slot *d,void *p) {
 d->lock=0;d->next=0;word bits=(word)p|1;
 (void)__atomic_exchange_n(&d->owner,(void *)bits,__ATOMIC_SEQ_CST);
}
__attribute__((noinline)) void release(struct slot *d,void *p) {
 d->lock=1;d->next=0;(void)__atomic_exchange_n(&d->owner,p,__ATOMIC_RELEASE);
}
__attribute__((noinline)) void volatile_init(volatile struct slot *d,void *p) {
 d->lock=0;d->next=0;(void)__atomic_exchange_n(&d->owner,p,__ATOMIC_SEQ_CST);
}
void owned(struct owned *d,void *p) {d->lock=0;(void)__atomic_exchange_n(&d->owner,p,__ATOMIC_SEQ_CST);}
void frozen(struct frozen *d,void *p) {d->lock=0;(void)__atomic_exchange_n((void **)&d->owner,p,__ATOMIC_SEQ_CST);}
void domain(struct domain *d,void *p) {d->lock=0;(void)__atomic_exchange_n(&d->owner,p,__ATOMIC_SEQ_CST);}
void partial(struct slot *d,void *p) {d->lock=0;(void)__atomic_exchange_n((void **)((char *)&d->owner+4),p,__ATOMIC_SEQ_CST);}
void unbounded(struct slot *d,void *p,word n) {(void)__atomic_exchange_n(&d[n].owner,p,__ATOMIC_SEQ_CST);}
word followed(struct slot *d,void *p) {return *(unsigned char *)__atomic_exchange_n(&d->owner,p,__ATOMIC_SEQ_CST);}
void escaped_old(struct slot *d,void *p) {escaped=__atomic_exchange_n(&d->owner,p,__ATOMIC_SEQ_CST);}
void incoming_owned(struct slot *d,void *p __attribute__((btf_decl_tag("owner")))) {(void)__atomic_exchange_n(&d->owner,p,__ATOMIC_SEQ_CST);}
void loaded(struct slot *d,const struct slot *s) {(void)__atomic_exchange_n(&d->owner,s->owner,__ATOMIC_SEQ_CST);}
void optional(struct slot *d,void *p) {if(d)(void)__atomic_exchange_n(&d->owner,p,__ATOMIC_SEQ_CST);}
'''


def main():
    parser = argparse.ArgumentParser(__doc__)
    for name in ['before', 'after', 'packet-plugin', 'out']:
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv, env=None):
        argv = list(map(str, argv))
        result = subprocess.run(argv, capture_output=True, text=True, env=env)
        commands.append(dict(argv=argv, returncode=result.returncode))
        (args.out / 'commands.json').write_text(json.dumps(commands, indent=2))
        (args.out / (label + '.log')).write_text(result.stdout + result.stderr)
        result.check_returncode()
        return result.stdout

    (args.out / 'source.c').write_text(SOURCE)
    run('source', ['clang-18', '-target', 'bpf', '-mcpu=v3', '-O1', '-g',
                   '-fno-delete-null-pointer-checks', '-emit-llvm', '-c',
                   args.out / 'source.c', '-o', args.out / 'source.bc'])
    run('image', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                  args.out / 'source.bc', '-o', args.out / 'image.o'])
    flags = subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags',
                                    '--libs', 'core', 'irreader', 'bitwriter'], text=True).split()
    run('adapter-build', ['clang++-18', *flags, '-std=c++17',
                         Path(__file__).with_name('test_pointer_exchange_values.cpp'),
                         '-o', args.out / 'adapter'])
    run('adapter', [args.out / 'adapter', args.out / 'source.bc', args.out / 'pointer.bc'])
    run('optimize', ['opt-18', '-passes=default<O2>,verify',
                     args.out / 'pointer.bc', '-o', args.out / 'optimized.bc'])
    env = dict(os.environ, EBPFOS_TYPE_BTF=str((args.out / 'image.o').resolve()))
    accepted = ['init', 'release', 'volatile_init']
    excluded = ['owned', 'frozen', 'domain', 'partial', 'unbounded', 'followed',
                'escaped_old', 'incoming_owned', 'loaded', 'optional']
    results = {}
    for arm, plugin in [('before', args.before), ('after', args.after)]:
        common = ['opt-18', '-load-pass-plugin=' + str(plugin.resolve())]
        run(arm + '-objects', [*common, '-passes=ebpfos-btf-native-object-arguments,verify',
                              args.out / 'optimized.bc', '-o', args.out / (arm + '-objects.bc')], env)
        run(arm + '-types', [*common, '-load-pass-plugin=' + str(args.packet_plugin.resolve()),
                            '-passes=ebpfos-btf-types,ebpfos-scalar-arg-packets,verify',
                            args.out / (arm + '-objects.bc'), '-o', args.out / (arm + '-packed.bc')], env)
        run(arm + '-final', [*common, '-passes=ebpfos-btf-native-object-arguments,verify',
                            args.out / (arm + '-packed.bc'), '-o', args.out / (arm + '.bc')], env)
        text = run(arm + '-ir', ['llvm-dis-18', args.out / (arm + '.bc'), '-o', '-'])
        definitions = {m.group(1): m.group(2) for m in re.finditer(
            r'^define [^\n]*@([^ (]+)\([^\n]*\{\n(.*?)^\}', text, re.M | re.S)}
        # Resolve the parameter variable, rather than a module-wide tag string.
        nodes = {m.group(1): m.group(2) for m in re.finditer(r'^!(\d+) = (.*)$', text, re.M)}
        def tags(name):
            signature = next(l for l in text.splitlines() if l.startswith('define ') and '@' + name + '(' in l)
            scope = re.search(r'!dbg !(\d+)', signature).group(1)
            variables = [v for v in nodes.values() if v.startswith('!DILocalVariable(')
                         and 'scope: !' + scope + ',' in v and 'arg: 1,' in v]
            assert variables, name
            result = set()
            for variable in variables:
                match = re.search(r'annotations: !(\d+)', variable)
                if match:
                    for ref in re.findall(r'!(\d+)', nodes[match.group(1)]):
                        result.update(re.findall(r'!"(arg:[^"]+)"', nodes[ref]))
            return sorted(result)
        results[arm] = {name: tags(name) for name in accepted + excluded}
        for name in accepted:
            body = definitions[name]
            assert 'atomicrmw' in body, name
            if arm == 'after':
                assert 'i64 ' in body and 'ebpfos.pointer.representation.exchange' in body, name
                assert ('release' if name == 'release' else 'seq_cst') in body, name
                assert ('atomicrmw volatile xchg' in body) == (name == 'volatile_init'), name
            assert ('arg:nonnull' in results[arm][name]) == (arm == 'after'), (arm, name, results[arm][name])
        for name in excluded:
            assert 'arg:nonnull' not in results[arm][name], (arm, name, results[arm][name])
        if arm == 'after':
            run('repeat', [*common, '-passes=ebpfos-btf-native-object-arguments,verify',
                           args.out / 'after.bc', '-o', args.out / 'twice.bc'], env)
            run('repeat-diff', ['llvm-diff-18', args.out / 'after.bc', args.out / 'twice.bc'])
    summary = dict(accepted=len(accepted), excluded=len(excluded), profiles=results,
                   old_profile_regression_detected=True, admission_claim=False, execution_claim=False)
    (args.out / 'summary.json').write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
