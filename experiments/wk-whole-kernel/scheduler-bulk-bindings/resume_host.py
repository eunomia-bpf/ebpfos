#!/usr/bin/env python3
"""Resume retained real bodies after host loss; keep missing accounting explicit."""
from pathlib import Path
import argparse,ast,csv,datetime,gzip,json,os,subprocess,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/scheduler-bulk-bindings-current.json'
def pack(p,v):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(v if isinstance(v,bytes)else json.dumps(v).encode(),mtime=0))
def write(p,rows):
 with p.open('w')as f:
  q=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');q.writeheader();q.writerows(rows)
def prepare():
 s=json.loads(STATE.read_text());raw=Path(s['raw']);arm=raw/'sched';work=Path(s['build']);proc=json.loads(gzip.decompress((arm/'process.json.gz').read_bytes()))
 assert not(raw/'exit.json.gz').exists()and not(arm/'result.json.gz').exists()
 assert not Path('/proc',str(proc['pid'])).exists(),'existing owned controller still active'
 saved=raw/'host-interruption-1';saved.mkdir()
 for name in ['identity.json.gz','per-function.jsonl.gz','source-functions.tsv.gz','process.json.gz','command.json.gz']:(saved/name).write_bytes((arm/name).read_bytes())
 for label,p in [('controller.log',work/'sched/controller.log'),('module-controller.log',work/'module-controller.log')]:pack(saved/(label+'.gz'),p.read_bytes())
 controller=ROOT/'.build/wk-whole-kernel'/(raw.name+'-scoped.py');old=controller.read_text();pack(saved/'scoped.py.gz',old.encode())
 # Only the host checkpoint reader and optional accounting restore change.
 current=(ROOT/'experiments/wk-busybox-open/scoped.py').read_text()
 def function(text,name):
  n=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef)and n.name==name)
  lines=text.splitlines(keepends=True);return ''.join(lines[n.lineno-1:n.end_lineno])
 before=function(old,'compiled_checkpoint');after=function(current,'compiled_checkpoint');assert old.count(before)==1
 patched=old.replace(before,after)
 before="if resumed is not None:\n        runner.CACHE.restore_accounting(json.loads(gzip.decompress(resumed['cache-metrics.json.gz'])))"
 after="if resumed is not None and 'cache-metrics.json.gz' in resumed:\n        runner.CACHE.restore_accounting(json.loads(gzip.decompress(resumed['cache-metrics.json.gz'])))"
 assert patched.count(before)==1;patched=patched.replace(before,after);ast.parse(patched);controller.write_text(patched)
 pack(saved/'resumed-scoped.py.gz',patched.encode())
 rows=[json.loads(x)for x in gzip.decompress((arm/'per-function.jsonl.gz').read_bytes()).decode().splitlines()]
 compiled=[r for r in rows if r['compiled']]
 assert len(compiled)==814
 for r in compiled:
  assert all((arm/k/(str(r['id'])+v)).is_file()for k,v in [('objects','.o.gz'),('units','.bc.gz')])
 memory=Path('/sys/fs/cgroup/memory.events').read_text()
 receipt=dict(observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),missing_controller_pid=proc['pid'],last_reported_preparations=500,retained_load_objects=len(list((arm/'load-objects').glob('*.o.gz'))),retained_compiled_bodies=len(compiled),final_cache_metrics_available=(arm/'cache-metrics.json.gz').exists(),memory_events=memory,dmesg='Operation not permitted',per_pid_cause='unknown; cumulative counters have no matching per-PID event',new_KVM_calls=0)
 pack(saved/'observation.json.gz',receipt);write(HERE/'host-interruption.csv',[{k:v for k,v in receipt.items()if k!='memory_events'}])
 write(HERE/'cache-accounting-scope.csv',[dict(scope='Resumed controller only',prior_interrupted_attempt_operations='unavailable',reason='Host disappeared before final Cache.close snapshot',new_KVM_calls=0)])
 frozen=work/'sched/sources'/s['revision']/'experiments/wk-whole-kernel/run.py';assert frozen.is_file()
 s['argv']+=['--resume-preparation','--preparation-runner',str(frozen)];s['phase']='host recovery prepared; real bodies retained, verifier pending';s['interruption_receipt']=str(saved/'observation.json.gz');STATE.write_text(json.dumps(s))
 q=subprocess.run([sys.executable,str(ROOT/'experiments/wk-busybox-open/test_queue_scoped.py')],capture_output=True,cwd=ROOT);pack(saved/'host-controls.json.gz',dict(rc=q.returncode,stdout=q.stdout.decode(),stderr=q.stderr.decode(),new_KVM_calls=0));assert q.returncode==0,q.stderr
 p=HERE/'analysis.md';p.write_text(p.read_text()+'''\n## Interrupted host, same-input preparation recovery\n\nThe scoped controller and its parent disappear after the500-preparation progress line,without a completed exit,guest audit or cache-close accounting. [Observed host state](host-interruption.csv) retains578 generated load objects and all814 real compiled bodies;these are not verifier verdicts. Cgroup OOM kills are cumulative28 with0 group kills,no per-PID event or earlier counter baseline;dmesg is denied,so the cause remains unknown. The main census and its publishers survive. Raw:`host-interruption-1/`.\n\nThe generic resume reader now permits missing optional cache accounting while retaining required compiler/image/input identity,all original IDs/edges,and every actual compiled object/unit.17 host controls pass,including refusal of changed inputs and a missing real callee unit. The same frozen compiler and host load-preparation function resume through P9;no body substitutes or verifier budgets change. [Cache accounting scope](cache-accounting-scope.csv) is the resumed controller only;lost prior operation counts are unavailable,not zero or inferred hits. This recovery is not a fresh compiler comparison or a new whole-image epoch.\n''')
 p=ROOT/'docs/lessons/workspace-group-oom.md';p.write_text(p.read_text()+'''\nThe [October17 bulk-scheduler host interruption/CSV](../../experiments/wk-whole-kernel/scheduler-bulk-bindings/analysis.md) loses the controller and parent after500 preparation reports,with578 retained load objects and all814 compiled bodies,but no final exit/cache-close snapshot. Cumulative OOM kills28/group kills0 and denied dmesg do not identify its cause. The generic checkpoint resume treats cache accounting as optional,while retaining exact input/ID/edge and real-body requirements;17 controls still refuse changed inputs or a missing callee unit. Report resumed-operation counts separately from the unavailable interrupted-attempt accounting. No pending body verdict is promoted,and the same frozen compiler/preparation inputs resume through P9 without copying canonical inputs.\n''')
 print(json.dumps(receipt),flush=True)
def run():
 s=json.loads(STATE.read_text());assert s['phase']=='host recovery prepared; real bodies retained, verifier pending'
 work=Path(s['build']);argv=[sys.executable,str(HERE/'run.py'),'--run']
 with(work/'recovery-service.log').open('ab')as log:p=subprocess.Popen(argv,cwd=ROOT,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
 pack(Path(s['raw'])/'host-interruption-1/recovery-service.json.gz',dict(pid=p.pid,argv=argv,start_new_session=True,started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),same_compiler=s['revision']))
 print(json.dumps(dict(pid=p.pid,argv=argv)),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--prepare',action='store_true');g.add_argument('--run',action='store_true');a=p.parse_args();prepare()if a.prepare else run()
