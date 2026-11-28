"""Two PostgreSQL process groups, one scoped retained upstream composition."""
import argparse,gzip,json,os,signal,subprocess,sys,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

def guest_main():
 out=Path('/output');clients=[];streams=[];loader=None;tail=None
 def servers():
  result={}
  for name in ('a','b'):
   pid=int(Path('/data/pg-'+name+'/data/postmaster.pid').read_text().splitlines()[0]);cg=Path('/sys/fs/cgroup/pg-'+name)
   result[name]=dict(postmaster_pid=pid,cgroup=Path(f'/proc/{pid}/cgroup').read_text(),cgroup_id=cg.stat().st_ino,members=(cg/'cgroup.procs').read_text().split())
  return result
 state=dict(servers_before=servers(),errors=[],bootstrap_scope='global before timed clients; restored before graph-ready; timed policy targets pg-a only')
 command=['/usr/local/bin/image-link','--result','/output/publication.json','--jit-metadata','/switch/image.tsv','--','/usr/bin/python3.12','/segment-control.py','--entry-segments','--library','/libcomponent.so','--bpftool','/usr/local/bin/bpftool','--selection-cgroup','/sys/fs/cgroup/pg-a','--switches','2','--segment-seconds','30','--switch-markers','--record-update-memory','--marker','/output/duo-markers.txt','--result','/output/segment-controller.json','--ready-file','/output/duo-ready','--go-file','/output/duo-go','--retain-stored-addresses','--retained-version','ext4/duo-native-2470','--retention-result','/output/retained-version.json']
 (out/'duo-markers.txt').write_text('');log=(out/'link-1-1.log').open('wb');streams.append(log)
 try:
  loader=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT)
  console=open('/dev/console','wb',buffering=0);streams.append(console)
  tail=subprocess.Popen(['/bin/busybox','tail','-n','+1','-F','/output/link-1-1.log','/output/duo-markers.txt'],stdout=console,stderr=subprocess.DEVNULL)
  while not(out/'duo-ready').exists():
   if loader.poll()is not None:raise RuntimeError('scoped publisher ended before ready: '+str(loader.returncode))
   time.sleep(.05)
  def start(name):
   port='5432'if name=='a'else'5433';stdout=(out/('duo-'+name+'-pgbench.stdout')).open('wb');stderr=(out/('duo-'+name+'-pgbench.stderr')).open('wb')
   cmd=['pgbench','--random-seed=42','-n','-M','prepared','-c16','-j4','-T690','-r','-l','--log-prefix=/output/duo-'+name+'-pgbench','-h','/data/pg-'+name+'/socket','-p',port,'-U','postgres','postgres']
   begin=time.monotonic_ns();process=subprocess.Popen(cmd,stdout=stdout,stderr=stderr)
   item=(name,process,stdout,stderr,dict(name=name,pid=process.pid,launched_monotonic_ns=begin,argv=cmd));clients.append(item);return item
  with ThreadPoolExecutor(max_workers=2)as pool:started=list(pool.map(start,('a','b')))
  clients=started;state['clients']=[x[4]for x in clients];(out/'duo-go').write_text('go\n')
  state['controller_returncode']=loader.wait();state['servers_after']=servers();state['clients_alive_at_end']={name:process.poll()is None for name,process,*rest in clients}
 except Exception as error:
  state['errors'].append(repr(error))
  if loader and loader.poll()is None:loader.terminate();loader.wait()
 finally:
  for name,process,stdout,stderr,record in clients:
   if process.poll()is None:process.send_signal(signal.SIGALRM)
   record['returncode']=process.wait();stdout.close();stderr.close()
  if tail and tail.poll()is None:tail.terminate();tail.wait()
  for stream in streams:stream.close()
  (out/'dual-pg-result.json').write_text(json.dumps(state,indent=2)+'\n')
 return 0 if not state['errors']and state.get('controller_returncode')==0 and all(state.get('clients_alive_at_end',{}).values())else 1

if len(sys.argv)>1 and sys.argv[1]=='guest':raise SystemExit(guest_main())

ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT));HERE=Path(__file__).resolve().parent
from importlib import import_module
from types import SimpleNamespace
from experiments.perf.attribution.applications import SETUP,application_files,python_runtime_files,runtime_dependencies
from experiments.perf.attribution.compilation import disk_args
from experiments.perf.realtime.run import execute
from tools.toolchain import HOME
network=import_module('experiments.perf.driver-upgrade.network')
p=argparse.ArgumentParser(description=__doc__)
for key in ('tree','out','package','dependency','disk','applications'):p.add_argument('--'+key,type=Path,required=True)
p.add_argument('--prepare-only',action='store_true');a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
files=application_files(a.applications,('database',),'postgres',postgres_tools=('pg_amcheck',));files.update(python_runtime_files())
files.update({'dual-pg.py':Path(__file__).resolve(),'segment-control.py':ROOT/'experiments/usecases/component-composition/high-frequency-20261123/controller.py','libcomponent.so':HOME/'llvm-bpf/bin/libcomponent.so','usr/local/bin/image-link':HOME/'llvm-bpf/bin/image-link','usr/local/bin/bpftool':a.tree/'build/tools/bpf/bpftool/bpftool'})
files.update(runtime_dependencies({k:v for k,v in files.items()if k.endswith('.so')or k.endswith('/image-link')or k.endswith('/bpftool')},()))
files.update({'switch/'+k:Path(v)for k,v in json.loads((a.package/'files.json').read_text()).items()})
import shlex
setups=[];finishes=[]
for name,port in [('a','5432'),('b','5433')]:
 setup=network.segment_database(None)[0].replace('/data/pg','/data/pg-'+name).replace('/output/database','/output/'+name+'-database')
 setup=setup.replace('pgbench -i ','pgbench -p '+port+' -i ').replace('pgbench --random-seed','pgbench -p '+port+' --random-seed').replace('-h 127.0.0.1 -c shared_buffers','-h 127.0.0.1 -p '+port+' -c shared_buffers')
 line=next(x for x in setup.splitlines()if "pg_ctl -D "in x and" -w start"in x)
 setup=setup.replace(line,'/bin/busybox sh -c '+shlex.quote('echo 0 > /sys/fs/cgroup/pg-'+name+'/cgroup.procs; exec '+line),1)
 setups.append('('+setup+') &\nsetup_'+name+'=$!\n')
 finishes.append('pg_amcheck --install-missing --heapallindexed --parent-check --jobs=4 -h /data/pg-'+name+'/socket -p '+port+' -U postgres postgres > /output/'+name+'-pg-check.txt 2>/output/'+name+'-pg-check.stderr\necho $? > /output/'+name+'-pg-check.rc\nsu -s /bin/sh -c '+shlex.quote('pg_ctl -D /data/pg-'+name+'/data -m fast -w stop')+' postgres > /output/'+name+'-pg-stop.txt 2>&1\necho $? > /output/'+name+'-pg-stop.rc\n')
script=SETUP+"""
set -eu
bb=/bin/busybox
$bb mkdir -p /data /sys/fs/cgroup /sys/fs/bpf
$bb mount -t ext4 /dev/vda /data
$bb mount -t cgroup2 none /sys/fs/cgroup
$bb mount -t bpf bpf /sys/fs/bpf
$bb mkdir -p /sys/fs/cgroup/pg-a /sys/fs/cgroup/pg-b
"""+''.join(setups)+"""
wait "$setup_a"
wait "$setup_b"
echo CASE_REALTIME_START > /dev/console
set +e
/usr/bin/python3.12 /dual-pg.py guest > /output/controller.stdout 2>/output/controller.stderr
status=$?
echo "$status" > /output/controller.rc
"""+''.join(finishes)+"""
echo CASE_REALTIME_END > /dev/console
$bb dmesg > /output/dmesg
echo "$status" > /output/complete
exit "$status"
"""
case=import_module('experiments.usecases.uc1-specialized.application_cases')
script=case.with_map_create_version(SimpleNamespace(map_create_package=a.dependency),a.out,files,script)
(a.out/'launch.sh').write_text(script);subprocess.run(['sh','-n'],input=script,text=True,check=True)
(a.out/'prepared.json').write_text(json.dumps(dict(package=str(a.package),dependency=str(a.dependency),disk=str(a.disk),snapshot=True,guest_memory_mib=2048,host_cpus=[0,1,2,3],servers=2,segments=3,seconds_per_segment=30,files={k:str(v)for k,v in files.items()}),indent=2)+'\n')
if not a.prepare_only:
 extra=[option.replace('readonly=on','snapshot=on')for option in disk_args(a.disk)]
 execute(a.tree,a.out,'native',dict(host_cpus=[0,1,2,3],threads=4,guest_memory_mib=2048,extra_qemu_args=extra),30,files,script,timeout_seconds=1200)
 f=a.out/'run/controller.rc.gz';raise SystemExit(int(gzip.decompress(f.read_bytes()))if f.exists()else 1)
