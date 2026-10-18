from pathlib import Path
import subprocess,json
R=Path.cwd();O=R/'results/u-write-once-resume-20261018';B=R/'.build/u-write-once-resume-20261018';out=O/'controls';out.mkdir(exist_ok=True)
head='target datalayout = "e-p:64:64-i64:64-n32:64-S128"\n'
base='@g = internal global {i64,i64} {i64 16,i64 2}\ndefine i64 @reader() {\n %v=load i64,ptr @g\n ret i64 %v\n}\n'
cases=[
 ('initialized_only',base,1,1),
 ('neighbor_write',base+'define void @writer(i64 %x) { store i64 %x,ptr getelementptr({i64,i64},ptr @g,i64 0,i32 1)\nret void }\n',1,0),
 ('overlap',base+'define void @writer(i8 %x) { store i8 %x,ptr getelementptr(i8,ptr @g,i64 7)\nret void }\n',0,0),
 ('unknown_offset_write',base+'define void @writer(i64 %x,i64 %at) { %p=getelementptr i8,ptr @g,i64 %at\nstore i64 %x,ptr %p\nret void }\n',0,0),
 ('call_escape',base+'declare void @sink(ptr)\ndefine void @publish() { call void @sink(ptr @g)\nret void }\n',0,0),
 ('alias',base+'@a=internal alias {i64,i64},ptr @g\n',0,0),
 ('atomic_write',base+'define void @writer(i64 %x) { %v=atomicrmw add ptr @g,i64 %x monotonic\nret void }\n',0,0),
 ('variable_read','@g=internal global [2 x i64] [i64 16,i64 2]\ndefine i64 @reader(i64 %i) { %p=getelementptr [2 x i64],ptr @g,i64 0,i64 %i\n%v=load i64,ptr %p\nret i64 %v\n}\n',0,1),
 ('volatile_read',base.replace('load i64','load volatile i64'),0,1),
 ('external',base.replace('internal global','global'),0,0),
 ('thread_local',base.replace('internal global','internal thread_local global'),0,0),
 ('address_integer',base+'define i64 @address(){ %a=ptrtoint ptr @g to i64\nret i64 %a }\n',0,0),
 ('opaque_module_asm','module asm "opaque writer obligation"\n'+base,1,1),
]
cases += [
 ('defined_reader',base+'define i64 @read_cell(ptr %p) { %v=load i64,ptr %p\nret i64 %v }\ndefine i64 @forward(){ %r=call i64 @read_cell(ptr @g)\nret i64 %r }\n',2,1),
 ('defined_writer',base+'define void @write_cell(ptr %p) { store i64 4,ptr %p\nret void }\ndefine void @forward(){ call void @write_cell(ptr @g)\nret void }\n',0,0),
 ('weak_reader',base+'define weak i64 @read_cell(ptr %p) { %v=load i64,ptr %p\nret i64 %v }\ndefine i64 @forward(){ %r=call i64 @read_cell(ptr @g)\nret i64 %r }\n',0,0),
 ('returned_address',base+'define ptr @escape(ptr %p) { ret ptr %p }\ndefine ptr @forward(){ %r=call ptr @escape(ptr @g)\nret ptr %r }\n',0,0),
 ('two_global_contexts',base+'@h=internal global {i64,i64} {i64 99,i64 3}\ndefine i64 @read_cell(ptr %p) { %v=load i64,ptr %p\nret i64 %v }\ndefine i64 @forward(){ %r=call i64 @read_cell(ptr @g)\n%s=call i64 @read_cell(ptr @h)\nret i64 %s }\n',3,2),
]
rows=[];logs=[]
for name,body,fields,objects in cases:
 p=out/(name+'.ll');p.write_text(head+body);r=subprocess.run([str(B/'closed-fields'),str(p)],capture_output=True,text=True);logs.append(dict(case=name,rc=r.returncode,stdout=r.stdout,stderr=r.stderr));(O/'control-commands.json').write_text(json.dumps(logs));r.check_returncode();d=json.loads(r.stdout)
 assert len(d['loads_without_overlapping_source_write'])==fields,(name,d)
 assert len(d['closed_static_objects'])==objects,(name,d)
 assert d['promoted_reads']==0 and not d['replacement_closed']and not d['native_assembly_writers_closed']and d['census_only']
 if name=='opaque_module_asm':assert d['module_assembly_bytes']>0
 if name=='two_global_contexts':assert {r['global']for r in d['loads_without_overlapping_source_write']}=={'g','h'}
 rows.append(dict(case=name,source_candidates=fields,whole_object_candidates=objects,read_promotions=0,passed=True))
(O/'control-results.json').write_text(json.dumps(rows));print(json.dumps(dict(controls=len(rows),passed=True)))
