"""Use the same live harness with an enabled takeover and pointer-free audit."""
import ctypes,importlib.util,json,os,struct,sys,time
from pathlib import Path
import redis_live_base as base
G=base.G;OUT=base.OUT
REASONS=['none','state','urgent','shutdown','socket_error','offset','short_request','FIN','skb_copy','wire_shape','cache_miss','socket_memory','allocation','wmem_schedule','remainder','owned_by_user','missing_state','withdrawal','close']
def enabled(value):
 fd=G.map_open('uc1_red_ctrl')
 try:G.map_update(fd,bytes(4),struct.pack('<II',int(value),0))
 finally:os.close(fd)
def audit(label):
 fd=G.map_open('uc1_red_events');rows=[];previous=None
 try:
  while True:
   old=ctypes.create_string_buffer(previous) if previous is not None else None;nxt=ctypes.create_string_buffer(8)
   try:G.bpf(4,struct.pack('IIQQQ',fd,0,ctypes.addressof(old) if old else 0,ctypes.addressof(nxt),0))
   except OSError as e:
    if e.errno==2:break
    raise
   previous=bytes(nxt);values=struct.unpack('<QQ6I36sI',G.map_lookup(fd,previous,80));ident,hits,reason,origin,local,remote,state,reserved,wire,pad=values
   rows.append(dict(connection_id=ident,hits=hits,reason=reason,reason_name=REASONS[reason]if reason<len(REASONS)else 'unknown',origin=origin,origin_name={1:'accept',2:'established_receive'}.get(origin,'unknown'),local_port=local,remote_port=remote,socket_state=state,last_request_hex=wire.hex()))
 finally:os.close(fd)
 (OUT/('delegations-'+label+'.json')).write_text(json.dumps(sorted(rows,key=lambda r:r['connection_id']),indent=2)+'\n')
 return rows
def lease():
 fd=G.map_open('uc1_redis_cache')
 try:snap=G.snapshot(fd)
 finally:os.close(fd)
 (OUT/'cache-keys.bin').write_bytes(b''.join(k for k,v in snap.items()if v is not None and len(v)==256))
 enabled(True);(OUT/'lease-ready').write_text(str(time.monotonic()))
 while not (OUT/'withdraw').exists():time.sleep(.01)
old_off=base.cache_off
def cache_off():
 enabled(False);old_off();audit('before-withdrawal')
base.cache_off=cache_off
OriginalHDR=base.RedisHDR
class ObservedHDR(OriginalHDR):
 def __init__(self,pid,layout):super().__init__(pid,layout);self.pid=pid;self.samples=0
 def sample(self):
  row=super().sample()
  if row is not None:
   self.samples+=1
   if self.samples==2:
    inodes=set()
    for file in Path('/proc/'+str(self.pid)+'/fd').iterdir():
     try:target=os.readlink(file)
     except FileNotFoundError:continue
     if target.startswith('socket:['):inodes.add(target[8:-1])
    connections=[]
    for line in Path('/proc/net/tcp').read_text().splitlines()[1:]:
     fields=line.split()
     if fields[9] in inodes:
      connections.append(dict(local_port=int(fields[1].split(':')[1],16),remote_port=int(fields[2].split(':')[1],16),state=fields[3]))
    (OUT/('client-connections-'+str(self.pid)+'.json')).write_text(json.dumps(dict(pid=self.pid,monotonic=time.monotonic(),connections=connections),indent=2)+'\n')
  return row
base.RedisHDR=ObservedHDR
def clear_passive():
 result=dict(deleted=0)
 try:fd=G.map_open('uc1_red_block')
 except OSError as e:result['open_errno']=e.errno
 else:
  try:
   while True:
    nxt=ctypes.create_string_buffer(8)
    try:G.bpf(4,struct.pack('IIQQQ',fd,0,0,ctypes.addressof(nxt),0))
    except OSError as e:
     if e.errno==2:break
     raise
    key=ctypes.create_string_buffer(bytes(nxt));G.bpf(3,struct.pack('IIQ',fd,0,ctypes.addressof(key)));result['deleted']+=1
  finally:os.close(fd)
 (OUT/'passive-cleanup.json').write_text(json.dumps(result)+'\n')
if __name__=='__main__':
 if base.MODE=='lease':lease()
 elif base.MODE=='client':base.client(int(sys.argv[2]))
 elif base.MODE=='seed-second':sys.argv=['seed','seed'];base.engine(6380).main()
 else:base.main();clear_passive()
