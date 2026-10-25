#!/usr/bin/env python3
"""Compare actual per-process compiled priority calls against an unchanged peer."""
import argparse
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[3]
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--prepared',type=Path,default=Path('results/wk-priority-link-cost-20261024-02'));p.add_argument('--observer',action='store_true');p.add_argument('--iterations',type=int,default=100000);p.add_argument('--rounds',type=int,default=8);a=p.parse_args();w=a.work.resolve();r=a.out.resolve();r.mkdir(parents=True,exist_ok=True);fd=os.open(r/'launch.claim',os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd);start=time.monotonic_ns();rc=1
try:
 w.mkdir(parents=True,exist_ok=True);source=Path(__file__).with_name('probe.cpp');argv=['clang++-18','-O2','-Wall','-Wextra','-Werror','-static',str(source),'-o',str(w/'probe')];q=subprocess.run(argv,cwd=ROOT,capture_output=True);(r/'build.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,returncode=q.returncode,stderr=q.stderr.decode())).encode()));q.check_returncode();(r/'probe.cpp.gz').write_bytes(gzip.compress(source.read_bytes()))
 rows=json.loads(gzip.decompress((a.prepared.resolve()/'pipeline/prepared.json.gz').read_bytes()));names=[x['function']for x in rows];assert len(rows)==2 and all(x['status']=='emitted'for x in rows);catalog=w/'catalog.json';catalog.write_text(json.dumps(rows));(r/'catalog.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()))
 for name in ['manager.o','task-manager.o']:
  data=(Path('/var/tmp/wk-stable-tty-process-20261024-01')/name).read_bytes();(w/name).write_bytes(data);(r/(name+'.gz')).write_bytes(gzip.compress(data))
 if a.observer:
  sys.path.insert(0,str(ROOT));from runtime.measure.measurement_build import build_count_observer
  build_count_observer(w,r,Path('/var/tmp/wk-livepatch-tty-20261024-01/source'),generated_headers=Path('/var/tmp/wk-livepatch-tty-20261024-01/image/tools/bpf/resolve_btfids/libbpf/include'))
 commands=[dict(op='link',functions=names,require_all=True),dict(op='spawn',argv=['/probe','0',str(a.rounds),str(a.iterations)],ready=True,stdout='/output/selected.csv'),dict(op='unlink',functions=names,require_all=True),dict(op='exec',argv=['/probe','1',str(a.rounds),str(a.iterations)],stdout='/output/peer.csv'),dict(op='join'),dict(op='status',lifetimes=True),dict(op='commit'),dict(op='retire',functions=names),dict(op='status',lifetimes=True,lifetime_wait_ms=5000)]
 path=w/'commands.jsonl';path.write_text(''.join(json.dumps(x)+'\n'for x in commands));files={'controller':'/var/tmp/rt-shared-mm-offer-retirement-20261023-01/controller','manager.o':str(w/'manager.o'),'task-manager.o':str(w/'task-manager.o'),'probe':str(w/'probe')};session=dict(scope='task',catalog=str(catalog),commands=str(path))
 if a.observer:
  sample=w/'sample.json';sample.write_text(json.dumps([dict(function=n,slot=i,result_bits=64,scalar_differential=False)for i,n in enumerate(names)]));files.update({'sample.json':str(sample),'observer.o':str(w/'observer.o')});session['environment']='RT_LINK_COUNT_PLAN=/sample.json RT_LINK_COUNT_OBJECT=/observer.o'
 plan=dict(image='/var/tmp/wk-livepatch-tty-20261024-01/image/arch/x86/boot/bzImage',controller='controller',manager='manager.o',task_manager='task-manager.o',files=files,sessions=[session],native=f'/probe 0 {a.rounds} {a.iterations} > /output/selected.csv & worker=$!\n/probe 1 {a.rounds} {a.iterations} > /output/peer.csv\nresult=$?\nwait "$worker" || exit 1\nexit "$result"',memory_mib=4096,timeout_seconds=180,table_checks=[dict(arm=arm,file=group+'.csv',equals=dict(errors=0))for arm in ['native','compiled']for group in ['selected','peer']]);path=w/'plan.json';path.write_text(json.dumps(plan));(r/'protocol.json.gz').write_bytes(gzip.compress(json.dumps(dict(kind='unchanged-source route-cost control; no stable-fix or agent-benefit claim',observer=a.observer,rounds=a.rounds,iterations=a.iterations,per_group_calls_per_round=2*a.iterations,groups='selected child retains its immutable view while controller unlinks before spawning unchanged peer',CPU='alternate CPUs 0/1 every round; matching actual CPU checks',timing='wall/getrusage CPU for direct syscall loop only; includes query loop; excludes setup and correctness queries; microsecond CPU quantization')).encode()))
 argv=[sys.executable,str(ROOT/'tools/rt.py'),'run','--plan',str(path),'--work',str(w/'guests'),'--out',str(r/'guests'),'--guest-jobs','1'];q=subprocess.run(argv,cwd=ROOT,capture_output=True);(r/'guests-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,returncode=q.returncode)).encode()));(r/'guests.log.gz').write_bytes(gzip.compress(q.stdout+q.stderr));rc=q.returncode
finally:
 (r/'runner-exit.json.gz').write_bytes(gzip.compress(json.dumps(dict(returncode=rc,elapsed_ns=time.monotonic_ns()-start)).encode()));(r/'run.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
raise SystemExit(rc)
