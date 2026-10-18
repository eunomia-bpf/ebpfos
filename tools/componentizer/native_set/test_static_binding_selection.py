#!/usr/bin/env python3
"""Generic bulk selection of original static-call member prototypes."""
import argparse,json,struct,subprocess,tempfile
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--selector',type=Path,required=True);p.add_argument('--pahole',type=Path,required=True);a=p.parse_args()
 with tempfile.TemporaryDirectory(prefix='static-binding-selection-') as tmp:
  w=Path(tmp);c=w/'image.c';o=w/'image.o'
  c.write_text('''struct object {unsigned value;};
struct operations {void (*run)(unsigned value); struct object *(*get)(void); void (*buffer)(void *); unsigned not_callback;};
struct operations operations;
void real_run(unsigned value) {} struct object *real_get(void) {return 0;}
void mismatch(unsigned long value) {} void real_buffer(void *value) {}
asm(".globl run\\n.type run,@function\\n.set run,real_run\\n.globl get\\n.type get,@function\\n.set get,real_get\\n.globl buffer\\n.type buffer,@function\\n.set buffer,real_buffer");
unsigned data;
''')
  subprocess.run(['clang-18','-g','-O0','-c',c,'-o',o],check=True);subprocess.run([a.pahole.resolve(),'-J','--btf_features=var,global_var',o],check=True)
  (w/'plan.md').write_text('## Entries\nWK extends\n');(w/'base.def').write_text('');(w/'capture.c').write_text('')
  cases=[('run','operations','run',True,None),('get','operations','get',True,None),('missing','operations','run',False,'missing original executable symbol'),('run','operations','missing',False,'missing unique original callback member prototype'),('run','missing','run',False,'missing unique original callback member prototype'),('run','operations','not_callback',False,'missing unique original callback member prototype'),('mismatch','operations','run',False,'original FUNC differs from callback member prototype'),('buffer','operations','buffer',False,'void-pointer extent has no BTF contract'),('data','operations','run',False,'missing original executable symbol')]
  for i,(native,record,field,selected,reason) in enumerate(cases):
   (w/'bindings.tsv').write_text('source\tnative\trecord\tfield\nsource_'+str(i)+'\t'+native+'\t'+record+'\t'+field+'\n')
   q=subprocess.run([a.selector.resolve(),w/'plan.md',w/'base.def',w/'capture.c',o,o,o,w/'out.def',o,w/'bindings.tsv'],capture_output=True,text=True,check=True);s=json.loads(q.stdout);x=s['entries'][0];assert s['declared']==1 and (x['status']=='selected')==selected,(i,x)
   if reason:assert x['reason']==reason,(i,x)
   if native=='get':assert 'KF_RET_NULL' in (w/'out.def').read_text()
   if selected:assert 'NATIVE_STATIC_CALL(source_'+str(i)+', '+native+', '+record+', '+field+', ' in (w/'out.def').read_text()
   print(str(i)+' PASS '+native+' '+str(selected))
  # Original key relationships require a linked ELF, rather than relocatable
  # zero placeholders. These are generic metadata controls, not entry tests.
  (w/'key.c').write_text("struct static_call_key {void *func; unsigned long sites;}; struct static_call_key __SCK__run={real_run,0}, __SCK__buffer={real_buffer,0}; asm(\".globl __SCT__run\\n.type __SCT__run,@function\\n.set __SCT__run,real_run\\n.globl __SCT__buffer\\n.type __SCT__buffer,@function\\n.set __SCT__buffer,real_buffer\\n.globl __SCT__missing\\n.type __SCT__missing,@function\\n.set __SCT__missing,real_run\"); int main(void){return 0;}\n")
  linked=w/'linked.c';linked.write_text(c.read_text()+(w/'key.c').read_text());elf=w/'linked'
  subprocess.run(['clang-18','-g','-O0','-fno-pie','-no-pie',linked,'-o',elf],check=True);subprocess.run([a.pahole.resolve(),'-J','--btf_features=var,global_var',elf],check=True)
  for i,(native,target,accepted,reason) in enumerate([('__SCT__run','real_run',True,None),('__SCT__run','mismatch',False,'original static key does not select prototype function'),('__SCT__missing','real_run',False,'original static key does not select prototype function'),('run','real_run',False,'original static key does not select prototype function'),('__SCT__run','missing',False,'missing unique original callback member prototype'),('__SCT__buffer','real_buffer',False,'void-pointer extent has no BTF contract')]):
   (w/'bindings.tsv').write_text('source\tnative\trecord\tfield\nsource\t'+native+'\tBTF_FUNC\t'+target+'\n')
   q=subprocess.run([a.selector.resolve(),w/'plan.md',w/'base.def',w/'capture.c',elf,elf,elf,w/'out.def',elf,w/'bindings.tsv'],capture_output=True,text=True,check=True);x=json.loads(q.stdout)['entries'][0];assert (x['status']=='selected')==accepted,(i,x)
   if reason:assert x['reason']==reason,(i,x)
   print('function-template '+str(i)+' PASS '+native+' '+str(accepted))
  # Bulk registration can retain an original pointer prototype without
  # inventing a call contract. The original key relationship stays mandatory.
  for native,target,accepted in [('__SCT__buffer','real_buffer',True),
                                  ('__SCT__run','mismatch',False),
                                  ('__SCT__missing','real_run',False)]:
   (w/'bindings.tsv').write_text('source\tnative\trecord\tfield\nsource\t'+native+'\tBTF_FUNC\t'+target+'\n')
   q=subprocess.run([a.selector.resolve(),'--register-static-prototypes',w/'plan.md',w/'base.def',w/'capture.c',elf,elf,elf,w/'out.def',elf,w/'bindings.tsv'],capture_output=True,text=True,check=True)
   x=json.loads(q.stdout)['entries'][0];assert (x['status']=='selected')==accepted,x
   if accepted:assert x['call_abi_preview']=='void-pointer extent has no BTF contract',x
   else:assert x['reason']=='original static key does not select prototype function',x
   print('bulk prototype PASS '+native+' '+str(accepted))
  # Discover the entire original static-call class from actual linked keys.
  # The void pointer remains a void pointer; discovery supplies no extent.
  discovery=w/'discovery.c'
  discovery.write_text(linked.read_text()+'''
extern __typeof__(real_run) __SCT__run;
extern __typeof__(real_buffer) __SCT__buffer;
void *keep_declarations[]={__SCT__run,__SCT__buffer};
void __attribute__((section(".init.text"))) expired(void) {}
struct static_call_key __SCK__null={0,0}, __SCK__expired_target={expired,0},
 __SCK__unknown={0,0};
struct static_call_key __attribute__((section(".init.data"))) __SCK__expired_key={real_run,0};
asm(".globl __SCT__null\\n.type __SCT__null,@function\\n.set __SCT__null,real_run\\n"
    ".globl __SCT__expired_target\\n.type __SCT__expired_target,@function\\n.set __SCT__expired_target,real_run\\n"
    ".globl __SCT__expired_key\\n.type __SCT__expired_key,@function\\n.set __SCT__expired_key,real_run\\n"
    ".globl __SCT__expired_trampoline\\n.type __SCT__expired_trampoline,@function\\n.set __SCT__expired_trampoline,expired");
''')
  discovered=w/'discovery'
  subprocess.run(['clang-18','-g','-O0','-fno-pie','-no-pie',discovery,'-o',discovered],check=True)
  subprocess.run(['clang-18','-g','-O0','-emit-llvm','-c',discovery,'-o',w/'discovery.bc'],check=True)
  subprocess.run([a.pahole.resolve(),'-J','--btf_features=var,global_var',discovered],check=True)
  q=subprocess.run([a.selector.resolve(),'--discover-static-prototypes','--register-static-prototypes',
      '--static-source-ir',w/'discovery.bc',
      '--prototype-btf',w/'prototypes.btf',
      w/'plan.md',w/'base.def',w/'capture.c',discovered,discovered,discovered,w/'out.def'],capture_output=True,text=True,check=True)
  rows={x['function']:x for x in json.loads(q.stdout)['entries']}
  assert json.loads(q.stdout)['appended_prototypes']==2
  subprocess.run(['llvm-objcopy-18','--dump-section=.BTF='+str(w/'original.btf'),discovered],check=True)
  def areas(path):
   data=path.read_bytes();magic,version,flags,header,toff,tlen,soff,slen=struct.unpack_from('<HBBIIIII',data)
   return data[header+toff:header+toff+tlen],data[header+soff:header+soff+slen]
  original_types,original_strings=areas(w/'original.btf');new_types,new_strings=areas(w/'prototypes.btf')
  assert new_types[:len(original_types)]==original_types and len(new_types)==len(original_types)+24
  assert new_strings.startswith(original_strings)
  assert all(rows['__SCT__'+name]['native_btf_id']>0 for name in ['run','buffer'])
  print('discovery append-only BTF PASS IDs and complete prototype graphs')
  repeat=subprocess.run([a.selector.resolve(),'--discover-static-prototypes','--register-static-prototypes',
      '--static-source-ir',w/'discovery.bc','--prototype-btf',w/'repeat.btf',
      w/'plan.md',w/'base.def',w/'capture.c',w/'prototypes.btf',discovered,discovered,w/'repeat.def'],capture_output=True,text=True,check=True)
  assert json.loads(repeat.stdout)['appended_prototypes']==0
  assert (w/'repeat.btf').read_bytes()==(w/'prototypes.btf').read_bytes()
  assert (w/'repeat.def').read_bytes()==(w/'out.def').read_bytes()
  print('discovery retained BTF PASS idempotent registration')
  for name,reason in [('null','NULL initial target has no prototype witness'),
      ('missing','missing unique static-call key'),
      ('expired_key','invalid live static-call key storage'),
      ('expired_target','source trampoline and initial target ABI differ or are unavailable'),
      ('expired_trampoline','missing unique live static-call trampoline')]:
   x=rows['__SCT__'+name];assert x['status']=='failed' and x['reason']==reason,x
   print('discovery refusal PASS '+name)
  for name,witness in [('run','real_run'),('buffer','real_buffer')]:
   x=rows['__SCT__'+name];assert x['status']=='selected' and x['field']==witness,x
   assert 'NATIVE_STATIC_CALL(__ebpfos_bound_'+name+', __SCT__'+name+', BTF_FUNC, '+witness+', KF_DESTRUCTIVE)' in (w/'out.def').read_text()
   print('discovery original prototype PASS '+name)
  assert rows['__SCT__buffer']['call_abi_preview']=='void-pointer extent has no BTF contract'
  # A generic return-zero target does not carry the static-call interface.
  ret0=w/'ret0.c';ret0.write_text(discovery.read_text()+'''
long return_zero(void) {return 0;}
extern long __SCT__ret0(long);
void *keep_ret0=__SCT__ret0;
struct static_call_key __SCK__ret0={return_zero,0};
asm(".globl __SCT__ret0\\n.type __SCT__ret0,@function\\n.set __SCT__ret0,return_zero");
''')
  subprocess.run(['clang-18','-g','-O0','-fno-pie','-no-pie',ret0,'-o',w/'ret0'],check=True)
  subprocess.run(['clang-18','-g','-O0','-emit-llvm','-c',ret0,'-o',w/'ret0.bc'],check=True)
  subprocess.run([a.pahole.resolve(),'-J','--btf_features=var,global_var',w/'ret0'],check=True)
  q=subprocess.run([a.selector.resolve(),'--discover-static-prototypes','--register-static-prototypes',
      '--static-source-ir',w/'ret0.bc',w/'plan.md',w/'base.def',w/'capture.c',w/'ret0',w/'ret0',w/'ret0',w/'out.def'],capture_output=True,text=True,check=True)
  x=next(x for x in json.loads(q.stdout)['entries']if x['function']=='__SCT__ret0')
  assert x['status']=='failed' and x['reason']=='source trampoline and initial target ABI differ or are unavailable',x
  print('discovery source ABI refusal PASS ret0')
  # Original source __typeof__ records provide declarations even when an
  # assembler symbol has no FUNC or a static-call key starts at NULL.
  for name,member,accepted,reason in [
      ('run','__typeof__(&real_run) fn',True,None),
      ('run','unsigned fn',False,'missing unique original FUNC prototype'),
      ('missing_alias','__typeof__(&real_run) fn',False,'missing original executable symbol')]:
   capture=w/'prototype.c';capture.write_text(c.read_text()+
       'struct ebpfos_native_proto_'+name+' { '+member+'; };\n'+
       'struct ebpfos_native_proto_'+name+' retained;\n')
   captured=w/'prototype.o'
   subprocess.run(['clang-18','-g','-O0','-c',capture,'-o',captured],check=True)
   subprocess.run([a.pahole.resolve(),'-J','--btf_features=var,global_var',captured],check=True)
   (w/'plan.md').write_text('## Entries\n| `'+name+'` |\nWK extends\n')
   q=subprocess.run([a.selector.resolve(),w/'plan.md',w/'base.def',w/'capture.c',o,o,o,w/'out.def',captured],capture_output=True,text=True,check=True)
   x=json.loads(q.stdout)['entries'][0];assert (x['status']=='selected')==accepted,x
   if accepted:assert x['source_prototype_record'] and 'NATIVE_PROTOTYPE('+name+')' not in (w/'out.def').read_text(),x
   else:assert x['reason']==reason,x
   print('source record PASS '+name+' '+str(accepted))
if __name__=='__main__':main()
