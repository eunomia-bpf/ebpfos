#!/usr/bin/env python3
"""Original-symbol identity, GS widths, bounds, and producer retention."""
import argparse,csv,json,os,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser();p.add_argument('--bindings',type=Path,required=True);p.add_argument('--assembly',type=Path,required=True);p.add_argument('--field-tool',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 calls=[]
 def run(label,args,env=None):
  args=list(map(str,args));r=subprocess.run(args,text=True,capture_output=True,env=env);(a.out/(label+'.log')).write_text(r.stdout+r.stderr);calls.append(dict(label=label,argv=args,rc=r.returncode));(a.out/'commands.json').write_text(json.dumps(calls,indent=2));r.check_returncode();return r.stdout+r.stderr
 common='typedef unsigned long word; struct sample { unsigned int count; word full; }; struct sample cpu_sample __attribute__((section(".data..percpu"))); struct sample cpu_other __attribute__((section(".data..percpu"))); word this_cpu_off __attribute__((section(".data..percpu")));\n'
 native=common+'struct task_struct { word field; }; struct task_struct *current_task __attribute__((section(".data..percpu")));\n'
 for w in (8,16,32,64):native+=f'word bpf_ebpfos_kop_percpu_read{w}(void *p) {{ return 0; }}\n'
 native+='struct task_struct *bpf_ebpfos_kop_current_task(void) { return current_task; }\n'
 (a.out/'native.c').write_text(native);run('native',['clang-18','-target','bpf','-O2','-g','-c',a.out/'native.c','-o',a.out/'native.o'])
 source=common+'struct task_struct { word field; }; struct task_struct *current_task __attribute__((section(".data..percpu")));\n'
 for w,suffix in ((8,'b'),(16,'w'),(32,'l'),(64,'q')):
  t={8:'unsigned char',16:'unsigned short',32:'unsigned int',64:'word'}[w];addr='&cpu_sample.full' if w==64 else '&cpu_sample.count';source+=f'{t} read{w}(void) {{ {t} n; asm volatile("mov{suffix} %%gs:%1,%0":"=r"(n):"m"(*({t} *){addr})); return n; }}\n'
 source+='word task_read(void) { word p; asm("movq %%gs:%a1,%0":"=r"(p):"i"(&current_task)); return ((struct task_struct *)p)->field; }\n'
 source+='word out_of_bounds(void) { word p; asm("movq %%gs:%1,%0":"=r"(p):"m"(*(word *)((char *)&cpu_sample+16))); return p; }\n'
 source+='void store(void) { asm volatile("movl $7,%%gs:%0":"=m"(cpu_sample.count)); }\n'
 source+='word source_offset(void) { word p; asm volatile("movq %%gs:%1,%0":"=r"(p):"m"(cpu_sample.full)); return p; }\n'
 source+='word selected(void) { word off; asm volatile("movq %%gs:%1,%0":"=r"(off):"m"(this_cpu_off)); return ((struct sample *)((word)&cpu_sample+off))->count; }\n'
 source+='word shared_delta(void) { word off; asm volatile("movq %%gs:%1,%0":"=r"(off):"m"(this_cpu_off)); return ((struct sample *)((word)&cpu_sample+off))->count+((struct sample *)((word)&cpu_other+off))->count; }\n'
 (a.out/'source.c').write_text(source);run('source',['clang-18','-O2','-g','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
 env={**os.environ,'EBPFOS_TYPE_BTF':str((a.out/'native.o').resolve())}
 args=['opt-18','-load-pass-plugin='+str(a.bindings.resolve()),'-load-pass-plugin='+str(a.assembly.resolve())]
 run('lower',args+['-passes=ebpfos-koperation-bindings,p-x86-lower,verify',a.out/'source.bc','-o',a.out/'lowered.bc'],env)
 run('disassemble',['llvm-dis-18',a.out/'lowered.bc','-o',a.out/'lowered.ll']);text=(a.out/'lowered.ll').read_text()
 checks=[]
 for name in ('read8','read16','read32','read64','task_read','source_offset'):
  body=text.split('@'+name+'(',1)[1].split('\n}',1)[0];assert '.byte' in body and '%gs:' not in body,name;checks.append(dict(case=name,passed=True))
 for name in ('out_of_bounds','store'):
  body=text.split('@'+name+'(',1)[1].split('\n}',1)[0];assert '%gs:' in body,name;checks.append(dict(case=name,passed=True))
 selected=text.split('@selected(',1)[1].split('\n}',1)[0]
 assert 'inttoptr (i64 154 to ptr)' in selected and '%gs:' not in selected and '.byte' not in selected
 checks.append(dict(case='selection-at-source-read',passed=True))
 shared=text.split('@shared_delta(',1)[1].split('\n}',1)[0]
 assert 'inttoptr (i64 154 to ptr)' not in shared and shared.count('inttoptr i64')==2
 checks.append(dict(case='shared-delta-not-reselected',passed=True))
 assert '.ksyms' in text and '__ebpfos_percpu_' not in text
 run('repeat',args+['-passes=ebpfos-koperation-bindings,p-x86-lower,verify',a.out/'lowered.bc','-o',a.out/'repeat.bc'],env)
 assert (a.out/'lowered.bc').read_bytes()==(a.out/'repeat.bc').read_bytes();checks.append(dict(case='repeat-identical',passed=True))
 # The same source spelling cannot authorize a different native layout.
 (a.out/'mismatch.c').write_text(native.replace('unsigned int count; word full','word count; unsigned int full'))
 run('mismatch-native',['clang-18','-target','bpf','-O2','-g','-c',a.out/'mismatch.c','-o',a.out/'mismatch.o'])
 run('mismatch',args+['-passes=ebpfos-koperation-bindings,p-x86-lower,verify',a.out/'source.bc','-o',a.out/'mismatch.bc'],{**env,'EBPFOS_TYPE_BTF':str((a.out/'mismatch.o').resolve())})
 run('mismatch-dis',['llvm-dis-18',a.out/'mismatch.bc','-o',a.out/'mismatch.ll']);text=(a.out/'mismatch.ll').read_text()
 for name in ('read8','read16','read32','read64'):
  assert '%gs:' in text.split('@'+name+'(',1)[1].split('\n}',1)[0],name
 checks.append(dict(case='native-layout-mismatch-refused',passed=True))
 if a.field_tool:
  fields=common+'struct sample missing __attribute__((section(".data..percpu")));\n'
  fields+='void write_selected(void) { struct sample *p=((void *(*)(void *))154)(&cpu_sample); p->count=7; }\n'
  fields+='void write_missing(void) { struct sample *p=((void *(*)(void *))154)(&missing); p->count=7; }\n'
  fields+='void write_shifted(void) { struct sample *p=((void *(*)(void *))154)((char *)&cpu_sample+4); p->count=7; }\n'
  fields+='void write_scalar(void) { word *p=((void *(*)(void *))154)(&this_cpu_off); *p=7; }\n'
  (a.out/'fields.c').write_text(fields);run('fields-source',['clang-18','-O1','-g','-emit-llvm','-c',a.out/'fields.c','-o',a.out/'fields.bc'])
  run('field-authority',[a.field_tool.resolve(),'--input',a.out/'fields.bc','--btf',a.out/'native.o','--table',a.out/'scalar.tsv','--load-table',a.out/'authority.tsv','--report',a.out/'sites.tsv'])
  rows=list(csv.DictReader((a.out/'authority.tsv').open(),delimiter='\t'))
  assert len(rows)==1 and rows[0]['function']=='write_selected' and rows[0]['offset']=='0' and rows[0]['size']=='4',rows
  checks.append(dict(case='source-percpu-field-authority',passed=True))
  run('field-mismatch',[a.field_tool.resolve(),'--input',a.out/'fields.bc','--btf',a.out/'mismatch.o','--table',a.out/'mismatch-scalar.tsv','--load-table',a.out/'mismatch-authority.tsv','--report',a.out/'mismatch-sites.tsv'])
  assert not list(csv.DictReader((a.out/'mismatch-authority.tsv').open(),delimiter='\t'))
  checks.append(dict(case='field-authority-layout-mismatch-refused',passed=True))
 (a.out/'checks.json').write_text(json.dumps(checks,indent=2));print(json.dumps(dict(checks=len(checks),passed=len(checks))))
if __name__=='__main__':main()
