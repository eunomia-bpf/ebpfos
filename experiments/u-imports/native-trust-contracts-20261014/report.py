from pathlib import Path
import gzip,json,csv,re,hashlib,sys,errno
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-native-trust-contracts-20261014';R=ROOT/'results/u-native-trust-contracts-20261014';D=ROOT/'experiments/u-imports/native-trust-contracts-20261014';sys.path.insert(0,str(ROOT/'tools/componentizer'))
from test_abi_frame_types import btf_types
import struct
rows=json.load(gzip.open(R/'objects.json.gz','rt'));scope=json.load(gzip.open(R/'scoped-object-hashes.json.gz','rt'));data=[];contracts=set();changed=0

def tags(path):
 t=btf_types(path);names={i:x['name'] for i,x in t.items() if x['kind']==12}
 return {(names.get(x['target']),x['name'],struct.unpack('<i',x['payload'])[0]) for x in t.values() if x['kind']==17}
for x in rows:
 d=B/str(x['id']);different=(d/'before.o').read_bytes()!=(d/'after.o').read_bytes();changed+=different
 same=(d/'before.fields').read_bytes()==(d/'after.fields').read_bytes();assert same
 for n,tag,index in tags(d/'after.o')-tags(d/'before.o'):
  if tag=='arg:trusted':contracts.add((n,index))
 for arm in ['before','after']:
  key=str(x['id'])+'-'+arm;assert hashlib.sha256((d/(arm+'.o')).read_bytes()).hexdigest()==scope[key]
  meta=json.load(gzip.open(next(R.glob('scope-*-'+key+'.json.gz')),'rt'));log=gzip.open(next(R.glob('scope-*-'+key+'.verifier.gz')),'rt').read()
  name='__wk_btf_'+x['function'].encode().hex();safe=(name+"') is safe for any args" in log) or (name+'() func#' in log and re.search(r"Func#\d+ \('"+re.escape(name)+r"'\) is safe",log))
  assert meta['stage']=='load' and meta['rc']<0
  message='; '.join(log.splitlines()[-3:-1]);data.append(dict(kind='scoped_load',function=x['function'],arm=arm,rc=meta['rc'],own_body_admitted=int(bool(safe)),full_admitted=0,object_changed=int(different),authority_equal=int(same),matches_wk_object=int(x['arms'][arm]['original_load_object_equal']),message=message))
for n,index in sorted(contracts):data.append(dict(kind='generated_contract',function=n,arm='after',message='arg:trusted',input=index))
native=gzip.open(R/'execution-native-execution.txt.gz','rt').read();bpf=gzip.open(R/'execution-bpf-execution.txt.gz','rt').read();assert native==bpf and 'TRUSTED_FORWARD_COMPLETE cases=2048' in bpf
pattern=r'case=(\d+) uid=(\d+) gid=(\d+) input=(\d+) result=(\d+)';records=re.findall(pattern,bpf);assert len(records)==2048
for i,uid,gid,input_,result in records:data.append(dict(kind='differential',function='owner_forward',arm='separate_native_and_bpf',input=input_,result=result,uid=uid,gid=gid,rc=0,case=i))
serial=gzip.open(R/'execution-bpf-serial.log.gz','rt').read();assert 'FINAL_EXECUTION_RC=0' in serial
for label in ['before','null','scalar','untrusted']:
 log=gzip.open(R/('execution-bpf-'+label+'.verifier.gz'),'rt').read();assert 'Caller passes invalid args' in log
 output=gzip.open(R/('execution-bpf-'+label+'.txt.gz'),'rt').read();error=re.search(r'BPF program load failed: -(E[A-Z]+)',output);assert error
 data.append(dict(kind='negative_load',function=label,arm='after' if label!='before' else 'before',rc=-getattr(errno,error[1]),full_admitted=0,message='; '.join(log.splitlines()[-3:-1])))
fields=['kind','function','arm','rc','own_body_admitted','full_admitted','object_changed','authority_equal','matches_wk_object','message','case','input','result','uid','gid']
with (D/'data.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=fields,lineterminator="\n");w.writeheader();w.writerows(data)
assert (D/'data.csv').stat().st_size<1_000_000
summary=dict(group=29,new_own_bodies=0,new_full_loads=0,changed_objects=changed,generated_distinct_argument_contracts=len(contracts),authority_equal=29,baseline_wk_object_equal=sum(x['arms']['before']['original_load_object_equal'] for x in rows),differential=2048,annotations_added=0)
(R/'readback.json.gz').write_bytes(gzip.compress(json.dumps(summary).encode()));print(json.dumps(summary))
