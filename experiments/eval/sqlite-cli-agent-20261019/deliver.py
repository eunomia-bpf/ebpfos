"""Own the six fixed arms through readback/publication without duplicate guests."""
from pathlib import Path
import fcntl,gzip,json,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/sqlite-cli-current.json'
ARMS=['counted','native-before','priced','native-after','priced-2','priced-3']

def main():
 with STATE.with_suffix('.delivery.lock').open('a')as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  s=json.loads(STATE.read_text());raw=Path(s['raw']);limit=raw.stat().st_mtime+6*3600
  # The fixed wall deadline is based on the UTC run name, not a later retry.
  import datetime
  stamp=raw.name.removeprefix('wk-sqlite-cli-');limit=datetime.datetime.strptime(stamp,'%Y%m%dT%H%M%SZ').replace(tzinfo=datetime.timezone.utc).timestamp()+6*3600
  def command(label,args):
   begin=time.monotonic_ns();p=subprocess.run([sys.executable,*map(str,args)],cwd=ROOT,capture_output=True)
   path=(raw/(label+'-delivery.json.gz'))if raw.exists()else STATE.parent/('sqlite-cli-'+label+'-delivery.json.gz');assert not path.exists(),path
   path.write_bytes(gzip.compress(json.dumps(dict(argv=list(map(str,args)),rc=p.returncode,elapsed_ns=time.monotonic_ns()-begin)).encode()+b'\n'+p.stdout+p.stderr,mtime=0))
   print(label,'rc',p.returncode,flush=True)
   if p.returncode:raise RuntimeError(label+': '+p.stderr.decode(errors='replace')[-2400:])
  for arm in ARMS:
   receipt=raw/'measurement/kvm'/arm/'controller.rc.gz';started=raw/'measurement/kvm'/(arm+'-command.json.gz')
   if started.exists():
    while not receipt.exists():
     if time.time()>limit:raise TimeoutError('six-hour study timebox;retain active/failed attempt')
     (raw/'delivery-state.json.gz').write_bytes(gzip.compress(json.dumps(dict(arm=arm,phase='adopting actual owned guest;no duplicate launch',utc=time.time(),new_KVM_calls=0)).encode(),mtime=0));time.sleep(20)
    assert gzip.decompress(receipt.read_bytes()).strip()==b'0',(arm,'actual guest refused;retain it')
   else:command('run-'+arm,[HERE/'run.py','--arm',arm])
   command('read-'+arm,[HERE/'finish.py'])
  command('finalize',[HERE/'finalize.py'])

if __name__=='__main__':main()
