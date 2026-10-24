#!/usr/bin/env python3
"""Read the raw compiler result and retained source independently."""
import argparse,csv,gzip,io,json,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def audit(run,report=None):
 run=Path(run).absolute();state=record(run/'state.json.gz');plan=record(run/'plan.json.gz');rows=list(csv.DictReader(io.StringIO(Path(report).read_text()if report else gzip.decompress((run/'report.csv.gz').read_bytes()).decode())))
 guest=run/'paired/copy-1';admission=list(csv.DictReader(io.StringIO(gzip.decompress((guest/'admission.csv.gz').read_bytes()).decode())));log=gzip.decompress((guest/'older-verifier.log.gz').read_bytes()).decode();assert log.splitlines()[0]=='arg#0 fixed memory cannot erase typed write authority';assert 'processed 2720 insns (limit 1000000)'in log
 counts={x['metric']:x['value']for x in rows if x['kind']=='count'};expected=dict(KVM_attempts=1,compiled=1,admitted_loads=0,refused_loads=3,entry_slots=143,verifier_processed_instructions=2720,baseline_controlled_names=29,denominator=279,owned_bytes=32,input_classes=8,new_controlled_names=0,new_agent_decisions=0,new_savings_credit_ns=0,actual_runner_returncode=record(run/'supervisor-exit.json.gz')['returncode']);assert counts=={k:str(v)for k,v in expected.items()}
 assert [{k:x[k]for k in admission[0]}for x in rows if x['kind']=='admission']==admission;assert all(x['status']=='load_failure'and x['result']=='-22'and x['translated_slots']==x['jit_bytes']=='0'for x in admission)
 refusal=[x for x in rows if x['kind']=='verifier'];assert len(refusal)==1 and refusal[0]['reason']==log.splitlines()[0]and refusal[0]['instruction']=='unreported'and refusal[0]['owner']=='V/SC'
 for i,(path,receipt)in enumerate(zip(plan['prior_setup_runs'],(record(run/'prior-setup-exits.json.gz')if(run/'prior-setup-exits.json.gz').exists()else[]))):
  x=[x for x in rows if x['kind']=='retained_setup'][i];assert x['source']=='results/'+Path(path).name+'/'and int(x['value'])==receipt['elapsed_ns']and int(x['runner_pid'])==receipt['runner_pid']and int(x['returncode'])==receipt['returncode']
 raw=record(run/'compiler-results.json.gz');reported=[{k:x[k]for k in ['function','status','reason']}for x in rows if x['kind']=='compiler'];assert reported==[{k:x[k]for k in ['function','status','reason']}for x in raw] and len(raw)==1 and raw[0]['function']=='pcpu_block_update'
 if plan['prior_setup_runs']:
  fallback=record(Path(plan['prior_setup_runs'][0])/'pre-output-ENOSPC-supervisor-exit.json.gz');last=[x for x in rows if x['kind']=='retained_setup'][-1];assert last['metric']=='pre_output_ENOSPC_wait_ns'and int(last['value'])==fallback['elapsed_ns']
 selected=record(run/'selected-row.json.gz')
 with tarfile.open(Path(plan['selected_run'])/'work.tar.gz','r:gz')as archive:assert archive.extractfile('work/selected/'+selected['id']+'.bc').read()==gzip.decompress((run/'canonical-selected.bc.gz').read_bytes())
 assert selected['function']=='pcpu_block_update'and selected['callees']==''and selected['indirect']=='0'and selected['assembly']=='2'
 assert plan['owned_bytes']==32 and plan['input_classes']==8 and len(plan['record'])==8 and all(0<=a<b<=1024 for a,b in zip(plan['starts'],plan['ends']))
 equal=0
 for relative in['work.tar.gz','untimed/work.tar.gz','paired/work.tar.gz']:
  with tarfile.open(run/relative,'r|gz')as archive:
   for m in archive:
    if m.isfile():p=(run if relative=='work.tar.gz'else run/relative.split('/')[0])/m.name;assert p.read_bytes()==archive.extractfile(m).read(),m.name;equal+=1
 assert state['compiled']and not state['paired_complete']and record(run/'paired/state.json.gz')['KVM_boots']==1
 assert gzip.decompress((guest/'control.rc.gz').read_bytes()).strip()==b'3'
 proof=dict(readback_complete=True,actual_runner_returncode=record(run/'supervisor-exit.json.gz')['returncode'],admitted_loads=0,refused_loads=3,entry_slots=143,verifier_processed_instructions=2720,closed_archives=3,actual_KVM_attempts=state['KVM_attempts'],compiled=state['compiled'],canonical_body_byte_equal=True,original_assembly_sites=2,owned_bytes=32,input_classes=8,compiler_rows_equal=1,closed_archive_files_equal=equal,new_controlled_names=0,new_agent_decisions=0,new_savings_credit_ns=0)
 (run/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()));print(json.dumps(proof));return proof
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);p.add_argument('--report',type=Path);a=p.parse_args();audit(a.run,a.report)
