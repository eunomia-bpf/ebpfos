"""PostgreSQL, Redis and nginx at once in one guest: four wakeup windows in one boot.

Windows: a Native; b each service's own version in its own cgroup
(direct queueing -> PostgreSQL, placement -> Redis, restricted wake_affine ->
nginx); c direct queueing machine-wide; d placement machine-wide. Each
publication is restored when its image-link exits, before the next window.
Clients run in their own service's cgroup in every window.
"""
import argparse,csv,importlib.util,json,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('pg_run',HERE/'run.py')
pg=importlib.util.module_from_spec(spec);spec.loader.exec_module(pg)
base,read,interrupts=pg.base,pg.read,pg.interrupts
from tools.eval.workloads.applications import application_files
SECONDS=40;ROUND=20000
WINDOWS=('a','b','c','d')
GROUPS=dict(pg='postgres-point-read',redis='redis-wakeup',nginx='nginx-wakeup')

def window_body(pg_warm,pg_timed,ng_warm,ng_timed,rd_warm,rd_timed):
    o=lambda s:s.replace('/output/','$o/')
    join=lambda g:'echo 0 > /sys/fs/cgroup/'+GROUPS[g]+'/cgroup.procs\n'
    stamp=lambda n:'cat /proc/interrupts > $o/interrupts-'+n+'\ncat /proc/uptime > $o/time-'+n+'\n'
    timed_pg=o(pg_timed).replace('--log-prefix=/tmp/pgbench','--log-prefix=/tmp/${w}-pgbench')
    round_=o(rd_timed).replace('-t set,get','-t $op').replace('-n 1000000','-n '+str(ROUND))
    round_=round_.replace('$o/redis.csv','$o/redis-$op-$i.csv').replace('$o/redis.stderr','$o/redis-$op-$i.stderr')
    assert '$op' in round_ and '-$i.csv' in round_ and '-$i.stderr' in round_ and str(ROUND) in round_
    return f'''w=$1
o=/output/$w
mkdir -p $o
redis-cli -h 127.0.0.1 -p 6379 FLUSHDB SYNC > $o/redis-flush.txt 2>$o/redis-flush.stderr
grep -qx OK $o/redis-flush.txt || echo 1 > $o/flush.bad
cat /proc/self/cgroup > $o/control-cgroup
( {join('pg')}{o(pg_warm)} ) & a=$!
( {join('nginx')}{o(ng_warm)} ) & b=$!
( {join('redis')}{o(rd_warm)} ) & c=$!
wait $a; wait $b; wait $c
cat /proc/stat > $o/stat-start
{stamp('start')}( {join('pg')}cat /proc/self/cgroup > $o/pg-client-cgroup
{timed_pg}
echo $? > $o/database.rc
{stamp('pg-end')}) & a=$!
( {join('nginx')}cat /proc/self/cgroup > $o/nginx-client-cgroup
{o(ng_timed).replace('-d30s','-d'+str(SECONDS)+'s')}
echo $? > $o/nginx.rc
{stamp('nginx-end')}) & b=$!
( {join('redis')}cat /proc/self/cgroup > $o/redis-client-cgroup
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
for log in /tmp/${{w}}-pgbench.*; do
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
    for g in GROUPS.values():
        setup+=f'for pid in $(cat /sys/fs/cgroup/{g}/cgroup.procs); do echo "$pid"; cat /proc/$pid/cgroup; done > /output/{g}-cgroups\n'
    body=a.out/'win.sh';body.write_text(window_body(pg_warm,pg_timed,ng[1],ng[2],rd[1],rd[2]))
    subprocess.run(['sh','-n',str(body)],check=True);files['win.sh']=body
    for key,package in (('dq',a.direct),('pl',a.placement),('af',a.affine)):
        files.update({f'sw-{key}/{n}':Path(p) for n,p in json.loads((package/'files.json').read_text()).items()})
    loader=pg.HOME/'llvm-bpf/bin/image-link';files['usr/local/bin/image-link']=loader
    files.update(pg.runtime_dependencies({'usr/local/bin/image-link':loader},()))
    IL='/usr/local/bin/image-link --jit-metadata'
    def link(window,key,cgroup,inner):
        scope=' --cgroup /sys/fs/cgroup/'+GROUPS[cgroup] if cgroup else ''
        return f'{IL} --result /output/{window}/pub-{key}.json{scope} /sw-{key}/image.tsv -- {inner}'
    run=lambda w:f'/bin/sh /win.sh {w}'
    stage={
     'a':run('a'),
     'b':link('b','dq','pg',link('b','pl','redis',link('b','af','nginx',run('b')))),
     'c':link('c','dq',None,run('c')),
     'd':link('d','pl',None,run('d'))}
    script=setup+'\nmkdir -p /sys/fs/bpf '+' '.join('/output/'+w for w in WINDOWS)+'\n/bin/busybox mount -t bpf bpf /sys/fs/bpf\n'
    script+='echo CASE_REALTIME_START > /dev/console\ncat /proc/uptime > /output/time-zero\nset +e\n'
    for w in WINDOWS:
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

def host_window(a,start,end):
    """Host load1 max and summed vCPU runqueue wait between two offsets from the window start marker."""
    rows=[json.loads(l) for l in (a.out/'host-contention.jsonl').read_text().splitlines() if l.strip()]
    t0=rows[0]['monotonic_ns']
    sel=[r for r in rows if start<=(r['monotonic_ns']-t0)/1e9<=end]
    if len(sel)<2:return dict(load1_max=None,wait_ms=None,samples=len(sel))
    wait=lambda r:sum(v['schedstat'][1] for v in r['vcpus'])
    return dict(load1_max=max(float(r['loadavg'].split()[0]) for r in sel),wait_ms=(wait(sel[-1])-wait(sel[0]))/1e6,samples=len(sel),span_s=(sel[-1]['monotonic_ns']-sel[0]['monotonic_ns'])/1e9)

def uptime(raw,name):
    t=read(raw,name).split();return float(t[0]) if t else None

def steal(raw,name):
    for line in read(raw,name).splitlines():
        if line.startswith('cpu '):
            v=[int(x) for x in line.split()[1:]];return v[7] if len(v)>7 else None

def report(a):
    rows=[];windows={};zero=uptime(a.out/'run','time-zero')
    for w in WINDOWS:
        raw=a.out/'run'/w
        folder=a.out/'metrics'/w;folder.mkdir(parents=True,exist_ok=True)
        link=folder/'run'
        if not link.exists():link.symlink_to(raw.resolve(),target_is_directory=True)
        start=uptime(raw,'time-start');ends={s:uptime(raw,'time-'+s+'-end') for s in ('pg','nginx','redis')}
        before=interrupts(read(raw,'interrupts-start'))
        services=[]
        p=base.report(folder)
        services.append(dict(service='postgres',operation='SELECT',requests=p['transactions'],rate=p['tps'],p50_ms=p['p50_ms'],p99_ms=p['p99_ms'],errors=p['failed_transactions']+p['malformed_log_rows'],rc=p['benchmark_rc'],end='pg'))
        n=pg.nginx_metrics(raw)
        services.append(dict(service='nginx',operation='HTTP',requests=n['requests'],rate=n['rate'],p50_ms=n['p50_ms'],p99_ms=n['p99_ms'],errors=n['errors'],rc=n['command_rc'],end='nginx'))
        for op,r in parse_redis(raw).items():
            services.append(dict(service='redis',operation=op.upper(),requests=r['requests'],rate=r['rate'],p50_ms=r['p50_ms'],p99_ms=r['p99_ms'],p99_max_ms=r['p99_max_ms'],errors=r['errors'],rc=r['rc'],rounds=r['rounds'],end='redis'))
        for s in services:
            after=interrupts(read(raw,'interrupts-'+s['end']+'-end'))
            for name in ('CAL','RES'):
                d=after[name]-before[name];s[name.lower()+'_delta']=d;s[name.lower()+'_per_request']=d/s['requests'] if s['requests'] else None
            s['window']=w;s['seconds']=ends[s['end']]-start
        rows+=services
        pubs={}
        for key in ('dq','pl','af'):
            text=read(raw,'pub-'+key+'.json')
            if text:
                j=json.loads(text)
                pubs[key]=dict(linked=j.get('linked_entries'),restored=j.get('restored_entries'),publication_error=j.get('publication_error'),restoration_error=j.get('restoration_error'),loaded=j.get('loaded_programs'),returncode=j.get('returncode'))
        windows[w]=dict(launch_rc=read(raw,'launch.rc').strip(),publications=pubs,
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
    return all(r['rc']=='0' and r['errors']==0 and r['requests']>0 for r in rows) and all(v['launch_rc']=='0' for v in windows.values())

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tree',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--direct',type=Path,required=True);p.add_argument('--placement',type=Path,required=True);p.add_argument('--affine',type=Path,required=True)
    p.add_argument('--prepare-only',action='store_true');p.add_argument('--summarize',action='store_true')
    a=p.parse_args()
    if a.summarize:
        if not report(a):raise SystemExit(1)
        return
    files,script=prepare(a)
    if a.prepare_only:
        print(json.dumps(dict(guest=False,files=len(files),shell_rc=0)));return
    base.execute(a.tree,a.out,'native',dict(host_cpus=[0,1,2,3],threads=4,guest_memory_mib=2048),400,files,script,sampled=False,timeout_seconds=900)
    if not report(a):raise SystemExit(1)

if __name__=='__main__':main()
