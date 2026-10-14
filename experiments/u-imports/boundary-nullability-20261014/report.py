"""Extract complete ownership-group verdicts, caller refusals and execution pairs."""
from pathlib import Path
import csv,gzip,hashlib,json,re,tarfile
ROOT=Path('/workspaces/repository'); B=ROOT/'.build/u-boundary-nullability-20261014'; R=ROOT/'results/u-boundary-nullability-20261014'; HERE=Path(__file__).resolve().parent
rows=[];verdicts={};objects=json.load(gzip.open(R/'objects.json.gz','rt'))
assert len(objects)==40 and objects==json.load(gzip.open(R/'measured-objects.json.gz','rt'))
for item in objects:
    prefix='scope-'+str(item['id'])+'-'+item['arm'];receipt=json.load(gzip.open(R/(prefix+'.json.gz'),'rt'));log=gzip.open(R/(prefix+'.verifier.gz'),'rt').read()
    assert not receipt['verifier_log_full']
    target='__wk_btf_'+item['function'].encode().hex()
    own=target in re.findall(r"Func#[0-9]+ \('([^']+)'\) is safe for any args that match",log)
    verdicts[(item['function'],item['arm'])]=(own,receipt['rc']==0)
    messages=[line for line in log.splitlines() if any(s in line for s in ['expected=','invalid mem access','must be referenced','must point to scalar','Caller passes invalid args'])]
    rows.append(dict(kind='group',function=item['function'],arm=item['arm'],rc=receipt['rc'],own_body_admitted=own,full_load=receipt['rc']==0,detail='; '.join(messages[-2:]),receipt=prefix+'.json.gz'))
gains={name for name,arm in verdicts if arm=='after' and verdicts[(name,arm)][0] and not verdicts[(name,'before')][0]}
assert gains=={'has_pid_permissions'}
assert all(not own and not full for (name,arm),(own,full) in verdicts.items() if arm=='before')
assert sum(full for (name,arm),(own,full) in verdicts.items() if arm=='after')==1
for item in objects[::2]:
    d=B/str(item['id']);assert (d/'before.fields').read_bytes()==(d/'after.fields').read_bytes()
changed=[objects[i]['function'] for i in range(0,40,2) if objects[i]['sha256']!=objects[i+1]['sha256']]
assert changed==['has_pid_permissions']
for label in ['before','original-0','original-7','fixture-0','fixture-7']:
    prefix='controls-'+label;receipt=json.load(gzip.open(R/(prefix+'.json.gz'),'rt'));log=gzip.open(R/(prefix+'.verifier.gz'),'rt').read()
    assert receipt['rc']!=0 and 'Caller passes invalid args' in log and not receipt['verifier_log_full']
    rows.append(dict(kind='load_only_control',function='has_pid_permissions' if label.startswith('original') else 'guarded_owner',arm=label,rc=receipt['rc'],own_body_admitted=False,full_load=False,detail='load only; caller rejected',receipt=prefix+'.json.gz'))
paired=[]
for arm in ['native','after']:
    text=gzip.open(R/('fixture-'+arm+'-records.gz'),'rt').read();assert 'COMPLETED,2048' in text
    assert gzip.open(R/('fixture-'+arm+'-rc.gz'),'rt').read().strip()=='0'
    records=[line.strip() for line in text.splitlines() if line.startswith('RESULT,')];assert len(records)==2048;paired.append(records)
assert paired[0]==paired[1]
log=gzip.open(R/'fixture-after-verifier.gz','rt').read();assert "Func#2 ('guarded_owner') is safe for any args that match" in log and 'processed 43 insns' in log
assert (B/'fixture-after.o').read_bytes()==gzip.decompress((R/'measured-fixture-after.o.gz').read_bytes())
for line in paired[1]:rows.append(dict(kind='differential',function='guarded_owner',arm='compiled/native',rc=0,own_body_admitted=True,full_load=True,detail=line,receipt='fixture-after-records.gz'))
facts=json.loads(gzip.open(R/'source-contracts.gz','rt').read().splitlines()[1]);assert facts['inferred']==1224 and all(row['mapped'] for row in facts['selected'])
for fact in facts['selected']:rows.append(dict(kind='source_fact',function=fact['function'],arm='original complete image',detail='non-null argument '+str(fact['argument'])+'; no pointee/lifetime fact',receipt='source-contracts.gz'))
with (HERE/'data.csv').open('w',newline='') as stream:
    writer=csv.DictWriter(stream,['kind','function','arm','rc','own_body_admitted','full_load','detail','receipt'],lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert (HERE/'data.csv').stat().st_size<=1000000
identity={};image=ROOT/'.build/p-native-unused-bulk-20261014/image';p=ROOT/'.build/wk-busybox-open-scope-20261014T144219Z'
for name,path in [('image',image/'arch/x86/boot/bzImage'),('btf',image/'vmlinux'),('native_image',ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage'),('canonical_ir',Path('/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc')),('before_plugin',B/'before.so'),('final_plugin',B/'types.so'),('loader',p/'loader'),('driver',ROOT/'.build/v-typed-entry-group-20261014/driver')]:
    identity[name]=dict(path=str(path),sha256=hashlib.file_digest(path.open('rb'),'sha256').hexdigest())
(R/'identity.json.gz').write_bytes(gzip.compress(json.dumps(identity).encode()))
with tarfile.open(R/'derived-products.tar.gz','w:gz') as archive:
    for folder in B.iterdir():
        if folder.is_dir() and (folder/'after.o').is_file():
            for path in sorted(folder.iterdir()):
                if path.is_file():archive.add(path,arcname=str(path.relative_to(B)))
    for path in B.iterdir():
        if path.is_file() and path.suffix in ['.bc','.o','.so','.fields','.sites','.scalar','.cpp']:archive.add(path,arcname=path.name)
with tarfile.open(R/'compiler-controls.tar.gz','w:gz') as archive:
    for name in ['source','controls','controls-final','field-controls','pointer-controls']:archive.add(B/name,arcname=name)
    for path in [ROOT/'tools/componentizer/idioms'/name for name in ['test_image_nonnull_arguments.cpp','test_closed_image_nonnull.cpp','test_image_nonnull_contracts.cpp']]:archive.add(path,arcname='host-tests/'+path.name)
print(json.dumps(dict(group=20,own_body_gains=1,full_load_gains=1,losses=0,unchanged_objects=19,host_controls=309,invalid_callers=4,differential=2048)))
