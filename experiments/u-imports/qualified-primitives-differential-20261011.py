#!/usr/bin/env python3
"""Replay the canonical valid-memory oracle on the repaired verifier."""
import csv,hashlib,importlib.util,io
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
RAW=ROOT/'results/u-qualified-primitives-20261011'
BUILD=ROOT/'.build/u-qualified-primitives'
spec=importlib.util.spec_from_file_location('qualified_diff_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py')
h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h);h.BUILD=BUILD;h.RAW=RAW
old=ROOT/'.build/u-percpu-core-next'
image=ROOT/'.build/u-percpu-symbols/kernel/arch/x86/boot/bzImage'
native_image=Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage')
command='/execute /new.o __acpi_release_global_lock 4 > /output/effects.csv 2> /output/effects.err\necho $? > /output/effects.rc'
outputs=[]
for arm,guest_image in [('native',native_image),('bpf',image)]:
 files=[(old/('native' if arm=='native' else 'bpf'),'execute')]
 if arm=='bpf':files.append((old/'new.o','new.o'))
 result=h.guest('effects-'+arm,guest_image,command,files)
 assert result['effects.rc'].strip()==b'0',result['effects.err']
 outputs.append(list(csv.DictReader(io.StringIO(result['effects.csv'].decode()))))
assert len(outputs[0])==len(outputs[1])==4128
assert all(r['errors']==r['outside']=='0' for rows in outputs for r in rows)
assert outputs[0]==outputs[1]
with (ROOT/'experiments/u-imports/qualified-primitives-20261011-differential.csv').open('w',newline='') as f:
 w=csv.writer(f,lineterminator='\n');w.writerow(['function','sequential_pairs','concurrent_rounds','concurrent_calls_per_arm','differences','raw'])
 w.writerow(['__acpi_release_global_lock',4096,32,8192,0,str(RAW.relative_to(ROOT))])
identity_path=ROOT/'experiments/u-imports/qualified-primitives-20261011-identities.csv'
previous=[]
if identity_path.exists():
 with identity_path.open() as f:previous=[r for r in csv.DictReader(f) if r['arm']!='differential']
with identity_path.open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=['arm','path','sha256'],lineterminator='\n');w.writeheader();w.writerows(previous)
 for p in [image,native_image,old/'native',old/'bpf',old/'new.o',old/'retries/1841.bc']:
  w.writerow(dict(arm='differential',path=str(p),sha256=hashlib.file_digest(p.open('rb'),'sha256').hexdigest()))
for name in ['native','bpf','new.o','retries/1841.bc']:
 h.packed(RAW/('differential-'+Path(name).name+'.gz'),(old/name).read_bytes())
h.packed(RAW/'differential-runner.py.gz',Path(__file__).read_bytes())
print('DIFFERENTIAL_COMPLETE pairs=4096 rounds=32 differences=0')
