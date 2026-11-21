#!/usr/bin/env python3
"""Reproduce btf_datasec_check_meta (kernel/bpf/btf.c:5152-5218) on a BTF dump.

Fails a datasec when any VAR violates, in dump order:
  offset < last_end  (covers duplicates at the same offset AND out-of-order/overlapping)
  offset >= t->size ; size==0 or size > t->size ; end > t->size ; sum(sizes) > t->size
"""
import re, subprocess, sys
from pathlib import Path
B = '/workspaces/store/trees/edit-loop-native/features.capture/bpftool/bootstrap/bpftool'

def check(path):
    out = subprocess.run([B,'btf','dump','file',str(path),'format','raw'],
                         capture_output=True, text=True)
    if out.returncode: sys.exit('bpftool failed: '+out.stderr.strip()[:200])
    sec=None; size=None; bad=[]
    for line in out.stdout.splitlines():
        m = re.match(r"\[\d+\] DATASEC '([^']+)' size=(\d+)", line)
        if m: sec, size = m.group(1), int(m.group(2)); last=0; total=0; continue
        if sec is None: continue
        m = re.search(r"type_id=\d+ offset=(\d+) size=(\d+) \(VAR '([^']+)'\)", line)
        if not m: continue
        off, sz, name = int(m.group(1)), int(m.group(2)), m.group(3)
        if off < last:      bad.append((sec,name,off,'offset < last_end %d' % last))
        elif off >= size:   bad.append((sec,name,off,'offset >= datasec size %d' % size))
        elif sz == 0:       bad.append((sec,name,off,'size == 0'))
        elif off+sz > size: bad.append((sec,name,off,'end > size'))
        last = off+sz; total += sz
    return bad

bad = check(sys.argv[1])
print('%s  violations: %d' % (sys.argv[1], len(bad)))
for b in bad[:12]: print('   %-9s %-50s @%d  %s' % b)
sys.exit(1 if bad else 0)
