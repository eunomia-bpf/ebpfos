"""Existing range, effect count and target controls for late Boolean lowering."""

import argparse,ctypes,gzip,json,subprocess

from pathlib import Path

def run(name,args):
 r=subprocess.run(list(map(str,args)),capture_output=True);(a.out/(name+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr));r.check_returncode();return (r.stdout+r.stderr).decode()

def source(width=32,ran='0, 2',predicate='ne',target='bpf',call=True,twice=False):
 t='i'+str(width);md='' if ran is None else ', !range !0';v='%r' if call else '%x'
 text='target triple = "'+target+'"\ndeclare '+t+' @identity'+str(width)+'('+t+') nounwind\ndefine i32 @probe('+t+' %x) nounwind {\n'
 if call:text+=' %r=call '+t+' @identity'+str(width)+'('+t+' %x)'+md+'\n'
 text+=' %c=icmp '+predicate+' '+t+' '+v+',0\n %z=zext i1 %c to i32\n'
 if twice:text+=' %d=icmp ne '+t+' '+v+',0\n %w=zext i1 %d to i32\n %sum=add i32 %z,%w\n'
 text+=' ret i32 '+('%sum' if twice else '%z')+'\n}\n'
 if ran is not None and call:text+='!0=!{'+','.join(t+' '+s.strip() for s in ran.split(','))+'}\n'
 return text

cases=[('byte',dict(width=8),1),('word',dict(width=32),1),('long',dict(width=64),1),('two-consumers',dict(twice=True),2),('missing',dict(ran=None),0),('includes-two',dict(ran='0,3'),0),('singleton',dict(ran='0,1'),0),('nonzero-low',dict(ran='1,3'),0),('signed-wrap',dict(ran='-1,1'),0),('equality',dict(predicate='eq'),0),('not-call',dict(call=False),0),('native',dict(target='x86_64-linux-gnu'),0)]

rows=[]

irs={}

executed=0


def main():
    global a, bc, counter, executed, extension, got, ir, irs, lib, libs, log, name, options, output, p, path, result, results, value, values, want
    p=argparse.ArgumentParser()
    p.add_argument('--plugin',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    for name,options,want in cases:
     path=a.out/(name+'.ll');path.write_text(source(**options));bc=a.out/(name+'.bc');log=run(name,['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-component-elf,verify',path,'-o',bc]);got=log.count('binary_call_result ');assert got==want,(name,log)
     ir=run(name+'-ir',['llvm-dis-18',bc,'-o','-']);irs[name]=ir
     assert ir.count('call i')==(1 if options.get('call',True) else 0)
     if want:assert 'icmp ne' not in ir and ir.count('trunc i')==want and 'freeze ' not in ir
     else:assert 'trunc i' not in ir
     log=run(name+'-repeat',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-component-elf,verify',bc,'-o',a.out/(name+'-twice.bc')]);assert 'binary_call_result ' not in log;run(name+'-idempotent',['llvm-diff-18',bc,a.out/(name+'-twice.bc')])
     rows.append(dict(case=name,expected=want,rewritten=got,passed=True))
    (a.out/'identity.cpp').write_text('''extern "C" {
unsigned calls;
unsigned char identity8(unsigned char x){++calls;return x;}
unsigned identity32(unsigned x){++calls;return x;}
unsigned long long identity64(unsigned long long x){++calls;return x;}
}
''')
    for name,options,want in cases:
     libs=[]
     for extension in ['ll','bc']:
      output=a.out/(name+'-'+extension+'.so');run(name+'-'+extension+'-host',['clang++-18','-target','x86_64-linux-gnu','-shared','-fPIC','-O0','-Wl,-Bsymbolic',a.out/(name+'.'+extension),a.out/'identity.cpp','-o',output]);lib=ctypes.CDLL(str(output.resolve()));lib.probe.argtypes=[{8:ctypes.c_uint8,32:ctypes.c_uint32,64:ctypes.c_uint64}[options.get('width',32)]];lib.probe.restype=ctypes.c_uint;libs.append(lib)
     # Only values allowed by each original call's range are executed.
     values=[0,1] if options.get('ran','0,2')=='0,2' or 'ran' not in options else {'0,3':[0,1,2],'0,1':[0],'1,3':[1,2],'-1,1':[0,(1<<32)-1],None:[0,1,2,(1<<32)-1]}[options['ran']]
     for value in values:
      results=[]
      for lib in libs:
       counter=ctypes.c_uint.in_dll(lib,'calls');counter.value=0;result=lib.probe(value);results.append((result,counter.value));assert counter.value==(1 if options.get('call',True) else 0)
      assert results[0]==results[1],(name,value,results);executed+=1
    (a.out/'summary.json.gz').write_bytes(gzip.compress(json.dumps(dict(controls=rows,host_cases=executed,differences=0,idempotent=len(rows))).encode()))
    print(json.dumps(dict(controls=len(rows),host_cases=executed,differences=0)))
