#!/usr/bin/env python3
"""Host diagnostics for the BTF generator; KVM execution is recorded by RT."""
import argparse,json,subprocess,tempfile
from pathlib import Path

def run(argv):return subprocess.check_output(list(map(str,argv)),text=True,stderr=subprocess.STDOUT)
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
  run(['clang-18','-target','bpf','-O2','-g','-c',schema,'-o',d/'schema.o'])
  argv=[tool,d/'schema.o','old_record',d/'schema.o','new_record','types.h','reserved=0',d/'generated.c',d/'plan.json']
  run(argv);plan=json.loads((d/'plan.json').read_text());assert plan['pointer_leaves']==8 and plan['scalar_leaves']==4
  source=d/'test.c';source.write_text('''#include <assert.h>
#include <string.h>
#include <stdio.h>
#include "generated.c"
static void callback(struct node *p){(void)p;}
int main(void){
 unsigned positives=0,refusals=0;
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
  struct old_record saved=a;z.reserved=1;assert(rt_migrate_reverse(&z,&a)==-34 && !memcmp(&a,&saved,sizeof(a)));++refusals;z.reserved=0;
  struct new_record before=z;struct node external={0};struct node *original=a.head;
  a.head=&external;assert(rt_migrate_forward(&a,&z)==-34 && !memcmp(&z,&before,sizeof(z)));++refusals;
  a.head=&a.nodes[3];assert(rt_migrate_forward(&a,&z)==-34 && !memcmp(&z,&before,sizeof(z)));++refusals;a.head=original;
  a.nodes[0].done=callback;assert(rt_migrate_forward(&a,&z)==-34 && !memcmp(&z,&before,sizeof(z)));++refusals;
 }
 printf("{\\"successful_copies\\":%u,\\"pre_store_refusals\\":%u}\\n",positives,refusals);
}
''')
  run(['clang-18','-O2','-Wall','-Wextra','-Werror',source,'-o',d/'test']);counts=json.loads(run([d/'test']));assert counts==dict(successful_copies=160,pre_store_refusals=320)
  header.write_text('typedef unsigned long u64;\nstruct lock {union {unsigned word;struct {unsigned low:8,high:24;};};};\nunion numeric {u64 word;unsigned char bytes[8];};\nstruct old_record {struct {struct lock lock;unsigned generation;} nested;union numeric value;};\nstruct new_record {u64 reserved;struct {struct lock lock;unsigned generation;} nested;union numeric value;};\n')
  run(['clang-18','-target','bpf','-O2','-g','-c',schema,'-o',d/'schema.o']);run(argv)
  numeric=json.loads((d/'plan.json').read_text());assert numeric['numeric_storage_leaves']==2 and numeric['numeric_storage_bytes']==12 and not numeric['pointer_leaves']
  source.write_text('#include <assert.h>\n#include <string.h>\n#include "generated.c"\nint main(void){for(unsigned i=0;i<64;++i){struct old_record a={0};struct new_record z;\na.nested.lock.word=0xfedc0000U+i;a.nested.generation=i;a.value.word=0x123456789abcdef0UL+i;\nmemset(&z,0xa5,sizeof(z));assert(!rt_migrate_forward(&a,&z));\nassert(!memcmp(&a.nested,&z.nested,sizeof(a.nested)) && !memcmp(&a.value,&z.value,sizeof(a.value)));\nz.nested.lock.word^=0x87654321U;z.value.word+=7;memset(&a,0x5a,sizeof(a));assert(!rt_migrate_reverse(&z,&a));\nassert(!memcmp(&a.nested,&z.nested,sizeof(a.nested)) && !memcmp(&a.value,&z.value,sizeof(a.value)));}return 0;}\n')
  run(['clang-18','-O2','-Wall','-Wextra','-Werror',source,'-o',d/'test']);run([d/'test'])
  negatives=0
  for field in ('unsigned bits:3;','union {u64 a;void *pointer;} overlap;','u64 flexible[];','union {u64 a;u64 b;};'):
   header.write_text('struct old_record {unsigned long value;'+field+'};\nstruct new_record {unsigned long reserved;unsigned long value;'+field+'};\n')
   # Pointer union alternatives and unaddressable root overlap remain unsupported.
   header.write_text('typedef unsigned long u64;\n'+header.read_text())
   run(['clang-18','-target','bpf','-O2','-g','-c',schema,'-o',d/'schema.o'])
   r=subprocess.run(list(map(str,argv)),capture_output=True,text=True);assert r.returncode and r.stderr;negatives+=1
 print(json.dumps(dict(**counts,unsupported_layouts_refused=negatives,numeric_storage_copies=128,numeric_storage_bytes=12,scope='host generator diagnostics; no KVM admission claim')))
if __name__=='__main__':main()
