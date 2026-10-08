#!/usr/bin/env python3
"""Nonnull byte-memory ABI preconditions are statically enforced, not assumed."""
import argparse,json,subprocess
from pathlib import Path
SOURCE=r'''
struct record { unsigned value; };
__attribute__((noinline)) unsigned writer(struct record *p __attribute__((btf_decl_tag("arg:nonnull")))) { return ++p->value; }
struct record storage;
#if defined(NULL_CALL)
unsigned caller(void) { return writer((void *)0); }
#elif defined(UNKNOWN_CALL)
unsigned caller(struct record *p) { return writer(p); }
#elif defined(GUARDED_CALL)
unsigned caller(struct record *p) { return p ? writer(p) : 0; }
#elif defined(FORWARDED_CALL)
unsigned caller(struct record *p __attribute__((btf_decl_tag("arg:nonnull")))) { return writer(p); }
#else
unsigned caller(void) { return writer(&storage); }
#endif
'''
def main():
 p=argparse.ArgumentParser(__doc__);p.add_argument('--plugin',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 (a.out/'source.c').write_text(SOURCE);results={};commands=[]
 controls=[('O1','VALID_CALL',True),('O1','NULL_CALL',False),('O1','UNKNOWN_CALL',False),('O1','GUARDED_CALL',True),('O1','FORWARDED_CALL',True),('O0','VALID_CALL',True),('O0','NULL_CALL',False)]
 for optimization,name,accept in controls:
  label=optimization+'-'+name;folder=a.out/label;folder.mkdir(exist_ok=True)
  argv=['clang-18','-'+optimization,'-g','-target','bpf','-fno-delete-null-pointer-checks','-D'+name,'-emit-llvm','-c',str(a.out/'source.c'),'-o',str(folder/'source.bc')]
  r=subprocess.run(argv,capture_output=True,text=True);commands.append(dict(argv=argv,rc=r.returncode));r.check_returncode()
  argv=['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-component-subprograms,verify',str(folder/'source.bc'),'-o',str(folder/'result.bc')]
  r=subprocess.run(argv,capture_output=True,text=True);commands.append(dict(argv=argv,rc=r.returncode));(folder/'compiler.log').write_text(r.stdout+r.stderr)
  assert (r.returncode==0)==accept,(name,r.stdout+r.stderr)
  if not accept:assert 'caller must statically prove a non-null object' in r.stderr
  else:
   r=subprocess.run(['llvm-diff-18',str(folder/'source.bc'),str(folder/'result.bc')],capture_output=True,text=True);assert r.returncode==0,r.stderr
  results[label]=dict(expected_accept=accept,compiler_rc=r.returncode if accept else commands[-1]['rc'])
 (a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');(a.out/'summary.json').write_text(json.dumps(results,indent=2)+'\n');print(json.dumps(results))
if __name__=='__main__':main()
