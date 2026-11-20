#!/usr/bin/env python3
"""Retained union values and typed graph references through generated migrations."""
import argparse,json,subprocess,tempfile,gzip
from contextlib import nullcontext
from pathlib import Path

from functools import partial
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from tools.common import run_logged
run = partial(run_logged, text=True, check=__debug__, failure=lambda result, label, expected: AssertionError(result.stdout + result.stderr))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tool',type=Path,required=True);p.add_argument('--out',type=Path);p.add_argument('--kernel-image',type=Path);a=p.parse_args()
 tool=a.tool.resolve()
 if a.out:
  a.out.mkdir(parents=True,exist_ok=True)
  subprocess.run(['cmake','--build',str(tool.parent.parent),'--target',tool.name],check=True)
 with nullcontext(a.out.resolve()) if a.out else tempfile.TemporaryDirectory(prefix='rt-empty-union-') as directory:
  d=Path(directory)
  def write(name,text):
   path=d/name
   if not path.is_file() or path.read_text()!=text:path.write_text(text)
  write('types.h','''typedef unsigned long u64;
enum hint : unsigned char {cold=0,hot=250};
struct node {u64 value;struct node *next;const struct node *read;};
struct tail {unsigned count;struct {unsigned epoch;struct node *head;};struct node objects[0];};
union mixed {struct node *pointer;u64 numeric;void (*callback)(void);};
struct name {unsigned length;const unsigned char *text;};
struct state {struct node nodes[2];enum hint hint;u64 *write_address;const u64 fixed;struct {union {u64 checkpoint;u64 stamp;};};union mixed value;union {struct node *link;struct {u64 count;};};union {struct name writable;const struct name readonly;};struct tail tail;};
struct old_record {struct state state;};
struct new_record {u64 reserved;struct state state;};
''')
  write('schema.c','#include "types.h"\nstruct old_record a;struct new_record z;\n')
  write('test.c','''#include <assert.h>
#include <string.h>
#include <stdio.h>
#include "generated.c"
static void callback(void) {}
int main(void){unsigned copies=0,refusals=0;struct rt_migration_state states[3];u64 expected[3]={0};
for(unsigned i=0;i<3;++i)rt_migration_state_init(&states[i]);
for(unsigned i=0;i<64;++i){struct old_record a={0};struct new_record z={.reserved=17};struct node outside={.value=123+i};
unsigned slot=i%3;
if(i==31){rt_migration_state_init(&states[1]);expected[1]=0;}
static const unsigned char text[]="retained union state";
a.state.hint=i%2?hot:cold;a.state.checkpoint=i+9;a.state.nodes[0].value=i;a.state.nodes[1].value=~(u64)i;a.state.nodes[0].next=&a.state.nodes[1];a.state.nodes[1].next=i%2?0:&a.state.nodes[0];a.state.nodes[0].read=&a.state.nodes[1];a.state.tail.head=&a.state.nodes[i%2];a.state.tail.epoch=i+1;
if(i%3==0)a.state.value.numeric=0xfedcba9876543210UL+i;
else if(i%3==1)a.state.value.pointer=&outside;
else a.state.value.callback=callback;
if(i%2)a.state.link=&outside;else a.state.count=0x8765432100000000UL+i;
a.state.writable.length=i+1;a.state.writable.text=text;
assert(!rt_migrate_forward_state(&a,&z,&states[slot]));++copies;
assert(!memcmp(&a.state.value,&z.state.value,sizeof(a.state.value)));
assert(!memcmp(&a.state.writable,&z.state.writable,sizeof(a.state.writable)));
assert(i%2?z.state.link==&outside:z.state.count==a.state.count);
if(i%3==1)assert(z.state.value.pointer->value==outside.value);
if(i%3==2)z.state.value.callback();
assert(z.state.hint==a.state.hint && z.state.checkpoint==i+9 && z.reserved==expected[slot] && z.state.nodes[0].read==&z.state.nodes[1] && z.state.nodes[0].next==&z.state.nodes[1] && z.state.tail.head==&z.state.nodes[i%2] && z.state.tail.epoch==i+1);
z.state.value.numeric=0x123456789abcdef0UL+i;z.state.link=&outside;z.state.writable.length+=19;
z.state.nodes[0].value+=7;z.reserved=i+100;expected[slot]=z.reserved;
assert(!rt_migrate_reverse_state(&z,&a,&states[slot]));++copies;
assert(!memcmp(&a.state.value,&z.state.value,sizeof(a.state.value)));
assert(!memcmp(&a.state.writable,&z.state.writable,sizeof(a.state.writable)));
assert(a.state.link==&outside && a.state.writable.text==text && a.state.writable.length==i+20);
assert(a.state.nodes[0].value==i+7 && a.state.tail.head==&a.state.nodes[i%2]);
a.state.nodes[0].value+=13;
assert(!rt_migrate_forward_state(&a,&z,&states[slot]));++copies;
assert(z.reserved==expected[slot] && z.state.nodes[0].value==a.state.nodes[0].value);
assert(!rt_migrate_reverse_state(&z,&a,&states[slot]));++copies;
unsigned char before[sizeof(z)];memcpy(before,&z,sizeof(z));
a.state.tail.head=&outside;assert(!rt_migrate_forward_state(&a,&z,&states[slot])&&z.state.tail.head==&outside);++refusals;a.state.tail.head=&a.state.nodes[0];
a.state.write_address=(u64 *)&a.state.fixed;assert(!rt_migrate_forward_state(&a,&z,&states[slot])&&z.state.write_address==a.state.write_address);++refusals;a.state.write_address=0;
}assert(copies==256 && refusals==128);puts("256");}
''')
  recipe=chr(10).join([
   '.PHONY: all','all: test',
   'schema.o: schema.c types.h',chr(9)+'clang-18 -target bpf -O2 -g -c schema.c -o schema.o',
   'generated.c: schema.o '+str(tool),chr(9)+str(tool)+' schema.o old_record schema.o new_record types.h reserved=0 generated.c plan.json --empty-unions',
   'test: test.c generated.c types.h',chr(9)+'clang-18 -O2 -static -Wall -Wextra -Werror test.c -o test',''])
  write('Makefile',recipe)
  subprocess.run(['make','-C',str(d),'all'],check=True)
  plan=json.loads((d/'plan.json').read_text());assert plan['opaque_union_views']==3 and plan['empty_flexible_tails']==1 and plan['empty_union_leaves']==0
  assert run([d/'test']).stdout.strip()=='256'
  result=dict(successful_copies=256,host='passed',opaque_union_views=3,scope='generated C union and per-object added-state preservation; typed contained references; no eBPF admission or union-pointer relocation claim')
  if a.kernel_image:
   from tools.kvm_guest import guest
   guest(d/'guest-data',d/'kvm',a.kernel_image,{'witness':d/'test'},'/witness > /output/copies'+chr(10),'union-values',memory_mib=2048,timeout_seconds=180,retire_staging=True)
   raw=d/'kvm/union-values'
   assert gzip.decompress((raw/'launch.rc.gz').read_bytes()).strip()==b'0'
   assert gzip.decompress((raw/'copies.gz').read_bytes()).strip()==b'256'
   result['native_kvm']='passed'
  (d/'union-values.json').write_text(json.dumps(result,indent=2)+chr(10));print(json.dumps(result))

if __name__=='__main__':main()
