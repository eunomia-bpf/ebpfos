"""Collect this directory's arm runs into results.csv (read-only over raw outputs)."""
import csv,gzip,json,re,sys,tarfile
from pathlib import Path
RAW=Path('/workspaces/store/trees/edit-loop-native/raw/usecase-applications')
G=Path('/workspaces/.agent-state/claude-sub/GVISOR')
runs=[('native-out USECASE with reproducers','1463','20261124-will-case5-native-out-selftests-r2'),
      ('gvisor','1540','20261125-will-case5-gvisor-01'),('vm-stock','1545','20261125-will-case5-vm-stock-01'),
      ('native-control','1548','20261125-will-case5-native-control-01')]
log=G/'driver.log'
for line in (log.read_text().splitlines() if log.exists() else []):
    m=re.match(r'(\S+) (\d+) job=(\d+)',line)
    if m:runs.append((m[1],m[3],f'20261125-will-case5-{m[1]}-{m[2]}'))
fields=['arm','job','run','status','nginx_rps','nginx_p99_ms','nginx_timeouts','peer_rps','peer_p99_ms','peer_timeouts',
        'pg_tps','pg_p99_ms','container_processes','container_rss_kib','qemu_peak_rss_kib','file_bytes_equal','launch_rc','host_load1_max','host_window_s','host_vcpu_runqueue_wait_ms','guest_steal_fraction']
rows=[]
for arm,job,run in runs:
    d=RAW/run;row=dict(arm=arm,job=job,run=run)
    if not (d/'switch-metrics.json.gz').exists():row['status']='no-metrics';rows.append(row);continue
    m=json.load(gzip.open(d/'switch-metrics.json.gz'))['metrics']
    tf=tarfile.open(d/'run-output.tar.gz')
    def read(name):
        try:return tf.extractfile('./'+name).read().decode()
        except Exception:return ''
    rss={}
    for pid,comm,rest in re.findall(r'(\d+) \(([^)]*)\) (\S(?: -?\d+){21})',read('container-descendants')):
        if comm!='busybox':rss[pid]=int(rest.split()[21])*4
    files=json.loads(read('container-files.json') or '{}')
    row.update(status='ok',nginx_rps=m['nginx.requests']['value'],nginx_p99_ms=m['nginx.p99']['value'],
        nginx_timeouts=m['nginx.requests']['errors'].get('timeouts'),peer_rps=m['peer.requests']['value'],
        peer_p99_ms=m['peer.p99']['value'],peer_timeouts=m['peer.requests']['errors'].get('timeouts'),
        pg_tps=m['postgres.transactions']['value'],pg_p99_ms=m['postgres.p99']['value'],
        container_processes=len(rss),container_rss_kib=sum(rss.values()),
        qemu_peak_rss_kib=json.load(gzip.open(d/'run-memory.json.gz')).get('peak_rss_kib'),
        file_bytes_equal=files.get('bytes_equal'),launch_rc=read('launch.rc').strip())
    c=json.load(open(d/'contention.json'))
    row.update(host_load1_max=c.get('host_load1_max'),host_window_s=round(c.get('host_window_seconds') or 0,1),
        host_vcpu_runqueue_wait_ms=round(c.get('host_vcpu_runqueue_wait_ms') or 0),
        guest_steal_fraction=round(c['guest_cpu_counters']['cpu']['steal_fraction'],3))
    rows.append(row)
with open(G/'results.csv','w',newline='') as stream:
    w=csv.DictWriter(stream,fieldnames=fields);w.writeheader();w.writerows(rows)
print(open(G/'results.csv').read())
