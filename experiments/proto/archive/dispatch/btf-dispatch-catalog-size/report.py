#!/usr/bin/env python3
"""Extract actual catalog-size controls without repeating their KVM execution."""
from pathlib import Path
import argparse,csv,gzip,io,json,re,statistics
HERE=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args()
def read(name):return gzip.decompress((a.raw/(name+'.gz')).read_bytes()).decode()
def rows(name):return list(csv.DictReader(io.StringIO(read(name))))
def write(name,data):
 with (HERE/name).open('w') as f:
  w=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');w.writeheader();w.writerows(data)
 assert (HERE/name).stat().st_size<=1000000
for name in ('run.py','probe.c','caller.bpf.c','control.cpp','abi.h'):
 assert (HERE/name).read_bytes()==gzip.decompress((a.raw/(name+'.gz')).read_bytes()),name
native=rows('native/cases.csv');assert len(native)==96
measurements=[];setups=[];cases=[];catalog=[];prototypes={}
expected_names={'generic_read_dir','dcache_dir_lseek','noop_fsync'}
export_names=set(re.findall(r'^"([^"]+)",$',read('export_candidates.h'),re.M))
for label,count in (('native',3),('index3',3),('index64',64),('index512',512)):
 assert read(label+'/module.rc').strip()==read(label+'/control.rc').strip()=='0'
 data=rows(label+'/cases.csv');assert len(data)==(96 if label=='native' else 384)
 assert all(r['errors']=='0' for r in data)
 positive=[r for r in data if r['mode']=='0'];assert len(positive)==96
 for n,r in zip(native,positive):
  assert all(n[k]==r[k] for k in ('site','offset','whence','mode','result','position','cursor'))
 processed='';limit=''
 if label!='native':
  for i,r in enumerate(positive):
   for mode,rejected in enumerate(data[i*4+1:i*4+4],1):
    assert int(rejected['mode'])==mode and rejected['result']=='-91'
    assert rejected['position']==r['position'] and rejected['cursor']=='1'
  log=read(label+'/verifier.log')
  m=re.search(r'processed (\d+) insns \(limit (\d+)\)',log)
  assert m and m[1]=='86' and m[2]=='1000000'
  assert 'trusted_ptr_file(ref_obj_id=' in log and 'call proto_file_put#' in log
  processed,limit=m[1],m[2]
 kernel=read(label+'/kernel.log')
 m=re.search(r'PROTO_INDEX,entries=(\d+),used_bytes=(\d+),allocated_bytes=(\d+),catalog_bytes=(\d+),build_ns=(\d+),scanned=(\d+),skipped=(\d+)',kernel)
 assert m and int(m[1])==count and int(m[2])==count*16 and int(m[3])==8192 and int(m[4])==4096
 assert int(m[6])-int(m[7])==count-3
 setups.append(dict(variant=label,entries=count,used_index_bytes=m[2],allocated_index_bytes=m[3],allocated_callable_bytes=m[4],initialization_ns=m[5],candidates_scanned=m[6],candidates_skipped=m[7]))
 found=re.findall(r'PROTO_ENTRY,(\d+),([^,\s]+),(\d+)',kernel)
 assert len(found)==count and [int(x[0]) for x in found]==list(range(count))
 names={x[1] for x in found};assert len(names)==count and expected_names<=names and names<=export_names|expected_names
 for ordinal,name,prototype in found:
  assert int(prototype)>0
  if name in prototypes:assert prototype==prototypes[name]
  prototypes[name]=prototype
  catalog.append(dict(variant=label,ordinal=ordinal,function=name,prototype=prototype))
 for site,field in enumerate(('read','llseek','fsync')):
  times=[int(r['elapsed_ns']) for r in positive if int(r['site'])==site];assert len(times)==32
  measurements.append(dict(variant=label,entries=count,field=field,cases=32,median_ns=statistics.median(times),minimum_ns=min(times),maximum_ns=max(times),refusals=0 if label=='native' else 96,processed=processed,limit=limit))
 cases += [dict(variant=label,**r) for r in data]
context=json.loads(read('context.json'))
assert context['image_sha256']=='af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39'
for label in ('native','index3','index64','index512'):
 assert json.loads(read(label+'-command.json'))['image_sha256']==context['image_sha256']
assert '.data..ro_after_init' in read('module-sections.log')
write('measurements.csv',measurements);write('setup.csv',setups);write('catalog.csv',catalog);write('cases.csv',cases)
write('shape.csv',[dict(phase='candidate',operation='Built-in exported names from matching Module.symvers; core function-start and full BTF self-check still required; no extra target body executes'),dict(phase='construct',operation='Retain three original witnesses; accept exported candidates through unchanged linear guard until entries=3/64/512; refuse whole initialization if requested count cannot be reached'),dict(phase='publish',operation='Sort distinct (u64 address,u32 prototype,4B padding); immutable active count and arrays; reserve 512 records for all controls'),dict(phase='call',operation='Two exact-address binary searches over active count; unchanged full BTF comparison then existing typed native call; ordinary BPF pointer/reference/context checks'),dict(phase='lifetime',operation='Fixed permanent core functions and same-image BTF; no dynamic update or BPF target admission')])
write('attempts.csv',[dict(raw=str(a.raw),native=96,compiled_matches=288,refusals=864,errors=0,exercised_call_sites=3,index_sizes='3/64/512',outcome='four separate KVM boots pass')])
print(json.dumps(dict(native=96,compiled_matches=288,refusals=864,errors=0,setup=setups,measurements=measurements)))
