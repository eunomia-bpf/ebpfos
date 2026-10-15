#!/usr/bin/env python3
"""Source write-set controls for stock CPU selection; no pointer promotion."""
import argparse,csv,json,subprocess,hashlib
from pathlib import Path

def main():
 p=argparse.ArgumentParser()
 for name in ('before','after','out'):p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,args):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True)
  (a.out/(label+'.log')).write_text(r.stdout+r.stderr)
  commands.append(dict(argv=args,rc=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands));r.check_returncode()
 schema='struct node { struct node *next; unsigned count; }; struct __percpu_layout { struct node cpu_sample; };\n'
 native=schema+'struct __percpu_layout __percpu_area __attribute__((section(".data..percpu")));\n'
 (a.out/'native.c').write_text(native)
 run('native',['clang-18','-target','bpf','-O1','-g','-c',a.out/'native.c','-o',a.out/'native.o'])
 # Resolve the relocatable DATASEC with the same libbpf used by the loader.
 (a.out/'layout.c').write_text('''#include <bpf/libbpf.h>
#include <bpf/btf.h>
#include <stdio.h>
int main(int argc,char **argv){struct bpf_object *o=bpf_object__open_file(argv[1],0);if(libbpf_get_error(o))return 1;unsigned n;const void *p=btf__raw_data(bpf_object__btf(o),&n);FILE *f=fopen(argv[2],"wb");if(!f)return 2;int ok=fwrite(p,1,n,f)==n;fclose(f);bpf_object__close(o);return !ok;}
''')
 root=Path(__file__).resolve().parents[3]
 run('layout-tool',['cc','-I',root/'kernel/tools/lib','-I',root/'kernel/tools/include',a.out/'layout.c','-l:libbpf.so.1','-lelf','-lz','-o',a.out/'layout'])
 run('layout',[a.out/'layout',a.out/'native.o',a.out/'native.btf'])
 run('layout-elf',['llvm-objcopy-18','--update-section=.BTF='+str(a.out/'native.btf'),a.out/'native.o',a.out/'native-resolved.o'])
 source=schema+'extern struct __percpu_layout __percpu_area __attribute__((section(".ksyms")));\n'
 def body(name,number,signature,actual,store):
  return 'void '+name+'(unsigned cpu,struct node *value){struct __percpu_layout *p=((void *(*)('+signature+'))'+str(number)+')('+actual+');if(p){'+store+'}}\n'
 cases=[('current',154,'void *','&__percpu_area','p->cpu_sample.next=value;',True),
  ('remote',153,'void *,unsigned','&__percpu_area,cpu','p->cpu_sample.next=value;',True),
  ('remote_null',153,'void *,unsigned','&__percpu_area,cpu','p->cpu_sample.next=0;',True),
  ('remote_volatile',153,'void *,unsigned','&__percpu_area,cpu','*(struct node *volatile *)&p->cpu_sample.next=value;',True),
  ('remote_exchange',153,'void *,unsigned','&__percpu_area,cpu','__atomic_exchange_n(&p->cpu_sample.next,value,__ATOMIC_SEQ_CST);',True),
  ('remote_scalar',153,'void *,unsigned','&__percpu_area,cpu','p->cpu_sample.count=cpu;',True),
  ('wrong_helper',152,'void *,unsigned','&__percpu_area,cpu','p->cpu_sample.next=value;',False),
  ('wide_cpu',153,'void *,unsigned long','&__percpu_area,(unsigned long)cpu','p->cpu_sample.next=value;',False),
  ('wrong_arity',153,'void *','&__percpu_area','p->cpu_sample.next=value;',False),
  ('shifted_template',153,'void *,unsigned','(char *)&__percpu_area+1,cpu','p->cpu_sample.next=value;',False)]
 source+=''.join(body(*x[:5])for x in cases);(a.out/'source.c').write_text(source)
 run('source',['clang-18','-O1','-g','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
 run('source-dis',['llvm-dis-18',a.out/'source.bc','-o',a.out/'source.ll'])
 text=(a.out/'source.ll').read_text();lines=text.splitlines()
 lines=[x+', !ebpfos.percpu.area.root !999999'if x.startswith('@__percpu_area =')else x for x in lines]
 (a.out/'source.ll').write_text('\n'.join(lines)+'\n!999999 = !{i32 16}\n')
 run('source-as',['llvm-as-18',a.out/'source.ll','-o',a.out/'source.bc'])
 digest=hashlib.sha256((a.out/'source.bc').read_bytes()).hexdigest();results={}
 for arm,tool in [('before',a.before),('after',a.after)]:
  run(arm,[tool.resolve(),'--input',a.out/'source.bc','--btf',a.out/'native-resolved.o','--table',a.out/(arm+'.scalar'),'--load-table',a.out/(arm+'.fields'),'--report',a.out/(arm+'.sites')])
  results[arm]=list(csv.DictReader((a.out/(arm+'.fields')).open(),delimiter='\t'))
 assert {x['function']for x in results['before']}=={'current'},results
 expected={x[0]for x in cases if x[-1]};assert {x['function']for x in results['after']}==expected,results
 for x in results['after']:
  assert (x['offset'],x['size'])==(('8','4')if x['function']=='remote_scalar'else('0','8')),x
 assert hashlib.sha256((a.out/'source.bc').read_bytes()).hexdigest()==digest
 print(json.dumps(dict(cases=len(cases),accepted=len(expected),refused=len(cases)-len(expected),unchanged_source=True,pointer_promotion=False)))
if __name__=='__main__':main()
