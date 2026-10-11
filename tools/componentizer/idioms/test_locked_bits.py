#!/usr/bin/env python3
"""Decoded subword LOCK AND/OR/XOR: width, side effects and field footprints."""
import argparse,csv,json,os,subprocess
from pathlib import Path
def main():
 p=argparse.ArgumentParser();p.add_argument('--bindings',type=Path,required=True);p.add_argument('--field-tool',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 commands=[];checks=[]
 def run(name,argv,env=None):
  argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,env=env);(a.out/(name+'.log')).write_bytes(r.stdout+r.stderr);commands.append(dict(name=name,argv=argv,rc=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2));r.check_returncode()
 prefix='typedef unsigned char u8;typedef unsigned short u16;typedef unsigned u32;struct sample { u32 before;u8 byte,neighbor;u16 half;u32 after; };struct sample sample;\n'
 ref=prefix;source=prefix
 for width,field,suffix in ((8,'byte','b'),(16,'half','w')):
  for op in ('and','or','xor'):
   ref+=f'u32 bpf_ebpfos_kop_locked_{op}{width}(u{width} *p,u32 n){{return 0;}}\n'
   for form in ('immediate','register'):
    name=f'{op}{width}_{form}';mask='-9' if op=='and' else '8'
    parameter='u32 value' if form=='register' else 'void'
    value='value' if form=='register' else mask
    source+=f'void {name}({parameter}){{ asm volatile("lock {op}{suffix} %1,%0":"+m"(sample.{field}):"'+('q' if width==8 else 'r')+'"('+f'(u{width})({value})'+'));}\n'
   source+=f'void linux_{op}{width}(void){{asm volatile(".pushsection .smp_locks,\\\"a\\\"\\n.balign 4\\n.long 671f-.\\n.popsection\\n671: lock {op}{suffix} %{suffix}1,%0":"=m"(sample.{field}):"i"((u32){mask}),"m"(sample.{field}));}}\n'
 source+='void gs(void){asm volatile("lock orb $1,%%gs:%0":"+m"(sample.byte));}\n'
 source+='void extra(void){asm volatile("lock orb %1,%0;lock orb %1,%0":"+m"(sample.byte):"i"(8));}\n'
 source+='void flags(void){unsigned char z;asm volatile("lock orb %2,%0":"+m"(sample.byte),"=@ccz"(z):"i"(8));}\n'
 source+='void flags_xor(void){unsigned char z;asm volatile("lock xorb %2,%0":"+m"(sample.byte),"=@ccz"(z):"i"(8));}\n'
 for width,field,suffix in ((8,"byte","b"),(16,"half","w")):
  for flag in ("s","ns"):
   source+=f'u8 sign_{width}_{flag}(u32 mask){{u8 result;asm volatile("lock xor{suffix} %{suffix}2,%1":"=@cc{flag}"(result),"+m"(sample.{field}):"r"(mask));return result;}}\n'
 source+='void unlocked_xor(void){asm volatile("xorb %1,%0":"+m"(sample.byte):"i"(8));}\n'
 source+='void mismatch(void){asm volatile("lock orw %1,%0":"+m"(sample.byte):"i"(8));}\n'
 for width,field,suffix in ((8,'byte','b'),(16,'half','w')):
  source+=f'void literal_{width}(void){{asm volatile("lock xor{suffix} $0,%0":"+m"(sample.{field}));}}\n'
  source+=f'u8 literal_ns_{width}(void){{u8 result;asm volatile("lock xor{suffix} $-1,%0":"+m"(sample.{field}),"=@ccns"(result));return result;}}\n'
 # Record type stays the same; field output permissions come from source.
 for name,text,target in [('reference',ref,'bpf'),('source',source,'x86_64-linux-gnu')]:
  (a.out/(name+'.c')).write_text(text);argv=['clang-18','-target',target,'-O1','-g','-c',a.out/(name+'.c'),'-o',a.out/(name+('.o' if name=='reference' else '.bc'))]
  if name=='source':argv.insert(1,'-emit-llvm')
  run(name,argv)
 env={**os.environ,'EBPFOS_TYPE_BTF':str((a.out/'reference.o').resolve())}
 args=['opt-18','-load-pass-plugin='+str(a.bindings.resolve()),'-passes=ebpfos-koperation-bindings,verify']
 run('lower',args+[a.out/'source.bc','-o',a.out/'lower.bc'],env);run('disassemble',['llvm-dis-18',a.out/'lower.bc','-o',a.out/'lower.ll']);s=(a.out/'lower.ll').read_text()
 for width in (8,16):
  for op in ('and','or','xor'):
   for name in (f'{op}{width}_immediate',f'{op}{width}_register',f'linux_{op}{width}'):
    body=s.split('@'+name+'(',1)[1].split('\n}',1)[0];assert 'lock ' not in body and '!ebpfos.koperation.memory' in body,body;checks.append(dict(case=name,passed=1))
 for width in (8,16):
  for flag in ('s','ns'):
   body=s.split('@sign_'+str(width)+'_'+flag+'(',1)[1].split('\n}',1)[0];assert 'lock ' not in body and '!ebpfos.koperation.memory' in body,body;checks.append(dict(case=f'sign-{width}-{flag}',passed=1))
 for width in (8,16):
  for stem in ('literal_','literal_ns_'):
   body=s.split('@'+stem+str(width)+'(',1)[1].split('\n}',1)[0];assert 'lock ' not in body and '!ebpfos.koperation.memory' in body,body;checks.append(dict(case=stem+str(width),passed=1))
 for name in ('gs','extra','flags','flags_xor','unlocked_xor','mismatch'):
  body=s.split('@'+name+'(',1)[1].split('\n}',1)[0];assert 'asm sideeffect' in body and '!ebpfos.koperation.memory' not in body,body;checks.append(dict(case='refuse-'+name,passed=1))
 run('authority',[a.field_tool.resolve(),'--input',a.out/'lower.bc','--btf',a.out/'reference.o','--table',a.out/'fields.tsv','--load-table',a.out/'load.tsv','--report',a.out/'sites.tsv'])
 sites=list(csv.DictReader((a.out/'sites.tsv').open(),delimiter='\t'));assert len(sites)==26 and all(r['atomic']=='1' and r['size'] in ('1','2') for r in sites),sites;checks.append(dict(case='exact-write-spans',passed=1))
 run('repeat',args+[a.out/'lower.bc','-o',a.out/'repeat.bc'],env);run('repeat-compare',['llvm-diff-18',a.out/'lower.bc',a.out/'repeat.bc']);checks.append(dict(case='idempotent',passed=1))
 (a.out/'checks.json').write_text(json.dumps(checks,indent=2));print(json.dumps(dict(checks=len(checks),passed=len(checks))))
if __name__=='__main__':main()
