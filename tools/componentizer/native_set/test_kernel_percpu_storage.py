#!/usr/bin/env python3
"""Original CPU layout/selection compiler controls; no execution claim."""
import argparse,json,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser()
 for name in ('tool','encoder','pahole','out'):p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,args):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True)
  (a.out/(label+'.log')).write_text(r.stdout+r.stderr)
  commands.append(dict(argv=args,rc=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands))
  r.check_returncode();return r.stdout
 schema='typedef unsigned long word; struct sample { unsigned count; word full; };\n'
 native=schema+'''struct sample cpu_sample;
struct __percpu_layout { struct sample cpu_sample; };
struct __percpu_layout __percpu_area __attribute__((section(".data..percpu")));
word __per_cpu_offset[4] __attribute__((section(".data..ro_after_init")));
struct sample __attribute__((btf_type_tag("percpu"))) *cpu_handle=&__percpu_area.cpu_sample;
struct sample *ordinary=&cpu_sample;
int main(void){return 0;}
'''
 source=schema+'''struct sample cpu_sample __attribute__((section(".data..percpu")));
word __per_cpu_offset[4] __attribute__((section(".data..ro_after_init")));
struct sample __attribute__((btf_type_tag("percpu"))) *cpu_handle=&cpu_sample;
struct sample *ordinary=&cpu_sample;
unsigned remote(unsigned cpu){return ((struct sample *)((word)&cpu_sample+__per_cpu_offset[cpu]))->count;}
word field(unsigned cpu){return *(word *)((word)&cpu_sample.full+__per_cpu_offset[cpu]);}
word wide(word cpu){return ((struct sample *)((word)&cpu_sample+__per_cpu_offset[cpu]))->full;}
word bounded_wide(word cpu){return ((struct sample *)((word)&cpu_sample+__per_cpu_offset[cpu&3]))->full;}
word volatile_offset(unsigned cpu){return ((struct sample *)((word)&cpu_sample+((volatile word *)__per_cpu_offset)[cpu]))->full;}
word actual_field(unsigned cpu){return *(volatile word *)((word)&cpu_sample.full+__per_cpu_offset[cpu]);}
word dynamic(unsigned cpu){return ((struct sample *)((word)cpu_handle+__per_cpu_offset[cpu]))->full;}
word dynamic_volatile(unsigned cpu){struct sample *p=*(struct sample *volatile *)&cpu_handle;return ((struct sample *)((word)p+__per_cpu_offset[cpu]))->full;}
word ordinary_pointer(unsigned cpu){return ((struct sample *)((word)ordinary+__per_cpu_offset[cpu]))->full;}
'''
 def image(label,text):
  (a.out/(label+'.c')).write_text(text)
  run(label+'-cc',['clang-18','-g','-O0','-fno-pie','-no-pie','-Wl,--unique=.data..percpu','-Wl,--unique=.data..ro_after_init',a.out/(label+'.c'),'-o',a.out/(label+'.o')])
  run(label+'-btf',[a.pahole.resolve(),'-J','--btf_features=var,global_var,type_tag',a.out/(label+'.o')])
  run(label+'-raw',['llvm-objcopy-18','--dump-section=.BTF='+str(a.out/(label+'.btf')),a.out/(label+'.o'),a.out/(label+'-copy.o')])
  run(label+'-views',[a.encoder.resolve(),a.out/(label+'.o'),a.out/(label+'.btf'),'--typed-storage'])
 image('native',native)
 (a.out/'source.c').write_text(source)
 run('source',['clang-18','-target','bpf','-g','-O1','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
 def bind(label,btf):
  rows=json.loads(run(label,[a.tool.resolve(),a.out/'source.bc',btf,a.out/(label+'.bc'),'--require-bound']))
  text=run(label+'-dis',['llvm-dis-18',a.out/(label+'.bc'),'-o','-'])
  return rows,text
 rows,text=bind('bound',a.out/'native.btf')
 assert next(x for x in rows if x['status']=='original per-CPU storage')['selected_instances']==6,rows
 for name in ('remote','field','actual_field','bounded_wide','dynamic','dynamic_volatile'):
  body=text.split('@'+name+'(',1)[1].split('\n}',1)[0]
  assert 'inttoptr (i64 153 to ptr)' in body,(name,body)
  assert 'nonnull' not in body,(name,body)
 for name in ('wide','volatile_offset','ordinary_pointer'):
  body=text.split('@'+name+'(',1)[1].split('\n}',1)[0]
  assert 'inttoptr (i64 153 to ptr)' not in body and 'inttoptr i64' in body,(name,body)
 assert 'load volatile i64' in text.split('@actual_field(',1)[1].split('\n}',1)[0]
 assert 'load volatile ptr' in text.split('@dynamic_volatile(',1)[1].split('\n}',1)[0]
 assert '@cpu_sample = external ' in text and 'section ".data..percpu"' not in text
 run('repeat',[a.tool.resolve(),a.out/'bound.bc',a.out/'native.btf',a.out/'repeat.bc','--require-bound'])
 run('repeat-identical',['llvm-diff-18',a.out/'bound.bc',a.out/'repeat.bc'])
 # A dynamic pointer needs no statically named per-CPU source object.
 only=schema+'''word __per_cpu_offset[4] __attribute__((section(".data..ro_after_init")));
struct sample __attribute__((btf_type_tag("percpu"))) *cpu_handle;
word only_dynamic(unsigned cpu){return ((struct sample *)((word)cpu_handle+__per_cpu_offset[cpu]))->full;}
'''
 (a.out/'only.c').write_text(only)
 run('only-source',['clang-18','-target','bpf','-g','-O1','-emit-llvm','-c',a.out/'only.c','-o',a.out/'only.bc'])
 only_rows=json.loads(run('only-bind',[a.tool.resolve(),a.out/'only.bc',a.out/'native.btf',a.out/'only-bound.bc','--require-bound']))
 assert next(x for x in only_rows if x['status']=='original per-CPU storage')['selected_instances']==1,only_rows
 image('mutable',native.replace('.data..ro_after_init','.data'))
 _,mutable=bind('mutable-offsets',a.out/'mutable.btf')
 assert 'inttoptr (i64 153 to ptr)' not in mutable
 # A physical/source mismatch must never acquire the section capability.
 image('mismatch',native.replace('unsigned count; word full','word count; unsigned full'))
 r=subprocess.run([str(a.tool.resolve()),str(a.out/'source.bc'),str(a.out/'mismatch.btf'),str(a.out/'mismatch.bc'),'--require-bound'],capture_output=True,text=True)
 (a.out/'mismatch-refusal.log').write_text(r.stdout+r.stderr);assert r.returncode==0,r
 assert any(x['status']=='native symbol relocation' for x in json.loads(r.stdout)),r.stdout
 print(json.dumps(dict(source_functions=9,selected_instances=6,retained_wide_index=1,retained_volatile_offset=1,retained_volatile_field=1,retained_volatile_template=1,ordinary_pointer_not_selected=1,mutable_offsets_not_selected=1,layout_mismatch_not_typed=1,repeat_identical=True,trust_tags_added=0)))
