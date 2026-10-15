#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Check native allocation identity, member call contracts and initializer reachability."""
import argparse,os,subprocess,tempfile
from pathlib import Path

def command(args):
 p=subprocess.run(list(map(str,args)),capture_output=True,text=True)
 assert p.returncode==0,p.stdout+p.stderr
 return p.stdout

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--driver',type=Path,required=True);parser.add_argument('--field-tool',type=Path);args=parser.parse_args()
 schema='''struct node { unsigned long value; void *next; };
struct other { unsigned long value; void *next; };
struct root { unsigned long count; struct node member; void (*callback)(void); void *cookie; };
struct root state, peer;
struct root init_state __attribute__((section(".init.data")));
struct root cpu_state __attribute__((section(".data..percpu")));
struct root after_init __attribute__((section(".data..ro_after_init")));
struct root array_state[2];
unsigned long ticks;
void native_consume(struct node *p) { p->value++; }
void native_other(struct other *p) { p->value++; }
void native_whole(struct root *p) { p->count++; }
unsigned native_scalar(struct node *p,unsigned value) { return p->value+value; }
'''
 declarations=schema[:schema.index('void native_consume')]+'''void native_consume(struct node *p);void native_other(struct other *p);void native_whole(struct root *p);
unsigned native_scalar(struct node *p,unsigned value);
extern void ordinary(void *);extern void *escaped;
'''
 cases=[
  ('embedded_call','native_consume(&state.member);return 0;',True,1,''),
  ('scalar_argument','return native_scalar(&state.member,(unsigned)x);',True,1,''),
  ('mixed_read','native_consume(&state.member);return state.count;',True,1,''),
  ('mixed_write','state.count=x;native_consume(&state.member);return 0;',True,1,''),
  ('pointer_presence','native_consume(&state.member);return state.cookie==0;',True,1,''),
  ('pointer_identity','native_consume(&state.member);return state.cookie==p;',True,1,''),
  ('whole_object','state.count=x;native_whole(&state);return 0;',True,1,''),
  ('linked_scalar_read','native_consume(&state.member);return *(volatile unsigned long*)&ticks;',True,1,'ticks'),
  ('repeated_calls','native_consume(&state.member);native_consume(&state.member);return 0;',True,1,''),
  ('unreachable_initializer_callback','native_consume(&state.member);return state.count;',True,1,'dead_callback'),
  ('retained_callback','initializer_callback();native_consume(&state.member);return state.count;',False,0,'live_callback'),
  ('other_entry_callback','native_consume(&state.member);return state.count;',False,0,'other_entry'),
  ('pointer_dereference','native_consume(&state.member);return *(unsigned long*)state.cookie;',False,0,''),
  ('pointer_escape','native_consume(&state.member);ordinary(state.cookie);return 0;',False,0,''),
  ('pointer_store','state.cookie=p;native_consume(&state.member);return 0;',False,0,''),
  ('dynamic_offset','native_consume(&state.member);return ((unsigned long*)&state)[x];',False,0,''),
  ('outside_object','native_consume(&state.member);((unsigned long*)&state)[20]=x;return 0;',False,0,''),
  ('other_nominal_type','native_other((struct other*)&state.member);return 0;',False,0,''),
  ('unknown_call','ordinary(&state.member);return 0;',False,0,''),
  ('address_escape','escaped=&state;native_consume(&state.member);return 0;',False,0,''),
  ('init_storage','native_consume(&init_state.member);return 0;',False,0,'init'),
  ('cpu_storage','native_consume(&cpu_state.member);return 0;',False,0,'cpu'),
  ('readonly_after_init','native_consume(&after_init.member);return 0;',False,0,'after_init'),
  ('array_storage','native_consume(&array_state[0].member);return 0;',False,0,'array'),
  ('mismatched_layout','native_consume(&state.member);return state.count;',False,0,'layout'),
  ('missing_contract','native_consume(&state.member);return 0;',False,0,'missing_contract'),
  ('no_entry','native_consume(&state.member);return 0;',False,0,'no_entry'),
 ]
 with tempfile.TemporaryDirectory(prefix='native-global-objects-') as folder:
  w=Path(folder);(w/'image.c').write_text(schema)
  command(['clang-18','-g','-O0','-target','bpf','-c',w/'image.c','-o',w/'image.btf'])
  for label,body,accepted,helpers,change in cases:
   data=declarations
   symbol='init_state' if change=='init' else 'cpu_state' if change=='cpu' else 'array_state' if change=='array' else 'after_init' if change=='after_init' else 'state'
   if change=='layout':data=data.replace('unsigned long count;','unsigned long count, extra;')
   callback=change in ('dead_callback','live_callback','other_entry')
   if callback:
    data=data.replace('struct root state, peer;','void initializer_callback(void);struct root state={.callback=initializer_callback},peer;')
    data+='__attribute__((noinline)) void initializer_callback(void){ *(volatile unsigned long*)state.cookie=7; }\n'
   section='' if change=='no_entry' else '__attribute__((section("syscall")))'
   data+=section+' unsigned long caller(unsigned long x,void*p){'+body+'}\n'
   if change=='other_entry':data+='__attribute__((section("syscall"))) void second_entry(void){initializer_callback();}\n'
   (w/'source.c').write_text(data);before=w/(label+'-before.bc');after=w/(label+'-after.bc')
   command(['clang-18','-g','-O1','-target','bpf','-emit-llvm','-c',w/'source.c','-o',before])
   flags=[] if change=='missing_contract' else ['contracts']
   result=command([args.driver.absolute(),before,w/'image.btf',after,*flags]);text=command(['llvm-dis-18',after,'-o','-'])
   line=next(x for x in text.splitlines() if x.startswith('@'+symbol+' ='))
   assert ('section ".ksyms"' in line)==accepted,(label,result,line)
   definitions=[x for x in text.splitlines() if x.startswith('define ') and '@__ebpfos_native_member_' in x]
   assert len(definitions)==helpers,(label,definitions)
   if helpers:assert '!"arg:trusted"' in text,label
   if change=='ticks':assert any(x.startswith('@ticks =') and 'section ".ksyms"' in x for x in text.splitlines()),label
   if change=='dead_callback':assert not any('@initializer_callback(' in x for x in text.splitlines() if x.startswith('define ')),label
   if change in ('live_callback','other_entry'):assert any('@initializer_callback(' in x for x in text.splitlines() if x.startswith('define ')),label
   again=w/'again.bc';command([args.driver.absolute(),after,w/'image.btf',again])
   normalized=lambda p:'\n'.join(x for x in command(['llvm-dis-18',p,'-o','-']).splitlines() if not x.startswith('; ModuleID ='))
   assert normalized(after)==normalized(again),label
   print(label+' PASS',flush=True)
  if args.field_tool:
   shape='struct padded { unsigned long first; unsigned long second __attribute__((aligned(64))); }; struct padded padded;\n'
   (w/'padding-image.c').write_text(shape)
   command(['clang-18','-g','-O0','-target','bpf','-c',w/'padding-image.c','-o',w/'padding.btf'])
   for label,body,change,span in [
     ('padded_scalar_write','padded.second=x;','',True),
     ('padding_refusal','((unsigned char*)&padded)[32]=x;','',False),
     ('changed_field_width','padded.second=x;','width',False),
     ('padded_atomic_write','__atomic_fetch_add(&padded.second,x,__ATOMIC_RELAXED);','',True),
   ]:
    declaration=shape.replace('long second','int second') if change=='width' else shape
    (w/'padding-source.c').write_text(declaration+'void writer(unsigned long x){'+body+'}\n')
    command(['clang-18','-g','-O1','-target','bpf','-emit-llvm','-c',w/'padding-source.c','-o',w/'padding.bc'])
    command([args.field_tool.absolute(),'--input',w/'padding.bc','--btf',w/'padding.btf','--table',w/'scalar.tsv','--report',w/'writes.tsv','--load-table',w/'fields.tsv'])
    rows=[line.split('\t') for line in (w/'fields.tsv').read_text().splitlines()[1:] if line]
    assert (bool(rows)==span),(label,rows)
    if span:assert len(rows)==1 and rows[0][0]=='writer' and rows[0][2:]==['64','8'],(label,rows)
    print(label+' PASS',flush=True)
if __name__=='__main__':main()
