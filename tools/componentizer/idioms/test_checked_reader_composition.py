#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Checked reader calls retain full-word origins and mandatory source inputs."""
import argparse
import json
from pathlib import Path
import re
import subprocess

READS = r'''
typedef unsigned long word;
struct node {const struct node *next;word value;};
#define U __attribute__((btf_decl_tag("arg:untrusted")))
#define N __attribute__((noinline))
N word read_word(const void *p U){return *(const word *)p;}
N word read_narrow(const void *p U){return *(const unsigned *)p;}
N word read_atomic(const void *p U){return __atomic_load_n((const word *)p,__ATOMIC_RELAXED);}
N word read_write(void *p U){return __atomic_exchange_n((word*)p,1,__ATOMIC_RELAXED);}
extern word unknown(const void*);
word observed(const struct node **p){const struct node*q=*p;return read_word(&q->value);}
word escape(const struct node **p){const struct node*q=*p;return unknown(q);}
word sibling_write(const struct node **p){const struct node*q=*p;word v=read_word(q);((struct node*)q)->value=1;return v;}
word atomic_consumer(const struct node **p){const struct node*q=*p;return read_atomic(q);}
word origin(const void *p){const struct node*q=(void*)read_word(p);return read_word(&q->value);}
word narrow_origin(const void *p){const struct node*q=(void*)read_narrow(p);return read_word(&q->value);}
word atomic_origin(const void *p){const struct node*q=(void*)read_atomic(p);return read_word(&q->value);}
word write_origin(void *p){const struct node*q=(void*)read_write(p);return read_word(&q->value);}
word ordinary_integer(word p){const struct node*q=(void*)p;return read_word(&q->value);}
'''

REQUIREMENTS = r'''
typedef unsigned long word;
struct source_minimum {word value,other;};
word required(struct source_minimum *p,word x){p->value=x;return x;}
word read(struct source_minimum *p){return p->value;}
word rmw(struct source_minimum *p,word x){return __atomic_fetch_add(&p->value,x,__ATOMIC_RELAXED);}
word optional(struct source_minimum *p,word x){if(p)p->value=x;return x;}
word conditional(struct source_minimum *p,word x){if(x)p->value=x;return x;}
word explicit_role(struct source_minimum *p __attribute__((btf_decl_tag("arg:trusted"))),word x){p->value=x;return x;}
word empty(struct source_minimum *p){__builtin_memset(p,0,0);return 0;}
word packet(struct source_minimum *p,word a,word b,word c,word d,word e){p->value=a+b+c+d+e;return p->value;}
'''

parser = argparse.ArgumentParser(description=__doc__)
for name in ['before-root', 'after-root', 'before-types', 'after-types', 'packets', 'btf', 'out']:
    parser.add_argument('--'+name, type=Path, required=True)
args = parser.parse_args()
args.out.mkdir(parents=True, exist_ok=True)
commands = []

def run(label, argv):
    argv = list(map(str, argv))
    result = subprocess.run(argv, capture_output=True, text=True)
    (args.out/(label+'.log')).write_text(result.stdout+result.stderr)
    commands.append(dict(label=label, argv=argv, rc=result.returncode))
    (args.out/'commands.json').write_text(json.dumps(commands, indent=2))
    result.check_returncode()
    return result.stdout

for name, text in [('reads', READS), ('requirements', REQUIREMENTS)]:
    (args.out/(name+'.c')).write_text(text)
    run(name+'-source', ['clang-18', '-target', 'bpf', '-O1', '-g',
        '-fno-delete-null-pointer-checks', '-emit-llvm', '-c',
        args.out/(name+'.c'), '-o', args.out/(name+'.bc')])
flags = subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags', '--libs', 'all'], text=True).split()
for arm, root, plugin in [('before', args.before_root, args.before_types), ('after', args.after_root, args.after_types)]:
    executable = args.out/(arm+'-control')
    run(arm+'-build', ['clang++-18', '-O1', *flags, '-std=c++17',
        '-DREAD_HEADER="'+str(root/'tools/componentizer/idioms/checked_pointer_reads.h')+'"',
        '-DREQUIREMENT_HEADER="'+str(root/'tools/componentizer/idioms/image_nonnull_arguments.h')+'"',
        Path(__file__).with_suffix('.cpp'), '-o', executable])
    output = run(arm+'-reads', [executable, args.out/'reads.bc'])
    values = {name:list(map(int, counts)) for name, *counts in (line.split('\t') for line in output.splitlines())}
    expected = {name:[0, 0, 0] for name in ['observed', 'escape', 'sibling_write', 'atomic_consumer', 'origin', 'narrow_origin', 'atomic_origin', 'write_origin', 'ordinary_integer']}
    if arm == 'after':
        expected['observed'] = [1, 0, 0]
        expected['origin'] = [0, 1, 1]
    assert values == expected, (arm, values)
    run(arm+'-requirements', ['env', 'EBPFOS_TYPE_BTF='+str(args.btf), 'opt-18',
        '-load-pass-plugin='+str(plugin), '-passes=ebpfos-btf-native-object-arguments,verify',
        args.out/'requirements.bc', '-o', args.out/(arm+'-requirements.bc')])
    output = run(arm+'-requirement-proofs', [executable, args.out/(arm+'-requirements.bc'), 'requirements'])
    values = {name:list(map(int, counts)) for name, *counts in (line.split('\t') for line in output.splitlines())}
    retained = {name for name, counts in values.items() if counts[0]}
    assert retained == ({'required', 'read', 'rmw', 'packet'} if arm == 'after' else set()), (arm, values)
    run(arm+'-pack', ['opt-18', '-load-pass-plugin='+str(args.packets),
        '-passes=ebpfos-scalar-arg-packets,verify', args.out/(arm+'-requirements.bc'),
        '-o', args.out/(arm+'-packed.bc')])
    output = run(arm+'-packed-proofs', [executable, args.out/(arm+'-packed.bc'), 'requirements'])
    values = {name:list(map(int, counts)) for name, *counts in (line.split('\t') for line in output.splitlines())}
    assert values['packet'] == [int(arm == 'after'), 0], (arm, values)
    for name in ['required', 'read', 'rmw', 'optional', 'conditional', 'explicit_role', 'empty', 'packet']:
        run(arm+'-unchanged-'+name, ['llvm-diff-18', args.out/'requirements.bc', args.out/(arm+'-requirements.bc'), name])
summary = dict(controls=17, reader_graph_cases=9, requirement_cases=8,
    new_reader_graphs=2, retained_requirements=4, original_bodies_unchanged=8,
    mandatory_requirement_survives_packet_guard=True)
(args.out/'summary.json').write_text(json.dumps(summary, indent=2))
print(json.dumps(summary))
