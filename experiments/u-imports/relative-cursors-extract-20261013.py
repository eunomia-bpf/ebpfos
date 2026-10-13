#!/usr/bin/env python3
"""Extract measured cursor layouts/verdicts and separate-native comparisons."""
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
import tarfile
ROOT=Path(__file__).resolve().parents[2];BUILD=ROOT/'.build/u-relative-cursors';RAW=ROOT/'results/u-relative-cursors-20261013'
rows=[]
def read(name):return gzip.decompress((RAW/name).read_bytes()).decode()
def row(scope,metric,value):rows.append((scope,metric,value))
for name in ['strnlen','strcmp']:
    for arm in ['before','after']:
        record=re.search(r'^'+name+','+name+r'\.group,(\d+),',read(name+'-'+arm+'-cut.log.gz'),re.M)[1]
        row(name+'-'+arm,'record_bytes',record)
        for kind in ['step','group']:
            label=name+'-'+arm+'-'+kind;result=json.loads(read('relative-scope-'+label+'.json.gz'));log=read('relative-scope-'+label+'.verifier.gz')
            assert result['rc']==result['errno']==0
            assert "('__wk_btf_"+(name+'.'+kind).encode().hex()+"') is safe" in log and '(limit 1000000)' in log
            for metric,value in [('load_rc',0),('bpf_slots',result['load_instructions']),('processed',re.search(r'processed (\d+) insns',log)[1]),('states',re.search(r'total_states (\d+)',log)[1])]:row(label,metric,value)
native=[line for line in read('relative-native-execute.log.gz').splitlines() if line.startswith('RESULT,')]
assert read('relative-native-rc.gz').strip()=='0' and len(native)==2048
for arm in ['before','after']:
    assert read('relative-bpf-'+arm+'-rc.gz').strip()=='0'
    text=read('relative-bpf-'+arm+'-execute.log.gz');records=[line for line in text.splitlines() if line.startswith('RESULT,')]
    assert records==native
    completed,pending,entries=re.search(r'COMPLETED,(\d+),pending,(\d+),entries,(\d+),errors,0',text).groups()
    log=read('relative-bpf-'+arm+'-verifier.log.gz');safe=re.findall(r"Func#\d+ \('([^']+)'\) is safe",log);assert len(safe)==5
    for metric,value in [('completed',completed),('differences',0),('pending',pending),('entries',entries),('independently_checked_globals',len(safe)),('processed',re.search(r'processed (\d+) insns',log)[1])]:row('differential-'+arm,metric,value)
for label,names in [('find',['_find_next_bit.step','find_next_clump8.step','find_next_clump8.group']),('pcpu',['pcpu_next_md_free_region.step','pcpu_chunk_refresh_hint.step','pcpu_chunk_refresh_hint.group'])]:
    for name in names:
        out=BUILD/('core-'+label)/name
        if label=='find':
            earlier=ROOT/'.build/u-resume-null-checks'/('core-'+label)/name
            oldobject=earlier/'driver.o';oldfields=earlier/'fields'
            prior=ROOT/'results/u-resume-null-checks-20261013'
        else:
            earlier=BUILD/'guests/resume-core-fs';oldobject=earlier/(label+'-'+name+'.o');oldfields=earlier/(label+'-'+name+'.fields');prior=RAW
        assert (out/'driver.o').read_bytes()==oldobject.read_bytes() and (out/'fields').read_bytes()==oldfields.read_bytes()
        result=json.loads(gzip.decompress((prior/('resume-core-'+label+'-'+name+'.json.gz')).read_bytes()))
        log=gzip.decompress((prior/('resume-core-'+label+'-'+name+'.verifier.gz')).read_bytes()).decode()
        assert result['rc']==0 and "('__wk_btf_"+name.encode().hex()+"') is safe" in log
        for metric,value in [('load_rc',0),('bpf_slots',result['load_instructions']),('processed',re.search(r'processed (\d+) insns',log)[1])]:row('core-'+name,metric,value)
for label in ['cursor-controls','loop-controls','call-controls','null-controls']:
    text=(BUILD/(label+'.log')).read_text();(RAW/(label+'.log.gz')).write_bytes(gzip.compress(text.encode()))
    completed,pending=re.search(r'completed=(\d+) pending=(\d+)',text).groups();row(label,'completed',completed);row(label,'pending',pending)
assert 'captured_field_reads=1 duplicate_edge_cases=200' in (BUILD/'cursor-controls.log').read_text()
row('cursor-controls','duplicate_edge_cases',200);row('cursor-controls','captured_field_read',1)
for metric,value in [('normalised_string_cursors',3),('normalised_allocator_cursors',1),('new_nonnull_contracts',0),('manual_annotations_added',0),('manual_annotation_total',1),('new_KOperations',0),('original_admission_gains',0),('BusyBox_closure_gains',0),('WK_acceptance_pending',1)]:row('scope',metric,value)
identities={}
for label,path in [('before_tool',ROOT/'.build/u-resume-null-checks/returning-steps'),('after_tool',BUILD/'returning-steps'),
                   ('before_program',BUILD/'before-differential.o'),('after_program',BUILD/'after-differential.o'),
                   ('native_executor',BUILD/'native'),('bpf_executor',BUILD/'bpf'),
                   ('l1_image',ROOT/'.build/u-image-nonnull/image/arch/x86/boot/bzImage'),('native_image',Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage'))]:
    identities[label]=dict(path=str(path),sha256=hashlib.file_digest(path.open('rb'),'sha256').hexdigest())
(RAW/'identities.json.gz').write_bytes(gzip.compress(json.dumps(identities,indent=2).encode()))
for label in ['build','prepare','scope','diff-prepare','core-controls','final-controls','final-controls-pass','final-core-identity']:
    path=BUILD/(label+'.log')
    if path.exists():(RAW/(label+'.log.gz')).write_bytes(gzip.compress(path.read_bytes()))
(RAW/'extract-source.log.gz').write_bytes(gzip.compress((ROOT/'.build/u-relative-cursors-extract.log').read_bytes()))
with tarfile.open(RAW/'compiler-inputs.tar.gz','w:gz') as archive:
    for path in sorted(BUILD.rglob('*')):
        if path.is_file() and 'guests' not in path.parts and path.suffix in ['.bc','.o','.ll','.c','.tsv']:
            archive.add(path,arcname=str(path.relative_to(BUILD)))
    for path in [BUILD/'returning-steps',BUILD/'native',BUILD/'bpf',ROOT/'.build/u-resume-null-checks/returning-steps']:
        archive.add(path,arcname='executors/'+('before-tool' if path.parent.name=='u-resume-null-checks' else path.name))
    for name in ['tools/componentizer/idioms/relative_pointer_cursors.h','tools/componentizer/idioms/returning_loop_steps.h',
                 'tools/componentizer/whole_kernel/returning_steps.cpp','tools/componentizer/whole_kernel/test_relative_cursors.py',
                 'tests/typed-kernel-memory/relative_cursor_entry.c','tests/typed-kernel-memory/relative_cursor_execute.cpp']:
        archive.add(ROOT/name,arcname='product/'+name)
with (ROOT/'experiments/u-imports/relative-cursors-20261013.csv').open('w') as stream:
    writer=csv.writer(stream,lineterminator='\n');writer.writerow(['scope','metric','value']);writer.writerows(rows)
print('extracted_rows',len(rows),'native_matches_per_compiler',2048)
