"""Diagnostic guest job: per-task CPU, kprobe counts and a tracefs window for one HAProxy arm (control or candidate) under wrk -c128, no neighbour.
Not a measurement cohort. Reuses the nginx harness prepare() and the shared guest executor."""
import argparse,json,re,subprocess,sys,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT))
from tools.eval.workloads import nginx as N
from tools.eval.workloads.realtime import execute
HERE=Path(__file__).resolve().parent

class Args(argparse.Namespace):
    """Harness options this diagnostic does not use read as off."""
    def __getattr__(self,name):
        if name.startswith('_'):raise AttributeError(name)
        return False

def build(a,out):
    files,script=N.prepare(a,a.arm,out)
    files['perf_guest.py']=HERE/'perf_guest.py'
    script,count=re.subn(r'/usr/bin/python3\.12 /guest-run\.py \S+ \S+ haproxy[^>]*?(?= >)','/usr/bin/python3.12 /perf_guest.py '+a.arm,script)
    if count!=1:raise SystemExit('controller command not found')
    return files,script

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tree',type=Path,required=True);p.add_argument('--package',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--arm',choices=['control','candidate'],required=True);p.add_argument('--prepare-only',action='store_true')
    a=p.parse_args(namespace=Args())
    a.server='haproxy';a.sweep=False;a.connections=128;a.peer=False;a.request_classes=False;a.memcached_mix=None;a.preflight=False;a.cohort=False;a.seconds=30
    a.out.mkdir(parents=True,exist_ok=True)
    files,script=build(a,a.out)
    subprocess.run(['bash','-n'],input=script,text=True,check=True)
    (a.out/'diag-launch.sh').write_text(script)
    if a.prepare_only:
        print(json.dumps(dict(status='prepared',out=str(a.out))));return
    try:
        execute(a.tree,a.out,'native',dict(host_cpus=[0,1,2,3],threads=4,guest_memory_mib=2048,reserve_mib=10*1024),30,files,script,timeout_seconds=900)
    except Exception:
        (a.out/'execution-error.txt').write_text(traceback.format_exc());print('guest run incomplete',flush=True)
        raise SystemExit(2)

if __name__=='__main__':main()
