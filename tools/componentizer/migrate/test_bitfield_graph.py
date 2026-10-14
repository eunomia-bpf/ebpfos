#!/usr/bin/env python3
"""Host diagnostics for empty C records and retained integer bitfields."""
import argparse,json,subprocess,tempfile
from pathlib import Path

def run(argv):
 r=subprocess.run(list(map(str,argv)),capture_output=True,text=True)
 assert r.returncode==0,r.stdout+r.stderr
 return r.stdout

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tool',required=True,type=Path);p.add_argument('--previous-tool',required=True,type=Path);a=p.parse_args()
 with tempfile.TemporaryDirectory(prefix='rt-bitfield-') as directory:
  d=Path(directory)
  (d/'types.h').write_text('''struct empty {};
struct node {unsigned long value;};
struct state {union {struct {unsigned long start,end;};unsigned long short_view;};unsigned pre;struct empty empty;unsigned lo:3;int signed_value:7;_Bool ready:1;const unsigned fixed:5;unsigned hi:9;struct node node;struct node *link;struct empty *empty_address;struct node __attribute__((btf_type_tag("rcu"))) *domain;};
struct old_record {struct state state;};struct new_record {unsigned long reserved;struct state state;};
''')
  (d/'schema.c').write_text('#include "types.h"\nstruct old_record a;struct new_record z;\n')
  run(['clang-18','-target','bpf','-O2','-g','-c',d/'schema.c','-o',d/'schema.o'])
  args=[d/'schema.o','old_record',d/'schema.o','new_record','types.h','reserved=0',d/'generated.c',d/'plan.json','--empty-unions']
  old=subprocess.run(list(map(str,[a.previous_tool.resolve(),*args])),capture_output=True,text=True);assert old.returncode
  run([a.tool.resolve(),*args]);plan=json.loads((d/'plan.json').read_text());assert plan['empty_records']==1 and plan['bitfield_leaves']==5
  (d/'test.c').write_text('''#include <assert.h>
#include <string.h>
#include <stdio.h>
#include "generated.c"
int main(void){unsigned copies=0,refusals=0;for(unsigned i=0;i<64;++i){
struct old_record a={.state={.fixed=17}};struct new_record z={.reserved=77,.state={.fixed=17}};
a.state.start=~(unsigned long)i;a.state.end=i*4096;a.state.pre=i*17;a.state.lo=i%8;a.state.signed_value=(int)i-32;a.state.ready=i%2;a.state.hi=511-i;a.state.node.value=~(unsigned long)i;a.state.link=&a.state.node;
assert(!rt_migrate_forward(&a,&z));++copies;assert(z.state.start==~(unsigned long)i&&z.state.end==i*4096&&!z.reserved&&z.state.pre==a.state.pre&&z.state.lo==a.state.lo&&z.state.signed_value==(int)i-32&&z.state.ready==i%2&&z.state.fixed==17&&z.state.hi==511-i&&z.state.node.value==~(unsigned long)i&&z.state.link==&z.state.node);
z.state.signed_value=-z.state.signed_value-1;assert(!rt_migrate_reverse(&z,&a));++copies;assert(a.state.signed_value==31-(int)i&&a.state.link==&a.state.node);
unsigned char before[sizeof(z)];memcpy(before,&z,sizeof(z));
a.state.empty_address=&a.state.empty;assert(rt_migrate_forward(&a,&z)==-34&&!memcmp(before,&z,sizeof(z)));++refusals;a.state.empty_address=0;
a.state.domain=&a.state.node;assert(rt_migrate_forward(&a,&z)==-34&&!memcmp(before,&z,sizeof(z)));++refusals;a.state.domain=0;
struct new_record wrong={.state={.fixed=3}};unsigned char saved[sizeof(wrong)];memcpy(saved,&wrong,sizeof(wrong));assert(rt_migrate_forward(&a,&wrong)==-34&&!memcmp(saved,&wrong,sizeof(wrong)));++refusals;
z.reserved=1;unsigned char aa[sizeof(a)];memcpy(aa,&a,sizeof(a));assert(rt_migrate_reverse(&z,&a)==-34&&!memcmp(aa,&a,sizeof(a)));++refusals;
}printf("{\\"copies\\":%u,\\"pre_store_refusals\\":%u}\\n",copies,refusals);}
''')
  run(['clang-18','-O2','-Wall','-Wextra','-Werror','-Wno-ignored-attributes',d/'test.c','-o',d/'test']);counts=json.loads(run([d/'test']));assert counts==dict(copies=128,pre_store_refusals=256)
 print(json.dumps(dict(**counts,empty_records=1,bitfields=5,previous_tool_refused=True,previous_refusal=old.stderr.strip(),qualified_pointer_nonnull_refused=True,scope='host diagnostics only')))
if __name__=='__main__':main()
