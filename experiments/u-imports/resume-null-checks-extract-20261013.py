#!/usr/bin/env python3
"""Extract actual KVM verdicts and retain the small selected compiler inputs."""
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
import tarfile

ROOT=Path(__file__).resolve().parents[2]
BUILD=ROOT/'.build/u-resume-null-checks'
RAW=ROOT/'results/u-resume-null-checks-20261013'
rows=[]
def read(name):return gzip.decompress((RAW/name).read_bytes()).decode()
def row(scope,metric,value):rows.append((scope,metric,value))
for name in ['before-positive','before-unchecked','after-unchecked']:
    result=json.loads(read('resume-bpf-'+name+'.json.gz'))
    log=read('resume-bpf-'+name+'.verifier.gz')
    assert result['rc']==-13 and "invalid mem access 'mem_or_null'" in log
    for metric,value in [('load_rc',result['rc']),('bpf_slots',result['load_instructions']),
                         ('processed',re.search(r'processed (\d+) insns',log)[1]),
                         ('states',re.search(r'total_states (\d+)',log)[1])]:row(name,metric,value)
assert (BUILD/'before-unchecked.o').read_bytes()==(BUILD/'after-unchecked.o').read_bytes()
row('unchecked','byte_identical',1)
records={}
for arm in ['native','bpf']:
    assert read('resume-'+arm+'-rc.gz').strip()=='0'
    records[arm]=[line for line in read('resume-'+arm+'-execute.log.gz').splitlines() if line.startswith('RESULT,')]
assert len(records['native'])==len(records['bpf'])==2049 and records['native']==records['bpf']
log=read('resume-bpf-verifier.log.gz')
safe=re.findall(r"Func#\d+ \('([^']+)'\) is safe",log)
assert set(safe)=={name+'.'+kind for name in ['guarded','parent','joined'] for kind in ['step','group']}
assert '(limit 1000000)' in log
for metric,value in [('load_rc',0),('independently_checked_globals',len(safe)),
                     ('processed',re.search(r'processed (\d+) insns',log)[1]),
                     ('states',re.search(r'total_states (\d+)',log)[1])]:row('after-positive',metric,value)
execution=read('resume-bpf-execute.log.gz')
completed,pending,entries=re.search(r'COMPLETED,(\d+),pending,(\d+),entries,(\d+),errors,0',execution).groups()
assert completed=='2049' and 'INVALID_NULL_RESUMES,128,source_effects,0,record_changes,0' in execution
for metric,value in [('completed',completed),('differences',0),('pending',pending),('entries',entries),('invalid_null_resumes',128)]:row('differential',metric,value)
for name in ['bpf_prog_array_length','count_strings_kernel']:
    for arm in ['before','after']:
        for kind in ['step','group']:
            scope=name+'-'+arm+'-'+kind
            result=json.loads(read('resume-scope-'+scope+'.json.gz'))
            log=read('resume-scope-'+scope+'.verifier.gz')
            if name=='bpf_prog_array_length':
                assert result['rc']==-2 and result['stage']=='open'
                assert "extern 'dummy_bpf_prog'" in read('resume-scope-'+scope+'-load.log.gz')
            else:
                assert result['rc']==-13 and "invalid mem access 'scalar'" in log
            row(scope,'load_rc',result['rc']);row(scope,'bpf_slots',result['load_instructions'])
            if log:row(scope,'processed',re.search(r'processed (\d+) insns',log)[1])
for label,names in [('find',['_find_next_bit.step','find_next_clump8.step','find_next_clump8.group']),
                    ('pcpu',['pcpu_next_md_free_region.step','pcpu_chunk_refresh_hint.step','pcpu_chunk_refresh_hint.group'])]:
    for name in names:
        scope=label+'-'+name;result=json.loads(read('resume-core-'+scope+'.json.gz'))
        log=read('resume-core-'+scope+'.verifier.gz')
        assert result['rc']==result['errno']==0
        assert "('__wk_btf_"+name.encode().hex()+"') is safe" in log and '(limit 1000000)' in log
        for metric,value in [('load_rc',0),('bpf_slots',result['load_instructions']),
                             ('processed',re.search(r'processed (\d+) insns',log)[1]),
                             ('states',re.search(r'total_states (\d+)',log)[1])]:row(scope,metric,value)
core=(BUILD/'core-controls.log').read_text()
assert len(re.findall(r'^byte_identical,[^,]+,1$',core,re.M))==4
row('core-controls','byte_identical_objects',4)
for name in ['host','call-controls','loop-controls']:
    data=(BUILD/(name+'.log')).read_bytes();(RAW/(name+'.log.gz')).write_bytes(gzip.compress(data))
    count=re.search(r'completed=(\d+) pending=(\d+)',data.decode()).groups()
    row(name,'completed',count[0]);row(name,'pending',count[1])
for name,count in [('guarded',1),('parent',1),('joined',2),('unchecked',0)]:
    assert 'source_null_checks,'+name+','+str(count) in read('after-'+name+'.log.gz')
    row(name,'restored_source_argument_checks',count)
for metric,value in [('manual_annotations_added',0),('manual_annotation_total',1),('new_KOperations',0),
                     ('new_nonnull_contracts',0),('original_admission_gains',0),('BusyBox_closure_gains',0)]:row('scope',metric,value)
identities={}
for name,path in [('native_image',Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage')),
                  ('l1_image',ROOT/'.build/u-image-nonnull/image/arch/x86/boot/bzImage'),
                  ('before_compiler',ROOT/'.build/u-returning-calls/returning-steps'),('after_compiler',BUILD/'returning-steps'),
                  ('before_program',BUILD/'before-positive.o'),('after_program',BUILD/'after-positive.o'),
                  ('native_executor',BUILD/'native'),('bpf_executor',BUILD/'bpf')]:
    identities[name]=dict(path=str(path),sha256=hashlib.file_digest(path.open('rb'),'sha256').hexdigest())
(RAW/'identities.json.gz').write_bytes(gzip.compress(json.dumps(identities,indent=2).encode()))
for name in ['build','prepare','canonical-extract','support-extract','canonical-prepare','core-controls']:
    path=BUILD/(name+'.log')
    if path.exists():(RAW/(name+'.log.gz')).write_bytes(gzip.compress(path.read_bytes()))
with tarfile.open(RAW/'compiler-inputs.tar.gz','w:gz') as archive:
    for path in sorted(BUILD.rglob('*')):
        if path.is_file() and 'guests' not in path.parts and path.suffix in ['.bc','.o','.c','.tsv']:
            archive.add(path,arcname=str(path.relative_to(BUILD)))
    for path in [BUILD/'returning-steps',BUILD/'native',BUILD/'bpf',ROOT/'.build/u-returning-calls/returning-steps']:
        archive.add(path,arcname='executors/'+('before-compiler' if path.parent.name=='u-returning-calls' else path.name))
    for name in ['tools/componentizer/idioms/returning_loop_steps.h','tools/componentizer/idioms/returning_call_steps.h',
                 'tools/componentizer/idioms/image_nonnull_arguments.h','tools/componentizer/whole_kernel/returning_steps.cpp',
                 'tools/componentizer/whole_kernel/test_resume_null_checks.py','tests/typed-kernel-memory/resume_null_execute.cpp',
                 'tests/typed-kernel-memory/resume_null_entry.c']:
        archive.add(ROOT/name,arcname='product/'+name)
with (ROOT/'experiments/u-imports/resume-null-checks-20261013.csv').open('w') as stream:
    writer=csv.writer(stream,lineterminator='\n');writer.writerow(['scope','metric','value']);writer.writerows(rows)
print('extracted_rows',len(rows),'separate_native_matches',2049)
