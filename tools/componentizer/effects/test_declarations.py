#!/usr/bin/env python3
"""Actual C extern types, alias conflicts and metadata-only source replay."""
import argparse
import csv
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from tools.componentizer.effects.contract import compare
from tools.componentizer.effects.declarations import compare_code

SOURCE='''struct node {unsigned long first,second;};
extern unsigned counter;
extern struct node shared;
extern struct node *head;
int entry(struct node *p,unsigned long n){p->first=counter+shared.first+head->second+n;return 1;}
'''


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('reader','before-reader','host','tools','out'):
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args();out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    reports={};old_reports={};inputs={};rows=[];commands=[]
    env={k:v for k,v in os.environ.items() if k not in ('EBPFOS_NATIVE_SET','EBPFOS_SOURCE_ROOTS')}
    def run(label,argv):
        argv=list(map(str,argv));p=subprocess.run(argv,capture_output=True,text=True,env=env)
        commands.append(dict(label=label,argv=argv,rc=p.returncode,stdout=p.stdout,stderr=p.stderr))
        (out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
        p.check_returncode();return p.stdout
    tagged=SOURCE.replace('extern unsigned counter;','extern unsigned counter __attribute__((btf_decl_tag("original")));')
    alias=SOURCE.replace('extern unsigned counter;','extern unsigned source_name __asm__("counter");').replace('p->first=counter+', 'p->first=source_name+')
    cases=[
        ('original','original',SOURCE,True,True),
        ('source-location','original','\n/* moved */\n'+SOURCE,True,True),
        ('return-only','original',SOURCE.replace('return 1','return 7'),True,True),
        ('assembler-name','original',alias,True,True),
        ('different-field','original',SOURCE.replace('p->first=', 'p->second='),False,True),
        ('global-field','original',SOURCE.replace('shared.first', 'shared.second'),False,True),
        ('global-type','original',SOURCE.replace('extern unsigned counter;', 'extern unsigned long counter;'),False,True),
        ('pointee-layout','original',SOURCE.replace('first,second', 'first,other').replace('head->second', 'head->other'),False,True),
        ('global-tag-added','original',tagged,False,True),
        ('tagged','tagged',tagged,True,True),
        ('global-tag-removed','tagged',SOURCE,False,True),
        ('global-tag-changed','tagged',tagged.replace('"original"','"changed"'),False,True),
        ('unsupported-annotation','original',SOURCE.replace('extern unsigned counter;', 'extern unsigned counter __attribute__((annotate("unsupported")));'),False,False),
        ('same-type-alias','original',SOURCE.replace('extern unsigned counter;', 'extern unsigned counter;extern unsigned second_name __asm__("counter");'),False,False),
        ('conflicting-alias','original',SOURCE.replace('extern struct node *head;', 'extern struct node *head;struct other {unsigned long first,second;};extern struct other *second_head __asm__("head");'),False,False),
        ('incomplete-array','incomplete-array',SOURCE.replace('extern unsigned counter;', 'extern unsigned counter[];').replace('counter+', 'counter[n]+'),False,False),
    ]
    for name,family,code,allowed,complete in cases:
        work=out/name;work.mkdir(exist_ok=True);source=work/'source.c';source.write_text(code)
        for side,plugins in [('plain',[]),('declared',['-Xclang','-load','-Xclang',str(args.tools/'source-declarations.so'),'-Xclang','-add-plugin','-Xclang','ebpfos-source-declarations'])]:
            run(name+'-'+side+'-compile',['clang-18','-O1','-g','-fno-discard-value-names','-Xclang','-disable-llvm-passes',*plugins,'-emit-llvm','-c',source,'-o',work/(side+'-raw.bc')])
            passes='ebpfos-native-source,' if side=='declared' else ''
            run(name+'-'+side+'-promote',['opt-18',*(['-load-pass-plugin='+str(args.tools/'source-boundaries.so')]if side=='declared'else[]),'-passes='+passes+'sroa,mem2reg,simplifycfg',work/(side+'-raw.bc'),'-o',work/(side+'.bc')])
        proof=compare_code(work/'plain.bc',work/'declared.bc',work/'code-audit',args.reader.resolve())
        assert proof['functions']==['entry']
        for side,reader in [('before',args.before_reader),('after',args.reader)]:
            run(name+'-'+side,[reader,'--input',work/'declared.bc','--function','entry','--shared-state','--output',work/(side+'.json')])
        effect=json.loads((work/'after.json').read_text());old=json.loads((work/'before.json').read_text())
        reports.setdefault(family,effect);old_reports.setdefault(family,old);inputs[name]=work/'declared.bc'
        result=compare(reports[family],effect);prior=compare(old_reports[family],old)
        host=json.loads(subprocess.check_output([args.host],input=json.dumps(dict(old=reports[family],new=effect)),text=True))
        assert result['allowed']==host['allowed']==allowed,(name,result,host)
        assert effect['complete']==compare(effect,effect)['allowed']==complete,(name,effect['unresolved'])
        if name.startswith('global-tag-'):assert prior['allowed'],(name,prior)
        rows.append(dict(case=name,complete=int(complete),allowed=int(allowed),self_allowed=int(complete),before_allowed=int(prior['allowed']),reason=result['reason'],kvm_runs=0))
    # Data or body changes cannot be passed off as recovered debug metadata.
    for name,changed in [('body-mismatch','different-field'),('data-mismatch','tagged')]:
        if name=='data-mismatch':
            before=out/'data-old.c';after=out/'data-new.c'
            before.write_text('unsigned counter=3;unsigned entry(void){return counter;}');after.write_text(before.read_text().replace('=3','=4'))
            for side,source in [('old',before),('new',after)]:run(side+'-data-compile',['clang-18','-g','-emit-llvm','-c',source,'-o',out/('data-'+side+'.bc')])
            a,b=out/'data-old.bc',out/'data-new.bc'
        else:a,b=inputs['original'],inputs[changed]
        try:compare_code(a,b,out/name,args.reader.resolve())
        except (AssertionError,RuntimeError):pass
        else:raise AssertionError('accepted an executable change as debug metadata: '+name)
        rows.append(dict(case=name,complete=0,allowed=0,self_allowed=0,before_allowed='',reason='executable_change_refused',kvm_runs=0))
    with (out/'controls.csv').open('w') as stream:
        writer=csv.DictWriter(stream,fieldnames=rows[0],lineterminator='\n');writer.writeheader();writer.writerows(rows)
    print(json.dumps(dict(controls=len(rows),kvm_runs=0)))


if __name__=='__main__':main()
