#!/usr/bin/env python3
"""Mutable numeric union views copy; const objects and partial covers still refuse."""
import argparse,json,subprocess,tempfile
from pathlib import Path

def run(argv):
 r=subprocess.run(list(map(str,argv)),capture_output=True,text=True);assert not r.returncode,r.stdout+r.stderr;return r.stdout

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tool',required=True,type=Path);p.add_argument('--previous-tool',required=True,type=Path);a=p.parse_args()
 with tempfile.TemporaryDirectory(prefix='rt-mutable-union-') as directory:
  d=Path(directory)
  (d/'types.h').write_text('''typedef unsigned long u64;
struct flags {union {const u64 read[2];struct {u64 words[2];} write;};};
struct fixed {union {const u64 first;const u64 second;};};
struct partial {union {const u64 whole;unsigned low;};};
struct node {u64 value;struct node *next;};
struct state {union {const u64 read[2];struct {u64 words[2];} write;};const struct flags frozen;struct fixed fixed;struct partial partial;struct node node;};
struct old_record {struct state state;};
struct new_record {u64 reserved;struct state state;};
''')
  (d/'schema.c').write_text('#include "types.h"\nstruct old_record a;struct new_record z;\n')
  run(['clang-18','-target','bpf','-g','-O2','-c',d/'schema.c','-o',d/'schema.o'])
  counts=[]
  for label,tool in [('previous',a.previous_tool),('current',a.tool)]:
   w=d/label;w.mkdir();run([tool.resolve(),d/'schema.o','old_record',d/'schema.o','new_record','../types.h','reserved=0',w/'generated.c',w/'plan.json'])
   plan=json.loads((w/'plan.json').read_text());code=(w/'generated.c').read_text()
   assert plan['readonly_leaves']==(3 if label=='current' else 4)
   assert ('state.write' in code)==(label=='current')
   if label=='current':assert '&target->state.write,&source->state.write,16' in code and 'target->state.frozen.write' not in code
   (w/'test.c').write_text('''#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "generated.c"
#define VALUES .frozen={.read={17,29}},.fixed={.first=43},.partial={.whole=61}
int main(void){unsigned copies=0,refusals=0;
 for(unsigned i=0;i<64;++i){
  struct old_record a={.state={VALUES,.write={{0xfedcba9876543210UL+i,0x123456789abcdef0UL-i}},.node={.value=100+i}}};
  struct new_record z={.reserved=7,.state={VALUES,.write={{11,22}},.node={.value=19}}};
  a.state.node.next=&a.state.node;
#ifdef PREVIOUS
  unsigned char before[sizeof(z)];memcpy(before,&z,sizeof(z));assert(rt_migrate_forward(&a,&z)==-34&&!memcmp(before,&z,sizeof(z)));++refusals;
#else
  assert(!rt_migrate_forward(&a,&z)&&!z.reserved&&z.state.node.next==&z.state.node);++copies;
  assert(!memcmp(&a.state.write,&z.state.write,sizeof(a.state.write)));
  z.state.write.words[0]^=0xfedcba9876543210UL;z.state.write.words[1]+=i+31;
  assert(!rt_migrate_reverse(&z,&a)&&a.state.node.next==&a.state.node);++copies;
  assert(!memcmp(&a.state.write,&z.state.write,sizeof(a.state.write)));
  struct new_record bad_frozen={.state={.frozen={.read={18,29}},.fixed={.first=43},.partial={.whole=61}}};
  struct new_record bad_fixed={.state={.frozen={.read={17,29}},.fixed={.first=44},.partial={.whole=61}}};
  struct new_record bad_partial={.state={.frozen={.read={17,29}},.fixed={.first=43},.partial={.whole=62}}};
#define REFUSE(target) do {unsigned char b[sizeof(target)];memcpy(b,&target,sizeof(target));assert(rt_migrate_forward(&a,&target)==-34&&!memcmp(b,&target,sizeof(target)));++refusals;} while(0)
  REFUSE(bad_frozen);REFUSE(bad_fixed);REFUSE(bad_partial);
  struct node external={0};a.state.node.next=&external;REFUSE(z);a.state.node.next=&a.state.node;
  z.reserved=1;unsigned char before[sizeof(a)];memcpy(before,&a,sizeof(a));assert(rt_migrate_reverse(&z,&a)==-34&&!memcmp(before,&a,sizeof(a)));++refusals;
#endif
 }
 printf("{\\"copies\\":%u,\\"refusals\\":%u}\\n",copies,refusals);return 0;}
''')
   run(['clang-18','-O2','-Wall','-Wextra','-Werror',*(['-DPREVIOUS'] if label=='previous' else []),w/'test.c','-o',w/'test']);r=json.loads(run([w/'test']));assert r==({'copies':0,'refusals':64} if label=='previous' else {'copies':128,'refusals':320});counts.append(dict(tool=label,**r))
 print(json.dumps(dict(copies=128,pre_store_refusals=320,previous_valid_inputs_refused=64,mutable_cover_bytes=16,genuine_const_and_partial_covers_preserved=True,results=counts,scope='host generator diagnostics; RT KVM separate')))
if __name__=='__main__':main()
