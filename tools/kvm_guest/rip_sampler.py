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
from collections import Counter


def sample_rips(path, count, delay, found, stop, interval=0.5):
    from tools.kvm_guest.memory import QMP
    if stop.wait(delay):
        return
    try:
        qmp = QMP(path)
    except OSError:
        return
    try:
        for _ in range(count):
            if stop.wait(interval):
                break
            text = qmp.command('human-monitor-command', {'command-line': 'info registers -a'})
            found.extend(int(value, 16) for value in re.findall(r'RIP=([0-9a-f]{16})', text))
    except (OSError, RuntimeError):
        pass
    finally:
        try:
            qmp.close()
        except OSError:
            pass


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


def symbolize(vmlinux, rips, kallsyms=None):
    """Count instruction pointers by the symbol that holds them."""
    starts, names = symbols_of(vmlinux, kallsyms)
    counts = Counter()
    for rip in rips:
        index = bisect.bisect_right(starts, rip) - 1
        counts[names[index] if index >= 0 else hex(rip)] += 1
    return counts
