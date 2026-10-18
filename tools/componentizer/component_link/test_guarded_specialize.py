#!/usr/bin/env python3
"""Compare original and guarded native effects across matching and fallback inputs."""
import ctypes,json,os,shlex,subprocess,tempfile,unittest
from pathlib import Path
TOOL=os.environ.get('GUARDED_SPECIALIZE_TOOL')
SOURCE='''unsigned fixture(unsigned mode,unsigned *state){unsigned value=*state;for(unsigned i=0;i<(mode&31);++i)value=(value^i)*1664525u+1013904223u;*state=value;return value+(mode^0xabcdef);} unsigned recursive(unsigned n){return n?recursive(n-1)+1:0;}
unsigned loaded(volatile unsigned *source,unsigned *state){unsigned mode=*source;unsigned value=*state;for(unsigned i=0;i<(mode&31);++i)value=(value^i)*1664525u+1013904223u;*state=value;return value+(mode^0xabcdef);}
unsigned external_exit(unsigned choose,volatile unsigned *source){if(!choose)return 0;return *source;}
unsigned stack_arg(unsigned mode,unsigned *state){volatile unsigned fixed[4];fixed[0]=mode;fixed[1]=*state;*state=fixed[0]^fixed[1];return fixed[1]+mode;}
unsigned stack_load(volatile unsigned *source,unsigned *state){unsigned mode=*source;volatile unsigned fixed[4];fixed[0]=mode;fixed[1]=*state;*state=fixed[0]^fixed[1];return fixed[1]+mode;}
'''
class Specialization(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.temp=tempfile.TemporaryDirectory(prefix='wk-guarded-');cls.work=Path(cls.temp.name);w=cls.work
  if TOOL:cls.tool=Path(TOOL).resolve()
  else:
   cls.tool=w/'specialize'
   flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils'],text=True))
   subprocess.run(['clang++-18','-O1',str(Path(__file__).with_name('guarded_specialize.cpp')),*flags,'-std=c++17','-o',str(cls.tool)],check=True)
  (w/'input.c').write_text(SOURCE)
  subprocess.run(['clang-18','-O1','-g','-fno-optimize-sibling-calls','-emit-llvm','-c',str(w/'input.c'),'-o',str(w/'input.bc')],check=True)
 @classmethod
 def tearDownClass(cls):cls.temp.cleanup()
 def compose(self,index=0,value=17,root='fixture'):
  w=self.work
  q=subprocess.run([str(self.tool),str(w/'input.bc'),root,str(index),str(value),str(w/'output.bc'),str(w/'report.json')],capture_output=True)
  return q,json.loads((w/'report.json').read_text())
 def test_actual_native_returns_and_mutations(self):
  q,r=self.compose();self.assertEqual(q.returncode,0,q.stderr);self.assertTrue(r['accepted']);w=self.work
  for base in ['input','output']:
   subprocess.run(['opt-18','-passes=default<O2>',str(w/(base+'.bc')),'-o',str(w/(base+'-opt.bc'))],check=True)
   subprocess.run(['clang-18','-shared','-fPIC',str(w/(base+'-opt.bc')),'-o',str(w/(base+'.so'))],check=True)
  functions=[ctypes.CDLL(str(w/(base+'.so'))).fixture for base in ['input','output']]
  for f in functions:f.argtypes=[ctypes.c_uint,ctypes.POINTER(ctypes.c_uint)];f.restype=ctypes.c_uint
  generator=0x87341;values=[0,1,16,17,18,31,32,0x7fffffff,0x80000000,0xffffffff]
  for i in range(8192):generator=(generator*1664525+1013904223)&0xffffffff;values.append(generator)
  for mode in values:
   for seed in [0,1,0x7fffffff,0x80000000,0xffffffff]:
    states=[ctypes.c_uint(seed),ctypes.c_uint(seed)];outputs=[f(mode,ctypes.byref(s))for f,s in zip(functions,states)]
    self.assertEqual((outputs[0],states[0].value),(outputs[1],states[1].value))
  self.assertEqual(len(values)*5,41010)
 def test_pointer_argument_refuses(self):
  q,r=self.compose(index=1);self.assertNotEqual(q.returncode,0);self.assertEqual(r['refusal'],'argument is not scalar integer')
 def test_fixed_entry_stack_emits_bpf_and_preserves_native_effects(self):
  w=self.work
  for root,index in [('stack_arg',0),('stack_load','load:0')]:
   q,r=self.compose(index=index,root=root);self.assertEqual(q.returncode,0,q.stderr)
   for base in ['input','output']:
    subprocess.run(['opt-18','-passes=default<O2>',str(w/(base+'.bc')),'-o',str(w/(base+'-stack.bc'))],check=True)
    subprocess.run(['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',str(w/(base+'-stack.bc')),'-o',str(w/(base+'-stack.o'))],check=True)
    subprocess.run(['clang-18','-shared','-fPIC',str(w/(base+'-stack.bc')),'-o',str(w/(base+'-'+root+'.so'))],check=True)
   functions=[getattr(ctypes.CDLL(str(w/(base+'-'+root+'.so'))),root)for base in ['input','output']]
   for f in functions:f.argtypes=[ctypes.POINTER(ctypes.c_uint)if index=='load:0'else ctypes.c_uint,ctypes.POINTER(ctypes.c_uint)];f.restype=ctypes.c_uint
   values=[0,1,16,17,18,31,32,0x7fffffff,0x80000000,0xffffffff];generator=0x87341
   for i in range(64):generator=(generator*1664525+1013904223)&0xffffffff;values.append(generator)
   for value in values:
    for seed in [0,1,0x7fffffff,0x80000000,0xffffffff]:
     source=ctypes.c_uint(value);states=[ctypes.c_uint(seed),ctypes.c_uint(seed)]
     outputs=[f(ctypes.byref(source)if index=='load:0'else value,ctypes.byref(state))for f,state in zip(functions,states)]
     self.assertEqual((outputs[0],states[0].value),(outputs[1],states[1].value));self.assertEqual(source.value,value)
 def test_out_of_width_constant_refuses(self):
  q,r=self.compose(value=1<<32);self.assertNotEqual(q.returncode,0);self.assertEqual(r['refusal'],'constant outside argument width')
 def test_missing_root_refuses(self):
  q,r=self.compose(root='absent');self.assertNotEqual(q.returncode,0);self.assertEqual(r['refusal'],'missing fixed-ABI body')
 def test_bad_index_refuses(self):
  q,r=self.compose(index=2);self.assertNotEqual(q.returncode,0);self.assertEqual(r['refusal'],'argument is not scalar integer')
 def test_debug_scopes_verify_after_inline(self):
  q,_=self.compose();self.assertEqual(q.returncode,0,q.stderr)
  subprocess.run(['opt-18','-passes=verify',str(self.work/'output.bc'),'-disable-output'],check=True)
 def test_loaded_scalar_effects_and_one_volatile_read(self):
  q,r=self.compose(index='load:0',root='loaded');self.assertEqual(q.returncode,0,q.stderr);self.assertTrue(r['accepted']);w=self.work
  for base in ['input','output']:
   subprocess.run(['opt-18','-passes=default<O2>',str(w/(base+'.bc')),'-o',str(w/(base+'-opt.bc'))],check=True)
   subprocess.run(['clang-18','-shared','-fPIC',str(w/(base+'-opt.bc')),'-o',str(w/(base+'-load.so'))],check=True)
  functions=[ctypes.CDLL(str(w/(base+'-load.so'))).loaded for base in ['input','output']]
  for f in functions:f.argtypes=[ctypes.POINTER(ctypes.c_uint),ctypes.POINTER(ctypes.c_uint)];f.restype=ctypes.c_uint
  generator=0x87341;values=[0,1,16,17,18,31,32,0x7fffffff,0x80000000,0xffffffff]
  for i in range(8192):generator=(generator*1664525+1013904223)&0xffffffff;values.append(generator)
  for mode in values:
   for seed in [0,1,0x7fffffff,0x80000000,0xffffffff]:
    source=ctypes.c_uint(mode);states=[ctypes.c_uint(seed),ctypes.c_uint(seed)]
    outputs=[f(ctypes.byref(source),ctypes.byref(s))for f,s in zip(functions,states)]
    self.assertEqual((outputs[0],states[0].value),(outputs[1],states[1].value));self.assertEqual(source.value,mode)
  ir=subprocess.check_output(['llvm-dis-18',str(w/'output-opt.bc'),'-o','-'],text=True)
  body=ir.split('define dso_local i32 @loaded(',1)[1].split('\n}',1)[0]
  self.assertEqual(body.count('load volatile'),1)
 def test_missing_integer_load_refuses(self):
  q,r=self.compose(index='load:99',root='loaded');self.assertNotEqual(q.returncode,0);self.assertEqual(r['refusal'],'integer load not found')
 def test_loaded_out_of_width_constant_refuses(self):
  q,r=self.compose(index='load:0',value=1<<32,root='loaded');self.assertNotEqual(q.returncode,0);self.assertEqual(r['refusal'],'constant outside argument width')
 def test_partial_continuation_refuses(self):
  q,r=self.compose(index='load:0',root='external_exit');self.assertNotEqual(q.returncode,0);self.assertEqual(r['refusal'],'load continuation has an external exit')
if __name__=='__main__':unittest.main()
