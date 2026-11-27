"""Installed-toolchain compilation and npm tests in the unchanged KVM images."""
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
$bb cp -r /kernel-tools/. /guestroot/src/kernel-tools/
'''


def guest_build(workload='libbpf',force=False,lease=None,lease_id=1):
    prefix=['/bin/busybox','chroot','/guestroot']
    library=Path('/guestroot/build/libbpf.so')
    commands=[['/usr/bin/make','--output-sync=target','-j4',
             '-C','/src/kernel-tools/tools/lib/bpf','OUTPUT=/build/','/build/libbpf.so']]
    if workload=='linux':
        Path('/guestroot/build/linux').mkdir(parents=True,exist_ok=True)
        library=Path('/guestroot/build/linux/libapi.a')
        commands=[['/usr/bin/make','--output-sync=target','-j4','-C',
            '/src/kernel-tools/tools/lib/api','OUTPUT=/build/linux/','/build/linux/libapi.a']]
    elif workload=='linux-kernel':
        # Case 2 full kernel build (coordinator 2026-11-27): the official linux-7.1.8 release on the
        # workload disk at /workspaces/store/linux-build-workload-20261127, tinyconfig then vmlinux
        # with make -j4; fixed build identity so both arms build the same bytes.
        Path('/guestroot/build/linux-kernel').mkdir(parents=True,exist_ok=True)
        library=Path('/guestroot/build/linux-kernel/vmlinux')
        kbuild=['O=/build/linux-kernel','KBUILD_BUILD_HOST=guest','KBUILD_BUILD_USER=build',
                'KBUILD_BUILD_TIMESTAMP=2026-11-27']
        commands=[['/usr/bin/make','-C','/src/linux-7.1.8']+kbuild+['tinyconfig'],
                  ['/usr/bin/make','-C','/src/linux-7.1.8','-j4']+kbuild+['vmlinux']]
    elif workload=='llvm':
        library=Path('/guestroot/build/llvm/lib/libLLVMCore.a')
        commands=[['/usr/bin/cmake','-S','/src/llvm/llvm','-B','/build/llvm','-G','Ninja',
            '-DCMAKE_BUILD_TYPE=Release','-DLLVM_INCLUDE_TESTS=OFF','-DLLVM_INCLUDE_EXAMPLES=OFF',
            '-DLLVM_INCLUDE_BENCHMARKS=OFF','-DLLVM_INCLUDE_DOCS=OFF'],
            ['/usr/bin/cmake','--build','/build/llvm','--target','LLVMCore','--parallel','4']]
    elif workload=='npm':
        library=None
        commands=[['/usr/bin/node','/src/npm/bin/npm-cli.js','--prefix','/src/npm','--ignore-scripts','test','--',
                   '--no-coverage','--jobs=4']]
    if force:
        commands=[command[:1]+['--always-make']+command[1:]if command[0]=='/usr/bin/make'else command for command in commands]
    lease_result=None
    if lease:
        # The request lease is set on this process, the task whose calls carry
        # the policy: PR_SET_APPLICATION_REQUEST (82), arg2 deadline in ns,
        # arg3 the application's own identity, arg4/arg5 zero.
        #
        # The verdict is recorded, not enforced: before the version that
        # handles command 82 is published the kernel answers -EINVAL, which is
        # the control arm's correct answer, not a failure of the build.
        import ctypes
        libc=ctypes.CDLL('libc.so.6',use_errno=True)
        deadline=time.monotonic_ns()+int(lease)*1_000_000
        ctypes.set_errno(0)
        status=libc.prctl(82,ctypes.c_ulong(deadline),ctypes.c_ulong(lease_id),0,0)
        lease_result=dict(returncode=status,errno=ctypes.get_errno() if status else 0,
            accepted=status==0,deadline_ns=deadline,lease_id=lease_id)
    commands=[prefix+command for command in commands]
    started=time.monotonic_ns()
    with Path('/output/build.log').open('a') as log:
        for command in commands:
            log.write(json.dumps(dict(command=command))+'\n');log.flush()
            result=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT,
                env=dict(PATH='/usr/bin:/usr/sbin:/bin:/sbin',LC_ALL='C',HOME='/tmp'),
                preexec_fn=fork_leaser(lease))
            if result.returncode:break
    elapsed=time.monotonic_ns()-started
    check=None
    if result.returncode==0 and library is not None:
        check=subprocess.run(prefix+['/usr/bin/readelf','-h','/'+str(library.relative_to('/guestroot'))],
                             capture_output=True,text=True)
        Path('/output/build-elf.txt').write_text(check.stdout+check.stderr)
    usage=resource.getrusage(resource.RUSAGE_CHILDREN)
    metrics=dict(command=commands[0] if len(commands)==1 else commands,workload=workload,
        lease_ms=lease,lease_result=lease_result,
        returncode=result.returncode,wall_ns=elapsed,
        child_user_seconds=usage.ru_utime,child_system_seconds=usage.ru_stime,
        maximum_child_rss_kib=usage.ru_maxrss,library_bytes=library.stat().st_size if library and library.exists() else None,
        elf_returncode=check.returncode if check else None,
        validation_returncode=check.returncode if check else result.returncode if workload=='npm' else None)
    Path('/output/build-metrics.json').write_text(json.dumps(metrics,indent=2)+'\n')
    status=result.returncode
    if workload=='npm' and result.returncode==1:
        # The suite's own result stays in validation_returncode. A completed run whose only
        # nonzero status is failing tests (test/lib/commands/pack.js in every arm of job 2048)
        # returns 0 here, so the build-disk hold under `set -eu` goes on to its before-withdraw
        # integrity phase instead of ending at the workload's status (coordinator 2026-11-27).
        import re
        text=re.sub(r'\x1b\[[0-9;]*[A-Za-z]|\u200b','',Path('/output/build.log').read_text(errors='replace'))
        if re.search(r'Suites:.*\b(\d+) of \1 completed',text):
            status=0
    # build.done carries the same status: the hold requires both it and build-controller.rc to be 0
    # (job 2056 fixed only the controller status, so the hold still stopped).
    Path('/output/build.done').write_text(str(status)+'\n')
    return status



def fork_leaser(lease):
    """Give each child its own request deadline, one minute earlier than its
    parent's.

    A machine-wide lease would make every process carry the same deadline, so
    a policy that orders requests by deadline would see a tie and could not
    change anything. Moving the deadline earlier as the build descends is the
    natural statement of a make tree: a sub-make is working on the same
    request and has less of it left. With it, requests in flight at the same
    instant carry different deadlines and an ordering policy has something to
    order.
    """
    if not lease:
        return None

    def apply():
        import ctypes
        try:
            libc=ctypes.CDLL('libc.so.6',use_errno=True)
            now=time.monotonic_ns()
            deadline=now+int(lease)*1_000_000-60*1_000_000_000
            libc.prctl(82,ctypes.c_ulong(max(deadline,0)),ctypes.c_ulong(1),0,0)
        except Exception:
            pass
    return apply

def stage_files():
    root=Path(__file__).resolve().parents[3]
    files={'compile-workload.py':Path(__file__).resolve(),'bpf_doc.py':root/'kernel/scripts/bpf_doc.py'}
    # Linux tools/lib/api shares userland C sources with tools/lib. Put the
    # tracked files in the writable overlay; the mounted data disk stays as is.
    files.update({'kernel-tools/'+str(path.relative_to(root/'kernel')):path
                  for path in (root/'kernel/tools/lib').glob('*.c')})
    return files


def disk_args(disk):
    return ['-drive','if=virtio,format=raw,readonly=on,cache=none,file='+str(disk.resolve())]


def one(tree,disk,out,image,package=None,witness=False,witness_function='filemap_get_entry',workload='libbpf',perf=None,perf_library_path=None,perf_mode='cycles',prebuilt_modules=(),boot_image=None,describe_system=False):
    root=Path(__file__).resolve().parents[3];sys.path.insert(0,str(root))
    from experiments.perf.attribution.applications import SETUP,system_description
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
    body=body.replace('/compile-workload.py --guest','/compile-workload.py --guest --workload '+workload)
    script=SETUP+DISK_SETUP+body
    setup=''
    if prebuilt_modules:
        for index,module in enumerate(prebuilt_modules):
            name=f'prebuilt-module-{index}.ko';files[name]=module
            setup+=f'/bin/busybox insmod /{name} > /output/{name}.stdout 2> /output/{name}.stderr\n'
    if prebuilt_modules or describe_system:setup+=system_description()
    script=SETUP+setup+DISK_SETUP+body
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
        script=SETUP+setup+DISK_SETUP+'''/bin/busybox mkdir -p /sys/fs/cgroup
/bin/busybox mount -t cgroup2 none /sys/fs/cgroup
/bin/busybox mkdir -p /sys/fs/cgroup/build
/usr/local/bin/image-link --result /output/publication.json --jit-metadata --cgroup /sys/fs/cgroup/build /version/image.tsv -- /bin/busybox sh /build-child.sh > /output/publication.stdout 2> /output/publication.stderr
'''
    def boot(extra=(),callback=None):
        execute(tree,out,image,dict(host_cpus=[0,1,2,3],threads=4,guest_memory_mib=2048,
            perf_guest=perf,perf_library_path=perf_library_path,perf_guest_mode=perf_mode,
            extra_qemu_args=disk_args(disk)+list(extra),boot_image=str(boot_image) if boot_image else None),30,files,script,timeout_seconds=1200,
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
    parser.add_argument('--workload',choices=('libbpf','linux','linux-kernel','llvm','npm'),default='libbpf')
    parser.add_argument('--lease-ms',type=int,default=None,
        help='set PR_SET_APPLICATION_REQUEST on the build process for this many milliseconds')
    parser.add_argument('--lease-id',type=int,default=1)
    parser.add_argument('--perf-guest',type=Path)
    parser.add_argument('--perf-library-path',type=Path)
    parser.add_argument('--perf-guest-mode',choices=('cycles','exits'),default='cycles')
    parser.add_argument('--tree',type=Path,default=Path('/workspaces/store/trees/edit-loop-native'))
    parser.add_argument('--disk',type=Path)
    parser.add_argument('--out',type=Path)
    parser.add_argument('--quiet-lock',type=Path,help='hold the shared lane quiet marker for this timed cohort')
    parser.add_argument('--image',choices=('native','aot'),default='native')
    parser.add_argument('--pairs',type=int,default=10)
    parser.add_argument('--one',action='store_true')
    parser.add_argument('--single-image',choices=('native','aot'),
                        help='repeat one installed image slot, retaining per-arm results')
    parser.add_argument('--prebuilt-module',type=Path,action='append',default=[],
                        help='load an existing module before data-disk setup; no module compilation')
    parser.add_argument('--stock-kernel',type=Path,help='run stock/native/aot triples with this baseline input')
    parser.add_argument('--stock-module',type=Path,action='append',default=[],
                        help='prebuilt module for stock arms only, in dependency order')
    parser.add_argument('--package',type=Path)
    parser.add_argument('--jit-witness',action='store_true')
    parser.add_argument('--witness-function',default='filemap_get_entry')
    parser.add_argument('--dry-run',action='store_true')
    args=parser.parse_args()
    if args.guest:raise SystemExit(guest_build(args.workload,lease=args.lease_ms,lease_id=args.lease_id))
    if args.dry_run:
        print(json.dumps(dict(source='retained source data disk',workload=args.workload,disk=str(args.disk),
            arms=args.pairs*3 if args.stock_kernel else 1 if args.one else args.pairs*(1 if args.single_image else 2),
            stock_kernel=str(args.stock_kernel) if args.stock_kernel else None,
            order='stock/native/aot' if args.stock_kernel else None,
            stock_modules=list(map(str,args.stock_module)),
            prebuilt_modules=list(map(str,args.prebuilt_module)),package=str(args.package),witness=args.jit_witness,
            image_build=False,host_compile=False,guest_make_jobs=4,guest_memory_mib=2048,cpus=4)));return
    args.out.mkdir(parents=True,exist_ok=True)
    rows=[]
    cycles=[(0,[args.image])] if args.one else [(n,['native','aot'] if n%2==0 else ['aot','native']) for n in range(args.pairs)]
    if args.single_image:cycles=[(n,[args.single_image])for n in range(args.pairs)]
    if args.stock_kernel:cycles=[(n,['stock','native','aot'])for n in range(args.pairs)]
    for cycle,images in cycles:
        for image in images:
            out=args.out/f'cycle-{cycle:02d}'/image
            metrics=one(args.tree,args.disk,out,image,args.package,args.jit_witness,args.witness_function,
                        args.workload,args.perf_guest,args.perf_library_path,args.perf_guest_mode,
                        args.stock_module if image=='stock' else args.prebuilt_module,
                        args.stock_kernel if image=='stock' else None,bool(args.stock_kernel))
            rows.append(dict(cycle=cycle,image=image,returncode=metrics.get('returncode'),
                wall_ns=metrics.get('wall_ns'),library_bytes=metrics.get('library_bytes'),
                elf_returncode=metrics.get('elf_returncode'),raw=str(out)))
            with (args.out/'results.csv').open('w') as stream:
                writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
            if metrics.get('returncode')!=0 or metrics.get('validation_returncode')!=0:
                raise RuntimeError('guest compilation failed; raw retained: '+str(out))


if __name__=='__main__':
    if '--guest' in sys.argv:main()
    else:
        root=Path(__file__).resolve().parents[3];sys.path.insert(0,str(root))
        from tools.common import quiet_main
        quiet_main(main)
