"""HAProxy adapter for the existing receive-component guest and official wrk."""
import ctypes,json,os,re,socket,struct,subprocess,time,threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from redis_bpf import bpf,map_open,map_update,map_lookup
from guest_http import read_response
OUT=Path('/output');WIRE=b'GET / HTTP/1.1\r\nHost: 127.0.0.1:8080\r\n\r\n'
def install():
 # This ordinary verdict owns its counters; the C roots do not use them.
 counter=bpf(0,struct.pack('5I',6,4,32,2,0))
 try:
  path=ctypes.create_string_buffer(b'/sys/fs/bpf/uc_px_count')
  bpf(6,struct.pack('QII',ctypes.addressof(path),counter,0))
 finally:os.close(counter)
 fds=[map_open(n)for n in ('uc_px_route','uc_px_sock','uc_px_count')]
 routes,socks,counts=fds
 def i(code,dst=0,src=0,off=0,imm=0):return struct.pack('<BBhi',code,dst|(src<<4),off,imm)
 def m(dst,fd):return [i(0x18,dst,1,imm=fd),i(0)]
 # TCP has already processed FIN/shutdown. A zero-payload skb must be
 # consumed here: skb_send_sock(...,0) returns0, which the native psock
 # worker treats as EPIPE and disables TX. HAProxy retains EOF propagation.
 code=[i(0xbf,6,1),i(0x61,7,6),i(0x85,imm=46),i(0x7b,10,0,-8)]
 code+=m(1,routes)+[i(0xbf,2,10),i(0x07,2,imm=-8),i(0x85,imm=1),i(0x15,0,off=29)]
 code+=[i(0x61,8,0),i(0x61,9,0,4),i(0x15,7,off=8),i(0xbf,1,6)]+m(2,socks)
 code+=[i(0xbf,3,8),i(0xb7,4),i(0x85,imm=52),i(0xbf,8,0),i(0x05,off=1),i(0xb7,8),i(0x63,10,9,-12)]
 code+=m(1,counts)+[i(0xbf,2,10),i(0x07,2,imm=-12),i(0x85,imm=1),i(0x15,0,off=8)]
 code+=[i(0xb7,1,imm=1),i(0xdb,0,1),i(0xdb,0,7,8),i(0x55,7,off=2),i(0xdb,0,1,24),i(0x05,off=2),i(0x55,8,off=1),i(0xdb,0,1,16),i(0xbf,0,8),i(0x95),i(0xb7,0),i(0x95)]
 raw=b''.join(code);(OUT/'proxy-verdict-insns.bin').write_bytes(raw)
 insns=ctypes.create_string_buffer(raw);license=ctypes.create_string_buffer(b'GPL\0');log=ctypes.create_string_buffer(1024*1024)
 attr=struct.pack('IIQQIIQII16sII',14,len(code),ctypes.addressof(insns),ctypes.addressof(license),1,len(log),ctypes.addressof(log),0,0,b'proxy_relay',0,38)
 try:prog=bpf(5,attr)
 finally:(OUT/'proxy-verdict-verifier.log').write_bytes(log.value)
 try:bpf(8,struct.pack('5I',socks,prog,38,0,0))
 except Exception:os.close(prog);raise
 for fd in fds:os.close(fd)
 info=ctypes.create_string_buffer(256);bpf(15,struct.pack('IIQ',prog,len(info),ctypes.addressof(info)))
 record=dict(program_type=14,attach_type=38,flags=0,instructions=len(code),load_returncode=0,attach_returncode=0,actual_type=struct.unpack_from('I',info)[0],program_id=struct.unpack_from('I',info,4)[0],jited_bytes=struct.unpack_from('I',info,16)[0],translated_bytes=struct.unpack_from('I',info,20)[0])
 (OUT/'proxy-verdict-load.json').write_text(json.dumps(record)+'\n')
 return prog

def control(enabled):
 fd=map_open('uc_px_ctrl')
 try:
  values=bytearray(map_lookup(fd,bytes(4),112));struct.pack_into('I',values,0,int(enabled));map_update(fd,bytes(4),bytes(values))
 finally:os.close(fd)
def counters():
 fd=map_open('uc_px_count');n=0
 for part in Path('/sys/devices/system/cpu/possible').read_text().strip().split(','):
  n+=int(part.split('-')[1])-int(part.split('-')[0])+1 if '-'in part else 1
 try:
  rows=[]
  for direction in range(2):
   shards=list(struct.iter_unpack('QQQQ',map_lookup(fd,struct.pack('I',direction),32*n)))
   rows.append(dict(zip(['packets','bytes','helper_errors','control_skbs'],map(sum,zip(*shards)))))
 finally:os.close(fd)
 fd=map_open('uc_px_ctrl')
 try:values=struct.unpack('II13Q',map_lookup(fd,bytes(4),112))
 finally:os.close(fd)
 return dict(directions=rows,eof=list(values[5:7]),pending_eof=list(values[7:9]),residual_eof=list(values[9:11]),first_cookie=list(values[11:13]),first_pending=list(values[13:15]),**dict(zip(['enabled','slots','captured','promoted','refused'],values[:5])))
def socket_count():
 fd=map_open('uc_px_ctrl')
 try:slots=struct.unpack_from('II',map_lookup(fd,bytes(4),112))[1]
 finally:os.close(fd)
 result={}
 for name,total in [('uc_px_hold',min(slots,4096)),('uc_px_sock',min(2*slots,8192))]:
  fd=map_open(name);count=0
  try:
   for key in range(total):
    try:map_lookup(fd,struct.pack('I',key),8);count+=1
    except OSError as e:
     if e.errno!=2:raise
  finally:os.close(fd)
  result[name]=count
 return result
def exchange(wire,port=8080,fragment=False,pipeline=1,half_close=False,barrier=None):
 with socket.create_connection(('127.0.0.1',port),timeout=5)as connection,connection.makefile('rb')as stream:
  if barrier:barrier.wait(timeout=5)
  if fragment:
   for start in range(0,len(wire),7):connection.sendall(wire[start:start+7]);time.sleep(.001)
  else:connection.sendall(wire*pipeline)
  if half_close:connection.shutdown(socket.SHUT_WR)
  data=b''.join(read_response(stream)for _ in range(pipeline))
  if half_close and stream.read(1)!=b'':raise RuntimeError('missing half-close EOF')
 return data

def compare(result,wire,label,**options):
 expected=exchange(wire,18080,**options);actual=exchange(wire,**options)
 (OUT/(label+'-backend.bin')).write_bytes(expected);(OUT/(label+'-proxy.bin')).write_bytes(actual)
 def normalized(raw):return re.sub(rb'\r\nDate:[^\r\n]*',b'\r\nDate:<clock>',raw)
 if normalized(expected)!=normalized(actual):
  result['integrity_mismatches']+=1;raise RuntimeError(label+' backend/proxy mismatch')
 return dict(bytes=len(actual))

class ReplyCapture:
 # Keep bytes consumed by the existing parser, including an incomplete tail.
 def __init__(self,stream):self.stream=stream;self.parts=[]
 def read(self,size):
  data=self.stream.read(size);self.parts.append(data);return data
 def readline(self):
  data=self.stream.readline();self.parts.append(data);return data

def keepalive_boundary(index,barrier):
 # Collect Native replies first. Proxy reads have no oracle IO delay that
 # could accidentally let a pending asynchronous tail drain before EOF.
 record=dict(connection=index,responses=0,bytes=0,returncode=1)
 label='keepalive-'+str(index)
 try:
  expected=[]
  with socket.create_connection(('127.0.0.1',18080),timeout=5)as backend,backend.makefile('rb')as native:
   record['native_local']=backend.getsockname()
   for request in range(1000):backend.sendall(WIRE);expected.append(read_response(native))
   record['native_eof']=native.read(1)==b''
  barrier.wait(timeout=15)
  with socket.create_connection(('127.0.0.1',8080),timeout=5)as proxy,proxy.makefile('rb')as actual:
   record['proxy_local']=proxy.getsockname()
   for request in range(1000):
    record['request']=request+1;proxy.sendall(WIRE);capture=ReplyCapture(actual)
    try:received=read_response(capture)
    finally:
     if request==999 or len(capture.parts)<2:
      raw=b''.join(capture.parts)
      (OUT/(label+'-backend.bin')).write_bytes(expected[request])
      (OUT/(label+'-proxy.bin')).write_bytes(raw)
      record['last_native_bytes']=len(expected[request]);record['last_proxy_bytes']=len(raw)
    normalize=lambda raw:re.sub(rb'\r\nDate:[^\r\n]*',b'\r\nDate:<clock>',raw)
    if request==999 or normalize(expected[request])!=normalize(received):
     (OUT/(label+'-backend.bin')).write_bytes(expected[request]);(OUT/(label+'-proxy.bin')).write_bytes(received)
    if normalize(expected[request])!=normalize(received):raise RuntimeError('keepalive response mismatch')
    record['responses']+=1;record['bytes']+=len(received)
   record['proxy_eof']=actual.read(1)==b''
   if not(record['native_eof']and record['proxy_eof']):raise RuntimeError('keepalive missing EOF')
  record['returncode']=0
 except Exception as error:record['error']=repr(error)
 (OUT/(label+'.json')).write_text(json.dumps(record)+'\n')
 return record

def measure(seconds,name):
 command=['wrk','--latency','-t4','-c32','-d'+str(seconds)+'s','http://127.0.0.1:'+('8081'if name=='nginx-peer'else'8080')+'/']
 with (OUT/(name+'.txt')).open('w')as out,(OUT/(name+'.stderr')).open('w')as err:rc=subprocess.run(command,stdout=out,stderr=err).returncode
 return dict(command=command,returncode=rc)

def main(base):
 import sys,traceback
 candidate=sys.argv[1]=='candidate';preflight=sys.argv[2]=='preflight';prog=None
 result=dict(candidate=candidate,service='haproxy',preflight=preflight,returncode=1,integrity_mismatches=0)
 try:
  if candidate:prog=install();control(True)
  result['before']=compare(result,WIRE,'before')
  if preflight:
   boundary=threading.Barrier(32)
   with ThreadPoolExecutor(max_workers=32)as pool:result['keepalive_boundary']=list(pool.map(lambda index:keepalive_boundary(index,boundary),range(32)))
   if any(row['returncode']for row in result['keepalive_boundary']):raise RuntimeError('keepalive close-boundary byte/EOF failure')
   result['fragment']=compare(result,WIRE,'fragment',fragment=True)
   result['pipeline']=compare(result,WIRE,'pipeline',pipeline=2)
   half=WIRE[:-2]+b'Connection: close\r\n\r\n'
   result['half_close']=compare(result,half,'half-close',half_close=True)
   result['query']=compare(result,WIRE.replace(b'GET / ',b'GET /?nonce=123 '),'query')
   result['missing']=compare(result,WIRE.replace(b'GET / ',b'GET /not-found '),'missing')
   file=Path('/tmp/backend-nginx/html/index.html');saved=file.read_bytes()
   try:
    file.write_bytes(bytes(range(256))*16);result['changed_backend']=compare(result,WIRE,'changed-backend')
   finally:file.write_bytes(saved)
   barrier=threading.Barrier(32)
   def distinct(index):
    Path('/tmp/backend-nginx/html/stream-'+str(index)).write_bytes(bytes([index])*4096)
    return compare(result,WIRE.replace(b'GET / ',('GET /stream-'+str(index)+' ').encode()),'stream-'+str(index),barrier=barrier)
   with ThreadPoolExecutor(max_workers=32)as pool:result['distinct_connections']=list(pool.map(distinct,range(32)))
   seconds=4
  else:seconds=30
  before=counters()if candidate else None
  with open('/dev/console','w')as stream:stream.write('CASE_REALTIME_START\n')
  started=time.monotonic()
  with ThreadPoolExecutor(max_workers=2)as pool:
   measured=list(pool.map(lambda name:measure(seconds,name),['nginx','nginx-peer']))
  with open('/dev/console','w')as stream:stream.write('CASE_REALTIME_END\n')
  result.update(commands=measured,benchmark_seconds=time.monotonic()-started,benchmark_returncode=next((r['returncode']for r in measured if r['returncode']),0))
  if candidate:
   after=counters();result.update(proxy_before=before,proxy_after=after)
   result['proxy_deltas']=[{k:after['directions'][d][k]-before['directions'][d][k]for k in before['directions'][d]}for d in range(2)]
   if preflight and any(row['bytes']==0 for row in result['proxy_deltas']):raise RuntimeError('no actual bidirectional SOCKMAP engagement')
  if result['benchmark_returncode']:raise RuntimeError('wrk failed')
  for name in ['nginx','nginx-peer']:
   text=(OUT/(name+'.txt')).read_text()
   if 'Socket errors:'in text or 'Non-2xx or 3xx responses:'in text:raise RuntimeError(name+' official client errors')
  result['after']=compare(result,WIRE,'after')
  result['returncode']=0
 except Exception as error:
  result['execution_error']=repr(error);(OUT/'proxy-error.txt').write_text(traceback.format_exc())
 finally:
  if candidate:control(False)
  base.socket_count=lambda:sum(socket_count().values())
  base.shutdown(result,candidate)
  if candidate:
   result['drained_maps']=socket_count();result['proxy_final']=counters()
   if prog is not None:
    fd=map_open('uc_px_sock')
    try:bpf(9,struct.pack('5I',fd,prog,38,0,0))
    finally:os.close(fd)
  if prog is not None:os.close(prog)
  (OUT/'http-result.json').write_text(json.dumps(result,indent=2)+'\n')
 if result['returncode']:raise SystemExit(result['returncode'])
