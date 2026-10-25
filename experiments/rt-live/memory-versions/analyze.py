#!/usr/bin/env python3
"""Read version-separated source offers and actual shared-runtime refusals."""
import argparse,csv,gzip,io,json,re,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from runtime.link.named_cohort import rows,write

def read(path):return json.loads(gzip.decompress(path.read_bytes()))
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['raw','out']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 subprocess.run([sys.executable,str(ROOT/'experiments/rt-live/sqlite-named/crash_analyze.py'),'--raw',str(a.raw),'--out',str(a.out),'--effect-trials','--inverse-failures','--memory-unmap'],check=True)
 subprocess.run([sys.executable,str(ROOT/'experiments/rt-live/sqlite-named/cli_analyze.py'),'--raw',str(a.raw/'price'),'--out',str(a.out/'observed'),'--observed-only'],check=True)
 before=read(a.raw/'before-handoff.json.gz');assert before['missing_refused_version']and before['prepared_ids_missing']
 bpf=read(a.raw/'before-bpf-versions.json.gz');assert bpf['tests']==bpf['failures']==1 and not bpf['errors']and '[2, 2, 3]'in bpf['output']
 write(a.out/'before-diagnostics.csv',[dict(check='source catalogue',scope='host diagnostic only',observed='refused same-name version omitted;prepared IDs absent'),dict(check='compiled provider update',scope='host fixture only',observed='IDs1,2,3 became2,2,3')])
 compiled=read(a.raw/'source/compiled.json.gz');verified=read(a.raw/'source/verified.json.gz');prepared=read(a.raw/'source/prepared.json.gz')
 assert len(compiled)==5 and all(r['ready']for r in compiled)
 assert sum(bool(r.get('verdict',{}).get('admitted'))for r in verified)==4
 by_id={r['id']:r for r in verified};offered={r['id']:r for r in prepared}
 assert set(by_id)==set(offered)=={1,2,3,5,7}
 assert by_id[1]['component_imports']==by_id[5]['component_imports']==['ksys_mmap_pgoff']
 assert not by_id[7]['verdict']['admitted']and by_id[7]['verdict']['load_verifier_message'].startswith('Unreleased reference')
 assert offered[3]['reason']=='emit: native_register_limit'
 write(a.out/'source-instances.csv',[dict(id=r['id'],function=r['function'],version=r.get('version','shared'),
  compiled=bool(r.get('ready')),admitted=bool(r.get('verdict',{}).get('admitted')),imports=';'.join(r.get('component_imports',[])),
  entry_status=offered[r['id']]['status'],reason=offered[r['id']].get('reason',''))for r in verified])
 catalogs=[]
 for item in read(a.raw/'source/versions.json.gz'):
  catalog=read(a.raw/'source'/item['catalog']);assert {r['function']for r in catalog}=={'__x64_sys_mmap','__x64_sys_munmap'}
  mmap=next(r for r in catalog if r['function']=='__x64_sys_mmap');assert mmap['id']=={'original':1,'eager':5,'leak':7}[item['version']]
  catalogs.extend(dict(catalog_version=item['version'],id=r['id'],function=r['function'],source_version=r.get('version','shared'),status=r['status'],reason=r.get('reason',''))for r in catalog)
 assert len(catalogs)==6 and sum(r['status']=='emitted'for r in catalogs)==5
 write(a.out/'catalogues.csv',catalogs)
 artifacts=[]
 for r in read(a.raw/'body-artifacts.json.gz'):
  assert r['rc']==0
  assert re.search(r' [tT] ksys_mmap_pgoff$',r['stdout'],re.M)
  assert '__ebpfos_native_packet_ksys_mmap_pgoff'not in r['stdout']
  assert all(name in r['stdout']for name in ['fget','fput','__ebpfos_native_packet_vm_mmap_pgoff'])
  artifacts.append(dict(id=r['id'],version=r['version'],kind=r['kind'],sha256=r['sha256'],compiled_callee='ksys_mmap_pgoff'))
 assert len(artifacts)==4;write(a.out/'body-artifacts.csv',artifacts)
 replies=[json.loads(line)for line in gzip.decompress((a.raw/'final/compiled/session-0/commands.jsonl.gz').read_bytes()).splitlines()]
 assert [r['errno']for r in replies]==[0,0,0,-125,0,-125,0,0,0,0]
 before=replies[2];assert before['history_depth']==2
 for index in [3,4,5,6]:
  for key in ['active','bindings','history_depth','selection_known','recovery_pending']:assert replies[index][key]==before[key]
 for index,reason in [(3,'ambiguous_candidate'),(5,'not_verified_current_image')]:
  offers=replies[index]['functions'];assert len(offers)==2 and not any(r['applied']for r in offers)
  mmap=next(r for r in offers if r['function']=='__x64_sys_mmap');assert mmap['reason']==reason
  unmap=next(r for r in offers if r['function']=='__x64_sys_munmap');assert unmap['reason']=='component_incomplete'
 assert replies[-1]['active']==[]and replies[-1]['history_depth']==0
 write(a.out/'refused-offers.csv',[dict(command=index,**r)for index in [3,5]for r in replies[index]['functions']])
 write(a.out/'binding-history.csv',[dict(command=i,op=r['op'],errno=r['errno'],history_depth=r.get('history_depth',''),active=json.dumps(r.get('active',[])),bindings=json.dumps(r.get('bindings',[])))for i,r in enumerate(replies)])
 # Prove that plans themselves consume the index; no directory-name selector.
 for path in [a.raw/'final/plan.json.gz',a.raw/'price/observed/plan.json.gz']:
  plan=read(path);assert isinstance(plan['sessions'][0]['catalog'],dict)and plan['sessions'][0]['catalog']['version']=='original'
 boots=[]
 for path in sorted((a.raw/'source').glob('**/kvm/*.serial.gz')):
  c=json.loads(gzip.decompress(path.read_bytes()).decode().splitlines()[0]);assert '-enable-kvm'in c['argv']and c['rc']==0
  boots.append(dict(phase='source',arm='source',accepted=True,receipt=str(path.relative_to(a.raw))))
 assert len(boots)==2
 for phase in ['unannotated-final','final','price/observed']:
  for arm in ['native','compiled']:
   path=Path(phase)/(arm+'-command.json.gz');c=read(a.raw/path);assert '-enable-kvm'in c['argv']
   boots.append(dict(phase=phase,arm=arm,accepted=phase!='unannotated-final',receipt=str(path)))
 assert len(boots)==8;write(a.out/'boots.csv',boots)
 assert read(a.raw/'unannotated-run-result.json.gz')['rc']==1
 assert 'named transition failed'in(a.raw/'unannotated-run.log').read_text()
 assert read(a.raw/'run-result.json.gz')['rc']==0
 tests=[]
 for name in ['host-tests','catalog-tests']:
  r=read(a.raw/(name+'.json.gz'));assert r['rc']==0
  tests.append(dict(command=' '.join(r['argv']),cases=int(re.search(r'Ran (\d+) tests',r['stderr'])[1]),passed=True))
 assert sum(r['cases']for r in tests)==57;write(a.out/'host-controls.csv',tests)
 baseline=read(a.raw/'headline-before.json.gz');known={r['function']for r in csv.DictReader(io.StringIO(baseline['ledger']))};names={r['function']for r in rows(a.out/'live/functions.csv')};assert names<=known and len(names)==2
 write(a.out/'headline.csv',[dict(baseline=baseline['commit'],frozen_linked_names=len(known),after_own_delta=len(known),new_names=0,actual_exports=2,selected_versions=2,refused_versions=1,per_call_cost='unmeasured',policy_benefit='not remeasured',full_PoCs_5_6='unaccepted')])
 write(a.out/'scope.csv',[dict(KVM_boots=8,source_boots=2,accepted_workload_boots=4,unannotated_workload_boots=2,
  source_instances=5,admitted_instances=4,new_names=0,compiled_calls=302+1204,CLI_calls=131+1136,new_timing_study=False,
  BPF_same_name_update='host fixture only;KVM uses original-C joins')])
 for q in a.out.rglob('*.csv'):assert q.stat().st_size<=1000000
 print(json.dumps(dict(KVM_boots=8,actual_exports=2,selected_versions=2,refused_versions=1,compiled_calls=1506,new_names=0)))
if __name__=='__main__':main()
