"""Run retained concurrent Bazel actions on the frozen guest and component."""
import argparse,gzip,json,shutil,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from experiments.perf.attribution.applications import SETUP,runtime_dependencies
from experiments.perf.realtime.run import execute
from tools.toolchain import HOME
p=argparse.ArgumentParser(description=__doc__)
for name in ('tree','out','package','userspace','bazel'):p.add_argument('--'+name,type=Path,required=True)
p.add_argument('--condition',choices=['ebpfos','overlay'],required=True);p.add_argument('--repetition',type=int,default=1);p.add_argument('--samples',type=int,default=1);p.add_argument('--scales',default='64');p.add_argument('--capacity',type=int,default=4096);p.add_argument('--prepare-only',action='store_true');a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
files={'usr/local/bin/actions':a.userspace/'actions','usr/local/bin/bazel':a.bazel,'usr/local/bin/image-link':HOME/'llvm-bpf/bin/image-link'}
for name in ('bash','find','sort','wc','cat','sha256sum','awk','sleep','uname','env','readlink','dirname','basename','which','hostname','tr'):
 source=Path(shutil.which(name)).resolve();files[('bin/'if name=='bash'else'usr/bin/')+name]=source
files.update(runtime_dependencies(files,()))
files.update({'switch/'+k:Path(v)for k,v in json.loads((a.package/'files.json').read_text()).items()})
command=['/usr/local/bin/actions',a.condition,'component'if a.condition=='ebpfos'else'-','-'if a.condition=='ebpfos'else'overlay','/usr/local/bin/bazel','/output/observations.jsonl','/output/results','/sys/fs/cgroup/agent-actions',str(a.repetition),str(a.samples),a.scales,str(a.capacity),'/output/runner.ready','/output/runner.release']
if a.condition=='ebpfos':command=['/usr/local/bin/image-link','--result','/output/publication.json','--jit-metadata','--cgroup','/sys/fs/cgroup/agent-actions','/switch/image.tsv','--']+command
import shlex
script=SETUP+"""
set -eu
bb=/bin/busybox
$bb mkdir -p /root /sys/fs/cgroup /sys/fs/bpf /output/results /tmp/bazel-cache
export TEST_TMPDIR=/tmp/bazel-cache
$bb mount -t cgroup2 none /sys/fs/cgroup
$bb mount -t bpf bpf /sys/fs/bpf
$bb mkdir -p /sys/fs/cgroup/agent-actions
$bb cat /proc/filesystems > /output/filesystem-support.txt
$bb touch /output/runner.release
$bb cat /proc/stat > /output/guest-stat-before.txt
set +e
echo CASE_REALTIME_START > /dev/console
COMMAND > /output/controller.stdout 2>/output/controller.stderr
status=$?
echo CASE_REALTIME_END > /dev/console
$bb cat /proc/stat > /output/guest-stat-after.txt
echo "$status" > /output/controller.rc
$bb dmesg > /output/dmesg
echo "$status" > /output/complete
exit "$status"
""".replace('COMMAND',shlex.join(command))
subprocess.run(['sh','-n'],input=script,text=True,check=True);(a.out/'launch.sh').write_text(script)
(a.out/'prepared.json').write_text(json.dumps(dict(condition=a.condition,package=str(a.package),userspace=str(a.userspace),bazel=str(a.bazel),guest_memory_mib=8192,host_cpus=[0,1,2,3],repetition=a.repetition,samples=a.samples,scales=a.scales,capacity=a.capacity,files={k:str(v)for k,v in files.items()}),indent=2)+'\n')
if not a.prepare_only:
 execute(a.tree,a.out,'native',dict(host_cpus=[0,1,2,3],threads=4,guest_memory_mib=8192),30,files,script,timeout_seconds=1200)
 f=a.out/'run/controller.rc.gz'
 raise SystemExit(int(gzip.decompress(f.read_bytes()))if f.exists()else 1)
