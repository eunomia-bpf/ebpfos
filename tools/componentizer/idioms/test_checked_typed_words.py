#!/usr/bin/env python3
"""Complete symbol extents, exact operations and array-pointer counterexamples."""
import argparse,ctypes,json,os,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser()
 for n in ['plugin','image','out']:p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 bpf=ctypes.CDLL('libbpf.so.1');bpf.btf__parse.argtypes=[ctypes.c_char_p,ctypes.c_void_p];bpf.btf__parse.restype=ctypes.c_void_p;bpf.btf__find_by_name_kind.argtypes=[ctypes.c_void_p,ctypes.c_char_p,ctypes.c_uint];bpf.btf__find_by_name_kind.restype=ctypes.c_int
 image=bpf.btf__parse(os.fsencode(a.image.resolve()),None);assert image
 trap=bpf.btf__find_by_name_kind(image,b'bpf_ebpfos_kop_ud2_terminal',12);mask=bpf.btf__find_by_name_kind(image,b'cpumask',4);assert trap>0 and mask>0
 def run(label,argv):
  argv=list(map(str,argv));r=subprocess.run(argv,env=dict(os.environ,EBPFOS_TYPE_BTF=str(a.image.resolve())),capture_output=True);(a.out/(label+'.log')).write_bytes(r.stdout+r.stderr);commands.append(dict(label=label,argv=argv,rc=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands));r.check_returncode();return r.stdout
 prefix='target datalayout = "e-m:e-p:64:64-i64:64-n32:64-S128"\ntarget triple = "bpf"\n@__cpu_active_mask = external global { [1 x i64] }, section ".ksyms"\n'
 bindings=f'!ebpfos.koperation.bindings = !{{!0}}\n!0 = !{{!"ud2_terminal", i32 {trap}}}\n!1 = !{{i64 {mask}, i64 0}}\n'
 cases=[]
 for name,operation,ret in [('load','%v = load i64, ptr %p, align 8','ret i64 %v'),('store','store volatile i64 %value, ptr %p, align 8','ret i64 %value'),('byte','%v = load volatile i8, ptr %p, align 1\n%r = zext i8 %v to i64','ret i64 %r'),('atomic_load','%v = load atomic i64, ptr %p acquire, align 8','ret i64 %v'),('atomic_store','store atomic i64 %value, ptr %p release, align 8','ret i64 %value')]:
  cases.append((name,prefix+'define i64 @worker(i64 %index, i64 %value) {\n%p = getelementptr i8, ptr @__cpu_active_mask, i64 %index\n'+operation+'\n'+ret+'\n}\n'+bindings,1))
 for op in ['or','and','xor','add','sub','xchg']:
  cases.append(('rmw_'+op,prefix+'define i64 @worker(i64 %index, i64 %value) {\n%p = getelementptr i8, ptr @__cpu_active_mask, i64 %index\n%v = atomicrmw volatile '+op+' ptr %p, i64 %value acq_rel, align 8\nret i64 %v\n}\n'+bindings,1))
 cases.append(('cmpxchg',prefix+'define i64 @worker(i64 %index, i64 %value) {\n%p = getelementptr i8, ptr @__cpu_active_mask, i64 %index\n%v = cmpxchg weak volatile ptr %p, i64 %value, i64 9 acq_rel acquire, align 8\n%old = extractvalue {i64, i1} %v, 0\n%success = extractvalue {i64, i1} %v, 1\n%bit = zext i1 %success to i64\n%r = xor i64 %old, %bit\nret i64 %r\n}\n'+bindings,1))
 template=cases[0][1]
 for name,text in [('private',template.replace(', section ".ksyms"','')),('larger',template.replace('[1 x i64]','[2 x i64]')),('pointer_object',template.replace('@__cpu_active_mask','@dentry_cache').replace('{ [1 x i64] }','ptr')),('no_binding',template.replace('!ebpfos.koperation.bindings = !{!0}\n','')),('constant',template.replace('i64 %index\n%v','i64 0\n%v')),('narrow_pointer',template.replace('p:64:64','p:32:32')),('foreign_space',template.replace('@__cpu_active_mask = external','@__cpu_active_mask = external addrspace(1)').replace('ptr @__cpu_active_mask','ptr addrspace(1) @__cpu_active_mask').replace('ptr %p','ptr addrspace(1) %p'))]:cases.append((name,text,0))
 for name,base in [('formal','%base'),('loaded','%object')]:
  decl='@holder = external global ptr\n'if name=='loaded'else''
  load='%object = load ptr, ptr @holder, !ebpfos.btf.pointee !1\n'if name=='loaded'else''
  args=f'ptr "ebpfos.btf.pointee"="{mask}" %base, 'if name=='formal'else''
  text=prefix+decl+'define i64 @worker('+args+'i64 %index, i64 %value) {\n'+load+'%p = getelementptr i8, ptr '+base+', i64 %index\n%v = load i64, ptr %p, align 8\nret i64 %v\n}\n'+bindings
  cases.append((name+'_can_address_array',text,0))
 # An access may escape elsewhere; keep its escape while guarding the memory use.
 cases.append(('escape',template.replace('define i64','declare void @escape(ptr)\ndefine i64').replace('%v = load','call void @escape(ptr %p)\n%v = load'),1))
 # Earlier selected reads must update the later address index, not dangle.
 cases.append(('dependent',prefix+'define i64 @worker(i64 %index, i64 %value) {\n%p = getelementptr i8, ptr @__cpu_active_mask, i64 %index\n%v = load i64, ptr %p, align 8\n%q = getelementptr i8, ptr @__cpu_active_mask, i64 %v\n%r = load i64, ptr %q, align 8\nret i64 %r\n}\n'+bindings,2))
 cases.append(('proven_byte',cases[2][1].replace('%p = getelementptr', '%bounded = and i64 %index, 7\n%p = getelementptr').replace('i64 %index\n%v', 'i64 %bounded\n%v'),1))
 records=[]
 for name,text,count in cases:
  source=a.out/(name+'.ll');target=a.out/(name+'-after.ll');source.write_text(text);cmd=['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-checked-global-words,verify']
  result=json.loads(run(name,[*cmd,source,'-S','-o',target]));assert result['typed_word_checks']==count,(name,result)
  fixed=target.read_text()
  if count:
   assert 'typed.word.outside' in fixed and 'ret i64 -34' not in fixed
   if name.startswith('rmw_'):assert text.split('atomicrmw ',1)[1].split('\n',1)[0].replace('ptr %p','ptr @__cpu_active_mask')in fixed,(name,fixed)
   if name=='cmpxchg':assert 'cmpxchg weak volatile' in fixed and 'acq_rel acquire, align 8'in fixed
   if name=='proven_byte':assert 'call void asm' not in fixed and result['sites'][0]['failure']=='proven allocation bound'
   if name=='escape':assert 'call void @escape(ptr %p)'in fixed
  else:
   original=run(name+'-source',['opt-18','-S',source,'-o','-']).decode();assert original.splitlines()[1:]==fixed.splitlines()[1:],name
  again=a.out/(name+'-repeat.bc');assert json.loads(run(name+'-repeat',[*cmd,target,'-o',again]))['typed_word_checks']==0
  run(name+'-same',['llvm-diff-18',target,again]);records.append(dict(case=name,checks=count))
 (a.out/'summary.json').write_text(json.dumps(dict(controls=len(records),cases=records,passed=True)));print(json.dumps(dict(controls=len(records),passed=True)))
if __name__=='__main__':main()
