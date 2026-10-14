"""Extract all 117 final loads against their byte-exact executed baseline."""
from pathlib import Path
import csv,gzip,hashlib,json,re,struct,sys,collections
ROOT=Path('/workspaces/repository');HERE=Path(__file__).resolve().parent
B=ROOT/'.build/u-member-storage-20261014';R=ROOT/'results/u-member-storage-20261014'
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from subprograms import own_verdict
from verifier_diagnostics import verifier_failure,classify
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,rows):
 rows=list(rows);assert rows
 with (HERE/name).open('w',newline='')as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert (HERE/name).stat().st_size<=1000000
def function_bytes(path,name):
 data=path.read_bytes();h=struct.unpack_from('<16sHHIQQQIHHHHHH',data)
 sections=[struct.unpack_from('<IIQQQQIIQQ',data,h[6]+h[11]*i)for i in range(h[12])]
 for section in sections:
  if section[1]!=2:continue
  strings=sections[section[6]];names=data[strings[4]:strings[4]+strings[5]]
  for offset in range(section[4],section[4]+section[5],section[9]):
   n,info,other,index,value,size=struct.unpack_from('<IBBHQQ',data,offset)
   if names[n:names.index(b'\0',n)].decode()==name and info&15==2 and index:
    return data[sections[index][4]+value:sections[index][4]+value+size]
 raise ValueError((path,name))
previous=json.load(gzip.open(ROOT/'results/u-trusted-storage-20261014/paired-verdicts.json.gz','rt'))
previous={x['id']:x for x in previous if x['arm']=='after'}
current=json.loads((B/'objects.json').read_text());assert len(current)==117
parsed=[];membership=[];verdicts=[];storage=[]
for x in current:
 id=x['id'];stem=f'scope-{id}-after';receipt=json.load(gzip.open(R/(stem+'.json.gz'),'rt'));log=gzip.open(R/(stem+'.verifier.gz'),'rt').read();message,insn=verifier_failure(log)
 row={**x,**receipt,'stock_verifier_attempted':True,'verification':('admitted'if receipt['rc']==0 else'verifier_failure'),'verifier_message':message,'verifier_instruction':insn,'verifier_class':classify(message)}
 own_verdict(row,log,verifier_failure,classify);parsed.append(row);old=previous[id]
 files={arm:(B/'baseline'/str(id)/'after.o'if arm=='before'else B/str(id)/'after.o')for arm in ('before','after')}
 assert sha(files['before'])==old['sha256'] and sha(files['after'])==row['sha256']
 body={arm:hashlib.sha256(function_bytes(path,x['function'])).hexdigest()for arm,path in files.items()};assert body['before']==body['after']
 table=sha(B/str(id)/'after.fields');assert table==sha(B/'baseline'/str(id)/'after.fields')
 for arm,value in (('before',old),('after',row)):
  verdicts.append(dict(id=id,function=x['function'],arm=arm,body=value['own_body_verdict'],rc=value['rc'],cause=value['verifier_class']or'',instruction=value.get('verifier_instruction'),object_sha256=value['sha256'],authority_sha256=table,message=value['verifier_message']))
 membership.append(dict(id=id,function=x['function'],before=old['own_body_verdict'],after=row['own_body_verdict'],new_admission=int(old['own_body_verdict']!='admitted'and row['own_body_verdict']=='admitted'),lost_admission=int(old['own_body_verdict']=='admitted'and row['own_body_verdict']!='admitted'),object_changed=int(old['sha256']!=row['sha256']),machine_body_sha256=body['after'],authority_sha256=table))
 if old['sha256']!=row['sha256']:
  for line in x['storage_inputs']:
   if line.startswith('native_storage_input\t'):
    _,arg,name,var,cpu,offset=line.split('\t');storage.append(dict(id=id,function=x['function'],argument=arg,variable=name,variable_btf_id=var,per_cpu=cpu,offset=offset))
assert not any(x['lost_admission']for x in membership)
write('membership.csv',membership);write('verdicts.csv',verdicts);write('storage.csv',storage)
write('causes.csv',(dict(body=body,cause=cause or'admitted',functions=n)for(body,cause),n in sorted(collections.Counter((x['own_body_verdict'],x['verifier_class']or'')for x in parsed).items())))
(R/'final-verdicts.json.gz').write_bytes(gzip.compress(json.dumps(parsed).encode()))
records={}
for arm in ('native','after'):
 text=gzip.open(R/f'fixture-{arm}-records.gz','rt').read();records[arm]=sorted(re.findall(r'RESULT,\d+,[^\r\n]*',text),key=lambda s:int(s.split(',')[1]))
 assert len(records[arm])==512 and 'COMPLETED,512'in text and gzip.open(R/f'fixture-{arm}-rc.gz','rt').read().strip()=='0'
assert records['native']==records['after'];assert 'OWNERSHIP,userspace_write_refused,1'in gzip.open(R/'fixture-after-records.gz','rt').read()
write('differential.csv',(dict(case=n,native=a,compiled=b,equal=int(a==b))for n,(a,b)in enumerate(zip(records['native'],records['after']))))
paths=[B/x for x in ('baseline/driver-after','driver-final','baseline/loader','types.so','before-types.so','test-members','test-storage','execute','fixture-before.o','fixture-after.o','native-module/oracle.ko')]
paths += [ROOT/'.build/p-remaining-bindings-bulk-20261014/image'/x for x in ('arch/x86/boot/bzImage','vmlinux','tools/bpf/resolve_btfids/libbpf/libbpf.a')]
paths += [ROOT/'tools/componentizer'/x for x in ('btf_debug_types.h','whole_kernel/batch_driver.cpp','whole_kernel/native_storage_inputs.h','whole_kernel/test_native_storage_members.cpp')]
write('identities.csv',(dict(path=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=sha(p))for p in paths))
write('controls.csv',[dict(control='whole-storage metadata',cases=17,result='4 accepted;13 excluded;pointer target refused'),dict(control='embedded metadata paths',cases=3,result='ordinary member,array element,CPU member'),dict(control='embedded metadata exclusions',cases=8,result='const,tag,pointer,union,crossing,alignment,flexible,empty'),dict(control='imported allocation layout',cases=1,result='full layout matches'),dict(control='shared importer refactor',cases=13,result='before/after typed bitcode identical'),dict(control='output-only source storage',cases=2,result='proc_exe_link and user_path_at ELF unchanged'),dict(control='component ownership',cases=1,result='userspace write EPERM'),dict(control='separate native records',cases=512,result='equal'),dict(control='host publication import search',cases=2,result='initial import fails before staging;isolated import succeeds;no guest run')])
print(json.dumps(dict(group=117,before=sum(x['own_body_verdict']=='admitted'for x in previous.values()),after=sum(x['own_body_verdict']=='admitted'for x in parsed),new=sum(x['new_admission']for x in membership),loss=sum(x['lost_admission']for x in membership),changed=sum(x['object_changed']for x in membership),verdicts=dict(collections.Counter(x['own_body_verdict']for x in parsed)))))
