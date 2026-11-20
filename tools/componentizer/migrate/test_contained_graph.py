#!/usr/bin/env python3
"""Host diagnostics for the BTF generator; KVM execution is recorded by RT."""
import argparse,json,subprocess,tempfile,struct
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tool',type=Path,required=True);a=p.parse_args();tool=a.tool.resolve()
 with tempfile.TemporaryDirectory(prefix='rt-contained-graph-') as directory:
  d=Path(directory);header=d/'types.h';schema=d/'schema.c'
  header.write_text('''typedef unsigned long u64;
struct node {struct node *next;u64 value;void (*done)(struct node *);};
struct old_record {struct node nodes[3];struct node *head;struct node **tail;u64 count;};
struct new_record {u64 reserved;struct node nodes[3];struct node *head;struct node **tail;u64 count;};
''')
  schema.write_text('#include "types.h"\nstruct old_record old_schema;struct new_record new_schema;\n')
  subprocess.check_output(list(map(str, ['clang-18', '-target', 'bpf', '-O2', '-g', '-c', schema, '-o', d / 'schema.o'])), text=True, stderr=subprocess.STDOUT)
  argv=[tool,d/'schema.o','old_record',d/'schema.o','new_record','types.h','reserved=0',d/'generated.c',d/'plan.json']
  subprocess.check_output(list(map(str, argv)), text=True, stderr=subprocess.STDOUT);plan=json.loads((d/'plan.json').read_text());assert plan['pointer_leaves']==8 and plan['scalar_leaves']==4
  source=d/'test.c';source.write_text('''#include <assert.h>
#include <string.h>
#include <stdio.h>
#include "generated.c"
int main(void){
 unsigned positives=0,external_copies=0;
 for(unsigned h=0;h<4;++h)for(unsigned t=0;t<5;++t)for(unsigned phase=0;phase<4;++phase){
  struct old_record a={0};struct new_record z;memset(&z,0xa5,sizeof(z));
  for(unsigned i=0;i<3;++i){a.nodes[i].value=0xfedcba9876543210UL+i+phase;a.nodes[i].next=phase==3?0:&a.nodes[(i+phase)%3];}
  a.head=h==3?0:&a.nodes[h];a.tail=t==4?0:t==3?&a.head:&a.nodes[t].next;a.count=1000+phase;
  assert(!rt_migrate_forward(&a,&z));assert(!z.reserved && z.count==a.count);
  assert(z.head==(h==3?0:&z.nodes[h]));assert(z.tail==(t==4?0:t==3?&z.head:&z.nodes[t].next));
  for(unsigned i=0;i<3;++i){assert(z.nodes[i].value==a.nodes[i].value && !z.nodes[i].done);assert(z.nodes[i].next==(phase==3?0:&z.nodes[(i+phase)%3]));z.nodes[i].value+=7;}
  z.count+=19;memset(&a,0x5a,sizeof(a));assert(!rt_migrate_reverse(&z,&a));
  assert(a.count==z.count && a.head==(h==3?0:&a.nodes[h]) && a.tail==(t==4?0:t==3?&a.head:&a.nodes[t].next));
  for(unsigned i=0;i<3;++i){assert(a.nodes[i].value==z.nodes[i].value && !a.nodes[i].done);assert(a.nodes[i].next==(phase==3?0:&a.nodes[(i+phase)%3]));}
  positives+=2;
  struct node external={0};struct node *original=a.head;
  a.head=&external;assert(!rt_migrate_forward(&a,&z) && z.head==&external);++external_copies;
  a.head=&a.nodes[3];assert(!rt_migrate_forward(&a,&z) && z.head==&a.nodes[3]);++external_copies;a.head=original;
 }
 printf("{\\"successful_copies\\":%u,\\"external_copies\\":%u}\\n",positives,external_copies);
}
''')
  subprocess.check_output(list(map(str, ['clang-18', '-O2', '-Wall', '-Wextra', '-Werror', source, '-o', d / 'test'])), text=True, stderr=subprocess.STDOUT);counts=json.loads(subprocess.check_output(list(map(str, [d / 'test'])), text=True, stderr=subprocess.STDOUT));assert counts==dict(successful_copies=160,external_copies=160)
  header.write_text('typedef unsigned long u64;\nstruct lock {union {unsigned word;struct {unsigned low:8,high:24;};};};\nunion numeric {u64 word;unsigned char bytes[8];};\nstruct old_record {struct {struct lock lock;unsigned generation;} nested;union numeric value;};\nstruct new_record {u64 reserved;struct {struct lock lock;unsigned generation;} nested;union numeric value;};\n')
  subprocess.check_output(list(map(str, ['clang-18', '-target', 'bpf', '-O2', '-g', '-c', schema, '-o', d / 'schema.o'])), text=True, stderr=subprocess.STDOUT);subprocess.check_output(list(map(str, argv)), text=True, stderr=subprocess.STDOUT)
  numeric=json.loads((d/'plan.json').read_text());assert numeric['numeric_storage_leaves']==2 and numeric['numeric_storage_bytes']==12 and not numeric['pointer_leaves']
  source.write_text('#include <assert.h>\n#include <string.h>\n#include "generated.c"\nint main(void){for(unsigned i=0;i<64;++i){struct old_record a={0};struct new_record z;\na.nested.lock.word=0xfedc0000U+i;a.nested.generation=i;a.value.word=0x123456789abcdef0UL+i;\nmemset(&z,0xa5,sizeof(z));assert(!rt_migrate_forward(&a,&z));\nassert(!memcmp(&a.nested,&z.nested,sizeof(a.nested)) && !memcmp(&a.value,&z.value,sizeof(a.value)));\nz.nested.lock.word^=0x87654321U;z.value.word+=7;memset(&a,0x5a,sizeof(a));assert(!rt_migrate_reverse(&z,&a));\nassert(!memcmp(&a.nested,&z.nested,sizeof(a.nested)) && !memcmp(&a.value,&z.value,sizeof(a.value)));}return 0;}\n')
  subprocess.check_output(list(map(str, ['clang-18', '-O2', '-Wall', '-Wextra', '-Werror', source, '-o', d / 'test'])), text=True, stderr=subprocess.STDOUT);subprocess.check_output(list(map(str, [d / 'test'])), text=True, stderr=subprocess.STDOUT)
  header.write_text('''typedef unsigned long u64;
struct node {const unsigned identity;unsigned value;struct node *next;};
struct mixed {struct node *head;union {unsigned word;unsigned char bytes[4];};};
struct old_record {struct node nodes[2];struct mixed mixed;};
struct new_record {u64 reserved;struct node nodes[2];struct mixed mixed;};
''')
  subprocess.check_output(list(map(str, ['clang-18', '-target', 'bpf', '-O2', '-g', '-c', schema, '-o', d / 'schema.o'])), text=True, stderr=subprocess.STDOUT);subprocess.check_output(list(map(str, argv)), text=True, stderr=subprocess.STDOUT)
  const=json.loads((d/'plan.json').read_text());assert const['readonly_leaves']==2 and const['numeric_storage_leaves']==1 and const['numeric_storage_bytes']==4 and const['pointer_leaves']==3
  generated=(d/'generated.c').read_text();assert '__builtin_memset' not in generated and 'target->nodes[0].identity=' not in generated
  source.write_text('''#include <assert.h>
#include <string.h>
#include <stdio.h>
#include "generated.c"
int main(void){unsigned copies=0,refusals=0;
 for(unsigned i=0;i<64;++i){
  struct old_record a={.nodes={{.identity=17,.value=i},{.identity=29,.value=i+7}},.mixed={.word=i^0xabcdef12U}};
  struct new_record z={.reserved=9,.nodes={{.identity=17,.value=99},{.identity=29,.value=111}},.mixed={.word=33}};
  a.nodes[0].next=&a.nodes[1];a.nodes[1].next=i%2?0:&a.nodes[0];a.mixed.head=&a.nodes[i%2];
  assert(!rt_migrate_forward(&a,&z));++copies;
  assert(z.nodes[0].identity==17 && z.nodes[1].identity==29 && z.nodes[0].next==&z.nodes[1] && z.nodes[1].next==(i%2?0:&z.nodes[0]) && z.mixed.head==&z.nodes[i%2] && z.mixed.word==a.mixed.word && !z.reserved);
  z.nodes[0].value+=51;z.mixed.word^=0x12345678U;
  assert(!rt_migrate_reverse(&z,&a));++copies;
  assert(a.nodes[0].value==z.nodes[0].value && a.mixed.word==z.mixed.word && a.mixed.head==&a.nodes[i%2] && a.nodes[0].next==&a.nodes[1]);
 }
 printf("{\\"const_copies\\":%u,\\"const_pre_store_refusals\\":%u}\\n",copies,refusals);
}
''')
  subprocess.check_output(list(map(str, ['clang-18', '-O2', '-Wall', '-Wextra', '-Werror', source, '-o', d / 'test'])), text=True, stderr=subprocess.STDOUT);const_counts=json.loads(subprocess.check_output(list(map(str, [d / 'test'])), text=True, stderr=subprocess.STDOUT));assert const_counts==dict(const_copies=128,const_pre_store_refusals=0)
  header.write_text('''typedef unsigned long u64;
struct node {struct node *next;u64 value;void (*done)(struct node *);};
struct old_record {struct node nodes[40];struct node *head;};
struct new_record {u64 reserved;struct node nodes[40];struct node *head;};
''')
  subprocess.check_output(list(map(str, ['clang-18', '-target', 'bpf', '-O2', '-g', '-c', schema, '-o', d / 'schema.o'])), text=True, stderr=subprocess.STDOUT);subprocess.check_output(list(map(str, argv)), text=True, stderr=subprocess.STDOUT)
  large=json.loads((d/'plan.json').read_text());assert large['pointer_leaves']==81 and large['copy_helper_leaf_limit']==16
  source.write_text('''#include <assert.h>
#include <string.h>
#include "generated.c"
int main(void){for(unsigned phase=0;phase<16;++phase){
 struct old_record a={0};struct new_record z;memset(&z,0xa5,sizeof(z));
 for(unsigned i=0;i<40;++i){a.nodes[i].value=phase*100+i;a.nodes[i].next=&a.nodes[(i+phase)%40];}a.head=&a.nodes[phase];
 assert(!rt_migrate_forward(&a,&z));assert(!z.reserved && z.head==&z.nodes[phase]);
 for(unsigned i=0;i<40;++i){assert(z.nodes[i].value==a.nodes[i].value && z.nodes[i].next==&z.nodes[(i+phase)%40] && !z.nodes[i].done);z.nodes[i].value+=7;}
 assert(!rt_migrate_reverse(&z,&a));
 for(unsigned i=0;i<40;++i)assert(a.nodes[i].value==z.nodes[i].value && a.nodes[i].next==&a.nodes[(i+phase)%40] && !a.nodes[i].done);
 struct node external={0};a.nodes[39].next=&external;
 assert(!rt_migrate_forward(&a,&z) && z.nodes[39].next==&external);
}return 0;}
''')
  subprocess.check_output(list(map(str, ['clang-18', '-O2', '-Wall', '-Wextra', '-Werror', source, '-o', d / 'test'])), text=True, stderr=subprocess.STDOUT);subprocess.check_output(list(map(str, [d / 'test'])), text=True, stderr=subprocess.STDOUT)
  # A zero-population flexible tail has no elements to copy. This diagnostic
  # exercises fixed fields only, not a dynamically sized population.
  header.write_text('struct old_record {unsigned long value;unsigned long flexible[];};\nstruct new_record {unsigned long reserved;unsigned long value;unsigned long flexible[];};\n')
  subprocess.check_output(list(map(str,['clang-18','-target','bpf','-O2','-g','-c',schema,'-o',d/'schema.o'])),text=True,stderr=subprocess.STDOUT)
  subprocess.check_output(list(map(str,argv)),text=True,stderr=subprocess.STDOUT)
  source.write_text('#include <assert.h>\n#include "generated.c"\nint main(void){struct old_record a={.value=9};struct new_record z;assert(!rt_migrate_forward(&a,&z));assert(z.value==9&&!z.reserved);z.value=17;assert(!rt_migrate_reverse(&z,&a));assert(a.value==17);return 0;}\n')
  subprocess.check_output(list(map(str,['clang-18','-O2','-Wall','-Wextra','-Werror',source,'-o',d/'test'])),text=True,stderr=subprocess.STDOUT)
  subprocess.check_output([d/'test'],text=True,stderr=subprocess.STDOUT)
  header.write_text('struct old_record {unsigned long value;void *const fixed;};\nstruct new_record {unsigned long reserved;unsigned long value;void *const fixed;};\n')
  subprocess.check_output(list(map(str,['clang-18','-target','bpf','-O2','-g','-c',schema,'-o',d/'schema.o'])),text=True,stderr=subprocess.STDOUT)
  subprocess.check_output(list(map(str,argv)),text=True,stderr=subprocess.STDOUT)
  source.write_text('#include <assert.h>\n#include "generated.c"\nint main(void){int owned=3;struct old_record a={.value=9,.fixed=&owned};struct new_record z={.reserved=5,.fixed=&owned};assert(!rt_migrate_forward(&a,&z));assert(z.fixed==&owned&&z.value==9&&!z.reserved);z.value=19;assert(!rt_migrate_reverse(&z,&a));assert(a.fixed==&owned&&a.value==19);return 0;}\n')
  subprocess.check_output(list(map(str,['clang-18','-O2','-Wall','-Wextra','-Werror',source,'-o',d/'test'])),text=True,stderr=subprocess.STDOUT)
  subprocess.check_output([d/'test'],text=True,stderr=subprocess.STDOUT)
  # The existing C/state emitter also represents pointer additions. Preserve
  # the current per-object pointer through reverse/reapply rather than a token.
  header.write_text('struct old_record {unsigned long value;};\nstruct new_record {void *reserved;unsigned long value;};\n')
  subprocess.check_output(list(map(str,['clang-18','-target','bpf','-O2','-g','-c',schema,'-o',d/'schema.o'])),text=True,stderr=subprocess.STDOUT)
  subprocess.check_output(list(map(str,argv)),text=True,stderr=subprocess.STDOUT)
  source.write_text('#include <assert.h>\n#include "generated.c"\nint main(void){int owned=7;struct old_record a={.value=9};struct new_record z;struct rt_migration_state state;rt_migration_state_init(&state);assert(!rt_migrate_forward_state(&a,&z,&state));assert(!z.reserved&&z.value==9);z.reserved=&owned;z.value=19;assert(!rt_migrate_reverse_state(&z,&a,&state));assert(state.value==&owned&&a.value==19);assert(!rt_migrate_forward_state(&a,&z,&state));assert(z.reserved==&owned&&z.value==19);return 0;}\n')
  subprocess.check_output(list(map(str,['clang-18','-O2','-Wall','-Wextra','-Werror',source,'-o',d/'test'])),text=True,stderr=subprocess.STDOUT)
  subprocess.check_output([d/'test'],text=True,stderr=subprocess.STDOUT)
  header.write_text('struct old_record {unsigned long reserved,value;};\nstruct new_record {unsigned long reserved,value;};\n')
  subprocess.check_output(list(map(str,['clang-18','-target','bpf','-O2','-g','-c',schema,'-o',d/'schema.o'])),text=True,stderr=subprocess.STDOUT)
  subprocess.check_output(list(map(str,argv)),text=True,stderr=subprocess.STDOUT)
  source.write_text('#include <assert.h>\n#include "generated.c"\nint main(void){struct old_record a={.reserved=9,.value=11};struct new_record z;assert(!rt_migrate_forward(&a,&z));assert(!z.reserved&&z.value==11);z.reserved=3;z.value=17;assert(!rt_migrate_reverse(&z,&a));assert(a.reserved==3&&a.value==17);return 0;}\n')
  subprocess.check_output(list(map(str,['clang-18','-O2','-Wall','-Wextra','-Werror',source,'-o',d/'test'])),text=True,stderr=subprocess.STDOUT)
  subprocess.check_output([d/'test'],text=True,stderr=subprocess.STDOUT)
  # Tags remain in the C declaration; scalar copies use the C compiler's
  # assignment semantics instead of a generator-side primitive whitelist.
  header.write_text('typedef unsigned long tagged __attribute__((btf_type_tag("domain")));\nstruct old_record {tagged value;double scalar;};\nstruct new_record {unsigned long reserved;tagged value;double scalar;};\n')
  subprocess.check_output(list(map(str,['clang-18','-target','bpf','-O2','-g','-c',schema,'-o',d/'schema.o'])),text=True,stderr=subprocess.STDOUT)
  subprocess.check_output(list(map(str,argv)),text=True,stderr=subprocess.STDOUT)
  source.write_text('#include <assert.h>\n#include "generated.c"\nint main(void){struct old_record a={.value=19,.scalar=1.25};struct new_record z;assert(!rt_migrate_forward(&a,&z));assert(z.value==19&&z.scalar==1.25&&!z.reserved);z.value=29;z.scalar=2.5;assert(!rt_migrate_reverse(&z,&a));assert(a.value==29&&a.scalar==2.5);return 0;}\n')
  subprocess.check_output(list(map(str,['clang-18','-O2','-Wall','-Wextra','-Werror',source,'-o',d/'test'])),text=True,stderr=subprocess.STDOUT)
  subprocess.check_output([d/'test'],text=True,stderr=subprocess.STDOUT)
  # Raw libbpf BTF and repeated nominal layouts need no extra transport or
  # uniqueness admission policy. The existing first-record lookup is stable.
  header.write_text('struct old_record {unsigned long value;};\nstruct new_record {unsigned long reserved,value;};\n')
  strings=bytearray(b'\0')
  def name(value):
   offset=len(strings);strings.extend(value.encode()+b'\0');return offset
  integer=name('word');old_name=name('old_record');new_name=name('new_record')
  value_name=name('value');extra_name=name('extra');reserved_name=name('reserved')
  def record(n,size,members):
   return struct.pack('<III',n,(4<<24)|len(members),size)+b''.join(
       struct.pack('<III',member,1,offset) for member,offset in members)
  types=struct.pack('<IIII',integer,1<<24,8,64)
  types+=record(old_name,8,[(value_name,0)])
  types+=record(old_name,16,[(value_name,0),(extra_name,64)])
  types+=record(new_name,16,[(reserved_name,0),(value_name,64)])
  raw=d/'raw.btf'
  raw.write_bytes(struct.pack('<HBBIIIII',0xeb9f,1,0,24,0,len(types),len(types),len(strings))+types+strings)
  raw_argv=[tool,raw,'old_record',raw,'new_record','types.h','reserved=0',d/'generated.c',d/'plan.json']
  subprocess.check_output(list(map(str,raw_argv)),text=True,stderr=subprocess.STDOUT)
  source.write_text('#include <assert.h>\n#include "generated.c"\nint main(void){struct old_record a={.value=19};struct new_record z;assert(!rt_migrate_forward(&a,&z));assert(z.value==19&&!z.reserved);z.value=29;assert(!rt_migrate_reverse(&z,&a));assert(a.value==29);return 0;}\n')
  subprocess.check_output(list(map(str,['clang-18','-O2','-Wall','-Wextra','-Werror',source,'-o',d/'test'])),text=True,stderr=subprocess.STDOUT)
  subprocess.check_output([d/'test'],text=True,stderr=subprocess.STDOUT)
 print(json.dumps(dict(**counts,**const_counts,zero_population_tail_copies=2,const_pointer_copies=2,pointer_addition_copies=3,same_fieldset_copies=2,tagged_scalar_copies=2,repeated_layout_copies=2,numeric_storage_copies=128,numeric_storage_bytes=12,large_graph_copies=32,large_graph_external_copies=16,scope='host generator diagnostics; no KVM admission claim')))
