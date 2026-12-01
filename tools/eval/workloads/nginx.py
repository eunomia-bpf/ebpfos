"""Receive-callback finite preflight and nginx HTTP five-pair cohort through the existing guest."""
import argparse,csv,gzip,io,json,re,shlex,statistics,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from tools.eval.workloads.applications import SETUP,NGINX,application_files,python_runtime_files,runtime_dependencies
from tools.eval.workloads.realtime import execute
from tools.toolchain import HOME
HERE=ROOT/'experiments/usecases/uc1-specialized/nginx-http-20261128'


def stage_packages(applications, service, packages, names, prefixes=(), downloads=(), plan_only=False):
 """Stage prebuilt application payloads in the existing canonical app base."""
 import shutil,tarfile,urllib.request
 if plan_only:
  print(json.dumps(dict(packages=packages,downloads=list(downloads),applications=str(applications),kernel_build=False)));return
 archive=applications/('_build/'+service+'-packages');archive.mkdir(parents=True,exist_ok=True)
 subprocess.run(['apt-get','download',*packages],cwd=archive,check=True)
 for url in downloads:
  target=archive/url.rsplit('/',1)[1]
  if not target.exists():urllib.request.urlretrieve(url,target)
 for package in sorted(archive.glob('*.deb')):
  producer=subprocess.Popen(['dpkg-deb','--fsys-tarfile',str(package)],stdout=subprocess.PIPE)
  with tarfile.open(fileobj=producer.stdout,mode='r|')as contents:
   for member in contents:
    name=member.name.removeprefix('./')
    selected=name in names or any(name.startswith(prefix)for prefix in prefixes)
    if not selected or not(member.isfile()or member.issym()):continue
    target=applications/name;target.parent.mkdir(parents=True,exist_ok=True)
    if member.issym():
     if not target.is_symlink():target.symlink_to(member.linkname)
    else:
     with contents.extractfile(member)as source,target.open('wb')as destination:shutil.copyfileobj(source,destination)
     target.chmod(member.mode)
  producer.wait()
  if producer.returncode:raise subprocess.CalledProcessError(producer.returncode,producer.args)
 print(json.dumps(dict(packages=[p.name for p in archive.glob('*.deb')],applications=str(applications),kernel_build=False)))


def prepare_apache(applications,plan_only=False):
 return stage_packages(applications,'apache2',['apache2-bin','libapr1t64','libaprutil1t64'],
  ['usr/sbin/apache2','usr/lib/apache2/modules/mod_mpm_event.so','usr/lib/apache2/modules/mod_authz_core.so','usr/lib/apache2/modules/mod_dir.so'],
  prefixes=('usr/lib/x86_64-linux-gnu/libapr',),plan_only=plan_only)


def prepare_memcached(applications,plan_only=False):
 return stage_packages(applications,'memcached',['memcached','libevent-2.1-7t64','libevent-core-2.1-7t64','libevent-extra-2.1-7t64','libevent-pthreads-2.1-7t64','libevent-openssl-2.1-7t64'],['usr/bin/memcached','usr/bin/memtier_benchmark'],
  prefixes=('usr/lib/x86_64-linux-gnu/libevent',),
  downloads=('https://github.com/redis/memtier_benchmark/releases/download/2.6.1/memtier-benchmark_2.6.1.noble_amd64.deb',),plan_only=plan_only)


def prepare_haproxy(applications,plan_only=False):
 return stage_packages(applications,'haproxy',['haproxy','haproxy-doc','liblua5.4-0','libpcre2-8-0','libssl3t64','libsystemd0','libcrypt1'],
  ['usr/sbin/haproxy'],prefixes=('usr/lib/x86_64-linux-gnu/','usr/share/doc/haproxy/'),plan_only=plan_only)


def prepare_bind(applications,plan_only=False):
 return stage_packages(applications,'bind9',['bind9','bind9-libs','bind9-utils','libcap2','libjson-c5','liblmdb0','libmaxminddb0','libnghttp2-14','libssl3t64','libsystemd0','libuv1t64','libxml2','libicu74','libgssapi-krb5-2'],
  ['usr/sbin/named','usr/bin/named-checkconf','usr/bin/named-checkzone'],prefixes=('usr/lib/x86_64-linux-gnu/',),plan_only=plan_only)


def prepare_unbound(applications,plan_only=False):
 return stage_packages(applications,'unbound',['unbound','dnsperf','libldns3t64','libevent-2.1-7t64','libhiredis1.1.0','libprotobuf-c1','libnghttp2-14','libssl3t64','libsystemd0','libpython3.12t64'],
  ['usr/sbin/unbound','usr/bin/dnsperf'],prefixes=('usr/lib/x86_64-linux-gnu/',),plan_only=plan_only)


def unbound_files(applications):
 files={'usr/sbin/unbound':applications/'usr/sbin/unbound','usr/bin/dnsperf':applications/'usr/bin/dnsperf'}
 # Like the Memcached payload, supply staged libraries before resolving their
 # transitive host dependencies; ldd's host default cannot see this app base.
 for prefix in ('libprotobuf-c','libldns','libhiredis','libnghttp2','libevent','libpython3.12','libssl','libcrypto','libsystemd'):
  files.update({str(p.relative_to(applications)):p for p in (applications/'usr/lib/x86_64-linux-gnu').glob(prefix+'*.so*')if p.is_file()})
 files.update(runtime_dependencies(files,((applications,''),)))
 return files


UNBOUND_SETUP="""
cat > /tmp/unbound.conf <<'CONF'
server:
 num-threads: 4
 interface: 127.0.0.1@5353
 do-ip6: no
 do-udp: no
 do-tcp: yes
 username: ""
 chroot: ""
 directory: /tmp
 pidfile: /tmp/unbound.pid
 use-syslog: no
 logfile: /output/unbound.log
 module-config: "iterator"
 local-zone: "benchmark.test." static
 local-data: "benchmark.test. 3600 IN A 192.0.2.7"
CONF
printf 'benchmark.test. A\n' > /tmp/dns-queries.txt
unbound -V > /output/unbound-version 2>&1
dnsperf -h > /output/dnsperf-help 2>&1 || :
$bb sh -c 'echo 0 > /sys/fs/cgroup/unbound/cgroup.procs; exec unbound -c /tmp/unbound.conf'
"""


def bind_files(applications):
 files={'usr/bin/dnsperf':applications/'usr/bin/dnsperf'}
 files.update({'usr/sbin/named':applications/'usr/sbin/named',
  'lib/x86_64-linux-gnu/libgcc_s.so.1':Path('/lib/x86_64-linux-gnu/libgcc_s.so.1')})
 for pattern in ('libldns.so*','libhiredis.so*','libevent*.so*','libprotobuf-c.so*','libnghttp2.so*','libssl.so*','libcrypto.so*','libsystemd.so*','libbind9-*.so*','libdns-*.so*','libirs-*.so*','libisc*.so*','libns-*.so*','libuv.so*','liblmdb.so*','libjson-c.so*','libmaxminddb.so*','libxml2.so*','libicu*.so*','libgssapi*.so*','libcap.so*'):
  for source in (applications/'usr/lib/x86_64-linux-gnu').glob(pattern):files[str(source.relative_to(applications))]=source
 return files|runtime_dependencies(files,((applications,''),))


def haproxy_files(applications):
 files={'usr/sbin/haproxy':applications/'usr/sbin/haproxy',
        'lib/x86_64-linux-gnu/libgcc_s.so.1':Path('/lib/x86_64-linux-gnu/libgcc_s.so.1')}
 for family in ('liblua5.4.so*','libpcre2-8.so*','libssl.so*','libcrypto.so*','libsystemd.so*','libcrypt.so*'):
  for source in (applications/'usr/lib/x86_64-linux-gnu').glob(family):files[str(source.relative_to(applications))]=source
 return files|runtime_dependencies(files,((applications,''),))


def apache_files(applications):
 files={'usr/sbin/apache2':applications/'usr/sbin/apache2',
        'lib/x86_64-linux-gnu/libgcc_s.so.1':Path('/lib/x86_64-linux-gnu/libgcc_s.so.1')}
 for folder,pattern in [('usr/lib/apache2/modules','*.so'),('usr/lib/x86_64-linux-gnu','libapr*')]:
  files.update({str(p.relative_to(applications)):p for p in (applications/folder).glob(pattern)if p.is_file()})
 files.update(runtime_dependencies(files,((applications,''),)))
 return files


def memcached_files(applications):
 files={'usr/bin/'+name:applications/('usr/bin/'+name)for name in ('memcached','memtier_benchmark')}
 files.update({str(p.relative_to(applications)):p for p in (applications/'usr/lib/x86_64-linux-gnu').glob('libevent*.so*')if p.is_file()})
 files['lib/x86_64-linux-gnu/libgcc_s.so.1']=Path('/lib/x86_64-linux-gnu/libgcc_s.so.1')
 files.update(runtime_dependencies(files,((applications,''),)))
 return files


MEMCACHED_SETUP="""
mkdir -p /tmp/nginx/html
/bin/busybox dd if=/dev/zero bs=256 count=1 2>/dev/null | /bin/busybox tr '\\000' x > /tmp/nginx/html/index.html
memcached -V > /output/memcached-version
memtier_benchmark --version > /output/memtier-version
$bb sh -c 'echo 0 > /sys/fs/cgroup/memcached/cgroup.procs; exec memcached -u root -l 127.0.0.1 -p 11211 -t 4 -m 64 -d -P /tmp/memcached.pid'
/usr/bin/python3.12 /guest-run.py seed setup memcached > /output/memcached-seed.stdout 2>/output/memcached-seed.stderr
"""


APACHE_SETUP="""
echo 'nobody:x:65534:65534:nobody:/nonexistent:/bin/false' >> /etc/passwd
echo 'nogroup:x:65534:' >> /etc/group
mkdir -p /tmp/nginx/html /tmp/nginx/logs
/bin/busybox dd if=/dev/zero of=/tmp/nginx/html/index.html bs=4096 count=1 2>/dev/null
cat > /tmp/apache.conf <<'CONF'
ServerRoot /tmp/nginx
DefaultRuntimeDir /tmp/nginx
PidFile /tmp/nginx/nginx.pid
Listen 127.0.0.1:8080
ServerName 127.0.0.1
LoadModule mpm_event_module /usr/lib/apache2/modules/mod_mpm_event.so
LoadModule authz_core_module /usr/lib/apache2/modules/mod_authz_core.so
LoadModule dir_module /usr/lib/apache2/modules/mod_dir.so
DirectoryIndex index.html
User nobody
Group nogroup
DocumentRoot /tmp/nginx/html
ErrorLog /output/apache-error.log
KeepAlive On
MaxKeepAliveRequests 0
KeepAliveTimeout 3600
<Directory /tmp/nginx/html>
 Require all granted
</Directory>
CONF
/usr/sbin/apache2 -v > /output/apache-version
$bb sh -c 'echo 0 > /sys/fs/cgroup/apache/cgroup.procs; exec /usr/sbin/apache2 -f /tmp/apache.conf -k start'
"""

BIND_SETUP="""
$bb mkdir -p /tmp/bind
cat > /tmp/bind/zone <<'ZONE'
$TTL 3600
@ IN SOA ns.benchmark.test. hostmaster.benchmark.test. (1 3600 600 86400 3600)
@ IN NS ns.benchmark.test.
@ IN A 192.0.2.7
ns IN A 127.0.0.1
ZONE
cat > /tmp/bind/named.conf <<'CONF'
options {
 directory "/tmp/bind";
 listen-on port 5353 { 127.0.0.1; };
 listen-on-v6 { none; };
 recursion no;
 dnssec-validation no;
 pid-file "/tmp/bind.pid";
 session-keyfile "/tmp/bind/session.key";
};
controls {};
zone "benchmark.test" { type master; file "/tmp/bind/zone"; notify no; allow-transfer { none; }; };
CONF
printf 'benchmark.test. A\n' > /tmp/dns-queries.txt
/usr/sbin/named -V > /output/bind-version
$bb sh -c 'echo 0 > /sys/fs/cgroup/bind/cgroup.procs; exec /usr/sbin/named -g -u root -n 4 -c /tmp/bind/named.conf' > /output/bind.stdout 2>/output/bind.stderr &
/usr/bin/python3.12 - <<'READY'
import socket,time
end=time.monotonic()+5
while True:
 try:socket.create_connection(("127.0.0.1",5353),timeout=1).close();break
 except OSError:
  if time.monotonic()>=end:raise
  time.sleep(.05)
READY
"""

HAPROXY_SETUP=NGINX.split('wrk --latency',1)[0].replace('/tmp/nginx/','/tmp/backend-nginx/').replace('127.0.0.1:8080','127.0.0.1:18080')+"""
cat > /tmp/haproxy.conf <<'CONF'
global
 nbthread 4
defaults
 mode tcp
 timeout connect 5s
 timeout client 60s
 timeout server 60s
frontend relay
 bind 127.0.0.1:8080
 default_backend origin
backend origin
 server origin 127.0.0.1:18080
CONF
/usr/sbin/haproxy -vv > /output/haproxy-version
/usr/sbin/haproxy -c -f /tmp/haproxy.conf > /output/haproxy-config-check 2>&1
$bb sh -c 'echo 0 > /sys/fs/cgroup/haproxy/cgroup.procs; exec /usr/sbin/haproxy -db -f /tmp/haproxy.conf' > /output/haproxy.stdout 2>/output/haproxy.stderr &
echo $! > /tmp/haproxy.pid
/usr/bin/python3.12 - <<'READY'
import socket,time
end=time.monotonic()+5
while True:
 try:socket.create_connection(("127.0.0.1",8080),timeout=1).close();break
 except OSError:
  if time.monotonic()>=end:raise
  time.sleep(.05)
READY
"""

def prepare(a,arm,out):
 out.mkdir(parents=True,exist_ok=True)
 files=application_files(Path('/workspaces/store/apps/static'),('nginx',),'postgres')
 if a.server=='apache':files.update(apache_files(Path('/workspaces/store/apps/static')))
 if a.server=='memcached':files.update(memcached_files(Path('/workspaces/store/apps/static')))
 if a.server=='unbound':files.update(unbound_files(Path('/workspaces/store/apps/static')))
 if a.server=='bind':files.update(bind_files(Path('/workspaces/store/apps/static')))
 if a.server=='haproxy':
  files.update(haproxy_files(Path('/workspaces/store/apps/static')))
  files['haproxy_guest.py']=ROOT/'experiments/usecases/uc1-specialized/haproxy-tcp-20261130/haproxy_guest.py'
 files.update(python_runtime_files());files['guest-run.py']=HERE/'guest-run.py';files['guest_http.py']=HERE/'guest-http.py'
 files['redis_bpf.py']=ROOT/'tools/eval/workloads/tcp_receive_guest.py'
 if a.trace:files['stall_trace.py']=ROOT/'experiments/usecases/uc1-specialized/dns-stall-20261201/stall_trace.py'
 if arm=='candidate':
  files.update({'switch/'+name:Path(path) for name,path in json.loads((a.package/'files.json').read_text()).items()})
  loader=HOME/'llvm-bpf/bin/image-link';files['usr/local/bin/image-link']=loader
  files.update(runtime_dependencies({'usr/local/bin/image-link':loader},()))
 mode='sweep' if a.sweep else 'preflight' if a.preflight else 'cohort'
 run='/usr/bin/python3.12 /guest-run.py '+arm+' '+mode+(' request-classes'if a.request_classes else'')+(' '+a.server if a.server!='nginx'else'')
 if a.memcached_mix:run+=' '+shlex.quote('memcached-mix='+a.memcached_mix)
 run+=' connections=%d peer=%d seconds=%d trace=%s interval=%d batch=%d'%(a.connections,a.peer,a.seconds,a.trace or '0',a.interval,a.batch)
 if arm=='candidate':
  tiers={row.split('\t')[3] for row in (a.package/'image.tsv').read_text().splitlines()}
  normal_option='--load-verified-tiers ' if 'verified' in tiers and tiers<={'verified','trusted'} else ''
  run='/usr/local/bin/image-link --result /output/publication.json --jit-metadata '+normal_option+'--cgroup /sys/fs/cgroup/nginx /switch/image.tsv -- '+run
 config=NGINX.split('wrk --latency',1)[0].replace('nginx -p /tmp/nginx/ -c /tmp/nginx/nginx.conf\n',"$bb sh -c 'echo 0 > /sys/fs/cgroup/nginx/cgroup.procs; exec nginx -p /tmp/nginx/ -c /tmp/nginx/nginx.conf'\n")
 if a.server in ('apache','memcached','unbound','haproxy','bind'):
  neighbour=NGINX.split('wrk --latency',1)[0].replace('/tmp/nginx/','/tmp/peer-nginx/').replace('127.0.0.1:8080','127.0.0.1:8081')
  config={'apache':APACHE_SETUP,'memcached':MEMCACHED_SETUP,'unbound':UNBOUND_SETUP,'haproxy':HAPROXY_SETUP,'bind':BIND_SETUP}[a.server]+neighbour
 if a.request_classes:
  config+="/usr/bin/python3.12 -c 'from pathlib import Path; Path(\"/tmp/nginx/html/other.dat\").write_bytes(bytes(range(256))*32)'\n"
 script=SETUP+"""
set -eu
bb=/bin/busybox
$bb mkdir -p /sys/fs/cgroup /sys/fs/bpf
$bb mount -t cgroup2 none /sys/fs/cgroup
$bb mount -t bpf bpf /sys/fs/bpf
$bb mkdir -p /sys/fs/cgroup/nginx
"""+config+"""
wrk --latency -t4 -c32 -d5s http://127.0.0.1:8080/ > /output/nginx-warm.txt 2>/output/nginx-warm.stderr
$bb cat /sys/fs/cgroup/nginx/cgroup.procs > /output/nginx-pids
for pid in $($bb cat /output/nginx-pids); do $bb cat /proc/$pid/cgroup; done > /output/nginx-cgroups
set +e
"""+run+" > /output/controller.stdout 2>/output/controller.stderr\n"+"""
status=$?
echo "$status" > /output/controller.rc
nginx -p /tmp/nginx/ -c /tmp/nginx/nginx.conf -s quit > /output/outer-shutdown.stdout 2>/output/outer-shutdown.stderr || :
$bb dmesg > /output/dmesg
echo "$status" > /output/complete
exit "$status"
"""
 if a.request_classes:
  warm='wrk --latency -t4 -c32 -d5s http://127.0.0.1:8080/ > /output/nginx-warm.txt 2>/output/nginx-warm.stderr'
  script=script.replace(warm,'wrk --latency -t2 -c16 -d5s http://127.0.0.1:8080/ > /output/nginx-warm.txt 2>/output/nginx-warm.stderr &\nwarm_selected=$!\nwrk --latency -t2 -c16 -d5s http://127.0.0.1:8080/other.dat > /output/nginx-other-warm.txt 2>/output/nginx-other-warm.stderr &\nwarm_other=$!\nwait "$warm_selected"\nwait "$warm_other"')
  quit='nginx -p /tmp/nginx/ -c /tmp/nginx/nginx.conf -s quit > /output/outer-shutdown.stdout 2>/output/outer-shutdown.stderr || :'
  script=script.replace(quit,'/usr/bin/python3.12 /guest-run.py after-restore > /output/after-withdraw.stdout 2>/output/after-withdraw.stderr\npost_status=$?\nif [ "$post_status" -ne 0 ]; then status=$post_status; fi')
 if a.server in ('apache','memcached','unbound','haproxy','bind'):
  script=script.replace('/sys/fs/cgroup/nginx','/sys/fs/cgroup/'+a.server)
  if a.server in ('memcached','unbound','bind'):
   script=script.replace('wrk --latency -t4 -c32 -d5s http://127.0.0.1:8080/ > /output/nginx-warm.txt 2>/output/nginx-warm.stderr',
       '/usr/bin/python3.12 /guest-run.py warm setup '+a.server+' > /output/nginx-warm.txt 2>/output/nginx-warm.stderr',1)
  quit=('/usr/sbin/apache2 -f /tmp/apache.conf -k graceful-stop'if a.server=='apache'else'if [ -r /tmp/memcached.pid ]; then $bb kill -TERM $($bb cat /tmp/memcached.pid); fi')
  script=script.replace('nginx -p /tmp/nginx/ -c /tmp/nginx/nginx.conf -s quit > /output/outer-shutdown.stdout 2>/output/outer-shutdown.stderr || :',
      ('/bin/busybox kill -TERM $($bb cat /tmp/'+a.server+'.pid)'if a.server in ('haproxy','bind')else quit if a.server!='unbound'else'if [ -r /tmp/unbound.pid ]; then $bb kill -TERM $($bb cat /tmp/unbound.pid); fi')+' > /output/outer-shutdown.stdout 2>/output/outer-shutdown.stderr || :\n'+
      '$bb cat /proc/$($bb cat /tmp/peer-nginx/nginx.pid)/cgroup > /output/peer-cgroup 2>/output/peer-cgroup.stderr || :\n'+
      'nginx -p /tmp/peer-nginx/ -c /tmp/peer-nginx/nginx.conf -s quit')
 if a.server=='haproxy':
  script=script.replace('nginx -p /tmp/peer-nginx/ -c /tmp/peer-nginx/nginx.conf -s quit',
   'nginx -p /tmp/peer-nginx/ -c /tmp/peer-nginx/nginx.conf -s quit\n$bb cat /proc/$($bb cat /tmp/backend-nginx/nginx.pid)/cgroup > /output/backend-cgroup\nnginx -p /tmp/backend-nginx/ -c /tmp/backend-nginx/nginx.conf -s quit')
 subprocess.run(['sh','-n'],input=script,text=True,check=True)
 (out/'launch.sh').write_text(script)
 (out/'prepared.json').write_text(json.dumps(dict(arm=arm,service=a.server,preflight=a.preflight,request_classes=a.request_classes,memcached_mix=a.memcached_mix,tree=str(a.tree),package=str(a.package) if arm=='candidate' else None,guest_memory_mib=2048,cpus=4,host_cpus=[0,1,2,3],files={k:str(v) for k,v in files.items()}),indent=2)+'\n')
 return files,script

def read(out,name):
 p=out/'run'/(name+'.gz');return gzip.open(p,'rt').read() if p.exists() else None

def run_arm(a,arm,out):
 files,script=prepare(a,arm,out)
 if a.prepare_only:return dict(arm=arm,status='prepared')
 row=dict(arm=arm,service=a.server,memcached_mix=a.memcached_mix,expected_entries=6 if a.server=='haproxy' else 3 if a.memcached_mix else 2,out=str(out),preflight=a.preflight,package=str(a.package)if arm=='candidate'else None)
 try:
  execute(a.tree,out,'native',dict(host_cpus=[0,1,2,3],threads=4,guest_memory_mib=2048,reserve_mib=10*1024),30,files,script,timeout_seconds=600)
  data=read(out,'http-result.json');row['result']=json.loads(data) if data else None
  sweep=read(out,'sweep-result.json');row['sweep']=json.loads(sweep) if sweep else None
  pub=read(out,'publication.json');row['publication']=json.loads(pub) if pub else None
  row['controller_rc']=read(out,'controller.rc');row['complete']=read(out,'complete')
  if a.server in ('memcached','unbound','bind')and row['result']and not a.preflight:
   row['http_rps']=row['result'].get('service_rps');row['http_p99_ms']=row['result'].get('service_p99_ms')
   row['http_p50_ms']=row['result'].get('service_p50_ms')
   if a.server in ('bind','unbound'):
    row['latency_percentile_bounds_ms']=row['result'].get('latency_percentile_bounds_ms')
    row['dns_failures']={k:row['result'].get(k)for k in ['queries_lost','queries_interrupted','response_codes','response_code_counts']}
  text=read(out,'nginx.txt')
  if text:
   rps=re.search(r'Requests/sec:\s+([\d.]+)',text);tail=re.search(r'^\s*99%\s+([\d.]+)(us|ms|s)',text,re.M)
   if rps:row['http_rps']=float(rps[1])
   if tail:row['http_p99_ms']=float(tail[1])*{'us':.001,'ms':1,'s':1000}[tail[2]]
   median=re.search(r'^\s*50%\s+([\d.]+)(us|ms|s)',text,re.M)
   if median:row['http_p50_ms']=float(median[1])*{'us':.001,'ms':1,'s':1000}[median[2]]
   row['http_failures']={name:int(value)for name,value in re.findall(r'(connect|read|write|timeout) (\d+)',text)}
   for name in ['connect','read','write','timeout']:row['http_failures'].setdefault(name,0)
   status=re.search(r'Non-2xx or 3xx responses:\s*(\d+)',text)
   row['http_failures']['http_status']=int(status[1])if status else 0
   row['socket_errors']=re.findall(r'Socket errors:.*',text);row['http_errors']=re.findall(r'Non-2xx or 3xx responses:.*',text)
  other=read(out,'nginx-other.txt')
  if other:
   rps=re.search(r'Requests/sec:\s+([\d.]+)',other);tail=re.search(r'^\s*99%\s+([\d.]+)(us|ms|s)',other,re.M)
   if rps:row['other_http_rps']=float(rps[1])
   if tail:row['other_http_p99_ms']=float(tail[1])*{'us':.001,'ms':1,'s':1000}[tail[2]]
   median=re.search(r'^\s*50%\s+([\d.]+)(us|ms|s)',other,re.M)
   if median:row['other_http_p50_ms']=float(median[1])*{'us':.001,'ms':1,'s':1000}[median[2]]
   row['other_socket_errors']=re.findall(r'Socket errors:.*',other);row['other_http_errors']=re.findall(r'Non-2xx or 3xx responses:.*',other)
  peer=read(out,'nginx-peer.txt')
  if peer:
   rps=re.search(r'Requests/sec:\s+([\d.]+)',peer);tail=re.search(r'^\s*99%\s+([\d.]+)(us|ms|s)',peer,re.M)
   if rps:row['peer_http_rps']=float(rps[1])
   if tail:row['peer_http_p99_ms']=float(tail[1])*{'us':.001,'ms':1,'s':1000}[tail[2]]
   median=re.search(r'^\s*50%\s+([\d.]+)(us|ms|s)',peer,re.M)
   if median:row['peer_http_p50_ms']=float(median[1])*{'us':.001,'ms':1,'s':1000}[median[2]]
   row['peer_http_failures']={name:int(value)for name,value in re.findall(r'(connect|read|write|timeout) (\d+)',peer)}
   for name in ['connect','read','write','timeout']:row['peer_http_failures'].setdefault(name,0)
   status=re.search(r'Non-2xx or 3xx responses:\s*(\d+)',peer)
   row['peer_http_failures']['http_status']=int(status[1])if status else 0
  row['contention']=json.loads((out/'contention.json').read_text()) if (out/'contention.json').exists() else None
  row['shutdown_drain']=json.loads(read(out,'shutdown-drain.json') or 'null')
  row['remaining_socket_entries']=(row.get('result') or {}).get('shutdown_drain',{}).get('socket_entries')
 except Exception as e:
  import traceback
  row['execution_error']=repr(e)
  (out/'execution-error.txt').write_text(traceback.format_exc())
 (out/'result.json').write_text(json.dumps(row,indent=2)+'\n')
 print(json.dumps({k:row.get(k) for k in ['arm','out','http_rps','http_p99_ms','execution_error']}),flush=True)
 return row

def valid(row):
 r=row.get('result') or {}
 if (row.get('controller_rc') or '').strip()!='0' or r.get('returncode')!=0 or r.get('integrity_mismatches')!=0:return False
 if r.get('request_classes') and row.get('other_http_rps') is None:return False
 if row.get('arm')=='candidate':
  p=row.get('publication') or {}
  if p.get('returncode')!=0 or p.get('publication_error')!=0 or p.get('restoration_error')!=0:return False
  expected=row.get('expected_entries',2)
  if p.get('linked_entries')!=expected or p.get('restored_entries')!=expected:return False
  if sum(p.get('loaded_programs',{}).values())!=expected:return False
 if r.get('shutdown_returncode')!=0 or row.get('remaining_socket_entries')!=0 or r.get('shutdown_drain',{}).get('running_pids')!=[]:return False
 return bool(r.get('preflight')) or row.get('http_rps') is not None

def main():
 import argparse,statistics
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--server',choices=('nginx','apache','memcached','unbound','haproxy','bind'),default='nginx');p.add_argument('--prepare-bind',action='store_true');p.add_argument('--prepare-haproxy',action='store_true');p.add_argument('--prepare-unbound',action='store_true');p.add_argument('--prepare-apache',action='store_true');p.add_argument('--prepare-memcached',action='store_true');p.add_argument('--tree',type=Path,required=True);p.add_argument('--package',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 p.add_argument('--memcached-mix',help='official memtier SET:GET ratio with monotonic template invalidation')
 p.add_argument('--request-classes',action='store_true',help='compare selected and other HTTP classes with the same total4threads/32connections');p.add_argument('--resume',action='store_true',help='resume uncompleted arms only after an explicitly recorded named bug');p.add_argument('--arm',choices=['control','candidate'],default='candidate');p.add_argument('--connections',type=int,default=32,help='client connections of the measured service (wrk -c; memtier 4 threads x connections/4)');p.add_argument('--peer',action='store_true',help='run the peer nginx wrk load (4 threads, 32 connections) in the measured window');p.add_argument('--seconds',type=int,default=30,help='measured window of the DNS client');p.add_argument('--interval',type=int,default=0,help='DNSperf per-interval status lines (-S seconds), diagnostic');p.add_argument('--trace',choices=['poll','reset'],help='DNS diagnostic: tracefs capture from the client start to the first receiver poll timeout (poll) or the first TCP reset or retransmission (reset)');p.add_argument('--batch',action='store_true',help='DNS diagnostic: DNSperf runs SCHED_BATCH');p.add_argument('--pairs',type=int,default=5);p.add_argument('--sweep',action='store_true',help='Native-only client concurrency sweep of the measured service alone');p.add_argument('--preflight',action='store_true');p.add_argument('--cohort',action='store_true');p.add_argument('--prepare-only',action='store_true');a=p.parse_args()
 if a.prepare_bind:return prepare_bind(Path('/workspaces/store/apps/static'),a.prepare_only)
 if a.prepare_haproxy:return prepare_haproxy(Path('/workspaces/store/apps/static'),a.prepare_only)
 if a.prepare_unbound:return prepare_unbound(Path('/workspaces/store/apps/static'),a.prepare_only)
 if a.prepare_memcached:return prepare_memcached(Path('/workspaces/store/apps/static'),a.prepare_only)
 if a.prepare_apache:return prepare_apache(Path('/workspaces/store/apps/static'),a.prepare_only)
 if a.sweep:
  row=run_arm(a,'control',a.out)
  if not a.prepare_only and not row.get('sweep'):raise SystemExit(1)
  return
 if not a.cohort:
  row=run_arm(a,a.arm,a.out)
  if not a.prepare_only and not valid(row):raise SystemExit(1)
  return
 rows=[];pairs=[];a.out.mkdir(parents=True,exist_ok=True)
 retained=json.loads((a.out/'arms.json').read_text()) if a.resume and (a.out/'arms.json').exists() else []
 for pair in range(a.pairs):
  order=['control','candidate'] if pair%2==0 else ['candidate','control'];arms={}
  for arm in order:
   prior=next((x for x in retained if x.get('pair')==pair and x['arm']==arm and valid(x) and (arm=='control' or (x.get('package')==str(a.package) and x.get('remaining_socket_entries')==0))),None)
   if prior is not None:
    row=prior
   else:
    out=a.out/('pair-%02d-%s'%(pair,arm));retry=0
    while out.exists():
     if not a.resume:raise FileExistsError(out)
     retry+=1;out=a.out/('pair-%02d-%s-closure%d'%(pair,arm,retry))
    row=run_arm(a,arm,out)
   row['pair']=pair;rows.append(row);arms[arm]=row
   (a.out/'arms.json').write_text(json.dumps(rows,indent=2)+'\n')
  c,u=arms['candidate'],arms['control']
  pairs.append(dict(pair=pair,valid=valid(c) and valid(u),throughput_delta=c['http_rps']-u['http_rps'] if 'http_rps' in c and 'http_rps' in u else None,p99_delta_ms=c['http_p99_ms']-u['http_p99_ms'] if c.get('http_p99_ms') is not None and u.get('http_p99_ms') is not None else None,other_throughput_delta=c['other_http_rps']-u['other_http_rps'] if 'other_http_rps' in c and 'other_http_rps' in u else None,other_p99_delta_ms=c['other_http_p99_ms']-u['other_http_p99_ms'] if 'other_http_p99_ms' in c and 'other_http_p99_ms' in u else None))
 complete=all(x['valid'] for x in pairs)
 r=dict(pairs=pairs,complete=complete,median_throughput_delta=statistics.median(x['throughput_delta'] for x in pairs) if complete else None,median_p99_delta_ms=statistics.median(x['p99_delta_ms'] for x in pairs) if complete and all(x['p99_delta_ms'] is not None for x in pairs) else None)
 if a.request_classes:
  r['median_other_throughput_delta']=statistics.median(x['other_throughput_delta']for x in pairs)if complete else None
  r['median_other_p99_delta_ms']=statistics.median(x['other_p99_delta_ms']for x in pairs)if complete else None
 r['service']=a.server;r['memcached_mix']=a.memcached_mix
 (a.out/'cohort-result.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
 if not complete:raise SystemExit(1)
if __name__=='__main__':main()
