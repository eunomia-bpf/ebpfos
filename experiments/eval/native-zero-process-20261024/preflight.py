#!/usr/bin/env python3
"""Compile the actual source variants and retain conservative compatibility."""
import argparse,gzip,json,shlex,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--image-build',type=Path,default=Path('/var/tmp/wk-native-zero-process-20261024-01'));a=p.parse_args();w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);start=time.monotonic_ns();rc=1
 def run(label,args,cwd=ROOT):
  args=list(map(str,args));q=subprocess.run(args,cwd=cwd,capture_output=True);(r/(label+'.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,returncode=q.returncode)).encode()));(r/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));q.check_returncode()
 try:
  build=a.image_build.resolve();saved=(build/'image/drivers/char/.mem.o.cmd').read_text().splitlines()[0].split(':=',1)[1].replace('$(pound)','#');args=shlex.split(saved);args=args[:args.index(';')]if';'in args else args;args=[x for x in args if not x.startswith('-Wp,')];i=args.index('-o');del args[i:i+2];args=[x for x in args if not x.endswith('/drivers/char/mem.c')]
  source=w/'source_effects.cpp';source.write_bytes((ROOT/'tools/componentizer/link_compat/source_effects.cpp').read_bytes());(r/'source_effects.cpp.gz').write_bytes(gzip.compress(source.read_bytes()));flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','analysis'],text=True));run('reader-build',['clang++-18','-O2','-Wall','-Wextra','-Werror','-Wno-unused-parameter',source,*flags,'-std=c++17','-o',w/'source-effects'])
  reports={}
  for label in ['before','fixed']:
   unit=build/'source/drivers/char'/('wk_zero_'+label+'.c');(r/(label+'-unit.c.gz')).write_bytes(gzip.compress(unit.read_bytes()));run(label+'-compile',[*args,'-emit-llvm','-c',unit,'-o',w/(label+'.bc')],build/'image');run(label+'-effects',[w/'source-effects','--input',w/(label+'.bc'),'--function','wk_'+label+'_read_zero','--shared-state','--output',w/(label+'.json')]);reports[label]=json.loads((w/(label+'.json')).read_text());(r/(label+'-effects.json.gz')).write_bytes(gzip.compress((w/(label+'.json')).read_bytes()))
  sys.path.insert(0,str(ROOT));from runtime.link.compatibility import compare
  result=compare(reports['before'],reports['fixed']);(r/'comparison.json.gz').write_bytes(gzip.compress(json.dumps(result).encode()));print(json.dumps(dict(allowed=result['allowed'],reason=result['reason'],before_complete=reports['before']['complete'],fixed_complete=reports['fixed']['complete'],unresolved_before=reports['before']['unresolved'],unresolved_fixed=reports['fixed']['unresolved'])),flush=True);rc=0
 finally:(r/'runner-exit.json.gz').write_bytes(gzip.compress(json.dumps(dict(returncode=rc,elapsed_ns=time.monotonic_ns()-start)).encode()));(r/'preflight.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
 return rc
if __name__=='__main__':raise SystemExit(main())
