#!/usr/bin/env python3
"""Measure existing procfs permission code on ordinary mounts and credentials."""
import argparse
import gzip
import json
from pathlib import Path
import shlex
import subprocess
import sys
import tarfile
from cohort_run import prepare,guest,packed,ROOT


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['handoff','image','sdk','libbpf','scheduler-load','work','out']:
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--counts-only',action='store_true',help='repeat only counted guests using retained prepared inputs')
    a=p.parse_args();work,out=a.work.resolve(),a.out.resolve()
    if a.counts_only:inputs=work/'inputs'
    else:inputs,rows=prepare(a,['has_pid_permissions'],ROOT/'experiments/eval/safety/proc_permissions.c')
    packed(out/'proc-run.py.gz',Path(__file__).read_bytes())
    sdk=a.sdk.resolve();observer=ROOT/'experiments/eval/coverage/proc_decisions.bpf.c'
    argv=['clang-18','-target','bpf','-mcpu=v3','-O2','-g','-DRT_ENTRY_CAPACITY=1','-DRT_INDEPENDENT_OBJECTS','-I'+str(sdk/'include/uapi'),'-I'+str(sdk/'tools/include'),'-I'+str(sdk/'tools/lib'),'-I/usr/include/x86_64-linux-gnu','-c',str(observer),'-o',str(inputs/'hits.o')]
    argv+=['-MD','-MF',str(work/'decisions.d')]
    r=subprocess.run(argv,capture_output=True);packed(out/'decisions-build.log.gz',json.dumps(dict(argv=argv,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr);r.check_returncode()
    dependencies={Path(s).resolve()for s in shlex.split((work/'decisions.d').read_text().replace('\\\n',' ').split(':',1)[1])}
    with tarfile.open(out/'counter-source.tar.gz','w:gz')as archive:
        for path in sorted(dependencies):archive.add(path,arcname=str(path).lstrip('/'),recursive=False)
    packed(out/'proc-decisions.bpf.c.gz',observer.read_bytes())
    packed(out/('counter-repeat-method.json.gz'if a.counts_only else'method.json.gz'),json.dumps(dict(argv=sys.argv,functions=['has_pid_permissions'],versions='two copies of unchanged Linux body',cases=16,attempts_per_case=8192,hidepid=[0,1,2,4],caller_uids=[0,5000,5001],target_uid=5000,target_dumpable=[0,1],group_override=4242,fixed_rounds=1,observation='count named reader entries and actual 8-bit boolean returns by scalar level, classify upper register bits; no pointer fields read'),indent=2).encode())
    files={p.name:p for p in inputs.iterdir()if p.is_file()and p.name not in ['field_authority.o','field_authority_load.o']}
    plans=[(Path('ordinary/repeat-00'),['native-plain','compiled-plain']),
           (Path('ordinary/repeat-01'),['compiled-plain','native-plain']),
           (Path('coverage'),['native-counted','compiled-counted'])]
    if a.counts_only:plans=plans[-1:]
    for group,arms in plans:
        for arm in arms:
            mode,observation=arm.split('-')
            launch='/bin/busybox --install -s /bin\nmkdir -p /tmp\nRT_CPU_HOTPLUG=1 EV_RECOVERY_EXTRA=1 EV_ONE_WORKLOAD_ROUND=1 EV_JOB_COUNTS=1 /bin/busybox taskset -c 0 /controller /functions.json /manager.o /observer.o '+mode+' '+observation+' > /output/controller.log 2>&1\necho $? > /output/controller.rc\n'
            packed(out/group/(arm+'-launch.sh.gz'),launch.encode())
            guest(work/'runs'/group/arm,out/group,a.image.resolve(),files,launch,arm)
            base=out/group/arm;rc=int(gzip.decompress((base/'controller.rc.gz').read_bytes()))
            if rc:raise RuntimeError('Controller rc='+str(rc)+'; retain '+str(base))
            s=json.loads(gzip.decompress((base/'summary.json.gz').read_bytes()))
            print(json.dumps(dict(group=str(group),arm=arm,controller_rc=rc,**s)),flush=True)
            if s['errors']:raise RuntimeError('Retain failed guest: '+str(base))


if __name__=='__main__':main()
