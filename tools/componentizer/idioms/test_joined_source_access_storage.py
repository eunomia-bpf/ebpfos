#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""All source address alternatives must retain exact store authority."""
import argparse,csv,gzip,hashlib,json,subprocess
from pathlib import Path


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('before','after','out'):parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args();out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    commands=[]
    def run(label,argv):
        argv=list(map(str,argv));p=subprocess.run(argv,capture_output=True)
        commands.append(dict(label=label,argv=argv,rc=p.returncode))
        (out/(label+'.log.gz')).write_bytes(gzip.compress(p.stdout+p.stderr))
        (out/'commands.json').write_text(json.dumps(commands,indent=2));p.check_returncode()
    source='''struct record {unsigned long head;struct record *next;unsigned long tail;};
struct record keep;const struct record fixed;
unsigned long reference(struct record *p){return p->head;}
'''
    (out/'reference.c').write_text(source)
    run('source',['clang-18','-O1','-g','-emit-llvm','-S',out/'reference.c','-o',out/'reference.ll'])
    run('btf',['clang-18','-target','bpf','-O1','-g','-c',out/'reference.c','-o',out/'reference.o'])
    text=(out/'reference.ll').read_text()
    a='%a = getelementptr %struct.record, ptr %p, i64 0, i32 0\n'
    b='%b = getelementptr %struct.record, ptr %q, i64 0, i32 2\n'
    cases={
        'selected':(a+b+'%d = select i1 %c, ptr %a, ptr %b\n', {(0,8),(16,8)}),
        'phi':(a+b+'br i1 %c, label %left, label %right\nleft:\nbr label %join\nright:\nbr label %join\njoin:\n%d = phi ptr [%a,%left],[%b,%right]\n', {(0,8),(16,8)}),
        'same_field':(a+a.replace('%a','%b').replace('%p','%q')+'%d = select i1 %c, ptr %a, ptr %b\n', {(0,8)}),
        'after_join':(a+'%b = getelementptr %struct.record, ptr %q, i64 0, i32 1\n%j = select i1 %c, ptr %a, ptr %b\n%d = getelementptr i8, ptr %j, i64 8\n', {(8,8),(16,8)}),
        'unknown_arm':(a+'%d = select i1 %c, ptr %a, ptr %q\n', set()),
        'null_arm':(a+'%d = select i1 %c, ptr %a, ptr null\n', set()),
        'poison_arm':(a+'%d = select i1 %c, ptr %a, ptr poison\n', set()),
        'global_arm':(a+'%b = getelementptr %struct.record, ptr @fixed, i64 0, i32 2\n%d = select i1 %c, ptr %a, ptr %b\n', set()),
        'outside_arm':(a+'%b = getelementptr %struct.record, ptr %q, i64 1, i32 2\n%d = select i1 %c, ptr %a, ptr %b\n', set()),
        'crossing':(a+b+'%j = select i1 %c, ptr %a, ptr %b\n%d = getelementptr i8, ptr %j, i64 4\n', set()),
        'negative':(a+'%b = getelementptr %struct.record, ptr %q, i64 -1, i32 2\n%d = select i1 %c, ptr %a, ptr %b\n', set()),
        'cycle':('br label %loop\nloop:\n%j = phi ptr [%p,%entry],[%d,%loop]\n%d = getelementptr %struct.record, ptr %j, i64 0, i32 2\nstore i64 %n, ptr %d\nbr i1 %c, label %exit, label %loop\nexit:\n', {(16,8)}),
        'overflow':('%a = getelementptr i8, ptr %p, i64 9223372036854775807\n%b = getelementptr %struct.record, ptr %a, i64 0, i32 2\n%d = getelementptr i8, ptr %b, i64 9223372036854775801\n', set()),
    }
    functions=[]
    for name,(body,expected)in cases.items():
        functions.append('define void @'+name+'(ptr %p,ptr %q,i1 %c,i64 %n) {\nentry:\n'+body+(''if name=='cycle'else'store i64 %n,ptr %d\n')+'ret void\n}\n')
    (out/'joined.ll').write_text(text+'\n'+'\n'.join(functions))
    run('assemble',['llvm-as-18',out/'joined.ll','-o',out/'joined.bc'])
    digest=hashlib.sha256((out/'joined.bc').read_bytes()).hexdigest();tables={}
    for arm,tool in [('before',args.before),('after',args.after)]:
        cmd=[tool.resolve(),'--input',out/'joined.bc','--btf',out/'reference.o']
        for flag,suffix in [('table','scalar'),('report','sites'),('load-table','load'),('pointer-table','pointers'),('nullability','facts')]:cmd+=['--'+flag,out/(arm+'.'+suffix)]
        run(arm,cmd);tables[arm]=list(csv.DictReader((out/(arm+'.load')).open(),delimiter='\t'))
    summary=[]
    for name,(_,expected)in cases.items():
        actual={ (int(r['offset']),int(r['size'])) for r in tables['after']if r['function']==name }
        before={ (int(r['offset']),int(r['size'])) for r in tables['before']if r['function']==name }
        assert actual==expected,(name,actual,expected)
        # The direct aggregate GEP in the cycle already declared this span.
        # Retain it without treating the cycle as a writer or read proof.
        assert before==({(16,8)}if name=='cycle'else set()),(name,before)
        summary.append(dict(case=name,before=len(before),after=len(actual)))
    for suffix in ['scalar','sites','pointers','facts','facts.hints.tsv','facts.hints.tsv.writers.tsv','facts.hints.tsv.writers.tsv.fields.tsv','facts.hints.tsv.writers.tsv.unknown.tsv']:
        assert (out/('before.'+suffix)).read_bytes()==(out/('after.'+suffix)).read_bytes(),suffix
    assert hashlib.sha256((out/'joined.bc').read_bytes()).hexdigest()==digest
    (out/'summary.json').write_text(json.dumps(summary,indent=2));print('JOINED_SOURCE_ACCESS_CONTROLS',len(cases),'unchanged source and eight fact tables')

if __name__=='__main__':main()
