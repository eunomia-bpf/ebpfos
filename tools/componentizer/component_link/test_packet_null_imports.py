#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Folded NULL packet words retain NULL at independent compiled BPF joins."""
import argparse,ctypes,json,subprocess,tempfile
from pathlib import Path
from tools.componentizer.component_link.test_packet_imports import sources


def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--linker',type=Path,required=True);p.add_argument('--previous-linker',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 checks=[];pairs=0
 with tempfile.TemporaryDirectory(prefix='packet-null-') as tmp:
  w=Path(tmp)
  def run(args):
   r=subprocess.run(list(map(str,args)),capture_output=True,text=True)
   assert not r.returncode and 'ignoring invalid debug info' not in r.stderr,(args,r.stdout,r.stderr)
   return r
  caller,provider=sources(2,[1],64)
  provider=provider.replace(' %loaded = load',' %null = icmp eq ptr %a0, null\n br i1 %null, label %missing, label %live\nmissing:\n %null_result = xor i64 %a1, 34981\n ret i64 %null_result\nlive:\n %loaded = load')
  null=caller.replace('store i64 %word0','store i64 0')
  def link(name,c,b,accept,tool=None,compiled=True):
   d=w/name;d.mkdir()
   for n,s in [('caller',c),('provider',b)]:
    (d/(n+'.ll')).write_text(s);run(['llvm-as-18',d/(n+'.ll'),'-o',d/(n+'.bc')])
   symbol='zz_provider' if '@zz_provider' in b else 'provider'
   (d/'members').write_text(symbol+'\nroot\n');(d/'units').write_text('function\tunit\n'+symbol+'\t'+str(d/'provider.bc')+'\nroot\t'+str(d/'caller.bc')+'\n')
   args=[(tool or a.linker).resolve(),'--units',d/'units','--members',d/'members','--entry','root','--out',d/'linked.bc','--graph',d/'graph']
   if compiled:args+=['--compiled-units']
   r=subprocess.run(list(map(str,args)),capture_output=True,text=True);assert(not r.returncode)==accept,(name,r.stdout,r.stderr)
   checks.append(dict(case=name,accepted=not r.returncode,diagnostic=(r.stdout+r.stderr).strip()))
   if accept:
    run(['opt-18','-passes=verify',d/'linked.bc','-disable-output']);run(['llvm-diff-18',d/'provider.bc',d/'linked.bc',symbol])
    text=run(['llvm-dis-18',d/'linked.bc','-o','-']).stdout
    assert 'inttoptr' not in text and 'ebpfos.scalar-tail' not in text
   return d
  link('null-before',null,provider,False,a.previous_linker)
  positive=link('null',null,provider,True)
  reverse=link('null-reverse',null.replace('@provider','@zz_provider'),provider.replace('@provider','@zz_provider'),True)
  live=link('live',caller,provider,True);link('live-before',caller,provider,True,a.previous_linker)
  for label,word in [('nonzero','1'),('all-ones','-1'),('undef','undef'),('poison','poison'),('numeric-input','%a1')]:
   link(label,null.replace('store i64 0','store i64 '+word),provider,False)
  for label,operation in [('computed-zero','sub i64 %a1, %a1'),('frozen-zero','freeze i64 0'),('selected-zero','select i1 true, i64 0, i64 %a1')]:
   c=null.replace(' store i64 0',' %unproved = '+operation+'\n store i64 %unproved');link(label,c,provider,False)
  link('native-target',null.replace('"bpf"','"x86_64-pc-linux-gnu"'),provider.replace('"bpf"','"x86_64-pc-linux-gnu"'),False)
  link('native-declaration',null.replace('"bpf"','"x86_64-pc-linux-gnu"'),provider,False)
  link('captured-packet',null.replace(' %result = call',' call void @escape(ptr %packet)\n %result = call')+'\ndeclare void @escape(ptr)\n',provider,False)
  link('volatile-store',null.replace('store i64 0','store volatile i64 0'),provider,False)
  link('duplicate-store',null.replace(' %result = call',' store i64 0, ptr %packet\n %result = call'),provider,False)
  link('missing-store',null.replace(' store i64 0, ptr %slot0, align 8',''),provider,False)
  link('source-layout',null,provider.replace('name: "payload", file: !1, size: 64','name: "payload", file: !1, size: 128'),False)
  link('result-contract',null.replace('i64 @provider','zeroext i64 @provider'),provider,False)
  link('missing-source',null.replace(' !ebpfos.source.value-abi !13',''),provider,False)
  link('address-use',null+'\n@escaped = global ptr @provider\n',provider,False)
  link('null-packet',null.replace('ptr nocapture readonly %packet','ptr nocapture readonly null'),provider,False)
  link('ordinary-source-mode',null,provider,False,compiled=False)
  # Separate native C implementation supplies the oracle, including NULL and
  # real pointer inputs, output values and the provider's store effect.
  oracle='''typedef unsigned long word;
word provider(word *p,word x){if(!p)return x^34981UL;word old=*p;*p=old+1;return old+x;}
word null_root(word *p,word x){return provider((void *)0,x);}
word live_root(word *p,word x){return provider(p,x);}
'''
  (w/'oracle.c').write_text(oracle);run(['clang-18','-O2','-shared','-fPIC',w/'oracle.c','-o',w/'oracle.so'])
  original=ctypes.CDLL(str(w/'oracle.so'))
  for label,d in [('null',positive),('live',live)]:
   run(['clang-18','-Wno-override-module','-shared','-fPIC',d/'linked.bc','-o',d/'linked.so'])
   expected=getattr(original,label+'_root');actual=ctypes.CDLL(str(d/'linked.so')).root
   for fn in [expected,actual]:fn.argtypes=[ctypes.POINTER(ctypes.c_ulong),ctypes.c_ulong];fn.restype=ctypes.c_ulong
   for i in range(4096):
    seed=(i*18446744073709551557)&((1<<64)-1);old=(i*170000003)&((1<<64)-1)
    x,y=ctypes.c_ulong(old),ctypes.c_ulong(old)
    assert (expected(ctypes.byref(x),seed),x.value)==(actual(ctypes.byref(y),seed),y.value);pairs+=1
  result=dict(controls=len(checks),host_pairs=pairs,checks=checks,kvm=False,failures=0)
  (a.out/'summary.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='checks'}))
