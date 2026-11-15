"""Shared untimed instruction-pointer observations through QEMU RSP."""
import json
import re
import socket
import threading
import time
from xml.etree import ElementTree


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
  # The kernel GS base is its own register ('k_gs_base'); 'gs_base' is the
  # user base and is not where per-CPU data lives.
  name='k_gs_base' if 'k_gs_base' in self.registers else 'gs_base'
  number=self.register_number(name)
  # The plain annex declares the segment bases 4 bytes wide, which is the
  # architectural selection width, not the 64-bit base the CPU uses. Read the
  # eight bytes at the declared offset so a full base is recovered; fall back
  # to the 'p' packet only if the blob is too short to hold one.
  # QEMU declares the segment bases 4 bytes wide but packs the following
  # register immediately after that width in 'g', so a base straddles two
  # declared slots. Take the value from the next declared offset when the gap
  # is 4 bytes, which is what the recorded blobs show; otherwise use the
  # declared width.
  blob=row.get('registers_reply') or ''
  # The annex's cumulative offsets are right; its declared WIDTHS are 4 for
  # every register, while a segment base is 8 bytes. Taking eight bytes at
  # the declared offset is what reproduces a kernel base
  # (0xffff88810f2e7d40 for left-c17-0, the one recorded hardware hit);
  # four bytes there yields 0xf2e7d4000000000, a truncation.
  offset,_declared=self.offsets.get(name,(None,None))
  width=8 if offset is not None else None
  if offset is not None and width and len(blob) >= (offset+width)*2:
   reply=blob[offset*2:(offset+width)*2]
  else:
   reply=self.request(f'p{number:x}')
  row['gs_base_width']=width
  row['gs_base_reply']=reply
  base=int.from_bytes(bytes.fromhex(reply),'little')
  slot=(base+context['percpu_offset']) & ((1<<64)-1)
  row['current_task_slot']=slot
  # A base that is not a direct-map address belongs to a CPU stopped in user
  # context, where the per-CPU area is not mapped.
  if not (self.page_offset_base <= base < (1<<64)):
   row['gs_base_valid']=False
   row['gs_base_reply']=hex(base)
   return
  row['gs_base_valid']=True
  # Read VIRTUAL memory, not physical. QEMU's stub reads physical memory by
  # default and answers E14 for a physical read on a guest that has started;
  # with qemu.PhyMemMode off it translates virtual addresses, which is what
  # the kernel's own percpu slot is. Verified: m ffffffff81000000 returns
  # kernel text and no subtraction from a direct-map base is needed.
  if not getattr(self,'virtual_memory',False):
   self.request('Qqemu.PhyMemMode:0');self.virtual_memory=True
  reply=self.request(f'm{slot:x},8');row['current_task_reply']=reply
  task=int.from_bytes(bytes.fromhex(reply),'little');row['observed_task']=task
  if 'expected_task' in context:
   row['task_matches_application']=task==context['expected_task']
  # The task's own name says what context ran the version: the application's
  # name for a direct call, or a worker's name (`kworker/…`, `rcu_gp`) when
  # deferred work executed it. The offset is the image BTF's task_struct.comm.
  if 'comm_offset' in context:
   row['comm_reply']=self.request(f'm{task+context["comm_offset"]:x},16')
   raw=bytes.fromhex(row['comm_reply'])
   row['task_comm']=raw.split(b'\0',1)[0].decode(errors='replace')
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
 def capture(self,row):
  try:
   stop=self.receive();row['stop_packet']=stop
   # W<code> is the guest finishing, not the breakpoint: QEMU reports the
   # process exit on the same socket. Job 970 armed correctly and the guest ran
   # to completion, so the first packet was W00 and every register read after
   # it failed on the closed socket. Record that as "armed, never entered"
   # rather than leaving the fields unset and the packet unread.
   if stop.startswith('W'):
    row['stop_kind']='process_exit'
    row['hardware_hit']=False
    row['inside_jit']=False
    row['at_armed_address']=False
    return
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
   if self.task_context is not None:
    try:self.observe_task(row)
    except Exception as error:row['task_observer_error']=str(error)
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
  # The guest may already be gone, and then both the interrupt and D fail; that
  # is an ordinary end of a run, not an error to raise on.
  try:
   self.sock.sendall(b'\x03');self.rows[-1]['detach_stop']=self.receive()
  except Exception as error:self.rows[-1]['detach_stop_error']=str(error)
  try:reply=self.request('D')
  except Exception as error:reply=str(error)
  self.sock.close();self.rows[-1]['detach_reply']=reply;self.save()
