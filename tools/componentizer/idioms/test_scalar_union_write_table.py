#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Common scalar union spans change only pre-load destination authority."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import subprocess


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('before','after','out'):
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args();out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    source='''typedef unsigned long word;
struct pointer_tail {word head;void *tail;};
struct integers {word head,tail;};
struct pointer_head {void *head;word tail;};
struct padded {unsigned char head;unsigned tail;};
union common {struct pointer_tail one;struct integers two;};
union common_tail {struct pointer_head one;struct integers two;};
union short_arm {struct pointer_tail one;unsigned two;};
union padded_arm {struct pointer_tail one;struct padded two;};
struct nested {word prefix;union common value;};
struct common_object {union common value;};
struct tail_object {union common_tail value;};
struct short_object {union short_arm value;};
struct padded_object {union padded_arm value;};
void common_word(struct common_object *p,word x){p->value.one.head=x;}
void common_byte(struct common_object *p,unsigned char x){((unsigned char *)&p->value.one.head)[1]=x;}
void nested_word(struct nested *p,word x){p->value.one.head=x;}
void atomic_word(struct common_object *p,word x){__atomic_fetch_add(&p->value.one.head,x,__ATOMIC_RELAXED);}
void tail_word(struct tail_object *p,word x){p->value.one.tail=x;}
void pointer_overlap(struct common_object *p,word x){p->value.two.tail=x;}
void crossed_pointer(struct common_object *p,word x){__builtin_memcpy((char *)p+4,&x,8);}
void short_overlap(struct short_object *p,word x){p->value.one.head=x;}
void padded_overlap(struct padded_object *p,word x){p->value.one.head=x;}
void outside_union(struct common_object *p,word x){__builtin_memcpy((char *)p+12,&x,8);}
'''
    commands=[]
    def run(label,argv):
        argv=list(map(str,argv));p=subprocess.run(argv,capture_output=True)
        commands.append(dict(argv=argv,rc=p.returncode));(out/'commands.json').write_text(json.dumps(commands,indent=2))
        (out/(label+'.log')).write_bytes(p.stdout+p.stderr);p.check_returncode()
    (out/'source.c').write_text(source)
    (out/'reference.c').write_text(re.sub(r'(void \w+\([^)]*\))\{[^}]*\}',r'\1{}',source))
    run('source',['clang-18','-O1','-g','-emit-llvm','-c',out/'source.c','-o',out/'source.bc'])
    run('reference',['clang-18','-target','bpf','-O1','-g','-c',out/'reference.c','-o',out/'reference.o'])
    original=hashlib.sha256((out/'source.bc').read_bytes()).hexdigest()
    expected={'common_word':{(0,8)},'common_byte':{(1,1)},'nested_word':{(8,8)},
              'atomic_word':{(0,8)},'tail_word':{(8,8)},'pointer_overlap':set(),
              'crossed_pointer':set(),'short_overlap':set(),'padded_overlap':set(),
              'outside_union':set()}
    rows={}
    for arm,tool in [('before',args.before),('after',args.after),('repeat',args.after)]:
        argv=[tool.resolve(),'--input',out/'source.bc','--btf',out/'reference.o']
        for flag,suffix in [('table','scalar'),('load-table','fields'),('report','sites'),
                            ('pointer-table','pointers'),('nullability','nulls')]:
            argv+=['--'+flag,out/(arm+'.'+suffix)]
        run(arm,argv);rows[arm]=list(csv.DictReader((out/(arm+'.fields')).open(),delimiter='\t'))
        for name,spans in expected.items():
            actual={(int(x['offset']),int(x['size']))for x in rows[arm]if x['function']==name}
            assert actual==(set()if arm=='before'else spans),(arm,name,actual,spans)
    for suffix in ('scalar','pointers','nulls'):
        assert (out/('before.'+suffix)).read_bytes()==(out/('after.'+suffix)).read_bytes(),suffix
    assert (out/'after.fields').read_bytes()==(out/'repeat.fields').read_bytes()
    assert hashlib.sha256((out/'source.bc').read_bytes()).hexdigest()==original
    result=dict(functions=10,new_destination_spans=5,negative_functions=5,
                scalar_pointer_nullability_unchanged=True,source_unchanged=True,idempotent=True)
    (out/'summary.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))


if __name__=='__main__':
    main()
