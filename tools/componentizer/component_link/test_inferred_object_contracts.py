#!/usr/bin/env python3
"""Composition retains an explicit non-NULL contract beside inferred typing."""
from pathlib import Path
import argparse,gzip,json,os,re,subprocess

def main():
 p=argparse.ArgumentParser(__doc__)
 for k in ['types-before','types-after','subprograms','out']:p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,args,env=None):
  args=list(map(str,args));q=subprocess.run(args,capture_output=True,env=env);commands.append(dict(label=label,argv=args,rc=q.returncode));(a.out/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));(a.out/'commands.json').write_text(json.dumps(commands));q.check_returncode();return q.stdout.decode()
 native='struct item { long value; struct item *next; }; __attribute__((btf_decl_tag("bpf_kfunc"))) long consume(struct item *p){return p->value;}\n'
 source='''struct item { long value; struct item *next; }; extern long consume(struct item *);
__attribute__((noinline)) long explicit_source(struct item *p __attribute__((btf_decl_tag("arg:nonnull")))) { return p ? consume(p) : 0; }
__attribute__((noinline)) long inferred_source(struct item *p) { return p ? consume(p) : 0; }
long explicit_loaded(struct item *p) { return explicit_source(p->next); }
long inferred_loaded(struct item *p) { return inferred_source(p->next); }
'''
 for n,s in [('native',native),('source',source)]:
  (a.out/(n+'.c')).write_text(s);run(n+'-cc',['clang-18','-O1','-g','-target','bpf','-fno-discard-value-names','-emit-llvm','-c',a.out/(n+'.c'),'-o',a.out/(n+'.bc')])
 run('native-object',['llc-18','-mtriple=bpf','-filetype=obj',a.out/'native.bc','-o',a.out/'native.o']);(a.out/'native.def').write_text('NATIVE_FUNCTION(consume, consume, 0)\n');env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'native.o').resolve()),EBPFOS_NATIVE_SET=str((a.out/'native.def').resolve()));records=[]
 for arm,plugin in [('before',a.types_before),('after',a.types_after)]:
  run(arm+'-types',['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-native-set,ebpfos-btf-object-types,verify',a.out/'source.bc','-S','-o',a.out/(arm+'-types.ll')],env)
  text=(a.out/(arm+'-types.ll')).read_text()
  # A source load's nominal description chooses inlining; it gives no trust.
  # Include it only where the earlier type pass did not retain one already.
  lines=[]
  for line in text.splitlines():
   if re.search(r'= load ptr',line)and '!ebpfos.btf.pointee'not in line:line+=', !ebpfos.btf.pointee !999999'
   lines.append(line)
  text='\n'.join(lines)+'\n!999999 = !{i32 1, i64 0}\n';(a.out/(arm+'-input.ll')).write_text(text)
  run(arm+'-inline',['opt-18','-load-pass-plugin='+str(a.subprograms.resolve()),'-passes=ebpfos-component-subprograms,verify',a.out/(arm+'-input.ll'),'-S','-o',a.out/(arm+'-result.ll')],env)
  result=(a.out/(arm+'-result.ll')).read_text()
  for name,callee in [('explicit_loaded','explicit_source'),('inferred_loaded','inferred_source')]:
   body=re.search(r'^define[^\n]*@'+name+r'\([^\n]*\{\n(.*?)^}',result,re.M|re.S)[1];inlined='@'+callee+'('not in body;expected=name=='inferred_loaded'or arm=='before';assert inlined==expected,(arm,name,body);records.append(dict(arm=arm,case=name,inlined=inlined))
  if arm=='after':
   definition=next(l for l in text.splitlines()if l.startswith('define ')and '@explicit_source('in l);assert '"ebpfos.typed.object"'not in definition
 (a.out/'summary.json').write_text(json.dumps(records,indent=2));print('mixed explicit/inferred contract controls',len(records))
if __name__=='__main__':main()
