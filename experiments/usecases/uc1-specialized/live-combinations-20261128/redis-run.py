"""Stage the kept Redis package for a live switch or two simultaneous scopes."""
import argparse,importlib.util,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT));HERE=Path(__file__).resolve().parent
from experiments.perf.attribution.applications import runtime_dependencies
from experiments.perf.realtime.run import execute
from tools.toolchain import HOME
p=argparse.ArgumentParser();p.add_argument('--tree',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--mode',choices=['midrun','dual'],required=True);p.add_argument('--prepare-only',action='store_true');p.add_argument('--package',type=Path);p.add_argument('--takeover',action='store_true');a=p.parse_args();a.preflight=False;a.package=a.package or a.tree/'raw/redis-tcp-receive-r28-r3-20261127/package'
source=ROOT/'experiments/usecases/uc1-specialized/redis-tcp-20261127/receive-path/run.py';spec=importlib.util.spec_from_file_location('redis_cohort',source);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
files,script=module.prepare(a,'control',a.out);script=script.replace('/usr/bin/python3.12 /guest-get.py control cohort','/usr/bin/python3.12 /redis-live.py '+a.mode)
files.update({'redis-live.py':HERE/'redis-guest.py','observer.py':HERE/'observer.py','redis_bpf.py':source.parent/'guest-get.py','redis-observer-layout.json':HERE/'redis-observer-layout.json'})
if a.takeover:
 files['redis_live_base.py']=HERE/'redis-guest.py'
 files['redis-live.py']=ROOT/'experiments/usecases/uc1-specialized/redis-tcp-20261127/live-takeover/guest.py'
files.update({'switch/'+name:Path(path)for name,path in json.loads((a.package/'files.json').read_text()).items()})
loader=HOME/'llvm-bpf/bin/image-link';files['usr/local/bin/image-link']=loader;files.update(runtime_dependencies({'usr/local/bin/image-link':loader},()))
if a.mode=='dual':
 extra="""
$bb mkdir -p /sys/fs/cgroup/redis-stock /tmp/redis-stock
$bb sh -c 'echo 0 > /sys/fs/cgroup/redis-stock/cgroup.procs; exec redis-server --bind 127.0.0.1 --port 6380 --save "" --appendonly no --daemonize yes --pidfile /tmp/redis-stock/server.pid --dir /tmp/redis-stock --io-threads 4 --io-threads-do-reads yes'
redis-cli -p 6380 ping > /output/redis-stock.ready
$bb cat /sys/fs/cgroup/redis-stock/cgroup.procs > /output/redis-stock-pids
redis-benchmark -h 127.0.0.1 -p 6380 --threads 4 --seed 42 -t set,get -n 100000 -c 32 -r 100000 -d 256 --csv > /output/redis-stock-warm.csv 2>/output/redis-stock-warm.stderr
/usr/bin/python3.12 /redis-live.py seed-second > /output/seed-stock.stdout 2>/output/seed-stock.stderr
"""
 script=script.replace('set +e\n',extra+'set +e\n',1)
subprocess.run(['sh','-n'],input=script,text=True,check=True);(a.out/'launch.sh').write_text(script)
(a.out/'live-prepared.json').write_text(json.dumps(dict(mode=a.mode,package=str(a.package),component_build=False,client_build=False,host_cpus=[0,1,2,3],guest_memory_mib=2048,files={k:str(v)for k,v in files.items()}),indent=2)+'\n')
if not a.prepare_only:execute(a.tree,a.out,'native',dict(host_cpus=[0,1,2,3],threads=4,guest_memory_mib=2048),91,files,script,timeout_seconds=600)
