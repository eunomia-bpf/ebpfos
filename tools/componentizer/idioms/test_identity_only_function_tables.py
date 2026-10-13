#!/usr/bin/env python3
"""Closed operation-table identities preserve unused argument and source ABIs."""
import argparse,json,re,subprocess
from pathlib import Path

SOURCE=r'''
typedef unsigned long word;
typedef word (*callback)(void *,void *,void *,void *,void *,word);
__attribute__((noinline)) word root(void *a,void *b,void *c,void *d,void *e,word n) {
  return (n*0x9e3779b97f4a7c15UL)^17;
}
struct operations {callback target;word flags;};
static const struct operations table={root,19};
word identity(void *p) {return p==(void *)&table;}
word caller(word n) {return root((void *)n,0,0,0,0,n);}
'''

def main():
 p=argparse.ArgumentParser(__doc__)
 for k in ('plugin','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[];rows=[]
 def run(label,args):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True)
  (a.out/(label+'.log')).write_text(r.stdout+r.stderr)
  commands.append(dict(label=label,argv=args,rc=r.returncode))
  (a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
  r.check_returncode();return r.stdout
 cases={
  'identity':(SOURCE,True),
  'two-identities':(SOURCE+'word second(void *p) {return p!=(void *)&table;}\n',True),
  'mutable':(SOURCE.replace('static const struct operations','static struct operations'),False),
  'public-table':(SOURCE.replace('static const struct operations','const struct operations'),False),
  'load':(SOURCE+'callback read_target(void) {return table.target;}\n',False),
  'publish':(SOURCE+'const struct operations *published;void publish(void) {published=&table;}\n',False),
  'unknown-consumer':(SOURCE+'extern void consume(const struct operations *);void expose(void) {consume(&table);}\n',False),
  'function-publication':(SOURCE+'extern void consume(callback);void expose(void) {consume(root);}\n',False),
  'numeric-input':(SOURCE.replace('return (n*','return (word)a^(n*'),False),
  'indirect':(SOURCE+'word invoke(callback f,word n) {return f(0,0,0,0,0,n);}\n',False),
 }
 for name,(source,wanted) in cases.items():
  c=a.out/(name+'.c');c.write_text(source);bc=c.with_suffix('.bc');after=a.out/(name+'-after.bc')
  run(name+'-source',['clang-18','-target','bpf','-O1','-g','-fno-delete-null-pointer-checks','-emit-llvm','-c',c,'-o',bc])
  run(name,['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-scalar-arg-packets,verify',bc,'-o',after])
  text=run(name+'-ir',['llvm-dis-18',after,'-o','-'])
  line=next(l for l in text.splitlines() if l.startswith('define ') and '@root(' in l)
  changed='ptr nocapture readonly %scalar_tail' in line
  assert changed==wanted,(name,line)
  if wanted:
   assert '!ebpfos.source.value-abi' in line and '"ebpfos.scalar-tail"' in text
   assert re.search(r'@table = .*constant .*ptr @root',text),name
   again=a.out/(name+'-twice.bc')
   run(name+'-repeat',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-scalar-arg-packets,verify',after,'-o',again])
   run(name+'-repeat-diff',['llvm-diff-18',after,again])
   run(name+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',after,'-o',a.out/(name+'.o')])
  rows.append(dict(case=name,converted=changed,expected=wanted))
 summary=dict(cases=rows,source_prototype_retained=True,table_initializer_retained=True,unknown_calls_refused=True,kvm_claim=False)
 (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
if __name__=='__main__':main()
