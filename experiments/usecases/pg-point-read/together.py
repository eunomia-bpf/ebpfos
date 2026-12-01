"""PostgreSQL, Redis and nginx at once in one guest: four wakeup windows in one boot.

Windows: a Native; b each service's own version in its own cgroup
(direct queueing -> PostgreSQL, placement -> Redis, restricted wake_affine ->
nginx); c direct queueing machine-wide; d placement machine-wide. Each
publication is restored when its image-link exits, before the next window.
Clients run in the root cgroup in every window (each moves itself out of the cgroup image-link joined it to).
"""
import argparse,csv,importlib.util,json,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('pg_run',HERE/'run.py')
pg=importlib.util.module_from_spec(spec);spec.loader.exec_module(pg)
base,read,interrupts=pg.base,pg.read,pg.interrupts
host_window,uptime=pg.host_window,pg.uptime
from tools.eval.workloads.applications import application_files
SECONDS=40;ROUND=10000
# window -> (links as (package, cgroup or None for machine-wide), launch moves the window script to the root cgroup first)
SPECS={'a':((),False),
 'o':((('dq','pg'),('pl','redis'),('af','nginx')),False),
 'b':((('dq','pg'),('dq','nginx')),False),
 'g':((('dq','pg'),('dq','nginx')),True),
 'c':((('dq',None),),False),
 'd':((('pl',None),),False)}
EVENTS='sched/sched_waking sched/sched_wakeup sched/sched_migrate_task ipi/ipi_send_cpu'
PROBES='task_rule_resolve ebpfos_rule_resolve ebpfos_task_rule_resume ebpfos_rule_decision_get ebpfos_rule_decision_put'
DIAG_SETUP=r"""T=/sys/kernel/tracing
/bin/busybox mkdir -p $T
[ -e $T/tracing_on ] || /bin/busybox mount -t tracefs tracefs $T
echo 0 > $T/tracing_on; echo nop > $T/current_tracer; echo mono > $T/trace_clock; echo 16384 > $T/buffer_size_kb; echo 0 > $T/events/enable
for f in PROBES; do echo "p:px_$f $f" >> $T/kprobe_events; echo "r:rx_$f $f" >> $T/kprobe_events; done 2> /output/diag-probes.stderr
cat $T/kprobe_events > /output/diag-probes
/bin/busybox mkdir -p $T/instances/resolve
for e in $T/events/kprobes/*/; do n=${e%/}; n=${n##*/}; echo 1 > $T/instances/resolve/events/kprobes/$n/enable; done 2>>/output/diag-probes.stderr
""".replace('PROBES',PROBES)
DIAG=r"""snap(){ for t in /proc/[0-9]*/task/[0-9]*; do p=${t#/proc/}; p=${p%%/*}; read c < $t/comm || continue; echo "${t##*/} $p $c $(cat $t/cgroup 2>/dev/null)"; done; }
T=/sys/kernel/tracing
echo > $T/instances/resolve/trace
cat /proc/schedstat > $o/schedstat-start
cat /proc/softirqs > $o/softirqs-start
( /bin/busybox sleep 12
snap > $o/map-before
cat /proc/schedstat > $o/schedstat-before
cat /proc/interrupts > $o/interrupts-trace-before
echo > $T/trace
for e in EVENTS; do echo 1 > $T/events/$e/enable; done
echo 1 > $T/tracing_on
/bin/busybox sleep 1
echo 0 > $T/tracing_on
for e in EVENTS; do echo 0 > $T/events/$e/enable; done
cat /proc/interrupts > $o/interrupts-trace-after
cat /proc/schedstat > $o/schedstat-after
snap > $o/map-after
/bin/busybox gzip -1 < $T/trace > $o/window.trace.gz
for s in $T/per_cpu/cpu*/stats; do echo $s; cat $s; done > $o/trace-stats
echo > $T/trace ) &
""".replace('EVENTS',EVENTS)
DIAG_END=r"""cat /proc/schedstat > $o/schedstat-end
cat /proc/softirqs > $o/softirqs-end
cat $T/instances/resolve/trace > $o/resolve.trace
"""
GROUPS=dict(pg='postgres-point-read',redis='redis-wakeup',nginx='nginx-wakeup')

def window_body(pg_warm,pg_timed,ng_warm,ng_timed,rd_warm,rd_timed,diag=False):
    o=lambda s:s.replace('/output/','$o/')
    root='echo 0 > /sys/fs/cgroup/cgroup.procs\n'
    stamp=lambda n:'cat /proc/interrupts > $o/interrupts-'+n+'\ncat /proc/uptime > $o/time-'+n+'\n'
    timed_pg=o(pg_timed).replace('--log-prefix=/tmp/pgbench','--log-prefix=/tmp/${w}-pgbench')
    round_=o(rd_timed).replace('-t set,get','-t $op').replace('-n 1000000','-n '+str(ROUND))
    round_=round_.replace('$o/redis.csv','$o/redis-$op-$i.csv').replace('$o/redis.stderr','$o/redis-$op-$i.stderr')
    assert '$op' in round_ and '-$i.csv' in round_ and '-$i.stderr' in round_ and str(ROUND) in round_
    return f'''w=$1
o=/output/$w
[ "$2" = root-first ] && echo 0 > /sys/fs/cgroup/cgroup.procs
mkdir -p $o
redis-cli -h 127.0.0.1 -p 6379 FLUSHDB SYNC > $o/redis-flush.txt 2>$o/redis-flush.stderr
grep -qx OK $o/redis-flush.txt || echo 1 > $o/flush.bad
cat /proc/self/cgroup > $o/control-cgroup
( {root}{o(pg_warm)} ) & a=$!
( {root}{o(ng_warm)} ) & b=$!
( {root}{o(rd_warm)} ) & c=$!
wait $a; wait $b; wait $c
cat /proc/stat > $o/stat-start
{stamp('start')}{DIAG if diag else ''}( /bin/busybox sleep 15
{pg.SNAPSHOT}) > $o/client-cgroups 2>&1 &
( {root}cat /proc/self/cgroup > $o/pg-client-cgroup
{timed_pg}
echo $? > $o/database.rc
{stamp('pg-end')}) & a=$!
( {root}cat /proc/self/cgroup > $o/nginx-client-cgroup
{o(ng_timed).replace('-d30s','-d'+str(SECONDS)+'s')}
echo $? > $o/nginx.rc
{stamp('nginx-end')}) & b=$!
( {root}cat /proc/self/cgroup > $o/redis-client-cgroup
rc=0
redis-cli -h 127.0.0.1 -p 6379 INFO commandstats > $o/redis-stats-before
read up _ < /proc/uptime
end=$(( ${{up%.*}} + {SECONDS} ))
i=0
while :; do
  read now _ < /proc/uptime
  [ "${{now%.*}}" -ge "$end" ] && break
  i=$((i+1))
  for op in set get; do
    {round_} || rc=1
  done
done
echo $rc > $o/redis.rc
echo $i > $o/redis.rounds
redis-cli -h 127.0.0.1 -p 6379 INFO commandstats > $o/redis-stats-after
{stamp('redis-end')}) & c=$!
wait $a; wait $b; wait $c
cat /proc/stat > $o/stat-end
{DIAG_END if diag else ''}for log in /tmp/${{w}}-pgbench.*; do
 name=${{log##*/}}
 cp "$log" "$o/${{name#${{w}}-}}"
done
echo done > $o/done
'''

def prepare(a):
    files=application_files(Path('/workspaces/store/apps/static'),('nginx','redis','database'),'postgres')
    a.out.mkdir(parents=True,exist_ok=True)
    _,text=base.prepare(SECONDS)
    begin=text.index('pgbench --random-seed=42');end=text.index('cat /tmp/pg/data/postmaster.pid')
    setup=text[:begin];lines=text[begin:end].splitlines()
    pg_warm=lines[0];pg_timed=next(l for l in lines if '--log-prefix=' in l)
    pg_stop=text[end:].replace('for log in /tmp/pgbench.*; do cp "$log" /output/; done','')
    ng=pg.service_parts('nginx');rd=pg.service_parts('redis')
    setup+='mkdir -p /sys/fs/cgroup/nginx-wakeup /sys/fs/cgroup/redis-wakeup\n'+ng[0]+rd[0]
    setup+='cat /proc/self/cgroup > /output/client-cgroup\n'
    if a.diag:setup+=DIAG_SETUP
    for g in GROUPS.values():
        setup+=f'for pid in $(cat /sys/fs/cgroup/{g}/cgroup.procs); do echo "$pid"; cat /proc/$pid/cgroup; done > /output/{g}-cgroups\n'
    body=a.out/'win.sh';body.write_text(window_body(pg_warm,pg_timed,ng[1],ng[2],rd[1],rd[2],a.diag))
    subprocess.run(['sh','-n',str(body)],check=True);files['win.sh']=body
    used={key for w in a.windows for key,_ in SPECS[w][0]}
    for key,package in (('dq',a.direct),('pl',a.placement),('af',a.affine)):
        if key not in used:continue
        files.update({f'sw-{key}/{n}':Path(p) for n,p in json.loads((package/'files.json').read_text()).items()})
    loader=pg.HOME/'llvm-bpf/bin/image-link';files['usr/local/bin/image-link']=loader
    files.update(pg.runtime_dependencies({'usr/local/bin/image-link':loader},()))
    IL='/usr/local/bin/image-link'
    def link(window,key,cgroup,inner):
        scope=' --cgroup /sys/fs/cgroup/'+GROUPS[cgroup] if cgroup else ''
        return f'{IL} --result /output/{window}/pub-{key}-{cgroup or "machine"}.json --jit-metadata{scope} /sw-{key}/image.tsv -- {inner}'
    def stage_of(w):
        links,root_first=SPECS[w];command=f'/bin/sh /win.sh {w}'+(' root-first' if root_first else '')
        for key,cgroup in reversed(links):command=link(w,key,cgroup,command)
        return command
    stage={w:stage_of(w) for w in a.windows}
    script=setup+'\nmkdir -p /sys/fs/bpf '+' '.join('/output/'+w for w in a.windows)+'\n/bin/busybox mount -t bpf bpf /sys/fs/bpf\n'
    script+='echo CASE_REALTIME_START > /dev/console\ncat /proc/uptime > /output/time-zero\nset +e\n'
    for w in a.windows:
        script+=stage[w]+f' > /output/{w}/loader.stdout 2> /output/{w}/loader.stderr\necho $? > /output/{w}/launch.rc\n'
    script+='echo CASE_REALTIME_END > /dev/console\nset -e\n'
    script+=rd[3].splitlines()[0]+'\n'+ng[3].splitlines()[0]+'\n'+pg_stop+'\n'
    subprocess.run(['sh','-n'],input=script,text=True,check=True)
    for path in files.values():path.stat()
    (a.out/'launch-prepared.sh').write_text(script)
    return files,script

def parse_redis(raw):
    ops={}
    for op in ('set','get'):
        rounds=[];i=1
        while True:
            text=read(raw,f'redis-{op}-{i}.csv')
            if not text:break
            row=next(r for r in csv.DictReader(text.splitlines()) if r['test'].strip('"')==op.upper())
            rounds.append(dict(rps=float(row['rps']),p50=float(row['p50_latency_ms']),p99=float(row['p99_latency_ms'])));i+=1
        before=pg.command_stats(read(raw,'redis-stats-before'),op);after=pg.command_stats(read(raw,'redis-stats-after'),op)
        calls=int(after['calls'])-int(before['calls'])
        failed=int(after['failed_calls'])-int(before['failed_calls'])+int(after['rejected_calls'])-int(before['rejected_calls'])
        n=len(rounds);t=sum(ROUND/r['rps'] for r in rounds)
        ops[op]=dict(requests=calls,rate=n*ROUND/t if t else None,p50_ms=sum(r['p50'] for r in rounds)/n if n else None,
                     p99_ms=sum(r['p99'] for r in rounds)/n if n else None,p99_max_ms=max((r['p99'] for r in rounds),default=None),
                     rounds=n,errors=failed,rc=read(raw,'redis.rc').strip())
    return ops

def steal(raw,name):
    for line in read(raw,name).splitlines():
        if line.startswith('cpu '):
            v=[int(x) for x in line.split()[1:]];return v[7] if len(v)>7 else None

def window_services(a,w,zero):
    """Per-service rows of one window, with its raw folder, start and per-service end times."""
    raw=a.out/'run'/w
    folder=a.out/'metrics'/w;folder.mkdir(parents=True,exist_ok=True)
    link=folder/'run'
    if not link.exists():link.symlink_to(raw.resolve(),target_is_directory=True)
    start=uptime(raw,'time-start');ends={s:uptime(raw,'time-'+s+'-end') for s in ('pg','nginx','redis')}
    before=interrupts(read(raw,'interrupts-start'))
    services=[]
    p=base.report(folder)
    services.append(dict(service='postgres',operation='SELECT',requests=p['transactions'],rate=p['tps'],p50_ms=p['p50_ms'],p99_ms=p['p99_ms'],errors=(p['failed_transactions'] or 0)+p['malformed_log_rows'],rc=p['benchmark_rc'],end='pg'))
    n=pg.nginx_metrics(raw)
    services.append(dict(service='nginx',operation='HTTP',requests=n['requests'],rate=n['rate'],p50_ms=n['p50_ms'],p99_ms=n['p99_ms'],errors=n['errors'],rc=n['command_rc'],end='nginx'))
    for op,r in parse_redis(raw).items():
        services.append(dict(service='redis',operation=op.upper(),requests=r['requests'],rate=r['rate'],p50_ms=r['p50_ms'],p99_ms=r['p99_ms'],p99_max_ms=r['p99_max_ms'],errors=r['errors'],rc=r['rc'],rounds=r['rounds'],end='redis'))
    for s in services:
        after=interrupts(read(raw,'interrupts-'+s['end']+'-end'))
        for name in ('CAL','RES'):
            d=after[name]-before[name];s[name.lower()+'_delta']=d;s[name.lower()+'_per_request']=d/s['requests'] if s['requests'] else None
        s['window']=w;s['seconds']=ends[s['end']]-start
    return services,raw,start,ends

def report(a):
    rows=[];windows={};zero=uptime(a.out/'run','time-zero')
    for w in a.windows:
        services,raw,start,ends=window_services(a,w,zero)
        rows+=services
        pubs={}
        for key,cgroup in SPECS[w][0]:
            text=read(raw,'pub-'+key+'-'+(cgroup or 'machine')+'.json')
            if text:
                j=json.loads(text)
                pubs[key+'-'+(cgroup or 'machine')]=dict(linked=j.get('linked_entries'),restored=j.get('restored_entries'),publication_error=j.get('publication_error'),restoration_error=j.get('restoration_error'),loaded=j.get('loaded_programs'),returncode=j.get('returncode'))
        windows[w]=dict(client_snapshot=pg.client_cgroups(raw),launch_rc=read(raw,'launch.rc').strip(),publications=pubs,
                        loader_lines=[l for l in read(raw,'loader.stdout').splitlines() if l.split('\t')[0] in ('linked','restored','publish','detach')],
                        loader_stderr=read(raw,'loader.stderr')[-400:],redis_flush_bad=bool(read(raw,'flush.bad')),
                        clients=dict(pg=read(raw,'pg-client-cgroup').strip(),nginx=read(raw,'nginx-client-cgroup').strip(),redis=read(raw,'redis-client-cgroup').strip()),
                        steal_ticks=(steal(raw,'stat-end') or 0)-(steal(raw,'stat-start') or 0),
                        guest_start=start,guest_end=max(ends.values()),
                        host=host_window(a,start-zero,max(ends.values())-zero))
    result=dict(rows=rows,windows=windows,launch_rc=read(a.out/'run','launch.rc').strip(),contention=json.loads((a.out/'contention.json').read_text()))
    (a.out/'concurrent-result.json').write_text(json.dumps(result,indent=2)+'\n')
    cols=list(dict.fromkeys(k for r in rows for k in r))
    with (a.out/'concurrent-metrics.csv').open('w',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=cols,lineterminator='\n');wr.writeheader();wr.writerows(rows)
    print(json.dumps(result),flush=True)
    return all(r['rc']=='0' and r['errors']==0 and r['requests']>0 for r in rows) and all(v['launch_rc']=='0' for v in windows.values()) and all(pg.clients_root(v['client_snapshot']) for v in windows.values())

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tree',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--direct',type=Path);p.add_argument('--placement',type=Path);p.add_argument('--affine',type=Path)
    p.add_argument('--windows',default='abcd',help='letters of SPECS, in run order');p.add_argument('--diag',action='store_true',help='add the tracefs window, process map and probes to every window')
    p.add_argument('--prepare-only',action='store_true');p.add_argument('--summarize',action='store_true')
    a=p.parse_args();a.windows=list(a.windows)
    if a.summarize:
        if not report(a):raise SystemExit(1)
        return
    files,script=prepare(a)
    if a.prepare_only:
        print(json.dumps(dict(guest=False,files=len(files),shell_rc=0)));return
    base.execute(a.tree,a.out,'native',dict(host_cpus=[0,1,2,3],threads=4,guest_memory_mib=2048),400,files,script,sampled=False,timeout_seconds=900)
    if not report(a):raise SystemExit(1)

if __name__=='__main__':main()
