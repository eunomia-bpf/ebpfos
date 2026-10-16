#!/usr/bin/env python3
"""Exercise existing filesystem entries with parallel inode and file lifetimes."""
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
    for name in ['handoff','image','sdk','libbpf','retained-run','work','out']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();work,out=a.work.resolve(),a.out.resolve();work.mkdir(parents=True);out.mkdir(parents=True,exist_ok=True)
    a.scheduler_load=work/'retained-scheduler-load'
    with tarfile.open(a.retained_run/'executed-tools.tar.gz','r|gz')as t:
        for m in t:
            if m.isfile()and m.name=='inputs/scheduler-load':a.scheduler_load.write_bytes(t.extractfile(m).read());break
    assert a.scheduler_load.exists()
    inputs,functions=prepare(a,['get_next_ino','vfs_statx_path','count_mounts','deactivate_super'],ROOT/'experiments/eval/coverage/inode_lifetime.c')
    observer=work/'source/experiments/eval/coverage/inode_hits.bpf.c';observer.write_bytes((ROOT/'experiments/eval/coverage/inode_hits.bpf.c').read_bytes())
    sdk=a.sdk.resolve();argv=['clang-18','-target','bpf','-mcpu=v3','-O2','-g','-DRT_ENTRY_CAPACITY=4','-DRT_INDEPENDENT_OBJECTS','-I'+str(sdk/'include/uapi'),'-I'+str(sdk/'tools/include'),'-I'+str(sdk/'tools/lib'),'-I/usr/include/x86_64-linux-gnu','-c',str(observer),'-MD','-MF',str(work/'inode-counter.d'),'-o',str(inputs/'hits.o')]
    r=subprocess.run(argv,capture_output=True);packed(out/'counter-build.log.gz',json.dumps(dict(argv=argv,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr);r.check_returncode()
    dependencies={Path(s).resolve()for s in shlex.split((work/'inode-counter.d').read_text().replace('\\\n',' ').split(':',1)[1])}
    with tarfile.open(out/'counter-source.tar.gz','w:gz')as t:
        for path in sorted(dependencies|{Path(__file__).resolve()}):t.add(path,arcname=str(path).lstrip('/'),recursive=False)
    packed(out/'method.json.gz',json.dumps(dict(argv=sys.argv,functions=[r['function']for r in functions],source_policy_change=False,cases=['ramfs-1','ramfs-4','tmpfs-1','tmpfs-4'],files_per_worker=2048,cpu_affinity='worker number 0..3',live_uniqueness='all newly created inodes remain named or held open until parent comparison',counter='named case parent and workers; actual CPU; no source arguments read',fixed_rounds=1),indent=2).encode())
    files={p.name:p for p in inputs.iterdir()if p.is_file()and p.name not in ['field_authority.o','field_authority_load.o']}
    plans=[(Path('ordinary/repeat-00'),['native-plain','compiled-plain']),(Path('ordinary/repeat-01'),['compiled-plain','native-plain']),(Path('coverage'),['native-counted','compiled-counted'])]
    for group,arms in plans:
        for arm in arms:
            mode,observation=arm.split('-')
            launch='/bin/busybox --install -s /bin\nmkdir -p /tmp\nRT_CPU_HOTPLUG=1 EV_RECOVERY_EXTRA=1 EV_ONE_WORKLOAD_ROUND=1 EV_JOB_COUNTS=1 /bin/busybox taskset -c 0 /controller /functions.json /manager.o /observer.o '+mode+' '+observation+' > /output/controller.log 2>&1\necho $? > /output/controller.rc\n'
            packed(out/group/(arm+'-launch.sh.gz'),launch.encode());guest(work/'runs'/group/arm,out/group,a.image.resolve(),files,launch,arm)
            base=out/group/arm;rc=int(gzip.decompress((base/'controller.rc.gz').read_bytes()));summary=json.loads(gzip.decompress((base/'summary.json.gz').read_bytes()))
            print(json.dumps(dict(group=str(group),arm=arm,controller_rc=rc,**summary)),flush=True)
            if rc or summary['errors']:raise RuntimeError('Retain failed guest: '+str(base))


if __name__=='__main__':main()
