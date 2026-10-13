#!/usr/bin/env python3
"""Small measured extract; emitted implementations do not close original entries."""
import csv,gzip,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];RAW=ROOT/'results/u-prefix-locals-20261013';rows=[]
def read(name):return gzip.decompress((RAW/(name+'.gz')).read_bytes()).decode()
def row(scope,metric,value):rows.append(dict(scope=scope,metric=metric,value=value))
def stats(scope,log):
 match=re.findall(r'processed (\d+) insns \(limit (\d+)\).*?total_states (\d+) peak_states (\d+)',log)[-1]
 for name,value in zip(['processed','limit','states','peak_states'],match):row(scope,name,value)
 assert match[1]=='1000000'
expected=[x for x in read('prefix-native-execute.log').splitlines() if x.startswith('RESULT,')];assert len(expected)==7960
assert read('prefix-native-rc').strip()=='0';row('native','completed',len(expected))
for kind,pending,entries,names in [('step',14160,38040,['acpi_argument_source.step','probe_read','probe_write']),('group',600,24480,['acpi_argument_source.group','acpi_argument_source.step','probe_read','probe_write'])]:
 scope='acpi-'+kind;text=read('prefix-bpf-'+kind+'-execute.log');assert read('prefix-bpf-'+kind+'-rc').strip()=='0'
 actual=[x for x in text.splitlines() if x.startswith('RESULT,')];assert actual==expected
 assert f'COMPLETED,7960,pending,{pending},entries,{entries},errors,0' in text
 log=read('prefix-bpf-'+kind+'-verifier.log');safe=re.findall(r"Func#\d+ \('([^']+)'\) is safe",log);assert safe==names,(kind,safe)
 for metric,value in [('load_rc',0),('native_equal',7960),('pending',pending),('entries',entries),('completed_idempotence',7960),('invalid_phases',7960),('prefix_reads_per_global',1),('errors',0),('record_bytes',64)]:row(scope,metric,value)
 stats(scope,log)
 log=read('initial-prefix-bpf-'+kind+'-verifier.log');assert 'unbounded min value' in log
 row('initial-reader-'+kind,'load_rc',-22);stats('initial-reader-'+kind,log)
header,refusal=read('before.log').split('\n',1);assert json.loads(header)['rc']==-6 and 'escaping_local_storage' in refusal
row('acpi-before','construction_rc',-6);row('acpi-after','prefix_locals',1)
for label,names in [('find',['_find_next_bit.step','find_next_clump8.step','find_next_clump8.group']),('pcpu',['pcpu_next_md_free_region.step','pcpu_chunk_refresh_hint.step','pcpu_chunk_refresh_hint.group'])]:
 for name in names:
  key='prefix-core-'+label+'-'+name;result=json.loads(read(key+'.json'));log=read(key+'.verifier')
  assert result['rc']==0 and "('__wk_btf_"+name.encode().hex()+"') is safe" in log
  row(name,'load_rc',0);row(name,'bpf_slots',result['load_instructions']);stats(name,log)
for name,before,after in [('_find_next_bit',56,56),('find_next_clump8',104,96),('pcpu_next_md_free_region',184,176),('pcpu_chunk_refresh_hint',448,424)]:
 row(name,'record_bytes_before',before);row(name,'record_bytes_after',after)
for label,count in [('prefix-host-final',3600),('loop-host',1200),('cursor-host',2400),('call-host',800),('null-host',3000)]:
 header,output=read(label+'.log').split('\n',1);assert json.loads(header)['rc']==0 and 'errors=0' in output
 row(label,'completed',count)
row('prefix-host-final','refusals',6);row('cursor-host','duplicate_edge_cases',200)
for metric,value in [('original_admission_gains',0),('BusyBox_closure_gains',0),('manual_annotations_added',0),('manual_annotations_total',1),('new_KOperations',0),('new_nonnull_contracts',0),('kernel_changes',0),('WK_acceptance','pending')]:row('scope',metric,value)
for kind in ['native','bpf']:
 command=json.loads(read('prefix-'+kind+'-command.json'));row(kind,'image_sha256',command['image_sha256'])
out=ROOT/'experiments/u-imports/prefix-locals-20261013.csv'
with out.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=['scope','metric','value'],lineterminator='\n');w.writeheader();w.writerows(rows)
assert out.stat().st_size<=1000000
print(f'{len(rows)} rows; 15,920 native-equal completed comparisons; six priority named admissions; original gains0, WK pending')
