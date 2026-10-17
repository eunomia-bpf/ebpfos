#!/usr/bin/env python3
"""Record an attributable real guest fault for the existing exact-object filter."""
import fcntl
import gzip
import hashlib
import json
import os
from pathlib import Path
import re


def record_fault(serial, snapshots, index=None):
    serial = Path(serial)
    if not serial.is_file():
        return dict(attributed=False, reason='no failed guest serial')
    body = serial.read_bytes()
    if serial.suffix == '.gz':
        body = gzip.decompress(body)
    text = body.decode(errors='replace')
    if 'Oops:' not in text and 'Kernel panic' not in text:
        return dict(attributed=False, reason='no kernel fault')
    # The first faulting instruction matters. A BPF caller later in a native
    # fault's stack is not evidence that the caller object itself failed.
    rip = re.search(r'RIP:\s+\S+:([^\s+]+)', text)
    symbol = re.fullmatch(r'bpf_prog_[0-9a-f]+_(.+)', rip[1]) if rip else None
    if not symbol:
        return dict(attributed=False, reason='faulting instruction is not an offered BPF body')
    name = symbol[1]
    candidates = [r for rows in snapshots for r in rows
                  if r.get('status') == 'emitted' and r['function'] == name]
    objects = {}
    try:
        for row in candidates:
            for key in ['object', 'next_object']:
                if key in row:
                    path = Path(row[key])
                    objects[hashlib.sha256(path.read_bytes()).hexdigest()] = str(path)
    except OSError:
        return dict(attributed=False, reason='faulted object is unavailable', function=name)
    # Different offered versions need a real JIT-to-object receipt. A symbol
    # alone cannot choose one, so keep that fault fatal and unattributed.
    if len(objects) != 1:
        return dict(attributed=False, reason='fault symbol has no unique offered object', function=name)
    digest, path = next(iter(objects.items()))
    failure = dict(function=name, object=path, object_sha256=digest,
                   reason='actual JIT execution fault', fault_function=name,
                   serial=str(serial), source_admission_revoked=False, linked_credit=0)
    if index is not None:
        index = Path(index)
        index.parent.mkdir(parents=True, exist_ok=True)
        # Parallel cold runs must not lose another observed failed version.
        with index.with_name(index.name + '.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            previous = json.loads(gzip.decompress(index.read_bytes())) if index.exists() else []
            if not any(r['function'] == name and r['object_sha256'] == digest for r in previous):
                previous.append(failure)
                temporary = index.with_name(index.name + '.' + str(os.getpid()) + '.tmp')
                temporary.write_bytes(gzip.compress(json.dumps(previous).encode()))
                temporary.replace(index)
    return dict(attributed=True, failure=failure, recorded=index is not None)
