"""One untimed first-arm replay with the published page-lifecycle component."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT))
from experiments.perf.realtime.run import collect_ros2


def guest_head_watch(seeds=(), refill=False):
    """Record Linux perf breakpoint samples; this body is staged in the guest."""
    import array
    import ctypes
    import fcntl
    import json
    import mmap
    import os
    import re
    import select
    import struct
    import threading
    import time
    libc = ctypes.CDLL(None, use_errno=True)
    # The reported userspace PID need not name the same task-list PID. Give
    # this observation process a comm that the stopped Native can read too.
    owner_name_result = libc.prctl(15,ctypes.c_char_p(b'ptview-perf'),0,0,0)
    owner_comm = 'ptview-perf' if owner_name_result == 0 else None
    port = os.open('/dev/vport0p1', os.O_WRONLY)
    lock, seen = threading.Lock(), set()
    streams = {cpu: [] for cpu in range(os.cpu_count())}
    deferred = []
    def report(row):
        print('PTVIEW_PERF '+json.dumps(row), flush=True)
    def drain(cpu):
        tails = {}
        try:
            while True:
                for fd, ring, identity in streams[cpu]:
                    offset, size = struct.unpack_from('<QQ', ring, 1040)
                    tail = tails.get(fd,0)
                    head = struct.unpack_from('<Q', ring, 1024)[0]
                    if head - tail > size:
                        report(dict(event='reader_overrun',id=identity,bytes=head-tail))
                        tail = head
                    at, length = tail % size, head - tail
                    data = (ring[offset+at:offset+min(at+length,size)] +
                            ring[offset:offset+max(0,at+length-size)])
                    with lock:
                        while data: data = data[os.write(port,data):]
                    tails[fd] = head
                    struct.pack_into('<Q', ring, 1032, head)
                time.sleep(.002)
        except Exception as error:
            report(dict(event='reader_error',cpu=cpu,error=str(error)))
    # Start the fixed collector set before setting any event's one-shot filter.
    for cpu in streams:
        threading.Thread(target=drain,args=(cpu,),daemon=True).start()
    tids = [t.native_id for t in threading.enumerate() if t.native_id]
    exclude = ' && '.join('common_pid != '+str(tid) for tid in tids)
    # Standard perf RAW records retain pointer fields without trace_printk's
    # %p rendering. The format is the running kernel's own tracepoint ABI.
    import subprocess
    from pathlib import Path
    trace = Path('/sys/kernel/tracing')
    if not (trace/'events/kmem/kmalloc/id').exists():
        subprocess.run(['/bin/busybox','mount','-t','tracefs','tracefs',str(trace)])
    def open_raw(name, event, expression):
        descriptors = []
        for cpu in streams:
            try:
                attr = ctypes.create_string_buffer(128)
                struct.pack_into('<IIQQQQQ',attr,0,2,128,int((event/'id').read_text()),1,0x104a6,0,1|4|16|64)
                fd = libc.syscall(298,ctypes.byref(attr),-1,cpu,-1,8)
                if fd < 0: raise OSError(ctypes.get_errno(),'perf_event_open')
                if expression:
                    # A seeded expression can exceed Python's immutable
                    # ioctl argument limit. Mutable buffers pass their full
                    # storage directly, retaining the kernel's filter parser.
                    fcntl.ioctl(fd,0x40082406,bytearray(expression.encode()+b'\0'),True)
                report(dict(event='observer_filter',cpu=cpu,name=name,threads=len(tids),errno=0))
                identity = array.array('Q',[0]);fcntl.ioctl(fd,0x80082407,identity,True)
                ring = mmap.mmap(fd,33*4096,flags=mmap.MAP_SHARED|mmap.MAP_POPULATE,
                                 prot=mmap.PROT_READ|mmap.PROT_WRITE)
                streams[cpu].append((fd,ring,identity[0]))
                report(dict(event='raw_tracepoint',name=name,cpu=cpu,id=identity[0],errno=0,
                    sample_type=0x104a6,format=(event/'format').read_text(),pid=os.getpid(),
                    owner_comm=owner_comm,owner_name_result=owner_name_result,
                    ring_address=ctypes.addressof(ctypes.c_char.from_buffer(ring)),ring_bytes=len(ring)))
                if refill and name.startswith('ptview_refill_'): deferred.append(fd)
                else: fcntl.ioctl(fd,0x2400,0)
                descriptors.append(fd)
            except OSError as error:
                report(dict(event='raw_tracepoint',name=name,cpu=cpu,errno=error.errno))
        return descriptors
    # Follow decision ownership from its original allocation; all-page events
    # hid that interval under loss and traced the virtio sink's own allocator.
    for name, site in (('kmalloc',0xffffffff813e03df),('kfree',0xffffffff813def39)):
        event = trace/('events/kmem/'+name)
        open_raw(name,event,'call_site == '+hex(site)+' && '+exclude)
    # The six Native mutation probes used this same instruction boundary.
    # Software samples cover the interval before asynchronous head notices.
    # The bounded host reader selects malformed unlinks from the complete
    # compressed stream. No allocator is replaced.
    def register_probe(definition):
        # seq_lseek rejects SEEK_END. TextIO append seeks during open, before
        # issuing a write; use the same write-only operation as shell echo.
        fd = os.open(trace/'kprobe_events', os.O_WRONLY | os.O_APPEND)
        try:
            os.write(fd, definition.encode())
        finally:
            os.close(fd)
    def probe_error(event, error):
        report(dict(event=event,errno=error.errno))
        # Keep the kernel parser's own diagnostic with the guest transcript.
        # The session reader reports only the registration errno and counts.
        try: report(dict(event='probe_error_log',source=event,text=(trace/'error_log').read_text()[-4096:]))
        except OSError: pass
    def watch_head(row, cpu):
        address = row['address']
        attr = ctypes.create_string_buffer(128)
        flags = 4 | 16 | 64 | (1 << 22)
        struct.pack_into('<IIQQQQQIIQQ', attr, 0, 5, 128, 0, 1, 0x500af, 0, flags, 1, 2, address, 8)
        struct.pack_into('<Q', attr, 96, 0xff03ff)
        fd = libc.syscall(298, ctypes.byref(attr), -1, cpu, -1, 8)
        registration = dict(event='register', zone=row['zone'], cpu=cpu,
                            owner_cpu=row['cpu'], address=address)
        if fd < 0:
            report(dict(registration, errno=ctypes.get_errno()))
            return
        identity = array.array('Q', [0]);fcntl.ioctl(fd, 0x80082407, identity, True)
        ring = mmap.mmap(fd, 33*4096, flags=mmap.MAP_SHARED, prot=mmap.PROT_READ | mmap.PROT_WRITE)
        streams[cpu].append((fd,ring,identity[0]))
        report(dict(registration, errno=0, id=identity[0]))
    all_cpu_writes = any(row.get('all_cpu_writes') for row in seeds)
    if all_cpu_writes:
        # Normal-zone unmovable heads are watched on the requested CPUs.
        # Foreign-only mode avoids trapping ordinary local allocations.
        # No software allocator probe runs in this mode.
        for row in seeds:
            report(dict(row,event='head_seed'))
            for cpu in streams:
                if row.get('foreign_cpu_writes') and cpu == row['cpu']:
                    continue
                watch_head(row, cpu)
        report(dict(event='ready', sample_type=0x500af, sample_regs_intr=0xff03ff))
        kmsg = os.open('/dev/kmsg', os.O_RDONLY | os.O_NONBLOCK)
        poll = select.poll();poll.register(kmsg, select.POLLIN)
        while True:
            if not poll.poll(100): continue
            try: text = os.read(kmsg, 8192).decode(errors='replace')
            except BlockingIOError: continue
            except OSError as error:
                report(dict(event='kmsg_error', errno=error.errno));continue
            match = re.search(r'PTVIEW_WATCH zone=(\d+) cpu=(\d+) head=([0-9a-f]+)', text)
            if match:
                zone, cpu, address = int(match[1]), int(match[2]), int(match[3],16)
                report(dict(event='head_notice',zone=zone,cpu=cpu,address=address))
                report(dict(event='seed_correspondence',zone=zone,cpu=cpu,
                    matched=any(row['zone']==zone and row['cpu']==cpu and row['address']==address for row in seeds)))
    seeded_heads = {row['address'] + 16 * index for row in seeds for index in range(3)}
    for row in seeds:
        report(dict(row,event='head_seed'))
    try:
        register_probe('p:ptview_unlink_before __rmqueue_pcplist+0x7eb '
                       'page=%ax:u64 node=%cx:u64 next=%dx:u64 prev=%si:u64 head=%r13:u64\n')
        report(dict(event='unlink_probe',errno=0))
        expression = exclude
        if refill:
            # Select the observed earlier malformed shape without trapping
            # every valid removal. PCP heads are below vmemmap; a page node
            # in prev is the missing predecessor evidence, not a refusal.
            # Registration itself has reached the allocator fault. Include
            # observer threads at this sparse boundary, rather than hiding
            # their malformed unlink along with their ordinary allocations.
            expression = 'prev >= 0xffffea0000000000 || next == 0 || prev == 0xdead000000000122'
        elif seeded_heads:
            expression = '('+' || '.join('(head == '+hex(head)+' && prev != '+hex(head)+')'
                                         for head in sorted(seeded_heads))+') && '+exclude
        fds = open_raw('ptview_unlink_before',trace/'events/kprobes/ptview_unlink_before',expression)
        report(dict(event='unlink_filter',mode='page_prev' if refill else ('seeded_invalid' if seeded_heads else 'all_heads'),
                    heads=len(seeded_heads),opened=len(fds),expected=len(streams)))
    except OSError as error:
        probe_error('unlink_probe',error)
    if refill:
        # Native rmqueue_bulk is inlined here. At +0x6f2 RCX is the old
        # tail, RDI the buddy page, R12 the PCP head, RAX its new list node.
        # +0x702 follows all four list_add_tail stores. Observe both sides
        # before the subsequent list_del, with no hardware watchpoints.
        for name, offset in (('ptview_refill_before',0x6f2),('ptview_refill_after',0x702)):
            try:
                register_probe('p:'+name+' __rmqueue_pcplist+'+hex(offset)+
                    ' page=%di:u64 node=%ax:u64 prev=%cx:u64 head=%r12:u64 '
                    'first=+0(%r12):u64 last=+8(%r12):u64\n')
                report(dict(event='refill_probe',name=name,errno=0))
                fds = open_raw(name,trace/('events/kprobes/'+name),'')
                report(dict(event='refill_filter',name=name,opened=len(fds),expected=len(streams)))
            except OSError as error:
                probe_error('refill_probe',error)
        # Both insertion boundaries now exist. Enable this paired source
        # before the unrelated linked-free probe allocates its own rings:
        # 2371 faulted during that later registration and lost the entire
        # already-prepared refill interval while waiting for global ready.
        for fd in deferred:
            fcntl.ioctl(fd,0x2400,0)
        deferred.clear()
    try:
        register_probe('p:ptview_free_linked free_frozen_page_commit+0x55 '
                       'page=%dx:u64 next=+8(%dx):u64 prev=+16(%dx):u64 '
                       'head=%di:u64 first=%r10:u64\n')
        report(dict(event='linked_free_probe',errno=0))
        expression = ('((next >= 0xffff888000000000 && next < 0xffffc88000000000) || '
                      '(prev >= 0xffff888000000000 && prev < 0xffffc88000000000)) && '+exclude)
        if seeded_heads:
            expression = '('+' || '.join('(next == '+hex(head)+' || prev == '+hex(head)+')'
                                         for head in sorted(seeded_heads))+') && '+exclude
        fds = open_raw('ptview_free_linked',trace/'events/kprobes/ptview_free_linked',expression)
        report(dict(event='linked_free_filter',mode='direct_map_links',opened=len(fds),expected=len(streams)))
    except OSError as error:
        probe_error('linked_free_probe',error)
    # Any remaining deferred sources begin only after their setup completes.
    for fd in deferred:
        fcntl.ioctl(fd,0x2400,0)
    kmsg = os.open('/dev/kmsg', os.O_RDONLY | os.O_NONBLOCK)
    poll = select.poll();poll.register(kmsg, select.POLLIN)
    report(dict(event='ready', sample_type=0x500af, sample_regs_intr=0xff03ff))
    while True:
        if not poll.poll(100): continue
        try: text = os.read(kmsg, 8192).decode(errors='replace')
        except BlockingIOError: continue
        except OSError as error:
            report(dict(event='kmsg_error', errno=error.errno));continue
        match = re.search(r'PTVIEW_WATCH zone=(\d+) cpu=(\d+) head=([0-9a-f]+)', text)
        if not match: continue
        zone, cpu, address = match.groups()
        zone, cpu, address = int(zone), int(cpu), int(address,16)
        report(dict(event='head_notice',zone=zone,cpu=cpu,address=address))
        if address in seen: continue
        seen.add(address)
        if seeded_heads or refill:
            # Seed coverage is reported beside the actual notification; it
            # never refuses or changes publication. No high-volume head trap.
            report(dict(event='seed_correspondence',zone=zone,cpu=cpu,
                        matched=address in seeded_heads))
            continue
        # Head notices only add hardware writer observations. Software
        # sources already cover every head on every execution CPU.
        watch_head(dict(zone=zone,cpu=cpu,address=address), cpu)



class CompressedPerfStream:
    """Stream the existing virtio chardev into gzip without a raw disk copy."""
    def __init__(self, out):
        import socket
        import tempfile
        import threading
        self.out, self.bytes, self.error = Path(out), 0, None
        self.compressed_limit_bytes = 1 << 30
        self.compressed_limit_reached = False
        self.tmp = tempfile.TemporaryDirectory(prefix='ptview-stream-')
        self.path = str(Path(self.tmp.name)/'socket')
        self.server = socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
        self.server.bind(self.path);self.server.listen(1);self.server.settimeout(.2)
        self.stopping = threading.Event()
        self.thread = threading.Thread(target=self.run,daemon=True);self.thread.start()

    def run(self):
        import gzip
        import socket
        connection = None
        try:
            with gzip.open(self.out/'allocator.trace.gz','wb',compresslevel=1) as stream:
                while not self.stopping.is_set() and connection is None:
                    try:connection,_ = self.server.accept()
                    except socket.timeout:continue
                if connection is None:return
                connection.settimeout(.2)
                while not self.stopping.is_set():
                    try:data=connection.recv(1024*1024)
                    except socket.timeout:continue
                    if not data:break
                    stream.write(data);self.bytes += len(data)
                    if stream.fileobj.tell() >= self.compressed_limit_bytes:
                        self.compressed_limit_reached = True
                        break
        except Exception as error:self.error=repr(error)
        finally:
            if connection is not None:connection.close()

    def finish(self):
        self.stopping.set();self.thread.join();self.server.close();self.tmp.cleanup()
        (self.out/'perf-stream.json').write_text(json.dumps(dict(bytes=self.bytes,
            error=self.error,compression='gzip-1',compressed_limit_bytes=self.compressed_limit_bytes,
            compressed_limit_reached=self.compressed_limit_reached,
            boundary='Collector stop or compressed size bound may omit a still-running guest tail.'))+'\n')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tree', type=Path, required=True)
    p.add_argument('--applications', type=Path, required=True)
    p.add_argument('--config', type=Path, required=True)
    p.add_argument('--package', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--prepare-only', action='store_true')
    p.add_argument('--wall-seconds', type=float, default=600, help='wall-clock bound for this untimed diagnostic')
    p.add_argument('--analyze-pages', action='store_true', help='stream retained page-source records without starting a guest')
    p.add_argument('--analyze-decisions', action='store_true', help='read retained perf data without starting a guest')
    p.add_argument('--analyze-ring-tail', action='store_true', help='use the same reader on stopped-guest perf tails, separately from exported records')
    p.add_argument('--watch-pcp', action='store_true', help='untimed head writes and filtered malformed unlinks for all notified order0 PCP heads')
    p.add_argument('--watch-seed', type=Path, help='retained perf report supplying observed head addresses before asynchronous notifications')
    p.add_argument('--watch-normal-head-writes', action='store_true', help='observe each seeded Normal-zone unmovable head on every CPU, without software allocator probes')
    p.add_argument('--watch-foreign-head-writes', action='store_true', help='in Normal-head mode observe each head only from CPUs other than its owner')
    p.add_argument('--watch-refill', action='store_true', help='observe buddy-to-PCP tail insertions and sparse malformed removals without hardware watches')
    p.add_argument('--observe-stall', action='store_true', help='untimed stopped-CPU snapshot at the first recorded allocator fault or RCU stall')
    p.add_argument('--snapshot-after-seconds', type=float,
                   help='one untimed CPU/stack snapshot after first serial output; disables software lifecycle probes')
    a = p.parse_args()
    if a.analyze_pages:
        page_report(a.out)
        return
    if a.analyze_decisions:
        decision_report(a.out)
        return
    if a.analyze_ring_tail:
        decision_report(a.out, trace_name='perf-ring-tail.trace')
        return
    config = json.loads(a.config.read_text())
    config.update(loop_mode='workloads', bootstrap_package=str(a.package),
                  page_lifecycle_ring=False if a.snapshot_after_seconds is not None else 'perf' if a.watch_pcp else True,
                  pcp_watch_refill=a.watch_refill)
    if a.watch_seed:
        import gzip
        seed = json.loads(gzip.decompress(a.watch_seed.read_bytes()))
        config['pcp_watch_seeds'] = [{k:r[k] for k in ('zone','cpu','address')}
            for r in seed['registrations'] if r.get('event') == 'register' and r.get('errno') == 0]
        if a.watch_normal_head_writes:
            config['pcp_watch_seeds'] = [dict(row,all_cpu_writes=True,
                                            foreign_cpu_writes=a.watch_foreign_head_writes)
                for row in config['pcp_watch_seeds'] if row['zone']==1]
    a.out.mkdir(parents=True, exist_ok=True)
    capture = None if a.prepare_only or a.snapshot_after_seconds is not None else CompressedPerfStream(a.out)
    chardev = ('file,id=ptviewtrace,path='+str(a.out/'allocator.trace') if capture is None else
               'socket,id=ptviewtrace,path='+capture.path+',server=off')
    if a.snapshot_after_seconds is None:
        config['extra_qemu_args'] = list(config.get('extra_qemu_args', [])) + [
            '-chardev', chardev,
            '-device', 'virtio-serial-pci,id=ptviewserial',
            '-device', 'virtserialport,bus=ptviewserial.0,nr=1,chardev=ptviewtrace,name=ptview-pages']
    record = dict(untimed=True, image_build=False, original_first_arm=True,
                  stopped_cpu_observation=a.observe_stall or a.snapshot_after_seconds is not None,
                  question=('Which CPU instructions and stacks are active during the silent bootstrap phase?'
                            if a.snapshot_after_seconds is not None else 'Which first-node unlink has a prev different from its notified PCP head before publication fails?'
                            if a.watch_pcp else 'Which retained ptview page is returned before the PCP unlink fails?'),
                  snapshot_after_seconds=a.snapshot_after_seconds,
                  sequence=('one scheduled CPU/stack snapshot, no lifecycle probes' if a.snapshot_after_seconds is not None else 'console lifecycle records' if a.watch_pcp else
                            'existing printk ring sequence from /dev/kmsg'), config=config)
    (a.out/'diagnostic.json').write_text(json.dumps(record, indent=2)+'\n')
    import signal
    import time
    started = time.monotonic()
    def wall_expired(signum, frame):
        (a.out/'wall-clock.json').write_text(json.dumps(dict(
            limit_seconds=a.wall_seconds, elapsed_seconds=time.monotonic()-started,
            expired=True))+'\n')
        raise TimeoutError('untimed diagnostic wall-clock limit')
    signal.signal(signal.SIGALRM, wall_expired)
    signal.setitimer(signal.ITIMER_REAL, a.wall_seconds)
    try:
        if (a.observe_stall or a.snapshot_after_seconds is not None) and not a.prepare_only:
            import tempfile
            with tempfile.TemporaryDirectory(prefix='ptview-watch-') as tmp:
                observer = PageWriteObservation(Path(tmp)/'gdb', a.out, a.tree/'inputs/native.vmlinux',
                    stall_only=a.observe_stall, snapshot_after_seconds=a.snapshot_after_seconds,
                    capture_perf=a.watch_pcp)
                config['extra_qemu_args'] = list(config.get('extra_qemu_args', [])) + [
                    '-gdb', 'unix:'+str(observer.path)+',server=on,wait=off']
                try:
                    collect_ros2(a.tree, a.applications, a.out/'00-native-workloads', 'native',
                        config, interference=True, keep_failed=True, serial_observer=observer.serial)
                finally:
                    observer.finish()
        else:
            collect_ros2(a.tree, a.applications, a.out/'00-native-workloads', 'native',
                         config, interference=True, keep_failed=True, prepare_only=a.prepare_only)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        if capture is not None:capture.finish()




def lifecycle_report(out):
    """Retain ring/register correspondence without printing guest error text."""
    import gzip
    import re
    from collections import Counter
    arm = Path(out)/'00-native-workloads'
    path = arm/'run-serial.log.gz'
    text = gzip.decompress(path.read_bytes()).decode(errors='replace')
    lines = text.splitlines()
    events = {}
    pattern = re.compile(r'\d+,(\d+),\d+,[^;]*;PTVIEW ([\w.]+) pfn=([0-9a-f]+) page=([0-9a-f]+) cpu=(\d+) owner=([0-9a-f]+)')
    for line in lines:
        m = pattern.search(line)
        if m:
            seq, function, pfn, page, cpu, owner = m.groups()
            events[int(seq)] = dict(sequence=int(seq), function=function,
                pfn=int(pfn,16), page=int(page,16), cpu=int(cpu), owner=int(owner,16))
    pcp_snapshots, node_snapshots = [], []
    prefix_pattern = re.compile(r'\d+,(\d+),\d+,[^;]*;')
    pcp_pattern = re.compile(r'PTVIEW_PCP ([\w.]+) owner=([0-9a-f]+) cpu=(\d+) index=(\d+) head=([0-9a-f]+) first=([0-9a-f]+)')
    node_pattern = re.compile(r'PTVIEW_NODE ([\w.]+) owner=([0-9a-f]+) page=([0-9a-f]+) next=([0-9a-f]+) prev=([0-9a-f]+)')
    for line in lines:
        prefix = prefix_pattern.search(line)
        if not prefix:
            continue
        sequence = int(prefix[1])
        m = pcp_pattern.search(line)
        if m:
            phase, owner, cpu, index, head, first = m.groups()
            owner = int(owner,16)
            roots = [e for e in events.values() if e['function']=='ebpfos_ptview_bind.root'
                     and e['owner']==owner and e['sequence']<sequence]
            root = max(roots,key=lambda e:e['sequence']) if roots else None
            pcp_snapshots.append(dict(sequence=sequence,phase=phase,owner=owner,
                cpu=int(cpu),index=int(index),head=int(head,16),first=int(first,16),
                root_sequence=root['sequence'] if root else None,
                root_at_head=(int(first,16)==root['page']+8) if root else None))
        m = node_pattern.search(line)
        if m:
            phase, owner, page, next_page, prev_page = m.groups()
            node_snapshots.append(dict(sequence=sequence,phase=phase,owner=int(owner,16),
                page=int(page,16),next=int(next_page,16),prev=int(prev_page,16)))
    frames = []
    for index, line in enumerate(lines):
        m = re.search(r'RIP:.*\b(__rmqueue_pcplist)\+0x([0-9a-f]+)',line)
        if not m:
            continue
        prefix = re.search(r'\d+,(\d+),\d+,[^;]*;',line)
        sequence = int(prefix[1]) if prefix else None
        registers = {}
        for following in lines[index+1:index+17]:
            if 'Call Trace:' in following:
                break
            registers.update((n,int(v,16)) for n,v in re.findall(
                r'\b(RAX|RBX|RCX|RDX|RSI|RDI|RBP|R0[89]|R1[0-5]): ([0-9a-f]{16})',following))
        matches = []
        for event in events.values():
            if sequence is not None and event['sequence'] >= sequence:
                continue
            for register, value in registers.items():
                # page->pcp_list shares the first union after flags. Include
                # adjacent descriptor words as candidates, never as proof.
                delta = value-event['page']
                if delta in (0,8,16):
                    matches.append(dict(register=register, descriptor_offset=delta,
                                        event=event))
        frames.append(dict(function=m[1], offset=m[2], ring_sequence=sequence,
                           registers=registers, page_correspondences=matches))
    result = dict(serial_lines=len(lines), ring_records=len(events),
        functions=dict(Counter(e['function'] for e in events.values())),
        completion_markers=text.count('RT_COMPONENT_COMPLETE'),
        events=list(events.values()), allocator_frames=frames,
        pcp_snapshots=pcp_snapshots, node_snapshots=node_snapshots,
        boundary='Address correspondence is a candidate; instruction/register and owner lifetime establish the writer.')
    (Path(out)/'lifecycle.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(ring_records=len(events), allocator_frames=len(frames),
                          matched_addresses=sum(len(x['page_correspondences']) for x in frames),
                          pcp_snapshots=len(pcp_snapshots), node_snapshots=len(node_snapshots),
                          root_at_head=sum(x['root_at_head'] is True for x in pcp_snapshots))))
    return result


class PageWriteObservation:
    """Snapshot all vCPUs at a recorded fault or stall."""
    def __init__(self, path, out, native, *, stall_only=False, snapshot_after_seconds=None, capture_perf=False):
        from threading import Event, Lock
        self.path, self.out = path, out
        self.stopping = Event()
        self.buffer, self.worker = b'', None
        self.snapshot_after_seconds, self.timer = snapshot_after_seconds, None
        self.start_lock = Lock()
        self.perf_rings, self.capture_perf = [], capture_perf
        self.task_layout = None
        if snapshot_after_seconds is not None or capture_perf:
            from tools.aot.elf import btf_dump
            import subprocess
            wanted = {'task_struct', 'thread_struct', 'inactive_task_frame', 'mm_struct'}
            records = {row['id']:row for row in btf_dump(native)}
            types = {row['name']:row for row in records.values()
                     if row.get('kind') == 'STRUCT' and row.get('name') in wanted}
            def members(row, base=0):
                for member in row['members']:
                    offset = base + member['bits_offset']//8
                    if member['name'] == '(anon)':
                        yield from members(records[member['type_id']], offset)
                    else:
                        yield member['name'], offset
            fields = {name:dict(members(row)) for name,row in types.items()}
            symbols = subprocess.check_output(['nm', '-n', str(native)], text=True)
            init_task = next(int(row.split()[0], 16) for row in symbols.splitlines()
                             if len(row.split()) == 3 and row.split()[2] == 'init_task')
            self.task_layout = dict(init_task=init_task, fields=fields,
                task_bytes=types['task_struct']['size'], frame_bytes=types['inactive_task_frame']['size'])
            (out/'task-layout.json').write_text(json.dumps(self.task_layout, indent=2)+'\n')

    def begin_observation(self):
        import threading
        with self.start_lock:
            if self.stopping.is_set() or self.worker is not None:
                return
            self.worker = threading.Thread(target=self.observe, daemon=True)
            self.worker.start()

    def serial(self, process, data):
        import threading
        if self.snapshot_after_seconds is not None and self.timer is None:
            self.timer = threading.Timer(self.snapshot_after_seconds, self.begin_observation)
            self.timer.daemon = True
            self.timer.start()
        self.buffer += data
        lines = self.buffer.split(b'\n'); self.buffer = lines.pop()
        for raw in lines:
            if b'PTVIEW_PERF ' in raw:
                try:
                    row = json.JSONDecoder().raw_decode(raw.split(b'PTVIEW_PERF ',1)[1].decode())[0]
                    if row.get('event') == 'raw_tracepoint' and row.get('ring_address'):
                        self.perf_rings.append(row)
                except (ValueError,UnicodeError):
                    pass
            if b'rcu: INFO' in raw or b'BUG:' in raw:
                self.begin_observation()

    def observe(self):
        import socket
        from tools.kvm_guest.observation import JitObservation
        engine = JitObservation(self.path, self.out)
        with (self.out/'page-writes.jsonl').open('a', buffering=1) as log:
            def record(row):
                log.write(json.dumps(row)+'\n')
            try:
                engine.sock = socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
                engine.sock.connect(str(self.path))
                record(dict(event='initial_stop', stop=engine.request('?'),
                    scheduled_snapshot_seconds=self.snapshot_after_seconds))
                engine.register_number('rip')
                self.capture_stall(engine, record)
                if self.capture_perf:
                    self.capture_rings(engine, record)
                if self.snapshot_after_seconds is not None:
                    self.capture_tasks(engine, record)
            except Exception as error:
                record(dict(event='observer_error',error=str(error)))
            finally:
                try: engine.request('D')
                except Exception as error:record(dict(event='detach_error',error=str(error)))
                if engine.sock:engine.sock.close()

    def capture_stall(self, engine, record):
        """Read all stopped vCPUs once; arm no instruction or write breakpoint."""
        threads = []
        reply = engine.request('qfThreadInfo')
        while reply.startswith('m'):
            threads.extend(reply[1:].split(','))
            reply = engine.request('qsThreadInfo')
        record(dict(event='stall_threads', threads=threads, terminal_reply=reply))
        for thread in threads:
            selected = engine.request('Hg'+thread)
            row = engine.read_stop(dict(address=0, length=0), '')
            row['snapshot_context'] = 'selected vCPU after the recorded initial stop'
            blob = bytes.fromhex(row['registers_reply'])
            registers = {name:int.from_bytes(blob[offset:offset+size], 'little')
                for name,(offset,size) in engine.offsets.items()}
            rsp, rbp = registers['rsp'], registers['rbp']
            end = (rsp | 16383)+1  # Frozen x86 THREAD_SIZE is 16 KiB.
            chunks = []
            for address in range(rsp, end, 1024):
                chunks.append(dict(address=address, reply=engine.request(
                    f'm{address:x},{min(1024,end-address):x}')))
            frames, seen = [], set()
            while rsp <= rbp < end-16 and rbp not in seen:
                seen.add(rbp)
                reply = engine.request(f'm{rbp:x},10')
                frame = dict(address=rbp, reply=reply);frames.append(frame)
                if len(reply)!=32 or any(c not in '0123456789abcdefABCDEF' for c in reply):break
                raw = bytes.fromhex(reply)
                frame['return_address'] = int.from_bytes(raw[8:16], 'little')
                rbp = int.from_bytes(raw[:8], 'little')
            record(dict(event='stall_cpu', thread=thread, selected=selected,
                registers=registers, stack_chunks=chunks, frames=frames, **row))

    def capture_rings(self, engine, record):
        """Read pending perf bytes through the owning mm, without changing tails.

        The collector may stop scheduling at an allocator fault. Keep both
        the complete stopped ring and its undrained interval. The latter is
        decoded separately: bytes sent just before data_tail advances can
        overlap the exported stream.
        """
        import gzip
        rings = list(self.perf_rings)
        fields = self.task_layout['fields']
        def memory(address, length):
            return b''.join(bytes.fromhex(engine.request(f'm{at:x},{min(1024,address+length-at):x}'))
                            for at in range(address,address+length,1024))
        def word(address):
            return int.from_bytes(memory(address,8),'little')
        owners = {}
        task = self.task_layout['init_task']
        seen, task_rows = set(), []
        wanted = {r['pid'] for r in rings}
        while task not in seen and len(seen) < 512 and wanted-set(owners):
            seen.add(task)
            pid = int.from_bytes(memory(task+fields['task_struct']['pid'],4),'little')
            comm = memory(task+fields['task_struct']['comm'],16).split(b'\0',1)[0].decode(errors='replace')
            mm = word(task+fields['task_struct']['mm'])
            task_rows.append(dict(task=task,pid=pid,comm=comm,mm=mm))
            matched = [r for r in rings if (comm == r.get('owner_comm') if r.get('owner_comm') else pid == r['pid'])]
            if matched and mm:
                pgd = word(mm+fields['mm_struct']['pgd'])
                for ring in matched:
                    owners[ring['pid']] = dict(pgd=pgd,task=task,pid=pid,comm=comm,mm=mm)
            task = word(task+fields['task_struct']['tasks'])-fields['task_struct']['tasks']
        (self.out/'perf-ring-tasks.json.gz').write_bytes(gzip.compress(json.dumps(task_rows).encode(),1))
        record(dict(event='perf_ring_owners',rings=len(rings),owners=len(owners),tasks=len(seen),
                    matches=list(owners.values()),returned_to_init=task==self.task_layout['init_task']))
        with gzip.open(self.out/'perf-rings.jsonl.gz','wt',compresslevel=1) as raw, \
                gzip.open(self.out/'perf-ring-tail.trace.gz','wb',compresslevel=1) as trace:
            for ring in rings:
                row = dict(registration=ring)
                try:
                    owner = owners.get(ring['pid'])
                    if owner is None:raise ValueError('observer process not found in stopped task list')
                    pgd = owner['pgd']
                    row['owner'] = owner
                    def user_memory(address,length):
                        chunks = []
                        while length:
                            table = pgd
                            for shift in (39,30,21,12):
                                entry = word(table+((address>>shift)&511)*8)
                                if not entry&1:raise ValueError('unmapped stopped ring page')
                                if shift == 12 or (shift in (30,21) and entry&128):
                                    physical = (entry&0x000ffffffffff000&~((1<<shift)-1))+(address&((1<<shift)-1))
                                    break
                                table = 0xffff888000000000+(entry&0x000ffffffffff000)
                            size = min(length,4096-(address&4095))
                            chunks.append(memory(0xffff888000000000+physical,size))
                            address += size;length -= size
                        return b''.join(chunks)
                    import struct
                    head,tail,offset,size = struct.unpack('<QQQQ',user_memory(ring['ring_address']+1024,32))
                    data = user_memory(ring['ring_address']+offset,size)
                    row.update(head=head,tail=tail,data_offset=offset,data_size=size,data_hex=data.hex())
                    pending = head-tail
                    row['overwritten'] = pending>size
                    if 0 <= pending <= size:
                        at = tail%size
                        pending_data = data[at:at+pending]+data[:max(0,at+pending-size)]
                        trace.write(pending_data)
                        row['tail_bytes'] = len(pending_data)
                    record(dict(event='perf_ring_snapshot',cpu=ring['cpu'],name=ring['name'],
                        pending_bytes=pending,overwritten=row['overwritten'],tail_bytes=row.get('tail_bytes',0)))
                except Exception as error:
                    row['error'] = str(error)
                    record(dict(event='perf_ring_error',cpu=ring['cpu'],name=ring['name'],error=str(error)))
                raw.write(json.dumps(row)+'\n')

    def capture_tasks(self, engine, record):
        """Read process leaders and their saved stacks while CPUs are stopped.

        The task list and saved switch-frame layout come from this Native's
        BTF. Raw stacks are compressed; no guest code or breakpoint is added.
        Running-task saved SPs can be stale, so these are observations rather
        than an unwind proof or an assertion about every thread in a group.
        """
        import gzip
        layout = self.task_layout
        task_fields = layout['fields']['task_struct']
        thread_fields = layout['fields']['thread_struct']
        frame_fields = layout['fields']['inactive_task_frame']
        def memory(address, length):
            chunks = [bytes.fromhex(engine.request(f'm{at:x},{min(1024,address+length-at):x}'))
                      for at in range(address, address+length, 1024)]
            return b''.join(chunks)
        def integer(raw, offset, width=8):
            return int.from_bytes(raw[offset:offset+width], 'little')
        task = layout['init_task']
        seen = set()
        with gzip.open(self.out/'task-stacks.jsonl.gz', 'wt', compresslevel=1) as stream:
            while task not in seen and len(seen) < 512:
                seen.add(task)
                try:
                    raw = memory(task, layout['task_bytes'])
                    row = dict(event='saved_task', task=task,
                        pid=integer(raw, task_fields['pid'], 4),
                        tgid=integer(raw, task_fields['tgid'], 4),
                        state=integer(raw, task_fields['__state'], 4),
                        comm=raw[task_fields['comm']:task_fields['comm']+16].split(b'\0',1)[0].decode(errors='replace'),
                        mm=integer(raw, task_fields['mm']),
                        stack=integer(raw, task_fields['stack']),
                        saved_sp=integer(raw, task_fields['thread']+thread_fields['sp']))
                    if row['stack'] and row['saved_sp']:
                        stack = memory(row['stack'], 16384)
                        row['stack_bytes_hex'] = stack.hex()
                        offset = row['saved_sp']-row['stack']
                        if 0 <= offset <= len(stack)-layout['frame_bytes']:
                            row['saved_return'] = integer(stack, offset+frame_fields['ret_addr'])
                            bp = integer(stack, offset+frame_fields['bp'])
                            frames = []
                            while row['stack'] <= bp < row['stack']+len(stack)-16 and bp not in frames:
                                frames.append(bp)
                                bp = integer(stack, bp-row['stack'])
                            row['frame_returns'] = [integer(stack, bp-row['stack']+8) for bp in frames]
                    stream.write(json.dumps(row)+'\n')
                    task = integer(raw, task_fields['tasks'])-task_fields['tasks']
                except Exception as error:
                    stream.write(json.dumps(dict(event='saved_task_error', task=task, error=str(error)))+'\n')
                    record(dict(event='saved_task_error', observed=len(seen)))
                    break
            record(dict(event='saved_task_summary', observed=len(seen),
                bound_reached=len(seen)==512, returned_to_init=task==layout['init_task'],
                scope='process leaders; saved SP can be stale for a running task'))

    def finish(self):
        self.stopping.set()
        if self.timer:self.timer.cancel()
        if self.worker:self.worker.join(timeout=10)



def trace_slice(spec):
    """Read independent byte ranges; keep selected page events and their stacks."""
    from bisect import bisect_left
    import gzip
    import re
    from collections import Counter
    path, begin, end, targets, archive = spec
    with open(path, "rb") as stream:
        stream.seek(begin)
        with gzip.open(Path(archive)/("allocator.trace.%012d.gz" % begin),"wb",compresslevel=1) as dst:
            dst.write(stream.read(end-begin))
    header = re.compile(rb'\[(\d+)\].*? (\d+\.\d+): (mm_\w+):.*?pfn=0x([0-9a-f]+) order=(\d+)')
    counts, rows, losses = Counter(), [], []
    previous, current = {}, None
    stack_mismatches = 0
    clock = re.compile(rb'\[(\d+)\].*? (\d+\.\d+):')
    with open(path, 'rb') as stream:
        stream.seek(begin)
        if begin:
            stream.seek(begin-1)
            if stream.read(1) != b'\n': stream.readline()
        while True:
            offset = stream.tell()
            line = stream.readline()
            if not line: break
            if offset >= end and (not current or not line.lstrip().startswith(b'=>')): break
            stamp = clock.search(line)
            if b'<stack trace>' in line and stamp:
                current = previous.get(int(stamp[1]))
                continue
            if b'=>' in line:
                function = re.search(rb'=> ([\w.]+(?:\+0x[0-9a-f]+/0x[0-9a-f]+)?)',line)
                if function and current is not None:
                    if not current['stack'] and function[1].decode() != '__do_trace_'+current['event']:
                        stack_mismatches += 1;current = None
                    else: current['stack'].append(function[1].decode())
                continue
            match = header.search(line)
            if match:
                cpu, timestamp, name, pfn, order = match.groups()
                pfn, order = int(pfn,16), int(order)
                counts[name.decode()] += 1
                covered = targets[bisect_left(targets,pfn):bisect_left(targets,pfn+(1 << order))]
                current = None
                previous[int(cpu)] = None
                if covered:
                    current = dict(offset=offset,cpu=int(cpu),time=float(timestamp),
                        event=name.decode(),pfn=pfn,order=order,targets=covered,stack=[])
                    rows.append(current)
                    previous[int(cpu)] = current
            elif b'LOST' in line:
                loss = re.search(rb'LOST (\d+) EVENTS',line)
                losses.append(dict(offset=offset,count=int(loss[1]) if loss else None))
                previous.clear();current = None
    return dict(events=dict(counts),selected=rows,losses=losses,stack_mismatches=stack_mismatches)


def analyze_trace(out, archive):
    """Analyze retained records only; no guest or timing cohort is started."""
    import gzip
    import os
    import shutil
    from collections import Counter
    from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
    out, archive = Path(out), Path(archive)
    lifecycle = json.loads((out/'lifecycle.json').read_text())
    fault = json.loads((out/'generic-fault.json').read_text())
    targets = sorted({e['pfn'] for e in lifecycle['events']} |
                     {e['pfn'] for e in fault['target_pfns']})
    path = out/'allocator.trace'
    size, block = path.stat().st_size, 64*1024*1024
    archive.mkdir(parents=True,exist_ok=True)
    specs = [(str(path),b,min(b+block,size),targets,str(archive)) for b in range(0,size,block)]
    counts, rows, losses = Counter(), [], []
    stack_mismatches = 0
    with ProcessPoolExecutor(max_workers=os.cpu_count()) as pool:
        for result in pool.map(trace_slice,specs):
            counts.update(result['events']);rows.extend(result['selected']);losses.extend(result['losses'])
            stack_mismatches += result['stack_mismatches']
    rows.sort(key=lambda r:r['offset'])
    result = dict(bytes=size,events=dict(counts),selected_events=len(rows),
        stack_mismatches=stack_mismatches,target_pages=len(targets),loss_markers=len(losses),
        lost_events=sum(x['count'] or 0 for x in losses),losses=losses,
        page_events=rows,completion_markers=lifecycle['completion_markers'],
        boundary='Trace starts after bootstrap. Event loss and cross-CPU ordering do not establish absence of earlier writes. Stacks are post-trigger records joined to the preceding event on the same CPU, with the trace function checked. Range boundaries and loss may omit stacks. Decompressed trace parts concatenate in numeric filename order to the original bytes.')
    (out/'trace-analysis.json').write_text(json.dumps(result,indent=2)+'\n')
    retain_report(out, archive)
    print(json.dumps({k:v for k,v in result.items() if k not in ('page_events','losses')}))


def retain_report(out, archive, trials=()):
    """Compress the complete diagnostic and selected queue trials for git."""
    import gzip
    import os
    import shutil
    from concurrent.futures import ThreadPoolExecutor
    out, archive = Path(out), Path(archive)
    files = [(path, archive/path.relative_to(out)) for path in out.rglob('*')
             if path.is_file() and path.name != 'allocator.trace']
    for trial in map(Path, trials):
        job = trial.parent.parent.name
        files.extend((path, archive/'queue'/job/trial.name/path.relative_to(trial))
                     for path in trial.rglob('*') if path.is_file())
    def retain(pair):
        path, dest = pair
        dest.parent.mkdir(parents=True, exist_ok=True)
        if path.suffix == '.gz' and path.stat().st_size > 48*1024*1024:
            # Preserve the existing compressed bytes in ordered git-sized
            # pieces; concatenating them recovers the original gzip stream.
            parts = []
            with path.open('rb') as src:
                while block := src.read(48*1024*1024):
                    part = dest.with_name(dest.name+'.part'+format(len(parts),'04d'))
                    part.write_bytes(block)
                    parts.append(part.name)
            dest.with_name(dest.name+'.parts.json').write_text(json.dumps(dict(
                bytes=path.stat().st_size, parts=parts,
                encoding='Concatenate parts in listed order to recover the original gzip bytes.'))+'\n')
        elif path.suffix == '.gz':shutil.copyfile(path, dest)
        else:
            with path.open('rb') as src, gzip.open(str(dest)+'.gz','wb',compresslevel=1) as dst:
                shutil.copyfileobj(src,dst)
    with ThreadPoolExecutor(max_workers=os.cpu_count()) as pool:
        list(pool.map(retain, files))
    print(json.dumps(dict(retained_files=len(files),archive=str(archive))))

def mutation_slice(spec):
    """Keep mapping-page mutations, all invalid unlinks and lifecycle clocks."""
    import re
    from collections import Counter
    data, targets, focus, target_pfns = spec
    counts = Counter(x.decode() for x in re.findall(rb": (pcp_\w+):", data))
    target = re.compile(b'|'.join(targets))
    heads = tuple((format(e['head'], 'x').encode(), e['begin'], e['time']) for e in focus)
    selected, invalid, lifecycle, loss_rows, page_events = [], [], [], [], []
    lines = data.splitlines()
    clocks = {}
    for i, line in enumerate(lines):
        stamp = re.search(rb'\[(\d+)\].*? (\d+\.\d+):', line)
        if stamp:
            clocks.setdefault(int(stamp[1]), []).append((i, float(stamp[2])))
    from bisect import bisect_left
    for i, line in enumerate(lines):
        if b'LOST' in line:
            cpu = re.search(rb'CPU:(\d+)', line)
            cpu = int(cpu[1]) if cpu else None
            entries = clocks.get(cpu, [])
            at = bisect_left(entries, (i, 0.0))
            count = re.search(rb'LOST (\d+) EVENTS', line)
            loss_rows.append(dict(cpu=cpu, count=int(count[1]) if count else None,
                before=entries[at-1][1] if at else None,
                after=entries[at][1] if at < len(entries) else None,
                raw=line.decode(errors='replace')))
        if b": mm_" in line:
            event = re.search(rb"\[(\d+)\].*? (\d+\.\d+): (mm_\w+):.*?pfn=0x([0-9a-f]+) order=(\d+)", line)
            if event:
                cpu, stamp, name, pfn, order = event.groups()
                cpu, stamp, pfn, order = int(cpu), float(stamp), int(pfn, 16), int(order)
                matches = [p for p in target_pfns if pfn <= p < pfn + (1 << order)]
                in_interval = any(e['cpu'] == cpu and e['begin'] <= stamp <= e['time'] for e in focus)
                if matches or in_interval:
                    page_events.append(dict(cpu=cpu, time=stamp, event=name.decode(),
                                            pfn=pfn, order=order, targets=matches))
        if b": pcp_" in line:
            fields = None
            bad = False
            if b': pcp_unlink_before:' in line:
                fields = {k.decode(): int(v, 16) for k, v in re.findall(
                    rb"(page|node|next|prev|head|first|last)=0x([0-9a-f]+)", line)}
                # A first-node unlink must name this list's head as prev.
                # Poison/null-only selection missed the earlier unlink
                # which left the root page reachable from the PCP head.
                bad = (('prev' in fields and 'head' in fields and
                        fields['prev'] != fields['head']) or
                       ('next' in fields and 'node' in fields and
                        fields['next'] == fields['node']) or
                       fields.get('next') == 0)
            matched = bool(target.search(line))
            head_times = [(begin, end) for h, begin, end in heads if b'head=0x'+h in line]
            if not bad and not matched and not head_times:
                continue
            m = re.search(rb"\[(\d+)\].*? (\d+\.\d+): (pcp_\w+):", line)
            if m:
                if not bad and not matched and not any(begin <= float(m[2]) <= end for begin, end in head_times):
                    continue
                if fields is None:
                    fields = {k.decode(): int(v, 16) for k, v in re.findall(
                        rb"(page|node|next|prev|head|first|last)=0x([0-9a-f]+)", line)}
                row = dict(cpu=int(m[1]), time=float(m[2]),
                           event=m[3].decode(), **fields)
                selected.append(row)
                if bad:
                    invalid.append(row)
        elif b': ptview_life:' in line:
            m = re.search(rb"\[(\d+)\].*? (\d+\.\d+): ptview_life:", line)
            if m:
                lifecycle.append(dict(cpu=int(m[1]), time=float(m[2]),
                                      header=(line + b'\n' + (lines[i+1] if i+1 < len(lines) else b'')).decode(errors='replace')))
    return dict(counts=counts, selected=selected, invalid=invalid,
                lifecycle=lifecycle, loss_rows=loss_rows, page_events=page_events, bytes=len(data), loss_markers=data.count(b"LOST"))


def analyze_mutations(out):
    """Stream the retained gzip in bounded parallel batches; start no guest."""
    import gzip
    import os
    from collections import Counter
    from concurrent.futures import ProcessPoolExecutor
    from itertools import islice
    out = Path(out)
    life = json.loads((out/'lifecycle.json').read_text())
    previous = out/'native-mutations.json.gz'
    focus = []
    if previous.exists():
        with gzip.open(previous, 'rt') as stream:
            prior = json.load(stream)
            focus = prior.get('invalid', [])
            for event in focus:
                earlier = [e['time'] for e in prior['selected'] if e.get('head') == event['head'] and e['time'] < event['time'] - 0.1]
                event['begin'] = max(earlier) if earlier else 0.0
    targets = tuple(format(p, 'x').encode() for p in sorted(
        {e['page'] for e in life['events']} |
        {e['page'] + 8 for e in life['events']} |
        {e['page'] for e in focus} | {e['node'] for e in focus}))
    def chunks(stream):
        while True:
            block = stream.read(4*1024*1024)
            if not block:
                return
            yield block + stream.readline()
    sample = life['events'][0]
    vmemmap_base = sample['page'] - sample['pfn'] * 64
    target_pfns = sorted({e['pfn'] for e in life['events']} |
        {(e['page'] - vmemmap_base) // 64 for e in focus} |
        {(e['prev'] - 8 - vmemmap_base) // 64 for e in focus
         if vmemmap_base <= e['prev'] < vmemmap_base + (1 << 40)})
    counts, selected = Counter(), []
    invalid, lifecycle, loss_rows, page_events = [], [], [], []
    total = losses = 0
    workers = os.cpu_count() or 1
    with gzip.open(out/'allocator.trace.gz', 'rb') as stream, \
            ProcessPoolExecutor(max_workers=workers) as pool:
        parts = chunks(stream)
        while batch := list(islice(parts, workers)):
            for result in pool.map(mutation_slice, ((b, targets, focus, target_pfns) for b in batch)):
                counts.update(result['counts'])
                selected.extend(result['selected'])
                invalid.extend(result['invalid'])
                lifecycle.extend(result['lifecycle'])
                loss_rows.extend(result['loss_rows'])
                page_events.extend(result['page_events'])
                total += result['bytes']
                losses += result['loss_markers']
    result = dict(bytes=total, counts=dict(counts), target_words=len(targets),
                  selected_count=len(selected), loss_markers=losses,
                  selected=selected, invalid=invalid, lifecycle=lifecycle, loss_rows=loss_rows,
                  page_events=page_events)
    with gzip.open(out/'native-mutations.json.gz', 'wt') as stream:
        json.dump(result, stream)
    print(json.dumps({k:v for k,v in result.items() if k not in ('selected', 'invalid', 'lifecycle', 'loss_rows', 'page_events')}))




def perf_records(out):
    """Decode the standard perf records already retained by the guest observer."""
    import gzip
    out = Path(out)
    registrations = perf_registrations(out)
    stream = ((out/'allocator.trace').open('rb') if (out/'allocator.trace').exists() else
              gzip.open(out/'allocator.trace.gz','rb'))
    yield from perf_stream_records(stream, registrations)


def perf_registrations(out):
    import gzip
    out = Path(out)
    import re
    registrations = []
    serial = gzip.decompress((out/'00-native-workloads/run-serial.log.gz').read_bytes()).decode(errors='replace')
    for line in serial.splitlines():
        if 'PTVIEW_PERF ' in line:
            try: registrations.append(json.JSONDecoder().raw_decode(line.split('PTVIEW_PERF ',1)[1])[0])
            except (ValueError,TypeError): pass
    return registrations


def perf_stream_records(stream, registrations, initial_offset=0):
    """Decode complete standard perf records from a bounded stream."""
    import struct
    import re
    from collections import Counter
    tracepoints = {r['id']:r for r in registrations if r.get('event') in ('decision_tracepoint','raw_tracepoint') and r.get('errno')==0}
    formats = {identity:[(name,int(offset),int(width)) for name,offset,width in
        re.findall(r'field:[^;]*\b(\w+);\s*offset:(\d+);\s*size:(\d+);',r['format'])]
        for identity,r in tracepoints.items()}
    at, consumed, counts = 0, 0, Counter()
    names = ('RAX','RBX','RCX','RDX','RSI','RDI','RBP','RSP','RIP','RFLAGS',
             'CS','SS','DS','ES','FS','GS','R8','R9','R10','R11','R12','R13','R14','R15')
    selected = [name for i,name in enumerate(names) if 0xff03ff & (1 << i)]
    while True:
        header = stream.read(8);consumed += len(header)
        if len(header)!=8:break
        kind,misc,size = struct.unpack('<IHH',header)
        if size<8:break
        data=stream.read(size-8);consumed += len(data)
        if len(data)!=size-8:break
        counts[kind] += 1
        identity = struct.unpack_from('<Q',data)[0] if kind==9 else None
        if kind==9 and identity in tracepoints:
            registration = tracepoints[identity]
            pid,tid,time = struct.unpack_from('<IIQ',data,8)
            cpu,reserved = struct.unpack_from('<II',data,24)
            pos, chain = 32, []
            if registration['sample_type'] & 0x20:
                count, = struct.unpack_from('<Q',data,pos);pos += 8
                chain = list(struct.unpack_from('<'+'Q'*count,data,pos));pos += 8*count
            size_raw, = struct.unpack_from('<I',data,pos);pos += 4
            payload = data[pos:pos+size_raw]
            fields = {}
            for name,offset,width in formats[identity]:
                if name in ('ptr','call_site','bytes_req','bytes_alloc','pfn','order','migratetype','gfp_flags',
                            'page','node','next','prev','head','first','last'):
                    offset,width=int(offset),int(width)
                    fields[name]=int.from_bytes(payload[offset:offset+width],'little')
            yield 'trace', dict(kind=registration['name'],time_ns=time,pid=pid,tid=tid,cpu=cpu,
                               fields=fields,chain=chain,offset=initial_offset+at)
        elif kind == 9:
            identity, ip, pid, tid, time, address, cpu, reserved = struct.unpack_from('<QQIIQQII', data)
            pos = 48
            count, = struct.unpack_from('<Q',data,pos);pos += 8
            chain = list(struct.unpack_from('<'+'Q'*count,data,pos));pos += 8*count
            abi, = struct.unpack_from('<Q',data,pos);pos += 8
            registers = dict(zip(selected,struct.unpack_from('<'+'Q'*len(selected),data,pos))) if abi else {}
            yield 'pcp', dict(id=identity,ip=ip,pid=pid,tid=tid,time=time,
                address=address,cpu=cpu,misc=misc,chain=chain,abi=abi,registers=registers,
                offset=initial_offset+at)
        elif kind in (2,5,6):
            loss = dict(kind=kind,offset=initial_offset+at,bytes=size)
            if kind == 2:
                loss['id'],loss['lost_events'] = struct.unpack_from('<QQ',data)
            yield 'lost', loss
        at += size
    stream.close()
    yield 'metadata', dict(counts=dict(counts),decoded_bytes=at,total_bytes=consumed,registrations=registrations)


def perf_report(out, trace_name='allocator.trace'):
    """Select ownership evidence in bounded parallel passes over retained data."""
    import gzip
    from collections import Counter
    out = Path(out)
    samples, trace_samples, lost, targets = [], [], [], set()
    counts, head_writer_counts = Counter(), Counter()
    trace_kind_counts = Counter()
    decoded = total = sample_count = unlink_count = trace_count = linked_free_count = 0
    for part in parallel_page_records(out, None, worker=decision_record_slice, trace_name=trace_name):
        samples.extend(part['samples']);trace_samples.extend(part['trace_samples'])
        lost.extend(part['lost']);targets.update(part['targets'])
        counts.update(part['metadata']['counts'])
        decoded += part['metadata']['decoded_bytes'];total += part['metadata']['total_bytes']
        sample_count += part['sample_count']
        unlink_count += part['unlink_count']
        trace_count += part['trace_count']
        linked_free_count += part['linked_free_count']
        head_writer_counts.update(part['head_writer_counts'])
        trace_kind_counts.update(part['trace_kind_counts'])
    # Count the full stream first, then recover preceding valid unlinks and
    # refill histories for selected pages without retaining every ordinary
    # allocator insertion in memory.
    if targets:
        for part in parallel_page_records(out, targets, worker=decision_record_slice, trace_name=trace_name):
            samples.extend(part['samples'])
            trace_samples.extend(part['trace_samples'])
    samples.sort(key=lambda row:row['offset'])
    result=dict(counts=dict(counts),decoded_bytes=decoded,total_bytes=total,
        registrations=perf_registrations(out),samples=samples,
        trace_samples=trace_samples,lost=lost,total_pcp_samples=sample_count,
        unlink_samples=unlink_count,
        trace_sample_count=trace_count,linked_free_observations=linked_free_count,
        trace_kind_counts=dict(trace_kind_counts),
        selected_page_descriptors=sorted(targets),
        head_writer_counts=[dict(id=identity,ip=ip,cpu=cpu,count=count)
                            for (identity,ip,cpu),count in sorted(head_writer_counts.items())],
        selection='All invalid unlinks and decision boundaries; free candidates whose old links name a notified order0 head; valid unlinks and refill histories for selected pages. All refill events are counted; anomalous insertion shapes also select their page for the second pass. In all-CPU Normal-head mode, hardware writes are counted by event ID/IP/CPU with first and last samples per complete-record chunk; all other modes retain every head write. Full observations remain in the compressed input.')
    report_name = 'perf-analysis.json.gz' if trace_name=='allocator.trace' else 'perf-ring-analysis.json.gz'
    result['trace_input'] = trace_name
    with gzip.open(out/report_name,'wt',compresslevel=1) as stream:
        json.dump(result,stream)
    return result


def decision_record_slice(spec):
    """Discard unrelated valid allocator unlinks while retaining their counts."""
    import io
    from collections import Counter
    data, offset, registrations, targets = spec
    samples, traces, lost, discovered = [], [], [], set()
    sample_count = unlink_count = trace_count = linked_free_count = 0
    summarize_heads = any(row.get('all_cpu_writes') for row in registrations)
    head_ids = {row['id'] for row in registrations
                if row.get('event') == 'register' and row.get('errno') == 0}
    head_writer_counts, representatives = Counter(), {}
    trace_kind_counts = Counter()
    heads = {r['address'] + 16 * index for r in registrations
             if r.get('event') in ('register','head_seed','head_notice') and r.get('errno',0) == 0
             for index in range(3)}
    for kind, row in perf_stream_records(io.BytesIO(data), registrations, offset):
        if kind == 'trace':
            trace_count += 1
            trace_kind_counts[row['kind']] += 1
            if row['kind'].startswith('ptview_refill_'):
                fields = row['fields']
                if targets is None:
                    # The full delivered refill stream can contain millions
                    # of normal insertions. Count them in this pass and keep
                    # histories only for selected pages in the second pass.
                    if ((row['kind']=='ptview_refill_before' and
                         fields['node'] in (fields['first'],fields['last'],fields['prev'])) or
                        (row['kind']=='ptview_refill_after' and fields['node']!=fields['last'])):
                        discovered.add(fields['page'])
                elif fields['page'] in targets:
                    traces.append(row)
                continue
            if row['kind'] == 'ptview_free_linked':
                linked_free_count += 1
                # The old broad direct-map predicate also samples ordinary
                # page reuse. Do not expand the ownership join to every such
                # page: retain actual head-linked candidates in this report.
                # All observations remain in allocator.trace.gz.
                if not ({row['fields']['next'], row['fields']['prev']} & heads):
                    continue
        if kind == 'trace' and row['kind'] == 'ptview_unlink_before':
            fields = row['fields']
            row = dict(time=row['time_ns'],pid=row['pid'],cpu=row['cpu'],
                ip=0xffffffff8145ceeb,chain=row['chain'],offset=row['offset'],
                source='ptview_unlink_before',registers={register:fields[field] for register,field in
                    (('RAX','page'),('RCX','node'),('RDX','next'),('RSI','prev'),('R13','head'))})
            kind = 'pcp'
        if kind == 'pcp':
            sample_count += 1
            registers = row['registers']
            unlink = row['ip'] == 0xffffffff8145ceeb
            unlink_count += unlink
            invalid = unlink and (registers.get('RSI') != registers.get('R13') or
                                  registers.get('RCX') == registers.get('RDX'))
            if summarize_heads and row.get('id') in head_ids and targets is None:
                key = (row['id'], row['ip'], row['cpu'])
                head_writer_counts[key] += 1
            if targets is None:
                keep = not unlink or invalid
                if invalid or registers.get('RCX') == registers.get('RDX'):
                    discovered.add(registers.get('RAX'))
            else:
                keep = unlink and not invalid and bool(
                    {registers.get('RAX'),registers.get('RDX')} & targets)
            if (keep and not invalid and targets is None and
                    summarize_heads and row.get('id') in head_ids):
                if key not in representatives:
                    samples.append(row)
                representatives[key] = row
            elif keep:samples.append(row)
        elif kind == 'trace' and targets is None:
            traces.append(row)
            if row['kind'] == 'ptview_free_linked':
                discovered.add(row['fields']['page'])
        elif kind == 'lost' and targets is None:lost.append(row)
        elif kind == 'metadata':metadata = row
    retained_offsets = {row['offset'] for row in samples}
    samples.extend(row for row in representatives.values() if row['offset'] not in retained_offsets)
    return dict(samples=samples,trace_samples=traces,lost=lost,targets=discovered,
        head_writer_counts=head_writer_counts,
        trace_kind_counts=trace_kind_counts,
        sample_count=sample_count,unlink_count=unlink_count,
        trace_count=trace_count,linked_free_count=linked_free_count,metadata=metadata)


def decision_report(out, trace_name='allocator.trace'):
    """Join existing decision tracepoints to the observed PCP mutations."""
    import bisect
    import gzip
    import re
    import subprocess
    from collections import Counter
    out = Path(out)
    text = gzip.decompress((out/'00-native-workloads/run-serial.log.gz').read_bytes()).decode(errors='replace')
    allocations, frees = [], []
    for line in text.splitlines():
        match = re.search(r'(\d+\.\d+): (kmalloc|kfree): (.*)',line)
        if not match:
            continue
        fields = dict(re.findall(r'(\w+)=([^\s]+)',match[3]))
        fields.update(time=float(match[1]),kind=match[2])
        (allocations if match[2]=='kmalloc' else frees).append(fields)
    perf = perf_report(out, trace_name=trace_name)
    if perf['trace_samples']:
        allocations, frees = [], []
        for sample in perf['trace_samples']:
            if sample['kind'] not in ('kmalloc','kfree'):continue
            fields = dict(sample['fields'],time=sample['time_ns']/1e9,kind=sample['kind'])
            fields['ptr'] = hex(fields['ptr'])
            (allocations if sample['kind']=='kmalloc' else frees).append(fields)
    symbols = []
    for line in subprocess.check_output(['nm','-n','/workspaces/store/trees/edit-loop-native/inputs/native.vmlinux'],text=True).splitlines():
        fields = line.split()
        if len(fields)==3:
            try:symbols.append((int(fields[0],16),fields[2]))
            except ValueError:pass
    addresses = [a for a,n in symbols]
    def symbol(address):
        index = bisect.bisect_right(addresses,address)-1
        return symbols[index][1]+'+'+hex(address-symbols[index][0]) if index>=0 else 'context'
    from collections import defaultdict
    samples_by_page = defaultdict(list)
    selected_pages = set(perf['selected_page_descriptors'])
    boundary_counts = Counter()
    head_registrations = {row['id']:row for row in perf['registrations']
        if row.get('event') == 'register' and row.get('errno') == 0}
    head_writers, foreign_writers = Counter(), Counter()
    first_foreign_writes = []
    invalid_unlinks = []
    linked_frees = [dict(time_ns=row['time_ns'],pid=row['pid'],cpu=row['cpu'],
                        fields=row['fields'],chain=[symbol(a) for a in row['chain'] if a<0xffffffffffff0000])
                    for row in perf['trace_samples'] if row['kind']=='ptview_free_linked']
    selected_pages.update(row['fields']['page'] for row in linked_frees)
    raw_unlinks = [dict(time=row['time_ns'],pid=row['pid'],cpu=row['cpu'],
        ip=0xffffffff8145ceeb,chain=row['chain'],source='ptview_unlink_before',
        registers={register:row['fields'][field] for register,field in
                   (('RAX','page'),('RCX','node'),('RDX','next'),('RSI','prev'),('R13','head'))})
        for row in perf['trace_samples'] if row['kind']=='ptview_unlink_before']
    for sample in perf['samples']+raw_unlinks:
        registers = sample['registers']
        function = symbol(sample['ip'])
        chain = [symbol(a) for a in sample['chain'] if a<0xffffffffffff0000]
        entry = dict(time_ns=sample['time'],pid=sample['pid'],cpu=sample['cpu'],
            function=function,chain=chain,self_next=registers.get('RCX')==registers.get('RDX'),
            registers=registers,source=sample.get('source','hardware_breakpoint'))
        watched = head_registrations.get(sample.get('id'))
        if watched is not None:
            owner = watched.get('owner_cpu', watched['cpu'])
            entry.update(watched_address=watched['address'], owner_cpu=owner,
                         cross_cpu_writer=sample['cpu'] != owner)
            if not perf['head_writer_counts']:head_writers[function] += 1
            if entry['cross_cpu_writer']:
                if not perf['head_writer_counts']:foreign_writers[function] += 1
                first_foreign_writes.append(entry)
        if function == '__rmqueue_pcplist+0x7eb':
            boundary_counts[function] += 1
            if registers.get('RSI') != registers.get('R13') or entry['self_next']:
                invalid_unlinks.append(entry)
                selected_pages.add(registers['RAX'])
        pointer_register = {'ebpfos_rule_resolve+0x3f':'RAX',
                            'ebpfos_operations_for_object+0xe4':'RDI'}.get(function)
        descriptors = {registers.get('RAX'),registers.get('RDX')}
        if pointer_register:
            pointer = registers.get(pointer_register,0)
            boundary_counts[function] += 1
            if 0xffff888000000000 <= pointer < 0xffffc88000000000:
                descriptors = {0xffffea0000000000 + (((pointer & ~4095)-0xffff888000000000)//4096)*64}
                entry['pointer_register'] = pointer_register
        for descriptor in descriptors:
            if descriptor is not None:samples_by_page[descriptor].append(entry)
        if function.startswith('free_frozen_page_commit') and any(c.startswith('ebpfos_operations_for_object+') for c in chain):
            selected_pages.add(registers['RDX'])
        if function.startswith('__rmqueue_pcplist') and entry['self_next']:
            selected_pages.add(registers['RAX'])
    if perf['unlink_samples']:
        boundary_counts['__rmqueue_pcplist+0x7eb'] = perf['unlink_samples']
    for group in perf['head_writer_counts']:
        watched = head_registrations[group['id']]
        function = symbol(group['ip'])
        head_writers[function] += group['count']
        if group['cpu'] != watched.get('owner_cpu', watched['cpu']):
            foreign_writers[function] += group['count']
    allocations_by_page, frees_by_page = defaultdict(list), defaultdict(list)
    for rows,index in ((allocations,allocations_by_page),(frees,frees_by_page)):
        for row in rows:
            pointer = int(row['ptr'],16)
            if pointer.bit_length()!=64:continue
            descriptor = 0xffffea0000000000 + (((pointer & ~4095)-0xffff888000000000)//4096)*64
            if descriptor in selected_pages:index[descriptor].append(row)
    joined = [dict(page_descriptor=descriptor,allocations=allocations_by_page[descriptor],
        frees=frees_by_page[descriptor],mutations=samples_by_page[descriptor]) for descriptor in sorted(selected_pages)]
    result = dict(serial_lines=len(text.splitlines()),completion_markers=text.count('RT_COMPONENT_COMPLETE'),
        probe_status=re.findall(r'PTVIEW_DECISION_(?:PROBE|EVENT) (\w+) (\d+)',text),
        allocation_count=len(allocations),free_count=len(frees),distinct_free_pointers=len({f['ptr'] for f in frees}),
        decision_boundary_samples=dict(boundary_counts),invalid_unlinks=invalid_unlinks,
        decision_boundary_registrations=[r for r in perf['registrations'] if r.get('event')=='decision_register'],
        filtered_unlink_samples=len(raw_unlinks)+sum(sample.get('source')=='ptview_unlink_before' for sample in perf['samples']),
        linked_free_candidates=linked_frees,
        refill_observations={kind:count for kind,count in perf['trace_kind_counts'].items()
                             if kind.startswith('ptview_refill_')},
        refill_histories=[row for row in perf['trace_samples']
            if row['kind'].startswith('ptview_refill_') and row['fields']['page'] in selected_pages],
        unlink_probe_registrations=[r for r in perf['registrations'] if r.get('event') in
                                    ('unlink_probe','unlink_filter','linked_free_probe','linked_free_filter')],
        raw_tracepoint_samples=perf['trace_sample_count'],
        linked_free_observations=perf['linked_free_observations'],
        head_writer_functions=dict(head_writers),
        cross_cpu_writer_functions=dict(foreign_writers),
        hardware_write_selection=perf['selection'],
        cross_cpu_sample_selection='First16 retained cross-CPU samples by time; summarized modes retain chunk representatives, not every intervening write.',
        first_cross_cpu_writes=sorted(first_foreign_writes,
                                     key=lambda row:row['time_ns'])[:16],
        pointer_rendering='raw' if perf['trace_sample_count'] else 'hashed',
        samples=perf['total_pcp_samples'],selected_samples=len(perf['samples']),
        decoded_bytes=perf['decoded_bytes'],total_bytes=perf['total_bytes'],
        lost_records=len(perf['lost']),joined=joined,
        faults=dict(Counter(name+'+'+offset for name,offset in re.findall(r'RIP:.*?\b([\w.]+)\+(0x[0-9a-f]+)',text))))
    result['trace_input'] = trace_name
    result['stream_boundary'] = ('Stopped perf tails can overlap exported bytes; this report is separate and its counts are not added to the exported stream.'
                                if trace_name!='allocator.trace' else 'Exported perf stream only.')
    report_name = 'decision-analysis.json.gz' if trace_name=='allocator.trace' else 'decision-ring-analysis.json.gz'
    (out/report_name).write_bytes(gzip.compress(json.dumps(result,indent=2).encode(),1))
    print(json.dumps({k:v for k,v in result.items() if k not in
        ('joined','invalid_unlinks','linked_free_candidates','first_cross_cpu_writes','refill_histories')}))
    print(json.dumps(dict(invalid_unlink_count=len(invalid_unlinks),linked_free_candidate_count=len(linked_frees))))
    for row in joined:
        print(json.dumps(dict(allocation_count=len(row['allocations']),free_count=len(row['frees']),
            requested_bytes=dict(Counter(a.get('bytes_req') for a in row['allocations'])),
            mutation_count=len(row['mutations']),functions=dict(Counter(m['function'] for m in row['mutations'])),
            self_next_count=sum(m['self_next'] for m in row['mutations']))))
    return result


def page_record_slice(spec):
    """Select one bounded group of complete records on a worker."""
    import bisect
    import io
    from collections import Counter,defaultdict
    data, offset, registrations, targets = spec
    counts, lost, discovered = Counter(), [], set()
    histories = defaultdict(list)
    target_set = set(targets) if targets is not None else set()
    vmemmap = 0xffffea0000000000
    for kind,row in perf_stream_records(io.BytesIO(data),registrations,offset):
        if kind == 'pcp':
            counts['pcp_samples'] += 1
            registers = row['registers']
            if targets is None:
                if registers.get('RCX') == registers.get('RDX'):
                    delta = registers.get('RAX',0)-vmemmap
                    if 0 <= delta < 0x200000*64: discovered.add(delta//64)
            else:
                for value in {registers.get('RAX',0),registers.get('RDX',0)}:
                    delta = value-vmemmap
                    if delta % 64 == 0 and delta//64 in target_set:
                        histories[delta//64].append(dict(kind='pcp',time_ns=row['time'],sample=row))
        elif kind == 'trace':
            counts[row['kind']] += 1
            if targets is not None and row['kind'].startswith('mm_page_'):
                fields=row['fields'];pfn=fields['pfn'];end=pfn+(1 << fields.get('order',0))
                for target in targets[bisect.bisect_left(targets,pfn):bisect.bisect_left(targets,end)]:
                    histories[target].append(row)
        elif kind == 'lost': lost.append(row)
        else: metadata=row
    return dict(counts=counts,lost=lost,targets=discovered,histories=dict(histories),metadata=metadata)


def parallel_page_records(out, targets, *, worker=page_record_slice, trace_name='allocator.trace'):
    """Bound memory while parsing independent complete-record chunks on all cores."""
    import gzip
    import os
    import struct
    from concurrent.futures import ProcessPoolExecutor
    from itertools import islice
    registrations=perf_registrations(out)
    def chunks(stream):
        pending=b'';offset=0
        while True:
            block=stream.read(1024*1024)
            if not block: break
            pending += block
            at=0
            while len(pending)-at >= 8:
                size=struct.unpack_from('<H',pending,at+6)[0]
                if size < 8: raise ValueError('invalid perf size at '+str(offset+at))
                if at+size > len(pending): break
                at += size
            if at:
                yield (pending[:at],offset,registrations,targets)
                pending=pending[at:];offset += at
        if pending:
            # Preserve the original decoder's partial tail accounting.
            yield (pending,offset,registrations,targets)
    workers=os.cpu_count() or 1
    path=out/trace_name
    stream=path.open('rb') if path.exists() else gzip.open(str(path)+'.gz','rb')
    with stream, ProcessPoolExecutor(max_workers=workers) as pool:
        parts=chunks(stream)
        while batch := list(islice(parts,workers)):
            yield from pool.map(worker,batch)


def page_report(out):
    """Retain complete source histories for observed ptview/fault pages."""
    import gzip
    import re
    from collections import Counter,defaultdict
    out=Path(out)
    text=gzip.decompress((out/'00-native-workloads/run-serial.log.gz').read_bytes()).decode(errors='replace')
    targets={int(pfn,16) for pfn in re.findall(r'PTVIEW [\w.]+ pfn=([0-9a-f]+)',text)}
    vmemmap=0xffffea0000000000
    for value in re.findall(r'\bR(?:AX|BX|CX|DX|DI|SI|BP|0[89]|1[0-5]): ([0-9a-f]{16})',text):
        delta=int(value,16)-vmemmap
        if 0<=delta<0x200000*64:targets.add(delta//64)
    counts, lost = Counter(), []
    decoded=total=0
    record_counts=Counter()
    for part in parallel_page_records(out,None):
        counts.update(part['counts']);lost.extend(part['lost']);targets.update(part['targets'])
        metadata=part['metadata']
        decoded += metadata['decoded_bytes'];total += metadata['total_bytes']
        record_counts.update(metadata['counts'])
    metadata=dict(counts=dict(record_counts),decoded_bytes=decoded,total_bytes=total,
                  registrations=perf_registrations(out))
    targets=sorted(targets);histories=defaultdict(list)
    for part in parallel_page_records(out,targets):
        for pfn,rows in part['histories'].items():histories[pfn].extend(rows)
    anomalies=[]
    for pfn,rows in histories.items():
        rows.sort(key=lambda r:r['time_ns'])
        previous=None
        for row in rows:
            if row['kind'] not in ('mm_page_alloc','mm_page_free'):continue
            if previous is not None and previous['kind']==row['kind']:
                anomalies.append(dict(pfn=pfn,kind='repeated_'+row['kind'],previous=previous,current=row))
            previous=row
    result=dict(metadata,counts=dict(counts),lost=lost,target_pfns=targets,
        histories=dict(histories),anomalies=anomalies,
        boundary='Repeated source events are candidates, not an ownership proof. mm_page_free precedes allocator insertion; batched free is the same operation and is retained without counting a second release. Cross-CPU timestamp and delivered-loss limits remain.')
    (out/'page-ownership.json.gz').write_bytes(gzip.compress(json.dumps(result).encode(),1))
    print(json.dumps(dict(counts=dict(counts),target_pages=len(targets),history_pages=len(histories),
        selected_events=sum(map(len,histories.values())),anomaly_count=len(anomalies),lost_records=len(lost),
        decoded_bytes=metadata['decoded_bytes'],total_bytes=metadata['total_bytes'])))
    return result


if __name__ == '__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--retain':
        retain_report(sys.argv[2], sys.argv[3], sys.argv[4:])
    elif len(sys.argv)>1 and sys.argv[1]=='--analyze-mutations':
        analyze_mutations(sys.argv[2])
    elif len(sys.argv)>1 and sys.argv[1]=='--analyze-trace':
        analyze_trace(sys.argv[2],sys.argv[3])
    else:
        main()
