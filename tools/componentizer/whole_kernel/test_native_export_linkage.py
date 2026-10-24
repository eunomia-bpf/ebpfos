"""Public native exports need global proofs; private callees keep their scope."""
import argparse,csv,gzip,json,re,subprocess
from pathlib import Path


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['before','driver','btf','work','out']:p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--linux-unit',type=Path)
 a=p.parse_args();w=a.work.resolve();out=a.out.resolve();w.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True);commands=[];rows=[]
 def run(label,argv):
  argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True);commands.append(dict(label=label,argv=argv,rc=q.returncode,stdout=q.stdout.decode(errors='replace'),stderr=q.stderr.decode(errors='replace')));(out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()));q.check_returncode();return q.stdout.decode()
 helper='static __attribute__((noinline)) long helper(long x){return x^1;}\n'
 cases={
  'public-alias':helper+'static long body(long x){return helper(x);}\nextern long entry(long) __attribute__((alias("body")));\n',
  'public-hidden':helper+'__attribute__((visibility("hidden"))) long entry(long x){return helper(x);}\n',
  'private-root':helper+'static __attribute__((used,noinline)) long entry(long x){return helper(x);}\n',
 }
 if a.linux_unit:cases['linux-syscall']=None
 for name,code in cases.items():
  root='__x64_sys_sched_yield' if code is None else 'entry'
  source=w/(name+'.c');bc=w/(name+'.bc')
  if code is None:bc.write_bytes(a.linux_unit.read_bytes())
  else:
   source.write_text(code);run(name+'-compile',['clang-18','-O2','-g','-emit-llvm','-c',source,'-o',bc])
  code_bytes={};scopes={}
  for label,driver in [('before',a.before),('after',a.driver)]:
   load=w/(name+'-'+label+'.bc');obj=load.with_suffix('.o');raw=load.with_suffix('.text')
   run(name+'-'+label,[driver.resolve(),'--input',bc,'--entry',root,'--entry-section','syscall','--native-export-names','--btf',a.btf.resolve(),'--out',load])
   ir=run(name+'-'+label+'-ir',['llvm-dis-18',load,'-o','-'])
   def local(function):
    line=next(line for line in ir.splitlines() if line.startswith('define ') and '@'+function+'(' in line)
    ident=re.search(r'!dbg !(\d+)',line)[1];scope=next(line for line in ir.splitlines() if line.startswith('!'+ident+' ='))
    if label=='after':assert 'name: \"'+function+'\"' in scope,(name,function,scope)
    return 'SPFlagLocalToUnit' in scope
   scopes[label]=(local(root),local('helper') if code is not None else True)
   run(name+'-'+label+'-object',['llc-18','-march=bpf','-mcpu=v3','-filetype=obj',load,'-o',obj])
   run(name+'-'+label+'-text',['llvm-objcopy-18','--dump-section','.text='+str(raw),obj]);code_bytes[label]=raw.read_bytes()
   for path in [load,obj,raw]:(out/(path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
  assert code_bytes['before']==code_bytes['after'],name
  assert scopes['after']==(name=='private-root',True),(name,scopes)
  if name=='public-alias':assert scopes['before'][0],scopes
  rows.append(dict(case=name,before_root_private=int(scopes['before'][0]),after_root_private=int(scopes['after'][0]),private_callee_preserved=1,bytecode_unchanged=1))
  for path in [source,bc]:
   if path.exists():(out/(path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
 with (out/'results.csv').open('w') as stream:
  table=csv.DictWriter(stream,list(rows[0]),lineterminator='\n');table.writeheader();table.writerows(rows)
 print(json.dumps(dict(controls=len(rows),bytecode_comparisons=len(rows),kvm_runs=0)))


if __name__=='__main__':main()
