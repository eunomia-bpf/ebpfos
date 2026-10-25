"""Run unchanged selected file bodies through the common measurement service."""
from pathlib import Path
import gzip,hashlib,json,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/task-file-success-costs-current.json'
state=json.loads(STATE.read_text());build=Path(state['build']);raw=Path(state['raw'])
assert state['phase'] in ['derived intake; no KVM claim','four KVM arms pending']
argv=['clang-18','-static','-O2','-Wall','-Wextra',str(HERE/'workload.c'),'-o',str(build/'workload')]
begin=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW);p=subprocess.run(argv,capture_output=True)
(raw/'workload-build.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=p.returncode,elapsed_ns=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)-begin)).encode()+b'\n'+p.stdout+p.stderr,mtime=0));p.check_returncode()
names=[r['function']for r in json.loads((build/'catalog.json').read_text())]
plan=dict(scope='task',resident_reuse=True,native_peer=True,functions=names,clock='CLOCK_MONOTONIC_RAW',rounds=4,samples=4,warmups=1,workloads=[dict(name=n,argv=['/workload',n,'@OUTPUT@'])for n in ['records','fsync']])
(build/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');(HERE/'plan.json').write_bytes((build/'plan.json').read_bytes())
image=ROOT/'results/rt-file-growth-20261018-01/execution-image/bzImage'
assert hashlib.sha256(image.read_bytes()).hexdigest()=='3d95e1249585bbca18e57c969cce8fa9687302404af4ab69c64b2ad4f2d15f2b'
session=dict(image=str(image),files={p.name:str(p)for p in build.iterdir()if p.is_file()},controller='function-link',manager='task-manager.o',catalog='catalog.json',measurement='plan.json',count_environment=dict(RT_LINK_COUNT_PLAN='/sample-plan.json',RT_LINK_COUNT_OBJECT='/observer.o'),memory_mib=2048,timeout_seconds=600)
(HERE/'session.json').write_text(json.dumps(session,indent=2)+'\n')
state.update(phase='four KVM arms pending',image=str(image));STATE.write_text(json.dumps(state))
sys.path.insert(0,str(ROOT));from runtime.measure.measure import run_plan
run_plan(session,HERE,build,raw/'task-manager')
state['phase']='four KVM arms complete; extraction pending';STATE.write_text(json.dumps(state))
