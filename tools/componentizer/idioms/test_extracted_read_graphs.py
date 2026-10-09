#!/usr/bin/env python3
"""Retained read graphs survive extraction; changed real bodies are rechecked."""
import argparse, csv, json, os, re, subprocess
from pathlib import Path

SOURCE=r'''
typedef unsigned long word;
struct node { struct node *volatile next; word value; };
extern word unknown(const struct node *);
__attribute__((noinline)) word leaf(word salt,const struct node *p) { return *(const volatile word *)&p->value ^ salt; }
word forwarded(const struct node *p,word salt) { const struct node *q=p->next;return q ? leaf(salt,q) : p->value+salt; }
word scalar_forwarded(const struct node *p,word salt) { return leaf(salt,p)+p->value; }
word writer(struct node *p) { return ++p->value; }
word write_forward(const struct node *p) { return writer(p->next); }
word unknown_forward(const struct node *p) { return unknown(p->next); }
word atomic_forward(const struct node *p) { return __atomic_load_n(&p->next->value,__ATOMIC_RELAXED); }
const struct node *incoming_result(const struct node *p) { if(p->value)return p;return 0; }
const struct node *loaded_result(const struct node *p) { return p->next; }
word tagged(const struct node __attribute__((btf_type_tag("owner"))) *p) { return p->next->value; }
word declared(const struct node *p __attribute__((btf_decl_tag("arg:ctx")))) { return p->next->value; }
typedef void callback_function(word);
typedef callback_function *callback;
struct callback_node { struct callback_node *volatile next; callback value; };
callback callback_result(const struct callback_node *p) { return p->next->value; }
callback callback_choice(const struct callback_node *p,word n) { return n ? p->next->value : 0; }
void callback_invoked(const struct callback_node *p) { p->next->value(3); }
callback callback_declared(const struct callback_node *p __attribute__((btf_decl_tag("arg:ctx")))) { return p->next->value; }
word copy_small(const unsigned char *p,word n) { word out=17;if(n&7)__builtin_memcpy(&out,p,n&7);return out; }
word copy_writer(unsigned char *p,word n) { word out=17;if(n&7)__builtin_memcpy(&out,p,n&7);p[0]=3;return out; }
word copy_unknown(const unsigned char *p,word n) { word out=17;if(n&7)__builtin_memcpy(&out,p,n&7);return out+unknown((const struct node *)p); }
word copy_declared(const unsigned char *p __attribute__((btf_decl_tag("arg:ctx"))),word n) { word out=17;if(n&7)__builtin_memcpy(&out,p,n&7);return out; }
word offset_leaf(const struct node *p) { return *(const volatile word *)&p->value; }
word guarded_offset(const struct node *p) { return p ? *(const volatile word *)&p->value : 17; }
__attribute__((nonnull(1))) word nonnull_offset(const struct node *p) { return *(const volatile word *)&p->value; }
'''

def main():
 p=argparse.ArgumentParser(__doc__);p.add_argument('--units',type=Path,required=True);p.add_argument('--plugin',type=Path,required=True);p.add_argument('--packet-plugin',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,args,env=None):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True,env=env);commands.append(dict(argv=args,returncode=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');(a.out/(label+'.log')).write_text(r.stdout+r.stderr);r.check_returncode();return r.stdout
 (a.out/'source.c').write_text(SOURCE);(a.out/'unrelated.c').write_text('unsigned long unrelated(unsigned long n){return n;}\n');common=['clang-18','-target','bpf','-mcpu=v3','-O1','-g']
 run('source',[*common,'-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc']);run('image',[*common,'-c',a.out/'unrelated.c','-o',a.out/'image.o']);env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'image.o').resolve()))
 run('prepare',[a.units,'--prepare','--input',a.out/'source.bc','--out',a.out/'prepared']);prepared=run('prepared-ir',['llvm-dis-18',a.out/'prepared/linked.bc','-o','-']);original=run('source-ir',['llvm-dis-18',a.out/'source.bc','-o','-'])
 def signature(text,name):return next(l for l in text.splitlines() if l.startswith('define ') and '@'+name+'(' in l)
 def body(text,name):return re.search(r'^define [^\n]*@'+name+r'\([^\n]*\{\n(.*?)^}',text,re.M|re.S).group(1)
 positive=('leaf','forwarded','scalar_forwarded','loaded_result','callback_result','callback_choice')
 excluded=('writer','write_forward','unknown_forward','atomic_forward','incoming_result','tagged','declared','callback_invoked','callback_declared','copy_writer','copy_unknown','copy_declared')
 for name in positive:assert '"ebpfos.read.graph"="read"' in signature(prepared,name),name
 for name in excluded:assert '"ebpfos.read.graph"' not in signature(prepared,name),name
 for name in (*positive,*excluded):
  left=[l.split(';')[0].strip().split(', !')[0] for l in body(original,name).splitlines() if not 'llvm.dbg.' in l and l.split(';')[0].strip()]
  right=[l.split(';')[0].strip().split(', !')[0] for l in body(prepared,name).splitlines() if not 'llvm.dbg.' in l and l.split(';')[0].strip()]
  assert left==right,name
 assert '@llvm.memcpy' in body(original,'copy_small')
 assert '@llvm.memcpy' not in body(prepared,'copy_small')
 assert '"ebpfos.address.value"="read"' in signature(prepared,'copy_small')
 assert 'load i8' in body(prepared,'copy_small')
 for name in ('copy_writer','copy_unknown','copy_declared'):
  assert '@llvm.memcpy' in body(prepared,name),name
 assert '"ebpfos.address.value"="read"' in signature(prepared,'offset_leaf')
 for name in ('guarded_offset','nonnull_offset'):
  assert '"ebpfos.address.value"' not in signature(prepared,name),name
 run('inventory',[a.units,'--inventory','--input',a.out/'prepared/linked.bc','--out',a.out/'inventory']);rows=list(csv.DictReader((a.out/'inventory/functions-0.tsv').open(),delimiter='\t'));row=next(r for r in rows if r['function']=='forwarded')
 run('extract',[a.units,'--input',a.out/'prepared/linked.bc','--start',row['id'],'--count','1','--out',a.out/'unit']);unit=a.out/'unit'/(row['id']+'.bc');unit_ir=run('unit-ir',['llvm-dis-18',unit,'-o','-']);assert re.search(r'^declare .*@leaf\(.*"ebpfos.read.graph"="read"',unit_ir,re.M) and re.search(r'^declare !dbg .*@leaf\(',unit_ir,re.M)
 run('types',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',unit,'-o',a.out/'typed.bc'],env);typed=run('typed-ir',['llvm-dis-18',a.out/'typed.bc','-o','-']);assert body(typed,'forwarded').count('call i64 @__ebpfos_read_')==2;assert 'load ptr' not in body(typed,'forwarded');run('object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/'typed.bc','-o',a.out/'typed.o'])
 for name in ('callback_result','callback_choice'):
  row=next(r for r in rows if r['function']==name)
  run(name+'-extract',[a.units,'--input',a.out/'prepared/linked.bc','--start',row['id'],'--count','1','--out',a.out/name])
  run(name+'-types',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',a.out/name/(row['id']+'.bc'),'-o',a.out/(name+'.bc')],env)
  typed_callback=run(name+'-ir',['llvm-dis-18',a.out/(name+'.bc'),'-o','-'])
  assert body(typed_callback,name).count('call i64 @__ebpfos_read_')==2 and 'load ptr' not in body(typed_callback,name),name
  run(name+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/(name+'.bc'),'-o',a.out/(name+'.o')])
 copy_row=next(r for r in rows if r['function']=='copy_small')
 run('copy-extract',[a.units,'--input',a.out/'prepared/linked.bc','--start',copy_row['id'],'--count','1','--out',a.out/'copy-unit'])
 run('copy-types',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',a.out/'copy-unit'/(copy_row['id']+'.bc'),'-o',a.out/'copy.bc'],env)
 copy_ir=run('copy-ir',['llvm-dis-18',a.out/'copy.bc','-o','-'])
 assert 'load i8' not in body(copy_ir,'copy_small') and 'call i64 @__ebpfos_read_8_a1' in body(copy_ir,'copy_small')
 run('copy-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/'copy.bc','-o',a.out/'copy.o'])
 if a.packet_plugin:
  # O2 can reconstruct the prepared byte loop as memcpy before type recovery
  # annotates the argument. The physical ABI must still close the actual body.
  plugins=['-load-pass-plugin='+str(a.plugin.resolve()),'-load-pass-plugin='+str(a.packet_plugin.resolve())]
  run('copy-optimized',['opt-18',*plugins,'-passes=default<O2>,ebpfos-btf-types,ebpfos-scalar-arg-packets,verify',a.out/'copy-unit'/(copy_row['id']+'.bc'),'-o',a.out/'copy-optimized.bc'],env)
  optimized_copy=run('copy-optimized-ir',['llvm-dis-18',a.out/'copy-optimized.bc','-o','-'])
  assert '@llvm.memcpy' not in body(optimized_copy,'copy_small') and 'call i64 @__ebpfos_read_8_a1' in body(optimized_copy,'copy_small')
  assert '!ebpfos.source.value-abi' in signature(optimized_copy,'copy_small')
  run('copy-optimized-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/'copy-optimized.bc','-o',a.out/'copy-optimized.o'])
  for name in ('offset_leaf','guarded_offset','nonnull_offset'):
   offset_row=next(r for r in rows if r['function']==name)
   run(name+'-extract',[a.units,'--input',a.out/'prepared/linked.bc','--start',offset_row['id'],'--count','1','--out',a.out/name])
   run(name+'-abi',['opt-18',*plugins,'-passes=default<O2>,ebpfos-btf-types,ebpfos-scalar-arg-packets,verify',a.out/name/(offset_row['id']+'.bc'),'-o',a.out/(name+'.bc')],env)
   offset_ir=run(name+'-ir',['llvm-dis-18',a.out/(name+'.bc'),'-o','-'])
   assert ('%scalar_tail' in signature(offset_ir,name))==(name=='offset_leaf'),name
   assert body(offset_ir,name).count('call i64 @__ebpfos_read_64_a8_volatile')==1,name
   # Existing reader bodies must not be outlined again into nested readers.
   reader_body=body(offset_ir,'__ebpfos_read_64_a8_volatile')
   assert 'call ' not in reader_body and 'load volatile i64' in reader_body,name
   run(name+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/(name+'.bc'),'-o',a.out/(name+'.o')])
 # Unused physical reader registers must carry scalar zeros, not caller stack pointers.
 for line in typed.splitlines():
  if re.search(r'call i64 @__ebpfos_read_',line):
   assert re.search(r', i64 0, i64 0, i64 0, i64 0\)',line),line
 # A scalar-only caller needs the same retained profile in its input ABI.
 scalar_row=next(r for r in rows if r['function']=='scalar_forwarded');run('scalar-extract',[a.units,'--input',a.out/'prepared/linked.bc','--start',scalar_row['id'],'--count','1','--out',a.out/'scalar-unit']);run('scalar-types',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',a.out/'scalar-unit'/(scalar_row['id']+'.bc'),'-o',a.out/'scalar.bc'],env);scalar_ir=run('scalar-ir',['llvm-dis-18',a.out/'scalar.bc','-o','-']);assert '!ebpfos.source.value-abi' in signature(scalar_ir,'scalar_forwarded');assert 'load i64' not in body(scalar_ir,'scalar_forwarded');assert '__ebpfos_read_' in body(scalar_ir,'scalar_forwarded')
 # The retained declaration profile cannot replace checking a real body.
 leaf_body=body(prepared,'leaf');load_line=next(l for l in leaf_body.splitlines() if 'load volatile i64' in l);address=re.search(r'load volatile i64, ptr ([^,]+)',load_line).group(1);changed_leaf=leaf_body.replace(load_line,'  store i64 77, ptr '+address+', align 8\n'+load_line);changed=prepared.replace(leaf_body,changed_leaf);(a.out/'changed.ll').write_text(changed)
 run('changed-types',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',a.out/'changed.ll','-o',a.out/'changed.bc'],env);changed_ir=run('changed-ir',['llvm-dis-18',a.out/'changed.bc','-o','-']);assert '__ebpfos_read_' not in body(changed_ir,'forwarded');assert 'store i64 77' in body(changed_ir,'leaf')
 # Re-preparation also removes stale profiles before bodies become declarations.
 run('changed-prepare',[a.units,'--prepare','--input',a.out/'changed.ll','--out',a.out/'changed-prepared']);changed_prepared=run('changed-prepared-ir',['llvm-dis-18',a.out/'changed-prepared/linked.bc','-o','-'])
 for name in ('leaf','forwarded','scalar_forwarded'):assert '"ebpfos.read.graph"' not in signature(changed_prepared,name),name
 # Missing profiles still exclude unknown callees after extraction.
 unknown_row=next(r for r in rows if r['function']=='unknown_forward');run('unknown-extract',[a.units,'--input',a.out/'prepared/linked.bc','--start',unknown_row['id'],'--count','1','--out',a.out/'unknown-unit']);run('unknown-types',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',a.out/'unknown-unit'/(unknown_row['id']+'.bc'),'-o',a.out/'unknown.bc'],env);unknown_ir=run('unknown-ir',['llvm-dis-18',a.out/'unknown.bc','-o','-']);assert '__ebpfos_read_' not in body(unknown_ir,'unknown_forward')
 summary=dict(retained_profiles=len(positive),scalar_forward_input_recovered=True,excluded_profiles=len(excluded),extracted_reads=2,callback_result_reads=4,callback_invocation_excluded=True,small_copy_profile=True,small_copy_checked_reads=True,optimized_copy_rechecked=bool(a.packet_plugin),copy_writer_escape_annotation_excluded=True,changed_body_rechecked=True,stale_profiles_removed=True,unknown_declaration_excluded=True,source_instructions_preserved=True,atomic_exclusion='LLVM only',stock_admission_claim=False,kvm_execution_claim=False);(a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
if __name__=='__main__':main()
