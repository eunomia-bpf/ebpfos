"""Observe retained wrk request and nginx response before component publication."""
import base64,hashlib,json,socket,struct,subprocess,threading,time
from pathlib import Path
OUT=Path('/output')
def response(wire):
 with socket.create_connection(('127.0.0.1',8080),timeout=5) as s:
  s.sendall(wire);data=b''
  while b'\r\n\r\n' not in data:data+=s.recv(8192)
  header,body=data.split(b'\r\n\r\n',1)
  length=int(next(l.split(b':',1)[1] for l in header.split(b'\r\n') if l.lower().startswith(b'content-length:')))
  while len(body)<length:body+=s.recv(8192)
  return header+b'\r\n\r\n'+body

def probe():
 capture=socket.socket(socket.AF_INET,socket.SOCK_RAW,socket.IPPROTO_TCP);capture.settimeout(.2)
 stopped=threading.Event();requests=[]
 def observe():
  while not stopped.is_set():
   try:packet=capture.recv(65536)
   except socket.timeout:continue
   ip=(packet[0]&15)*4
   if len(packet)<ip+20 or struct.unpack_from('!H',packet,ip+2)[0]!=8080:continue
   tcp=(packet[ip+12]>>4)*4;data=packet[ip+tcp:]
   if data.startswith(b'GET ') and data not in requests:requests.append(data)
 thread=threading.Thread(target=observe);thread.start()
 try:
  with (OUT/'nginx-warm.txt').open('w') as out,(OUT/'nginx-warm.stderr').open('w') as err:
   subprocess.run(['wrk','--latency','-t4','-c32','-d5s','http://127.0.0.1:8080/'],stdout=out,stderr=err,check=True)
 finally:stopped.set();thread.join();capture.close()
 expected=b'GET / HTTP/1.1\r\nHost: 127.0.0.1:8080\r\n\r\n'
 if requests!=[expected]:raise RuntimeError('actual wrk request differs: '+repr(requests))
 wire=requests[0];raw=response(wire);header,body=raw.split(b'\r\n\r\n',1)
 if body!=bytes(4096):raise RuntimeError('nginx file mismatch')
 (OUT/'request.bin').write_bytes(wire);(OUT/'response.bin').write_bytes(raw)
 (OUT/'protocol.json').write_text(json.dumps(dict(returncode=0,request_b64=base64.b64encode(wire).decode(),response_b64=base64.b64encode(raw).decode(),request_length=len(wire),response_length=len(raw),headers=header.decode(),body_bytes=len(body),body_sha256=hashlib.sha256(body).hexdigest(),date_offset=raw.index(b'Date: ')+6,workload='retained five-second warmup only; no timed cohort'),indent=2)+'\n')
if __name__=='__main__':probe()
