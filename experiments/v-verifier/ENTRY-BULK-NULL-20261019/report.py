from pathlib import Path
import csv,gzip,json,hashlib,subprocess,re,shlex,shutil
R=Path('/workspaces/repository');B=R/'.build/v-entry-bulk-null-20261019';RAW=R/'results/v-entry-bulk-null-20261019';D=R/'experiments/v-verifier/ENTRY-BULK-NULL-20261019';D.mkdir(exist_ok=True)
read=lambda p:json.loads(gzip.decompress(p.read_bytes()))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,rows):
 rows=list(rows);p=D/name;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('w')as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert p.stat().st_size<=1000000
arms={s:{r['function']:r for r in read(RAW/s/'verified.json.gz')}for s in ['pipeline','after']}
prepared={s:{r['function']:r for r in read(RAW/s/'prepared.json.gz')}for s in arms}
scope=json.load(open(B/'scope.json'));rows=[];adv=[];changes=0;gains=[]
for item in scope:
 n=item['function'];a,b=(arms[s][n]for s in arms);av,bv=(x.get('verdict',{})for x in [a,b]);old,new=(v.get('admitted',False)for v in [av,bv]);assert not(old and not new);assert a.get('source_sha256')==b.get('source_sha256');assert a['ready']==b['ready']
 message=lambda v:v.get('verifier_message','') or v.get('verifier_class','') or v.get('verification','')
 advanced='invalid mem access' in av.get('verifier_message','') and 'null' in av.get('verifier_message','') and 'invalid mem access' not in bv.get('verifier_message','')
 if advanced:adv.append(n)
 if new and not old:gains.append(n)
 changed=a.get('elf_sha256')!=b.get('elf_sha256');changes+=changed
 rows.append(dict(function=n,group=item['scope'],WK_cause=item['reason_class'],compiled=int(b['ready']),before_complete=int(old),after_complete=int(new),advanced_NULL_class=int(advanced),ELF_changed=int(changed),before_entry=prepared['pipeline'][n]['status']+':'+prepared['pipeline'][n].get('reason',''),after_entry=prepared['after'][n]['status']+':'+prepared['after'][n].get('reason',''),before_stop=message(av)or a.get('diagnostic','')[:180],after_stop=message(bv)or b.get('diagnostic','')[:180],source_sha256=b.get('source_sha256',''),before_ELF_sha256=a.get('elf_sha256',''),after_ELF_sha256=b.get('elf_sha256',''),before_authority_sha256=a.get('authority_sha256',''),after_authority_sha256=b.get('authority_sha256','')))
write('functions.csv',rows)
checks=[]
for n in arms['after']:
 if not arms['after'][n]['ready']:continue
 i=arms['after'][n]['id'];stats=[]
 for s in arms:
  text=gzip.decompress((RAW/s/f'compile/{i}/types.gz').read_bytes()).decode()
  reports=[json.loads(ln)for ln in text.splitlines()if ln.startswith('{')and '"checked_null_uses"'in ln];assert len(reports)==1
  stats.append({r['function']:r for r in reports[0]['functions']})
 for fn in sorted(set(stats[0])|set(stats[1])):
  a,b=(s.get(fn,{})for s in stats)
  checks.append(dict(original=n,function=fn,before_NULL_guards=a.get('inserted_checks',0),after_NULL_guards=b.get('inserted_checks',0),before_length_guards=a.get('memory_length_guards',0),after_length_guards=b.get('memory_length_guards',0),before_comparisons=a.get('added_ir_comparisons',0),after_comparisons=b.get('added_ir_comparisons',0),runtime_cycles='unmeasured'))
write('checks.csv',checks)
controls=read(RAW/'memory-controls-current/guards.log.gz');before=read(RAW/'memory-before.json.gz');ca={x['function']:x for x in controls['functions']};cb={x['function']:x for x in before['functions']}
write('memory-controls.csv',[dict(function=n,before_NULL_guards=cb[n]['inserted_checks'],after_NULL_guards=ca[n]['inserted_checks'],after_length_guards=ca[n]['memory_length_guards'])for n in sorted(ca)if n.startswith('bulk_')])
write('controls.csv',[dict(group='bulk intrinsic cases including undefined lengths',passed=14),dict(group='existing NULL controls',passed=26),dict(group='existing scope controls',passed=5),dict(group='existing iterator controls',passed=8),dict(group='existing undefined refusals',passed=6),dict(group='existing unobserved controls',passed=2),dict(group='repeat insertion count',passed=0)])
# Every workload window is retained, including the one that observed no new-rule target.
diffs=[]
for s in arms:
 for arm in ['native','compiled']:
  for p in sorted((RAW/s/'runtime'/arm).glob('workload-*.log.gz')):
   data=gzip.decompress(p.read_bytes());first=data.decode().splitlines()[0];assert first=='bpf-admission checks=416 accepted=224 rejected=192'
   diffs.append(dict(compiler=s,arm=arm,window=p.name,checks=416,accepted=224,rejected=192,stdout_sha256=hashlib.sha256(data).hexdigest()))
assert len(diffs)==12 and len({r['stdout_sha256']for r in diffs})==1
write('differential.csv',diffs)
# Record how much of the admitted code actually executes; new-rule names remain unwitnessed.
live={s:list(csv.DictReader(open(D/('before'if s=='pipeline'else'after')/'live/functions.csv')))for s in arms}
assert len(live['pipeline'])==2 and len(live['after'])==5
write('attribution.csv',[dict(function=r['function'],mechanism='bulk NULL guard'if r['function']in gains else'apply previously landed entry ABI proof',new_complete_admission=int(r['function']in gains),new_link_in_run=1,compiled_calls=r['execution_hits'],individual_differential='not measured')for r in live['after']])
counts=dict(distinct_V_regression_names=len({r['function']for r in read(RAW/'regression-snapshot.json.gz')}),selected=94,WK_NULL_memory_access_group=46,remaining_entry_source_layout_group=48,compiled_before=81,compiled_after=81,complete_before=21,complete_after=24,complete_new=len(gains),complete_lost=0,NULL_class_advanced=len(adv),changed_body_ELFs=changes,before_entry_ready=2,after_entry_ready=5,rule_new_links=3,prior_rule_application_new_links=2,total_new_links=5,linked_lost=0,frozen_union=3688,scoped_union_after=3693,rule_new_link_execution_hits=0,observed_bpf_mark_reg_not_init_calls=9216,entry_byte_checks_after=25,hints_inferred=0,hints_source_annotations=0,hints_proposed=0)
write('counts.csv',[dict(metric=k,value=v)for k,v in counts.items()])
reg={x['function']:x for x in read(RAW/'regression-snapshot.json.gz')};old={x['function']:x for x in csv.DictReader(open(R/'experiments/v-verifier/ENTRY-FIELD-LAYOUT-20261019/regression-readback.csv'))};assert reg.keys()<=old.keys()
write('regressions.csv',[dict(function=n,cause=reg[n]['cause'],new_since_previous=0,status=old[n]['result'])for n in sorted(reg)])
ids=[dict(role='frozen source pin',path='git',sha256=json.load(open(B/'identity.json'))['revision'])]
for p in [R/'tools/componentizer/idioms/checked_null_uses.cpp',R/'tools/componentizer/idioms/test_checked_null_memory.py',B/'null-checks.so',B/'null-checks-after.so',B/'extended-workload/bpf-admission',B/'workload.sh']:
 ids.append(dict(role='tested product or binary',path=str(p),sha256=sha(p)))
for p in [Path('/workspaces/canonical/wk-live-20261017/runtime358/image/vmlinux'),Path('/workspaces/canonical/wk-live-20261017/runtime358/image/arch/x86/boot/bzImage'),Path('/workspaces/canonical/wk-live-20261017/runtime358/selected-compiler-v2.def')]:ids.append(dict(role='borrowed canonical input',path=str(p),sha256=sha(p)))
for s in arms:
 for n in ['source-selection.json.gz','verified.json.gz','prepared.json.gz']:
  p=RAW/s/n
  if p.exists():ids.append(dict(role=s+' manifest',path=str(p),sha256=sha(p)))
write('identities.csv',ids);shutil.copyfile(B/'dependencies.csv',D/'compiler-dependencies.csv');shutil.copyfile(B/'binaries.csv',D/'kit-binaries.csv')
borrow=[]
for x in csv.DictReader(open(B/'binaries.csv')):
 if Path(x['target'])==B/'null-checks.so':continue
 p=Path(x['target']);actual=sha(p);assert actual==x['sha256'];borrow.append(dict(role=x['role'],name=x['name'],sha256=actual,unchanged=True))
write('tool-readback.csv',borrow)
write('retained-stops.csv',[dict(run='initial compiler control',result='P seed terminal descriptor differs from actual image; repeated on current WK seed',raw='memory-controls/guards.log.gz'),dict(run='file-handle workloads in both compiler arms',result='native name_to_handle_at returns ENOSYS; canonical CONFIG_FHANDLE is disabled; no execution credit',raw='after/runtime-filehandles-unavailable/native/workload-0.log.gz'),dict(run='successful public BPF workload',result='9216 compiled core calls;0 new NULL-rule entry calls; workload differential only',raw='after/runtime/compiled/call-counts.csv.gz')])
# Preserve exact execution commands and the small orchestration scripts, not another runner.
for p in D.rglob('*.csv'):p.write_bytes(p.read_bytes().replace(b'\r\n',b'\n'));assert p.stat().st_size<=1000000
print(json.dumps(counts));print('gains',gains,'advanced',adv)
