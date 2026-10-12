#!/usr/bin/env python3
"""Check compiled source/physical imports using actual Clang declarations."""
import argparse,gzip,json,os,subprocess
from pathlib import Path
from run_minmax import command,packed,ROOT,CANONICAL
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--tool',type=Path,required=True)
 p.add_argument('--types',type=Path,required=True);a=p.parse_args();out=a.out.resolve();w=out/'work/import-tests';w.mkdir()
 env=dict(os.environ,EBPFOS_TYPE_BTF=str(CANONICAL/'vmlinux.btf'))
 cases=dict(provider='struct cell { unsigned long first; void *pointer; }; void rt_generic_account(struct cell *p,long n) { p->first+=n; }',
  matching='struct cell { unsigned long first; void *pointer; }; extern void rt_generic_account(struct cell *,long); void use(struct cell *p,long n) { rt_generic_account(p,n); }',
  reordered='struct cell { void *pointer; unsigned long first; }; extern void rt_generic_account(struct cell *,long); void use(struct cell *p,long n) { rt_generic_account(p,n); }',
  signedness='struct cell { unsigned long first; void *pointer; }; extern void rt_generic_account(struct cell *,unsigned long); void use(struct cell *p,unsigned long n) { rt_generic_account(p,n); }',
  width='struct cell { unsigned long first; void *pointer; }; extern void rt_generic_account(struct cell *,int); void use(struct cell *p,int n) { rt_generic_account(p,n); }',
  incomplete='struct cell; extern void rt_generic_account(struct cell *,long); void use(struct cell *p,long n) { rt_generic_account(p,n); }',
  kfunc='struct cell { unsigned long first; void *pointer; }; extern void rt_generic_account(struct cell *,long) __attribute__((section(".ksyms"))); void use(struct cell *p,long n) { rt_generic_account(p,n); }')
 for name,source in cases.items():
  c=w/(name+'.c');c.write_text(source+'\n');packed(out/('imports-'+name+'.c.gz'),c.read_bytes())
  command(out,['clang-18','-target','bpf','-O2','-g','-funsigned-char','-emit-llvm','-c',c,'-o',w/(name+'.bc')],'imports-'+name+'-source')
  command(out,['opt-18','-load-pass-plugin='+str(a.types.resolve()),'-passes=ebpfos-btf-object-types,ebpfos-btf-call-types,verify',w/(name+'.bc'),'-o',w/(name+'-typed.bc')],'imports-'+name+'-types',env=env)
 rows=[]
 for name in (*[n for n in cases if n!='provider'],'ambiguous'):
  caller='matching' if name=='ambiguous' else name;inputs=[w/'provider-typed.bc']*(2 if name=='ambiguous' else 1)
  argv=list(map(str,[a.tool,w/(caller+'-typed.bc'),w/(name+'-bound.bc'),*inputs]));r=subprocess.run(argv,capture_output=True)
  packed(out/('imports-'+name+'-bind.log.gz'),json.dumps(dict(argv=argv,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
  expected=0 if name in ('matching','kfunc') else 1
  assert bool(r.returncode)==bool(expected),(name,r.stderr.decode())
  if not expected:command(out,['llvm-diff-18',w/(caller+'-typed.bc'),w/(name+'-bound.bc')],'imports-'+name+'-instructions')
  if name=='kfunc':assert not r.stdout
  if name=='matching':assert 'compiled_import rt_generic_account' in r.stdout.decode()
  rows.append(dict(case=name,rc=r.returncode,message=r.stderr.decode().strip(),instructions_changed=False))
 packed(out/'import-controls.json.gz',json.dumps(rows,indent=2).encode());print('Compiled-import positive/negative contracts pass; instructions unchanged.')
if __name__=='__main__':main()
