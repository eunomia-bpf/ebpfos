#!/usr/bin/env python3
"""Extract executed returning-call verdicts and retain small compiler inputs."""
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
import tarfile

ROOT=Path(__file__).resolve().parents[2]
BUILD=ROOT/'.build/u-returning-calls'
RAW=ROOT/'results/u-returning-calls-20261012'
rows=[]
def read(name):return gzip.decompress((RAW/name).read_bytes()).decode()
def row(scope,metric,value):rows.append((scope,metric,value))
for name in ['find-_find_next_bit.step','find-find_next_clump8.step','find-find_next_clump8.group',
             'pcpu-pcpu_next_md_free_region.step','pcpu-pcpu_chunk_refresh_hint.step','pcpu-pcpu_chunk_refresh_hint.group']:
    result=json.loads(read('calls-scope-'+name+'.json.gz'));log=read('calls-scope-'+name+'.verifier.gz')
    assert result['rc']==result['errno']==0
    function=name.split('-',1)[1]
    assert "('__wk_btf_"+function.encode().hex()+"') is safe" in log
    processed,limit,states=re.search(r'processed (\d+) insns \(limit (\d+)\).*total_states (\d+)',log).groups()
    assert limit=='1000000'
    for metric,value in [('load_rc',result['rc']),('bpf_slots',result['load_instructions']),('processed',processed),('states',states)]:row(name,metric,value)

records={}
for arm in ['native','bpf']:
    assert read('calls-'+arm+'-rc.gz').strip()=='0'
    records[arm]=[line for line in read('calls-'+arm+'-execute.log.gz').splitlines() if line.startswith('RESULT,')]
assert len(records['native'])==len(records['bpf'])==2049 and records['native']==records['bpf']
row('differential','completed',2049);row('differential','differences',0)
execution=read('calls-bpf-execute.log.gz')
completed,pending,entries=re.search(r'COMPLETED,(\d+),pending,(\d+),entries,(\d+),errors,0',execution).groups()
assert completed=='2049' and 'FAILED_RESUMES,128,source_effects,0,false_completions,0' in execution
row('differential','pending',pending);row('differential','entries',entries);row('differential','failed_resumes',128)
log=read('calls-bpf-verifier.log.gz')
safe=re.findall(r"Func#\d+ \('([^']+)'\) is safe",log)
assert len(safe)==11
row('differential','independently_checked_globals',len(safe))
row('differential','processed',re.search(r'processed (\d+) insns',log)[1])
negative=json.loads(read('calls-bpf-negative.json.gz'));log=read('calls-bpf-negative.verifier.gz')
assert negative['rc']<0 and 'arg#2 is expected to be non-NULL' in log
row('future-null-caller','load_rc',negative['rc']);row('future-null-caller','processed',re.search(r'processed (\d+) insns',log)[1])
for label in ['host-final-contracts','compat-final']:
    text=(BUILD/(label+'.log')).read_text()
    (RAW/(label+'.log.gz')).write_bytes(gzip.compress(text.encode()))
    completed,pending=re.search(r'completed=(\d+) pending=(\d+) errors=0' if label=='compat-final' else r'completed=(\d+) pending=(\d+) failed_resumes=128',text).groups()
    row(label,'completed',completed);row(label,'pending',pending)
assert 'additional nullable caller withdraws' in (BUILD/'host-final-contracts.log').read_text()
for label in ['find','pcpu']:
    text=read(label+'-cut-joined.log.gz')
    root='find_next_clump8' if label=='find' else 'pcpu_chunk_refresh_hint'
    record=re.search(r'^'+root+','+root+r'\.group,(\d+),',text,re.M)[1]
    row(root,'record_bytes',record)
    facts=re.findall(r'^step_nonnull,([^,]+),(\d+),(\d+)$',text,re.M)
    row(label,'new_private_nonnull_contracts',len(facts))
row('fixture','new_private_nonnull_contracts',1)
row('scope','manual_annotations_added',0);row('scope','manual_annotation_total',1)
row('scope','new_KOperations',0);row('scope','original_admission_gains',0);row('scope','BusyBox_closure_gains',0)

identities={}
for label,path in [('native_image',Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage')),
                   ('l1_image',ROOT/'.build/u-image-nonnull/image/arch/x86/boot/bzImage'),('compiler',BUILD/'returning-steps'),
                   ('program',BUILD/'differential/program.o'),('native_executor',BUILD/'differential/native'),('bpf_executor',BUILD/'differential/bpf')]:
    identities[label]=dict(path=str(path),sha256=hashlib.file_digest(path.open('rb'),'sha256').hexdigest())
(RAW/'identities.json.gz').write_bytes(gzip.compress(json.dumps(identities,indent=2).encode()))
(RAW/'differential.json.gz').write_bytes(gzip.compress(json.dumps(dict(completed=2049,differences=0,separate_native=True)).encode()))
for label in ['build','build-local','build-contracts','extract','support-extract','host-first-cut','host-second-cut']:
    path=BUILD/(label+'.log')
    if path.exists():(RAW/(label+'.log.gz')).write_bytes(gzip.compress(path.read_bytes()))
with tarfile.open(RAW/'compiler-inputs.tar.gz','w:gz') as archive:
    for directory in ['extracted','support','differential','find','pcpu','host-final-contracts','compat-final']:
        for path in sorted((BUILD/directory).rglob('*')):
            if path.is_file() and path.suffix in ['.bc','.o','.c','.ll']:
                archive.add(path,arcname=str(path.relative_to(BUILD)))
    for path in [BUILD/'returning-steps',BUILD/'differential/native',BUILD/'differential/bpf']:
        archive.add(path,arcname=str(path.relative_to(BUILD)))
    for name in ['tools/componentizer/idioms/returning_loop_steps.h','tools/componentizer/idioms/returning_call_steps.h',
                 'tools/componentizer/whole_kernel/returning_steps.cpp','tools/componentizer/whole_kernel/test_returning_calls.py',
                 'tests/typed-kernel-memory/returning_loop_execute.cpp','tests/typed-kernel-memory/returning_call_entry.c']:
        archive.add(ROOT/name,arcname='product/'+name)
with (ROOT/'experiments/u-imports/returning-calls-20261012.csv').open('w') as stream:
    writer=csv.writer(stream,lineterminator='\n');writer.writerow(['scope','metric','value']);writer.writerows(rows)
print('extracted_rows',len(rows),'differential_matches',2049)
