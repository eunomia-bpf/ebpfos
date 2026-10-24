#!/usr/bin/env python3
"""Fixed source-object guards: effects, failure-before-write and exclusions."""
import argparse,ctypes,gzip,json,mmap,os,re,resource,signal,subprocess
from pathlib import Path
SOURCE='''
#ifdef __bpf__
#define BOUND __attribute__((btf_decl_tag("bpf_kfunc")))
#else
#define BOUND
#endif
struct record {unsigned long words[2];unsigned long last;};
struct tail {unsigned long words[1];};
struct pointers {unsigned long words[2];void *last;};
struct qualified {unsigned long words[2];const unsigned long last;};
void consume(void *);
void *escaped;
void dynamic(struct record *p,unsigned long i,unsigned long v){p->words[i]=v;}
void signed_index(struct record *p,long i,unsigned long v){p->words[i]=v;}
void guarded(struct record *p,unsigned long i,unsigned long v){if(i<2)p->words[i]=v;}
void fixed(struct record *p,unsigned long i,unsigned long v){p->last=v;}
void array_tail(struct tail *p,unsigned long i,unsigned long v){p->words[i]=v;}
void pointer_record(struct pointers *p,unsigned long i,unsigned long v){p->words[i]=v;}
void qualified_record(struct qualified *p,unsigned long i,unsigned long v){p->words[i]=v;}
void escape(struct record *p,unsigned long i,unsigned long v){escaped=p;p->words[i]=v;}
void unknown_call(struct record *p,unsigned long i,unsigned long v){consume(p);p->words[i]=v;}
void two_indices(struct record *p,unsigned long i,unsigned long j){p->words[i]=1;p->words[j]=2;}
void atomic_write(struct record *p,unsigned long i,unsigned long v){__atomic_fetch_or(&p->words[i],v,__ATOMIC_RELAXED);}
void volatile_write(struct record *p,unsigned long i,unsigned long v){*(volatile unsigned long *)&p->words[i]=v;}
unsigned long reader(struct record *p,unsigned long i,unsigned long v){return p->words[i];}
void ordinary_array(struct record *p,unsigned long i,unsigned long v){p[i].last=v;}
void sized_array(struct record *p,unsigned long bytes__sz,unsigned long v){p->words[bytes__sz]=v;}
'''
def main():
 p=argparse.ArgumentParser();p.add_argument('--tool',type=Path,required=True);p.add_argument('--seed',type=Path,required=True);p.add_argument('--btf',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--scope-plugin',type=Path);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(name,argv):
  argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True);commands.append(dict(label=name,argv=argv,rc=r.returncode));(a.out/(name+'.log.gz')).write_bytes(gzip.compress((r.stdout+r.stderr).encode()));r.check_returncode();return r.stdout
 names=re.findall(r'(?:void|unsigned long) (\w+)\(',SOURCE)
 source=SOURCE
 for name in names:
  source=re.sub(r'\b'+name+r'\b','v_record_bounds_'+name,source)
 for name in names:
  if name not in ['consume','ordinary_array']:
   source=source.replace('void v_record_bounds_'+name+'(', 'BOUND void v_record_bounds_'+name+'(').replace('unsigned long v_record_bounds_'+name+'(', 'BOUND unsigned long v_record_bounds_'+name+'(')
 (a.out/'source.c').write_text(source)
 run('source',['clang-18','-O1','-g','-fPIC','-fno-strict-aliasing','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
 run('control-btf',['clang-18','-target','bpf','-mcpu=v4','-O1','-g','-c',a.out/'source.c','-o',a.out/'control-btf.o'])
 command=[a.tool.resolve(),a.out/'source.bc',a.seed.resolve(),a.btf.resolve(),a.out/'control-btf.o',a.out/'after.bc']
 reports=[json.loads(l)for l in run('guards',command).splitlines()if l.startswith('{')]
 actual={r['fixed_record_bounds']['function'].removeprefix('v_record_bounds_'):r['fixed_record_bounds']for r in reports if'fixed_record_bounds'in r};expected={'dynamic','signed_index','atomic_write','volatile_write'}
 assert set(actual)==expected,actual
 assert all(r['bytes']==24 and r['maximum_index']==2 for r in actual.values()),actual
 scope_controls=0
 if a.scope_plugin:
  for label,name in [('direct',''),('changed','v_record_bounds_dynamic')]:
   scoped=a.out/(label+'-source.bc');target=a.out/(label+'-bounds.bc')
   run(label+'-scope',['opt-18','-load-pass-plugin='+str(a.scope_plugin.resolve()),'-passes=ebpfos-check-scope<'+name+'>,verify',a.out/'source.bc','-o',scoped])
   report=[json.loads(l)for l in run(label+'-bounds',[a.tool.resolve(),scoped,a.seed.resolve(),a.btf.resolve(),a.out/'control-btf.o',target]).splitlines()if l.startswith('{')]
   selected={r['fixed_record_bounds']['function']for r in report if'fixed_record_bounds'in r}
   assert selected==({name}if name else set()),(label,selected)
   # The helper appends matching-image metadata, renumbering debug IDs.
   # LLVM compares the actual unselected bodies independently of those IDs.
   untouched=['v_record_bounds_'+n for n in names if n!='consume' and 'v_record_bounds_'+n not in selected]
   run(label+'-unchanged',['llvm-diff-18',scoped,target,*untouched])
   scope_controls+=1
 repeat=[json.loads(l)for l in run('repeat',[a.tool.resolve(),a.out/'after.bc',a.seed.resolve(),a.btf.resolve(),a.out/'control-btf.o',a.out/'repeat.bc']).splitlines()if l.startswith('{')];assert repeat==[dict(checks=0)],repeat
 run('unchanged',['llvm-diff-18',a.out/'after.bc',a.out/'repeat.bc'])
 run('host-guards',[*command[:-1],a.out/'host.bc','host'])
 (a.out/'support.c').write_text('void v_record_bounds_consume(void*p){}\n')
 for arm,bc in [('before','source.bc'),('after','host.bc')]:run(arm,['clang-18','-O1','-shared','-fPIC',a.out/bc,a.out/'support.c','-o',a.out/(arm+'.so')])
 libs=[ctypes.CDLL(str((a.out/(s+'.so')).resolve()))for s in ['before','after']];pairs=0
 tested=['dynamic','signed_index','guarded','fixed','array_tail','pointer_record','qualified_record','escape','unknown_call','two_indices','atomic_write','volatile_write','reader','ordinary_array','sized_array']
 for n in tested:
  for seed in range(32):
   for index in range(1 if n=='array_tail'else 2):
    results=[]
    for lib in libs:
     memory=(ctypes.c_ubyte*128)(*((seed+i*7)&255 for i in range(128)));fn=getattr(lib,'v_record_bounds_'+n);fn.argtypes=[ctypes.c_void_p,ctypes.c_uint64,ctypes.c_uint64];fn.restype=ctypes.c_uint64 if n=='reader'else None;value=fn(memory,index,(seed%2)if n=='two_indices'else seed*71);results.append((bytes(memory),value))
    assert results[0]==results[1],(n,seed,index);pairs+=1
 # Faulting host-only variants retain the production guard and use llvm.trap.
 # Shared backing proves no invalid write happened before the failure.
 resource.setrlimit(resource.RLIMIT_CORE,(0,0));failures=0
 for n in sorted(expected):
  for index in [3,0xffffffffffffffff]:
   memory=mmap.mmap(-1,4096);memory[:]=b'X'*4096;data=(ctypes.c_ubyte*4096).from_buffer(memory);fn=getattr(libs[1],'v_record_bounds_'+n);pid=os.fork()
   if not pid:
    fn(ctypes.byref(data,64),index,71);os._exit(1)
   _,status=os.waitpid(pid,0);assert os.WIFSIGNALED(status)and os.WTERMSIG(status)==signal.SIGILL,(n,index,status);assert memory[:]==b'X'*4096;failures+=1;del data;memory.close()
 (a.out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()));result=dict(controls=15,scope_controls=scope_controls,inserted_checks=len(expected),repeat_checks=0,host_state_pairs=pairs,differences=0,failures_before_write=failures);(a.out/'counts.json').write_text(json.dumps(result));print(json.dumps(result))
if __name__=='__main__':main()
