"""Shared untimed instruction-pointer observations through QEMU RSP."""
import json
import re
import socket
import threading
import time


class JitObservation:
 """Untimed QEMU RSP observation; never consulted by admission or publication.

 Uses the upstream Z1 hardware-breakpoint packet and x86-64 RIP register 16.
 QEMU thread IDs identify virtual CPUs, not Linux processes. Callers must
 establish task attribution separately and keep these pauses out of timing runs.
 """
 def __init__(self,path,out):
  self.path=path;self.out=out;self.sock=None;self.rows=[];self.worker=None;self.done=threading.Event()
 def send(self,command):
  data=command.encode();self.sock.sendall(b'$'+data+b'#'+f'{sum(data)%256:02x}'.encode())
 def receive(self):
  while True:
   ch=self.sock.recv(1)
   if not ch:raise EOFError('QEMU debugger disconnected')
   if ch==b'$':break
  data=bytearray()
  while True:
   ch=self.sock.recv(1)
   if not ch:raise EOFError('QEMU debugger disconnected in packet')
   if ch==b'#':break
   data.extend(ch)
  self.sock.recv(2);self.sock.sendall(b'+')
  return data.decode(errors='replace')
 def request(self,command):
  self.send(command);return self.receive()
 def save(self):
  (self.out/'witness.json').write_text(json.dumps(self.rows,indent=2))
 def begin(self,fields):
  phase,participant,program,address,length,identity,controller=fields
  if self.sock is None:
   self.sock=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);self.sock.connect(str(self.path))
   initial=self.request('?');self.request('Hc-1')
  else:
   self.sock.sendall(b'\x03');initial=self.receive()
  row=dict(phase=int(phase),participant=participant,program_id=int(program),
           address=int(address,16),length=int(length),identity=identity,
           controller_pid=int(controller),initial_stop=initial,begin_host_ns=time.monotonic_ns())
  self.rows.append(row);self.row=row;self.done.clear()
  row['arm_reply']=self.request(f'Z1,{row["address"]:x},1')
  self.send('c')
  if row['arm_reply']=='OK':
   self.worker=threading.Thread(target=self.capture,args=(row,),daemon=True);self.worker.start()
  else:
   row['observation']='hardware breakpoint unavailable';self.worker=None;self.done.set()
  self.save()
 def capture(self,row):
  try:
   stop=self.receive();row['stop_packet']=stop
   match=re.search(r'thread:([^;]+)',stop)
   if match:row['gdb_thread']=match[1];row['thread_reply']=self.request('Hg'+match[1])
   # QEMU 8.2 KVM synchronizes CPU state in g, but not in p.
   row['registers_reply']=self.request('g')
   register=self.request('p10');row['rip_reply']=register
   rip=int.from_bytes(bytes.fromhex(register),'little');row['rip']=rip
   row['instruction_reply']=self.request(f'm{rip:x},10')
   row['inside_jit']=row['address']<=rip<row['address']+row['length']
   row['at_armed_address']=rip==row['address']
   row['hardware_hit']=stop.startswith(('T05','S05')) and row['at_armed_address']
  except Exception as error:
   row['observer_error']=str(error)
  finally:
   try:row['remove_reply']=self.request(f'z1,{row["address"]:x},1')
   except Exception as error:row['remove_error']=str(error)
   try:self.send('c')
   except Exception as error:row['resume_error']=str(error)
   row['stop_host_ns']=time.monotonic_ns();self.done.set()
 def end(self):
  if not self.done.is_set():self.sock.sendall(b'\x03')
  if self.worker:self.worker.join()
  self.row['guest_completed']=True;self.save()
 def close(self):
  self.sock.sendall(b'\x03');self.rows[-1]['detach_stop']=self.receive()
  try:reply=self.request('D')
  except Exception as error:reply=str(error)
  self.sock.close();self.rows[-1]['detach_reply']=reply;self.save()

