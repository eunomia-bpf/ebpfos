#!/usr/bin/env python3
"""Complete native allocations, exact operations, and non-allocation negatives."""
import argparse,ctypes,json,os,subprocess
from pathlib import Path
p=argparse.ArgumentParser()
for n in ['before','after','image','out']:p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True);commands=[]
b=ctypes.CDLL('libbpf.so.1');b.btf__parse.argtypes=[ctypes.c_char_p,ctypes.c_void_p];b.btf__parse.restype=ctypes.c_void_p;b.btf__find_by_name_kind.argtypes=[ctypes.c_void_p,ctypes.c_char_p,ctypes.c_uint];b.btf__find_by_name_kind.restype=ctypes.c_int
image=b.btf__parse(os.fsencode(a.image.resolve()),None);assert image;trap=b.btf__find_by_name_kind(image,b'bpf_ebpfos_kop_ud2_terminal',12);assert trap>0
bindings=f'!ebpfos.koperation.bindings = !{{!0}}\n!0 = !{{!"ud2_terminal", i32 {trap}}}\n'
head='target datalayout = "e-m:e-p:64:64-i64:64-n32:64-S128"\ntarget triple = "bpf"\n'
def run(label,argv):
 q=subprocess.run(list(map(str,argv)),capture_output=True,env=dict(os.environ,EBPFOS_TYPE_BTF=str(a.image.resolve())));commands.append(dict(label=label,argv=list(map(str,argv)),rc=q.returncode,stdout=q.stdout.decode(errors='replace'),stderr=q.stderr.decode(errors='replace')));(a.out/'commands.json').write_text(json.dumps(commands));q.check_returncode();return q.stdout.decode()
def source(symbol,size,bits=64,bounded=True,operation='load'):
 idx='%i = and i64 %index, 1\n%byte = mul i64 %i, 8'if bounded else'%byte = add i64 %index, 0'
 op=f'%v = load i{bits}, ptr %p, align 1\n%result = zext i{bits} %v to i64'if bits<64 else'%result = load i64, ptr %p, align 8'
 if operation=='store':op='store volatile i64 %value, ptr %p, align 8\n%result = add i64 %value, 0'
 elif operation=='rmw':op='%result = atomicrmw volatile add ptr %p, i64 %value acq_rel, align 8'
 elif operation=='cmpxchg':op='%pair = cmpxchg weak volatile ptr %p, i64 %value, i64 7 acq_rel acquire, align 8\n%result = extractvalue {i64,i1} %pair, 0'
 return head+f'@{symbol} = external global [{size} x i8], section ".ksyms"\ndefine i64 @worker(i64 %index,i64 %value) {{\n'+idx+f'\n%p = getelementptr i8, ptr @{symbol}, i64 %byte\n'+op+'\nret i64 %result\n}\n'+bindings
cases=[]
for op in ['load','store','rmw','cmpxchg']:cases.append((op,source('__cachemode2pte_tbl',16,operation=op),1,True))
for name,symbol,size,bits in [('word32','nr_cpu_ids',4,32),('byte','clear_seq',24,8),('halfword','direct_pages_count',48,16),('array32','cpuid_to_apicid',32,32)]:cases.append((name,source(symbol,size,bits,False),1,False))
base=source('__cachemode2pte_tbl',16)
cases += [('extent_mismatch',base.replace('[16 x i8]','[24 x i8]'),0,False),('private',base.replace(', section ".ksyms"',''),0,False),('missing_binding',base.replace('!ebpfos.koperation.bindings = !{!0}\n',''),0,False),('pointer_storage',source('dentry_cache',8,8,False),0,False),('pointer_record',source('wq_pod_types',224,8,False),0,False),('cpu_offsets',source('__per_cpu_offset',64),0,False)]
for name,extra,root in [('formal','', '%base'),('loaded','@holder = external global ptr\n','%loaded')]:
 text=base.replace('define i64 @worker(i64',extra+'define i64 @worker(ptr %base,i64').replace('%p = getelementptr',('%loaded = load ptr, ptr @holder\n'if name=='loaded'else'')+'%p = getelementptr').replace('ptr @__cachemode2pte_tbl, i64 %byte','ptr '+root+', i64 %byte');cases.append((name+'_array_extent_unknown',text,0,False))
# Source record strides must not invent writes to sibling fields. A 32-bit
# index cannot wrap a 24-byte stride; a full-width index can wrap and retains
# all three valid modular residues.
geometry={}
for name,extend,scale,base,count,arms in [
 ('unsigned_record','zext',24,8,1,1),
 ('signed_record','sext',24,8,1,1),
 ('negative_stride','zext',-24,16,1,1),
 ('wrapping_record',None,24,8,1,3)]:
 args='i64 %index'if extend is None else'i32 %index'
 idx=''if extend is None else'%wide = '+extend+' i32 %index to i64\n'
 index='%index'if extend is None else'%wide'
 text=head+'@clear_seq = external global [24 x i8], section ".ksyms"\ndefine i64 @worker('+args+',i64 %value) {\n'+idx+'%cell = mul i64 '+index+', '+str(scale)+'\n%byte = add i64 %cell, '+str(base)+'\n%p = getelementptr i8, ptr @clear_seq, i64 %byte\nstore i64 %value, ptr %p, align 8\nret i64 %value\n}\n'+bindings
 cases.append((name,text,count,False));geometry[name]=arms
outside=source('__cachemode2pte_tbl',16).replace('%byte = mul i64 %i, 8','%byte = add i64 %i, 24');cases.append(('always_outside',outside,0,False))
records=[]
for name,text,count,proven in cases:
 path=a.out/(name+'.ll');path.write_text(text);outs={}
 for arm,plugin in [('before',a.before),('after',a.after)]:
  target=a.out/(name+'-'+arm+'.ll');cmd=['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-checked-global-words,verify'];data=json.loads(run(name+'-'+arm,[*cmd,path,'-S','-o',target]));assert data['typed_word_checks']==(0 if arm=='before'else count),(name,arm,data);outs[arm]=target.read_text()
  if arm=='after'and count:
   assert len(data['sites'])==1 and data['sites'][0]['failure']==('proven allocation bound'if proven else'existing terminal instruction'),(name,data)
   assert 'ret i64 -34'not in outs[arm]
   if name in geometry:assert data['sites'][0]['constant_arms']==geometry[name],(name,data)
   if proven:assert 'call void asm'not in outs[arm]
   again=a.out/(name+'-repeat.bc');assert json.loads(run(name+'-repeat',[*cmd,target,'-o',again]))['typed_word_checks']==0;run(name+'-same',['llvm-diff-18',target,again])
 if not count:assert outs['before'].splitlines()[1:]==outs['after'].splitlines()[1:],name
 if name=='rmw':assert 'atomicrmw volatile add'in outs['after']and'acq_rel, align 8'in outs['after']
 if name=='cmpxchg':assert 'cmpxchg weak volatile'in outs['after']and'acq_rel acquire, align 8'in outs['after']
 records.append(dict(case=name,checks=count,proven=proven,passed=True))
(a.out/'summary.json').write_text(json.dumps(dict(cases=records,controls=len(records),passed=True)));print(json.dumps(dict(controls=len(records),passed=True)))
