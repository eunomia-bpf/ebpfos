#!/usr/bin/env python3
"""Read the complete policy component and its real source-upgrade refusals."""
import argparse,csv,gzip,io,json,re,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from runtime.link.named_cohort import rows,write

def read(path):return json.loads(gzip.decompress(path.read_bytes()))
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['raw','out']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 subprocess.run([sys.executable,str(ROOT/'experiments/rt-live/sqlite-named/cli_analyze.py'),
  '--raw',str(a.raw),'--out',str(a.out)],check=True)
 source=[];boots=[]
 for phase in ['own','closure','stale','matching']:
  verified={r['function']:r for r in read(a.raw/phase/'verified.json.gz')}
  prepared={r['function']:r for r in read(a.raw/phase/'prepared.json.gz')}
  for r in read(a.raw/phase/'compiled.json.gz'):
   name=r['function'];v=verified[name].get('verdict',{});reason=prepared[name].get('reason','')
   if 'live allocation is not bound to kernel storage'in reason:reason='current_task: live allocation is not bound to kernel storage'
   source.append(dict(phase=phase,function=name,compiled=bool(r['ready']),compile_stage=r['stage'],
    stock_verifier_attempted=bool(v.get('stock_verifier_attempted')),admitted=bool(v.get('admitted')),
    load_stage=v.get('stage','not loaded'),reason=reason,entry_status=prepared[name]['status']))
  paths=sorted((a.raw/phase/'verify/kvm').glob('*.serial.gz'))
  assert len(paths)==(1 if phase in ['stale','matching']else 0)
  for path in paths:
   c=json.loads(gzip.decompress(path.read_bytes()).decode().splitlines()[0]);assert c['rc']==0 and '-enable-kvm'in c['argv']
   boots.append(dict(phase=phase,arm='source intake',receipt=str(path.relative_to(a.raw))))
 for phase in ['stale','matching']:
  group=[r for r in source if r['phase']==phase];assert len(group)==2
  assert sum(r['compiled']for r in group)==(1 if phase=='stale'else 2)
 assert all(not r['admitted']and not r['stock_verifier_attempted']for r in source)
 write(a.out/'source-outcomes.csv',source)
 comparisons=read(a.raw/'source-comparison.json.gz');assert [r['equal']for r in comparisons]==[True,True,False]
 write(a.out/'source-comparison.csv',comparisons)
 bindings=[]
 for phase in ['stale','matching']:
  text=(a.raw/(phase+'-types.txt')).read_text();shape=re.search(r'record-members=(\d+) native-members=(\d+)',text);assert shape
  bindings.append(dict(phase=phase,source_members=int(shape[1]),image_members=int(shape[2]),
   layout_equal='debug-layout=1'in text,producer_bound='bound-producer=1'in text,
   native_only_members=';'.join(re.findall(r'native-only-member=(\w+)',text))))
 assert bindings[0]['source_members']==176 and bindings[1]['source_members']==bindings[1]['image_members']==178
 assert not bindings[0]['producer_bound']and bindings[1]['producer_bound']
 write(a.out/'header-bindings.csv',bindings)
 imports=rows(a.raw/'imports/refusals.csv');assert len(imports)==7
 assert {status:sum(r['status']==status for r in imports)for status in {r['status']for r in imports}}=={'selected':3,'missing_checked_declaration':2,'checked_provider_not_in_current_image':2}
 write(a.out/'native-imports.csv',imports)
 replies=[json.loads(line)for line in gzip.decompress((a.raw/'observed/compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()]
 assert [r['errno']for r in replies]==[0,0,-125,0,0,0,0]
 before,refused,status=replies[1:4]
 for key in ['active','bindings','history_depth','selection_known','recovery_pending']:
  assert before[key]==refused[key]==status[key]
 assert before['history_depth']==2 and len(before['active'])==2
 offers=refused['functions'];assert len(offers)==4 and all(not r['applied']for r in offers)
 for r in offers:
  assert r['reason']==('not_verified_current_image'if r['function']in ['__vm_munmap','ksys_mmap_pgoff']else'component_incomplete')
 assert replies[-1]['active']==[]and replies[-1]['history_depth']==0
 write(a.out/'upgrade-refusals.csv',offers)
 write(a.out/'upgrade-state.csv',[dict(phase=name,errno=r['errno'],history_depth=r.get('history_depth',''),
  active=json.dumps(r.get('active',[])),bindings=json.dumps(r.get('bindings',[])))for name,r in zip(['original','eager','refused expansion','status','workload','rollback original','rollback native'],replies)])
 host=read(a.raw/'host-controls.json.gz');assert host['rc']==host['build_rc']==0
 controls=list(csv.DictReader(io.StringIO(host['stdout'])));assert len(controls)==9 and all(r['passed']=='1'for r in controls)
 write(a.out/'host-controls.csv',controls)
 for run in ['observed','priced-1','priced-2']:
  assert read(a.raw/(run+'-result.json.gz'))['rc']==0
  for arm in ['native','compiled']:
   c=read(a.raw/run/(arm+'-command.json.gz'));assert '-enable-kvm'in c['argv']
   boots.append(dict(phase=run,arm=arm,receipt=str((Path(run)/(arm+'-command.json.gz')))))
 assert len(boots)==8;write(a.out/'boots.csv',boots)
 functions=rows(a.out/'live/functions.csv');names={r['function']for r in functions}
 assert names=={'__x64_sys_mmap','__x64_sys_munmap'} and sum(int(r['execution_hits'])for r in functions)==1204
 baseline=read(a.raw/'headline-before.json.gz');ledger=rows_from_text(baseline['ledger']);known={r['function']for r in ledger};assert names<=known
 write(a.out/'headline.csv',[dict(baseline=baseline['commit'],frozen_linked_names=len(known),after_own_delta=len(known),
  new_names=0,actual_entry_exports=2,versions=2,source_compiled_before=1,source_compiled_after=2,source_admissions=0,
  per_call_cost='unmeasured',full_mutable_algorithms='unaccepted')])
 print(json.dumps(dict(KVM_boots=8,real_exports=2,new_names=0,source_compiled='1->2',source_admitted=0)))
def rows_from_text(text):return list(csv.DictReader(io.StringIO(text)))
if __name__=='__main__':main()
