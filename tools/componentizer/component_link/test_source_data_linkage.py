#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Split source data keeps one ordinary LLVM definition and shared mutations."""
import argparse,ctypes,csv,json,subprocess
from pathlib import Path
SOURCE='''
typedef unsigned long u64;
u64 pool[2]={11,19};
struct record {u64 number; struct record *self; u64 *selected;};
struct record state={7,&state,&pool[1]};
volatile u64 extra=3;
static volatile u64 private_state=5;
__attribute__((noinline)) u64 first(u64 x) {state.number+=x;private_state+=x;
 return state.number+*state.selected+private_state+(state.self==&state);}
__attribute__((noinline)) u64 second(u64 x) {extra^=x;state.number^=extra;return first(x+1)^state.number;}
u64 root(u64 x) {return first(x)^second(x+3);}
void reset(u64 x) {state.number=x;private_state=x^5;extra=x^3;}
u64 observed(void) {return state.number^private_state^extra;}
'''
def main():
 p=argparse.ArgumentParser();p.add_argument('--units',type=Path,required=True);p.add_argument('--linker',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();w=a.out.resolve();w.mkdir(parents=True,exist_ok=True);receipts=[]
 def run(label,args,ok=True):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True);(w/(label+'.log')).write_text(r.stdout+r.stderr);(w/(label+'-command.json')).write_text(json.dumps(args,indent=2))
  if ok and r.returncode:raise RuntimeError(label+': '+r.stderr[-2000:])
  return r
 names=['first','second','root','reset','observed'];(w/'members').write_text('\n'.join(names)+'\n')
 def extract(label,source):
  d=w/label;d.mkdir(exist_ok=True);(d/'source.c').write_text(source);run(label+'-clang',['clang-18','-O1','-g','-fPIC','-emit-llvm','-c',d/'source.c','-o',d/'source.bc']);run(label+'-extract',[a.units,'--input',d/'source.bc','--out',d/'units',*['--select-function='+n for n in names]]);rows=list(csv.DictReader(open(d/'units/functions-0.tsv'),delimiter='\t'));return{r['function']:d/'units'/(r['id']+'.bc')for r in rows}
 units=extract('source',SOURCE)
 def link(label,table,ok=True):
  (w/(label+'.tsv')).write_text('function\tunit\n'+''.join(n+'\t'+str(table[n])+'\n'for n in names));return run(label,[a.linker,'--compiled-units','--units',w/(label+'.tsv'),'--members',w/'members','--out',w/(label+'.bc'),'--graph',w/(label+'-graph.tsv')],ok)
 link('linked',units);run('verify',['opt-18','-passes=verify',w/'linked.bc','-disable-output']);text=run('disassemble',['llvm-dis-18',w/'linked.bc','-o','-']).stdout
 for n in ['state','pool','extra','private_state']:assert sum(line.startswith('@'+n+' =')for line in text.splitlines())==1,n
 receipts.append(dict(control='one source definition',verdict='pass'))
 run('native',['clang-18','-shared','-fPIC',w/'source/source.bc','-o',w/'native.so']);run('host-linked',['clang-18','-shared','-fPIC','-Wl,-Bsymbolic',w/'linked.bc','-o',w/'linked.so']);libs=[ctypes.CDLL(str(w/n))for n in ['native.so','linked.so']]
 for lib in libs:
  lib.reset.argtypes=[ctypes.c_ulong];lib.root.argtypes=[ctypes.c_ulong];lib.root.restype=ctypes.c_ulong;lib.observed.restype=ctypes.c_ulong
 for i in range(4096):
  seed=(i*0x9e3779b97f4a7c15)&((1<<64)-1);x=(seed>>3)^i
  for lib in libs:lib.reset(seed)
  assert libs[0].root(x)==libs[1].root(x),i
  assert libs[0].observed()==libs[1].observed(),i
 receipts.append(dict(control='shared mutations and self/interior identities',verdict='4096 host pairs'))
 variants=[('initializer',SOURCE.replace('state={7,','state={8,'),'duplicate state needs binding: state'),('offset',SOURCE.replace('&pool[1]','&pool[0]'),'duplicate state needs binding: state'),('symbol',SOURCE.replace('pool','other_pool'),'duplicate state needs binding: state'),('layout',SOURCE.replace('u64 number;','unsigned number; unsigned padding;').replace('state={7,&state','state={7,0,&state'),'data type mismatch: state')]
 for label,source,reason in variants:
  bad=extract(label,source);table=dict(units);table['second']=bad['second'];r=link('refuse-'+label,table,False);assert r.returncode and reason in r.stderr,(label,r.stderr);receipts.append(dict(control=label,verdict='refused'))
 # LLVM ODR is a real definition binding. Equal independent strong definitions
 # and mixed strong/ODR definitions remain conflicts; no name/value heuristic.
 strong={}
 for n,path in units.items():
  text=run('strong-dis-'+n,['llvm-dis-18',path,'-o','-']).stdout.replace('weak_odr global','global').replace('weak_odr constant','constant');d=w/(n+'-strong.ll');d.write_text(text);run('strong-as-'+n,['llvm-as-18',d,'-o',w/(n+'-strong.bc')]);strong[n]=w/(n+'-strong.bc')
 for label,table in [('strong',strong),('mixed',{**units,'second':strong['second']})]:
  r=link('refuse-'+label,table,False);assert r.returncode and 'duplicate state needs binding:'in r.stderr,(label,r.stderr);receipts.append(dict(control=label,verdict='refused'))
 (w/'summary.json').write_text(json.dumps(receipts,indent=2));print(json.dumps(receipts))
if __name__=='__main__':main()
