"""Exercise saved cursor suffixes and sibling access obligations in the linker."""

import argparse

import json

from pathlib import Path

import re

import subprocess

SOURCE = r'''
typedef unsigned long word;
struct cursor { const unsigned char *next, *end; word value; };
struct owned { const unsigned char *next __attribute__((btf_decl_tag("owned"))); word value; };
extern void consume(const unsigned char *);
word advance(struct cursor *p) {const unsigned char *q=p->next;word x=*q;p->next=q+1;p->value=x;return x;}
word skip(struct cursor *p,unsigned n) {const unsigned char *q=p->next;word x=*q;p->next=q+(n&7);p->value=x;return x;}
word choice(struct cursor *p,unsigned n) {const unsigned char *q=p->next;word x=*q;p->next=n?q+1:q+2;p->value=x;return x;}
word origins(struct cursor *p,unsigned n) {const unsigned char *a=*(const unsigned char *volatile *)&p->next;const unsigned char *b=*(const unsigned char *volatile *)&p->end;const unsigned char *q=n?a:b;word x=*q;p->next=q+1;p->value=x;return x;}
word numeric(struct cursor *p) {const unsigned char *q=p->next;p->next=q+1;return q!=0;}
word sibling_write(struct cursor *p) {const unsigned char *q=p->next;word x=*q;p->next=q+1;*(unsigned char *)(q+3)=7;return x;}
word sibling_escape(struct cursor *p) {const unsigned char *q=p->next;word x=*q;p->next=q+1;consume(q);return x;}
word suffix_write(struct cursor *p) {const unsigned char *q=p->next;word x=*q;const unsigned char *r=q+1;p->next=r;*(unsigned char *)r=7;return x;}
word atomic_origin(struct cursor *p) {const unsigned char *q=__atomic_load_n(&p->next,__ATOMIC_RELAXED);word x=*q;p->next=q+1;return x;}
word atomic_store(struct cursor *p) {const unsigned char *q=p->next;word x=*q;__atomic_store_n(&p->next,q+1,__ATOMIC_RELAXED);return x;}
word owned_slot(struct owned *p) {const unsigned char *q=p->next;word x=*q;p->next=q+1;return x;}
word const_slot(const struct cursor *p) {const unsigned char *q=p->next;word x=*q;((struct cursor *)p)->next=q+1;return x;}
word incoming_arm(struct cursor *p,const unsigned char *other,unsigned n) {const unsigned char *q=p->next;word x=*q;p->next=n?q+1:other;return x;}
word fabricated_arm(struct cursor *p,unsigned n) {const unsigned char *q=p->next;word x=*q;p->next=n?q+1:(void *)1;return x;}
word narrow_origin(struct cursor *p) {const unsigned char *q=(void *)(word)(unsigned)(word)p->next;word x=*q;p->next=q+1;return x;}
word partial_slot(struct cursor *p) {const unsigned char *q=p->next;word x=*q;*(unsigned *)&p->next=(unsigned)(word)(q+1);return x;}
'''

commands = []

def run(label, argv):
    argv = list(map(str, argv))
    result = subprocess.run(argv, capture_output=True, text=True)
    (args.out/(label+'.log')).write_text(result.stdout+result.stderr)
    commands.append(dict(label=label, argv=argv, rc=result.returncode))
    (args.out/'commands.json').write_text(json.dumps(commands, indent=2))
    result.check_returncode()
    return result.stdout+result.stderr

positive = {'advance', 'skip', 'choice', 'origins'}

counts = {}


def main():
    global args, argv, arm, count, counts, linker, log, name, names, parser, scope, selected, summary, text
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['before', 'after', 'out']:
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out/'source.c').write_text(SOURCE)
    run('source', ['clang-18', '-target', 'bpf', '-O1', '-g',
        '-fno-delete-null-pointer-checks', '-emit-llvm', '-S',
        args.out/'source.c', '-o', args.out/'source.ll'])
    text = (args.out/'source.ll').read_text()
    names = re.findall(r'^define[^\n]*@(\w+)\(', text, re.M)
    for name in names:
        scope = re.search(r'^define[^\n]*@'+name+r'\([^\n]*!dbg !(\d+)', text, re.M)[1]
        text, count = re.subn(r'(^define[^\n]*@'+name+r'\(ptr)',
            r'\1 "ebpfos.typed.object"', text, flags=re.M)
        assert count == 1, name
        text, count = re.subn(r'(^!\d+ = !DILocalVariable\([^\n]*arg: 1, scope: !'+scope+r',[^\n]*)(\))$',
            r'\1, annotations: !900000\2', text, flags=re.M)
        assert count == 1, name
    text += '\n!900000 = !{!900001,!900002}\n!900001 = !{!"btf_decl_tag",!"arg:trusted"}\n!900002 = !{!"btf_decl_tag",!"arg:nullable"}\n'
    (args.out/'input.ll').write_text(text)
    run('assemble', ['llvm-as-18', args.out/'input.ll', '-o', args.out/'input.bc'])
    (args.out/'members').write_text('\n'.join(names)+'\n')
    for name in names:
        run('extract-'+name, ['llvm-extract-18', '--func='+name,
            args.out/'input.bc', '-o', args.out/(name+'.bc')])
    (args.out/'units.tsv').write_text('function\tunit\n'+''.join(
        name+'\t'+str((args.out/(name+'.bc')).resolve())+'\n' for name in names))
    for arm, linker in [('before', args.before), ('after', args.after)]:
        argv = [linker, '--compiled-units', '--units', args.out/'units.tsv',
            '--members', args.out/'members', '--out', args.out/(arm+'.bc'),
            '--graph', args.out/(arm+'.tsv')]
        for name in names:
            argv += ['--entry', name]
        log = run(arm, argv)
        selected = set(re.findall(r'^scalar_object_writer (\S+) argument=0 ', log, re.M))
        assert selected == {'numeric'} | (positive if arm == 'after' else set()), (arm, selected)
        counts[arm] = len(selected)
    for name in names:
        run('unchanged-'+name, ['llvm-diff-18', args.out/'before.bc', args.out/'after.bc', name])
    summary = dict(controls=len(names), new_profiles=len(positive),
        before_profiles=counts['before'], after_profiles=counts['after'],
        excluded=len(names)-counts['after'], source_bodies_unchanged=len(names))
    (args.out/'summary.json').write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary))
