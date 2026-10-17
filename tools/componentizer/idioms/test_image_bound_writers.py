#!/usr/bin/env python3
"""Call/return bounds reach actual field writers without changing authority."""
import argparse,csv,gzip,json,subprocess
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('tool','baseline','out'):p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args();b=a.out.resolve();b.mkdir(parents=True,exist_ok=True);commands=[];summary=[]
    def run(label,args):
        q=subprocess.run(list(map(str,args)),capture_output=True)
        (b/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr))
        commands.append(dict(label=label,argv=list(map(str,args)),rc=q.returncode))
        (b/'commands.json').write_text(json.dumps(commands));q.check_returncode()
    ref=b/'reference.c';ref.write_text('struct cell{unsigned long n;};void set(struct cell*p,unsigned long x){p->n=x;}')
    run('reference',['clang-18','-target','bpf','-O1','-g','-c',ref,'-o',b/'reference.o'])
    writer='define void @set(ptr %p,i64 %x){store i64 %x,ptr %p ret void}\n'
    cases={
        'constant':(writer+'define void @start(ptr %p){call void @set(ptr %p,i64 7) ret void}',7),
        'guard':(writer+'define void @start(ptr %p,i64 %x){%c=icmp ult i64 %x,8 br i1 %c,label %yes,label %end\nyes:call void @set(ptr %p,i64 %x) br label %end\nend:ret void}',7),
        'bad-caller':(writer+'define void @start(ptr %p,i64 %x){call void @set(ptr %p,i64 7) call void @set(ptr %p,i64 %x) ret void}',None),
        'escape':('@address=global ptr @set\n'+writer+'define void @start(ptr %p){call void @set(ptr %p,i64 7) ret void}',None),
        'result':'',
        'poison-return':'',
    }
    cases['result']=('define i64 @value(){ret i64 9}\ndefine void @set(ptr %p,i64 %unused){%v=call i64 @value() store i64 %v,ptr %p ret void}',9)
    cases['poison-return']=('define i64 @value(){ret i64 poison}\ndefine void @set(ptr %p,i64 %unused){%v=call i64 @value() store i64 %v,ptr %p ret void}',None)
    for name,(body,expected)in cases.items():
        source=b/(name+'.ll');source.write_text('target datalayout="e-m:e-p:64:64-i64:64-n32:64-S128"\n'+body+'\n')
        for arm,tool in [('before',a.baseline),('after',a.tool)]:
            prefix=b/(name+'-'+arm)
            run(name+'-'+arm,[tool.resolve(),'--input',source,'--btf',b/'reference.o','--table',str(prefix)+'.scalar','--report',str(prefix)+'.sites','--load-table',str(prefix)+'.load','--pointer-table',str(prefix)+'.pointer','--nullability',str(prefix)+'.null','--complete-image'])
        for suffix in ('scalar','sites','load','pointer','null'):
            assert (b/(name+'-before.'+suffix)).read_bytes()==(b/(name+'-after.'+suffix)).read_bytes(),(name,suffix)
        prefix=b/(name+'-after.null.hints.tsv.writers.tsv')
        writes=list(csv.DictReader(prefix.open(),delimiter='\t'))
        assert len(writes)==1,(name,writes)
        row=writes[0];maximum=int(row['maximum'])if row['maximum']else None
        assert maximum==expected,(name,row)
        assert (row['evidence']=='source_call_graph')==(expected is not None),(name,row)
        evidence=list(csv.DictReader(Path(str(prefix)+'.arguments.tsv').open(),delimiter='\t'))
        assert evidence and all(r['read_promotion']=='0'for r in evidence),(name,evidence)
        summary.append(dict(case=name,maximum=maximum,authority_tables_unchanged=5,read_promotions=0))
    (b/'summary.json').write_text(json.dumps(summary,indent=2));print('IMAGE_BOUND_WRITER_CONTROLS',len(summary))

if __name__=='__main__':main()
