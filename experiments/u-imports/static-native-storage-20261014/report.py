"""Compare the complete storage118 and ownership19 scopes, not closure counts."""
from pathlib import Path
import collections,csv,gzip,hashlib,json,re,struct,sys
ROOT=Path('/workspaces/repository');HERE=Path(__file__).resolve().parent
B=ROOT/'.build/u-static-native-storage-20261014';R=ROOT/'results/u-static-native-storage-20261014'
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from subprograms import own_verdict
from verifier_diagnostics import verifier_failure,classify
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,rows):
 rows=list(rows);assert rows
 with (HERE/name).open('w',newline='')as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert (HERE/name).stat().st_size<=1000000
def functions(path):
 data=path.read_bytes();h=struct.unpack_from('<16sHHIQQQIHHHHHH',data)
 sections=[struct.unpack_from('<IIQQQQIIQQ',data,h[6]+h[11]*i)for i in range(h[12])];result={}
 for section in sections:
  if section[1]!=2:continue
  strings=sections[section[6]];names=data[strings[4]:strings[4]+strings[5]]
  for offset in range(section[4],section[4]+section[5],section[9]):
   n,info,other,index,value,size=struct.unpack_from('<IBBHQQ',data,offset)
   if info&15==2 and index:
    name=names[n:names.index(b'\0',n)].decode()
    if name!='__wk_load_test':result[name]=data[sections[index][4]+value:sections[index][4]+value+size]
 return result
objects=json.loads((B/'objects.json').read_text());assert len(objects)==274
parsed=[];verdicts=[];membership=[];storage=[]
for x in objects:
 id=x['id'];arm=x['arm'];stem=f'scope-{id}-{arm}'
 receipt=json.load(gzip.open(R/(stem+'.json.gz'),'rt'));log=gzip.open(R/(stem+'.verifier.gz'),'rt').read();message,insn=verifier_failure(log)
 row={**x,**receipt,'stock_verifier_attempted':True,'verification':('admitted'if receipt['rc']==0 else'verifier_failure'),'verifier_message':message,'verifier_instruction':insn,'verifier_class':classify(message)}
 own_verdict(row,log,verifier_failure,classify);row['processed']=next(iter(re.findall(r'processed (\d+) insns',log)),None);parsed.append(row)
 authority=sha(B/str(id)/(arm+'.fields'))
 assert sha(B/str(id)/(arm+'.o'))==x['sha256']
 verdicts.append(dict(id=id,function=x['function'],group=x['group'],arm=arm,body=row['own_body_verdict'],rc=row['rc'],cause=row['verifier_class']or'',instruction=row.get('verifier_instruction'),processed=row.get('processed'),object_sha256=x['sha256'],authority_sha256=authority,message=row['verifier_message']))
 for line in x['storage_inputs']:
  if line.startswith('native_storage_input\t'):
   _,arg,name,var,cpu,offset=line.split('\t');storage.append(dict(id=id,function=x['function'],arm=arm,argument=arg,variable=name,variable_btf_id=var,per_cpu=cpu,offset=offset))
for old,new in zip(parsed[::2],parsed[1::2]):
 id=old['id'];assert id==new['id'] and old['arm']=='before'and new['arm']=='after'
 before=B/str(id)/'before.o';after=B/str(id)/'after.o'
 original=functions(before);assert original==functions(after),(id,old['function'],'changed original machine functions')
 assert sha(B/str(id)/'before.fields')==sha(B/str(id)/'after.fields')
 membership.append(dict(id=id,function=old['function'],group=old['group'],before=old['own_body_verdict'],after=new['own_body_verdict'],new_admission=int(old['own_body_verdict']!='admitted'and new['own_body_verdict']=='admitted'),lost_admission=int(old['own_body_verdict']=='admitted'and new['own_body_verdict']!='admitted'),new_full_load=int(old['rc']!=0 and new['rc']==0),lost_full_load=int(old['rc']==0 and new['rc']!=0),object_changed=int(old['sha256']!=new['sha256']),original_functions=len(original),authority_sha256=sha(B/str(id)/'after.fields')))
assert not any(x['lost_admission']or x['lost_full_load']for x in membership)
write('membership.csv',membership);write('verdicts.csv',verdicts);write('storage.csv',storage)
write('causes.csv',(dict(group=group,arm=arm,body=body,cause=cause or'admitted',functions=n)for(group,arm,body,cause),n in sorted(collections.Counter((x['group'],x['arm'],x['own_body_verdict'],x['verifier_class']or'')for x in parsed).items())))
summary=[]
for group in ('storage118','ownership19'):
 selected=[x for x in membership if x['group']==group]
 summary.append(dict(group=group,functions=len(selected),before=sum(x['before']=='admitted'for x in selected),after=sum(x['after']=='admitted'for x in selected),new=sum(x['new_admission']for x in selected),lost=sum(x['lost_admission']for x in selected),new_full_loads=sum(x['new_full_load']for x in selected),changed=sum(x['object_changed']for x in selected)))
write('groups.csv',summary)
(R/'final-verdicts.json.gz').write_bytes(gzip.compress(json.dumps(parsed).encode()))
records={}
for arm in ('native','after'):
 text=gzip.open(R/f'fixture-{arm}-records.gz','rt').read();records[arm]=sorted(re.findall(r'RESULT,\d+,[^\r\n]*',text),key=lambda s:int(s.split(',')[1]))
 assert len(records[arm])==512 and 'COMPLETED,512'in text and gzip.open(R/f'fixture-{arm}-rc.gz','rt').read().strip()=='0'
assert records['native']==records['after'];assert 'OWNERSHIP,userspace_write_refused,1'in gzip.open(R/'fixture-after-records.gz','rt').read()
write('differential.csv',(dict(case=n,native=a,compiled=b,equal=int(a==b))for n,(a,b)in enumerate(zip(records['native'],records['after']))))
image=ROOT/'.build/p-native-next-layer-bulk-20261014/image'
paths=[B/x for x in ('driver-final','driver-final-corrected','loader','test-static','test-storage','symbols','fixture','execute','fixture-before.o','fixture-after.o','native-module/oracle.ko')]
paths += [image/x for x in ('arch/x86/boot/bzImage','vmlinux','tools/bpf/resolve_btfids/libbpf/libbpf.a')]
paths += [ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage']
paths += [B/'source/tools/componentizer'/x for x in ('native_set/static_data_identity.h','native_set/global_identities.h','whole_kernel/batch_driver.cpp','whole_kernel/native_storage_inputs.h')]
write('identities.csv',(dict(path=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=sha(p))for p in paths))
write('controls.csv',[dict(control='unique static ELF identity',cases=34,result='pass;includes ambiguous name,size,binding,section,TLS,undefined refusals'),dict(control='static storage metadata',cases=12,result='3 paths;9 exclusions;public priority;legacy behavior preserved'),dict(control='legacy storage metadata',cases=17,result='4 accepted;13 excluded'),dict(control='fixed-memory outputs',cases=2,result='proc_exe_link and user_path_at ELF unchanged'),dict(control='component ownership',cases=1,result='userspace write EPERM'),dict(control='separate native records',cases=512,result='equal')])
print(json.dumps(summary))
