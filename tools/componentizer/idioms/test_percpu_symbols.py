from tests.compiler.ir import assert_same_ir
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
 for name,condition in [('selected_zero','bits==0'),('selected_nonzero','bits!=0'),('selected_swapped','0==bits'),('selected_ordered','bits<16'),('selected_other','bits==16')]:
  source+=f'word {name}(void) {{ word off; asm volatile("movq %%gs:%1,%0":"=r"(off):"m"(this_cpu_off)); word bits=(word)&cpu_sample+off; word result=((volatile struct sample *)bits)->count; return result+({condition}); }}\n'
 source+='word selected_bits(void) { word off; asm volatile("movq %%gs:%1,%0":"=r"(off):"m"(this_cpu_off)); word bits=(word)&cpu_sample+off; return ((volatile struct sample *)bits)->count+bits; }\n'
 source+='word shared_delta(void) { word off; asm volatile("movq %%gs:%1,%0":"=r"(off):"m"(this_cpu_off)); return ((struct sample *)((word)&cpu_sample+off))->count+((struct sample *)((word)&cpu_other+off))->count; }\n'
 source+='word shared_bits(void) { word off; asm volatile("movq %%gs:%1,%0":"=r"(off):"m"(this_cpu_off)); return off+((struct sample *)((word)&cpu_sample+off))->count+((struct sample *)((word)&cpu_other+off))->count; }\n'
 source+='extern void migrate(void); word delayed_shared(void) { word off; asm volatile("movq %%gs:%1,%0":"=r"(off):"m"(this_cpu_off)); word a=((struct sample *)((word)&cpu_sample+off))->count; migrate(); return a+((struct sample *)((word)&cpu_other+off))->count; }\n'
 source+='word template_address(void) { return (word)&cpu_sample.full; }\n'
 source+='unsigned int template_read(void) { return cpu_sample.count; }\n'
 (a.out/'source.c').write_text(source);run('source',['clang-18','-O2','-g','-fno-delete-null-pointer-checks','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
 env={**os.environ,'EBPFOS_TYPE_BTF':str((a.out/'native.o').resolve())}
 args=['opt-18','-load-pass-plugin='+str(a.bindings.resolve()),'-load-pass-plugin='+str(a.assembly.resolve())]
 run('lower',args+['-passes=ebpfos-koperation-bindings,p-x86-lower,verify',a.out/'source.bc','-o',a.out/'lowered.bc'],env)
 run('disassemble',['llvm-dis-18',a.out/'lowered.bc','-o',a.out/'lowered.ll']);text=(a.out/'lowered.ll').read_text()
 assert '!{!"current_task", i32 ' in text
 checks=[]
 for name in ('read8','read16','read32','read64','task_read','source_offset'):
  body=text.split('@'+name+'(',1)[1].split('\n}',1)[0];assert '.byte' in body and '%gs:' not in body,name;checks.append(dict(case=name,passed=True))
 for name in ('out_of_bounds','store'):
  body=text.split('@'+name+'(',1)[1].split('\n}',1)[0];assert '%gs:' in body,name;checks.append(dict(case=name,passed=True))
 selected=text.split('@selected(',1)[1].split('\n}',1)[0]
 assert 'inttoptr (i64 154 to ptr)' in selected and '%gs:' not in selected and '.byte' not in selected
 checks.append(dict(case='selection-at-source-read',passed=True))
 for name in ('selected_zero','selected_nonzero','selected_swapped'):
  body=text.split('@'+name+'(',1)[1].split('\n}',1)[0]
  assert body.count('inttoptr (i64 154 to ptr)')==1 and '.byte' not in body and 'inttoptr i64' not in body,name
  assert 'icmp ' in body and 'ptr ' in body and 'null' in body,name
  checks.append(dict(case='source-null-test-'+name,passed=True))
 for name in ('selected_ordered','selected_other','selected_bits'):
  body=text.split('@'+name+'(',1)[1].split('\n}',1)[0]
  assert 'inttoptr (i64 154 to ptr)' not in body and 'inttoptr i64' in body,name
  checks.append(dict(case='numeric-address-use-refused-'+name,passed=True))
 shared=text.split('@shared_delta(',1)[1].split('\n}',1)[0]
 assert 'inttoptr (i64 154 to ptr)' not in shared and shared.count('inttoptr i64')==2
 checks.append(dict(case='shared-delta-not-reselected',passed=True))
 assert '.ksyms' in text and '__ebpfos_percpu_' not in text
 # DECLARE_PER_CPU supplies an external slot. Its initializer is unrelated
 # to selecting the current instance of a matching native template object.
 (a.out/'external.c').write_text(source.replace('word this_cpu_off __attribute__','extern word this_cpu_off __attribute__'))
 run('external-source',['clang-18','-O2','-g','-fno-delete-null-pointer-checks','-emit-llvm','-c',a.out/'external.c','-o',a.out/'external.bc'])
 run('external-lower',args+['-passes=ebpfos-koperation-bindings,p-x86-lower,verify',a.out/'external.bc','-o',a.out/'external-lowered.bc'],env)
 run('external-dis',['llvm-dis-18',a.out/'external-lowered.bc','-o',a.out/'external-lowered.ll'])
 external=(a.out/'external-lowered.ll').read_text().split('@selected(',1)[1].split('\n}',1)[0]
 assert external.count('inttoptr (i64 154 to ptr)')==1 and 'inttoptr i64' not in external
 checks.append(dict(case='external-offset-slot-selects-native-template',passed=True))
 run('repeat',args+['-passes=ebpfos-koperation-bindings,p-x86-lower,verify',a.out/'lowered.bc','-o',a.out/'repeat.bc'],env)
 assert assert_same_ir(a.out/'lowered.bc', a.out/'repeat.bc') is None;checks.append(dict(case='repeat-identical',passed=True))
 # The same source spelling cannot authorize a different native layout.
 (a.out/'mismatch.c').write_text(native.replace('unsigned int count; word full','word count; unsigned int full'))
 run('mismatch-native',['clang-18','-target','bpf','-O2','-g','-c',a.out/'mismatch.c','-o',a.out/'mismatch.o'])
 run('mismatch',args+['-passes=ebpfos-koperation-bindings,p-x86-lower,verify',a.out/'source.bc','-o',a.out/'mismatch.bc'],{**env,'EBPFOS_TYPE_BTF':str((a.out/'mismatch.o').resolve())})
 run('mismatch-dis',['llvm-dis-18',a.out/'mismatch.bc','-o',a.out/'mismatch.ll']);text=(a.out/'mismatch.ll').read_text()
 for name in ('read8','read16','read32','read64'):
  assert '%gs:' in text.split('@'+name+'(',1)[1].split('\n}',1)[0],name
 checks.append(dict(case='native-layout-mismatch-refused',passed=True))
 # The GS slot stores one pointer. Its unused target can be incomplete;
 # matching the complete target at this point would reject valid producers.
 # Wrong nominal targets and stores still need their original obligations.
 for label,target,lowered in [('forward','struct task_struct',True),
                              ('different-target','struct other_task',False),
                              ('untyped-target','void',False)]:
  unit=f'''typedef unsigned long word; {target} *current_task
    __attribute__((section(".data..percpu")));
    word task_address(void) {{ word p;
      asm("movq %%gs:%a1,%0":"=r"(p):"i"(&current_task)); return p; }}
    void task_store(void) {{
      asm volatile("movq $0,%%gs:%0":"=m"(current_task)); }}
  '''
  (a.out/(label+'.c')).write_text(unit)
  run(label+'-source',['clang-18','-O2','-g','-emit-llvm','-c',a.out/(label+'.c'),'-o',a.out/(label+'.bc')])
  run(label+'-lower',args+['-passes=ebpfos-koperation-bindings,p-x86-lower,verify',a.out/(label+'.bc'),'-o',a.out/(label+'-lowered.bc')],env)
  run(label+'-dis',['llvm-dis-18',a.out/(label+'-lowered.bc'),'-o',a.out/(label+'-lowered.ll')])
  text=(a.out/(label+'-lowered.ll')).read_text()
  body=text.split('@task_address(',1)[1].split('\n}',1)[0]
  assert ('.byte' in body and '%gs:' not in body)==lowered,label
  assert '%gs:' in text.split('@task_store(',1)[1].split('\n}',1)[0],label
  checks.append(dict(case='pointer-slot-'+label,passed=True))
 # The native section view must also own ordinary template addresses. Keeping
 # a source initializer here would silently allocate private BPF map storage.
 area_native=native.replace('section(".data..percpu")','section(".data")')
 area_native+='struct __percpu_layout { struct sample cpu_sample; struct sample cpu_other; word this_cpu_off; struct task_struct *current_task; }; struct __percpu_layout __percpu_area __attribute__((section(".data..percpu")));\n'
 (a.out/'area-native.c').write_text(area_native)
 run('area-native',['clang-18','-target','bpf','-O2','-g','-c',a.out/'area-native.c','-o',a.out/'area-native.o'])
 # Clang's relocatable BTF leaves DATASEC sizes/offsets for libbpf to resolve
 # from the ELF. Feed that actual section layout to the image binding pass.
 (a.out/'area-layout.c').write_text('''#include <bpf/libbpf.h>
#include <bpf/btf.h>
#include <stdio.h>
int main(int argc,char **argv) { struct bpf_object *o=bpf_object__open_file(argv[1],0); if(libbpf_get_error(o))return 1; unsigned n; const void *p=btf__raw_data(bpf_object__btf(o),&n); FILE *f=fopen(argv[2],"wb"); if(!f)return 2; int ok=fwrite(p,1,n,f)==n; fclose(f); bpf_object__close(o); return !ok; }
''')
 root=Path(__file__).resolve().parents[3]
 run('area-layout-tool',['cc','-I',root/'kernel/tools/lib','-I',root/'kernel/tools/include',a.out/'area-layout.c','-l:libbpf.so.1','-lelf','-lz','-o',a.out/'area-layout'])
 run('area-layout',[a.out/'area-layout',a.out/'area-native.o',a.out/'area-native.btf'])
 area_env={**env,'EBPFOS_TYPE_BTF':str((a.out/'area-native.btf').resolve())}
 area_passes='ebpfos-koperation-bindings,p-x86-lower,p-x86-memory-lower,verify'
 run('area-lower',args+['-passes='+area_passes,a.out/'source.bc','-o',a.out/'area.bc'],area_env)
 run('area-dis',['llvm-dis-18',a.out/'area.bc','-o',a.out/'area.ll'])
 area_text=(a.out/'area.ll').read_text()
 for name in ('template_address','template_read'):
  body=area_text.split('@'+name+'(',1)[1].split('\n}',1)[0]
  assert '@__percpu_area' in body and '@cpu_sample' not in body and '@cpu_other' not in body,name
  assert 'inttoptr (i64 154 to ptr)' not in body,name
 for name in ('shared_delta','delayed_shared'):
  body=area_text.split('@'+name+'(',1)[1].split('\n}',1)[0]
  assert body.count('inttoptr (i64 154 to ptr)')==1 and '@__percpu_area' in body,name
  assert 'inttoptr i64' not in body and '.byte' not in body,name
  if name=='delayed_shared':assert body.index('inttoptr (i64 154 to ptr)')<body.index('@migrate(')
  checks.append(dict(case='single-source-cpu-snapshot-'+name,passed=True))
 body=area_text.split('@shared_bits(',1)[1].split('\n}',1)[0]
 assert 'inttoptr (i64 154 to ptr)' not in body and 'inttoptr i64' in body
 assert '%gs:' in body or '.byte' in body
 checks.append(dict(case='numeric-offset-use-keeps-source-read',passed=True))
 checks.append(dict(case='ordinary-address-uses-native-section-not-map',passed=True))
 assert '@cpu_sample = external ' in area_text and '@cpu_other = external ' in area_text
 assert 'getelementptr inbounds (%struct.sample, ptr @__percpu_area, i64 0, i32 1)' in area_text
 assert 'getelementptr (i8, ptr @__percpu_area, i64 16)' in area_text
 checks.append(dict(case='source-initializers-retired-exact-field-offset',passed=True))
 run('area-repeat',args+['-passes='+area_passes,a.out/'area.bc','-o',a.out/'area-repeat.bc'],area_env)
 assert assert_same_ir(a.out/'area.bc', a.out/'area-repeat.bc') is None
 checks.append(dict(case='native-section-address-repeat-identical',passed=True))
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
