#!/usr/bin/env python3
"""MC/address refusals; host diagnostics do not claim verifier admission."""
import argparse,json,os,subprocess
from pathlib import Path
def main():
 p=argparse.ArgumentParser();p.add_argument('--tools',type=Path,required=True);p.add_argument('--btf',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 rows=[]
 cases=[('byte',8,'0','gs','',1),('half',16,'0','gs','',1),('word',32,'0','gs','',1),('full',64,'0','gs','',1),
        ('source_choice',64,'amount ? 2 : 0','gs','',2),
        ('unchecked_index',64,'amount','gs','',0),
        ('fs',64,'0','fs','',0),('locked',64,'0','gs','lock ',0),
        ('loaded',64,'0','gs','',1),('scalar_address',64,'0','gs','',0)]
 for name,width,index,segment,prefix,expected in cases:
  integer={8:'unsigned char',16:'unsigned short',32:'unsigned',64:'unsigned long'}[width]
  memory='((unsigned long *)&ebpfos_percpu_store_sample)['+index+']'
  if name in ('byte','half','word'):memory='ebpfos_percpu_store_sample.'+name
  if name=='full':memory='ebpfos_percpu_store_sample.full'
  args='unsigned long amount'
  if name=='loaded':args+=', unsigned long *template';memory='template[1]'
  if name=='scalar_address':memory='*(unsigned long *)amount'
  # Use the existing family carrier's exact physical/source layout.
  source='struct ebpfos_percpu_store_sample { unsigned long before; unsigned char byte,neighbor; unsigned short half; unsigned word; unsigned long full,after; };\nstruct ebpfos_percpu_store_sample ebpfos_percpu_store_sample __attribute__((section(".data..percpu")));\n'
  source+=f'{integer} update({args}) {{ {integer} old=({integer})amount; asm volatile("{prefix}xadd'+{8:'b',16:'w',32:'l',64:'q'}[width]+f' %0,%%{segment}:%1":"+{"q" if width==8 else "r"}"(old),"+m"({memory}): :"memory","cc");return old;}}\n'
  c=a.out/(name+'.c');bc=a.out/(name+'.bc');out=a.out/(name+'-lower.bc');c.write_text(source)
  log=b''
  for cmd in [['clang-18','-O2','-g','-emit-llvm','-c',str(c),'-o',str(bc)],
              ['opt-18','-load-pass-plugin='+str(a.tools/'kop-bindings.so'),'-load-pass-plugin='+str(a.tools/'assembly.so'),'-passes=ebpfos-koperation-bindings,p-x86-lower,verify',str(bc),'-o',str(out)]]:
   r=subprocess.run(cmd,capture_output=True,env={**os.environ,'EBPFOS_TYPE_BTF':str(a.btf)});log+=json.dumps(dict(argv=cmd,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr
   (a.out/(name+'.log')).write_bytes(log);r.check_returncode()
  ir=subprocess.check_output(['llvm-dis-18',str(out),'-o','-']);count=sum(b'!ebpfos.koperation.percpu-rmw' in line for line in ir.splitlines())
  assert count==expected,(name,count,expected)
  if not expected:assert b'xadd' in ir and b'!ebpfos.koperation.percpu-rmw' not in ir
  assert b'@llvm.assume' not in ir
  rows.append(dict(case=name,operations=count,expected=expected,llvm_verified=True))
 (a.out/'summary.json').write_text(json.dumps(rows));print('XADD_HOST cases='+str(len(rows)))
if __name__=='__main__':main()
