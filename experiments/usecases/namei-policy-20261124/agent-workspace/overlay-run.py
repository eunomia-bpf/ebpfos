"""Execute the retained trace with the existing component publisher and guest."""
import argparse,gzip,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT))
from experiments.perf.attribution.applications import SETUP,runtime_dependencies
from experiments.perf.realtime.run import execute
from tools.toolchain import HOME
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tree',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--userspace',type=Path,required=True);p.add_argument('--mode',choices=['matrix','rq2'],default='matrix');p.add_argument('--prepare-only',action='store_true');a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
files={'usr/local/bin/workspace-trace':a.userspace/'trace','agentfs_lifecycle_trace.txt':a.userspace/'agentfs_lifecycle_trace.txt'};files.update(runtime_dependencies(files,()))

script=SETUP+"""
set -eu
bb=/bin/busybox
$bb mkdir -p /sys/fs/cgroup /sys/fs/bpf
$bb mount -t cgroup2 none /sys/fs/cgroup
$bb mount -t bpf bpf /sys/fs/bpf
$bb mkdir -p /sys/fs/cgroup/agent-view /sys/fs/cgroup/agent-stock
$bb cat /proc/filesystems > /output/filesystem-support.txt
set +e
echo CASE_REALTIME_START > /dev/console
/usr/local/bin/workspace-trace --MODE overlay /output/observations.jsonl /sys/fs/cgroup/agent-view /agentfs_lifecycle_trace.txt > /output/controller.stdout 2>/output/controller.stderr
status=$?
echo CASE_REALTIME_END > /dev/console
echo "$status" > /output/controller.rc
$bb dmesg > /output/dmesg
echo "$status" > /output/complete
exit "$status"
""";script=script.replace('--MODE','--'+a.mode)
subprocess.run(['sh','-n'],input=script,text=True,check=True);(a.out/'launch.sh').write_text(script)
(a.out/'prepared.json').write_text(json.dumps(dict(userspace=str(a.userspace),mode=a.mode,condition='namespace-overlay',legacy_metric_prefix='namei_ext',actual_publisher='none; unmodified Native kernel namespace/overlay mounts',guest_memory_mib=2048,host_cpus=[0,1,2,3],files={k:str(v)for k,v in files.items()}),indent=2)+'\n')
if not a.prepare_only:
 execute(a.tree,a.out,'native',dict(host_cpus=[0,1,2,3],threads=4,guest_memory_mib=2048),30,files,script,timeout_seconds=600)
 f=a.out/'run/controller.rc.gz'
 if f.exists():raise SystemExit(int(gzip.decompress(f.read_bytes())))
 raise SystemExit(1)
