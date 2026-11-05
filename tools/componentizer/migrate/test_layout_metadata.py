#!/usr/bin/env python3
"""Retained source contracts must evolve with actual record layouts."""
from tools.common import run_logged
import argparse, gzip, json, subprocess, tempfile
from pathlib import Path

def main():
 p=argparse.ArgumentParser();p.add_argument('--append',type=Path,required=True);p.add_argument('--value',type=Path,required=True);p.add_argument('--units',type=Path,required=True);p.add_argument('--imports',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 checks=[];ordinal=0
 def run(args,success=True):
  nonlocal ordinal
  ordinal+=1;args=list(map(str,args));r = run_logged(args, a.out / f'{ordinal:02d}.log.gz', check=False, status_key='returncode')
  if (r.returncode==0)!=success:raise RuntimeError(r.stderr.decode())
  return r

 def _legacy_run(args,success=True):
  nonlocal ordinal
  ordinal+=1;args=list(map(str,args));r=subprocess.run(args,capture_output=True)
  (a.out/f'{ordinal:02d}.log.gz').write_bytes(gzip.compress(json.dumps(dict(argv=args,returncode=r.returncode)).encode()+b'\n'+r.stdout+r.stderr))
  if (r.returncode==0)!=success:raise RuntimeError(r.stderr.decode())
  return r
 with tempfile.TemporaryDirectory(prefix='rt-layout-metadata-') as temporary:
  w=Path(temporary)
  (w/'types.h').write_text('struct record {unsigned a,b;};\nstruct tail {unsigned a,b;unsigned long long reserved;};\nstruct moved {unsigned long long reserved;unsigned b,a;};\n')
  (w/'body.c').write_text('#include "types.h"\n__attribute__((noinline)) void body(struct record *p){p->a+=p->b;}\n')
  (w/'schema.c').write_text('#include "types.h"\nstruct record a;struct tail b;struct moved c;\n')
  run(['clang-18','-target','x86_64-unknown-linux-gnu','-O2','-g','-emit-llvm','-c',w/'body.c','-o',w/'body.bc'])
  run([a.units,'--input',w/'body.bc','--out',w/'units','--select-function=body'])
  source=next((w/'units').glob('*.bc'))
  run(['clang-18','-target','bpf','-O2','-g','-c',w/'schema.c','-o',w/'schema.o'])
  for label,tool,target,extra in [('tail',a.append,'tail',[]),('moved',a.value,'moved',['reserved'])]:
   run([tool,source,w/'schema.o','record',w/'schema.o',target,w/(label+'.bc'),w/(label+'.json'),*extra])
   for argument,valid in [(target,True)]:
    stem=label+'-'+argument;(w/(stem+'.c')).write_text('#include "types.h"\nextern void body(struct '+argument+' *);\nvoid caller(struct '+argument+' *p){body(p);}\n')
    run(['clang-18','-target','x86_64-unknown-linux-gnu','-O2','-g','-emit-llvm','-c',w/(stem+'.c'),'-o',w/(stem+'.bc')])
    result=run([a.imports,w/(stem+'.bc'),w/(stem+'-bound.bc'),w/(label+'.bc')],valid)
    checks.append(dict(layout=label,caller_type=argument,accepted=valid))
   (w/(label+'-main.c')).write_text('#include "types.h"\nextern void body(struct '+target+' *);\nint main(void){struct '+target+' p={.a=7,.b=11,.reserved=0};body(&p);return p.a!=18 || p.b!=11 || p.reserved!=0;}\n')
   run(['clang-18','-O2',w/(label+'.bc'),w/(label+'-main.c'),'-o',w/(label+'-check')]);run([w/(label+'-check')])
   checks.append(dict(layout=label,native_host_value_check=True))
 print(json.dumps(dict(checks=checks,scope='host contract/code-generation diagnostics; no KVM verdict')))
