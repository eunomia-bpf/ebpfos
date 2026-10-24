#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Preparation keeps source ABIs while extraction retains terminating copies."""
import argparse,ctypes,csv,json,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--units',required=True,type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[];rows=[]
 def run(cmd):
  cmd=list(map(str,cmd));q=subprocess.run(cmd,capture_output=True,text=True);commands.append(dict(argv=cmd,rc=q.returncode,stdout=q.stdout,stderr=q.stderr));(a.out/'commands.json').write_text(json.dumps(commands,indent=2));assert q.returncode==0,commands[-1];return q
 source='''#include <stdint.h>
volatile uint64_t observed;
__attribute__((noinline,visibility("hidden"))) uint64_t finite(uint64_t x,uint64_t n){observed=observed*3+x;if(n<8)return finite(x^73,8)+x+n;return x*17+n;}
__attribute__((noinline,visibility("hidden"))) uint64_t second(uint64_t,uint64_t);
__attribute__((noinline,visibility("hidden"))) uint64_t first(uint64_t x,uint64_t n){observed+=x;if(n==1)return second(x^13,n)+3;if(n<8)return first(x+1,8)^x;return x+n;}
__attribute__((noinline,visibility("hidden"))) uint64_t second(uint64_t x,uint64_t n){observed+=7;if(n<8)return first(x^3,8)+n;return x+n;}
__attribute__((noinline,visibility("hidden"))) uint64_t dynamic(uint64_t x,uint64_t n){observed+=x;if(n)return dynamic(x+1,n-1)^x;return x;}
__attribute__((noinline,visibility("hidden"))) uint64_t cycle(uint64_t x,uint64_t n){observed+=x;if(n<8)return cycle(x+1,0)^x;return x;}
extern uint64_t external_helper(uint64_t);
__attribute__((noinline,visibility("hidden"))) uint64_t with_import(uint64_t x){return external_helper(x);}
'''
 (a.out/'source.c').write_text(source);run(['clang-18','-O1','-g','-fno-optimize-sibling-calls','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
 # Native oracle links only the actually exercised original definitions.
 run(['llvm-extract-18','--func=finite','--func=first','--func=second','--glob=observed',a.out/'source.bc','-o',a.out/'native.bc'])
 for mode in ['ordinary','preserve']:
  prepared=a.out/mode;cmd=[a.units,'--input',a.out/'source.bc','--out',prepared,'--prepare'];
  if mode=='preserve':cmd+=['--preserve-source-bodies']
  result=run(cmd);assert 'FINITE_RECURSION finite 'in result.stderr and 'caller=second'in result.stderr
  text=run(['llvm-dis-18',prepared/'linked.bc','-o','-']).stdout
  assert 'dynamic.constant.recursion'not in text and 'cycle.constant.recursion'not in text
  for root in ['finite','second','with_import']:
   out=prepared/root;run([a.units,'--input',prepared/'linked.bc','--out',out,'--select-function',root]);inventory=list(csv.DictReader((out/'functions-0.tsv').open(),delimiter='\t'));assert len(inventory)==1;unit=out/(inventory[0]['id']+'.bc');run(['opt-18','-passes=verify',unit,'-disable-output']);ir=run(['llvm-dis-18',unit,'-o','-']).stdout
   helpers=[line for line in ir.splitlines()if line.startswith('define internal')and'.constant.recursion('in line]
   if root=='with_import':
    assert 'declare 'in ir and '@external_helper('in ir and not helpers;rows.append(dict(mode=mode,root=root,helper_bodies=0,pairs=0,verdict='import preserved'));continue
   assert len(helpers)==1,(mode,root,helpers)
   root_line=next(line for line in ir.splitlines()if line.startswith('define ')and'@'+root+'('in line)
   assert root_line.count('i64')==3 and 'fastcc'not in root_line,(mode,root,root_line)
   (out/'driver.c').write_text('#include <stdint.h>\nextern volatile uint64_t observed;\nextern uint64_t '+root+'(uint64_t,uint64_t);\nuint64_t call_root(uint64_t x,uint64_t n){observed=0;return '+root+'(x,n);}\nuint64_t effect(void){return observed;}\n')
   libs=[]
   for label,body in [('native',a.out/'native.bc'),('unit',unit)]:
    lib=out/(label+'.so');run(['clang-18','-O1','-shared','-fPIC','-Wl,-Bsymbolic',body,out/'driver.c','-o',lib]);obj=ctypes.CDLL(str(lib.resolve()));obj.call_root.argtypes=[ctypes.c_uint64,ctypes.c_uint64];obj.call_root.restype=ctypes.c_uint64;obj.effect.restype=ctypes.c_uint64;libs.append(obj)
   for i in range(1024):
    x=i*0x9e3779b97f4a7c15 & ((1<<64)-1);n=i%64
    answers=[(lib.call_root(x,n),lib.effect())for lib in libs];assert answers[0]==answers[1],(mode,root,i,answers)
   rows.append(dict(mode=mode,root=root,helper_bodies=1,pairs=1024,verdict='result and effects match'))
 with(a.out/'summary.csv').open('w',newline='')as f:
  writer=csv.DictWriter(f,fieldnames=['mode','root','helper_bodies','pairs','verdict']);writer.writeheader();writer.writerows(rows)
 print(json.dumps(dict(controls=len(rows),host_pairs=sum(x['pairs']for x in rows),source_signatures_preserved=True,helper_bodies_retained=True,kvm=False)))
if __name__=='__main__':main()
