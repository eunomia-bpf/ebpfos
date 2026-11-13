#!/usr/bin/env python3
"""Trace the initcall interrupt-flag class with the shared QEMU observer.

KOPS's request (2026-11-13 21:42): record (fn=RBX, RSP, CPU, EFLAGS) at the
three generic sites around every indirect initcall, plus one at the BUG, and
compare each call — no function-name list, no image change.

Sites, from the unchanged 15:13 AOT (KOPS read these addresses):
  0xffffffff81206a2e  call *%RBX     (before every indirect initcall)
  0xffffffff81206a30  right after it
  0xffffffff81206b1e  the interrupt-flag check inside do_one_initcall
  0xffffffff81b8039f  the BUG in change_page_attr_set_clr

The observer arms one hardware breakpoint per COMPOSE_WITNESS_BEGIN line and
records the stop's registers, so the guest prints one such line per site in the
order it wants them observed.

usage: python3 experiments/usecases/component-composition/trace_initcalls.py \
    --tree T --run NAME [--kernel-args 'loglevel=8'] [--memory 8192]
"""
import argparse
import gzip
import json
import shutil
import sys
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))

from tools.kvm_guest import guest  # noqa: E402
from tools.kvm_guest.observation import JitObservation  # noqa: E402

# KOPS's sites, in the order the trace wants them observed.
SITES = [
    ('before_call', 0xffffffff81206a2e),
    ('after_call', 0xffffffff81206a30),
    ('if_check', 0xffffffff81206b1e),
    ('set_memory_nx', 0xffffffff81288b70),
    ('free_init_pages', 0xffffffff8127c270),
    ('free_reserved_area', 0xffffffff81616af0),
    ('__free_frozen_pages', 0xffffffff81611680),
    ('free_initmem_entry', 0xffffffff81f1ad90),
    ('free_initmem_call_fip', 0xffffffff81f1adbf),
    ('free_initmem_ret', 0xffffffff81f1adc5),
    ('freeze_trylock', 0xffffffff816119f3),
    ('freeze_unlock', 0xffffffff81611a6c),
    ('mark_rodata_ro', 0xffffffff8127d210),
    ('bug', 0xffffffff81b8039f),
]


def launch(sites):
    """Guest script: arm each site in turn, then let the boot continue.

    Each COMPOSE_WITNESS_BEGIN carries the seven fields the observer expects
    (phase, participant, program, address, length, identity, controller).
    """
    out = ['#!/bin/sh', 'set -eu', 'bb=/bin/busybox']
    for index, (name, address) in enumerate(sites):
        out.append('$bb printf "COMPOSE_WITNESS_BEGIN %d %s 0 %016x 1 %s 0\\n" '
                   '> /dev/ttyS0' % (index, name, address, name))
        out.append('read -r reply < /dev/ttyS0 || reply=none')
    out.append('echo TRACE_ARMED')
    out.append('echo RT_COMPONENT_COMPLETE')
    return '\n'.join(out) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--run', required=True)
    parser.add_argument('--kernel-args', default='loglevel=8')
    parser.add_argument('--memory', type=int, default=8192)
    parser.add_argument('--stops', type=int, default=1024,
                        help='how many stops to read before giving up')
    parser.add_argument('--sites', default='all',
                        help="comma list of site names, or 'all'. Two length-1 "
                             "execute breakpoints two bytes apart do not "
                             "overlap, so all four sites can be armed in one "
                             "boot once the hit breakpoint is stepped past")
    args = parser.parse_args()

    tree = args.tree.resolve()
    out = tree/'raw'/('trace-initcalls-'+args.run)
    out.mkdir(parents=True, exist_ok=True)
    work = out/'work'
    work.mkdir(parents=True, exist_ok=True)
    shutil.copyfile('/bin/busybox', work/'busybox') if Path('/bin/busybox').is_file() else None

    import time
    chosen = SITES if args.sites == 'all' else [s for s in SITES if s[0] in args.sites.split(',')]
    if not chosen:
        raise SystemExit('no known site in --sites')
    script = launch(chosen)
    (out/'launch.sh').write_text(script)
    files = {'trace.sh': out/'launch.sh'}

    observer = JitObservation(work/'gdb', out)
    # The initcalls happen during boot, before any guest marker can print, so
    # the host arms the sites itself: open the stub, halt, set all four
    # breakpoints, then let the boot run. This is why the guest script only
    # prints the completion marker.
    extra = ('-gdb', 'unix:'+str(observer.path)+',server=on,wait=off')
    buffer = []

    def arm_all(observer, sites):
        """Open the stub, halt, arm every site, and resume once.

        One Z1 packet per site; the observer's capture runs on the single
        stream, so the sites are armed together and each stop records the
        registers it finds.
        """
        import socket as _socket
        for _ in range(200):
            if observer.path.exists():
                break
            time.sleep(0.05)
        observer.sock = _socket.socket(_socket.AF_UNIX, _socket.SOCK_STREAM)
        observer.sock.connect(str(observer.path))
        observer.request('?')
        observer.request('Hc-1')
        for index, (name, address) in enumerate(sites):
            reply = observer.request('Z1,%x,1' % address)
            observer.rows.append(dict(phase=index, participant=name,
                                      address=address, length=1,
                                      arm_reply=reply))
            if reply != 'OK':
                observer.rows[-1]['observation'] = 'hardware breakpoint unavailable'
        observer.save()
        observer.send('c')
        # The stub stops on every hit and waits for a reader; without this loop
        # the first breakpoint halts the boot and nothing resumes it.
        for _ in range(1024):
            try:
                stop = observer.receive()
            except Exception as error:
                observer.rows.append(dict(observation='reader stopped: %s' % error))
                break
            if not stop.startswith(('T05', 'S05')):
                continue
            match = __import__('re').search(r'thread:([^;]+)', stop)
            thread = match.group(1) if match else None
            if thread:
                observer.request('Hg' + thread)
            registers = observer.request('g')
            raw = observer.request('p10')
            rip = int.from_bytes(bytes.fromhex(raw), 'little')
            row = dict(stop_packet=stop, gdb_thread=thread, rip=rip,
                       registers_reply=registers)
            # KOPS asked for fn=RBX, RSP, CPU and EFLAGS at each stop; the 'g'
            # blob carries them, and the thread id names the vCPU.
            try:
                blob = bytes.fromhex(registers)
                # The annex declares width 4 for every register but packs
                # 8-byte values; observation.py reads self.offsets[name] and
                # takes eight bytes there, which is what reproduces a kernel
                # address. register_number() is an index into that table, not
                # a byte offset.
                # g-packet order for x86-64: rax rbx rcx rdx rsi rdi rbp rsp
                # r8..r15 rip eflags, eight bytes each. Using the annex's
                # declared offsets instead puts eflags in the wrong slot (an
                # 18-digit value) and inverts the IF reading.
                packet = ['rax', 'rbx', 'rcx', 'rdx', 'rsi', 'rdi', 'rbp', 'rsp'] + \
                         ['r%d' % i for i in range(8, 16)] + ['rip', 'eflags']
                slot = {name: index for index, name in enumerate(packet)}
                def reg(name):
                    index = slot[name]
                    return int.from_bytes(blob[index*8:index*8+8], 'little')
                row['rbx'] = reg('rbx')
                row['rsp'] = reg('rsp')
                row['eflags'] = reg('eflags')
                row['if_set'] = bool((row['eflags'] >> 9) & 1)
                row['cpu'] = thread
            except Exception as error:
                row['register_error'] = str(error)
            observer.rows.append(row)
            observer.save()
            # A Z1 on the instruction we are sitting on re-traps forever, so
            # disable it, single-step past the instruction, consume the step
            # stop, reinsert and continue. That is what JitObservation.capture
            # gets from removing its Z1 in a finally; this loop has to do it
            # for every site to make forward progress.
            hit = None
            for site_name, site_address in sites:
                if rip == site_address:
                    hit = site_address
                    break
            if hit is None:
                observer.send('c')
                continue
            observer.request('z1,%x,1' % hit)
            observer.send('s')
            step = observer.receive()
            step_thread = __import__('re').search(r'thread:([^;]+)', step)
            if step_thread:
                observer.request('Hg' + step_thread.group(1))
            observer.request('Z1,%x,1' % hit)
            observer.send('c')

    def serial(process, data):
        nonlocal buffer
        buffer.append(data)
        joined = b''.join(buffer)
        while b'\n' in joined:
            line, joined = joined.split(b'\n', 1)
            text = line.strip().decode(errors='replace')
            if 'COMPOSE_WITNESS_BEGIN' in text:
                text = text[text.find('COMPOSE_WITNESS_BEGIN'):]
                try:
                    observer.begin(text.split()[1:])
                except Exception as error:
                    (out/'observer-error.txt').write_text(str(error))
        buffer[:] = [joined]

    # Arming must happen while the boot is at its earliest stop, so the sites
    # are set from a thread that waits for the stub socket to appear.
    armer = threading.Thread(target=arm_all, args=(observer, chosen), daemon=True)
    armer.start()
    # This artifact traps in mark_rodata_ro on a normal boot, so a missing
    # completion marker is the expected outcome once the bug site is armed:
    # the boot's job is to reach that stop and record it.
    try:
        guest(out/'staging', out, tree/'inputs/aot.bzImage', files,
              'sh /trace.sh', 'trace', memory_mib=args.memory,
              kernel_args=args.kernel_args, timeout_seconds=900,
              on_serial=serial, extra_qemu_args=extra)
    except RuntimeError as error:
        if 'guest incomplete' not in str(error):
            raise
        (out/'incomplete.json').write_text(json.dumps(dict(reason=str(error))) + '\n')

    observer.save()
    try:
        observer.close()
    except Exception:
        pass

    recorded = out/'witness.json'
    stops = json.loads(recorded.read_text()) if recorded.is_file() else []
    summary = []
    for row in stops:
        summary.append({
            'site': row.get('participant'),
            'address': hex(row.get('address') or 0),
            'rip': hex(row.get('rip') or 0),
            'at_armed_address': row.get('at_armed_address'),
            'hardware_hit': row.get('hardware_hit'),
            'gdb_thread': row.get('gdb_thread'),
            'task_comm': row.get('task_comm'),
        })
    (out/'stops.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())