#!/usr/bin/env python3
"""Generic integer progress proofs; host diagnostics, not KVM evidence."""
import ctypes
from pathlib import Path
import random
import subprocess
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
SOURCE='''
#include <stdint.h>
volatile uint64_t observation;
uint64_t observable_word(uint64_t word,uint64_t mask) {
  while (!(word & mask)) { observation++; word >>= 1; }
  return word;
}
uint64_t masked_word(uint64_t word,uint64_t mask) {
  while (!(word & mask)) word >>= 1;
  return word;
}
'''
def pair_ir(bits,name):
 t='i%d'%bits
 return f"""
declare {t} @llvm.cttz.i{bits}({t},i1 immarg)
declare {t} @llvm.umin.i{bits}({t},{t})
declare {t} @llvm.umax.i{bits}({t},{t})
define {t} @{name}({t} %a,{t} %b) {{
entry:
 %za=icmp eq {t} %a,0
 %zb=icmp eq {t} %b,0
 %z=or i1 %za,%zb
 br i1 %z,label %zero,label %prepare
zero:
 %either=or {t} %a,%b
 ret {t} %either
prepare:
 %bc=call {t} @llvm.cttz.i{bits}({t} %b,i1 false)
 %bn=lshr {t} %b,%bc
 br label %loop
loop:
 %left=phi {t} [ %a,%prepare ],[ %diff,%step ]
 %right=phi {t} [ %bn,%prepare ],[ %min,%step ]
 %ac=call {t} @llvm.cttz.i{bits}({t} %left,i1 false)
 %norm=lshr {t} %left,%ac
 %equal=icmp eq {t} %norm,%right
 br i1 %equal,label %exit,label %step
step:
 %min=call {t} @llvm.umin.i{bits}({t} %norm,{t} %right)
 %max=call {t} @llvm.umax.i{bits}({t} %norm,{t} %right)
 %diff=sub {t} %max,%min
 br label %loop
exit:
 ret {t} %right
}}
"""

class Progress(unittest.TestCase):
 def test_integer_rank_and_contract_refusals(self):
  with tempfile.TemporaryDirectory() as temp:
   b=Path(temp)
   flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','analysis','passes','transformutils','--system-libs'],text=True).split()
   subprocess.run(['clang++-18','-shared','-fPIC',HERE/'constant_loop_counts.cpp',*flags,'-std=c++17','-O2','-o',b/'pass.so'],check=True,capture_output=True)
   (b/'source.c').write_text(SOURCE)
   subprocess.run(['clang-18','-O2','-g','-fPIC','-emit-llvm','-S',b/'source.c','-o',b/'source.ll'],check=True,capture_output=True)
   def lower(name,text):
    (b/(name+'.ll')).write_text(text)
    r=subprocess.run(['opt-18','-load-pass-plugin='+str(b/'pass.so'),'-passes=function(ebpfos-scalar-pair-progress),verify',b/(name+'.ll'),'-o',b/(name+'.bc')],check=True,capture_output=True,text=True)
    return r.stderr
   text=(b/'source.ll').read_text()+pair_ir(64,'reduce_pair')+pair_ir(32,'reduce_narrow');(b/'source.ll').write_text(text);out=lower('lowered',text)
   self.assertIn('mask_normalize masked_word iterations<=64',out)
   self.assertIn('pair_progress_bound reduce_pair iterations<=128',out)
   self.assertIn('pair_progress_bound reduce_narrow iterations<=64',out)
   self.assertNotIn('mask_normalize',lower('no_progress',text.replace('!"llvm.loop.mustprogress"','!"diagnostic.no.progress"')))
   self.assertNotIn('mask_normalize',lower('signed_scan',text.replace('lshr i64','ashr i64')))
   self.assertNotIn('pair_progress_bound',lower('signed_order',text.replace('@llvm.umin.','@llvm.smin.').replace('@llvm.umax.','@llvm.smax.')))
   # No equality exit means positive subtraction is not established.
   self.assertNotIn('pair_progress_bound',lower('wrong_exit',text.replace('icmp eq i64','icmp ule i64').replace('icmp eq i32','icmp ule i32')))
   self.assertNotIn('mask_normalize observable_word',out)
   libraries=[]
   for name in ['source','lowered']:
    source=b/(name+('.ll' if name=='source' else '.bc'))
    subprocess.run(['clang-18','-O2','-shared','-fPIC',source,'-o',b/(name+'.so')],check=True,capture_output=True)
    lib=ctypes.CDLL(str(b/(name+'.so')))
    for f in ['masked_word','reduce_pair']:
     getattr(lib,f).argtypes=[ctypes.c_uint64]*2;getattr(lib,f).restype=ctypes.c_uint64
    lib.reduce_narrow.argtypes=[ctypes.c_uint32]*2;lib.reduce_narrow.restype=ctypes.c_uint32;libraries.append(lib)
   rng=random.Random(0x50414952)
   for a,bvalue in [(0,0),(1,1),((1<<64)-1,(1<<63)),(1<<63,1)]+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(2048)]:
    self.assertEqual(*[l.reduce_pair(a,bvalue) for l in libraries])
    self.assertEqual(*[l.reduce_narrow(a&0xffffffff,bvalue&0xffffffff) for l in libraries])
    # Power-of-two words exercise zero through 63 real scan backedges.
    bit=rng.randrange(64);mask=1<<bit;word=1<<rng.randrange(bit,64)
    self.assertEqual([l.masked_word(word,mask) for l in libraries],[mask,mask])
if __name__=='__main__':unittest.main()
