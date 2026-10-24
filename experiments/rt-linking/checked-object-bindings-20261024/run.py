#!/usr/bin/env python3
"""Exercise the shared object-link framework with real source-field checks."""
import argparse
import errno
import gzip
import json
import subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]

def main():
 p=argparse.ArgumentParser();p.add_argument('--kernel-work',type=Path,required=True);p.add_argument('--source-work',type=Path,required=True);p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);source=a.source_work.resolve();kernel=a.kernel_work.resolve()
 def binding(function,replacement,effects):return dict(function=function,replacement=replacement,source=str(source/(effects+'.bc')))
 null=lambda replacement,effects:binding('null_lseek',replacement,effects)
 noop=lambda replacement,effects:binding('noop_llseek',replacement,effects)
 commands=[dict(op='baseline',function='null_lseek',source=str(source/'baseline.bc')),dict(op='baseline',function='noop_llseek',source=str(source/'noop-baseline.bc')),dict(op='prepare',name='seven',bindings=[null('rt_null_lseek_a','return-seven'),noop('rt_noop_lseek_good','noop-good')]),dict(op='spawn',id='group-seven',view='seven',argv=['/workload','7'],ready=True,stdout='/output/group-seven.csv'),dict(op='prepare',name='nine',bindings=[null('rt_null_lseek_b','return-nine'),noop('rt_noop_lseek_good','noop-good')]),dict(op='spawn',id='group-nine',view='nine',argv=['/workload','9'],ready=True,stdout='/output/group-nine.csv')]
 for name,replacement in [('different-value','rt_null_lseek_bad'),('different-field','rt_null_lseek_field'),('linux-refcount-added','rt_null_lseek_ref'),('linux-lock-added','rt_null_lseek_lock'),('linux-rcu-added','rt_null_lseek_rcu')]:
  commands.append(dict(op='prepare',name=name,bindings=[null(replacement,name)],expect_errno=-errno.EOPNOTSUPP if name.startswith('linux-') else -errno.EPROTOTYPE))
 commands += [dict(op='prepare',name='bad-last-member',bindings=[null('rt_null_lseek_a','return-seven'),noop('rt_noop_lseek_bad','noop-bad')],expect_errno=-errno.EPROTOTYPE),dict(op='exec',argv=['/bin/busybox','touch','/tmp/seek-go']),dict(op='join',id='group-seven'),dict(op='join',id='group-nine')]
 session=w/'session.jsonl';session.write_text(''.join(json.dumps(c)+'\n' for c in commands))
 command=['python3',ROOT/'tools/rt.py','object-link','--session',session,'--sdk',kernel/'source','--libbpf',kernel/'build/tools/bpf/resolve_btfids/libbpf/libbpf.a','--image',kernel/'build/arch/x86/boot/bzImage','--work',w/'runtime','--out',r/'runtime','--file','workload='+str(kernel/'checked-seek-workload')]
 q=subprocess.run(list(map(str,command)),capture_output=True,text=True)
 (r/'framework-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=list(map(str,command)),rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()))
 print(q.stdout,q.stderr,flush=True);q.check_returncode()
if __name__=='__main__':main()
