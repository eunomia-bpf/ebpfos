#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Keep original constant pointer operands across private packet joins."""
import argparse,ctypes,json,subprocess,tempfile
from pathlib import Path
from tools.componentizer.component_link.test_packet_imports import sources
from tools.componentizer.component_link.test_packet_layout_imports import sources as layouts


def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--linker',type=Path,required=True);p.add_argument('--previous-linker',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);checks=[];pairs=0
 with tempfile.TemporaryDirectory(prefix='constant-packet-') as tmp:
  w=Path(tmp)
  def run(args):
   r=subprocess.run(list(map(str,args)),capture_output=True,text=True)
   assert not r.returncode and 'ignoring invalid debug info' not in r.stderr,(args,r.stdout,r.stderr)
   return r
  def link(name,c,b,accept,tool=None):
   d=w/name;d.mkdir()
   for n,s in [('caller',c),('provider',b)]:
    (d/(n+'.ll')).write_text(s);run(['llvm-as-18',d/(n+'.ll'),'-o',d/(n+'.bc')])
   symbol='zz_provider' if '@zz_provider' in b else 'provider'
   (d/'members').write_text(symbol+'\nroot\n');(d/'units').write_text('function\tunit\n'+symbol+'\t'+str(d/'provider.bc')+'\nroot\t'+str(d/'caller.bc')+'\n')
   args=[(tool or a.linker).resolve(),'--compiled-units','--units',d/'units','--members',d/'members','--entry','root','--out',d/'linked.bc','--graph',d/'graph']
   r=subprocess.run(list(map(str,args)),capture_output=True,text=True);assert(not r.returncode)==accept,(name,r.stdout,r.stderr)
   checks.append(dict(case=name,accepted=not r.returncode,diagnostic=(r.stdout+r.stderr).strip()))
   if accept:
    run(['opt-18','-passes=verify',d/'linked.bc','-disable-output']);run(['llvm-diff-18',d/'provider.bc',d/'linked.bc',symbol])
    text=run(['llvm-dis-18',d/'linked.bc','-o','-']).stdout;assert 'inttoptr' not in text
   return d
  forms=[('global','@data = global i64 41','@data'),('element','@data = global [2 x i64] [i64 19, i64 41]','getelementptr inbounds ([2 x i64], ptr @data, i64 0, i64 1)')]
  for name,global_text,address in forms:
   c,b=sources(2,[1],64);word='ptrtoint (ptr '+address+' to i64)'
   c=c.replace('store i64 %word0','store i64 '+word)+'\n'+global_text+'\n'
   # Observe the pointee after the provider store, retaining the real operand.
   c=c.replace(' ret i64 %result',' %after = load i64, ptr '+address+', align 8\n %combined = xor i64 %result, %after\n ret i64 %combined')
   link(name+'-before',c,b,False,a.previous_linker);positive=link(name,c,b,True)
   link(name+'-reverse',c.replace('@provider','@zz_provider'),b.replace('@provider','@zz_provider'),True)
   oracle='''typedef unsigned long word;static word data=41;
word root(word *unused,word x){word old=data;data=old+1;return (old+x)^data;}
'''
   (positive/'oracle.c').write_text(oracle)
   run(['clang-18','-O2','-shared','-fPIC',positive/'oracle.c','-o',positive/'oracle.so']);run(['clang-18','-Wno-override-module','-shared','-fPIC',positive/'linked.bc','-o',positive/'linked.so'])
   functions=[ctypes.CDLL(str(positive/n)).root for n in ['oracle.so','linked.so']]
   for fn in functions:fn.argtypes=[ctypes.c_void_p,ctypes.c_ulong];fn.restype=ctypes.c_ulong
   for i in range(4096):
    seed=(i*18446744073709551557)&((1<<64)-1);assert functions[0](None,seed)==functions[1](None,seed);pairs+=1
  c,b=sources(2,[1],64)
  alias=c.replace('store i64 %word0','store i64 ptrtoint (ptr @address to i64)')+'\n@data = global i64 41\n@address = internal alias i64, ptr @data\n'
  link('alias-before',alias,b,False,a.previous_linker);link('alias-still-needs-owner',alias,b,False)
  assert 'alias needs compiled definition' in checks[-1]['diagnostic']
  c,b=sources(2,[1],64);constant=c.replace('store i64 %word0','store i64 ptrtoint (ptr @data to i64)')+'\n@data = global i64 41\n'
  for name,word in [('nonzero','1'),('unknown','%a1'),('undef','undef'),('poison','poison'),('encoded-arithmetic','add (i64 ptrtoint (ptr @data to i64), i64 8)')]:
   link(name,constant.replace('ptrtoint (ptr @data to i64)',word),b,False)
  for name,text in {
   'captured':constant.replace(' %result = call',' call void @escape(ptr %packet)\n %result = call')+'\ndeclare void @escape(ptr)\n',
   'volatile':constant.replace('store i64 ptrtoint','store volatile i64 ptrtoint'),
   'duplicate-store':constant.replace(' %result = call',' store i64 ptrtoint (ptr @data to i64), ptr %slot0\n %result = call'),
   'address-space':constant.replace('ptrtoint (ptr @data','ptrtoint (ptr addrspace(1) @data').replace('@data = global','@data = addrspace(1) global'),
   'escaped-code':constant+'\n@callback = global ptr @provider\n',
  }.items():link(name,text,b,False)
  link('layout-mismatch',constant,b.replace('name: "payload", file: !1, size: 64','name: "payload", file: !1, size: 128'),False)
  # Repacking also preserves the original constant pointer operand when its
  # source slot moves from a packet into a typed register.
  c,b,_=layouts(3,[1],[0,2],64);c=c.replace('store i64 %word0','store i64 ptrtoint (ptr @data to i64)')+'\n@data = global i64 41\n'
  link('repack-before',c,b,False,a.previous_linker);link('repack',c,b,True)
  link('repack-reverse',c.replace('@provider','@zz_provider'),b.replace('@provider','@zz_provider'),True)
  result=dict(controls=len(checks),host_pairs=pairs,checks=checks,kvm=False,failures=0)
  (a.out/'summary.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='checks'}))
