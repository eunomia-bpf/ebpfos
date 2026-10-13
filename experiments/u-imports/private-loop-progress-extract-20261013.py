#!/usr/bin/env python3
"""Extract actual division verdicts and separate-native results; retain raw inputs."""
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
import tarfile

ROOT=Path(__file__).resolve().parents[2];BUILD=ROOT/'.build/u-private-loop-progress';RAW=ROOT/'results/u-private-loop-progress-20261013'
rows=[]
def read(name):return gzip.decompress((RAW/name).read_bytes()).decode()
def row(scope,metric,value):rows.append((scope,metric,value))
for arm in ['before','after']:
    result=json.loads(read('scope-'+arm+'.json.gz'));log=read('scope-'+arm+'.verifier.gz')
    assert result['rc']==(-22 if arm=='before' else 0)
    assert '(limit 1000000)' in log
    assert ('infinite loop detected at insn 15' in log) if arm=='before' else "('__wk_btf_697465725f6469765f7536345f72656d') is safe" in log
    for metric,value in [('load_rc',result['rc']),('bpf_slots',result['load_instructions']),
                         ('processed',re.search(r'processed (\d+) insns',log)[1]),('states',re.search(r'total_states (\d+)',log)[1])]:row(arm,metric,value)
records={}
for arm in ['native','bpf']:
    assert read('diff-'+arm+'-rc.gz').strip()=='0'
    text=read('diff-'+arm+'-execute.log.gz');records[arm]=[line for line in text.splitlines() if line.startswith('RESULT,')]
    assert 'COMPLETED,2050,errors,0' in text
assert len(records['native'])==len(records['bpf'])==2050 and records['native']==records['bpf']
assert records['bpf'][-2].split(',')[4:6]==['3','0'] and records['bpf'][-1].split(',')[4:6]==['1','0']
row('differential','completed',2050);row('differential','differences',0);row('differential','quotient_wrap_cases',2)
log=read('diff-bpf-verifier.log.gz')
assert "('__wk_btf_697465725f6469765f7536345f72656d') is safe" in log
row('differential','processed',re.search(r'processed (\d+) insns',log)[1])
for name in ['old-controls','private-controls','guards','mixed-controls','clock-control','build','prepare','driver','diff-prepare']:
    path=BUILD/(name+'.log')
    if path.exists():(RAW/(name+'.log.gz')).write_bytes(gzip.compress(path.read_bytes()))
assert '13 source controls: 2 private facts; 11' in (BUILD/'private-controls.log').read_text()
assert 'byte-identical' in (BUILD/'clock-control.log').read_text()
row('host','private_source_controls',13);row('host','prior_source_controls',4)
row('host','mixed_arithmetic_matches',4096);row('host','guard_arithmetic_matches',4096)
row('clock_regression','byte_identical_object',1)
assert 'SOURCE_PURE_PROGRESS loops=1' in read('after-lower/idioms.gz')
assert 'SOURCE_PURE_PROGRESS' not in read('before-lower/idioms.gz')
row('compiler','new_original_source_progress_facts',1)
for metric,value in [('manual_annotations_added',0),('manual_annotation_total',1),('new_KOperations',0),
                     ('focused_original_admission_gains',1),('WK_acceptance_pending',1),('whole_image_BusyBox_gain_measured',0)]:row('scope',metric,value)
identities={}
for name,path in [('source',ROOT/'.build/u-subtractive-division/source/15413.bc'),
                  ('before_plugin',BUILD/'products-before/loop-counts.so'),('after_plugin',BUILD/'loop-counts.so'),
                  ('before_program',BUILD/'before/driver.o'),('after_program',BUILD/'after/driver.o'),
                  ('differential_program',BUILD/'differential.o'),('native_executor',BUILD/'native'),('bpf_executor',BUILD/'bpf'),
                  ('native_image',Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage')),
                  ('l1_image',ROOT/'.build/u-image-nonnull/image/arch/x86/boot/bzImage')]:
    identities[name]=dict(path=str(path),sha256=hashlib.file_digest(path.open('rb'),'sha256').hexdigest())
(RAW/'identities.json.gz').write_bytes(gzip.compress(json.dumps(identities,indent=2).encode()))
wk=json.loads(gzip.decompress((ROOT/'results/u-resume-null-checks-20261013/wk-selected-causes.json.gz').read_bytes()))
cause=next(item for item in wk if item['function']=='iter_div_u64_rem')
(RAW/'wk-cause.json.gz').write_bytes(gzip.compress(json.dumps(cause).encode()))
(RAW/'extract-source.log.gz').write_bytes(gzip.compress((ROOT/'.build/u-subtractive-division-extract.log').read_bytes()))
with tarfile.open(RAW/'compiler-inputs.tar.gz','w:gz') as archive:
    for path in (ROOT/'.build/u-subtractive-division/source').iterdir():
        if path.suffix in ['.bc','.tsv']:archive.add(path,arcname='source/'+path.name)
    for path in sorted(BUILD.rglob('*')):
        if path.is_file() and not path.is_symlink() and 'guests' not in path.parts and path.suffix in ['.bc','.o','.ll','.so']:
            archive.add(path,arcname=str(path.relative_to(BUILD)))
    archive.add(BUILD/'products-before/loop-counts.so',arcname='before-plugin.so')
    for name in ['native','bpf']:archive.add(BUILD/name,arcname=name)
    for name in ['tools/componentizer/idioms/source_loop_progress.h','tools/componentizer/idioms/subtraction_loops.h',
                 'tools/componentizer/idioms/constant_loop_counts.cpp','tools/componentizer/idioms/test_private_loop_progress.py',
                 'tests/subtraction-loops/division_execute.cpp','tests/subtraction-loops/division_entry.c']:
        archive.add(ROOT/name,arcname='product/'+name)
with (ROOT/'experiments/u-imports/private-loop-progress-20261013.csv').open('w') as stream:
    writer=csv.writer(stream,lineterminator='\n');writer.writerow(['scope','metric','value']);writer.writerows(rows)
print('extracted_rows',len(rows),'separate_native_matches',len(records['bpf']))
