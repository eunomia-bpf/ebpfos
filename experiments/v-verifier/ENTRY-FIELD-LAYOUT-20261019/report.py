from pathlib import Path
import csv,gzip,json,hashlib,subprocess,re,shlex,shutil
R=Path('/workspaces/repository');B=R/'.build/v-entry-layout-proof-20261019';RAW=R/'results/v-entry-layout-proof-20261019';D=R/'experiments/v-verifier/ENTRY-FIELD-LAYOUT-20261019'
def read(p):return json.loads(gzip.decompress(p.read_bytes()))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,rows):
 rows=list(rows);p=D/name;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('w')as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert p.stat().st_size<=1000000
before={x['function']:x for x in read(RAW/'pipeline/verified.json.gz')};after={x['function']:x for x in read(RAW/'after/verified.json.gz')};pb={x['function']:x for x in read(RAW/'pipeline/prepared.json.gz')};pa={x['function']:x for x in read(RAW/'after/prepared.json.gz')};scope=json.load(open(B/'scope.json'));rows=[]
for x in scope:
 n=x['function'];a=before[n];b=after[n];ready=a['ready'];assert ready==b['ready'];assert a.get('source_sha256')==b.get('source_sha256');assert a.get('elf_sha256')==b.get('elf_sha256');assert a.get('authority_sha256')==b.get('authority_sha256')
 rows.append(dict(function=n,WK_reason=x['reason_class'],compiled=int(ready),before_admitted=int(a.get('verdict',{}).get('admitted',False)),after_admitted=int(b.get('verdict',{}).get('admitted',False)),before_entry=pb[n]['status']+':'+pb[n].get('reason',''),after_entry=pa[n]['status']+':'+pa[n].get('reason',''),source_sha256=b.get('source_sha256',''),elf_sha256=b.get('elf_sha256',''),authority_sha256=b.get('authority_sha256',''),first_stop=b.get('verdict',{}).get('verifier_message','')or b.get('diagnostic','')[:350]))
write('functions.csv',rows)
write('counts.csv',[dict(metric=k,value=v)for k,v in [('group',25),('compiled_before',18),('compiled_after',18),('identical_body_ELFs',18),('identical_writer_authorities',18),('complete_before',4),('complete_after',4),('body_admitted_new',0),('body_admitted_lost',0),('entry_advanced',2),('entry_linked_before',0),('entry_linked_after',2),('linked_new',2),('linked_lost',0),('frozen_union_before',3686),('scoped_union_after',3688),('actual_compiled_calls',448),('compiled_mark_unknown_calls',64),('compiled_mark_invalid_calls',384),('BPF_load_checks_per_window',416),('BPF_accepts_per_window',224),('BPF_refusals_per_window',192),('compiled_workload_windows',5),('native_workload_windows',1),('procfs_observations',192),('entry_byte_checks',10),('new_inference_hints',0),('new_annotation_hints',0),('new_proposed_hints',0)]])
write('regression-readback.csv',[dict(function=n,cause=next(x['cause']for x in csv.DictReader(open(R/'experiments/wk-whole-kernel/open-image/wk-open-image-20261019T033119Z/delta/regressions.csv'))if x['owner']=='V'and x['function']==n),new_since_prior=int(n=='device_pm_move_to_tail'),result='unmodified C clears NULL diagnostic; missing __srcu_read_lock export; not admitted'if n=='device_pm_move_to_tail'else'prior pushed scoped recovery; no new claim',input_sha256='c1e42e8189d2df78a3c21e85f48dabf94baadf1580c21ef8568cc2b4f8d88a57'if n=='device_pm_move_to_tail'else'')for n in sorted({x['function']for x in csv.DictReader(open(R/'experiments/wk-whole-kernel/open-image/wk-open-image-20261019T033119Z/delta/regressions.csv'))if x['owner']=='V'})])
r=[]
for arm in ['native','compiled']:
 for p in sorted((RAW/'after/runtime'/arm).glob('workload-*.log.gz')):
  data=gzip.decompress(p.read_bytes());first=data.decode().splitlines()[0];m=re.fullmatch(r'bpf-admission checks=(\d+) accepted=(\d+) rejected=(\d+)',first);assert m and tuple(map(int,m.groups()))==(416,224,192)
  r.append(dict(arm=arm,window=p.name.split('.')[0],load_checks=m[1],accepted=m[2],rejected=m[3],stdout_sha256=hashlib.sha256(data).hexdigest()))
assert len({x['stdout_sha256']for x in r})==1
write('differential.csv',r)
callers=read(RAW/'native-callers.json.gz')['callers'];write('native-callers.csv',callers)
cost=[]
for i,n in [(6,'__mark_reg_unknown'),(7,'mark_reg_invalid')]:
 p=B/f'after/entry/{i}/component/component-final.bc';ir=subprocess.check_output(['llvm-dis-18',str(p),'-o','-'],text=True)
 blocks=re.findall(r'^define [^\n]*@([^ (]+)\([^\n]*\{\n(.*?)^}',ir,re.M|re.S)
 roots=[(fn,body)for fn,body in blocks if fn==n or fn.startswith('__ebpfos_read_')];guards=sum(len(re.findall(r'icmp eq (?:ptr [^,\n]+, null|i64 %native0, 0)',body))for _,body in roots)
 syms=subprocess.check_output(['llvm-readelf-18','--symbols','--wide',str(p.parent/'component.o')],text=True)
 root_size=int(re.search(r'\s(\d+) FUNC\s+GLOBAL DEFAULT\s+\d+ '+n+r'\n',syms)[1]);reader_size=int(re.search(r'\s(\d+) FUNC\s+WEAK\s+DEFAULT\s+\d+ __ebpfos_read_8_a1\n',syms)[1])
 assert re.search(r'@'+n+r'\(i64 "ebpfos.address.word"',ir)
 cost.append(dict(function=n,root_BPF_slots=root_size//8,shared_reader_slots=reader_size//8,restored_closure_NULL_checks=guards,checks_added_by_field_audit=0,packet_eliminated=int(json.load(open(p.parent/'register-report-0.json'))[0]['packet_eliminated']),pointer_capability_added=0,cycles='not measured'))
write('cost.csv',cost)
controls=read(RAW/'complete-use-controls/summary.json.gz');write('field-controls.csv',controls)
register=read(RAW/'register-final-count-controls/summary.json.gz');write('register-controls.csv',register['controls']);write('control-counts.csv',[dict(control='field audit/early argument typing',count=len(controls),state_pairs=0),dict(control='packet ABI',count=len(register['controls']),state_pairs=register['host_state_pairs']),dict(control='checked native forwarding',count=len(read(RAW/'forwarding-final-control-v2/summary.json.gz')),state_pairs=0),dict(control='pointer transport',count=17,state_pairs=0)])
write('retained-stops.csv',[dict(phase='typed-only trial',result='no new core interface; native env has two incompatible named records',raw='after-typed-only/compiled.json.gz'),dict(phase='namespace build',result='nested component_link namespace shadowed global helpers; shared proof moved to idioms/native_set',raw='types-fields-build.json.gz'),dict(phase='early contract test',result='volatile read has no LLVM readonly attribute; correct expected unchanged contract',raw='final-controls/volatile-read-object-contract.json.gz'),dict(phase='forwarding control setup',result='selected baseline already contained forwarding rule; rerun uses pre-rule audit',raw='forwarding-final-controls/direct-before.json.gz'),dict(phase='arithmetic-only KVM',result='2 links; zero target calls; no target differential credit',raw='after/runtime-arithmetic-only/compiled/call-counts.csv.gz'),dict(phase='new regression frozen input',result='CPU descriptor needs symbolic source emission; fresh C advances to missing __srcu_read_lock export',raw='regression/verified.json.gz')])
shutil.copyfile(B/'dependencies.csv',D/'baseline-compiler-dependencies.csv')
flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags'],text=True));deps=[]
for role,source in [('types-fields-v4.so','btf_type_pass.cpp'),('entry-abi-fields-v4','component_link/entry_abi.cpp'),('register-entry-fields-v4','component_link/register_entry.cpp')]:
 a=['clang++-18','-MM','-I',str(R/'kernel/tools/lib'),*flags,'-std=c++17',str(B/'framework/tools/componentizer'/source)];s=subprocess.check_output(a,text=True).replace('\\\n',' ')
 for q in shlex.split(s.split(':',1)[1]):
  p=Path(q);deps.append(dict(role=role,path=str(p.relative_to(R))if p.is_relative_to(R)else str(p),sha256=sha(p)))
write('candidate-compiler-dependencies.csv',deps)
ids=[dict(role='frozen framework source pin',path='git',sha256=json.load(open(B/'identity.json'))['revision'])]
owned=['tools/componentizer/btf_type_pass.cpp','tools/componentizer/component_link/entry_abi.cpp','tools/componentizer/component_link/native_pointer_transport.h','tools/componentizer/component_link/register_entry.cpp','tools/componentizer/component_link/test_register_entry.py','tools/componentizer/component_link/test_native_used_fields.py','tools/componentizer/idioms/native_used_fields.h','tools/componentizer/native_set/pointer_argument_layout.h','experiments/rt-live/workloads/bpf-admission.c']
for n in owned:ids.append(dict(role='owned product/test source',path=n,sha256=sha(R/n)))
for p in [B/'entry-abi',B/'types.so',B/'register-entry-tested',B/'entry-abi-fields-v4',B/'types-fields-v4.so',B/'register-entry-fields-v4',B/'extended-workload/bpf-admission']:
 ids.append(dict(role='tested binary',path=str(p.relative_to(R)),sha256=sha(p)))
for n in ['vmlinux','arch/x86/boot/bzImage']:
 p=Path('/workspaces/canonical/wk-live-20261017/runtime358/image')/n;ids.append(dict(role='borrowed canonical image',path=str(p),sha256=sha(p)))
p=Path('/workspaces/canonical/wk-live-20261017/runtime358/selected-compiler-v2.def');ids.append(dict(role='borrowed native catalogue',path=str(p),sha256=sha(p)))
for arm in ['pipeline','after']:
 p=RAW/arm/'verified.json.gz';ids.append(dict(role='scoped KVM verdict manifest',path=str(p.relative_to(R)),sha256=sha(p)))
write('identities.csv',ids)
# Standard reports are normalized before publication; no raw output is removed.
for p in D.rglob('*.csv'):
 data=p.read_bytes();p.write_bytes(data.replace(b'\r\n',b'\n'));assert p.stat().st_size<=1000000
print('report data',len(rows),'functions',cost,register['host_state_pairs'])
