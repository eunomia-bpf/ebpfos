#!/usr/bin/env python3
"""Host decoder/address diagnostics; execution and admission require the KVM control."""
import argparse,json,os,re,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser();p.add_argument('--plugin',type=Path,required=True);p.add_argument('--btf',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 cases=[]
 for width in (8,16,32,64):
  for op in ('inc','dec','add','sub','and','or','xor'):
   cases.append((f'{op}{width}',width,op,'',None,'q' if width==8 else 'r',1))
 cases += [('byte_zero',8,'dec','z',None,'q',1),('half_sign',16,'dec','s',None,'r',1),
           ('zero',32,'dec','z',None,'r',1),('sign',64,'dec','s',None,'r',1),
           ('wide_re',64,'add','',None,'re',1),('wide_e',64,'add','',None,'e',0),
           ('lock',64,'add','',None,'r',0),('fs',64,'inc','',None,'r',0),
           ('two_instructions',64,'inc','',None,'r',0),('carry',64,'dec','c',None,'r',0),
           ('boolean_index',64,'add','','!!amount','re',1),
           ('source_select',64,'add','','amount ? 7 : 1','re',1),
           ('nested_select',64,'add','','(amount & 1) ? ((amount & 2) ? 2 : 3) : 4','re',1),
           ('nested_unknown',64,'add','','(amount & 1) ? ((amount & 2) ? 2 : amount) : 4','re',1),
           ('nested_outside',64,'add','','(amount & 1) ? ((amount & 2) ? 2 : 10) : 4','re',1),
           ('unchecked_index',64,'add','','amount','re',1),
           ('bounded_mask',64,'add','','amount & 7','re',1),
           ('duplicate_address',64,'add','','amount','re',1),
           ('different_address',64,'add','','amount','re',0),
           ('distinct_volatile_indices',64,'add','','cpu_index','re',0)]
 cases += [('logical_zero',32,'xor','z',None,'r',1),
           ('logical_sign',64,'or','s',None,'r',1),
           ('logical_immediate',64,'and','',None,'e',1),
           ('logical_carry',64,'and','c',None,'r',0),
           ('literal_and8',8,'and','',None,'q',1),
           ('literal_and16',16,'and','',None,'r',1)]
 rows=[]
 for name,width,op,flag,index,constraint,expected in cases:
  integer={8:'unsigned char',16:'unsigned short',32:'unsigned',64:'unsigned long'}[width];expr='kernel_cpustat.cpustat['+(index or '0')+']'
  if width<64:expr='*('+integer+' *)&'+expr
  memory=expr;opcode=op+{8:'b',16:'w',32:'l',64:'q'}[width];operand='%1,' if op in ('add','sub','and','or','xor') else ''
  asm=opcode+' '+operand+'%%'+('fs' if name=='fs' else 'gs')+':%0'
  if name=='lock':asm='lock '+asm
  if name=='two_instructions':asm+='; '+opcode+' %%gs:%0'
  inputs=f':"{constraint}"(({integer})'+('0x80000000UL' if name.startswith('wide_') else '-2147483648' if name=='logical_immediate' else 'amount')+')' if operand else ':'
  if name in ('duplicate_address','different_address','distinct_volatile_indices'):
   duplicate=memory if name!='different_address' else 'kernel_cpustat.cpustat[amount+1]'
   inputs+=f',"m"({duplicate})'
  if name.startswith('literal_'):
   asm=asm.replace('%1,','$'+str(-128 if width==8 else -32768)+',');inputs=':'
  if flag:
   if operand:asm=asm.replace('%1,','%2,')
   outputs=f'"=m"({memory}),"=@cc{flag}"(answer)'
  else:outputs=f'"=m"({memory})'
  source=('typedef unsigned long long __u64; typedef __u64 u64;\n'
          'struct kernel_cpustat { u64 cpustat[10]; };\n'
          'struct kernel_cpustat kernel_cpustat __attribute__((section(".data..percpu")));\n'
          'volatile unsigned long cpu_index;\n'
          'unsigned char update(unsigned long amount) { unsigned char answer=0;\n'
          f'asm volatile("{asm}":{outputs}{inputs}:"memory","cc");return answer;}}\n')
  c=a.out/(name+'.c');bc=a.out/(name+'.bc');lower=a.out/(name+'-lower.bc');c.write_text(source)
  commands=[['clang-18','-O0','-Xclang','-disable-O0-optnone','-g','-emit-llvm','-c',str(c),'-o',str(bc)],
            ['opt-18','-passes=mem2reg,verify',str(bc),'-o',str(bc)]] if name in ('duplicate_address','different_address','distinct_volatile_indices') else [
            ['clang-18','-O2','-g','-emit-llvm','-c',str(c),'-o',str(bc)]]
  commands.append(['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-koperation-bindings,verify',str(bc),'-o',str(lower)])
  log=b''
  for command in commands:
   r=subprocess.run(command,capture_output=True,env=dict(os.environ,EBPFOS_TYPE_BTF=str(a.btf.resolve())));log+=json.dumps(dict(argv=command,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr
   (a.out/(name+'.log')).write_bytes(log)
   if r.returncode:raise RuntimeError(name+': '+r.stderr.decode())
  match=re.search(rb'U_GS_LOCAL_ARITHMETIC sites=(\d+)',log);sites=int(match[1]) if match else -1
  ir=subprocess.check_output(['llvm-dis-18',str(lower),'-o','-']);(a.out/(name+'.ll')).write_bytes(ir)
  count=sum(b'!ebpfos.koperation.percpu-rmw' in line for line in ir.splitlines())
  finite=name in ('boolean_index','source_select','nested_select')
  wanted_calls=3 if name=='nested_select' else 2 if finite else expected
  assert sites==expected and count==wanted_calls,(name,sites,count,expected)
  if finite:assert b'br i1' in ir
  if index and expected:assert b'@llvm.assume' not in ir
  if index and expected and not finite:
   # Compilation preserves the variable address; no source bound is invented.
   assert b'getelementptr i8' in ir and b'br i1' not in ir, (name,ir)
  rows.append(dict(case=name,source_sites=sites,operations=count,expected=expected,llvm_verified=True))
 (a.out/'summary.json').write_text(json.dumps(rows,indent=2));print('ARITH_HOST cases='+str(len(rows)))
if __name__=='__main__':main()
