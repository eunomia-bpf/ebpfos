"""Case 5 isolation arms: the same container nginx under gVisor, or in a stock v7.1.8 VM.

Reuses view.py's container workload (overlay root, copy-up, file bytes) and
application_cases' trusted peer nginx/PostgreSQL harness unchanged. The only
additions are a read-only data disk holding the official runsc release, or a
boot-image override with the official Ubuntu mainline v7.1.8 vmlinuz. No
image, kernel, loader or application is built.
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT=Path('/workspaces/repository')
sys.path.insert(0,str(ROOT))
VIEW=ROOT/'experiments/case5-verified-view/view.py'
STATE=Path('/workspaces/.agent-state/claude-sub/GVISOR')
TREE=Path('/workspaces/store/trees/edit-loop-native')
NGINX=['nginx','-p','/tmp/nginx/','-c','/tmp/nginx/nginx.conf']
CAPS=['CAP_CHOWN','CAP_DAC_OVERRIDE','CAP_FOWNER','CAP_FSETID','CAP_KILL','CAP_SETGID','CAP_SETUID','CAP_SETPCAP',
      'CAP_NET_BIND_SERVICE','CAP_NET_RAW','CAP_SYS_CHROOT','CAP_MKNOD','CAP_AUDIT_WRITE','CAP_SETFCAP','CAP_SYS_RESOURCE']

# view.py application_arm's hook, without the reproducer executables.
PREFIX='''set +e
bb=/bin/busybox
$bb mount --make-rprivate /
echo case5-lower-original > /service-data/nginx/lower-before
$bb mkdir -p /service-data/container-upper /service-data/container-work /service-data/container-merged
$bb mount -t overlay overlay -o lowerdir=/service-data/nginx,upperdir=/service-data/container-upper,workdir=/service-data/container-work /service-data/container-merged
echo $? > /output/container-overlay.rc
$bb mount --bind /service-data/container-merged /service-data/nginx
echo $? > /output/container-root.rc
$bb cat /proc/self/cgroup > /output/container.cgroup
$bb cat /proc/self/mountinfo > /output/container.mountinfo
'''
SUFFIX='''server=$?
echo "$server" > /output/container-server.rc
$bb cat /sys/fs/cgroup/case4-nginx/cgroup.procs > /output/container.procs
$bb cat /sys/fs/cgroup/case4-nginx/cgroup.threads > /output/container.threads
for pid in $($bb cat /sys/fs/cgroup/case4-nginx/cgroup.procs); do
 $bb cat /proc/$pid/stat >> /output/container-descendants
 $bb cat /proc/$pid/task/$pid/children >> /output/container-descendants
done
$bb cat /proc/meminfo > /output/container-meminfo
/usr/bin/python3.12 /case5-view.py --guest-file-operations > /output/container-files.json 2> /output/container-files.stderr
echo $? > /output/container-files.rc
exit "$server"
'''
# The guest root is the initramfs; runsc's gofer/sandbox pivot_root needs a
# root mount with a parent, so runsc runs chrooted in a recursive bind of /.
GVISOR='''gvisor_start() {
 [ "$*" = "'''+' '.join(NGINX)+'''" ] || { echo "$*" > /output/gvisor-unexpected-command; return 97; }
 $bb mkdir -p /gvisor /gvroot /output/runsc
 $bb mount -t ext4 -o ro /dev/vdb /gvisor || return 96
 $bb mount --rbind / /gvroot || return 95
 $bb mount --make-rprivate /gvroot
 $bb chroot /gvroot /gvisor/runsc --version > /output/runsc-version 2>&1
 runsc="$bb chroot /gvroot /gvisor/runsc --root=/tmp/runsc-state --network=host --ignore-cgroups --overlay2=none --debug-log=/output/runsc/"
 $runsc create --bundle /gvisor/bundle case5-nginx > /output/runsc-create.stdout 2> /output/runsc-create.stderr < /dev/null
 rc=$?; echo $rc > /output/runsc-create.rc; [ $rc -eq 0 ] || return $rc
 $runsc start case5-nginx > /output/runsc-start.stdout 2> /output/runsc-start.stderr < /dev/null
 rc=$?; echo $rc > /output/runsc-start.rc; [ $rc -eq 0 ] || return $rc
 i=0
 while [ $i -lt 600 ]; do
  if [ -s /tmp/nginx/nginx.pid ]; then
   if $bb --list | $bb grep -qx wget; then $bb wget -q -O /dev/null http://127.0.0.1:8080/ 2>/dev/null && break
   else break; fi
  fi
  $bb sleep 0.1; i=$((i+1))
 done
 echo $i > /output/gvisor-ready-polls
 $runsc state case5-nginx > /output/runsc-state.json 2>&1
 $runsc ps case5-nginx > /output/runsc-ps.txt 2>&1
 [ $i -lt 600 ]
}
gvisor_start "$@"
'''


def bundle():
    return {'ociVersion':'1.0.0',
            'process':{'terminal':False,'user':{'uid':0,'gid':0},'args':NGINX+['-g','daemon off;'],
                       'env':['PATH=/usr/local/bin:/usr/local/sbin:/usr/bin:/usr/sbin:/bin:/sbin'],'cwd':'/',
                       'capabilities':{name:CAPS for name in ('bounding','effective','permitted')},
                       'rlimits':[{'type':'RLIMIT_NOFILE','hard':4096,'soft':1024}],'noNewPrivileges':False},
            'root':{'path':'/','readonly':False},'hostname':'case5-gvisor',
            'mounts':[{'destination':'/proc','type':'proc','source':'proc'},
                      {'destination':'/dev','type':'tmpfs','source':'tmpfs','options':['nosuid','strictatime','mode=755','size=65536k']},
                      {'destination':'/dev/pts','type':'devpts','source':'devpts','options':['nosuid','noexec','newinstance','ptmxmode=0666','mode=0620']},
                      {'destination':'/dev/shm','type':'tmpfs','source':'shm','options':['nosuid','noexec','nodev','mode=1777','size=65536k']},
                      {'destination':'/sys','type':'sysfs','source':'sysfs','options':['nosuid','noexec','nodev','ro']}],
            'linux':{'namespaces':[{'type':'pid'},{'type':'ipc'},{'type':'uts'},{'type':'mount'}]}}


def prepare_disk(a):
    """Official release tarball, checked against its published sha512, onto an ext4 data disk."""
    tarball=STATE/'download/gvisor.tar.bz2'
    published=(STATE/'download/gvisor.tar.bz2.sha512').read_text().split()[0]
    actual=hashlib.sha512(tarball.read_bytes()).hexdigest()
    if actual!=published:raise SystemExit('sha512 mismatch')
    root=STATE/'disk-root';subprocess.run(['rm','-rf',str(root)],check=True);root.mkdir()
    subprocess.run(['tar','-xjf',str(tarball),'-C',str(root),'runsc','gvisor-bin'],check=True)
    (root/'bundle').mkdir();(root/'bundle/config.json').write_text(json.dumps(bundle(),indent=1)+'\n')
    subprocess.run(['/usr/sbin/mke2fs','-q','-t','ext4','-F','-d',str(root),str(a.gvisor_disk),'512M'],check=True)
    version=subprocess.run([str(root/'runsc'),'--version'],capture_output=True,text=True).stdout
    record=dict(source='https://storage.googleapis.com/gvisor/releases/release/20261123.0/x86_64/gvisor.tar.bz2',
                sha512=actual,sha512_published=published,runsc_version=version.strip(),disk=str(a.gvisor_disk),
                files={str(p.relative_to(root)):p.stat().st_size for p in sorted(root.rglob('*')) if p.is_file()},
                bundle=bundle())
    print(json.dumps(record,indent=1))


def main():
    p=argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('--arm',choices=('gvisor','vm-stock','native-control'))
    p.add_argument('--run')
    p.add_argument('--tree',type=Path,default=TREE)
    p.add_argument('--service-data-disk',type=Path,default=TREE/'raw/will-run-preparation-20261124/service-data/e4/disk.raw')
    p.add_argument('--gvisor-disk',type=Path,default=STATE/'gvisor-disk.raw')
    p.add_argument('--stock-kernel',type=Path,default=STATE/'stock/boot/vmlinuz-7.1.8-070108-generic')
    p.add_argument('--stock-overlay',type=Path,default=ROOT/'experiments/eval/stock-linux-20261124/modules-1390/overlay.ko')
    p.add_argument('--memory-mib',type=int,default=2048)
    p.add_argument('--prepare-gvisor-disk',action='store_true')
    p.add_argument('--dry-run',action='store_true')
    a=p.parse_args()
    if a.prepare_gvisor_disk:return prepare_disk(a)
    import importlib
    from experiments.perf.attribution.applications import SETUP
    case=importlib.import_module('experiments.usecases.uc1-specialized.application_cases')
    out=a.tree/'raw/usecase-applications'/a.run;out.mkdir(parents=True,exist_ok=True)
    hook=PREFIX+(GVISOR if a.arm=='gvisor' else '"$@"\n')+SUFFIX
    path=out/'container.sh';path.write_text(hook);subprocess.run(['sh','-n',str(path)],check=True)
    files={'case5-view.py':VIEW}
    if a.arm=='vm-stock':files['stock-overlay.ko']=a.stock_overlay
    mapping=out/'container-files.json';mapping.write_text(json.dumps({k:str(v) for k,v in files.items()},indent=2)+'\n')
    argv=['--tree',str(a.tree),'--image','native','--run',a.run,'--peer-services','--service-data-disk',str(a.service_data_disk),
          '--container-hook',str(path),'--workload-files',str(mapping),'switch-run']
    args=case.argument_parser().parse_args(argv)
    prepared=case.switch_workload(args,execute=False)
    script=prepared['script'];files=prepared['files']
    extra=['-drive','if=virtio,format=raw,snapshot=on,file='+str(a.service_data_disk)]
    config=dict(host_cpus=[0,1,2,3],threads=4,guest_memory_mib=a.memory_mib)
    if a.arm=='gvisor':
        extra+=['-drive','if=virtio,format=raw,readonly=on,cache=none,file='+str(a.gvisor_disk.resolve())]
    if a.arm=='vm-stock':
        config['boot_image']=str(a.stock_kernel)
        script=script.replace(SETUP,SETUP+'/bin/busybox insmod /stock-overlay.ko > /output/stock-overlay.insmod 2>&1\n'
                              'echo $? > /output/stock-overlay.rc\n',1)
    config['extra_qemu_args']=tuple(extra)
    (out/'launch.sh').write_text(script);subprocess.run(['sh','-n',str(out/'launch.sh')],check=True)
    record=dict(arm=a.arm,run=a.run,image='native',boot_image=config.get('boot_image'),memory_mib=a.memory_mib,
                extra_qemu_args=extra,hook=str(path),files={k:str(v) for k,v in files.items() if k in ('case5-view.py','stock-overlay.ko')})
    (out/'case5-isolation-arm.json').write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps(record))
    if a.dry_run:return
    from experiments.perf.realtime.run import execute as execute_guest
    execute_guest(a.tree,out,'native',config,30,files,script,timeout_seconds=600)
    case.summarize_switch_workload(args)


if __name__=='__main__':main()
