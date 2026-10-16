#!/usr/bin/env python3
from pathlib import Path
import csv,subprocess,re,gzip,json
import argparse
parser=argparse.ArgumentParser(description="Decode retained JIT and native caller-path bytes; never invokes code")
parser.add_argument('--prefix',type=Path,required=True)
parser.add_argument('--native-elf',type=Path,required=True)
parser.add_argument('--kallsyms',type=Path,required=True)
parser.add_argument('--out',type=Path,required=True)
a=parser.parse_args();w=a.out.resolve();w.mkdir(parents=True,exist_ok=True);raw=w;elf=a.native_elf
records=list(csv.DictReader(Path(str(a.prefix)+'.functions.csv').open()));names=list(csv.DictReader(Path(str(a.prefix)+'.names.csv').open()));assert len(records)==len(names)
selected=['cputime_adjust','nr_running','nr_iowait','nr_context_switches','init_rt_rq','balance_push_set','sched_cpu_starting','prio_changed_stop','arch_cpu_idle_prepare','dl_clear_root_domain'];also=['task_cputime_adjusted','thread_group_cputime_adjusted','do_task_stat','show_stat','avg_vruntime','place_entity','_raw_spin_lock_irqsave','_raw_spin_unlock_irqrestore','_raw_spin_lock','_raw_spin_unlock','bpf_per_cpu_ptr','bpf_rdonly_cast','bpf_cast_to_kern_ctx','native_irq_disable','native_irq_enable']
syms={}
for line in a.kallsyms.read_text().splitlines():
 p=line.split()
 if len(p)>=3:syms[int(p[0],16)]=p[2]
for n,f in zip(names,records):syms[int(f['address'])]='JIT:'+n['source']
code=Path(str(a.prefix)+'.jit').read_bytes();allrows=[];calls=[]
for n,f in zip(names,records):
 name=n['source']
 if name not in selected and not name.startswith('__ebpfos_native_member_') and not any(name.startswith('__ebpfos_scalar_computation.'+x) for x in selected):continue
 start=int(f['offset']);body=code[start:start+int(f['length'])];(w/'body.bin').write_bytes(body)
 subprocess.run(['objcopy','-I','binary','-O','elf64-x86-64','-B','i386:x86-64',w/'body.bin',w/'body.o'],check=True,capture_output=True)
 result=subprocess.check_output(['objdump','-D','--no-show-raw-insn','--adjust-vma='+hex(int(f['address'])),w/'body.o'],text=True)
 (raw/(name+'.jit.disasm.gz')).write_bytes(gzip.compress(result.encode()));(w/(name+'.asm')).write_text(result)
 for line in result.splitlines():
  match=re.match(r'\s*([0-9a-f]+):\s*(\S+)\s*(.*)',line)
  if not match:continue
  addr,op,args=match.groups();args=re.sub(r' <_binary[^>]+>','',args);target=''
  if op.startswith('call') or op.startswith('jmp'):
   dest=re.match(r'([0-9a-f]+)',args)
   if dest:target=syms.get(int(dest[1],16),'')
   if target:calls.append(dict(function=name,address=addr,instruction=op+' '+args,target=target))
  allrows.append(dict(arm='jit',function=name,address=addr,opcode=op,operands=args,target=target))
also+=sorted({x['target'] for x in calls if x['target'] and not x['target'].startswith('JIT:')})
result=subprocess.check_output(['llvm-objdump-18','--no-show-raw-insn','--disassemble-symbols='+','.join(dict.fromkeys(selected+also)),elf],text=True);(raw/'native-call-path.disasm.gz').write_bytes(gzip.compress(result.encode()));(w/'native.asm').write_text(result)
name=''
for line in result.splitlines():
 m=re.match(r'([0-9a-f]+) <(.+)>:',line)
 if m:name=m[2];continue
 m=re.match(r'\s*([0-9a-f]+):\s*(\S+)\s*(.*)',line)
 if m:
  addr,op,args=m.groups();allrows.append(dict(arm='native',function=name,address=addr,opcode=op,operands=args,target=''))
with (w/'instructions.csv').open('w') as f:
 out=csv.DictWriter(f,fieldnames=['arm','function','address','opcode','operands','target'],lineterminator='\n');out.writeheader();out.writerows(allrows)
with (w/'calls.csv').open('w') as f:
 out=csv.DictWriter(f,fieldnames=['function','address','instruction','target'],lineterminator='\n');out.writeheader();out.writerows(calls)
print('instruction rows',len(allrows));print((w/'calls.csv').read_text())
