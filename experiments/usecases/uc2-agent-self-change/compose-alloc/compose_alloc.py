"""Two builds at once in one guest, four windows: original, machine-wide, scoped to the build, original.

Proposal 1875 (map_id_range_up, a changed BPF map ID allocator) is published in
window b for the whole machine and in window c only for the cgroup of the
build; windows a and d run the original function. The LLVM build (configure
plus LLVMCore, four jobs) and the npm test suite start together in separate
cgroups on separate fresh overlays of the recorded read-only workload disks
and are timed per window. Reuses the workload driver of
tools/eval/workloads/compilation.py and the window structure of
experiments/usecases/pg-point-read/together.py.
"""
import argparse,csv,json,re,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT))
from tools.eval.workloads.compilation import DISK_SETUP,disk_args,stage_files
from tools.eval.workloads.applications import SETUP
from tools.eval.workloads.realtime import execute,read
from runtime.link.live_entries import refused_entries
from importlib import import_module

def live_check(a,plan):
    """Every text target of the package must have a live entry in the Native image."""
    rows=(a.package/'image.tsv').read_text().splitlines()
    targets=sorted({r.split('\t')[1] for r in rows})
    image=a.tree/'inputs/native.vmlinux'
    refused=refused_entries(targets,image,image.with_name('linked-ir.opt.yaml'))
    (a.out/'live-entries.json').write_text(json.dumps(dict(package=str(a.package),image=str(image),targets=targets,refused=refused),indent=1)+'\n')
    if refused:raise SystemExit('live_entries.py refuses: '+'; '.join(refused.values()))
    return targets

def child_script(w,workload,root,output,group):
    return f'''set -e
bb=/bin/busybox
echo 0 > {group}/cgroup.procs
$bb cat /proc/self/cgroup > {output}/cgroup.txt
$bb stat -c %i {group} > {output}/cgroup-id
$bb touch {output}/ready
while [ ! -e /output/{w}-go ]; do $bb sleep 0.01; done
$bb cat /proc/uptime > {output}/start.uptime
set +e
/usr/bin/python3.12 /compile-workload.py --guest --workload {workload} --guest-root {root} --guest-output {output}
status=$?
echo "$status" > {output}/controller.rc
$bb cat /proc/uptime > {output}/end.uptime
exit "$status"
'''

def prepare(a,plan):
    out=a.out;out.mkdir(parents=True,exist_ok=True)
    live_check(a,plan)
    case=import_module('tools.eval.workloads.application_cases')
    files=stage_files()
    files['usr/local/bin/image-link']=case.current_loader(out)
    files.update({'version/'+n:Path(p) for n,p in json.loads((a.package/'files.json').read_text()).items()})
    script=SETUP+'bb=/bin/busybox\n$bb mkdir -p /sys/fs/cgroup\n$bb mount -t cgroup2 none /sys/fs/cgroup\n$bb mkdir -p /sys/fs/bpf\n'
    extra=[];names=list(plan['workloads'])
    for i,(w,disk) in enumerate(plan['workloads'].items()):
        extra+=disk_args(Path(disk))
        script+=f'$bb mkdir -p /data-{w} /sys/fs/cgroup/build-{w}\n$bb mount -t ext4 -o ro /dev/vd{chr(97+i)} /data-{w}\n'
    script+='echo CASE_REALTIME_START > /dev/console\n$bb cat /proc/uptime > /output/time-zero\n'
    build=plan['build'];children=[]
    for win in plan['windows']:
        w=win['name'];script+=f'$bb mkdir -p /output/{w}\n'
        wl=''
        for workload in names:
            name=f'{w}-{workload}';root=f'/guestroot-{name}';output=f'/output/{name}'
            setup=DISK_SETUP[DISK_SETUP.index('$bb mkdir'):]
            setup=setup.replace('/guestroot',root).replace('/data',f'/data-{workload}')
            setup=setup.replace('/tmp/compile-upper',f'/tmp/{name}-upper').replace('/tmp/compile-work',f'/tmp/{name}-work')
            setup='\n'.join(l for l in setup.splitlines() if 'mount -t ext4' not in l)+'\n'
            script+=setup+f'$bb mkdir -p {output}\n'
            c=out/(name+'.sh');c.write_text(child_script(w,workload,root,output,f'/sys/fs/cgroup/build-{workload}'))
            children.append(c);files[c.name]=c
            v=workload.replace('-','_')
            wl+=f'$bb sh /{c.name} > {output}/controller.stdout 2> {output}/controller.stderr &\npid_{v}=$!\n'
        wl='echo 0 > /sys/fs/cgroup/cgroup.procs\n'+wl
        for workload in names:wl+=f'while [ ! -e /output/{w}-{workload}/ready ]; do $bb sleep 0.05; done\n'
        wl+=f'$bb touch /output/{w}-go\n'
        for workload in names:
            v=workload.replace('-','_');wl+=f'set +e\nwait "$pid_{v}"\necho $? > /output/{w}-{workload}/wrapper.rc\nset -e\n'
        wf=out/f'window-{w}.sh';wf.write_text('set -e\nbb=/bin/busybox\n'+wl);children.append(wf);files[wf.name]=wf
        command=f'$bb sh /{wf.name}'
        if win['publish']=='machine':
            command=f'/usr/local/bin/image-link --result /output/{w}/publication.json --jit-metadata /version/image.tsv -- '+command
        elif win['publish']=='cgroup':
            command=f'/usr/local/bin/image-link --result /output/{w}/publication.json --jit-metadata --cgroup /sys/fs/cgroup/build-{build} /version/image.tsv -- '+command
        script+='set +e\n'+command+f' > /output/{w}/window.stdout 2> /output/{w}/window.stderr\necho $? > /output/{w}/launch.rc\nset -e\n'
        # artifact identity of the build output: first window is the reference; each window is compared with it
        lib=plan['artifact'];root=f'/guestroot-{w}-{build}'
        if w==plan['windows'][0]['name']:script+=f'$bb cp {root}{lib} /tmp/reference-artifact\n$bb ls -l {root}{lib} > /output/{w}/artifact-ls.txt\n'
        else:script+=f'$bb cmp {root}{lib} /tmp/reference-artifact > /output/{w}/artifact-cmp.txt 2>&1\necho $? > /output/{w}/artifact-cmp.rc\n$bb ls -l {root}{lib} > /output/{w}/artifact-ls.txt\n'
        script+='set +e\n'
        for workload in names:
            name=f'{w}-{workload}';root=f'/guestroot-{name}'
            script+=f'$bb umount {root}/dev {root}/proc {root}\n$bb rm -rf /tmp/{name}-upper /tmp/{name}-work\n'
        script+='set -e\n'
    script+='echo CASE_REALTIME_END > /dev/console\ndmesg > /output/dmesg\necho done > /output/done\n'
    for c in children:subprocess.run(['sh','-n',str(c)],check=True)
    subprocess.run(['sh','-n'],input=script,text=True,check=True)
    (out/'launch.sh').write_text(script)
    config=dict(host_cpus=[0,1,2,3],threads=4,guest_memory_mib=plan['guest_memory_mib'],extra_qemu_args=extra)
    for s in files.values():s.stat()
    return files,script,config

def clean(text):return re.sub(r'\x1b\[[0-9;]*[A-Za-z]|​','',text)

def report(a,plan):
    run=a.out/'run';rows=[];metrics={}
    def get(n,f):
        try:return read(run,n+'/'+f)
        except FileNotFoundError:return ''
    for win in plan['windows']:
        w=win['name'];pub=get(w,'publication.json');pub=json.loads(pub) if pub.strip() else {}
        for workload in plan['workloads']:
            n=f'{w}-{workload}';t=get(n,'build-metrics.json');item=json.loads(t) if t.strip() else {}
            summary=''
            if workload=='npm':summary=' | '.join(l.strip() for l in clean(get(n,'build.log')).splitlines() if re.search(r'Suites:|Asserts:|Time:|failed|not ok',l))[-600:]
            metrics[n]=dict(build=item,cgroup=get(n,'cgroup.txt'),cgroup_id=get(n,'cgroup-id').strip(),start_uptime=get(n,'start.uptime').strip(),end_uptime=get(n,'end.uptime').strip())
            rows.append(dict(window=w,publish=win['publish'],workload=workload,wall_seconds=item['wall_ns']/1e9 if item.get('wall_ns') is not None else None,
                returncode=item.get('returncode'),validation_returncode=item.get('validation_returncode'),elf_returncode=item.get('elf_returncode'),
                library_bytes=item.get('library_bytes'),controller_rc=get(n,'controller.rc').strip(),wrapper_rc=get(n,'wrapper.rc').strip(),
                artifact_cmp_rc=get(w,'artifact-cmp.rc').strip() if workload==plan['build'] else '',artifact_ls=get(w,'artifact-ls.txt').strip() if workload==plan['build'] else '',
                launch_rc=get(w,'launch.rc').strip(),publication_rc=pub.get('returncode'),linked=pub.get('linked_entries'),restored=pub.get('restored_entries'),
                tiers=json.dumps(pub.get('loaded_programs',{})),npm_summary=summary))
    with (a.out/'results.csv').open('w',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');wr.writeheader();wr.writerows(rows)
    (a.out/'metrics.json').write_text(json.dumps(metrics,indent=2)+'\n')
    print(json.dumps(rows))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('tree','out','package','plan'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--image',default='native');p.add_argument('--prepare-only',action='store_true');p.add_argument('--summarize',action='store_true')
    a=p.parse_args();plan=json.loads(a.plan.read_text())
    if a.summarize:return report(a,plan)
    files,script,config=prepare(a,plan)
    if a.prepare_only:
        print(json.dumps(dict(guest=False,image_build=False,host_compile=False,windows=plan['windows'],files=len(files),shells_parsed=True,
            live_entries=json.loads((a.out/'live-entries.json').read_text())['refused'],config=config)));return
    execute(a.tree,a.out,a.image,config,30,files,script,timeout_seconds=plan['timeout_seconds'])
    report(a,plan)

if __name__=='__main__':main()
