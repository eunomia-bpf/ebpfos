"""Sample every vCPU's instruction pointer of a running guest through QMP and count
the samples by kernel symbol.

One implementation for every experiment that attributes guest time to code. The
host reads RIP with `info registers -a` COUNT times, INTERVAL seconds apart, after
DELAY seconds; symbolize() counts them by the function of a symbol table (an ELF
image through nm, or a guest's /proc/kallsyms, which also names JIT programs).
"""
import bisect
import re
import subprocess
import struct
import time
from collections import Counter


class OrcCaller:
    """Read one caller of a stopped x86 kernel CPU using its image's ORC table.

    Only ordinary CALL frames are decoded. Interrupt/register frames, missing
    metadata and dynamically registered JIT/module frames stay unresolved.
    This is a profiling observer, never a verifier or an execution path.
    """
    def __init__(self, image):
        from tools.aot.elf import ELF
        elf = ELF(image, relocatable=False)
        sections = {s.name: s for s in elf.sections}
        ips, entries = sections['.orc_unwind_ip'], sections['.orc_unwind']
        self.rows = sorted(((ips.header[3]+4*i+delta[0],
                             struct.unpack_from('<hhBB', entries.data, 6*i))
                            for i, delta in enumerate(struct.iter_unpack('<i', ips.data))),
                           key=lambda row:row[0])
        self.starts = [row[0] for row in self.rows]
        self.text_start = next(s[4] for s in elf.symbols if elf.symbol_name(s) == '_stext')
        self.text_ranges = [(s.header[3], s.header[3]+s.header[5])
                            for s in elf.sections if s.header[2] & 4]

    def caller(self, registers, read_word, slide=0):
        ip = registers['RIP']-slide
        if not any(begin <= ip < end for begin, end in self.text_ranges):
            return dict(status='outside_image_text')
        index = bisect.bisect_right(self.starts, ip)-1
        if index < 0:
            return dict(status='no_orc')
        sp_offset, _, bases, flags = self.rows[index][1]
        if flags & 7 != 2:
            return dict(status='not_call_frame', orc_type=flags & 7)
        base = bases & 15
        names = {1:'RAX', 2:'RDX', 3:'RSP', 4:'RBP', 5:'RDI', 6:'R10', 7:'R13'}
        if base in names:
            sp = registers[names[base]]+sp_offset
        elif base == 9:
            sp = read_word(registers['RSP'])+sp_offset
        elif base == 10:
            sp = read_word(registers['RBP']+sp_offset)
        else:
            return dict(status='unsupported_sp_base', orc_sp_base=base)
        address = read_word(sp-8)
        if not any(begin <= address-1-slide < end for begin, end in self.text_ranges):
            return dict(status='return_outside_image_text', return_address=address)
        return dict(status='orc_call', return_address=address,
                    call_site=address-1, stack_address=sp-8)


def register_rows(text):
    """Keep CPU identities from HMP; never infer a caller by scanning stack words."""
    rows = []
    for block in re.split(r'(?=CPU#\d+)', text):
        match = re.search(r'CPU#(\d+)', block)
        regs = {name:int(value,16) for name,value in
                re.findall(r'\b(R(?:IP|SP|BP|AX|DX|DI|10|13))=([0-9a-fA-F]{16})', block)}
        gs = re.search(r'\bGS\s*=\s*[0-9a-fA-F]{4}\s+([0-9a-fA-F]{16})\b', block)
        if gs:regs['GS_BASE']=int(gs[1],16)
        if 'RIP' in regs:
            rows.append(dict(vcpu=int(match[1]) if match else 0, registers=regs))
    return rows


class TaskContext:
    """Optional task/cgroup association for stopped-CPU profile observations."""
    def __init__(self, image):
        from tools.aot.elf import ELF
        from tools.aot.tasks import struct_members
        offsets=struct_members(image,{'task_struct':['comm','pid','tgid','cgroups'],
            'css_set':['dfl_cgrp'],'cgroup':['kn'],'kernfs_node':['id']})
        elf=ELF(image,relocatable=False,machine=None,load_data=False)
        current=next(s[4]for s in elf.symbols if elf.symbol_name(s)=='current_task')
        self.context=dict(percpu_offset=current,**{name+'_offset':offsets[owner+'.'+name]
            for owner,names in {'task_struct':['comm','pid','tgid','cgroups'],
                'css_set':['dfl_cgrp'],'cgroup':['kn'],'kernfs_node':['id']}.items()for name in names})

    def observe(self, row, read_bytes):
        from tools.kvm_guest.observation import observe_task_memory
        if 'GS_BASE' not in row['registers']:
            row['task_observer_error']='GS base absent from register observation';return
        observe_task_memory(row,self.context,row['registers']['GS_BASE'],
                            lambda address,size:read_bytes(address,size).hex())


def sample_rips(path, count, delay, found, stop, interval=0.5, *,
                caller=None, slide=None, records=None, diagnostics=None,task=None):
    from tools.kvm_guest.memory import QMP
    if stop.wait(delay):
        return
    try:
        qmp = QMP(path)
    except OSError as error:
        if diagnostics is not None:
            diagnostics['error'] = str(error)
        return
    try:
        for _ in range(count):
            if stop.wait(interval):
                break
            paused = False
            begin = time.monotonic_ns()
            try:
                if caller is not None or task is not None:
                    qmp.command('stop'); paused = True
                text = qmp.command('human-monitor-command', {'command-line': 'info registers -a'})
                for row in register_rows(text):
                    found.append(row['registers']['RIP'])
                    row['monotonic_ns'] = begin
                    def read_bytes(address,size):
                        value=qmp.command('human-monitor-command',
                            {'command-line':f'x /{(size+7)//8}gx 0x{address:x}','cpu-index':row['vcpu']})
                        words=[int(token,16).to_bytes(8,'little')for line in value.splitlines()
                            for token in re.findall(r'(?:0x)?([0-9a-fA-F]{16})\b',line.partition(':')[2])]
                        data=b''.join(words)
                        if len(data)<size:raise ValueError('HMP memory read unavailable')
                        return data[:size]
                    if caller is not None:
                        if not slide:
                            row['caller'] = dict(status='runtime_text_base_unobserved')
                        else:
                            def read_word(address):
                                value = qmp.command('human-monitor-command',
                                    {'command-line':f'x /1gx 0x{address:x}',
                                     'cpu-index':row['vcpu']})
                                match = re.search(r':\s*(?:0x)?([0-9a-fA-F]{16})\b', value)
                                if not match:
                                    raise ValueError('HMP memory read unavailable')
                                return int(match[1], 16)
                            try:
                                row['caller'] = caller.caller(row['registers'], read_word, slide[0])
                            except (ValueError, KeyError, RuntimeError) as error:
                                row['caller'] = dict(status='read_error', error=str(error))
                    if task is not None:
                        try:task.observe(row,read_bytes)
                        except (ValueError,KeyError,RuntimeError)as error:row['task_observer_error']=str(error)
                    if records is not None:
                        records.append(row)
            finally:
                if paused:
                    qmp.command('cont')
                if diagnostics is not None:
                    diagnostics['observation_ns'] = diagnostics.get('observation_ns',0)+time.monotonic_ns()-begin
                    diagnostics['rounds'] = diagnostics.get('rounds',0)+1
    except (OSError, RuntimeError) as error:
        if diagnostics is not None:
            diagnostics['error'] = str(error)
    finally:
        try:
            qmp.close()
        except OSError:
            pass


def sampled_guest(work, out, image, files, launch, label, *, tree, arm,
                  interval=0.1, **options):
    """Observe a correctness-suite window with the existing RIP sampler."""
    import gzip
    import json
    import tempfile
    import threading
    from pathlib import Path
    from tools.kvm_guest import guest
    from tools.eval.workloads.applications import count_executed

    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    started, stop = threading.Event(), threading.Event()
    rips, records, diagnostics = [], [], {}
    serial = bytearray()
    window = dict(start_seen=False, end_seen=False)
    previous_callback = options.pop('on_serial', None)
    with tempfile.TemporaryDirectory(prefix='correctness-rips-', dir='/var/tmp') as scratch:
        qmp = Path(scratch)/'qmp.sock'
        def observe(process, data):
            if previous_callback:
                previous_callback(process, data)
            serial.extend(data)
            if b'CASE_CORRECTNESS_START' in serial:
                window['start_seen'] = True
                started.set()
            if b'CASE_CORRECTNESS_END' in serial:
                window['end_seen'] = True
                stop.set()
            del serial[:-256]
        def collect():
            while not stop.is_set() and not started.wait(.1):
                pass
            if not stop.is_set():
                begin = time.monotonic()
                sample_rips(qmp, int(options.get('timeout_seconds', 600)/interval)+1,
                            0, rips, stop, interval, records=records, diagnostics=diagnostics)
                diagnostics['wall_seconds'] = time.monotonic()-begin
        observer = threading.Thread(target=collect)
        observer.start()
        try:
            return guest(work, out, image, files, launch, label,
                extra_qemu_args=(*options.pop('extra_qemu_args', ()),
                    '-qmp', f'unix:{qmp},server=on,wait=off'),
                on_serial=observe, **options)
        finally:
            stop.set()
            observer.join()
            diagnostics.update(interval_seconds=interval, window='CASE_CORRECTNESS_START to CASE_CORRECTNESS_END',
                markers=window, scope='all guest vCPUs during the retained test suite',
                bias='Time-based QMP info registers -a observations; idle vCPUs included. '
                     'No coherent stopped-all-vCPU snapshot or complete execution census is asserted.')
            with gzip.open(out/'rip-observations.jsonl.gz', 'wt') as stream:
                for row in records:
                    stream.write(json.dumps(row)+'\n')
            (out/'sampler.json').write_text(json.dumps(diagnostics, indent=2)+'\n')
            count_executed(tree, out, arm, rips, diagnostics)


def symbols_of(vmlinux=None, kallsyms=None):
    """(starts, names) of the text symbols, sorted by address."""
    rows = []
    if kallsyms is not None:
        lines = open(kallsyms, errors='replace').read().splitlines()
    else:
        lines = subprocess.run(['nm', '-n', str(vmlinux)], capture_output=True, text=True,
                               check=True).stdout.splitlines()
    for line in lines:
        fields = line.split()
        if len(fields) >= 3 and fields[1] in 'tTwWiI' and int(fields[0], 16):
            rows.append((int(fields[0], 16), fields[2]))
    rows.sort()
    return [row[0] for row in rows], [row[1] for row in rows]


def symbol_counts(starts, names, rips):
    """Count captured instruction pointers using an already loaded symbol map."""
    counts = Counter()
    for rip in rips:
        index = bisect.bisect_right(starts, rip) - 1
        counts[names[index] if index >= 0 else hex(rip)] += 1
    return counts


def symbolize(vmlinux, rips, kallsyms=None):
    """Count instruction pointers by the symbol that holds them."""
    starts, names = symbols_of(vmlinux, kallsyms)
    return symbol_counts(starts, names, rips)


def executed_definitions(rips, vmlinux=None, kallsyms=None, definitions=None):
    """Distinct started functions in a sample set, each counted once.

    A start address is a function's first byte in the image, so one function
    reached through its aliases still counts once. `definitions` (a set of
    names) restricts the count to one census's definitions. Samples in no
    text symbol are user space, JIT or module code, not unexecuted functions.
    """
    starts, names = symbols_of(vmlinux, kallsyms)
    counts = symbol_counts(starts, names, rips)
    named = {name:n for name,n in counts.items() if not name.startswith('0x')}
    selected = named if definitions is None else {n:c for n,c in named.items() if n in definitions}
    return dict(counts=selected, distinct=len(selected),
                samples_in_definitions=sum(selected.values()),
                samples_in_other_text=sum(c for n,c in named.items() if n not in selected),
                samples_unnamed=sum(c for n,c in counts.items() if n.startswith('0x')))
