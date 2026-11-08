#!/usr/bin/env python3
"""Retained source contracts must evolve with actual record layouts."""
from tools.common import run_logged
import argparse, json, tempfile
from pathlib import Path

def pointer_values(tool, out, image=None):
 # These products stay in the configuration tree. Make owns every rebuild.
 import gzip
 import subprocess
 subprocess.run(['cmake','--build',str(tool.parent.parent),'--target',tool.name],check=True)
 def write(name, data):
  path=out/name
  if not path.is_file() or path.read_text()!=data:path.write_text(data)
 write('types.h', """typedef unsigned long u64;
struct shared {u64 value;};
struct nested {struct shared *items[3];unsigned low:7,high:25;};
struct old_record {struct shared *head;struct nested nested;u64 number;};
struct new_record {u64 added;struct shared *head;struct nested nested;u64 number;};
""")
 write('schema.c', '#include "types.h"'+chr(10)+'struct old_record before;struct new_record after;'+chr(10))
 write('witness.c', """#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "generated.c"
int main(void) {
 struct shared objects[3]={{11},{29},{47}};
 unsigned rounds=0;struct rt_migration_state states[3];unsigned long expected[3]={7,7,7};
 for(unsigned i=0;i<3;++i)rt_migration_state_init(&states[i]);
 for(unsigned phase=0;phase<64;++phase) {
  unsigned slot=phase%3;
  if(phase==31){rt_migration_state_init(&states[1]);expected[1]=7;}
  struct old_record before={.head=&objects[phase%3],.number=1000+phase};
  struct new_record after;
  before.nested.low=phase;before.nested.high=phase*13;
  for(unsigned i=0;i<3;++i)before.nested.items[i]=(phase+i)%4==0?0:&objects[(phase+i)%3];
  memset(&after,0xa5,sizeof(after));assert(!rt_migrate_forward_state(&before,&after,&states[slot]));
  assert(after.head==before.head && after.head->value==objects[phase%3].value);
  assert(after.number==before.number && after.added==expected[slot]);
  assert(after.nested.low==before.nested.low && after.nested.high==before.nested.high);
  for(unsigned i=0;i<3;++i)assert(after.nested.items[i]==before.nested.items[i]);
  after.head=&objects[(phase+1)%3];after.number+=19;after.nested.low^=31;
  for(unsigned i=0;i<3;++i)after.nested.items[i]=(phase+i)%2?&objects[(phase+i+1)%3]:0;
  after.added=0x12340000UL+phase;expected[slot]=after.added;
  memset(&before,0x5a,sizeof(before));assert(!rt_migrate_reverse_state(&after,&before,&states[slot]));
  assert(before.head==after.head && before.head->value==objects[(phase+1)%3].value);
  assert(before.number==after.number && before.nested.low==after.nested.low);
  for(unsigned i=0;i<3;++i)assert(before.nested.items[i]==after.nested.items[i]);
  before.number+=23;
  memset(&after,0xa5,sizeof(after));assert(!rt_migrate_forward_state(&before,&after,&states[slot]));
  assert(after.added==expected[slot] && after.number==before.number && after.head==before.head);
  assert(!rt_migrate_reverse_state(&after,&before,&states[slot]));
  rounds+=4;
 }
 printf("%u%c",rounds,10);return 0;
}
""")
 recipe=chr(10).join([
  '.PHONY: all', 'all: witness',
  'schema.o: schema.c types.h',chr(9)+'clang-18 -target bpf -O2 -g -c schema.c -o schema.o',
  'generated.c: schema.o '+str(tool),
  chr(9)+str(tool)+' schema.o old_record schema.o new_record types.h added=7 generated.c plan.json --require-null-pointers',
  'witness: witness.c types.h generated.c',chr(9)+'clang-18 -O2 -static -Wall -Wextra -Werror witness.c -o witness',''])
 write('Makefile',recipe)
 subprocess.run(['make','-C',str(out),'all'],check=True)
 host=subprocess.check_output([out/'witness'],text=True).strip();assert host=='256',host
 result={'copies':256,'host':'passed','scope':'generated C pointer and per-object added-state preservation; no live population or eBPF admission claim'}
 if image:
  from tools.kvm_guest import guest
  launch='/witness > /output/copies'+chr(10)
  guest(out/'guest-data',out/'kvm',image,{'witness':out/'witness'},launch,
        'pointer-values',memory_mib=2048,timeout_seconds=180,retire_staging=True)
  raw=out/'kvm/pointer-values'
  assert gzip.decompress((raw/'launch.rc.gz').read_bytes()).strip()==b'0'
  assert gzip.decompress((raw/'copies.gz').read_bytes()).strip()==b'256'
  result['native_kvm']='passed'
 (out/'pointer-values.json').write_text(json.dumps(result,indent=2)+chr(10))
 print(json.dumps(result))

def main():
 p=argparse.ArgumentParser();p.add_argument('--typed',type=Path);p.add_argument('--kernel-image',type=Path);p.add_argument('--append',type=Path);p.add_argument('--value',type=Path);p.add_argument('--units',type=Path);p.add_argument('--imports',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 if a.typed:
  pointer_values(a.typed.resolve(),a.out.resolve(),a.kernel_image);return
 checks=[];ordinal=0
 def run(args,success=True):
  nonlocal ordinal
  ordinal+=1;args=list(map(str,args));r = run_logged(args, a.out / f'{ordinal:02d}.log.gz', check=False, status_key='returncode')
  if (r.returncode==0)!=success:raise RuntimeError(r.stderr.decode())
  return r

 with tempfile.TemporaryDirectory(prefix='rt-layout-metadata-') as temporary:
  w=Path(temporary)
  (w/'types.h').write_text('struct record {unsigned a,b;};\nstruct tail {unsigned a,b;unsigned long long reserved;};\nstruct moved {unsigned long long reserved;unsigned b,a;};\n')
  (w/'body.c').write_text('#include "types.h"\n__attribute__((noinline)) void body(struct record *p){p->a+=p->b;}\n')
  (w/'schema.c').write_text('#include "types.h"\nstruct record a;struct tail b;struct moved c;\n')
  run(['clang-18','-target','x86_64-unknown-linux-gnu','-O2','-g','-emit-llvm','-c',w/'body.c','-o',w/'body.bc'])
  run([a.units,'--input',w/'body.bc','--out',w/'units','--select-function=body'])
  source=next((w/'units').glob('*.bc'))
  run(['clang-18','-target','bpf','-O2','-g','-c',w/'schema.c','-o',w/'schema.o'])
  for label,tool,target,extra in [('tail',a.append,'tail',[]),('moved',a.value,'moved',['reserved'])]:
   run([tool,source,w/'schema.o','record',w/'schema.o',target,w/(label+'.bc'),w/(label+'.json'),*extra])
   for argument,valid in [(target,True)]:
    stem=label+'-'+argument;(w/(stem+'.c')).write_text('#include "types.h"\nextern void body(struct '+argument+' *);\nvoid caller(struct '+argument+' *p){body(p);}\n')
    run(['clang-18','-target','x86_64-unknown-linux-gnu','-O2','-g','-emit-llvm','-c',w/(stem+'.c'),'-o',w/(stem+'.bc')])
    result=run([a.imports,w/(stem+'.bc'),w/(stem+'-bound.bc'),w/(label+'.bc')],valid)
    checks.append(dict(layout=label,caller_type=argument,accepted=valid))
   (w/(label+'-main.c')).write_text('#include "types.h"\nextern void body(struct '+target+' *);\nint main(void){struct '+target+' p={.a=7,.b=11,.reserved=0};body(&p);return p.a!=18 || p.b!=11 || p.reserved!=0;}\n')
   run(['clang-18','-O2',w/(label+'.bc'),w/(label+'-main.c'),'-o',w/(label+'-check')]);run([w/(label+'-check')])
   checks.append(dict(layout=label,native_host_value_check=True))
 print(json.dumps(dict(checks=checks,scope='host contract/code-generation diagnostics; no KVM verdict')))

if __name__=='__main__':main()
