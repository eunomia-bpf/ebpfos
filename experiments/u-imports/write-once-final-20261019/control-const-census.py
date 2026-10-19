"""Host analysis controls: source-const observations never become read facts."""
import argparse,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--tool',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
prefix='target datalayout = "e-m:e-p:64:64-i64:64-n8:16:32:64-S128"\n%pair=type {i64,i64}\n'
load=' %p=getelementptr %pair,ptr @g,i64 0,i32 0\n %v=load i64,ptr %p\n ret i64 %v\n'
cases={
 'initialized':('@g=internal constant %pair {i64 16,i64 32}\n','',load,1),
 'overlap':('@g=internal constant %pair {i64 16,i64 32}\n','',' store i64 9,ptr @g\n'+load,0),
 'partial':('@g=internal constant %pair {i64 16,i64 32}\n','',' store i8 9,ptr @g\n'+load,0),
 'neighbor':('@g=internal constant %pair {i64 16,i64 32}\n','',' %q=getelementptr %pair,ptr @g,i64 0,i32 1\n store i64 9,ptr %q\n'+load,1),
 'call':('@g=internal constant %pair {i64 16,i64 32}\n','declare void @callee(ptr)\n',' call void @callee(ptr @g)\n'+load,0),
 'defined_read':('@g=internal constant %pair {i64 16,i64 32}\n','define internal i64 @callee(ptr %p){ %v=load i64,ptr %p\n ret i64 %v }\n',' %v=call i64 @callee(ptr @g)\n ret i64 %v\n',1),
 'weak_read':('@g=internal constant %pair {i64 16,i64 32}\n','define weak i64 @callee(ptr %p){ %v=load i64,ptr %p\n ret i64 %v }\n',' %v=call i64 @callee(ptr @g)\n ret i64 %v\n',0),
 'escape':('@g=internal constant %pair {i64 16,i64 32}\n','define ptr @escape(){ ret ptr @g }\n',load,0),
 'integer_escape':('@g=internal constant %pair {i64 16,i64 32}\n','define i64 @escape(){ %n=ptrtoint ptr @g to i64\n ret i64 %n }\n',load,0),
 'volatile':('@g=internal constant %pair {i64 16,i64 32}\n','',load.replace('load i64','load volatile i64'),0),
 'assembly_operand':('@g=internal constant %pair {i64 16,i64 32}\n','',' call void asm sideeffect "", "r,~{memory}"(ptr @g)\n'+load,0),
 'module_assembly':('@g=internal constant %pair {i64 16,i64 32}\n','module asm "hidden_writer: .quad g"\n',load,1),
 'public':('@g=constant %pair {i64 16,i64 32}\n','',load,0),
 'external':('@g=external constant %pair\n','',load,0),
 'mutable':('@g=internal global %pair {i64 16,i64 32}\n','',load,0),
 'tls':('@g=internal thread_local constant %pair {i64 16,i64 32}\n','',load,0),
 'poison':('@g=internal constant %pair {i64 poison,i64 32}\n','',load,0),
 'alias':('@g=internal constant %pair {i64 16,i64 32}\n','@alias=internal alias %pair,ptr @g\n',load,0),
 'atomic':('@g=internal constant %pair {i64 16,i64 32}\n','',load.replace('load i64,ptr %p','load atomic i64,ptr %p monotonic,align 8'),0),
}
checks=[]
for name,(global_,extra,body,expected)in cases.items():
 source=a.out/(name+'.ll');source.write_text(prefix+global_+extra+'define i64 @read(){\n'+body+'}\n');cmd=[str(a.tool.resolve()),str(source.resolve())];q=subprocess.run(cmd,capture_output=True,text=True);(a.out/(name+'.raw.json')).write_text(q.stdout);(a.out/(name+'.command.json')).write_text(json.dumps(dict(argv=cmd,rc=q.returncode,stderr=q.stderr)));q.check_returncode();r=json.loads(q.stdout)
 count=len(r['loads_without_overlapping_source_write']);assert count==expected,(name,count,r)
 assert r['promoted_reads']==0 and not r['replacement_closed']and not r['native_assembly_writers_closed']
 checks.append(dict(case=name,source_observations=count,accepted_read_facts=0,replacement_closed=0,native_assembly_closed=0))
(a.out/'checks.json').write_text(json.dumps(checks));print('const census host controls',len(checks))
