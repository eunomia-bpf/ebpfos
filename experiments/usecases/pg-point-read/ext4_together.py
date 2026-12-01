"""PostgreSQL, Redis and nginx at once on ext4 files of their own, four windows in one boot.

Windows: a Native ext4; b the upstream ext4 package published machine-wide; c the same package
selected only for the HTTP service's cgroup; d Native ext4 again. One loaded graph, one selection
per window (tools/eval/composition/controller.py --global-then-cgroup). Each window runs the
together.py window script (5 s warmup, 40 s measurement, all three clients at once) when the
controller's begin marker for that window appears.
Files: PostgreSQL /data/pg (TPC-B-like, prepared, c16/j4), nginx /data/nginx (4 KB page, error log),
Redis /data/redis (append-only file, everysec), all on the canonical ext4 data disk (snapshot).
The package is the recorded 842-entry ext4 package with the entries live_entries.py refuses removed
from image.tsv (live-entries.json lists them).
"""
import argparse,csv,gzip,importlib.util,json,re,shlex,subprocess,sys
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2];sys.path.insert(0,str(ROOT))
spec=importlib.util.spec_from_file_location('together',HERE/'together.py')
tg=importlib.util.module_from_spec(spec);spec.loader.exec_module(tg)
pg,base=tg.pg,tg.pg.base
from tools.eval.workloads.applications import SETUP,application_files,python_runtime_files,runtime_dependencies
from tools.eval.workloads.compilation import disk_args
from tools.eval.workloads.realtime import execute
from tools.toolchain import HOME
from runtime.link.image import retired_init_text
from runtime.link.live_entries import refused_entries
case=import_module('tools.eval.workloads.application_cases')
LETTERS='abcd'
WARM=5;MARGIN=25
CHECK=r'''w=$1
o=/output/$w
/bin/busybox cmp /tmp/ref/index.html /data/nginx/html/index.html > $o/nginx-bytes.txt 2>&1
echo $? > $o/nginx-bytes.rc
n=0;bad=0
for k in $(redis-cli -h 127.0.0.1 -p 6379 --scan --count 1000 | /bin/busybox head -n 50); do
  redis-cli -h 127.0.0.1 -p 6379 GET "$k" > /tmp/rv
  n=$((n+1)); /bin/busybox cmp -s /tmp/rv /tmp/ref/redis-value || { bad=$((bad+1)); [ -e $o/redis-mismatch ] || { /bin/busybox head -c 300 /tmp/rv > $o/redis-mismatch; echo "$k" > $o/redis-mismatch-key; }; }
done
echo "$n $bad" > $o/redis-values.txt
redis-cli -h 127.0.0.1 -p 6379 DBSIZE > $o/redis-dbsize.txt
pg_amcheck --install-missing --heapallindexed --parent-check -h 127.0.0.1 -U postgres postgres > $o/pg-check.txt 2>$o/pg-check.stderr
echo $? > $o/pg-check.rc
'''

def live_package(a):
    """The recorded package with the entries live_entries.py refuses removed; the check's result is kept."""
    entries=json.loads((a.package/'entries.json').read_text())
    targets=sorted({e['target'] for e in entries if e.get('text_target',True) and not retired_init_text(e.get('source_sections',[]))})
    image=a.tree/'inputs/native.vmlinux'
    refused=refused_entries(targets,image,image.with_name('linked-ir.opt.yaml'))
    rows=(a.package/'image.tsv').read_text().splitlines()
    kept=[r for r in rows if r.split('\t')[1] not in refused]
    objects={r.split('\t')[0] for r in rows}-{r.split('\t')[0] for r in kept}
    folder=a.out/'package';folder.mkdir(parents=True,exist_ok=True)
    names={n:Path(p) for n,p in json.loads((a.package/'files.json').read_text()).items()}
    # the three tables name objects; a row of a removed object goes with it (column of the object: image 0, operations 0, functions 1)
    counts={}
    for name,column,table in (('image.tsv',0,kept),('operations.tsv',0,None),('functions.tsv',1,None)):
        if table is None:
            lines=(a.package/name).read_text().splitlines()
            table=[l for l in lines if l.split('\t')[column] not in objects];counts[name]=len(lines)-len(table)
        (folder/name).write_text('\n'.join(table)+'\n');names[name]=folder/name
    (a.out/'live-entries.json').write_text(json.dumps(dict(package=str(a.package),image=str(image),entries=len(rows),text_targets=len(targets),
        refused=len(refused),accepted=len(targets)-len(refused),rows_kept=len(kept),rows_removed=len(rows)-len(kept),removed_objects=len(objects),other_rows_removed=counts,reasons=refused),indent=1)+'\n')
    return names

def guest_script(a,files):
    tg.SECONDS=a.seconds
    _,text=base.prepare(a.seconds)
    begin=text.index('pgbench --random-seed=42');end=text.index('cat /tmp/pg/data/postmaster.pid')
    place=lambda t:re.sub(r'/tmp/pg(?!bench)','/data/pg',t).replace(' -S -c16',' -c16')
    setup=place(text[:begin]);lines=text[begin:end].splitlines()
    pg_warm=place(lines[0]);pg_timed=place(next(l for l in lines if '--log-prefix=' in l))
    pg_stop=place(text[end:].replace('for log in /tmp/pgbench.*; do cp "$log" /output/; done',''))
    mark='/bin/busybox mkdir -p /sys/fs/cgroup\n'
    assert setup.count(mark)==1
    setup=setup.replace(mark,'/bin/busybox mkdir -p /data\n/bin/busybox mount -t ext4 /dev/vda /data\n'+mark)
    ng=pg.service_parts('nginx');rd=pg.service_parts('redis')
    nginx=ng[0].replace('/tmp/nginx','/data/nginx')
    redis=rd[0].replace('/tmp/redis','/data/redis');assert '--appendonly no' in redis
    redis=redis.replace('--appendonly no','--appendonly yes --appendfsync everysec')
    setup+='mkdir -p /sys/fs/cgroup/nginx-wakeup /sys/fs/cgroup/redis-wakeup /sys/fs/bpf /tmp/ref /data/nginx /data/redis\n'
    setup+='/bin/busybox dd if=/dev/zero of=/tmp/ref/index.html bs=4096 count=1 2>/dev/null\n'
    setup+='/bin/busybox head -c 256 /dev/zero | /bin/busybox tr "\\000" x > /tmp/ref/redis-value\necho >> /tmp/ref/redis-value\n'
    setup+=nginx+redis+'/bin/busybox mount -t bpf bpf /sys/fs/bpf\n'
    win=a.out/'win.sh';win.write_text(tg.window_body(pg_warm,pg_timed,ng[1],ng[2],rd[1],rd[2]))
    chk=a.out/'check.sh';chk.write_text(CHECK)
    for f in (win,chk):subprocess.run(['sh','-n',str(f)],check=True)
    files['win.sh']=win;files['check.sh']=chk
    seconds=WARM+a.seconds+MARGIN
    control=('/image-link --result /output/tx-1-1.json --jit-metadata /switch/image.tsv -- /usr/bin/python3.12 /segment-control.py '
        '--entry-segments --global-then-cgroup --library /libcomponent.so --bpftool /usr/local/bin/bpftool '
        '--selection-cgroup /sys/fs/cgroup/nginx-wakeup --bootstrap-receipt /output/tx-1-1.json --bootstrap-plan /switch/image.tsv '
        f'--switches 3 --segment-seconds {seconds} --switch-markers --record-update-memory --marker /output/markers.txt '
        '--result /output/segment-controller.json --ready-file /output/ready --go-file /output/go '
        '--retain-stored-addresses --retained-version ext4/upstream-native-2470 --retention-result /output/retained-version.json')
    script=setup+'\nmkdir -p '+' '.join('/output/'+w for w in LETTERS)+'''
echo CASE_REALTIME_START > /dev/console
cat /proc/uptime > /output/time-zero
set +e
'''+control.replace('/image-link ','/usr/local/bin/image-link ',1)+''' > /output/link-1-1.log 2>&1 &
loader=$!
while [ ! -e /output/ready ] && kill -0 $loader 2>/dev/null; do /bin/busybox sleep .05; done
touch /output/go
'''
    for i,w in enumerate(LETTERS):
        script+=(f'until grep -q "^CS2_SEGMENT begin {i} " /output/markers.txt 2>/dev/null; do kill -0 $loader 2>/dev/null || {{ echo 1 > /output/{w}/no-begin; break; }}; /bin/busybox sleep .05; done\n'
                 f'[ -e /output/{w}/no-begin ] || {{ /bin/sh /win.sh {w} > /output/{w}/win.stdout 2> /output/{w}/win.stderr; echo $? > /output/{w}/launch.rc\n'
                 f'grep -q "^CS2_SEGMENT end {i} " /output/markers.txt && echo 1 > /output/{w}/ended-before-window-finished\n'
                 f'/bin/sh /check.sh {w}; }}\n')
    script+='wait $loader\necho $? > /output/loader.rc\ncp /output/markers.txt /output/markers-final.txt\necho CASE_REALTIME_END > /dev/console\nset -e\n'
    script+=rd[3].splitlines()[0]+'\n'+ng[3].splitlines()[0].replace('/tmp/nginx','/data/nginx')+'\n'+pg_stop+'\n'
    return script

def prepare(a):
    a.out.mkdir(parents=True,exist_ok=True)
    files=application_files(a.applications,('nginx','redis','database'),'postgres',postgres_tools=('pg_amcheck',));files.update(python_runtime_files())
    files.update({'segment-control.py':ROOT/'tools/eval/composition/controller.py','libcomponent.so':HOME/'llvm-bpf/bin/libcomponent.so',
        'usr/local/bin/image-link':HOME/'llvm-bpf/bin/image-link','usr/local/bin/bpftool':a.tree/'build/tools/bpf/bpftool/bpftool'})
    files.update(runtime_dependencies({k:v for k,v in files.items() if k.endswith('.so') or k.endswith('/image-link') or k.endswith('/bpftool')},()))
    files.update({'switch/'+n:p for n,p in live_package(a).items()})
    script=guest_script(a,files)
    script=case.with_map_create_version(SimpleNamespace(map_create_package=a.dependency),a.out,files,script)
    subprocess.run(['bash','-n'],input=script,text=True,check=True)
    for path in files.values():Path(path).stat()
    (a.out/'launch-prepared.sh').write_text(script)
    return files,script

def jread(raw,name):
    text=pg.read(raw,name);return json.loads(text) if text.strip() else None

def report(a):
    rows=[];windows={};zero=tg.uptime(a.out/'run','time-zero')
    for w in LETTERS:
        services,raw,start,ends=tg.window_services(a,w,zero)
        for s in services:s['variant']=dict(a='image',b='global',c='scoped to nginx cgroup',d='image')[w]
        rows+=services
        redis=pg.read(raw,'redis-values.txt').split()
        windows[w]=dict(launch_rc=pg.read(raw,'launch.rc').strip(),nginx_bytes_rc=pg.read(raw,'nginx-bytes.rc').strip(),redis_values_checked_bad=redis,
            redis_dbsize=pg.read(raw,'redis-dbsize.txt').strip(),pg_check_rc=pg.read(raw,'pg-check.rc').strip(),pg_check_stderr=pg.read(raw,'pg-check.stderr')[-300:],
            ended_before_window_finished=bool(pg.read(raw,'ended-before-window-finished')),guest_start=start,guest_end=max(ends.values()),
            host=pg.host_window(a,start-zero,max(ends.values())-zero))
    run=a.out/'run'
    result=dict(rows=rows,windows=windows,loader_rc=pg.read(run,'loader.rc').strip(),launch_rc=pg.read(run,'launch.rc').strip(),
        publication=jread(run,'tx-1-1.json'),controller=jread(run,'segment-controller.json'),retained=jread(run,'retained-version.json'),
        markers=[l for l in pg.read(run,'markers-final.txt').splitlines() if l.startswith('CS2_')],
        live_entries={k:v for k,v in json.loads((a.out/'live-entries.json').read_text()).items() if k!='reasons'},
        contention=json.loads((a.out/'contention.json').read_text()))
    (a.out/'ext4-result.json').write_text(json.dumps(result,indent=2)+'\n')
    cols=list(dict.fromkeys(k for r in rows for k in r))
    with (a.out/'ext4-metrics.csv').open('w',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=cols,lineterminator='\n');wr.writeheader();wr.writerows(rows)
    print(json.dumps(result),flush=True)
    return result['loader_rc']=='0' and all(r['rc']=='0' and r['errors']==0 and r['requests']>0 for r in rows)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('tree','out','package','dependency','disk','applications'):p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--seconds',type=int,default=40,help='measured seconds per window');p.add_argument('--prepare-only',action='store_true');p.add_argument('--summarize',action='store_true')
    a=p.parse_args()
    if a.summarize:
        if not report(a):raise SystemExit(1)
        return
    files,script=prepare(a)
    if a.prepare_only:
        print(json.dumps(dict(guest=False,files=len(files),shell_rc=0,live_entries=json.loads((a.out/'live-entries.json').read_text())['refused'])));return
    extra=[o.replace('readonly=on','snapshot=on') for o in disk_args(a.disk)]
    execute(a.tree,a.out,'native',dict(host_cpus=[0,1,2,3],threads=4,guest_memory_mib=2048,extra_qemu_args=extra),a.seconds,files,script,sampled=False,timeout_seconds=2400)
    if not report(a):raise SystemExit(1)

if __name__=='__main__':main()
