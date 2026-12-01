"""PostgreSQL wakeup diagnostic and same-boot placement comparison."""
import argparse,csv,gzip,importlib.util,json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2];sys.path.insert(0,str(ROOT))
spec=importlib.util.spec_from_file_location('point_read',HERE.parent/'uc1-specialized/postgres-point-read-20261201/point_read.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
from runtime.measure.native_trace import capture_start,capture_end
from tools.eval.workloads.applications import runtime_dependencies
from tools.toolchain import HOME

def prepare(a):
    files,script=base.prepare(1 if a.trace else 30)
    a.out.mkdir(parents=True,exist_ok=True)
    if a.trace:
        events=('sched/sched_waking','sched/sched_wakeup','ipi/ipi_send_cpu')
        script=script.replace('echo CASE_REALTIME_START',capture_start(events,buffer_kb=8192)+'echo CASE_REALTIME_START',1)
        script=script.replace('echo CASE_REALTIME_END > /dev/console','echo CASE_REALTIME_END > /dev/console\n'+capture_end('wakeup'),1)
    else:
        begin=script.index('pgbench --random-seed=42')
        end=script.index('cat /tmp/pg/data/postmaster.pid')
        window=script[begin:end]
        for arm in ('native','component'):
            phase=window.replace('/output/','/output/'+arm+'/').replace('/tmp/pgbench','/tmp/'+arm+'-pgbench')
            for label,when in (('START','before'),('END','after')):
                marker='echo CASE_REALTIME_'+label+' > /dev/console'
                phase=phase.replace(marker,'/bin/busybox cat /proc/interrupts > /output/'+arm+'/interrupts-'+when+'\necho PGPOINT_'+arm.upper()+'_'+label+' > /dev/console')
            phase='set -e\n'+phase+f'''
for log in /tmp/{arm}-pgbench.*; do
 name=${{log##*/}}
 cp "$log" "/output/{arm}/${{name#{arm}-}}"
done
echo done > /output/{arm}/done
exit "$(cat /output/{arm}/database.rc)"
'''
            path=a.out/(arm+'.sh');path.write_text(phase)
            subprocess.run(['sh','-n',str(path)],check=True)
            files['pg-'+arm+'.sh']=path
        files.update({'switch/'+name:Path(path) for name,path in json.loads((a.package/'files.json').read_text()).items()})
        loader=HOME/'llvm-bpf/bin/image-link'
        files['usr/local/bin/image-link']=loader
        files.update(runtime_dependencies({'usr/local/bin/image-link':loader},()))
        shutdown=script[end:].replace('for log in /tmp/pgbench.*; do cp "$log" /output/; done','')
        script=script[:begin]+'''
mkdir -p /sys/fs/bpf /output/native /output/component
/bin/busybox mount -t bpf bpf /sys/fs/bpf
cat /sys/fs/cgroup/postgres-point-read/cgroup.procs > /output/postgres-server-pids
for pid in $(cat /output/postgres-server-pids); do cat /proc/$pid/cgroup; done > /output/postgres-server-cgroups
echo CASE_REALTIME_START > /dev/console
set +e
/bin/sh /pg-native.sh
native_rc=$?
echo "$native_rc" > /output/native/launch.rc
/usr/local/bin/image-link --result /output/publication.json --jit-metadata --cgroup /sys/fs/cgroup/postgres-point-read /switch/image.tsv -- /bin/sh /pg-component.sh > /output/publication.stdout 2>/output/publication.stderr
component_rc=$?
echo "$component_rc" > /output/component/launch.rc
echo CASE_REALTIME_END > /dev/console
set -e
'''+shutdown+'\n[ "$native_rc" = 0 ] && [ "$component_rc" = 0 ]\n'
    subprocess.run(['sh','-n'],input=script,text=True,check=True)
    for path in files.values():path.stat()
    (a.out/'launch-prepared.sh').write_text(script)
    return files,script

def read(folder,name):
    path=folder/(name+'.gz')
    return gzip.decompress(path.read_bytes()).decode() if path.exists() else ''

def interrupts(text):
    result={}
    for line in text.splitlines():
        cols=line.split()
        if cols and cols[0] in ('CAL:','RES:'):
            values=[]
            for value in cols[1:]:
                if not value.isdigit():break
                values.append(int(value))
            result[cols[0][:-1]]=sum(values)
    return result

def report(a):
    rows=[]
    for arm in ('native','component'):
        folder=a.out/'metrics'/arm;folder.mkdir(parents=True,exist_ok=True)
        link=folder/'run'
        if not link.exists():link.symlink_to((a.out/'run'/arm).resolve(),target_is_directory=True)
        metrics=base.report(folder)
        before=interrupts(read(link,'interrupts-before'));after=interrupts(read(link,'interrupts-after'))
        row=dict(arm=arm,**metrics)
        for name in ('CAL','RES'):
            row[name.lower()+'_delta']=after[name]-before[name] if name in before and name in after else None
        deltas=[row['cal_delta'],row['res_delta']]
        row['ipi_delta']=sum(deltas) if all(x is not None for x in deltas) else None
        count=row['transactions']
        for key in ('cal','res','ipi'):
            value=row[key+'_delta']
            row[key+'_per_transaction']=value/count if value is not None and count else None
        rows.append(row)
    publication=json.loads(read(a.out/'run','publication.json') or 'null')
    result=dict(windows=rows,publication=publication,launch_rc=read(a.out/'run','launch.rc').strip(),
                contention=json.loads((a.out/'contention.json').read_text()))
    (a.out/'cohort-result.json').write_text(json.dumps(result,indent=2)+'\n')
    with (a.out/'cohort.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
    print(json.dumps(result),flush=True)
    valid=all(r['benchmark_rc']=='0' and r['launch_rc']=='0' and r['failed_transactions']==0 and r['tps'] is not None and r['ipi_delta'] is not None and r['malformed_log_rows']==0 for r in rows)
    valid=valid and result['launch_rc']=='0' and publication is not None and publication.get('returncode')==0
    valid=valid and publication.get('linked_entries')==1 and publication.get('restored_entries')==1 and publication.get('publication_error')==0 and publication.get('restoration_error')==0 and sum(publication.get('loaded_programs',{}).values())==1
    return valid

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tree',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--trace',action='store_true');p.add_argument('--prepare-only',action='store_true')
    p.add_argument('--package',type=Path);p.add_argument('--summarize',action='store_true')
    a=p.parse_args()
    if a.summarize:
        if not report(a):raise SystemExit(1)
        return
    files,script=prepare(a)
    if a.prepare_only:
        print(json.dumps(dict(guest=False,files=len(files),shell_rc=0,trace=a.trace)));return
    base.execute(a.tree,a.out,'native',dict(host_cpus=[0,1,2,3],threads=4,guest_memory_mib=2048),1 if a.trace else 70,files,script,sampled=False,timeout_seconds=300)
    if a.trace:print(json.dumps(base.report(a.out)),flush=True)
    elif not report(a):raise SystemExit(1)

if __name__=='__main__':main()
