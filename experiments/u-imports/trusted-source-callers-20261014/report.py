from pathlib import Path
import csv,gzip,json,re,subprocess,hashlib
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-trusted-source-callers-20261014';R=ROOT/'results/u-trusted-source-callers-20261014';OLD=ROOT/'.build/u-native-trust-contracts-20261014';D=Path(__file__).resolve().parent
selection={x['function']:x for x in json.load(gzip.open(ROOT/'results/u-native-trust-contracts-20261014/selection.json.gz','rt'))}
old=list(csv.DictReader(open(ROOT/'experiments/u-imports/native-trust-contracts-20261014/data.csv')))
rows=[];origins=[]
field={'flush_thread','unshare_fd','irq_exit_rcu','mlock_drain_local'};callback={'____fput','delayed_put_pid'}
for x in old:
 if x['kind']!='scoped_load' or x['arm']!='before':continue
 name=x['function'];item=selection[name];call=re.search(r'call ([^#; ]+)#\d+; R(\d) must',x['message']);assert call,x
 args=[str(B/'source-origins'),str(OLD/str(item['id'])/'refine.bc'),name,call[1],str(int(call[2])-1)]
 p=subprocess.run(args,capture_output=True);p.check_returncode();source=json.loads(p.stdout);assert source['matches'],name
 source.update(unit=str(item['id']),sha256=hashlib.sha256((OLD/str(item['id'])/'refine.bc').read_bytes()).hexdigest());origins.append(source)
 group='field_or_cpu_storage' if name in field else 'callback_container' if name in callback else 'caller_argument'
 after=next(y for y in old if y['kind']=='scoped_load' and y['arm']=='after' and y['function']==name)
 rows.append(dict(kind='group_origin',function=name,group=group,callee=call[1],argument=int(call[2])-1,compiler_contract=int('Caller passes invalid args' in after['message']),message=after['message']))
assert len(origins)==29
(R/'source-origins.json.gz').write_bytes(gzip.compress(json.dumps(origins).encode()))
def body(path):
 text=subprocess.check_output(['llvm-dis-18',str(path),'-o','-'],text=True)
 match=re.search(r'^define[^\n]*@ptrace_may_access\([^\n]*\{\n(.*?)^}',text,re.M|re.S);assert match
 text=re.sub(r'([!#])\d+',r'\1slot',match[1])
 return re.sub(r', ![\w.]+ !slot','',text)
assert body(B/'source.bc')==body(B/'task-before-assembly-requirements.bc')==body(B/'task-after-assembly-requirements.bc')
for control in ['task','null','scalar']:
 for arm in ['before','after']:
  name=control+'-'+arm;meta=json.load(gzip.open(R/('scope-'+name+'.json.gz'),'rt'));log=gzip.open(R/('scope-'+name+'.verifier.gz'),'rt').read()
  safe="'__wk_btf_7074726163655f6d61795f616363657373') is safe for any args" in log
  assert meta['stage']=='load' and not meta['verifier_log_full']
  assert (meta['rc']==0)==(control=='task' and arm=='after')
  assert safe==(control=='task' and arm=='after')
  assert (B/(control+'-before.fields')).read_bytes()==(B/(control+'-after.fields')).read_bytes()
  rows.append(dict(kind='scoped_load',function='ptrace_may_access',group=control,arm=arm,rc=meta['rc'],own_body_admitted=int(safe),full_admitted=int(meta['rc']==0),message='; '.join(log.splitlines()[-3:-1])))
native=gzip.open(R/'execution-native-execution.txt.gz','rt').read();bpf=gzip.open(R/'execution-bpf-execution.txt.gz','rt').read()
assert native==bpf and 'SOURCE_TASK_COMPLETE cases=2048' in native
records=re.findall(r'case=(\d+) allowed=(\d+)',native);assert len(records)==2048
for arm in ['native','bpf']:assert 'EXECUTION_RC=0' in gzip.open(R/('execution-'+arm+'-serial.log.gz'),'rt').read()
for number,allowed in records:rows.append(dict(kind='differential',function='ptrace_may_access',group='same_task',case=number,result=allowed))
fields=['kind','function','group','callee','argument','compiler_contract','arm','rc','own_body_admitted','full_admitted','message','case','result']
with (D/'data.csv').open('w') as out:
 writer=csv.DictWriter(out,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert (D/'data.csv').stat().st_size<1_000_000
summary=dict(group=29,caller_arguments=23,field_or_cpu_storage=4,callback_containers=2,unchanged_wk_cohort_gain=0,typed_source_diagnostic_body_gain=1,typed_source_diagnostic_full_gain=1,differential=2048,original_operands_unchanged=True,annotations_added=0)
(R/'readback.json.gz').write_bytes(gzip.compress(json.dumps(summary).encode()));print(json.dumps(summary))
