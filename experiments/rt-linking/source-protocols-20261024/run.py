#!/usr/bin/env python3
"""Use the framework to reject changed protocols while two views execute."""
import argparse
import errno
import gzip
import json
import subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
def main():
 p=argparse.ArgumentParser();p.add_argument('--kernel-work',type=Path,required=True);p.add_argument('--source-work',type=Path,required=True);p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);s=a.source_work.resolve();k=a.kernel_work.resolve();manifest=json.loads((s/'manifest.json').read_text())
 def binding(function,label):return dict(function=function,replacement=manifest[label]['function'],source=str(s/(label+'.bc')))
 commands=[dict(op='baseline',function='null_lseek',source=str(s/'baseline.bc')),dict(op='baseline',function='noop_llseek',source=str(s/'noop-baseline.bc'))]
 for label,version in [('seven',7),('nine',9)]:commands += [dict(op='prepare',name=label,bindings=[binding('null_lseek',label),binding('noop_llseek','noop-good')]),dict(op='spawn',id='group-'+label,view=label,argv=['/workload',str(version)],ready=True,stdout='/output/group-'+label+'.csv')]
 for label in ['write-change','lock-removed','lock-address','write-outside-lock','rcu-removed','rcu-unbalanced','reference-removed','reference-unbalanced','assembly']:
  commands.append(dict(op='prepare',name=label,bindings=[binding('null_lseek',label)],expect_errno=-errno.EPROTOTYPE if manifest[label]['complete'] else -errno.EOPNOTSUPP))
 commands += [dict(op='prepare',name='bad-last-member',bindings=[binding('null_lseek','seven'),binding('noop_llseek','noop-bad')],expect_errno=-errno.EPROTOTYPE),dict(op='exec',argv=['/bin/busybox','touch','/tmp/seek-go']),dict(op='join',id='group-seven'),dict(op='join',id='group-nine')]
 session=w/'session.jsonl';session.write_text(''.join(json.dumps(c)+'\n' for c in commands))
 argv=['python3',ROOT/'tools/rt.py','object-link','--session',session,'--sdk',k/'source','--libbpf',k/'build/tools/bpf/resolve_btfids/libbpf/libbpf.a','--image',k/'build/arch/x86/boot/bzImage','--work',w/'runtime','--out',r/'runtime','--file','workload='+str(k/'protocol-workload')]
 q=subprocess.run(list(map(str,argv)),capture_output=True,text=True);(r/'framework-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=list(map(str,argv)),rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(q.stdout,q.stderr,flush=True);q.check_returncode()
if __name__=='__main__':main()
