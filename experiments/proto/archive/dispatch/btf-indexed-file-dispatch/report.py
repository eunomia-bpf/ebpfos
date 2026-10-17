#!/usr/bin/env python3
"""Compare the same typed dispatch with repeated resolution or immutable metadata."""
from pathlib import Path
import argparse,csv,gzip,io,json,re,statistics
HERE=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args()
def read(name):return gzip.decompress((a.raw/(name+'.gz')).read_bytes()).decode()
def rows(name):return list(csv.DictReader(io.StringIO(read(name))))
def write(name,data):
 with (HERE/name).open('w') as f:w=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');w.writeheader();w.writerows(data)
 assert (HERE/name).stat().st_size<=1000000
for name in ('run.py','probe.c','caller.bpf.c','control.cpp','abi.h'):assert (HERE/name).read_bytes()==gzip.decompress((a.raw/(name+'.gz')).read_bytes()),name
native=rows('native/cases.csv');assert len(native)==96;all_cases=[];measurements=[];setup=[]
for label in ('native','linear','indexed'):
 assert read(label+'/module.rc').strip()==read(label+'/control.rc').strip()=='0'
 data=rows(label+'/cases.csv');assert all(r['errors']=='0' for r in data)
 positive=[r for r in data if r['mode']=='0'];assert len(positive)==96
 for n,r in zip(native,positive):assert all(n[k]==r[k] for k in ('site','offset','whence','mode','result','position','cursor'))
 if label!='native':
  assert len(data)==384
  for i,r in enumerate(positive):
   for mode,rejected in enumerate(data[i*4+1:i*4+4],1):assert int(rejected['mode'])==mode and rejected['result']=='-91' and rejected['position']==r['position'] and rejected['cursor']=='1'
  log=read(label+'/verifier.log');m=re.search(r'processed (\d+) insns \(limit (\d+)\)',log);assert m and m[1]=='86' and m[2]=='1000000'
  assert 'trusted_ptr_file(ref_obj_id=' in log and 'call proto_file_put#' in log
 else:m=None
 found=re.search(r'PROTO_INDEX,entries=(\d+),bytes=(\d+),build_ns=(\d+),indexed=(\d+)',read(label+'/kernel.log'));assert found and (found[1],found[2])==('3','48') and int(found[4])==int(label=='indexed')
 setup.append(dict(variant=label,entries=found[1],metadata_bytes=found[2],initialization_ns=found[3],indexed=found[4]))
 for site,field in enumerate(('read','llseek','fsync')):
  selected=[int(r['elapsed_ns']) for r in positive if int(r['site'])==site];assert len(selected)==32
  measurements.append(dict(variant=label,site=site,field=field,cases=32,median_ns=statistics.median(selected),minimum_ns=min(selected),maximum_ns=max(selected),refusals=0 if label=='native' else 96,processed='' if m is None else m[1],limit='' if m is None else m[2]))
 all_cases += [dict(variant=label,**r) for r in data]
assert '.data..ro_after_init' in read('module-sections.log')
# Both variants consume one module/caller/controller; only the module parameter differs.
context=json.loads(read('context.json'));assert context['image_sha256']=='af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39'
for label in ('native','linear','indexed'):assert json.loads(read(label+'-command.json'))['image_sha256']==context['image_sha256']
write('measurements.csv',measurements);write('setup.csv',setup);write('cases.csv',all_cases)
write('attempts.csv',[dict(raw=str(a.raw),native=96,linear_matches=96,indexed_matches=96,linear_refusals=288,indexed_refusals=288,errors=0,outcome='first complete construction and three separate KVM boots pass')])
write('shape.csv',[dict(phase='construct',operation='For every callable core entry, resolve its complete unambiguous same-image FUNC_PROTO; require original checked_function(target,target); refuse before kfunc registration on failure'),dict(phase='publish',operation='Sort (function_start:u64,prototype:u32,padding:4) records by exact address; reject duplicates; mark array __ro_after_init; no code or proof results stored'),dict(phase='call',operation='Binary-search target and internal witness addresses; reject missing exact starts; compare original BTF types with unchanged ebpfos_checked_type_equal; call through existing typed entry'),dict(phase='lifetime',operation='Core function starts and vmlinux BTF stay live for this fixed image; program/module ownership pins the metadata; no publication/update protocol implemented')])
print(json.dumps(dict(native=96,linear_matches=96,indexed_matches=96,refusals=576,errors=0,metadata_bytes=48,setup=setup,measurements=measurements)))
