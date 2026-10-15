#!/usr/bin/env python3
"""Compare three actual file-operation targets and their rejected alternatives."""
from pathlib import Path
import argparse,csv,gzip,io,json,re,statistics
HERE=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args()
def read(name):return gzip.decompress((a.raw/(name+'.gz')).read_bytes()).decode()
def rows(name):return list(csv.DictReader(io.StringIO(read(name))))
def write(name,data):
 with (HERE/name).open('w') as f:w=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');w.writeheader();w.writerows(data)
 assert (HERE/name).stat().st_size<=1000000
for name in ('run.py','probe.c','caller.bpf.c','control.cpp','abi.h','inspect.cpp'):assert (HERE/name).read_bytes()==gzip.decompress((a.raw/(name+'.gz')).read_bytes()),name
for mode in ('native','compiled'):assert read(mode+'/control.rc').strip()==read(mode+'/module.rc').strip()=='0'
native=rows('native/cases.csv');compiled=rows('compiled/cases.csv');assert len(native)==96 and len(compiled)==384
assert all(int(r['errors'])==0 for r in native+compiled)
positive=[r for r in compiled if r['mode']=='0'];assert len(positive)==len(native)
for n,c in zip(native,positive):assert all(n[k]==c[k] for k in ('site','offset','whence','mode','result','position','cursor')),(n,c)
for i,c in enumerate(positive):
 for rejected in compiled[i*4+1:i*4+4]:assert rejected['result']=='-91' and rejected['position']==c['position'] and rejected['cursor']=='1'
log=read('compiled/verifier.log');m=re.search(r'processed (\d+) insns \(limit (\d+)\)',log);assert m and m[2]=='1000000'
assert 'trusted_ptr_file(ref_obj_id=' in log and 'call proto_file_put#' in log
measurements=[]
for site,field,target in [(0,'read','generic_read_dir'),(1,'llseek','dcache_dir_lseek'),(2,'fsync','noop_fsync')]:
 n=[r for r in native if int(r['site'])==site];c=[r for r in positive if int(r['site'])==site];bad=[r for r in compiled if int(r['site'])==site and int(r['mode'])]
 assert len(n)==len(c)==32 and len(bad)==96
 measurements.append(dict(site=site,field=field,native_target=target,native_cases=len(n),compiled_matches=len(c),wrong_type_refusals=32,interior_refusals=32,null_refusals=32,native_median_ns=statistics.median(int(r['elapsed_ns']) for r in n),dispatch_median_ns=statistics.median(int(r['elapsed_ns']) for r in c),processed=m[1],limit=m[2]))
write('measurements.csv',measurements);write('native.csv',native);write('cases.csv',compiled)
source=json.loads(read('sites.json'))
selected=[r for r in source if (r['caller']=='vfs_read' and len(r['parameters'])==4) or r['caller'] in ('vfs_llseek','vfs_fsync_range')];assert len(selected)==3
for r in selected:assert r['calling_convention']==0
write('source-sites.csv',[dict(caller=r['caller'],block=r['block'],instruction=r['instruction'],calling_convention=r['calling_convention'],return_bits=r['return_bits'],parameters=';'.join(r['parameters']),called_value=r['called_value'],field_address=r['field_address']) for r in selected])
write('shape.csv',[dict(site=0,source='vfs_read: file.f_op.read',typed_entry='s64 proto_read(file*,char* nullable,size_t,loff_t*,u64 target)',witness='generic_read_dir',result='original ssize_t bits'),dict(site=1,source='vfs_llseek: file.f_op.llseek',typed_entry='s64 proto_seek(file*,s64 offset,int whence,u64 target)',witness='dcache_dir_lseek',result='original loff_t bits'),dict(site=2,source='vfs_fsync_range: file.f_op.fsync',typed_entry='s64 proto_sync(file*,s64 start,s64 end,int datasync,u64 target)',witness='noop_fsync',result='original i32 sign-extended for observation')])
write('attempts.csv',[dict(attempt=i,raw=f'results/proto-btf-file-dispatch-20261015-{i:02d}',outcome=text) for i,text in enumerate(['Host module name/initcall collisions; no KVM','Removed KF_TRUSTED_ARGS flag; assembler failure','Registration refused; no compiled body executed','Explicit ramfs; missing BTF_KFUNCS set flag still refuses registration','Native96 pass; libbpf refuses opaque FWD against native STRUCT','Typed STRUCT handle loads; callable catalog absent so96 positive guards refuse','Guard diagnosis: source types match; callable catalog still absent','Per-parameter diagnosis confirms source prototypes; no guard bypass','Three C-ABI callable exports supplied;96 matches and288 correct refusals','Source-call inspection included in replay; fresh96 matches and288 refusals'],1)])
print(json.dumps(dict(native=96,matches=96,refusals=288,errors=0,processed=int(m[1]),measurements=measurements)))
