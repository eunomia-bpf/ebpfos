#!/usr/bin/env python3
"""Drive quiescent allocation snapshots through source-checked object-link."""
import argparse
import gzip
import json
import subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]

def main():
 p=argparse.ArgumentParser();p.add_argument('--kernel-work',type=Path,required=True);p.add_argument('--source-work',type=Path,required=True);p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);kernel=a.kernel_work.resolve();source=a.source_work.resolve()
 def member(function,replacement,name):return dict(function=function,replacement=replacement,source=str(source/(name+'.bc')))
 commands=[dict(op='baseline',function='null_lseek',source=str(source/'baseline.bc')),dict(op='baseline',function='noop_llseek',source=str(source/'noop-baseline.bc'))]
 for version,name in [(7,'return-seven'),(9,'return-nine')]:
  commands += [dict(op='prepare',name=str(version),bindings=[member('null_lseek','rt_null_lseek_a' if version==7 else 'rt_null_lseek_b',name),member('noop_llseek','rt_noop_lseek_good','noop-good')]),dict(op='spawn',id='group-'+str(version),view=str(version),argv=['/workload',str(version)],ready=True,stdout='/output/memory-'+str(version)+'.csv')]
 def execute(command):commands.append(dict(op='exec',argv=['/bin/busybox','sh','-c',command]))
 def go(phase):execute('touch /tmp/memory-'+phase+'-go')
 def both(phase,next_phase):execute('while [ ! -e /tmp/memory-'+phase+'-7 ] || [ ! -e /tmp/memory-'+phase+'-9 ]; do sleep 0.01; done\ntouch /tmp/memory-'+next_phase+'-go')
 go('full');both('full-done','half-close');both('half-ready','half');both('half-done','one-close');both('one-ready','one');both('one-done','alias');both('alias-done','none-close');both('none-ready','none');both('none-done','race');both('race-ready','race-check');both('race-done','finished')
 commands += [dict(op='join',id='group-7'),dict(op='join',id='group-9')]
 session=w/'session.jsonl';session.write_text(''.join(json.dumps(c)+'\n' for c in commands))
 command=['python3',ROOT/'tools/rt.py','object-link','--session',session,'--sdk',kernel/'source','--libbpf',kernel/'build/tools/bpf/resolve_btfids/libbpf/libbpf.a','--image',kernel/'build/arch/x86/boot/bzImage','--work',w/'runtime','--out',r/'runtime','--file','workload='+str(kernel/'memory-workload')]
 q=subprocess.run(list(map(str,command)),capture_output=True,text=True);(r/'framework-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=list(map(str,command)),rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(q.stdout,q.stderr,flush=True);q.check_returncode()
if __name__=='__main__':main()
