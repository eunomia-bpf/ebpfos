#!/usr/bin/env python3
"""Retained source contracts must evolve with actual record layouts."""
from tools.common import run_logged
from tools import toolchain
import argparse, json, tempfile
from pathlib import Path

def pointer_values(tool, out, image=None):
 # These products stay in the configuration tree. Make owns every rebuild.
 import gzip
 import subprocess
 version=tool.with_name('test-migrate-version_pass')
 subprocess.run(['cmake','--build',str(tool.parent.parent),'--target',tool.name,version.name],check=True)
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
#include "version-layout.h"
#include "epoch_capture.h"
struct population_object {
 union {struct old_record before;struct new_record after;} data;
 struct rt_migration_state generation;
};
struct population_frame {struct rt_epoch_population_header header;unsigned char data[3*sizeof(struct new_record)];};
static void prepare_population(struct rt_epoch_snapshot *snapshot,struct population_frame *frame,
 struct population_object *objects,unsigned phase,int reverse,int captured) {
 snapshot->record_bytes=reverse?sizeof(struct new_record):sizeof(struct old_record);
 snapshot->target_bytes=reverse?sizeof(struct old_record):sizeof(struct new_record);
 if(captured)assert(!rt_epoch_snapshot_enumerate(snapshot,frame,sizeof(*frame)));
 else assert(!rt_epoch_snapshot_begin(snapshot,frame,sizeof(*frame)));
 for(unsigned n=0;n<3;++n){
  unsigned i=(n+phase)%3;
  if(captured)assert(!rt_epoch_snapshot_enumerate_add_state(snapshot,&objects[i].data,&objects[i].generation));
  else assert(!rt_epoch_snapshot_add_state(snapshot,frame,&objects[i].data,&objects[i].generation));
 }
 if(captured){
  rt_epoch_snapshot_enumerate_finish(snapshot);
  struct rt_epoch_snapshot *set[]={snapshot};assert(!rt_epoch_snapshot_capture_all(set,1));
  assert(!rt_epoch_snapshot_prepare_captured(snapshot,frame,sizeof(*frame)));
 }else rt_epoch_snapshot_finish(snapshot,frame);
}
static void convert_population(struct rt_epoch_snapshot *snapshot,const struct population_frame *source,
 struct population_frame *target,int reverse) {
 target->header.count=3;target->header.reserved=0;
 for(unsigned i=0;i<3;++i){
  const void *from=source->data+i*snapshot->record_bytes;
  void *to=target->data+i*snapshot->target_bytes;
  int error=reverse?gm_migrate_reverse_generated(from,snapshot->record_bytes,to,snapshot->target_bytes):
                    gm_migrate_generated(from,snapshot->record_bytes,to,snapshot->target_bytes);
  assert(!error);
 }
}
static void population(void) {
 struct population_object objects[3]={0};struct population_frame source,target;
 void *targets[3],*states[3];unsigned char backup[sizeof(objects[0].data)*3],state_backup[GM_GENERATION_BYTES*3];
 const struct rt_epoch_range fields[]=GM_GENERATION_RANGES;
 const unsigned char defaults[]=GM_GENERATION_DEFAULTS;
 struct rt_epoch_snapshot snapshot={.targets=targets,.backup=backup,.capacity=3,
  .storage_bytes=sizeof(objects[0].data),.generation_fields=fields,.generation_field_count=GM_GENERATION_COUNT,
  .generation_bytes=GM_GENERATION_BYTES,.generation_states=states,.generation_backup=state_backup};
 unsigned long expected[3]={7,7,7};
 assert(GM_GENERATION_COUNT==1 && GM_GENERATION_BYTES==sizeof(objects[0].generation));
 for(unsigned i=0;i<3;++i)__builtin_memcpy(&objects[i].generation,defaults,sizeof(defaults));
 for(unsigned phase=0;phase<64;++phase){
  if(phase==31){
   /* The owner frees/recreates this slot, reusing its payload address. */
   memset(&objects[1].data,0,sizeof(objects[1].data));
   __builtin_memcpy(&objects[1].generation,defaults,sizeof(defaults));expected[1]=7;
  }
  for(unsigned i=0;i<3;++i)objects[i].data.before.number+=phase+i+1;
  prepare_population(&snapshot,&source,objects,phase,0,phase%2);
  convert_population(&snapshot,&source,&target,0);
  assert(!rt_epoch_snapshot_commit_version(&snapshot,&target,sizeof(target),0));
  unsigned long previous[3],numbers[3];
  for(unsigned i=0;i<3;++i){
   assert(objects[i].data.after.added==expected[i]);previous[i]=objects[i].generation.value;
   objects[i].data.after.added=1000+phase*3+i;expected[i]=objects[i].data.after.added;
   objects[i].data.after.number+=37;numbers[i]=objects[i].data.after.number;
  }
  prepare_population(&snapshot,&source,objects,phase+1,1,phase%2);
  convert_population(&snapshot,&source,&target,1);
  assert(!rt_epoch_snapshot_commit_version(&snapshot,&target,sizeof(target),1));
  if(phase%8<2){
   rt_epoch_snapshot_restore(&snapshot);
   for(unsigned i=0;i<3;++i){
    assert(objects[i].data.after.added==expected[i] && objects[i].data.after.number==numbers[i]);
    assert(objects[i].generation.value==previous[i]);
   }
   prepare_population(&snapshot,&source,objects,phase+2,1,phase%2);
   convert_population(&snapshot,&source,&target,1);
   assert(!rt_epoch_snapshot_commit_version(&snapshot,&target,sizeof(target),1));
  }
  for(unsigned i=0;i<3;++i)assert(objects[i].generation.value==expected[i] && objects[i].data.before.number==numbers[i]);
 }
}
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
 population();printf("%u%c",rounds,10);return 0;
}
""")
 recipe=chr(10).join([
  '.PHONY: all', 'all: witness',
  'schema.o: schema.c types.h',chr(9)+'clang-18 -target bpf -O2 -g -c schema.c -o schema.o',
  'generated.c: schema.o '+str(tool),
  chr(9)+str(tool)+' schema.o old_record schema.o new_record types.h added=7 generated.c plan.json --require-null-pointers',
  'version-layout.h migration.bc reverse.bc &: schema.o '+str(version),
  chr(9)+str(version)+' --old-btf schema.o --new-btf schema.o --old-type old_record --new-type new_record --elf schema.o --out version-layout.h --llvm-out migration.bc --reverse-llvm-out reverse.bc --field-default added=7',
  'witness: witness.c types.h generated.c version-layout.h migration.bc reverse.bc '+str(Path(__file__).resolve().parents[3]/'runtime/link/epoch_snapshot.h')+' '+str(Path(__file__).resolve().parents[3]/'runtime/link/epoch_capture.h'),
  chr(9)+'clang-18 -O2 -static -Wall -Wextra -Werror -I'+str(Path(__file__).resolve().parents[3]/'runtime/link')+' witness.c migration.bc reverse.bc -o witness',''])
 write('Makefile',recipe)
 subprocess.run(['make','-C',str(out),'all'],check=True)
 host=subprocess.check_output([out/'witness'],text=True).strip();assert host=='256',host
 result={'copies':256,'host':'passed','population_transactions':128,'population_undoes':16,'scope':'generated values and LLVM population conversion with snapshot commit/restore; bounded Native owner, no eBPF admission or general allocator-discovery claim'}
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
  (w/'types.h').write_text('struct record {unsigned a,b;};\nstruct tail {unsigned a,b;unsigned long long reserved;};\nstruct moved {unsigned long long reserved;unsigned b,a;};\nstruct mixed {unsigned a;void *reserved;unsigned b;int extra;};\nstruct reorder {unsigned b,a;};\n')
  (w/'body.c').write_text('#include "types.h"\n__attribute__((noinline)) void body(struct record *p){if(!p)return;p->a+=p->b;}\n')
  (w/'schema.c').write_text('#include "types.h"\nstruct record a;struct tail b;struct moved c;struct mixed d;struct reorder e;\n')
  run(['clang-18','-target','x86_64-unknown-linux-gnu','-O2','-g','-emit-llvm','-c',w/'body.c','-o',w/'body.bc'])
  run([a.units,'--input',w/'body.bc','--out',w/'units','--select-function=body'])
  source=next((w/'units').glob('*.bc'))
  run(['clang-18','-target','bpf','-O2','-g','-c',w/'schema.c','-o',w/'schema.o'])
  for label,tool,target,extra in [('tail',a.append,'tail',[]),('moved',a.value,'moved',['reserved']),('mixed',a.append,'mixed',[]),('reorder',a.append,'reorder',[])]:
   run([tool,source,w/'schema.o','record',w/'schema.o',target,w/(label+'.bc'),w/(label+'.json'),*extra])
   for argument,valid in [(target,True)]:
    stem=label+'-'+argument;(w/(stem+'.c')).write_text('#include "types.h"\nextern void body(struct '+argument+' *);\nvoid caller(struct '+argument+' *p){body(p);}\n')
    run(['clang-18','-target','x86_64-unknown-linux-gnu','-O2','-g','-emit-llvm','-c',w/(stem+'.c'),'-o',w/(stem+'.bc')])
    result=run([a.imports,w/(stem+'.bc'),w/(stem+'-bound.bc'),w/(label+'.bc')],valid)
    checks.append(dict(layout=label,caller_type=argument,accepted=valid))
   initializer='.a=7,.b=11'+(', .reserved=0' if target!='reorder' else '')
   retained=' || p.reserved!=0' if target!='reorder' else ''
   (w/(label+'-main.c')).write_text('#include "types.h"\nextern void body(struct '+target+' *);\nint main(void){struct '+target+' p={'+initializer+'};body(0);body(&p);return p.a!=18 || p.b!=11'+retained+';}\n')
   run(['clang-18','-O2',w/(label+'.bc'),w/(label+'-main.c'),'-o',w/(label+'-check')]);run([w/(label+'-check')])
   checks.append(dict(layout=label,native_host_value_check=True))
  (w/'indexed-body.c').write_text('#include "types.h"\nvoid indexed(struct record *p,long index){p[index].a+=p[index].b;}\n')
  run(['clang-18','-O1','-g','-emit-llvm','-c',w/'indexed-body.c','-o',w/'indexed-body.bc'])
  for label,tool,target,extra in [('indexed-append',a.append,'mixed',[]),('indexed-value',a.value,'moved',['reserved'])]:
   run([tool,w/'indexed-body.bc',w/'schema.o','record',w/'schema.o',target,w/(label+'.bc'),w/(label+'.json'),*extra])
   (w/(label+'-main.c')).write_text('#include "types.h"\nextern void indexed(struct '+target+' *,long);int main(void){struct '+target+' p[3]={{.a=7,.b=11},{.a=13,.b=17},{.a=19,.b=23}};indexed(p,1);indexed(p+2,-2);return p[0].a!=18 || p[1].a!=30 || p[2].a!=19 || p[1].b!=17;}\n')
   run(['clang-18','-O2',w/(label+'.bc'),w/(label+'-main.c'),'-o',w/(label+'-check')]);run([w/(label+'-check')])
  checks.append(dict(dynamic_record_indices=True,negative_index=True,native_host_value_check=True))
  (w/'unused-body.c').write_text('#include "types.h"\nint unrelated(void){return 23;}\n')
  run(['clang-18','-O0','-g','-fno-eliminate-unused-debug-types','-emit-llvm','-c',w/'unused-body.c','-o',w/'unused-body.bc'])
  (w/'unused-main.c').write_text('extern int unrelated(void);int main(void){return unrelated()!=23;}\n')
  for label,tool,target,extra in [('empty-append',a.append,'tail',[]),('empty-value',a.value,'moved',['reserved'])]:
   run([tool,w/'unused-body.bc',w/'schema.o','record',w/'schema.o',target,w/(label+'.bc'),w/(label+'.json'),*extra])
   run(['clang-18',w/(label+'.bc'),w/'unused-main.c','-o',w/(label+'-check')]);run([w/(label+'-check')])
   details=json.loads((w/(label+'.json')).read_text())
   assert details.get('argument_users',details.get('roots'))==0
  checks.append(dict(unused_record_metadata=True,zero_accessors=True,native_host_value_check=True))
  (w/'packed-body.c').write_text('#include "types.h"\nvoid packed_body(struct record *p){unsigned long value;__builtin_memcpy(&value,p,8);value+=0x100000001UL;__builtin_memcpy(p,&value,8);}\n')
  (w/'packed-main.c').write_text('#include "types.h"\nextern void packed_body(struct moved *);int main(void){struct moved p={.reserved=0,.b=11,.a=7};packed_body(&p);return p.a!=8 || p.b!=12 || p.reserved!=0;}\n')
  for label,triple in [('little','x86_64-unknown-linux-gnu'),('big','powerpc64-unknown-linux-gnu')]:
   run(['clang-18','-target',triple,'-O2','-g','-emit-llvm','-c',w/'packed-body.c','-o',w/(label+'-packed.bc')])
   run([a.value,w/(label+'-packed.bc'),w/'schema.o','record',w/'schema.o','moved',w/(label+'-packed-layout.bc'),w/(label+'-packed.json'),'reserved'])
   run(['clang-18','-target',triple,'-O2','-emit-llvm','-c',w/'packed-main.c','-o',w/(label+'-main.bc')])
   run(['llvm-link-18',w/(label+'-packed-layout.bc'),w/(label+'-main.bc'),'-o',w/(label+'-packed-program.bc')])
   run(['opt-18','--strip-debug','--passes=default<O2>',w/(label+'-packed-program.bc'),'-o',w/(label+'-packed-execution.bc')])
   run(['lli-18','--force-interpreter',w/(label+'-packed-execution.bc')])
   assert json.loads((w/(label+'-packed.json')).read_text())['packed_permutations']==2
  checks.append(dict(packed_byte_orders=['little','big'],llvm_interpreter=True,
                     scope='stock LLVM optimizer/interpreter diagnostics; no big-endian hardware or KVM claim'))
  (w/'wide-types.h').write_text('struct wide_old {unsigned long a,b;};struct wide_new {unsigned long reserved,b,a;};\n')
  (w/'wide-schema.c').write_text('#include "wide-types.h"\nstruct wide_old a;struct wide_new b;\n')
  (w/'wide-body.c').write_text('#include "wide-types.h"\nvoid wide(struct wide_old *p){unsigned __int128 v;__builtin_memcpy(&v,p,16);v+=((unsigned __int128)1<<64)+1;__builtin_memcpy(p,&v,16);}')
  run(['clang-18','-target','bpf','-O2','-g','-c',w/'wide-schema.c','-o',w/'wide-schema.o'])
  run(['clang-18','-O2','-g','-emit-llvm','-c',w/'wide-body.c','-o',w/'wide-body.bc'])
  run([a.value,w/'wide-body.bc',w/'wide-schema.o','wide_old',w/'wide-schema.o','wide_new',w/'wide-layout.bc',w/'wide-layout.json','reserved'])
  (w/'wide-main.c').write_text('#include "wide-types.h"\nvoid wide(struct wide_new *);int main(void){struct wide_new p={.reserved=0,.a=7,.b=11};wide(&p);return p.a!=8 || p.b!=12 || p.reserved!=0;}')
  run(['clang-18','-O2',w/'wide-layout.bc',w/'wide-main.c','-o',w/'wide-check']);run([w/'wide-check'])
  assert json.loads((w/'wide-layout.json').read_text())['packed_permutations']==2
  checks.append(dict(packed_value_bits=128,native_host_value_check=True))
  (w/'pointer-types.h').write_text('struct pointer_old {unsigned *pointer;unsigned value;};struct __attribute__((packed)) pointer_new {char added;unsigned value;unsigned *pointer;};\n')
  (w/'pointer-schema.c').write_text('#include "pointer-types.h"\nstruct pointer_old a;struct pointer_new b;\n')
  (w/'pointer-body.c').write_text('#include "pointer-types.h"\nvoid pointer_body(struct pointer_old *p,unsigned *replacement){*p->pointer+=p->value;p->pointer=replacement;}\n')
  run(['clang-18','-target','bpf','-O2','-g','-c',w/'pointer-schema.c','-o',w/'pointer-schema.o'])
  run(['clang-18','-O1','-g','-emit-llvm','-c',w/'pointer-body.c','-o',w/'pointer-body.bc'])
  run([a.append,w/'pointer-body.bc',w/'pointer-schema.o','pointer_old',w/'pointer-schema.o','pointer_new',w/'pointer-layout.bc',w/'pointer-layout.json'])
  (w/'pointer-main.c').write_text('#include "pointer-types.h"\nextern void pointer_body(struct pointer_new *,unsigned *);int main(void){unsigned x=5,y=17;struct pointer_new p={.added=9,.value=4,.pointer=&x};pointer_body(&p,&y);return x!=9 || p.pointer!=&y || p.value!=4 || p.added!=9;}\n')
  run(['clang-18','-O2',w/'pointer-layout.bc',w/'pointer-main.c','-o',w/'pointer-check']);run([w/'pointer-check'])
  checks.append(dict(pointer_field_relayout=True,packed_alignment=True,native_host_value_check=True))
  (w/'pointer-value-types.h').write_text('struct pointer_old {unsigned *pointer;unsigned long value;};struct pointer_new {unsigned long added,value;unsigned *pointer;};\n')
  (w/'pointer-value-schema.c').write_text('#include "pointer-value-types.h"\nstruct pointer_old a;struct pointer_new b;\n')
  (w/'pointer-value-body.c').write_text('#include "pointer-value-types.h"\nvoid pointer_value_body(struct pointer_old *p,unsigned *replacement){*p->pointer+=p->value;p->pointer=replacement;}\n')
  run(['clang-18','-target','bpf','-O2','-g','-c',w/'pointer-value-schema.c','-o',w/'pointer-value-schema.o'])
  run(['clang-18','-O1','-g','-emit-llvm','-c',w/'pointer-value-body.c','-o',w/'pointer-value-body.bc'])
  run([a.value,w/'pointer-value-body.bc',w/'pointer-value-schema.o','pointer_old',w/'pointer-value-schema.o','pointer_new',w/'pointer-value-layout.bc',w/'pointer-value-layout.json','added'])
  (w/'pointer-value-main.c').write_text('#include "pointer-value-types.h"\nextern void pointer_value_body(struct pointer_new *,unsigned *);int main(void){unsigned x=5,y=17;struct pointer_new p={.added=9,.value=4,.pointer=&x};pointer_value_body(&p,&y);return x!=9 || p.pointer!=&y || p.value!=4 || p.added!=9;}\n')
  run(['clang-18','-O2',w/'pointer-value-layout.bc',w/'pointer-value-main.c','-o',w/'pointer-value-check']);run([w/'pointer-value-check'])
  checks.append(dict(value_pointer_field_relayout=True,native_host_value_check=True))
  classifier=toolchain.path('layout-types',jobs=4)
  (w/'original-layout.c').write_text('struct pair {unsigned value;};struct removed {unsigned token;};struct pair current;struct removed retired;\n')
  (w/'updated-layout.c').write_text('struct pair {unsigned long value;};struct added {unsigned token;};struct pair current;struct added created;\n')
  for label in ('original','updated'):
   run(['clang-18','-O0','-g','-emit-llvm','-c',w/(label+'-layout.c'),'-o',w/(label+'-layout.bc')])
  report=w/'source-layouts.json'
  run([classifier,w/'original-layout.bc',w/'updated-layout.bc',report,'--discover'])
  records=json.loads(report.read_text())['types']
  assert any(record['type']=='pair' and record['target_type']=='pair' for record in records)
  assert any(record['type']=='removed' and record['new_bytes'] is None for record in records)
  assert any(record['target_type']=='added' and record['old_bytes'] is None for record in records)
  run([classifier,w/'original-layout.bc',w/'updated-layout.bc',report,'pair=pair','pair=pair'])
  assert len(json.loads(report.read_text())['types'])==1
  checks.append(dict(source_only_layout_discovery=True,unpaired_types=2,repeated_request=True))
  descriptor=toolchain.path('test-migrate-epoch_metadata',jobs=4)
  subject='#include <stdio.h>\nstruct object { LAYOUT };struct object resident={.value=7,.token=11};\nstruct kobject {unsigned unused;};struct kobj_attribute {unsigned unused;};\n__attribute__((section(".init.text"))) long reader(struct kobject *a,struct kobj_attribute *b,char *buffer){return sprintf(buffer,"%u\\n",resident.value);}\nlong first(struct kobject *a,struct kobj_attribute *b,char *buffer){return sprintf(buffer,"%u\\n",resident.value);}\nlong second(struct kobject *a,struct kobj_attribute *b,char *buffer){return sprintf(buffer,"%u\\n",resident.value);}\nint main(void){char buffer[32];return reader(0,0,buffer)!=2 || buffer[0]!=\'7\';}\n'
  for label,layout in [('old','unsigned value,token;'),('new','unsigned token,value;')]:
   path=w/(label+'-subject.c');path.write_text(subject.replace('LAYOUT',layout))
   run(['clang-18','-O0','-g','-gdwarf-4','-emit-llvm','-c',path,'-o',w/(label+'-subject.bc')])
  executable=w/'subject'
  run(['clang-18','-O0','-g','-gdwarf-4','-no-pie','-fcf-protection=none',w/'old-subject.c','-o',executable])
  run([executable]);run(['pahole','-J',executable])
  package=w/'package.json';package.write_text(json.dumps(dict(
   original_population=dict(records=[dict(objects=[dict(symbol='resident')])]),
   getters=[dict(function='reader',first='first',second='second',field='value',object='resident',format='%u\n')])))
  manifest=w/'native-manifest.tsv';manifest.write_text('reader\nreader\n')
  header=w/'epoch-generated.h';receipt=w/'epoch-report.json'
  def metadata():
   run([descriptor,w/'old-subject.bc',w/'new-subject.bc',package,executable,manifest,header,receipt,'oracle'])
   return json.loads(receipt.read_text())
  details=metadata();assert len(details['getters'])==1 and len(details['ranges'])==2
  assert len(details['objects'])==1 and len(details['fields'])==2
  (w/'metadata-check.c').write_text('#include <stdbool.h>\n#include "kernel/kernel/ebpfos/code_quiescence.h"\n#include "epoch-generated.h"\nint main(void){return sizeof(epoch_objects)/sizeof(epoch_objects[0])!=1;}\n')
  root=Path(__file__).resolve().parents[3]
  run(['clang-18','-DCONFIG_RANDOMIZE_BASE','-I'+str(root),'-I'+str(root/'kernel/include/uapi'),
       '-I'+str(root/'kernel/tools/include/uapi'),w/'metadata-check.c','-o',w/'metadata-check'])
  run([w/'metadata-check'])
  package.write_text(json.dumps(dict(original_population=dict(records=[dict(objects=[dict(symbol='resident')])]),getters=[])))
  manifest.write_text('');details=metadata()
  assert details['getters']==[] and details['ranges']==[]
  checks.append(dict(native_cold_metadata=True,duplicate_ranges=2,empty_observations=True,
                     scope='host metadata and native source; no guest entry or randomized-kernel claim'))
  native_epoch=toolchain.path('test-migrate-native_epoch',jobs=4)
  no_roots=w/'no-roots.json';no_roots.write_text(json.dumps(dict(records=[])))
  prepared=w/'native-prepared.bc';prepared_report=w/'native-report.json'
  run([native_epoch,w/'old-subject.bc',no_roots,w/'new-subject.bc',no_roots,
       prepared,w/'prepared.tsv',w/'prepared-roots.txt',prepared_report])
  details=json.loads(prepared_report.read_text())
  assert details['contract']['status']=='not_run'
  assert details['source_accessors']==0 and details['functions']==[]
  run(['clang-18',prepared,'-no-pie','-o',w/'prepared-native']);run([w/'prepared-native'])
  checks.append(dict(native_epoch_without_standalone_verifier=True,requested_accessors=0))
  epoch_source='struct record {unsigned a,b;};\n__attribute__((used)) static struct record resident={7,11};\nunsigned __ebpfos_epoch_v1_0=99;\n__attribute__((noinline)) unsigned accessor(unsigned n){asm volatile("" : : "r"(&resident) : "memory");resident.a+=n;return resident.a+resident.b;}\n'
  for label in ('before','after'):
   extra='\nunsigned additional_data;unsigned additional_function(unsigned x){return x+1;}extern unsigned additional_alias __attribute__((alias("additional_data")));\n' if label=='after' else ''
   path=w/(label+'-epoch.c');path.write_text(epoch_source+extra)
   run(['clang-18','-O0','-g','-gdwarf-4','-emit-llvm','-c',path,'-o',w/(label+'-epoch.bc')])
  requested=w/'requested-records.json'
  requested.write_text(json.dumps(dict(records=[dict(source_candidate=True,name='record',
   file=str(w/'after-epoch.c'),debug_file=str(w/'after-epoch.c'),line=1,bytes=8,
   objects=[dict(name='resident')],fields=[dict(name='a',bits=32),dict(name='b',bits=32)])])))
  run([native_epoch,w/'before-epoch.bc',no_roots,w/'after-epoch.bc',requested,
       prepared,w/'prepared.tsv',w/'prepared-roots.txt',prepared_report])
  details=json.loads(prepared_report.read_text());assert details['source_accessors']==1
  source,first,second=(w/'prepared.tsv').read_text().strip().split('\t')
  assert source=='accessor' and first!='__ebpfos_epoch_v1_0'
  (w/'epoch-harness.c').write_text('extern unsigned accessor(unsigned);extern unsigned first(unsigned) __asm__("'+first+'");extern unsigned second(unsigned) __asm__("'+second+'");extern unsigned __ebpfos_epoch_v1_0;int main(void){return accessor(1)!=19 || first(2)!=21 || second(3)!=24 || __ebpfos_epoch_v1_0!=99;}\n')
  run(['clang-18',prepared,w/'epoch-harness.c','-no-pie','-o',w/'prepared-native']);run([w/'prepared-native'])
  checks.append(dict(native_epoch_accessors=1,changed_selection=True,llvm_name_collision=True,unreferenced_new_declarations=True,
                     scope='host compilation and shared native storage; no epoch publication'))
  missing_records=w/'old-requested-records.json'
  old_request=json.loads(requested.read_text());old_request['records'][0].update(file=str(w/'before-epoch.c'),debug_file=str(w/'before-epoch.c'))
  missing_records.write_text(json.dumps(old_request))
  (w/'no-accessor.c').write_text('unsigned unrelated(void){return 13;}')
  run(['clang-18','-O0','-g','-gdwarf-4','-emit-llvm','-c',w/'no-accessor.c','-o',w/'no-accessor.bc'])
  run([native_epoch,w/'before-epoch.bc',missing_records,w/'no-accessor.bc',no_roots,prepared,w/'prepared.tsv',w/'prepared-roots.txt',prepared_report])
  details=json.loads(prepared_report.read_text())
  assert details['selected_accessors']==1 and details['source_accessors']==0 and details['native_generations']==0
  assert details['unavailable_accessors']==[dict(function='accessor',status='source_definition_unavailable')]
  assert not (w/'prepared.tsv').read_text()
  (w/'only-original-main.c').write_text('unsigned accessor(unsigned);int main(void){return accessor(1)!=19;}')
  run(['clang-18',prepared,w/'only-original-main.c','-no-pie','-o',w/'only-original-check']);run([w/'only-original-check'])
  # A newly selected definition can be emitted without a pre-existing old
  # body. Its generated versions still bind to the actual original storage.
  (w/'new-accessor.c').write_text(epoch_source.replace('accessor(', 'new_accessor('))
  run(['clang-18','-O0','-g','-gdwarf-4','-emit-llvm','-c',w/'new-accessor.c','-o',w/'new-accessor.bc'])
  new_request=json.loads(requested.read_text());new_request['records'][0].update(file=str(w/'new-accessor.c'),debug_file=str(w/'new-accessor.c'))
  (w/'new-requested.json').write_text(json.dumps(new_request))
  run([native_epoch,w/'before-epoch.bc',no_roots,w/'new-accessor.bc',w/'new-requested.json',prepared,w/'prepared.tsv',w/'prepared-roots.txt',prepared_report])
  details=json.loads(prepared_report.read_text());assert details['source_accessors']==1 and not details['unavailable_accessors']
  name,first,second=(w/'prepared.tsv').read_text().strip().split('\t');assert name=='new_accessor'
  (w/'new-accessor-main.c').write_text('unsigned accessor(unsigned);unsigned first(unsigned) __asm__("'+first+'");unsigned second(unsigned) __asm__("'+second+'");int main(void){return accessor(1)!=19 || first(2)!=21 || second(3)!=24;}')
  run(['clang-18',prepared,w/'new-accessor-main.c','-no-pie','-o',w/'new-accessor-check']);run([w/'new-accessor-check'])
  checks.append(dict(unavailable_native_source_recorded=True,new_definition_versions_native_host=True,scope='host generation and actual storage; no binding or publication claim'))
 print(json.dumps(dict(checks=checks,scope='host contract/code-generation diagnostics; no KVM verdict')))

if __name__=='__main__':main()
