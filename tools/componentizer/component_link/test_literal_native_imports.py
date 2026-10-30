#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Native-name controls: real prototype import, ELF names and unchanged code."""
from pathlib import Path
import argparse,os,json,subprocess,re,ctypes
NATIVE='''typedef unsigned long word;
word ordinary(word x){return x;}
word zero___argument(void){return 7;}
word __u_literal___mix(word x,word y){return (x<<7 | x>>57)+y*0x9e3779b97f4a7c15UL;}
word multiple___middle___tail(word x){return x;}
word four____underscores(word x){return x;}
word ___leading(word x){return x;}
word literal___tail_(word x){return x+13;}
'''
SOURCE='''typedef unsigned long word;
extern word ordinary(word) __attribute__((section(".ksyms")));
extern word zero___argument(void) __attribute__((section(".ksyms")));
extern word __u_literal___mix(word,word) __attribute__((section(".ksyms")));
extern word multiple___middle___tail(word) __attribute__((section(".ksyms")));
extern word four____underscores(word) __attribute__((section(".ksyms")));
extern word ___leading(word) __attribute__((section(".ksyms")));
extern word literal___tail_(word) __attribute__((section(".ksyms")));
struct Context {word left,right,result;};
__attribute__((section("syscall"),used)) int literal_entry(struct Context*ctx){
 ctx->result=__u_literal___mix(ctx->left,ctx->right);return 0;}
word other(word x){return zero___argument()+ordinary(x)+multiple___middle___tail(x)+four____underscores(x)+___leading(x)+literal___tail_(x);}
char _license[] __attribute__((section("license"),used))="GPL";
'''
def main():
 p=argparse.ArgumentParser();p.add_argument('--plugin',type=Path,required=True);p.add_argument('--types',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--passes',default='ebpfos-component-subprograms',choices=['ebpfos-component-subprograms','ebpfos-component-elf']);p.add_argument('--baseline-plugin',type=Path);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,args,env=None,fail=False):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True,env=env);(a.out/(label+'.log')).write_bytes(r.stdout+r.stderr);commands.append(dict(label=label,argv=args,rc=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands));
  if fail:assert r.returncode!=0,label
  else:r.check_returncode()
  return (r.stdout+r.stderr).decode(errors='replace')
 for n,s in [('native',NATIVE),('source',SOURCE)]:
  (a.out/(n+'.c')).write_text(s);run(n+'-cc',['clang-18','-target','bpf','-O1','-g','-emit-llvm','-c',a.out/(n+'.c'),'-o',a.out/(n+'.bc')])
 run('native-object',['llc-18','-mtriple=bpf','-filetype=obj',a.out/'native.bc','-o',a.out/'native.o'])
 names=['zero___argument','ordinary','__u_literal___mix','multiple___middle___tail','four____underscores','___leading','literal___tail_'];(a.out/'native.def').write_text(''.join('NATIVE_FUNCTION('+n+','+n+',0)\n'for n in names));env={**os.environ,'EBPFOS_NATIVE_SET':str((a.out/'native.def').resolve()),'EBPFOS_TYPE_BTF':str((a.out/'native.o').resolve())}
 run('imports',['opt-18','-load-pass-plugin='+str(a.types.resolve()),'-passes=ebpfos-native-set,verify',a.out/'source.bc','-o',a.out/'before.bc'],env)
 if a.baseline_plugin:
  # Compare the new rule against the same emission pipeline. Other ELF
  # preparation optimizations need not preserve the pre-emission IR spelling.
  run('baseline',['opt-18','-load-pass-plugin='+str(a.baseline_plugin.resolve()),'-passes='+a.passes+',verify',a.out/'before.bc','-o',a.out/'baseline.bc'])
  (a.out/'before.bc').write_bytes((a.out/'baseline.bc').read_bytes())
 run('final',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes='+a.passes+',verify',a.out/'before.bc','-o',a.out/'after.bc'])
 run('repeated',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes='+a.passes+',verify',a.out/'after.bc','-o',a.out/'repeated.bc'])
 before=run('before-ir',['llvm-dis-18',a.out/'before.bc','-o','-']);after=run('after-ir',['llvm-dis-18',a.out/'after.bc','-o','-'])
 for n in ['__u_literal___mix','multiple___middle___tail','zero___argument','literal___tail_']:assert '@'+n+'___ebpfos_compiler('in after,n
 for n in ['ordinary','four____underscores','___leading']:assert '@'+n+'('in after and '@'+n+'___ebpfos_compiler('not in after,n
 for n in ['other','literal_entry']:
  def body(t):return re.search(r'^define[^\n]*@'+n+r'\([^\n]*\{\n(.*?)^}',t,re.M|re.S)[1]
  def normalized(t):return re.sub(r'!\d+','!slot',t).replace('___ebpfos_compiler','')
  assert normalized(body(before))==normalized(body(after)),n
 for arm in ['before','after','repeated']:run(arm+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/(arm+'.bc'),'-o',a.out/(arm+'.o')])
 assert(a.out/'after.o').read_bytes()==(a.out/'repeated.o').read_bytes()
 for section in ['.text','syscall']:
  for arm in ['before','after']:run(arm+'-'+section,['llvm-objcopy-18','--dump-section',section+'='+str(a.out/(arm+section+'.bin')),a.out/(arm+'.o')])
  assert(a.out/('before'+section+'.bin')).read_bytes()==(a.out/('after'+section+'.bin')).read_bytes(),section
 symbols=run('symbols',['llvm-readelf-18','-s','--wide',a.out/'after.o']);assert '__u_literal___mix___ebpfos_compiler'in symbols
 # Native IDs, prototypes, attributes and declaration debug types survive.
 for n in names:
  def declaration(t):return next(line for line in t.splitlines()if line.startswith('declare ')and '@'+n+'('in line.replace('___ebpfos_compiler',''))
  def normalized_decl(t):return re.sub(r'!\d+','!slot',t).replace('___ebpfos_compiler','')
  assert normalized_decl(declaration(before))==normalized_decl(declaration(after)),n
 assert '!"ksym:name:literal___tail_"' in after
 # A user-provided flavor without NativeSet metadata remains its own binding.
 text=before.replace('@ordinary(', '@ordinary___user(');text='\n'.join(re.sub(r' !ebpfos.native.entry !\d+','',line)if line.startswith('declare ')and '@ordinary___user'in line else line for line in text.splitlines())+'\n';(a.out/'unmarked.ll').write_text(text)
 run('unmarked',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes='+a.passes+',verify',a.out/'unmarked.ll','-S','-o',a.out/'unmarked-result.ll']);assert '@ordinary___user('in(a.out/'unmarked-result.ll').read_text()
 collision=before+'\ndefine i64 @__u_literal___mix___ebpfos_compiler(i64 %x,i64 %y){ret i64 %x}\n';(a.out/'collision.ll').write_text(collision)
 run('collision',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes='+a.passes+',verify',a.out/'collision.ll','-S','-o',a.out/'collision-result.ll'])
 collided=(a.out/'collision-result.ll').read_text()
 assert 'call i64 @__u_literal___mix___ebpfos_compiler.1(' in collided
 assert 'define i64 @__u_literal___mix___ebpfos_compiler(' in collided
 run('collision-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/'collision-result.ll','-o',a.out/'collision.o'])
 # A second occupied spelling can have a different prototype and storage kind.
 occupied=collision+'\n@__u_literal___mix___ebpfos_compiler.1 = global i64 9\n'
 (a.out/'occupied.ll').write_text(occupied)
 run('occupied',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes='+a.passes+',verify',a.out/'occupied.ll','-S','-o',a.out/'occupied-result.ll'])
 occupied=(a.out/'occupied-result.ll').read_text()
 assert 'call i64 @__u_literal___mix___ebpfos_compiler.2(' in occupied
 assert '@__u_literal___mix___ebpfos_compiler.1 = global i64 9' in occupied
 print(json.dumps(dict(controls=11,executable_sections_equal=True,source_bodies_equal=True,idempotent=True,collision_emitted=True)))
