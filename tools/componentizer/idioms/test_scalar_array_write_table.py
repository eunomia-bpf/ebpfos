#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Source scalar-array spans change only pre-load destination authority."""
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
struct bytes {unsigned char values[16];};
struct shorts {unsigned short values[8];};
struct words {unsigned values[4];};
struct matrix {unsigned char values[4][4];};
struct pointers {void *values[2];};
struct padded {unsigned char first;unsigned second;};
struct records {struct padded values[2];};
struct halves {unsigned first,second;};
union overlay {unsigned char values[16];void *pointer;};
struct packet {unsigned char values[8];word tail;};
void byte_word(struct bytes *p,word x){__builtin_memcpy(p->values,&x,8);}
void byte_middle(struct bytes *p,word x){__builtin_memcpy(p->values+3,&x,8);}
void short_word(struct shorts *p,word x){__builtin_memcpy(p->values+1,&x,8);}
void integer_word(struct words *p,word x){__builtin_memcpy(p->values+1,&x,8);}
void nested_word(struct matrix *p,word x){__builtin_memcpy((unsigned char *)p->values+3,&x,8);}
void pointer_middle(struct pointers *p,word x){__builtin_memcpy((unsigned char *)p->values+4,&x,8);}
void padded_record(struct records *p,word x){__builtin_memcpy(p->values,&x,8);}
void crossed_fields(struct halves *p,word x){__builtin_memcpy(p,&x,8);}
void pointer_overlay(union overlay *p,word x){__builtin_memcpy(p->values,&x,8);}
void crossed_array_tail(struct packet *p,word x){__builtin_memcpy(p->values+4,&x,8);}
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
    expected={'byte_word':{(0,8)},'byte_middle':{(3,8)},'short_word':{(2,8)},
              'integer_word':{(4,8)},'nested_word':{(3,8)},'pointer_middle':set(),
              'padded_record':set(),'crossed_fields':set(),'pointer_overlay':set(),
              'crossed_array_tail':set()}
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
