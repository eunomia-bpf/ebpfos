"""One retained nginx client, existing component published and withdrawn live."""
import json,os,struct,subprocess,sys,threading,time,traceback
from pathlib import Path
from observer import Wrk
import guest_run as nginx
from redis_bpf import map_open,map_update
OUT=Path('/output')
def config(enabled):
 raw=(OUT/'template.bin').read_bytes();fd=map_open('uc1_http_config')
 try:map_update(fd,bytes(4),struct.pack('<4I512s8192s21s36s3x',len(nginx.WIRE) if enabled else 0,len(raw),raw.index(b'Date: ')+6,0,nginx.WIRE,raw,b'SunMonTueWedThuFriSat',b'JanFebMarAprMayJunJulAugSepOctNovDec'))
 finally:os.close(fd)
def lease():
 config(True);(OUT/'lease-ready').write_text(str(time.monotonic()))
 while not (OUT/'withdraw').exists():time.sleep(.01)
def main():
 result=dict(returncode=1);events=[];transition_errors=[];start=None
 def record(kind,**fields):
  events.append(dict(event=kind,monotonic=time.monotonic(),**fields));(OUT/'events.json').write_text(json.dumps(events,indent=2)+'\n')
 def switches():
  loader=None
  try:
   time.sleep(max(0,start+30-time.monotonic()));record('publication_start')
   with (OUT/'loader.stdout').open('w')as stdout,(OUT/'loader.stderr').open('w')as stderr:
    loader=subprocess.Popen(['/usr/local/bin/image-link','--result','/output/publication.json','--jit-metadata','--cgroup','/sys/fs/cgroup/nginx','/switch/image.tsv','--','/usr/bin/python3.12','/live.py','lease'],stdout=stdout,stderr=stderr)
    while not (OUT/'lease-ready').exists():
     if loader.poll() is not None:raise RuntimeError('loader exited before lease-ready')
     time.sleep(.01)
    record('eligibility_ready',child_ready=float((OUT/'lease-ready').read_text()))
    before=nginx.stats();result['during_bytes']=nginx.compare(nginx.WIRE,'during');after=nginx.stats();result['during_oracle_kernel_hits']=after['hits']-before['hits'];record('during_oracle_done')
    time.sleep(max(0,start+60-time.monotonic()));record('eligibility_disable_start');config(False);record('eligibility_disabled')
    while nginx.socket_count():time.sleep(.005)
    result['kernel_stats_before_withdrawal']=nginx.stats();record('callbacks_drained')
    (OUT/'withdraw').write_text('withdraw');record('loader_child_release');rc=loader.wait();record('entry_restored',returncode=rc)
    if rc:raise RuntimeError('loader return '+str(rc))
  except Exception as e:
   transition_errors.append(repr(e));(OUT/'transition-error.txt').write_text(traceback.format_exc());record('transition_failed',error=repr(e))
   # Preserve live code ownership on failure; normal teardown closes sockets
   # before releasing the loader child.
 try:
  raw=nginx.oracle(nginx.WIRE);(OUT/'template.bin').write_bytes(raw);result['before_bytes']=nginx.compare(nginx.WIRE,'before')
  layout=json.loads(Path('/observer-layout.json').read_text())
  with (OUT/'nginx.txt').open('w')as stdout,(OUT/'nginx.stderr').open('w')as stderr:
   start=time.monotonic();result['client_start_monotonic']=start
   client=subprocess.Popen(['wrk','--latency','-t4','-c32','-d91s','http://127.0.0.1:8080/'],stdout=stdout,stderr=stderr)
   observer=Wrk(client.pid,layout['wrk_statistics']);sample=None
   while sample is None:sample=observer.sample();time.sleep(.005)
   with (OUT/'histograms.jsonl').open('w')as full,(OUT/'series.jsonl').open('w')as series:
    full.write(json.dumps(sample)+'\n');thread=threading.Thread(target=switches);thread.start()
    for second in range(1,91):
     time.sleep(max(0,start+second-time.monotonic()));sample=observer.sample();sample['second']=second;sample['relative_seconds']=sample['monotonic']-start;full.write(json.dumps(sample)+'\n');full.flush();row={k:v for k,v in sample.items()if k!='delta_bins'}
     try:row['kernel_stats']=nginx.stats()
     except OSError:row['kernel_stats']=None
     series.write(json.dumps(row)+'\n');series.flush()
     if second%5==0:nginx.progress('live-second '+str(second))
   observer.close();result['client_returncode']=client.wait();thread.join();result['transition_errors']=transition_errors
  result['after_bytes']=nginx.compare(nginx.WIRE,'after');result['service_pids_after']=(OUT/'nginx-pids').read_text().split();result['returncode']=int(bool(transition_errors)or result['client_returncode']!=0)
 finally:
  shutdown=subprocess.run(['nginx','-p','/tmp/nginx/','-c','/tmp/nginx/nginx.conf','-s','quit'],capture_output=True,text=True);result['shutdown_returncode']=shutdown.returncode
  (OUT/'live-result.json').write_text(json.dumps(result,indent=2)+'\n')
 if result['returncode']:raise SystemExit(1)
if __name__=='__main__':lease() if len(sys.argv)>1 and sys.argv[1]=='lease' else main()
