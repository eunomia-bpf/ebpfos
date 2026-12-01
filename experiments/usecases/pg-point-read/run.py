"""PostgreSQL wakeup diagnostic and same-boot placement comparison."""
import argparse,csv,gzip,importlib.util,json,re,shlex,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2];sys.path.insert(0,str(ROOT))
spec=importlib.util.spec_from_file_location('point_read',HERE.parent/'uc1-specialized/postgres-point-read-20261201/point_read.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
from runtime.measure.native_trace import capture_start,capture_end
from tools.eval.workloads.applications import SETUP,application_files,application_launch,parse,runtime_dependencies
from tools.toolchain import HOME
ARMS=('native','component','native2')
SNAPSHOT=('for d in /proc/[0-9]*; do c=$(cat $d/comm 2>/dev/null) || continue; '
 'case $c in pgbench|wrk|redis-benchmark) echo "$c ${d#/proc/} $(cat $d/cgroup)";; esac; done\n')

def prologue(arm,groups):
    """Clients stay in the root cgroup: image-link joins its command to the selected cgroup before exec, so every phase moves itself out first and records where its clients run."""
    servers=''.join('echo "server '+g+' $(cat /sys/fs/cgroup/'+g+'/cgroup.procs | /bin/busybox wc -l)"\n' for g in groups)
    return ('echo 0 > /sys/fs/cgroup/cgroup.procs\ncat /proc/self/cgroup > /output/'+arm+'/phase-cgroup\n'
            '( /bin/busybox sleep 8\n'+SNAPSHOT+servers+'/bin/busybox sleep 12\n'+SNAPSHOT+') > /output/'+arm+'/client-cgroups 2>&1 &\n')

def uptime(raw,name):
    stamp=read(raw,name).split()
    return float(stamp[0]) if stamp else None

def client_cgroups(raw):
    clients={};servers={}
    for line in read(raw,'client-cgroups').splitlines():
        part=line.split(None,2)
        if len(part)==3:(servers.setdefault(part[1],set()) if part[0]=='server' else clients.setdefault(part[0],set())).add(part[2])
    return dict(clients={k:sorted(v) for k,v in clients.items()},servers={k:sorted(v) for k,v in servers.items()})

def clients_root(found):
    return bool(found['clients']) and all(v==['0::/'] for v in found['clients'].values())

def host_window(a,start,end):
    """Host load1 max and summed vCPU runqueue wait between two offsets from the window start marker."""
    rows=[json.loads(l) for l in (a.out/'host-contention.jsonl').read_text().splitlines() if l.strip()]
    t0=rows[0]['monotonic_ns']
    sel=[r for r in rows if start<=(r['monotonic_ns']-t0)/1e9<=end and all('schedstat' in v for v in r['vcpus'])]
    if len(sel)<2:return dict(load1_max=None,wait_ms=None,samples=len(sel))
    wait=lambda r:sum(v['schedstat'][1] for v in r['vcpus'])
    return dict(load1_max=max(float(r['loadavg'].split()[0]) for r in sel),wait_ms=(wait(sel[-1])-wait(sel[0]))/1e6,samples=len(sel),span_s=(sel[-1]['monotonic_ns']-sel[0]['monotonic_ns'])/1e9)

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
        for arm in ARMS:
            phase=window.replace('/output/','/output/'+arm+'/').replace('/tmp/pgbench','/tmp/'+arm+'-pgbench')
            for label,when in (('START','before'),('END','after')):
                marker='echo CASE_REALTIME_'+label+' > /dev/console'
                phase=phase.replace(marker,'/bin/busybox cat /proc/interrupts > /output/'+arm+'/interrupts-'+when+'\n/bin/busybox cat /proc/uptime > /output/'+arm+'/time-'+when+'\necho PGPOINT_'+arm.upper()+'_'+label+' > /dev/console')
            phase='set -e\n'+prologue(arm,('postgres-point-read',))+phase+f'''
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
        add_package(a,files)
        shutdown=script[end:].replace('for log in /tmp/pgbench.*; do cp "$log" /output/; done','')
        script=script[:begin]+'''
mkdir -p /sys/fs/bpf /output/native /output/component /output/native2
/bin/busybox mount -t bpf bpf /sys/fs/bpf
cat /sys/fs/cgroup/postgres-point-read/cgroup.procs > /output/postgres-server-pids
for pid in $(cat /output/postgres-server-pids); do cat /proc/$pid/cgroup; done > /output/postgres-server-cgroups
echo CASE_REALTIME_START > /dev/console
cat /proc/uptime > /output/time-zero
set +e
/bin/sh /pg-native.sh
native_rc=$?
echo "$native_rc" > /output/native/launch.rc
/usr/local/bin/image-link --result /output/publication.json --jit-metadata --cgroup /sys/fs/cgroup/postgres-point-read /switch/image.tsv -- /bin/sh /pg-component.sh > /output/publication.stdout 2>/output/publication.stderr
component_rc=$?
echo "$component_rc" > /output/component/launch.rc
/bin/sh /pg-native2.sh
native2_rc=$?
echo "$native2_rc" > /output/native2/launch.rc
echo CASE_REALTIME_END > /dev/console
set -e
'''+shutdown+'\n[ "$native_rc" = 0 ] && [ "$component_rc" = 0 ] && [ "$native2_rc" = 0 ]\n'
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
    rows=[];zero=uptime(a.out/'run','time-zero')
    for arm in ARMS:
        folder=a.out/'metrics'/arm;folder.mkdir(parents=True,exist_ok=True)
        link=folder/'run'
        if not link.exists():link.symlink_to((a.out/'run'/arm).resolve(),target_is_directory=True)
        metrics=base.report(folder)
        before=interrupts(read(link,'interrupts-before'));after=interrupts(read(link,'interrupts-after'))
        row=dict(arm=arm,**metrics)
        start=uptime(link,'time-before');end=uptime(link,'time-after')
        row['clients']=client_cgroups(link);row['host']=host_window(a,start-zero,end-zero)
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
    valid=all(r['benchmark_rc']=='0' and r['launch_rc']=='0' and r['failed_transactions']==0 and r['tps'] is not None and r['ipi_delta'] is not None and r['malformed_log_rows']==0 and clients_root(r['clients']) for r in rows)
    valid=valid and result['launch_rc']=='0' and publication is not None and publication.get('returncode')==0
    valid=valid and publication.get('linked_entries')==1 and publication.get('restored_entries')==1 and publication.get('publication_error')==0 and publication.get('restoration_error')==0 and sum(publication.get('loaded_programs',{}).values())==1
    return valid

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tree',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--service',choices=('postgres','redis','nginx','pg-neighbour'),default='postgres')
    p.add_argument('--trace',action='store_true');p.add_argument('--prepare-only',action='store_true')
    p.add_argument('--package',type=Path);p.add_argument('--summarize',action='store_true')
    a=p.parse_args()
    if a.summarize:
        if not (report(a) if a.service=='postgres' else report_services(a)):raise SystemExit(1)
        return
    files,script=prepare(a) if a.service=='postgres' else prepare_services(a)
    if a.prepare_only:
        print(json.dumps(dict(guest=False,files=len(files),shell_rc=0,trace=a.trace)));return
    base.execute(a.tree,a.out,'native',dict(host_cpus=[0,1,2,3],threads=4,guest_memory_mib=2048),1 if a.trace else 70,files,script,sampled=False,timeout_seconds=900 if a.service=='postgres' else 2700)
    if a.trace:print(json.dumps(base.report(a.out)),flush=True)
    elif not (report(a) if a.service=='postgres' else report_services(a)):raise SystemExit(1)


def add_package(a,files):
    files.update({'switch/'+n:Path(p) for n,p in json.loads((a.package/'files.json').read_text()).items()})
    loader=HOME/'llvm-bpf/bin/image-link';files['usr/local/bin/image-link']=loader
    files.update(runtime_dependencies({'usr/local/bin/image-link':loader},()))

def service_parts(name):
    text=application_launch((name,),'postgres',5,30,1000000)
    token='wrk --latency' if name=='nginx' else 'redis-benchmark -h'
    begin=text.index(token);lines=text[begin:].splitlines()
    stop='cat /tmp/nginx/nginx.pid' if name=='nginx' else 'redis-cli -h 127.0.0.1 -p 6379 shutdown'
    end=text.index(stop,begin)
    startup=text[len(SETUP):begin]
    command=next(line for line in startup.splitlines() if line.startswith('nginx -p ' if name=='nginx' else 'redis-server --bind'))
    scope='/sys/fs/cgroup/'+name+'-wakeup'
    startup=startup.replace(command, '/bin/busybox sh -c '+shlex.quote('echo 0 > '+scope+'/cgroup.procs; exec '+command),1)
    return startup,lines[0],lines[1],text[end:]

def endpoint(label,prefix=''):
    return ('cat /proc/interrupts > /output/'+prefix+'interrupts-'+label+'\n'+
            'cat /proc/uptime > /output/'+prefix+'time-'+label+'\n')

def benchmark(command,name):
    return ('set +e\n'+command+'\necho $? > /output/'+name+'.rc\nset -e\n')

def prepare_services(a):
    apps=('redis',) if a.service=='redis' else ('nginx','database') if a.service=='pg-neighbour' else ('nginx',)
    files=application_files(Path('/workspaces/store/apps/static'),apps,'postgres')
    a.out.mkdir(parents=True,exist_ok=True)
    if a.service=='pg-neighbour':
        _,pg=base.prepare(30);begin=pg.index('pgbench --random-seed=42');end=pg.index('cat /tmp/pg/data/postmaster.pid')
        setup=pg[:begin];pg_lines=pg[begin:end].splitlines()
        pg_warm=pg_lines[0];pg_timed=next(line for line in pg_lines if '--log-prefix=' in line)
        shutdown=pg[end:].replace('for log in /tmp/pgbench.*; do cp "$log" /output/; done','')
        selected='/sys/fs/cgroup/postgres-point-read'
    else:
        setup=SETUP+'mkdir -p /sys/fs/cgroup\n/bin/busybox mount -t cgroup2 none /sys/fs/cgroup\n'
        selected='/sys/fs/cgroup/'+a.service+'-wakeup'
        shutdown=''
    server,warm,timed,stop=service_parts('redis' if a.service=='redis' else 'nginx')
    setup+='mkdir -p /sys/fs/cgroup/'+('redis' if a.service=='redis' else 'nginx')+'-wakeup\n'+server
    shutdown=stop+shutdown
    groups=['redis-wakeup'] if a.service=='redis' else ['nginx-wakeup','postgres-point-read'] if a.service=='pg-neighbour' else ['nginx-wakeup']
    setup+='cat /proc/self/cgroup > /output/client-cgroup\n'
    for group in groups:
        setup+=f'for pid in $(cat /sys/fs/cgroup/{group}/cgroup.procs); do echo "$pid"; cat /proc/$pid/cgroup; done > /output/{group}-cgroups\n'
    for arm in ARMS:
        phase='set -eu\n'
        if a.service=='redis':
            phase+='redis-cli -h 127.0.0.1 -p 6379 FLUSHDB SYNC > /output/redis-flush.txt 2>/output/redis-flush.stderr\n'
            phase+='grep -qx OK /output/redis-flush.txt\n'+warm+'\n'
            for operation in ('set','get'):
                prefix='redis-'+operation
                cli='redis-cli -h 127.0.0.1 -p 6379 INFO commandstats'
                phase+=cli+' > /output/'+prefix+'-stats-before\n'+endpoint('before',prefix+'-')
                command=timed.replace('-t set,get','-t '+operation).replace('redis.csv',prefix+'.csv').replace('redis.stderr',prefix+'.stderr')
                phase+=benchmark(command,prefix)+endpoint('after',prefix+'-')+cli+' > /output/'+prefix+'-stats-after\n'
        elif a.service=='nginx':
            phase+=warm+'\n'+endpoint('before','nginx-')+benchmark(timed,'nginx')+endpoint('after','nginx-')
        else:
            phase+='('+pg_warm+') & pg_warm_pid=$!\n('+warm+') & http_warm_pid=$!\nwait "$pg_warm_pid"\nwait "$http_warm_pid"\n'
            phase+=endpoint('before')
            phase+='(\n'+benchmark(pg_timed,'database')+') & pg_pid=$!\n'
            phase+='(\n'+benchmark(timed,'nginx')+') & http_pid=$!\nwait "$pg_pid"\nwait "$http_pid"\n'+endpoint('after')
        phase=phase.replace('/output/','/output/'+arm+'/').replace('/tmp/pgbench','/tmp/'+arm+'-pgbench')
        phase=phase.replace('set -eu\n','set -eu\n'+prologue(arm,groups),1)
        if a.service=='pg-neighbour':
            phase+=f'''
for log in /tmp/{arm}-pgbench.*; do
 name=${{log##*/}}
 cp "$log" "/output/{arm}/${{name#{arm}-}}"
done
'''
        phase+='echo done > /output/'+arm+'/done\n'
        path=a.out/(arm+'.sh');path.write_text(phase)
        subprocess.run(['sh','-n',str(path)],check=True);files['pg-'+arm+'.sh']=path
    add_package(a,files)
    script=setup+'''
mkdir -p /sys/fs/bpf /output/native /output/component /output/native2
/bin/busybox mount -t bpf bpf /sys/fs/bpf
echo CASE_REALTIME_START > /dev/console
cat /proc/uptime > /output/time-zero
set +e
/bin/sh /pg-native.sh
native_rc=$?
echo "$native_rc" > /output/native/launch.rc
'''+('/usr/local/bin/image-link --result /output/publication.json --jit-metadata --cgroup '+selected+
      ' /switch/image.tsv -- /bin/sh /pg-component.sh > /output/publication.stdout 2>/output/publication.stderr\n')+'''
component_rc=$?
echo "$component_rc" > /output/component/launch.rc
/bin/sh /pg-native2.sh
native2_rc=$?
echo "$native2_rc" > /output/native2/launch.rc
echo CASE_REALTIME_END > /dev/console
set -e
'''+shutdown+'\n[ "$native_rc" = 0 ] && [ "$component_rc" = 0 ] && [ "$native2_rc" = 0 ]\n'
    subprocess.run(['sh','-n'],input=script,text=True,check=True)
    for path in files.values():path.stat()
    (a.out/'launch-prepared.sh').write_text(script)
    return files,script

def command_stats(text,operation):
    found=re.search(r'^cmdstat_'+operation+r':([^\r\n]+)',text,re.M)
    if not found:return None
    return dict(item.split('=',1) for item in found[1].split(','))

def nginx_metrics(raw):
    shared=parse(raw,('nginx',),'postgres')
    text=read(raw,'nginx.txt')
    median=re.search(r'^\s*50%\s+([\d.]+)(us|ms|s)\b',text,re.M)
    count=re.search(r'(\d+) requests in ',text)
    errors=shared['nginx.requests']['errors']
    return dict(service='nginx',operation='HTTP',requests=int(count[1]),
                rate=shared['nginx.requests']['value'],
                p50_ms=float(median[1])*{'us':.001,'ms':1,'s':1000}[median[2]],
                p99_ms=shared['nginx.p99']['value'],errors=sum(errors.values()),
                error_details=errors,command_rc=read(raw,'nginx.rc').strip())

def report_services(a):
    rows=[];hosts={};zero=uptime(a.out/'run','time-zero')
    for arm in ARMS:
        raw=a.out/'run'/arm;current=[]
        if a.service=='redis':
            for op in ('set','get'):
                prefix='redis-'+op
                table=list(csv.DictReader(read(raw,prefix+'.csv').splitlines()))
                data=next(row for row in table if row['test']==op.upper())
                before=command_stats(read(raw,prefix+'-stats-before'),op)
                after=command_stats(read(raw,prefix+'-stats-after'),op)
                count=int(after['calls'])-int(before['calls'])
                failed=int(after['failed_calls'])-int(before['failed_calls'])
                rejected=int(after['rejected_calls'])-int(before['rejected_calls'])
                current.append(dict(service='redis',operation=op.upper(),requests=count,rate=float(data['rps']),
                    p50_ms=float(data['p50_latency_ms']),p99_ms=float(data['p99_latency_ms']),
                    errors=failed+rejected,error_details=dict(failed=failed,rejected=rejected),
                    command_rc=read(raw,prefix+'.rc').strip(),
                    client_error_text=bool(re.search(r'Error from server|error:',read(raw,prefix+'.stderr')+read(raw,prefix+'.csv'),re.I))))
        else:
            current.append(nginx_metrics(raw))
            if a.service=='pg-neighbour':
                folder=a.out/'metrics'/arm;folder.mkdir(parents=True,exist_ok=True)
                link=folder/'run'
                if not link.exists():link.symlink_to(raw.resolve(),target_is_directory=True)
                pg=base.report(folder)
                current.append(dict(service='postgres',operation='SELECT',requests=pg['transactions'],rate=pg['tps'],
                    p50_ms=pg['p50_ms'],p99_ms=pg['p99_ms'],errors=pg['failed_transactions'],
                    error_details=dict(malformed=pg['malformed_log_rows']),command_rc=pg['benchmark_rc']))
        for row in current:
            prefix='redis-'+row['operation'].lower()+'-' if a.service=='redis' else 'nginx-' if a.service=='nginx' else ''
            before=interrupts(read(raw,prefix+'interrupts-before'));after=interrupts(read(raw,prefix+'interrupts-after'))
            row.update(case=a.service,arm=arm,clients=client_cgroups(raw))
            for name in ('CAL','RES'):
                key=name.lower();value=after[name]-before[name] if name in after and name in before else None
                row[key+'_delta']=value
                row[key+'_per_request']=value/row['requests'] if value is not None and row['requests'] else None
            row['ipi_per_request']=row['cal_per_request']+row['res_per_request'] if row['cal_per_request'] is not None and row['res_per_request'] is not None else None
            row['ipi_scope']='shared PG+nginx guest window' if a.service=='pg-neighbour' else 'all guest CPUs during operation'
            for label in ('before','after'):
                stamp=read(raw,prefix+'time-'+label).split()
                row['guest_time_'+label]=float(stamp[0]) if stamp else None
            rows.append(row)
        mine=[r for r in rows if r['arm']==arm]
        hosts[arm]=host_window(a,min(r['guest_time_before'] for r in mine)-zero,max(r['guest_time_after'] for r in mine)-zero)
    publication=json.loads(read(a.out/'run','publication.json') or 'null')
    result=dict(case=a.service,rows=rows,host_windows=hosts,publication=publication,launch_rc=read(a.out/'run','launch.rc').strip(),
                contention=json.loads((a.out/'contention.json').read_text()))
    (a.out/'service-result.json').write_text(json.dumps(result,indent=2)+'\n')
    columns=list(dict.fromkeys(k for row in rows for k in row))
    with (a.out/'service-metrics.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
    print(json.dumps(result),flush=True)
    valid=all(row['command_rc']=='0' and row['errors']==0 and row['requests']>0 and row['ipi_per_request'] is not None and not row.get('client_error_text',False) and not row['error_details'].get('malformed',0) and clients_root(row['clients']) for row in rows)
    return valid and result['launch_rc']=='0' and publication is not None and publication.get('returncode')==0 and publication.get('linked_entries')==1 and publication.get('restored_entries')==1 and publication.get('publication_error')==0 and publication.get('restoration_error')==0 and sum(publication.get('loaded_programs',{}).values())==1

if __name__=='__main__':main()
