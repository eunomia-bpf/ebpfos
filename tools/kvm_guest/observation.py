"""Shared untimed instruction-pointer observations through QEMU RSP."""
import json
import re
import socket
import threading
import time
from xml.etree import ElementTree


def observe_task_memory(row, context, base, read_hex):
 """Read a stopped CPU's current task through the image's existing layout."""
 slot=(base+context['percpu_offset']) & ((1<<64)-1)
 row['current_task_slot']=slot
 if not (JitObservation.page_offset_base <= base < (1<<64)):
  row['gs_base_valid']=False;row['gs_base_reply']=hex(base);return
 row['gs_base_valid']=True
 reply=read_hex(slot,8);row['current_task_reply']=reply
 task=int.from_bytes(bytes.fromhex(reply),'little');row['observed_task']=task
 if 'expected_task' in context:row['task_matches_application']=task==context['expected_task']
 if 'comm_offset' in context:
  row['comm_reply']=read_hex(task+context['comm_offset'],16)
  row['task_comm']=bytes.fromhex(row['comm_reply']).split(b'\0',1)[0].decode(errors='replace')
 for field in ('pid','tgid'):
  if field+'_offset' in context:
   row['task_'+field]=int.from_bytes(bytes.fromhex(read_hex(task+context[field+'_offset'],4)),'little')
 if 'cgroups_offset' in context:
  address=task;chain=[]
  for offset in (context['cgroups_offset'],context['dfl_cgrp_offset'],context['kn_offset']):
   address=int.from_bytes(bytes.fromhex(read_hex(address+offset,8)),'little');chain.append(address)
  row['task_cgroup_chain']=chain
  row['task_cgroup_id']=int.from_bytes(bytes.fromhex(read_hex(address+context['id_offset'],8)),'little')


class JitObservation:
 """Untimed QEMU RSP observation; never consulted by admission or publication.

 Uses the upstream Z1 hardware-breakpoint packet and x86-64 RIP register 16.
 QEMU thread IDs identify virtual CPUs. Optional Linux task attribution reads
 current_task through that stopped CPU's kernel GS base. Keep debugger pauses
 out of timing runs.
 """
 def __init__(self,path,out):
  self.path=path;self.out=out;self.sock=None;self.rows=[];self.worker=None;self.done=threading.Event()
  self.task_context=None;self.registers=None
  self.on_hit=None
 # The x86-64 4-level direct-map base; KASLR is off in this image, so the
 # gdbstub's physical read is a fixed subtraction from a kernel address.
 page_offset_base=0xffff888000000000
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
 def register_number(self,name):
  """Read XML register numbers, including ordered annexes and implicit values."""
  if self.registers is None:
   # Ask for the plain target description. With xmlRegisters=i386 QEMU
   # advertises a shorter register set whose numbering does not place
   # gs_base where the 'p' packet expects it, and the read comes back as an
   # error string; the default description carries gs_base.
   self.request('qSupported')
   registers={};number=0
   def annex(filename):
    offset=0;parts=[]
    while True:
     reply=self.request(f'qXfer:features:read:{filename}:{offset:x},1000')
     if not reply or reply[0] not in 'ml':raise RuntimeError('target description unavailable: '+reply)
     parts.append(reply[1:]);offset+=len(reply[1:].encode())
     if reply[0]=='l':break
    text=''.join(parts)
    # QEMU's annex uses 'xi:' and 'x:' prefixes on its own attributes. A
    # namespace-aware parse needs them declared, and the annex is delivered
    # without a root declaration, so declare them here.
    if 'xmlns:xi' not in text:
     text=text.replace('<target', '<target xmlns:xi="http://www.w3.org/2001/XInclude"'
                       ' xmlns:x="urn:qemu"', 1)
    return ElementTree.fromstring(text)
   def visit(element):
    nonlocal number
    tag=element.tag.rsplit('}',1)[-1]
    if tag=='include':visit(annex(element.attrib['href']))
    elif tag=='reg':
     number=int(element.attrib.get('regnum',number))
     # GDB target descriptions declare widths as 'bitsize'; QEMU's own annex
     # also emits 'bits'. Reading only 'bits' defaulted every register to 32
     # and mis-stated every offset after the first.
     bits=int(element.attrib.get('bitsize', element.attrib.get('bits','32')))
     # 'g' packs registers in order at their own widths, so a fixed stride
     # is wrong: keep the byte offset and width of each name.
     offsets[element.attrib['name']]=(byte_offset[0],bits//8)
     registers[element.attrib['name']]=number;number+=1
     byte_offset[0]+=bits//8
    else:
     for child in element:visit(child)
   offsets={};byte_offset=[0]
   visit(annex('target.xml'));self.registers=registers;self.offsets=offsets
   # Record the whole layout once, so a run says exactly how 'g' packs the
   # registers instead of anyone guessing a stride.
   (self.out/'registers.json').write_text(json.dumps(
       dict(order=[(name, self.registers[name], offsets[name][0], offsets[name][1])
                   for name in sorted(self.registers, key=lambda n: self.registers[n])],
            g_bytes=len(self.registers)), indent=1)+chr(10))
  if name not in self.registers:
   raise RuntimeError(f'target description lists no {name} register; '
                      f'it lists {sorted(self.registers)[:40]}')
  return self.registers[name]
 def observe_task(self,row):
  """Record current_task using image and application snapshot identities.

  No loading or publication decision consumes this optional stopped-CPU
  observation. The caller supplies the image's per-CPU symbol offset and the
  continuing application's task pointer and PID from its object snapshot.
  """
  context=self.task_context;row['task_context']=dict(context)
  # gs_base must come from the 'g' packet: QEMU 8.2 KVM synchronises CPU
  # state in 'g' but not in 'p', so a 'p' read of this register returns
  # zero while the 'g' blob carries the live kernel GS base. capture() already
  # fetched 'g' for this stop.
  # Parsing the annex is what fills self.registers, so ask for a name only
  # after that has happened.
  self.register_number('gs_base')
  # SWAPGS exchanges the active GS base and the saved kernel-GS MSR. At a
  # kernel instruction the active base is normally the per-CPU area; the
  # saved base can be the user's zero. Keep both observations, preferring
  # the active base when it identifies the kernel area.
  blob=row.get('registers_reply') or ''
  candidates={}
  for name in ('gs_base','k_gs_base'):
   if name not in self.registers:continue
   offset,_declared=self.offsets.get(name,(None,None))
   if offset is not None and len(blob) >= (offset+8)*2:
    reply=blob[offset*2:(offset+8)*2]
   else:
    reply=self.request(f'p{self.register_number(name):x}')
   register_reply=self.request(f'p{self.register_number(name):x}')
   candidates[name]=dict(reply=reply,value=int.from_bytes(bytes.fromhex(reply),'little'),
                         register_reply=register_reply)
  name=next((name for name,value in candidates.items()
             if self.page_offset_base <= value['value'] < (1<<64)), 'gs_base')
  row['gs_base_candidates']=candidates;row['gs_base_register']=name
  reply=candidates[name]['reply'];base=candidates[name]['value']
  row['gs_base_width']=8;row['gs_base_reply']=reply
  # The slot is a virtual address. QEMU defaults to virtual translation;
  # request that mode explicitly and retain the reply for this observation.
  if not getattr(self,'virtual_memory',False):
   row['memory_mode_reply']=self.request('Qqemu.PhyMemMode:0');self.virtual_memory=True
  observe_task_memory(row,context,base,lambda address,size:self.request(f'm{address:x},{size:x}'))
 def save(self):
  (self.out/'witness.json').write_text(json.dumps(self.rows,indent=2))
 def begin(self,fields):
  phase,participant,program,address,length,identity,controller=fields
  if self.sock is None:
   self.sock=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);self.sock.connect(str(self.path))
   initial=self.request('?');self.request('Hc-1')
  else:
   # One observer can be asked to arm more than once: a guest that publishes
   # several programs prints one `jit` line each and the harness calls begin()
   # per line. The previous row's capture thread is blocked in receive() until
   # the vCPU stops, so an interrupt sent while it is still reading is consumed
   # as that row's stop packet; the real stop then arrives with nobody reading
   # it and the vCPU stays halted. Measured on job 969: three `jit` lines, one
   # row, QEMU at 0.0% CPU, guest silent after `trace-#`.
   # Sequence: interrupt (ends any pending receive), let capture consume that
   # stop and continue the vCPU, then interrupt again for the state this arm
   # starts from.
   if self.worker is not None:
    self.sock.sendall(b'\x03')
    self.worker.join(timeout=30)
    if self.worker.is_alive():raise RuntimeError('previous breakpoint capture did not finish')
    self.worker=None
   self.sock.sendall(b'\x03')
   initial=self.receive()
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
 def read_stop(self,row,stop):
   observed=dict(address=row['address'],length=row['length'],stop_packet=stop,
                 task_comm=None,host_ns=time.monotonic_ns())
   # W<code> is the guest finishing, not the breakpoint: QEMU reports the
   # process exit on the same socket. Job 970 armed correctly and the guest ran
   # to completion, so the first packet was W00 and every register read after
   # it failed on the closed socket. Record that as "armed, never entered"
   # rather than leaving the fields unset and the packet unread.
   if stop.startswith('W'):
    observed['stop_kind']='process_exit'
    observed['hardware_hit']=False
    observed['inside_jit']=False
    observed['at_armed_address']=False
    return observed
   match=re.search(r'thread:([^;]+)',stop)
   if match:observed['gdb_thread']=match[1];observed['thread_reply']=self.request('Hg'+match[1])
   # QEMU 8.2 KVM synchronizes CPU state in g, but not in p.
   observed['registers_reply']=self.request('g')
   register=self.request('p10');observed['rip_reply']=register
   rip=int.from_bytes(bytes.fromhex(register),'little');observed['rip']=rip
   observed['instruction_reply']=self.request(f'm{rip:x},10')
   observed['inside_jit']=row['address']<=rip<row['address']+row['length']
   observed['at_armed_address']=rip==row['address']
   observed['hardware_hit']=stop.startswith(('T05','S05')) and observed['at_armed_address']
   if self.task_context is not None:
    try:self.observe_task(observed)
    except Exception as error:observed['task_observer_error']=str(error)
   return observed
 def capture(self,row):
  try:
   wanted=(self.task_context or {}).get('expected_comm')
   if wanted:row['expected_comm']=wanted
   while True:
    observed=self.read_stop(row,self.receive())
    if wanted:observed['task_matches_expected_comm']=observed.get('task_comm')==wanted
    row.update(observed)
    if not observed['hardware_hit'] or not wanted or observed['task_matches_expected_comm']:
     if observed['hardware_hit'] and self.on_hit:self.on_hit(self,row)
     break
    row.setdefault('other_task_hits',[]).append(observed)
    # Step past this task's instruction before rearming; leaving an execution
    # breakpoint at the stopped RIP would trap on the same instruction again.
    observed['remove_reply']=self.request(f'z1,{row["address"]:x},1')
    thread=observed.get('gdb_thread','-1')
    observed['step_thread_reply']=self.request('Hc'+thread)
    self.send('s');observed['step_stop']=self.receive()
    self.request('Hc-1')
    if not observed['step_stop'].startswith(('T05','S05')):break
    observed['rearm_reply']=self.request(f'Z1,{row["address"]:x},1')
    if observed['rearm_reply']!='OK':break
    self.send('c')
  except Exception as error:
   row['observer_error']=str(error)
  finally:
   try:row['remove_reply']=self.request(f'z1,{row["address"]:x},1')
   except Exception as error:row['remove_error']=str(error)
   try:self.send('c')
   except Exception as error:row['resume_error']=str(error)
   row['stop_host_ns']=time.monotonic_ns();self.done.set()
 def end(self):
  # No arm ever connected: the guest printed no matching jit line, so there is
  # nothing to interrupt and no row to complete. The run still ends normally.
  if self.sock is None:return
  if not self.done.is_set():self.sock.sendall(b'\x03')
  if self.worker:self.worker.join()
  self.row['guest_completed']=True;self.save()
 def close(self):
  # Never connected, so there is no socket to detach and no row to record on.
  if self.sock is None:return
  # The guest may already be gone, and then both the interrupt and D fail; that
  # is an ordinary end of a run, not an error to raise on.
  try:
   self.sock.sendall(b'\x03');self.rows[-1]['detach_stop']=self.receive()
  except Exception as error:self.rows[-1]['detach_stop_error']=str(error)
  try:reply=self.request('D')
  except Exception as error:reply=str(error)
  self.sock.close();self.rows[-1]['detach_reply']=reply;self.save()
