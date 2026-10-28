"""Preserve strong atomic effects and reject weak/non-branch rewrites."""

import argparse,ctypes,csv,gzip,json,random,subprocess

from pathlib import Path

def run(name,args):
 args=list(map(str,args));r=subprocess.run(args,capture_output=True);(a.out/(name+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr));r.check_returncode();return r.stdout+r.stderr

def fixture(width=64,weak=False,volatile=False,branch=True,mixed=False,target='bpf',ordering='seq_cst seq_cst',undefined=None,ssa_undefined=False):
 t='i'+str(width);text='target triple = "'+target+'"\ndefine i64 @probe(ptr %p, '+t+' %expected, '+t+' %desired) {\n'
 if ssa_undefined:text+=' %unstable = select i1 true, '+t+' undef, '+t+' %expected\n'
 expected=undefined or ('%unstable'if ssa_undefined else'%expected')
 text+=' %pair = cmpxchg '+('weak 'if weak else'')+('volatile 'if volatile else'')+'ptr %p, '+t+' '+expected+', '+t+' %desired '+ordering+', align '+str(width//8)+', !atomic.test !0\n'
 text+=' %old = extractvalue { '+t+', i1 } %pair, 0\n %ok = extractvalue { '+t+', i1 } %pair, 1\n'
 if width!=64:text+=' %word = zext '+t+' %old to i64\n'
 old='%old'if width==64 else'%word'
 if mixed:text+=' %bit = zext i1 %ok to i64\n'
 if branch:
  text+=' br i1 %ok, label %yes, label %no\nyes:\n %value = xor i64 '+old+', 8193\n ret i64 %value\nno:\n'
  if mixed:text+=' %other = add i64 '+old+', %bit\n ret i64 %other\n'
  else:text+=' ret i64 '+old+'\n'
 else:text+=' %value = zext i1 %ok to i64\n ret i64 %value\n'
 return text+'}\n!0 = !{!"preserved atomic metadata"}\n'

cases=[('strong32',dict(width=32),1),('strong64',{},1),('volatile',dict(volatile=True),1),('acquire-release',dict(ordering='acq_rel acquire'),1),('weak',dict(weak=True),0),('weak-volatile',dict(weak=True,volatile=True),0),('value-result',dict(branch=False),0),('mixed-users',dict(mixed=True),0),('native',dict(target='x86_64-linux-gnu'),0),('narrow',dict(width=16),0),('literal-undef',dict(undefined='undef'),0),('literal-poison',dict(undefined='poison'),0),('unstable-ssa',dict(ssa_undefined=True),1)]

checks=[]

comparisons=[]


def main():
    global _, a, after, atomic, before, d, desired, expected, f, filename, full, got, inputs, ir, label, lib, libs, log, mask, memory, name, observed, options, original, output, p, result, results, rng, rows, second, source, stable, value, values, w, want, width, word, x, y, z
    p=argparse.ArgumentParser()
    p.add_argument('--plugin',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    rng=random.Random(0x1764)
    for name,options,want in cases:
     d=a.out/name;d.mkdir();before=d/'before.ll';after=d/'after.bc';before.write_text(fixture(**options));log=run(name,['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-strong-atomic-branches,verify',before,'-o',after]);got=log.count(b'atomic_success_branch ');assert got==want,(name,log)
     ir=run(name+'-dis',['llvm-dis-18',after,'-o','-']).decode();atomic=next(x.strip()for x in ir.splitlines()if '= cmpxchg 'in x);assert ir.count('= cmpxchg ')==1 and 'atomic.test' in atomic and 'preserved atomic metadata' in ir
     full=d/'full-product.bc';log=run(name+'-full-product',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-component-elf,verify',before,'-o',full]);assert log.count(b'atomic_success_branch ')==want
     if want:assert '%ok = extractvalue'not in ir and 'icmp eq' in ir
     else:assert '%ok = extractvalue'in ir
     second=d/'twice.bc';run(name+'-repeat',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-strong-atomic-branches,verify',after,'-o',second]);run(name+'-idempotent',['llvm-diff-18',after,second])
     original=next(x.strip()for x in before.read_text().splitlines()if '= cmpxchg 'in x).split('= ',1)[1].split(', !atomic.test')[0]
     observed=atomic.split('= ',1)[1].split(', !atomic.test')[0].replace('%atomic.expected','%unstable'if options.get('ssa_undefined')else'%expected')
     stable=not want or ('freeze i'+str(options.get('width',64))+' ' in ir and atomic.count('%atomic.expected')==1)
     checks.append(dict(case=name,expected_rewrites=want,rewrites=got,full_product_rewrites=want,atomics_before=1,atomics_after=1,metadata_preserved=True,ordering_volatile_weak_preserved=observed==original,expected_value_shared=stable,idempotent=True,passed=True));assert checks[-1]['ordering_volatile_weak_preserved'] and stable
     if options.get('undefined')or options.get('ssa_undefined'):
      comparisons.append(dict(case=name,host_pairs=0,return_differences=0,memory_differences=0));continue
     libs=[];width=options.get('width',64);word={16:ctypes.c_uint16,32:ctypes.c_uint32,64:ctypes.c_uint64}[width]
     for label,source in [('before',before),('after',after)]:
      output=d/(label+'.so');run(name+'-'+label+'-host',['clang-18','-target','x86_64-linux-gnu','-O2','-shared','-fPIC',source,'-o',output]);lib=ctypes.CDLL(str(output.resolve()));lib.probe.argtypes=[ctypes.POINTER(word),word,word];lib.probe.restype=ctypes.c_uint64;libs.append(lib)
     mask=(1<<width)-1;values=[0,1,2,mask,mask>>1];inputs=[(x,y,z)for x in values for y in values for z in values]
     inputs += [(rng.getrandbits(width),rng.getrandbits(width),rng.getrandbits(width))for _ in range(1024)]
     inputs += [(x,x,rng.getrandbits(width))for x in [rng.getrandbits(width)for _ in range(1024)]]
     for value,expected,desired in inputs:
      results=[]
      for lib in libs:
       memory=word(value);result=lib.probe(ctypes.byref(memory),word(expected),word(desired));results.append((result,memory.value))
      assert results[0]==results[1],(name,value,expected,desired,results)
     comparisons.append(dict(case=name,host_pairs=len(inputs),return_differences=0,memory_differences=0))
    for filename,rows in [('checks.csv',checks),('host-pairs.csv',comparisons)]:
     with(a.out/filename).open('w',newline='')as f:w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
    print(json.dumps(dict(controls=len(checks),host_pairs=sum(x['host_pairs']for x in comparisons),differences=0)))
