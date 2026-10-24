#!/usr/bin/env python3
"""Compare union byte effects without inferring an active member or ranges."""
import argparse
import copy
import csv
import gzip
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from tools.componentizer.effects.contract import compare
from tools.componentizer.effects.report import without_range_proofs

SOURCE='''struct node {unsigned refs;};
union payload {unsigned long word,alias;struct node *pointer;};
struct state {union payload value;unsigned long plain;};
int entry(struct state *s,unsigned long x){s->value.word=x&7;s->plain=x&7;return 1;}
'''
FILL=SOURCE.replace('s->value.word=x&7;s->plain=x&7;', '__builtin_memset(&s->value,0,sizeof(s->value));')
COPY=FILL.replace('unsigned long x)', 'struct state *source)').replace('__builtin_memset(&s->value,0,sizeof(s->value))','__builtin_memcpy(&s->value,&source->value,sizeof(s->value))')
BITS=FILL.replace('unsigned long word,alias;', 'unsigned long word,alias;struct {unsigned low:3;unsigned high:29;} bits;')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ['reader','before-reader','host','out']:p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    commands,rows,reports=[],[],{}
    def run(label,argv,data=None):
        argv=list(map(str,argv));r=subprocess.run(argv,input=data,capture_output=True,text=True)
        commands.append(dict(label=label,argv=argv,rc=r.returncode,stdout=r.stdout,stderr=r.stderr))
        (out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()));r.check_returncode();return r.stdout
    cases=[
        ('original','original',SOURCE,True,True),
        ('return-only','original',SOURCE.replace('return 1','return 7'),True,True),
        ('source-location','original','\n/* moved */\n'+SOURCE,True,True),
        ('same-byte-alias','original',SOURCE.replace('s->value.word=', 's->value.alias='),True,True),
        ('narrow-union','original',SOURCE.replace('s->value.word=x&7','s->value.word=x&3'),False,True),
        ('wide-union','original',SOURCE.replace('s->value.word=x&7','s->value.word=x&15'),False,True),
        ('narrow-plain','original',SOURCE.replace('s->plain=x&7','s->plain=x&3'),True,True),
        ('other-input','original',SOURCE.replace('s->value.word=x&7','s->value.word=(x+1)&7'),False,True),
        ('unused-member-name','original',SOURCE.replace('word,alias','word,renamed'),False,True),
        ('unused-pointer-type','original',SOURCE.replace('struct node *pointer','struct state *pointer'),False,True),
        ('larger-union','original',SOURCE.replace('unsigned long word,alias;', 'unsigned long word,alias;char bytes[16];'),False,True),
        ('volatile','original',SOURCE.replace('s->value.word=x&7','*(volatile unsigned long *)&s->value.word=x&7'),False,True),
        ('atomic','atomic',SOURCE.replace('s->value.word=x&7','__atomic_fetch_add(&s->value.word,x&7,0)'),True,True),
        ('atomic-value','atomic',SOURCE.replace('s->value.word=x&7','__atomic_fetch_add(&s->value.word,x&3,0)'),False,True),
        ('fill','fill',FILL,True,True),
        ('fill-return','fill',FILL.replace('return 1','return 7'),True,True),
        ('fill-value','fill',FILL.replace('&s->value,0,','&s->value,1,'),False,True),
        ('fill-size','fill',FILL.replace('sizeof(s->value)','4'),False,True),
        ('fill-offset','fill',FILL.replace('&s->value,0,sizeof(s->value)','(char *)&s->value+1,0,7'),False,True),
        ('outside-object','fill',FILL.replace('sizeof(s->value)','sizeof(*s)+8'),False,False),
        ('negative-offset','fill',FILL.replace('&s->value,0,sizeof(s->value)','(char *)s-8,0,8'),False,False),
        ('copy','copy',COPY,True,True),
        ('copy-return','copy',COPY.replace('return 1','return 7'),True,True),
        ('copy-source','copy',COPY.replace('&source->value','&s->value'),False,True),
        ('copy-operation','copy',COPY.replace('__builtin_memcpy','__builtin_memmove'),False,True),
        ('member-tag','member-tag',FILL.replace('word,alias;', 'word __attribute__((btf_decl_tag("original"))),alias;'),True,True),
        ('member-tag-changed','member-tag',FILL.replace('word,alias;', 'word __attribute__((btf_decl_tag("changed"))),alias;'),False,True),
        ('member-tag-added','fill',FILL.replace('word,alias;', 'word __attribute__((btf_decl_tag("original"))),alias;'),False,True),
        ('bitfields','bitfields',BITS,True,True),
        ('bitfields-layout','bitfields',BITS.replace('low:3;unsigned high:29','low:5;unsigned high:27'),False,True),
        ('array','array',FILL.replace('struct state *s,','struct state *array,').replace('{__builtin_memset','{struct state *s=&array[x&3];__builtin_memset'),True,True),
    ]
    for name,family,code,allowed,complete in cases:
        w=out/name;w.mkdir(exist_ok=True);source=w/'source.c';source.write_text(code)
        run(name+'-compile',['clang-18','-O1','-g','-fno-discard-value-names','-Xclang','-disable-llvm-passes','-emit-llvm','-c',source,'-o',w/'frontend.bc'])
        run(name+'-promote',['opt-18','-passes=sroa,mem2reg,simplifycfg',w/'frontend.bc','-o',w/'source.bc'])
        for phase,reader in [('before',a.before_reader),('after',a.reader)]:
            run(name+'-'+phase,[reader.resolve(),'--input',w/'source.bc','--function','entry','--shared-state','--output',w/(phase+'.json')])
        old=json.loads((w/'before.json').read_text());effect=json.loads((w/'after.json').read_text())
        assert without_range_proofs(old['definitions'])==without_range_proofs(effect['definitions']),(name,'changed source operations')
        run(name+'-diagnostic',[a.reader.resolve(),'--input',w/'source.bc','--function','entry','--shared-state','--output',w/'observed.json','--union-diagnostics',w/'union.json'])
        assert effect==json.loads((w/'observed.json').read_text()),(name,'diagnostics changed effects')
        reports.setdefault(family,effect);result=compare(reports[family],effect)
        host=json.loads(run(name+'-host',[a.host.resolve()],json.dumps(dict(old=reports[family],new=effect))))
        own=compare(effect,effect);self_host=json.loads(run(name+'-self-host',[a.host.resolve()],json.dumps(dict(old=effect,new=effect))))
        assert effect['complete']==own['allowed']==self_host['allowed']==complete,(name,effect['unresolved'])
        assert result['allowed']==host['allowed']==allowed,(name,result,host)
        rows.append(dict(case=name,before_complete=int(old['complete']),complete=int(complete),allowed=int(allowed),self_allowed=int(complete),reason=result['reason'],kvm_runs=0))
    # Even an independently supplied numeric proof/extension cannot relax a
    # write that also changes overlapping pointer or reference representations.
    for name,target in [('forged-range-proof','narrow-union'),('union-range-extension','wide-union')]:
        old,new=[copy.deepcopy(reports['original']),copy.deepcopy(reports.get(target,json.loads((out/target/'after.json').read_text())))]
        extension=None
        for effect in [old,new]:
            for block in effect['definitions']['$entry']['blocks']:
                for event in block['events']:
                    if event.get('kind')=='write':event['range_independent']=True
        if target=='wide-union':extension=dict(format=1,write_ranges=[dict(path='/definitions/$entry/blocks/0/events/0',bits=64,minimum='0',maximum='15')])
        result=compare(old,new,extension);host=json.loads(run(name+'-host',[a.host.resolve()],json.dumps(dict(old=old,new=new,extensions=extension))))
        assert not result['allowed']and not host['allowed'],(name,result,host)
        rows.append(dict(case=name,before_complete='',complete=1,allowed=0,self_allowed=1,reason=result['reason'],kvm_runs=0))
    with (out/'controls.csv').open('w')as f:
        writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n');writer.writeheader();writer.writerows(rows)
    print(json.dumps(dict(controls=len(rows),kvm_runs=0)))


if __name__=='__main__':main()
