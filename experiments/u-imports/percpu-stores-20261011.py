#!/usr/bin/env python3
"""Selected GS store controls only; WK owns the sole whole-image run."""
import csv
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
BUILD=ROOT/'.build/u-gs-field-updates'
RAW=ROOT/'results/u-percpu-stores-20261011'
IMAGE=ROOT/'.build/u-percpu-symbols/kernel'
CANONICAL=Path('/workspaces/canonical/20261006-2d3e88d9f')

def packed(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(gzip.compress(data))

def main():
    global RAW
    if len(sys.argv)>1:
        if sys.argv[1] not in ("--retry-sysfs","--retry-context","--retry-context-fixed","--retry-debug","--retry-authority","--retry-libbpf","--final-fields","--source-null-check"):raise ValueError(sys.argv[1])
        RAW=RAW/sys.argv[1][2:]
    RAW.mkdir()
    source=ROOT/'experiments/u-imports/atomic-retry-20261011.py'
    spec=importlib.util.spec_from_file_location('u_store_guest',source)
    helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
    helper.BUILD=BUILD;helper.RAW=RAW
    owned=['kernel/kernel/ebpfos/percpu_stores.c','kernel/kernel/ebpfos/Makefile',
           'tests/typed-kernel-memory/percpu_store_storage.c',
           'tests/typed-kernel-memory/percpu_store_driver.cpp',
           'tests/typed-kernel-memory/percpu_store_source.c',
           'tests/typed-kernel-memory/percpu_store_execute.cpp',
           'tests/typed-kernel-memory/percpu_stores.cpp',
           'tools/componentizer/idioms/percpu_store_footprint.h',
           'tools/componentizer/idioms/field_authority.c',
           'tools/componentizer/idioms/field_authority_load.c',
           'tools/componentizer/idioms/percpu_effects.h',
           'tools/componentizer/idioms/field_write_table.cpp',
           'tools/componentizer/idioms/koperation_bindings.cpp',
           'tools/componentizer/plan/asm_lifter.h',
           'tools/componentizer/idioms/test_percpu_stores.py']
    for path in [ROOT/p for p in owned]+[Path(__file__),source]:
        packed(RAW/'sources'/(path.name+'.gz'),path.read_bytes())
    for p in BUILD.glob('*.log'):
        packed(RAW/'diagnostics'/(p.name+'.gz'),p.read_bytes())
    for directory in ['compile-logs-store_test','compile-logs-rcu_momentary_eqs']:
        for p in (BUILD/directory).glob('*.gz'):
            (RAW/directory).mkdir(exist_ok=True);(RAW/directory/p.name).write_bytes(p.read_bytes())
    for name in ['store-source.bc','store-driver.bc','store-context.bc','store.o','store.fields','store.sites',
                 'selected-compile.json','build-commands.json','tools/field-tool',
                 'tools/assembly.so','tools/kop-bindings.so','libbpf/libbpf.a','matrix','native','bpf']:
        packed(RAW/'artifacts'/(name.replace('/','_')+'.gz'),(BUILD/name).read_bytes())
    identities={}
    for label,p in [('candidate_image',IMAGE/'arch/x86/boot/bzImage'),
                    ('candidate_btf',IMAGE/'vmlinux'),('config',IMAGE/'.config'),
                    ('canonical_image',CANONICAL/'image.bzImage'),
                    ('canonical_ir',CANONICAL/'linked-ir.bc')]:
        identities[label]=dict(path=str(p),sha256=hashlib.file_digest(p.open('rb'),'sha256').hexdigest())
    identities['kernel_head']=subprocess.check_output(['git','-C','kernel','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    packed(RAW/'identity.json.gz',json.dumps(identities,indent=2).encode())
    candidate=helper.guest('candidate',IMAGE/'arch/x86/boot/bzImage',
        '/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\ncd /output\n/matrix > matrix.txt 2>&1\necho MATRIX_RC=$?\n'
        '/bpf /store.o /store.fields > execution.csv 2> execution.stderr\necho EXECUTION_RC=$?',
        [(BUILD/n,n) for n in ['matrix','bpf','store.o','store.fields']])
    native=helper.guest('native',CANONICAL/'image.bzImage',
        '/native > /output/execution.csv 2> /output/execution.stderr\necho EXECUTION_RC=$?',
        [(BUILD/'native','native')])
    for label,outputs in [('candidate',candidate),('native',native)]:
        for name,data in outputs.items():packed(RAW/label/(name+'.gz'),data)
    print(candidate.get('matrix.txt',b'').decode(),flush=True)
    print(candidate.get('execution.stderr',b'').decode()[-4000:],flush=True)
    print('candidate_records',len(candidate.get('execution.csv',b'').splitlines()),
          'native_records',len(native.get('execution.csv',b'').splitlines()),
          'equal',candidate.get('execution.csv')==native.get('execution.csv'),flush=True)

if __name__=='__main__':main()
