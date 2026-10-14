#!/usr/bin/env python3
"""Host checks for empty union values; execution evidence comes from RT KVM."""
import argparse,json,subprocess,tempfile
from pathlib import Path

def run(argv):
 r=subprocess.run(list(map(str,argv)),capture_output=True,text=True)
 assert not r.returncode,r.stdout+r.stderr
 return r.stdout
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tool',type=Path,required=True);a=p.parse_args()
 with tempfile.TemporaryDirectory(prefix='rt-empty-union-') as directory:
  d=Path(directory)
  (d/'types.h').write_text('''typedef unsigned long u64;
enum hint : unsigned char {cold=0,hot=250};
struct node {u64 value;struct node *next;const struct node *read;};
struct tail {unsigned count;struct {unsigned epoch;struct node *head;};struct node objects[0];};
union mixed {struct node *pointer;u64 numeric;void (*callback)(void);};
struct name {unsigned length;const unsigned char *text;};
struct state {struct node nodes[2];enum hint hint;u64 *write_address;const u64 fixed;struct {union {u64 checkpoint;u64 stamp;};};union mixed value;union {struct node *link;struct {u64 count;};};union {struct name writable;const struct name readonly;};struct tail tail;};
struct old_record {struct state state;};
struct new_record {u64 reserved;struct state state;};
''')
  (d/'schema.c').write_text('#include "types.h"\nstruct old_record a;struct new_record z;\n')
  run(['clang-18','-target','bpf','-O2','-g','-c',d/'schema.c','-o',d/'schema.o'])
  argv=[a.tool.resolve(),d/'schema.o','old_record',d/'schema.o','new_record','types.h','reserved=0',d/'generated.c',d/'plan.json']
  refused=subprocess.run(list(map(str,argv)),capture_output=True,text=True);assert refused.returncode
  run([*argv,'--empty-unions']);plan=json.loads((d/'plan.json').read_text());assert plan['empty_union_views']==3 and plan['empty_flexible_tails']==1
  (d/'test.c').write_text('''#include <assert.h>
#include <string.h>
#include <stdio.h>
#include "generated.c"
static void done(void){}
int main(void){unsigned copies=0,refusals=0;
for(unsigned i=0;i<64;++i){struct old_record a={0};struct new_record z={.reserved=17};struct node outside={0};
a.state.hint=i%2?hot:cold;a.state.checkpoint=i+9;a.state.nodes[0].value=i;a.state.nodes[1].value=~(u64)i;a.state.nodes[0].next=&a.state.nodes[1];a.state.nodes[1].next=i%2?0:&a.state.nodes[0];a.state.nodes[0].read=&a.state.nodes[1];a.state.tail.head=&a.state.nodes[i%2];a.state.tail.epoch=i+1;
assert(!rt_migrate_forward(&a,&z));++copies;assert(z.state.hint==a.state.hint && z.state.checkpoint==i+9 && !z.reserved && z.state.nodes[0].read==&z.state.nodes[1] && z.state.nodes[0].next==&z.state.nodes[1] && z.state.tail.head==&z.state.nodes[i%2] && z.state.tail.epoch==i+1);
z.state.nodes[0].value+=7;assert(!rt_migrate_reverse(&z,&a));++copies;assert(a.state.nodes[0].value==i+7 && a.state.tail.head==&a.state.nodes[i%2]);
unsigned char before[sizeof(z)];memcpy(before,&z,sizeof(z));
a.state.value.pointer=&outside;assert(rt_migrate_forward(&a,&z)==-34&&!memcmp(before,&z,sizeof(z)));++refusals;a.state.value.pointer=0;
a.state.value.numeric=1;assert(rt_migrate_forward(&a,&z)==-34&&!memcmp(before,&z,sizeof(z)));++refusals;a.state.value.numeric=0;
a.state.value.callback=done;assert(rt_migrate_forward(&a,&z)==-34&&!memcmp(before,&z,sizeof(z)));++refusals;a.state.value.callback=0;
a.state.count=1;assert(rt_migrate_forward(&a,&z)==-34&&!memcmp(before,&z,sizeof(z)));++refusals;a.state.count=0;
a.state.tail.head=&outside;assert(rt_migrate_forward(&a,&z)==-34&&!memcmp(before,&z,sizeof(z)));++refusals;a.state.tail.head=&a.state.nodes[0];
a.state.write_address=(u64 *)&a.state.fixed;assert(rt_migrate_forward(&a,&z)==-34&&!memcmp(before,&z,sizeof(z)));++refusals;a.state.write_address=0;
struct new_record bad={.state={.writable={.length=1}}};unsigned char saved[sizeof(bad)];memcpy(saved,&bad,sizeof(bad));assert(rt_migrate_forward(&a,&bad)==-34&&!memcmp(saved,&bad,sizeof(bad)));++refusals;
struct old_record named={.state={.writable={.text=(const unsigned char *)"x"}}};assert(rt_migrate_forward(&named,&z)==-34&&!memcmp(before,&z,sizeof(z)));++refusals;
}printf("{\\"successful_copies\\":%u,\\"pre_store_refusals\\":%u}\\n",copies,refusals);}
''')
  run(['clang-18','-O2','-Wall','-Wextra','-Werror',d/'test.c','-o',d/'test']);counts=json.loads(run([d/'test']));assert counts==dict(successful_copies=128,pre_store_refusals=512)
 print(json.dumps(dict(**counts,empty_union_views=3,empty_flexible_tails=1,default_policy_refuses=True,scope='host diagnostics; no KVM claim')))
if __name__=='__main__':main()
