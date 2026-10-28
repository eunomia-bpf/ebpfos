"""Retain source CPU-field writers without closing their instance proof."""

import argparse,csv,gzip,hashlib,json,re,subprocess

from pathlib import Path

commands=[]

summary=[]

def run(label,args):
 args=list(map(str,args));q=subprocess.run(args,capture_output=True);commands.append(dict(label=label,argv=args,rc=q.returncode));(out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()));(out/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));q.check_returncode();return q.stdout

root=Path(__file__).resolve().parents[3]

common='''struct node {unsigned long value;};
struct node __attribute__((btf_type_tag("rcu"))) *cpu_hook __attribute__((section(".ksyms")));
unsigned long __per_cpu_offset[2] __attribute__((section(".data..ro_after_init")));
unsigned long cpu_count __attribute__((section(".ksyms")));
extern struct node *ordinary;
'''

cases={
 'publish':('if(value)*(struct node **)((unsigned long)&cpu_hook+__per_cpu_offset[cpu])=value;',True),
 'remove':('*(struct node **)((unsigned long)&cpu_hook+__per_cpu_offset[cpu])=0;',True),
 'poison':('*(struct node **)((unsigned long)&cpu_hook+__per_cpu_offset[cpu])=(void *)7;',True),
 'volatile-store':('*(struct node *volatile *)((unsigned long)&cpu_hook+__per_cpu_offset[cpu])=value;',True),
 'constant-cpu':('*(struct node **)((unsigned long)&cpu_hook+__per_cpu_offset[1])=value;',True),
 'scalar':('*(unsigned long *)((unsigned long)&cpu_count+__per_cpu_offset[cpu])=cpu&3;',True),
 'wrong-offset':('*(struct node **)((unsigned long)&cpu_hook+extra)=value;',False),
 'volatile-offset':('*(struct node **)((unsigned long)&cpu_hook+*(volatile unsigned long *)&__per_cpu_offset[cpu])=value;',False),
 'ordinary-template':('*(struct node **)((unsigned long)&ordinary+__per_cpu_offset[cpu])=value;',False),
 'mutable-offsets':('*(struct node **)((unsigned long)&cpu_hook+__per_cpu_offset[cpu])=value;',False),
 'missing-template':('*(struct node **)((unsigned long)&cpu_hook+__per_cpu_offset[cpu])=value;',False),
 'stale-template-type':('*(struct node **)((unsigned long)&cpu_hook+__per_cpu_offset[cpu])=value;',True),
}


def main():
    global a, after, area, arm, before, body, digest, expected, fact, folder, ids, line, matched, name, out, p, pointer, prefix, scalar, source, suffix, symbol, text, tool, word, writers, x
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['baseline','tool','out']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    out=a.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    run('generator',['clang++-18','-std=c++17','-I'+str(root/'kernel/tools/lib'),'-I'+str(root/'kernel/tools/include'),Path(__file__).with_suffix('.cpp'),'-l:libbpf.so.1','-lelf','-lz','-o',out/'generator'])
    ids=list(map(int,run('readonly-image',[out/'generator',out/'readonly.btf','readonly']).split()))
    run('mutable-image',[out/'generator',out/'mutable.btf','mutable'])
    for name,(body,expected)in cases.items():
     folder=out/name;folder.mkdir();source=folder/'source.c';source.write_text(common+'void set(unsigned cpu,struct node *value,unsigned long extra){'+body+'}')
     run(name+'-source',['clang-18','-O1','-g','-emit-llvm','-S',source,'-o',folder/'source.ll'])
     text=(folder/'source.ll').read_text();symbol,pointer,scalar,word,area=ids
     if name!='missing-template':text='\n'.join(line+', !ebpfos.percpu.symbol !90000'if line.startswith('@cpu_hook =')else line+', !ebpfos.percpu.symbol !90001'if line.startswith('@cpu_count =')else line for line in text.splitlines())+'\n'
     # The native member name of cpu_count is count in this vocabulary.
     # Give the source scalar its native field name, as real per-CPU symbols do.
     text=text.replace('@cpu_count','@count').replace('name: "cpu_count"','name: "count"')
     # Existing source symbol binding recomputes stale metadata from the actual
     # native declaration; the supplied type number is not a field proof.
     text+='!90000 = !{i32 '+str(symbol)+', i32 '+str(word if name=='stale-template-type'else pointer)+'}\n!90001 = !{i32 '+str(scalar)+', i32 '+str(word)+'}\n'
     (folder/'input.ll').write_text(text);run(name+'-assemble',['llvm-as-18',folder/'input.ll','-o',folder/'source.bc']);digest=hashlib.sha256((folder/'source.bc').read_bytes()).hexdigest()
     for arm,tool in [('before',a.baseline),('after',a.tool),('repeat',a.tool)]:
      prefix=folder/arm
      run(name+'-'+arm,[tool.resolve(),'--input',folder/'source.bc','--btf',out/('mutable.btf'if name=='mutable-offsets'else'readonly.btf'),'--table',str(prefix)+'.scalar','--report',str(prefix)+'.sites','--load-table',str(prefix)+'.load','--pointer-table',str(prefix)+'.pointers','--nullability',str(prefix)+'.nulls'])
     def rows(arm,suffix):return list(csv.DictReader((folder/(arm+'.'+suffix)).open(),delimiter='\t'))
     before=rows('before','nulls');after=rows('after','nulls');fact=next((x for x in after if x['type']=='__percpu_layout'and x['field']=='cpu_hook'),None)
     writers=rows('after','nulls.hints.tsv.writers.tsv');matched=any(x['function']=='set'and x['btf_id']==str(area)and x['offset']=='8'and x['maximum']=='3'for x in writers)if name=='scalar'else fact is not None and int(fact['writes'])==1
     assert matched==expected,(name,before,after,writers)
     assert not any(int(x['writes'])for x in before),(name,before)
     assert all(x['candidate_nonnull']=='0'and x['effective_nullable']=='1'and int(x['unknown_writers'])>0 for x in after),(name,after)
     assert all(x['read_promotion']=='0'for x in rows('after','nulls.hints.tsv'))
     if name=='remove':assert fact['nulls']=='1',fact
     if name=='poison':assert fact['integer_addresses']=='1',fact
     for suffix in ['scalar','sites','load']:assert(folder/('before.'+suffix)).read_bytes()==(folder/('after.'+suffix)).read_bytes(),(name,suffix)
     for suffix in ['scalar','sites','load','pointers','nulls','nulls.hints.tsv','nulls.hints.tsv.writers.tsv','nulls.hints.tsv.writers.tsv.unknown.tsv']:assert(folder/('after.'+suffix)).read_bytes()==(folder/('repeat.'+suffix)).read_bytes(),(name,suffix)
     assert hashlib.sha256((folder/'source.bc').read_bytes()).hexdigest()==digest
     summary.append(dict(case=name,writer_recorded=matched,expected=expected,unknown_retained=True,authority_unchanged=True,read_promotions=0,passed=True))
    (out/'checks.json').write_text(json.dumps(summary,indent=2))
    print('SOURCE_STORAGE_WRITER_CONTROLS',len(summary),'errors=0')
