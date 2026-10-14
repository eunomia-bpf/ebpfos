from pathlib import Path
import gzip,json,csv,re,sys,struct,hashlib
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-nullable-trusted-forwarders-20261014';R=ROOT/'results/u-nullable-trusted-forwarders-20261014';OLD=ROOT/'.build/u-native-trust-contracts-20261014';D=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tools/componentizer'));from test_abi_frame_types import btf_types
objects=json.load(gzip.open(R/'objects.json.gz','rt'));recorded=json.load(gzip.open(R/'scoped-object-hashes.json.gz','rt'));assert objects==recorded
data=[];changes=[]
def tags(path):
 types=btf_types(path);names={i:t['name'] for i,t in types.items() if t['kind']==12}
 return {(names.get(t['target']),t['name'],struct.unpack('<i',t['payload'])[0]) for t in types.values() if t['kind']==17}
for x in objects:
 name=x['function'];ident=str(x['id']);assert (OLD/ident/'after.fields').read_bytes()==(B/ident/'after.fields').read_bytes()
 for arm in ['before','after']:
  key=ident+'-'+arm;path=(OLD if arm=='before' else B)/ident/'after.o';assert hashlib.sha256(path.read_bytes()).hexdigest()==x[arm+'_sha256']
  meta=json.load(gzip.open(next((R/'fixed-scope').glob('scope-*-'+key+'.json.gz')),'rt'));log=gzip.open(next((R/'fixed-scope').glob('scope-*-'+key+'.verifier.gz')),'rt').read()
  encoded='__wk_btf_'+name.encode().hex();safe=("'"+encoded+"') is safe for any args") in log
  assert meta['stage']=='load' and not meta['verifier_log_full'];assert meta['rc']<0 and not safe
  data.append(dict(kind='group_load',function=name,arm=arm,rc=meta['rc'],own_body_admitted=int(safe),full_admitted=0,object_changed=int(x['changed']),authority_equal=1,message='; '.join(log.splitlines()[-3:-1])))
 for function,tag,index in sorted(tags(B/ident/'after.o')-tags(OLD/ident/'after.o')):
  changes.append((function,tag,index));data.append(dict(kind='generated_contract',function=function,arm='after',case=index,message=tag))
for arm in ['before','after']:
 meta=json.load(gzip.open(R/('probes-dput-'+arm+'.json.gz'),'rt'));log=gzip.open(R/('probes-dput-'+arm+'.verifier.gz'),'rt').read();safe="'__wk_btf_64707574') is safe for any args" in log
 assert meta['stage']=='load' and (meta['rc']==0)==(arm=='after') and safe==(arm=='after')
 data.append(dict(kind='typed_null_probe',function='dput',arm=arm,rc=meta['rc'],own_body_admitted=int(safe),full_admitted=int(meta['rc']==0),authority_equal=1,message='; '.join(log.splitlines()[-3:-1])))
assert (B/'dput-before.fields').read_bytes()==(B/'dput-after.fields').read_bytes()
native=gzip.open(R/'execution-native-execution.txt.gz','rt').read();compiled=gzip.open(R/'execution-bpf-execution.txt.gz','rt').read();assert native==compiled and 'NULLABLE_FORWARD_COMPLETE cases=2048' in native
records=re.findall(r'case=(\d+) present=(\d+) input=(\d+) result=(\d+)',native);assert len(records)==2048
for case,present,input_,result in records:data.append(dict(kind='differential',function='nullable_outer',case=case,present=present,input=input_,result=result))
serial=gzip.open(R/'execution-bpf-serial.log.gz','rt').read();assert 'EXECUTION_RC=0' in serial and 'SCALAR_RC=5' in serial and 'BEFORE_RC=5' in serial
assert 'Oops:' not in serial and 'BUG:' not in serial
invalid=gzip.open(R/'execution-bpf-scalar.verifier.gz','rt').read();assert 'typed pointer requires a pointer or literal NULL' in invalid
data.append(dict(kind='negative_load_only',function='scalar_or_null',arm='after',rc=-22,full_admitted=0,message='typed pointer requires a pointer or literal NULL'))
for arm in ['native','bpf']:assert 'EXECUTION_RC=0' in gzip.open(R/('execution-'+arm+'-serial.log.gz'),'rt').read()
fields=['kind','function','arm','rc','own_body_admitted','full_admitted','object_changed','authority_equal','message','case','present','input','result']
with (D/'data.csv').open('w') as f:
 writer=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(data)
assert (D/'data.csv').stat().st_size<1_000_000
summary=dict(group=29,unchanged_wk_cohort_gains=0,changed_objects=sum(x['changed'] for x in objects),typed_null_original_body_gain=1,typed_null_complete_load_gain=1,differential=2048,annotations_added=0,kernel_image=hashlib.file_digest(open(B/'image-fixed/arch/x86/boot/bzImage','rb'),'sha256').hexdigest(),btf_image=hashlib.file_digest(open(B/'image-fixed/vmlinux','rb'),'sha256').hexdigest(),after_plugin=hashlib.sha256((B/'after.so').read_bytes()).hexdigest(),before_plugin=hashlib.sha256((OLD/'after.so').read_bytes()).hexdigest(),generated_tags=changes)
(R/'readback.json.gz').write_bytes(gzip.compress(json.dumps(summary).encode()));print(json.dumps(summary))
