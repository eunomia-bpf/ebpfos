"""Paired writer evidence for exact pointer words; no execution/read claim."""
from functools import partial
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from tools.common import run_logged

import argparse

import csv

import json

from pathlib import Path

import subprocess

commands=[]

def run(label,argv):
    q=subprocess.run(list(map(str,argv)),capture_output=True)
    commands.append(dict(label=label,argv=list(map(str,argv)),rc=q.returncode))
    (out/(label+'.log')).write_bytes(q.stdout+q.stderr)
    (out/'commands.json').write_text(json.dumps(commands))
    q.check_returncode()
run = partial(run_logged, commands=commands, compress=False, indent=None, log_first=True)

source='''struct node { struct node *next; unsigned count; };
void word_store(struct node *n,struct node *v,struct node *w,unsigned c){n->next=v;}
'''

guard='''%ok=icmp ne ptr %v,null
 br i1 %ok,label %yes,label %done
yes:
'''

both='''%ok=icmp ne ptr %v,null
 %other=icmp ne ptr %w,null
 %both=and i1 %ok,%other
 br i1 %both,label %yes,label %done
yes:
'''

store='store i64 %word,ptr %n\n br label %done\ndone: ret void'

cast='%bits=ptrtoint ptr %v to i64\n'

cases=[
 ('exact',cast+'%word=select i1 true,i64 %bits,i64 %bits\n',guard,True,True),
 ('unchecked',cast+'%word=select i1 true,i64 %bits,i64 %bits\n','',True,False),
 ('selected',cast+'%b=ptrtoint ptr %w to i64\n%choice=icmp ne i32 %c,0\n%word=select i1 %choice,i64 %bits,i64 %b\n',both,True,True),
 ('selected_unchecked',cast+'%b=ptrtoint ptr %w to i64\n%choice=icmp ne i32 %c,0\n%word=select i1 %choice,i64 %bits,i64 %b\n',guard,True,False),
 ('selected_null',cast+'%choice=icmp ne i32 %c,0\n%word=select i1 %choice,i64 %bits,i64 0\n',guard,True,False),
 ('selected_integer',cast+'%choice=icmp ne i32 %c,0\n%word=select i1 %choice,i64 %bits,i64 7\n',guard,False,False),
 ('truncated','%small=ptrtoint ptr %v to i32\n%word=zext i32 %small to i64\n',guard,False,False),
 ('wide','%large=ptrtoint ptr %v to i128\n%word=trunc i128 %large to i64\n',guard,False,False),
 ('added',cast+'%word=add i64 %bits,1\n',guard,False,False),
 ('masked',cast+'%word=and i64 %bits,-2\n',guard,False,False),
 ('tagged',cast+'%word=or i64 %bits,1\n',guard,False,False),
 ('xor_zero',cast+'%word=xor i64 %bits,0\n',guard,False,False),
 ('frozen',cast+'%word=freeze i64 %bits\n',guard,False,False),
 ('frozen_poison','%word=freeze i64 poison\n',guard,False,False),
 ('poison','%word=select i1 true,i64 poison,i64 poison\n',guard,False,False),
 ('undef','%word=select i1 true,i64 undef,i64 undef\n',guard,False,False),
 ('reload','%word=load i64,ptr %v\n',guard,False,False),
 ('integer_origin','%bad=inttoptr i64 7 to ptr\n%word=ptrtoint ptr %bad to i64\n',guard,False,False),
 ('other_space','%foreign=addrspacecast ptr %v to ptr addrspace(1)\n%word=ptrtoint ptr addrspace(1) %foreign to i64\n',guard,False,False),
 ('phi',cast+'br label %loop\nloop:\n%word=phi i64 [%bits,%yes],[%word,%loop]\n%again=icmp ne i32 %c,0\nbr i1 %again,label %loop,label %write\nwrite:\n',guard,True,True),
 ('separate_cycle',cast+'''br label %join
dead:
 %cycle=phi i64 [%cycle,%dead]
 br i1 true,label %dead,label %join
join:
 %word=phi i64 [%bits,%yes],[%cycle,%dead]
''',guard,False,False),
]

rows=[]


def main():
    global a, args, before, check, expected, f, facts, ir, name, nonnull, old, operation, origin, out, p, pointer, text, w
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tool',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    out=a.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    (out/'reference.c').write_text(source)
    run(['clang-18', '-target', 'bpf', '-O1', '-g', '-c', out / 'reference.c', '-o', out / 'reference.o'], out / ('btf' + '.log'), record=out / 'commands.json', label='btf')
    for name,operation,check,origin,nonnull in cases:
        text='target datalayout="e-m:e-p:64:64-p1:64:64-i64:64-n8:16:32:64-S128"\n'
        text+='define void @word_store(ptr %n,ptr %v,ptr %w,i32 %c) {\nentry:\n'+check+operation+store+'\n}\n'
        ir=out/(name+'.ll');ir.write_text(text)
        run(['opt-18', '-passes=verify', '-disable-output', ir], out / (name + '-verify' + '.log'), record=out / 'commands.json', label=name + '-verify')
        before=ir.read_bytes()
        args=[a.tool.resolve(),'--input',ir,'--btf',out/'reference.o','--table',out/(name+'.scalar'),
              '--report',out/(name+'.sites'),'--load-table',out/(name+'.load'),
              '--pointer-table',out/(name+'.pointers'),'--nullability',out/(name+'.nulls')]
        run(args, out / (name + '.log'), record=out / 'commands.json', label=name)
        facts=list(csv.DictReader((out/(name+'.nulls')).open(),delimiter='\t'))
        assert len(facts)==1,(name,facts)
        f=facts[0];expected=nonnull
        assert f['nonnull_candidates']==str(int(expected)),(name,f)
        assert f['integer_addresses']==str(int(not origin)),(name,f)
        assert f['writes']=='1' and f['initializers']=='0' and f['nulls']=='0',(name,f)
        # A complete source-value candidate cannot close the phase/L1 proof.
        assert f['effective_nullable']=='1',f
        pointer=list(csv.DictReader((out/(name+'.pointers')).open(),delimiter='\t'))
        assert len(pointer)==1 and pointer[0]['function']=='word_store',pointer
        old=(out/(name+'.nulls')).read_bytes();run(args, out / (name + '-repeat' + '.log'), record=out / 'commands.json', label=name + '-repeat')
        assert (out/(name+'.nulls')).read_bytes()==old
        assert ir.read_bytes()==before
        rows.append(dict(case=name,exact_source_word=int(origin),nonnull_candidates=f['nonnull_candidates'],
            integer_addresses=f['integer_addresses'],obligation=pointer[0]['value_obligation'],
            effective_nullable=f['effective_nullable'],passed=1))
    with(out/'checks.csv').open('w',newline='')as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
    print(f'SOURCE_POINTER_WORD_CONTROLS {len(rows)} errors=0 source_unchanged=1 read_promotions=0')
