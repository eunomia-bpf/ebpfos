"""Run the requested per-operation and same-process workspace view oracles."""
import argparse,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT));HERE=Path(__file__).resolve().parent
from experiments.perf.attribution.applications import SETUP,python_runtime_files,runtime_dependencies
from experiments.perf.realtime.run import execute
from tools.toolchain import HOME
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tree',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--package',type=Path,required=True);p.add_argument('--prepare-only',action='store_true');p.add_argument('--mode',choices=['threads','process'],default='threads');a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
files=python_runtime_files();files['guest-aw.py']=HERE/'guest.py';loader=HOME/'llvm-bpf/bin/image-link';files['usr/local/bin/image-link']=loader;files.update(runtime_dependencies({'usr/local/bin/image-link':loader},()))
files.update({'switch/'+k:Path(v)for k,v in json.loads((a.package/'files.json').read_text()).items()})
script=SETUP+"""
set -eu
bb=/bin/busybox
$bb mkdir -p /sys/fs/cgroup /sys/fs/bpf
$bb mount -t cgroup2 none /sys/fs/cgroup
$bb mount -t bpf bpf /sys/fs/bpf
$bb mkdir -p /sys/fs/cgroup/agents/view /sys/fs/cgroup/agents/stock
echo threaded > /sys/fs/cgroup/agents/view/cgroup.type
echo threaded > /sys/fs/cgroup/agents/stock/cgroup.type
$bb cat /proc/filesystems > /output/filesystem-support.txt
set +e
/usr/local/bin/image-link --result /output/publication.json --jit-metadata --cgroup /sys/fs/cgroup/agents/view /switch/image.tsv -- /usr/bin/python3.12 /guest-aw.py > /output/controller.stdout 2>/output/controller.stderr
status=$?
echo "$status" > /output/controller.rc
$bb dmesg > /output/dmesg
echo "$status" > /output/complete
exit "$status"
"""
script=script.replace('/usr/bin/python3.12 /guest-aw.py >','/usr/bin/python3.12 /guest-aw.py '+a.mode+' >')
subprocess.run(['sh','-n'],input=script,text=True,check=True);(a.out/'launch.sh').write_text(script);(a.out/'prepared.json').write_text(json.dumps(dict(package=str(a.package),files={k:str(v)for k,v in files.items()},purpose=a.mode+' view and epoch oracles; no performance verdict',host_cpus=[0,1,2,3],guest_memory_mib=2048),indent=2)+'\n')
if not a.prepare_only:execute(a.tree,a.out,'native',dict(host_cpus=[0,1,2,3],threads=4,guest_memory_mib=2048),30,files,script,timeout_seconds=600)
