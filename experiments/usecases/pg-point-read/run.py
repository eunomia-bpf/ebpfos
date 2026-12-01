"""PostgreSQL wakeup diagnostic and same-boot placement comparison."""
import argparse,csv,gzip,importlib.util,json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2];sys.path.insert(0,str(ROOT))
spec=importlib.util.spec_from_file_location('point_read',HERE.parent/'uc1-specialized/postgres-point-read-20261201/point_read.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
from runtime.measure.native_trace import capture_start,capture_end

def prepare(a):
    files,script=base.prepare(1 if a.trace else 30)
    if a.trace:
        events=('sched/sched_waking','sched/sched_wakeup','ipi/ipi_send_cpu')
        script=script.replace('echo CASE_REALTIME_START',capture_start(events,buffer_kb=8192)+'echo CASE_REALTIME_START',1)
        script=script.replace('echo CASE_REALTIME_END > /dev/console','echo CASE_REALTIME_END > /dev/console\n'+capture_end('wakeup'),1)
    subprocess.run(['sh','-n'],input=script,text=True,check=True)
    for path in files.values():path.stat()
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/'launch-prepared.sh').write_text(script)
    return files,script

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tree',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--trace',action='store_true');p.add_argument('--prepare-only',action='store_true')
    p.add_argument('--package',type=Path)
    a=p.parse_args();files,script=prepare(a)
    if a.prepare_only:
        print(json.dumps(dict(guest=False,files=len(files),shell_rc=0,trace=a.trace)));return
    if not a.trace:raise ValueError('cohort preparation follows trace selection')
    base.execute(a.tree,a.out,'native',dict(host_cpus=[0,1,2,3],threads=4,guest_memory_mib=2048),1,files,script,sampled=False,timeout_seconds=240)
    print(json.dumps(base.report(a.out)),flush=True)

if __name__=='__main__':main()
