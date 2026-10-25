#!/usr/bin/env python3
"""Read the checked memory-import cut and its compiled-callee runtime evidence."""
import argparse,csv,gzip,io,json,re,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from runtime.link.named_cohort import rows,write

def read(path):return json.loads(gzip.decompress(path.read_bytes()))
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['raw','out']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 subprocess.run([sys.executable,str(ROOT/'experiments/rt-live/sqlite-named/crash_analyze.py'),
  '--raw',str(a.raw),'--out',str(a.out),'--effect-trials','--inverse-failures','--memory-unmap'],check=True)
 subprocess.run([sys.executable,str(ROOT/'experiments/rt-live/sqlite-named/cli_analyze.py'),
  '--raw',str(a.raw/'price'),'--out',str(a.out/'price')],check=True)
 imports=[]
 for phase,count in [('imports-before',7),('imports-after',9)]:
  local=rows(a.raw/phase/'refusals.csv');assert len(local)==count
  imports.extend(dict(phase=phase,**r)for r in local)
 before={r['function']for r in imports if r['phase']=='imports-before'}
 after={r['function']for r in imports if r['phase']=='imports-after'}
 assert after-before=={'__mmap_lock_do_trace_acquire_returned','__mmap_lock_do_trace_released'}
 assert all(r['status']=='missing_checked_declaration'for r in imports if r['function']in after-before)
 write(a.out/'native-imports.csv',imports)
 source=[];subprograms=[];boots=[]
 for phase in ['original','controls','growth','growth-kept','unmap-own']:
  local=read(a.raw/phase/'verified.json.gz')
  for r in local:
   v=r.get('verdict',{});source.append(dict(phase=phase,id=r['id'],function=r['function'],
    compiled=bool(r.get('ready')),compile_stage=r.get('stage',''),
    admitted=bool(v.get('admitted')),load_verification=v.get('load_verification',''),
    verifier_attempted=bool(v.get('stock_verifier_attempted')),
    load_instructions=v.get('load_instructions',0),failure_class=v.get('load_verifier_class',''),
    instruction=v.get('load_verifier_instruction',''),message=v.get('load_verifier_message',''),
    imports=';'.join(r.get('component_imports',[])),compile_diagnostic=str(r.get('diagnostic',''))))
   subprograms.extend(dict(phase=phase,root=r['function'],id=r['id'],**s)for s in v.get('subprogram_verdicts',[]))
  for path in sorted((a.raw/phase).glob('**/kvm/*.serial.gz')):
   command=json.loads(gzip.decompress(path.read_bytes()).decode().splitlines()[0]);assert command['rc']==0 and '-enable-kvm'in command['argv']
   boots.append(dict(phase=phase,arm='source',receipt=str(path.relative_to(a.raw))))
  assert read(a.raw/(phase+'-result.json.gz'))['rc']==0
 assert len(boots)==7
 helper=next(r for r in source if r['phase']=='original'and r['function']=='ksys_mmap_pgoff');assert helper['admitted']
 own=next(r for r in source if r['phase']=='unmap-own');assert own['compiled']and not own['admitted']and own['message']=='R1 must be referenced or trusted'
 controls={r['function']:r for r in source if r['phase']=='controls'}
 assert controls['file_reference_balanced']['admitted']
 assert not any(r['admitted']for n,r in controls.items()if n!='file_reference_balanced')
 assert all(r['message'].startswith('Unreleased reference')for n,r in controls.items()if n in ['file_reference_leaked','file_reference_unreleased_branch'])
 grown=[r for r in source if r['phase']=='growth-kept'and r['function']=='__x64_sys_mmap']
 assert len(grown)==2 and all(r['admitted']and r['imports']=='ksys_mmap_pgoff'for r in grown)
 write(a.out/'source-outcomes.csv',source);write(a.out/'subprograms.csv',subprograms)
 artifacts=[]
 for r in read(a.raw/'body-artifacts.json.gz'):
  assert r['nm_rc']==0
  defined={v.split()[-1]for v in r['nm'].splitlines()if len(v.split())>=3 and v.split()[-2]!='U'}
  undefined={v.split()[-1]for v in r['nm'].splitlines()if v.split()and v.split()[-2:-1]==['U']}
  kept=r['phase']=='growth-kept'
  assert ('ksys_mmap_pgoff'in defined)==kept
  assert ('__ebpfos_native_packet_ksys_mmap_pgoff'in undefined)==(not kept)
  if kept:assert {'fget','fput','__ebpfos_native_packet_vm_mmap_pgoff'}<=undefined
  artifacts.append(dict(phase=r['phase'],variant=r['variant'],kind=r['kind'],sha256=r['sha256'],
   compiled_helper='ksys_mmap_pgoff'in defined,native_helper='__ebpfos_native_packet_ksys_mmap_pgoff'in undefined,
   undefined=';'.join(sorted(undefined)),instructions=len(re.findall(r'^\s*[0-9a-f]+:\s',r.get('disassembly',''),re.M))))
 assert len(artifacts)==8;write(a.out/'body-artifacts.csv',artifacts)
 entries=[]
 for r in read(a.raw/'growth-kept/prepared.json.gz'):
  entries.append(dict(function=r['function'],status=r['status'],reason=r.get('reason','')))
 assert next(r for r in entries if r['function']=='ksys_mmap_pgoff')['reason']=='emit: native_register_limit'
 write(a.out/'entry-outcomes.csv',entries)
 interfaces=read(a.raw/'image-build/native-abi-interfaces.json.gz')
 # The existing ABI exporter records the original interface and packet result.
 interface_rows=[]
 for r in interfaces:
  for kind,entries in [('original',r['result']['entries']),('scalar packet',r['result'].get('scalar_packets',{}).get('entries',[]))]:
   for entry in entries:interface_rows.append(dict(member=r['member'],kind=kind,**entry))
 assert sum(r['kind']=='original'and r['status']=='retained'for r in interface_rows)==11
 assert sum(r['kind']=='scalar packet'and r['status']=='exported'for r in interface_rows)==3
 write(a.out/'native-interfaces.csv',interface_rows)
 for phase in ['discarded-body-final','final']:
  for arm in ['native','compiled']:
   command=read(a.raw/phase/(arm+'-command.json.gz'));assert '-enable-kvm'in command['argv']
   boots.append(dict(phase=phase,arm=arm,receipt=str(Path(phase)/(arm+'-command.json.gz'))))
 for phase in ['observed','priced-1','priced-2']:
  for arm in ['native','compiled']:
   path=Path('price')/phase/(arm+'-command.json.gz');command=read(a.raw/path);assert '-enable-kvm'in command['argv']
   boots.append(dict(phase='price/'+phase,arm=arm,receipt=str(path)))
 assert len(boots)==17;write(a.out/'boots.csv',boots)
 tests=read(a.raw/'host-tests-final.json.gz');assert all(r['rc']==0 for r in tests)
 write(a.out/'host-controls.csv',[dict(command=' '.join(r['argv']),cases=int(re.search(r'Ran (\d+) tests',r['stderr'])[1]),passed=r['rc']==0)for r in tests])
 baseline=read(a.raw/'committed-headline.json.gz');known={r['function']for r in csv.DictReader(io.StringIO(baseline['ledger']))}
 names={r['function']for r in rows(a.out/'live/functions.csv')};assert len(names)==2 and names<=known
 write(a.out/'headline.csv',[dict(baseline=baseline['commit'],frozen_union=len(known),after_own_delta=len(known),new_names=0,
  actual_exports=2,versions=2,additional_compiled_callee_bodies=1,callee='ksys_mmap_pgoff',
  callee_at_own_entry=False,callee_entry_refusal='native_register_limit',per_call_cost='unmeasured',full_PoCs_5_6='unaccepted')])
 write(a.out/'scope.csv',[dict(KVM_boots=len(boots),source_boots=7,discarded_body_workload_boots=2,
  accepted_expanded_mutable_boots=2,expanded_policy_boots=6,original_helper_admissions=1,
  compiled_callee_bodies_in_each_mmap_version=1,new_entry_names=0,per_call_cost='unmeasured')])
 for q in a.out.rglob('*.csv'):assert q.stat().st_size<=1000000,str(q)
 print(json.dumps(dict(KVM_boots=len(boots),actual_exports=2,new_names=0,additional_compiled_callee=1)))
if __name__=='__main__':main()
