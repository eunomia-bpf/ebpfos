"""Untimed application checks, then the shared four-window application runner."""
import argparse
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
from types import SimpleNamespace
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT))
spec=importlib.util.spec_from_file_location('fair_apps',ROOT/'experiments/usecases/pg-point-read/ext4_together.py')
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared)
from runtime.link.live_entries import require_live_entries
from runtime.link.image import retired_init_text
CHECK=r'''set +e
out=/output/$1
mkdir -p $out
( pgbench -n -M prepared -c4 -j4 -t5 -f /correctness.sql -h 127.0.0.1 -U postgres postgres > $out/postgres.txt 2>$out/postgres.stderr ) & p=$!
( n=0; bad=0
for i in $(seq 1 20); do
  /bin/busybox wget -q -O /tmp/http-check http://127.0.0.1:8080/ 2>>$out/nginx.stderr
  rc=$?; n=$((n+1)); [ "$rc" = 0 ] && /bin/busybox cmp /tmp/http-check /tmp/ref/index.html || bad=$((bad+1))
done
echo "$n $bad" > $out/nginx-counts
[ "$bad" = 0 ] ) & n=$!
( count=0; bad=0
value=$(/bin/busybox head -c 256 /dev/zero | /bin/busybox tr '\000' x)
for i in $(seq 1 20); do
  answer=$(redis-cli -h 127.0.0.1 -p 6379 SET "fair-$i" "$value" 2>>$out/redis.stderr)
  rc=$?; count=$((count+1)); [ "$rc" = 0 ] && [ "$answer" = OK ] || bad=$((bad+1))
  answer=$(redis-cli -h 127.0.0.1 -p 6379 GET "fair-$i" 2>>$out/redis.stderr)
  rc=$?; count=$((count+1)); [ "$rc" = 0 ] && [ "$answer" = "$value" ] || bad=$((bad+1))
done
echo "$count $bad" > $out/redis-counts
[ "$bad" = 0 ] ) & r=$!
wait $p; a=$?; echo $a > $out/postgres.rc
wait $n; b=$?; echo $b > $out/nginx.rc
wait $r; c=$?; echo $c > $out/redis.rc
pg_amcheck --install-missing --heapallindexed --parent-check -h 127.0.0.1 -U postgres postgres > $out/pg-check.txt 2>$out/pg-check.stderr
d=$?; echo $d > $out/pg-check.rc
[ "$a$b$c$d" = 0000 ]
'''


def correctness_script(a,files):
    # Reuse the same service setup as the timed runner; omit its client windows.
    _,text=shared.base.prepare(1)
    start=text.index('pgbench --random-seed=42');end=text.index('cat /tmp/pg/data/postmaster.pid')
    place=lambda t:re.sub(r'/tmp/pg(?!bench)','/data/pg',t)
    setup=place(text[:start])
    mark='/bin/busybox mkdir -p /sys/fs/cgroup\n'
    setup=setup.replace(mark,'/bin/busybox mkdir -p /data\n/bin/busybox mount -t ext4 /dev/vda /data\n'+mark,1)
    ng=shared.pg.service_parts('nginx');rd=shared.pg.service_parts('redis')
    setup+='mkdir -p /sys/fs/cgroup/nginx-wakeup /sys/fs/cgroup/redis-wakeup /sys/fs/bpf /tmp/ref\n'
    setup+=ng[0].replace('/tmp/nginx','/data/nginx')+rd[0].replace('/tmp/redis','/data/redis')
    setup+='/bin/busybox cp /data/nginx/html/index.html /tmp/ref/index.html\n/bin/busybox mount -t bpf bpf /sys/fs/bpf\n'
    sql=a.out/'correctness.sql';sql.write_text('SELECT 1 / (count(*) = 100000)::integer FROM pgbench_accounts;\n')
    files['correctness.sql']=sql
    path=a.out/'check-all.sh';path.write_text(CHECK);files['check-all.sh']=path
    subprocess.run(['sh','-n',str(path)],check=True)
    body='''
echo CASE_REALTIME_START > /dev/console
set +e
/bin/sh /check-all.sh before
echo $? > /output/before.rc
/bin/busybox dmesg > /output/dmesg-before
/usr/local/bin/image-link --result /output/publication.json --jit-metadata /switch/image.tsv -- /bin/sh /check-all.sh global > /output/publication.stdout 2>/output/publication.stderr
echo $? > /output/loader.rc
/bin/sh /check-all.sh restored
echo $? > /output/restored.rc
/bin/busybox dmesg > /output/dmesg-after
for group in postgres-point-read nginx-wakeup redis-wakeup; do
 cat /sys/fs/cgroup/$group/cgroup.procs > /output/$group-pids
done
echo CASE_REALTIME_END > /dev/console
set -e
'''
    stop=place(text[end:]).replace('for log in /tmp/pgbench.*; do cp "$log" /output/; done','')
    return setup+body+rd[3].splitlines()[0]+'\n'+ng[3].splitlines()[0].replace('/tmp/nginx','/data/nginx')+'\n'+stop+'\n'


def correctness_report(a):
    run=a.out/'run'
    read=lambda name:shared.pg.read(run,name).strip()
    rounds={}
    for window in ('before','global','restored'):
        counts={name:read(window+'/'+name+'-counts').split() for name in ('postgres','nginx','redis')}
        pgtext=read(window+'/postgres.txt')
        done=re.search(r'number of transactions actually processed:\s*(\d+)',pgtext)
        failed=re.search(r'number of failed transactions:\s*(\d+)',pgtext)
        counts['postgres']=[done[1],failed[1]] if done and failed else []
        rounds[window]=dict(counts=counts,client_rc={n:read(window+'/'+n+'.rc') for n in counts},
                            pg_amcheck_rc=read(window+'/pg-check.rc'))
    pub=shared.jread(run,'publication.json')
    serial=(a.out/'serial.log').read_text(errors='replace')
    warnings=[l for l in serial.splitlines() if re.search(r'\b(?:WARNING:|BUG:|Oops:)',l)]
    clients=all(r['pg_amcheck_rc']=='0' and all(v=='0' for v in r['client_rc'].values())
                and all(len(c)==2 and int(c[0])>0 and c[1]=='0' for c in r['counts'].values()) for r in rounds.values())
    publication=bool(pub and pub.get('publication_error')==0 and pub.get('restoration_error')==0
        and pub.get('linked_entries',0)>0 and pub.get('linked_entries')==pub.get('restored_entries')
        and pub.get('linked_operations')==pub.get('restored_operations'))
    result=dict(rounds=rounds,publication=pub,loader_rc=read('loader.rc'),launch_rc=read('launch.rc'),
                serial_warnings=warnings,selected_service='nginx',selected_cgroup='/sys/fs/cgroup/nginx-wakeup',
                ready_for_cohort=clients and publication and read('loader.rc')=='0' and read('launch.rc')=='0' and not warnings,
                runtime_note='Trusted/compat isolation does not establish static verification; loaded tiers are in the publication receipt.')
    (a.out/'correctness-result.json').write_text(json.dumps(result,indent=2)+'\n')
    shown={k:v for k,v in result.items() if k!='publication'}
    shown['publication']={k:pub.get(k) for k in ('returncode','linked_entries','restored_entries','linked_operations','restored_operations','publication_attempted','publication_error','restoration_error','loaded_programs')} if pub else None
    print(json.dumps(shown),flush=True)
    return result['ready_for_cohort']


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('phase',choices=('correctness','cohort'))
    p.add_argument('--prepare-only',action='store_true')
    p.add_argument('--summarize',action='store_true')
    p.add_argument('--out',type=Path)
    args=p.parse_args()
    cfg=json.loads((HERE/'config.json').read_text());tree=Path(cfg['tree'])
    a=SimpleNamespace(tree=tree,out=args.out or (Path(cfg['correctness_raw']) if args.phase=='correctness' else Path(cfg['raw'])/args.phase),
        package=Path(cfg['component_raw'])/'package',
        dependency=tree/'raw/case4-map-create-register-abi-20261123/native',
        disk=tree/'inputs/workloads/compilation/workload-data.ext4',
        applications=Path('/workspaces/store/apps/static'),seconds=40)
    original_live=shared.live_package
    def live_package(a):
        entries=json.loads((a.package/'entries.json').read_text())
        require_live_entries([e['target'] for e in entries if e.get('text_target',True)
            and not retired_init_text(e.get('source_sections',[]))],a.tree/'inputs/native.vmlinux',a.tree/'inputs/linked-ir.opt.yaml')
        mapped=original_live(a)
        # The shared ext4 runner terminates empty tables with a newline; the
        # loader's operations parser treats that as a row. Preserve zero rows.
        operations=Path(mapped['operations.tsv'])
        if not operations.read_text().strip():operations.write_text('')
        return mapped
    shared.live_package=live_package
    original_script=shared.guest_script
    if args.phase=='correctness':
        shared.guest_script=correctness_script
    else:
        def cohort_script(a,files):
            return original_script(a,files).replace('ext4/upstream-native-2470','fair/v7.2-frozen-8384aa133a')
        shared.guest_script=cohort_script
    if args.summarize:
        ok=correctness_report(a) if args.phase=='correctness' else shared.report(a)
        if not ok:raise SystemExit(1)
        return
    files,script=shared.prepare(a)
    if args.prepare_only:
        print(json.dumps(dict(guest=False,phase=args.phase,files=len(files),shell_rc=0,
            live_entries=json.loads((a.out/'live-entries.json').read_text())['refused'])))
        return
    if args.phase=='cohort':
        check=json.loads((Path(cfg['correctness_raw'])/'correctness-result.json').read_text())
        if not check['ready_for_cohort']:raise RuntimeError('Recorded correctness checks are not complete')
    extra=[o.replace('readonly=on','snapshot=on') for o in shared.disk_args(a.disk)]
    with (a.out/'serial.log').open('wb') as serial:
        shared.execute(a.tree,a.out,'native',dict(host_cpus=[0,1,2,3],threads=4,
            guest_memory_mib=2048,extra_qemu_args=extra),a.seconds if args.phase=='cohort' else 0,
            files,script,sampled=False,timeout_seconds=2400,
            serial_observer=lambda process,data:serial.write(data))
    ok=correctness_report(a) if args.phase=='correctness' else shared.report(a)
    if args.phase=='cohort':
        result=json.loads((a.out/'ext4-result.json').read_text())
        serial=(a.out/'serial.log').read_text(errors='replace')
        result['serial_warnings']=[l for l in serial.splitlines() if re.search(r'\b(?:WARNING:|BUG:|Oops:)',l)]
        result['runtime_note']='Trusted/compat isolation does not establish static verification; loaded tiers are in the publication receipt.'
        (a.out/'fair-result.json').write_text(json.dumps(result,indent=2)+'\n')
        (a.out/'fair-metrics.csv').write_text((a.out/'ext4-metrics.csv').read_text())
    if not ok:raise SystemExit(1)

if __name__=='__main__':main()
