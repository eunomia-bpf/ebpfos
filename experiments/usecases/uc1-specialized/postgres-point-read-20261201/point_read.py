"""PostgreSQL SELECT-only TCP profile using the shared Native guest runner."""
import argparse,csv,gzip,json,re,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT))
from tools.eval.workloads.applications import application_files,application_launch,count_executed
from tools.eval.workloads.realtime import execute


def prepare(seconds):
    files=application_files(Path('/workspaces/store/apps/static'),('database',),'postgres')
    script=application_launch(('database',),'postgres',5,seconds,1)
    script=script.replace('-n -M prepared -c16','-n -M prepared -S -c16')
    script=script.replace('-h /tmp/pg/socket','-h 127.0.0.1')
    scope='''/bin/busybox mkdir -p /sys/fs/cgroup
/bin/busybox mount -t cgroup2 none /sys/fs/cgroup
/bin/busybox mkdir -p /sys/fs/cgroup/postgres-point-read
echo 0 > /sys/fs/cgroup/postgres-point-read/cgroup.procs
'''
    script=script.replace('for app in initdb',scope+'for app in initdb',1)
    script=script.replace('pgbench -i','echo 0 > /sys/fs/cgroup/cgroup.procs\npgbench -i',1)
    timed=next(line for line in script.splitlines() if '--log-prefix=' in line)
    script=script.replace(timed,'echo CASE_REALTIME_START > /dev/console\n/bin/busybox cat /proc/uptime > /output/timed-start\nset +e\n'+timed+'\necho $? > /output/database.rc\nset -e\n/bin/busybox cat /proc/uptime > /output/timed-end\necho CASE_REALTIME_END > /dev/console')
    return files,script


def report(out):
    def read(name):
        p=out/'run'/(name+'.gz')
        return gzip.decompress(p.read_bytes()).decode() if p.exists() else ''
    text=read('database.txt');latencies=[];bad=0
    for p in (out/'run').glob('pgbench.*.gz'):
        with gzip.open(p,'rt') as stream:
            for line in stream:
                columns=line.split()
                if len(columns)>2 and columns[2].isdigit():latencies.append(int(columns[2])/1000)
                else:bad+=1
    latencies.sort()
    def number(pattern):
        found=re.findall(pattern,text,re.M)
        return float(found[-1]) if found else None
    result=dict(tps=number(r'^tps = ([\d.]+)'),transactions=number(r'number of transactions actually processed:\s*(\d+)'),failed_transactions=number(r'number of failed transactions:\s*(\d+)'),latency_samples=len(latencies),malformed_log_rows=bad,benchmark_rc=read('database.rc').strip(),launch_rc=read('launch.rc').strip(),done=read('done').strip(),stderr=read('database.stderr'),p50_ms=latencies[(50*len(latencies)+99)//100-1] if latencies else None,p99_ms=latencies[(99*len(latencies)+99)//100-1] if latencies else None)
    (out/'metrics.json').write_text(json.dumps(result,indent=2)+'\n');return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tree',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--prepare-only',action='store_true');p.add_argument('--seconds',type=int,default=30)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    files,script=prepare(a.seconds)
    subprocess.run(['sh','-n'],input=script,text=True,check=True)
    for source in files.values():source.stat()
    (a.out/'launch-prepared.sh').write_text(script)
    if a.prepare_only:
        print(json.dumps(dict(guest=False,image_build=False,files=len(files),cpus=4,memory_mib=2048,seconds=a.seconds,host_shell_rc=0)));return
    rips=execute(a.tree,a.out,'native',dict(host_cpus=[0,1,2,3],threads=4,guest_memory_mib=2048),a.seconds,files,script,sampled=True,timeout_seconds=240)
    result=report(a.out)
    sample=count_executed(a.tree,a.out,'native',rips,dict(interval_seconds=.01,window='timed SELECT-only TCP loopback',scope='QMP snapshots; samples are not calls or execution time'))
    transactions=result['transactions']
    rows=list(csv.DictReader((a.out/'executed-counts.csv').open()))
    for row in rows:row['samples_per_transaction']=int(row['samples'])/transactions if transactions else ''
    with (a.out/'profile.csv').open('w') as f:
        writer=csv.DictWriter(f,fieldnames=['function','samples','samples_per_transaction']);writer.writeheader();writer.writerows(rows)
    print(json.dumps(dict(metrics=result,sampling=sample)),flush=True)


if __name__=='__main__':main()
