#!/usr/bin/env python3
"""Check decoded subword write declarations using a real original source unit."""
import argparse,csv,re,resource,subprocess,tempfile
from pathlib import Path

def main():
 resource.setrlimit(resource.RLIMIT_CORE,(0,0))
 p=argparse.ArgumentParser();p.add_argument('--tool',type=Path,required=True);p.add_argument('--input',type=Path,required=True);p.add_argument('--btf',type=Path,required=True);a=p.parse_args()
 original=subprocess.check_output(['llvm-dis-18',a.input,'-o','-'],text=True)
 call=next(l for l in original.splitlines() if 'asm sideeffect' in l and 'ebpfos.koperation.memory' in l)
 assert 'ptr %0, i32 2' in call
 pointer=call.replace('(ptr %0, i32 2)','(ptr %locked_pointer, i32 2)')
 variants={'original':(original,True),'scalar_interior':(original.replace(call,'  %locked_pointer = getelementptr inbounds i8, ptr %0, i64 1\n'+pointer),True),'pointer_leaf':(original.replace(call,'  %locked_pointer = getelementptr inbounds %struct.task_struct, ptr %0, i64 0, i32 96\n'+pointer),False),'unknown_instruction':(original.replace(call,call.replace('ebpfos.koperation.memory','unknown.memory').replace('ebpfos.koperation.func','unknown.func')),False)}
 # Attributes also carry the descriptor identity. Removing both records must
 # fall back to the ordinary unknown-instruction refusal.
 variants['unknown_instruction']=(variants['unknown_instruction'][0].replace('"ebpfos.koperation.func"=','"unknown.func"='),False)
 with tempfile.TemporaryDirectory(prefix='rt-locked-contract-') as d:
  d=Path(d)
  for name,(text,accepted) in variants.items():
   source=d/(name+'.ll');source.write_text(text);output=d/(name+'.bc');table=d/(name+'.tsv')
   r=subprocess.run([a.tool.resolve(),'--input',source,'--out',output,'--report',table,'--btf',a.btf.resolve()],capture_output=True,text=True)
   assert (r.returncode==0)==accepted,(name,r.stderr)
   if accepted:
    rows=list(csv.DictReader(table.open(),delimiter='\t'));assert len(rows)==1,rows
    row=rows[0];assert row['function']=='recalc_sigpending_tsk' and row['bytes']=='1' and row['offset']==str(int(name=='scalar_interior')),row
    assert row['field']=='thread_info.flags',row
    after=subprocess.check_output(['llvm-dis-18',output,'-o','-'],text=True)
    # Only ABI/contract metadata changes; the emitted operation is preserved.
    before_asm=next(l for l in text.splitlines() if 'asm sideeffect' in l).split('asm sideeffect',1)[1].split(' #',1)[0]
    after_asm=next(l for l in after.splitlines() if 'asm sideeffect' in l).split('asm sideeffect',1)[1].split(' #',1)[0]
    assert before_asm==after_asm,name
   else:assert 'locked instruction has no exact scalar argument field' in r.stderr or 'closure has an unlifted instruction' in r.stderr,(name,r.stderr)
   print(name,'accepted' if accepted else 'refused')
 print('locked_write_contract_checks=4 failures=0')
if __name__=='__main__':main()
