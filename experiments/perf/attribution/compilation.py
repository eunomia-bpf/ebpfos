"""Installed-toolchain libbpf compilation inside the unchanged KVM images."""
import argparse
import csv
import gzip
import json
from importlib import import_module
import os
from pathlib import Path
import resource
import subprocess
import sys
import time

DISK_SETUP='''bb=/bin/busybox
$bb mkdir -p /data /guestroot /tmp/compile-upper /tmp/compile-work
$bb mount -t ext4 -o ro /dev/vda /data
$bb mount -t overlay overlay -o lowerdir=/data,upperdir=/tmp/compile-upper,workdir=/tmp/compile-work /guestroot
$bb mount --bind /proc /guestroot/proc
$bb mount --bind /dev /guestroot/dev
$bb mkdir -p /guestroot/src/kernel-tools/scripts
$bb cp /bpf_doc.py /guestroot/src/kernel-tools/scripts/bpf_doc.py
'''


def guest_build():
    command=['/bin/busybox','chroot','/guestroot','/usr/bin/make','--output-sync=target','-j4',
             '-C','/src/kernel-tools/tools/lib/bpf','OUTPUT=/build/','/build/libbpf.so']
    started=time.monotonic_ns()
    with Path('/output/build.log').open('a') as log:
        result=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT,
            env=dict(PATH='/usr/bin:/usr/sbin:/bin:/sbin',LC_ALL='C',HOME='/tmp'))
    elapsed=time.monotonic_ns()-started
    library=Path('/guestroot/build/libbpf.so')
    check=None
    if result.returncode==0:
        check=subprocess.run(['/bin/busybox','chroot','/guestroot','/usr/bin/readelf','-h','/build/libbpf.so'],
                             capture_output=True,text=True)
        Path('/output/build-elf.txt').write_text(check.stdout+check.stderr)
    usage=resource.getrusage(resource.RUSAGE_CHILDREN)
    metrics=dict(command=command,returncode=result.returncode,wall_ns=elapsed,
        child_user_seconds=usage.ru_utime,child_system_seconds=usage.ru_stime,
        maximum_child_rss_kib=usage.ru_maxrss,library_bytes=library.stat().st_size if library.exists() else None,
        elf_returncode=check.returncode if check else None)
    Path('/output/build-metrics.json').write_text(json.dumps(metrics,indent=2)+'\n')
    Path('/output/build.done').write_text(str(result.returncode)+'\n')
    return result.returncode


def stage_files():
    root=Path(__file__).resolve().parents[3]
    return {'compile-workload.py':Path(__file__).resolve(),'bpf_doc.py':root/'kernel/scripts/bpf_doc.py'}


def disk_args(disk):
    return ['-drive','if=virtio,format=raw,readonly=on,cache=none,file='+str(disk.resolve())]


def one(tree,disk,out,image,package=None,witness=False,witness_function='filemap_get_entry'):
    root=Path(__file__).resolve().parents[3];sys.path.insert(0,str(root))
    from experiments.perf.attribution.applications import SETUP
    from experiments.perf.realtime.run import execute,read
    files=stage_files()
    body='''echo CASE_REALTIME_START > /dev/console
set +e
/usr/bin/python3.12 /compile-workload.py --guest
status=$?
set -e
echo "$status" > /output/build.rc
echo CASE_REALTIME_END > /dev/console
echo done > /output/done
'''
    script=SETUP+DISK_SETUP+body
    case=import_module('experiments.usecases.uc1-specialized.application_cases')
    if package:
        out.mkdir(parents=True,exist_ok=True)
        files['usr/local/bin/image-link']=case.current_loader(out)
        files.update({'version/'+name:Path(source) for name,source in json.loads((package/'files.json').read_text()).items()})
        begin=end=''
        if witness:
            begin=case.JIT_BEGIN.replace('@WITNESS_FUNCTION@',witness_function).replace(
                '/output/database.txt','/output/publication.stdout').replace('0 database','0 compiler')
            end=case.JIT_END
        child=out/'build-child.sh'
        child.write_text('set -e\necho 0 > /sys/fs/cgroup/build/cgroup.procs\n'+begin+body+end)
        files[child.name]=child
        script=SETUP+DISK_SETUP+'''/bin/busybox mkdir -p /sys/fs/cgroup
/bin/busybox mount -t cgroup2 none /sys/fs/cgroup
/bin/busybox mkdir -p /sys/fs/cgroup/build
/usr/local/bin/image-link --result /output/publication.json --jit-metadata --cgroup /sys/fs/cgroup/build /version/image.tsv -- /bin/busybox sh /build-child.sh > /output/publication.stdout 2> /output/publication.stderr
'''
    def boot(extra=(),callback=None):
        execute(tree,out,image,dict(host_cpus=[0,1,2,3],threads=4,guest_memory_mib=2048,
            extra_qemu_args=disk_args(disk)+list(extra)),30,files,script,timeout_seconds=1200,
            serial_observer=callback)
    if witness:case.observed_jit_boot(tree,image,out,boot,None)
    else:boot()
    text=read(out/'run','build-metrics.json')
    result=json.loads(text) if text else dict(returncode=None,reason='build metrics missing')
    result['host']=json.loads((out/'contention.json').read_text())
    result['image']=image
    if package:
        result['publication']=json.loads(read(out/'run','publication.json'))
    (out/'metrics.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--guest',action='store_true')
    parser.add_argument('--tree',type=Path,default=Path('/workspaces/store/trees/edit-loop-native'))
    parser.add_argument('--disk',type=Path)
    parser.add_argument('--out',type=Path)
    parser.add_argument('--image',choices=('native','aot'),default='native')
    parser.add_argument('--pairs',type=int,default=10)
    parser.add_argument('--one',action='store_true')
    parser.add_argument('--package',type=Path)
    parser.add_argument('--jit-witness',action='store_true')
    parser.add_argument('--witness-function',default='filemap_get_entry')
    parser.add_argument('--dry-run',action='store_true')
    args=parser.parse_args()
    if args.guest:raise SystemExit(guest_build())
    if args.dry_run:
        print(json.dumps(dict(source='tracked libbpf userland C',disk=str(args.disk),
            arms=1 if args.one else args.pairs*2,package=str(args.package),witness=args.jit_witness,
            image_build=False,host_compile=False,guest_make_jobs=4,guest_memory_mib=2048,cpus=4)));return
    args.out.mkdir(parents=True,exist_ok=True)
    rows=[]
    cycles=[(0,[args.image])] if args.one else [(n,['native','aot'] if n%2==0 else ['aot','native']) for n in range(args.pairs)]
    for cycle,images in cycles:
        for image in images:
            out=args.out/f'cycle-{cycle:02d}'/image
            metrics=one(args.tree,args.disk,out,image,args.package,args.jit_witness,args.witness_function)
            rows.append(dict(cycle=cycle,image=image,returncode=metrics.get('returncode'),
                wall_ns=metrics.get('wall_ns'),library_bytes=metrics.get('library_bytes'),
                elf_returncode=metrics.get('elf_returncode'),raw=str(out)))
            with (args.out/'results.csv').open('w') as stream:
                writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
            if metrics.get('returncode')!=0 or metrics.get('elf_returncode')!=0:
                raise RuntimeError('guest compilation failed; raw retained: '+str(out))


if __name__=='__main__':main()
