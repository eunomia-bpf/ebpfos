#!/usr/bin/env python3
"""Contained void/RCU references; external and other address spaces still refuse."""
import argparse,json,subprocess,tempfile
from pathlib import Path

def run(args):
 p=subprocess.run(list(map(str,args)),capture_output=True,text=True);assert not p.returncode,p.stdout+p.stderr;return p.stdout

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tool',required=True,type=Path);p.add_argument('--previous-tool',required=True,type=Path);a=p.parse_args()
 with tempfile.TemporaryDirectory(prefix='rt-owned-void-') as directory:
  d=Path(directory)
  fields='struct node nodes[2];struct node __attribute__((btf_type_tag("rcu"))) *rcu;void *opaque;const void *readonly;const unsigned long identity;unsigned long storage;void __attribute__((btf_type_tag("user"))) *user;void __attribute__((btf_type_tag("percpu"))) *cpu;void (*done)(void);'
  (d/'types.h').write_text('struct node {unsigned long value;struct node *next;};\nstruct old_record {'+fields+'};\nstruct new_record {unsigned long reserved;'+fields+'};\n')
  (d/'schema.c').write_text('#include "types.h"\nstruct old_record old_schema;struct new_record new_schema;\n')
  run(['clang-18','-target','bpf','-O2','-g','-c',d/'schema.c','-o',d/'schema.o'])
  for label,tool in [('previous',a.previous_tool),('current',a.tool)]:
   work=d/label;work.mkdir();run([tool.resolve(),d/'schema.o','old_record',d/'schema.o','new_record','../types.h','reserved=0',work/'generated.c',work/'plan.json',*(['--owned-references'] if label=='current' else [])])
   plan=json.loads((work/'plan.json').read_text());refs={r['field']:r['targets'] for r in plan['references']}
   assert not refs['.user'] and not refs['.cpu'] and not refs['.done']
   if label=='current':assert refs['.rcu']==['.nodes[0]','.nodes[1]'] and '.identity' not in refs['.opaque'] and '.identity' in refs['.readonly']
   else:assert not refs['.rcu'] and not refs['.opaque']
   (work/'test.c').write_text('''#include <assert.h>
#include <string.h>
#include <stdio.h>
#include "generated.c"
static void callback(void){}
int main(void){unsigned copies=0,refusals=0;
 for(unsigned choice=0;choice<6;++choice){
  struct old_record a={.identity=17};struct new_record z={.reserved=7,.identity=17};
  a.nodes[0].value=100+choice;a.nodes[1].value=200+choice;a.nodes[0].next=&a.nodes[1];a.nodes[1].next=&a.nodes[0];a.rcu=&a.nodes[choice%2];a.readonly=&a.identity;
  void *old_targets[]={&a.nodes[0],&a.nodes[1],&a.nodes[0].value,&a.storage,&a.opaque,0};
  void *new_targets[]={&z.nodes[0],&z.nodes[1],&z.nodes[0].value,&z.storage,&z.opaque,0};
  a.opaque=old_targets[choice];a.storage=300+choice;
#ifdef PREVIOUS
  unsigned char before[sizeof(z)];memcpy(before,&z,sizeof(z));
  assert(rt_migrate_forward(&a,&z)==-34 && !memcmp(before,&z,sizeof(z)));++refusals;
#else
  assert(!rt_migrate_forward(&a,&z));++copies;assert(!z.reserved && z.rcu==&z.nodes[choice%2] && z.opaque==new_targets[choice] && z.readonly==&z.identity && z.storage==a.storage);
  z.nodes[0].value+=31;assert(!rt_migrate_reverse(&z,&a));++copies;assert(a.nodes[0].value==z.nodes[0].value && a.opaque==old_targets[choice] && a.readonly==&a.identity && a.rcu==&a.nodes[choice%2]);
  unsigned char before[sizeof(z)];memcpy(before,&z,sizeof(z));struct node external={0};
#define REFUSE(field,value) do {__typeof__(a.field) saved=a.field;a.field=value;assert(rt_migrate_forward(&a,&z)==-34 && !memcmp(before,&z,sizeof(z)));a.field=saved;++refusals;} while(0)
  REFUSE(opaque,&external);REFUSE(rcu,&external);REFUSE(user,&a.nodes[0]);REFUSE(cpu,&a.nodes[0]);REFUSE(done,callback);REFUSE(opaque,(void *)&a.identity);
  z.reserved=1;unsigned char saved[sizeof(a)];memcpy(saved,&a,sizeof(a));assert(rt_migrate_reverse(&z,&a)==-34 && !memcmp(saved,&a,sizeof(a)));++refusals;
#endif
  (void)new_targets;
 }
 printf("{\\"copies\\":%u,\\"pre_store_refusals\\":%u}\\n",copies,refusals);return 0;}
''')
   run(['clang-18','-O2','-Wall','-Wextra','-Werror',*(['-DPREVIOUS','-Wno-unused-function'] if label=='previous' else []),work/'test.c','-o',work/'test'])
   result=json.loads(run([work/'test']));assert result==({'copies':0,'pre_store_refusals':6} if label=='previous' else {'copies':12,'pre_store_refusals':42}),result
  # More than512 leaves exercises bounded validation before any copy,
  # including a bad final pointer after hundreds of mutable scalar fields.
  fields='struct node nodes[40];unsigned long values[600];void *opaque;struct node *last;'
  (d/'types.h').write_text('struct node {unsigned long value;struct node *next;};\nstruct old_record {'+fields+'};\nstruct new_record {unsigned long reserved;'+fields+'};\n')
  run(['clang-18','-target','bpf','-O2','-g','-c',d/'schema.c','-o',d/'schema.o'])
  run([a.tool.resolve(),d/'schema.o','old_record',d/'schema.o','new_record','types.h','reserved=0',d/'generated.c',d/'plan.json','--owned-references'])
  (d/'large.c').write_text('''#include <assert.h>
#include <string.h>
#include "generated.c"
int main(void){for(unsigned phase=0;phase<8;++phase){
 struct old_record a={0};struct new_record z;memset(&z,0xa5,sizeof(z));
 for(unsigned i=0;i<40;++i){a.nodes[i].value=phase*100+i;a.nodes[i].next=&a.nodes[(i+phase)%40];}
 for(unsigned i=0;i<600;++i)a.values[i]=phase*1000+i;
 a.opaque=&a.values[phase];a.last=&a.nodes[phase];
 unsigned char before[sizeof(z)];memcpy(before,&z,sizeof(z));struct node external={0};a.last=&external;
 assert(rt_migrate_forward(&a,&z)==-34 && !memcmp(before,&z,sizeof(z)));a.last=&a.nodes[phase];
 assert(!rt_migrate_forward(&a,&z) && !z.reserved && z.opaque==&z.values[phase] && z.last==&z.nodes[phase]);
 for(unsigned i=0;i<40;++i)assert(z.nodes[i].value==a.nodes[i].value && z.nodes[i].next==&z.nodes[(i+phase)%40]);
 z.values[599]+=17;assert(!rt_migrate_reverse(&z,&a) && a.values[599]==z.values[599] && a.opaque==&a.values[phase] && a.last==&a.nodes[phase]);
}return 0;}
''')
  run(['clang-18','-O2','-Wall','-Wextra','-Werror',d/'large.c','-o',d/'large']);run([d/'large'])
 print(json.dumps(dict(copies=12,pre_store_refusals=42,previous_nonnull_refusals=6,void_owned_subobject_kinds=6,large_graph_copies=16,large_graph_late_refusals=8,rcu_tags_preserved=True,user_percpu_function_external_and_const_refuse=True,scope='host BTF generator diagnostics; KVM evidence separate')))
if __name__=='__main__':main()
