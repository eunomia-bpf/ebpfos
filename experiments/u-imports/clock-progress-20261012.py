#!/usr/bin/env python3
"""Scoped clock regression with original source progress captured early."""
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
import tarfile

ROOT=Path(__file__).resolve().parents[2]
BUILD=ROOT/'.build/u-clock-regression'
RAW=ROOT/'results/u-clock-regression-20261012'
before=json.loads(gzip.decompress((RAW/'current-before.json.gz').read_bytes()))
after=json.loads(gzip.decompress((RAW/'core-after.json.gz').read_bytes()))
assert before['rc']==-22 and after['rc']==0
logs={}
for label,path in [('before',RAW/'current-before.verifier.gz'),('after',RAW/'core-after.verifier.gz')]:
    logs[label]=gzip.decompress(path.read_bytes()).decode()
assert 'infinite loop detected at insn 34' in logs['before']
assert "('__wk_btf_746b5f7874696d655f616464') is safe" in logs['after']
records={}
for arm in ('native','bpf'):
    assert gzip.decompress((RAW/('diff-'+arm+'-rc.gz')).read_bytes()).strip()==b'0'
    records[arm]=[line for line in gzip.decompress((RAW/('diff-'+arm+'-execute.log.gz')).read_bytes()).splitlines() if line.startswith(b'SUB case=')]
assert records['native']==records['bpf'] and len(records['bpf'])==256
assert (BUILD/'integrated/program.o').read_bytes()==(BUILD/'after/program.o').read_bytes()
with tarfile.open(RAW/'compiler-inputs.tar.gz','w:gz') as archive:
    for directory in ('extracted','before','before-current','after','integrated','differential','source-controls','mixed-controls'):
        for path in (BUILD/directory).rglob('*'):
            if path.is_file():archive.add(path,arcname=path.relative_to(BUILD),recursive=False)
    for relative in ('tools/componentizer/idioms/source_loop_progress.h',
                     'tools/componentizer/idioms/constant_loop_counts.cpp',
                     'tools/componentizer/idioms/subtraction_loops.h',
                     'tools/componentizer/idioms/test_source_loop_progress.py',
                     'tests/subtraction-loops/prepare.cpp','tests/subtraction-loops/control.cpp',
                     'tests/subtraction-loops/test_guards.py'):
        archive.add(ROOT/relative,arcname=relative,recursive=False)
identities={}
for label,path in [('source',BUILD/'extracted/6433.bc'),('loop_plugin',BUILD/'loop-counts.so'),
                  ('l1_image',ROOT/'.build/u-image-nonnull/image/arch/x86/boot/bzImage'),
                  ('native_image',Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage'))]:
    identities[label]=hashlib.sha256(path.read_bytes()).hexdigest()
(RAW/'identities.json.gz').write_bytes(gzip.compress(json.dumps(identities).encode()))
with (ROOT/'experiments/u-imports/clock-progress-20261012.csv').open('w') as output:
    writer=csv.writer(output,lineterminator='\n');writer.writerow(['kind','case','rc','processed','states','count','detail'])
    for label,verdict in [('before',before),('after',after)]:
        stat=re.findall(r'processed (\d+) insns .*?total_states (\d+)',logs[label])[-1]
        writer.writerow(['kvm_load',label,verdict['rc'],*stat,verdict['load_instructions'],'current zero-preserving plugin; original named body'])
    writer.writerow(['differential','complete_private_state',0,'','',256,'640 bytes; input unchanged; separate native Linux'])
    writer.writerow(['host','source_progress',0,'','',4,'one source-pure promise; erased effect/no promise/function-only retain zero'])
    writer.writerow(['host','mixed_width',0,'','',4096,'32 summaries; three exclusions; two retained zero forms'])
    writer.writerow(['host','guards',0,'','',4096,'three excluded loops unchanged; zero path retained'])
    writer.writerow(['compiler_fact','scoped_source_pure_loops','','','',2,'original loop progress promise plus source purity; no clock range fact'])
    for label,value in [('manual_annotations_added',0),('manual_annotations_total',1),('new_KOperations',0),('focused_original_recoveries',1),('WK_acceptance_pending',1)]:
        writer.writerow(['scope',label,'','','',value,''])
    for label,value in identities.items():writer.writerow(['identity',label,'','','','',value])
print('clock: current before rejects35; after admits69; 256 complete states match')
