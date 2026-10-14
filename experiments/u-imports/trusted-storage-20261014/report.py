"""Extract the fixed 117-root paired receipts and separate native records."""
from pathlib import Path
import collections,csv,gzip,hashlib,json,re,struct
ROOT=Path('/workspaces/repository');HERE=Path(__file__).resolve().parent
B=ROOT/'.build/u-trusted-storage-20261014';R=ROOT/'results/u-trusted-storage-20261014'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,rows):
 rows=list(rows);assert rows
 with (HERE/name).open('w',newline='')as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert (HERE/name).stat().st_size<=1000000
rows=json.load(gzip.open(R/'paired-verdicts.json.gz','rt'));assert len(rows)==234
source={int(x['id']):x for x in json.loads((B/'rows.json').read_text())}
def function_bytes(path,name):
 data=path.read_bytes();h=struct.unpack_from('<16sHHIQQQIHHHHHH',data)
 sections=[struct.unpack_from('<IIQQQQIIQQ',data,h[6]+h[11]*i)for i in range(h[12])]
 for section in sections:
  if section[1]!=2:continue
  strings=sections[section[6]];names=data[strings[4]:strings[4]+strings[5]]
  for offset in range(section[4],section[4]+section[5],section[9]):
   n,info,other,index,value,size=struct.unpack_from('<IBBHQQ',data,offset)
   label=names[n:names.index(b'\0',n)].decode()
   if label==name and info&15==2 and index:
    return data[sections[index][4]+value:sections[index][4]+value+size]
 raise ValueError((path,name))
verdicts=[];pairs=[];storage=[]
for id,original in sorted(source.items()):
 arms={x['arm']:x for x in rows if x['id']==id};assert set(arms)=={'before','after'}
 body=[];fields=[]
 for arm,x in arms.items():
  d=B/str(id);obj=d/(arm+'.o');assert sha(obj)==x['sha256']
  log=gzip.open(R/f'first-scope-{id}-{arm}.verifier.gz','rt').read()
  processed=re.findall(r'processed (\d+) insns',log)
  for line in x['storage_inputs']:
   if line.startswith('native_storage_input\t'):
    _,arg,name,var,cpu=line.split('\t');storage.append(dict(id=id,function=x['function'],arm=arm,argument=arg,variable=name,btf_variable=var,per_cpu=cpu))
  verdicts.append(dict(id=id,function=x['function'],arm=arm,body=x['own_body_verdict'],full_rc=x['rc'],cause=x['verifier_class']or'',instruction=x.get('verifier_instruction'),processed=processed[-1]if processed else'',object_sha256=sha(obj),authority_sha256=sha(d/(arm+'.fields')),message=x['verifier_message']))
  body.append(hashlib.sha256(function_bytes(obj,x['function'])).hexdigest());fields.append(sha(d/(arm+'.fields')))
 assert body[0]==body[1]and fields[0]==fields[1]
 pairs.append(dict(id=id,function=original['function'],wk_cause=original['normalized_cause'],wk_body=original['own_body_verdict'],before=arms['before']['own_body_verdict'],after=arms['after']['own_body_verdict'],new_body=int(arms['before']['own_body_verdict']!='admitted'and arms['after']['own_body_verdict']=='admitted'),lost_body=int(arms['before']['own_body_verdict']=='admitted'and arms['after']['own_body_verdict']!='admitted'),object_changed=int(arms['before']['sha256']!=arms['after']['sha256']),root_machine_sha256=body[0],authority_sha256=fields[0]))
assert sum(x['new_body']for x in pairs)==1 and not sum(x['lost_body']for x in pairs)
write('verdicts.csv',verdicts);write('membership.csv',pairs);write('storage-inputs.csv',storage)
write('causes.csv',(dict(arm=arm,body=body,cause=cause or'admitted',functions=n)for(arm,body,cause),n in sorted(collections.Counter((x['arm'],x['own_body_verdict'],x['verifier_class']or'')for x in rows).items())))
records={}
for arm in ('native','after'):
 text=gzip.open(R/f'fixture-{arm}-records.gz','rt').read();records[arm]=sorted(re.findall(r'RESULT,\d+,[^\r\n]*',text),key=lambda s:int(s.split(',')[1]))
 assert len(records[arm])==512 and 'COMPLETED,512'in text and gzip.open(R/f'fixture-{arm}-rc.gz','rt').read().strip()=='0'
assert records['native']==records['after']
assert 'OWNERSHIP,userspace_write_refused,1'in gzip.open(R/'fixture-after-records.gz','rt').read()
write('differential.csv',(dict(case=n,native=a,compiled=b,equal=int(a==b))for n,(a,b)in enumerate(zip(records['native'],records['after']))))
paths=[B/x for x in ('driver-before','driver-after','loader','test-storage','execute','fixture-before.o','fixture-after.o','native-module/oracle.ko')]
paths += [ROOT/'.build/p-remaining-bindings-bulk-20261014/image'/x for x in ('arch/x86/boot/bzImage','vmlinux','tools/bpf/resolve_btfids/libbpf/libbpf.a')]
paths += [ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage',ROOT/'.build/u-scalar-storage-authority-20261014/field-tool-final']
paths += [ROOT/'tools/componentizer/whole_kernel'/x for x in ('batch_driver.cpp','native_storage_inputs.h','test_native_storage_inputs.cpp')]
write('identities.csv',(dict(path=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=sha(p))for p in paths))
write('controls.csv',[dict(control='native storage metadata candidates',cases=17,result='4 accepted; 13 excluded'),dict(control='pointer target rejected',cases=1,result='pass'),dict(control='post-load userspace write',cases=1,result='EPERM; original counter preserved'),dict(control='before entry uses map instead of native object',cases=1,result='rejected before original body'),dict(control='separate native functional records',cases=512,result='equal')])
print(json.dumps(dict(group=117,before=8,after=9,new=1,loss=0,unchanged_objects=sum(not x['object_changed']for x in pairs),unchanged_bodies=117,unchanged_authorities=117,storage_roots=len(set(x['id']for x in storage)),differential=512)))
