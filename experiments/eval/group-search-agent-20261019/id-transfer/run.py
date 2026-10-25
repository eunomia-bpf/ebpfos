"""Use the common runtime for one counted preflight and fixed CLI prices."""
from pathlib import Path
import gzip,json,sys,time
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measure.measure import run_plan
from runtime.measure.measurement import rows,table
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'));from publication import submit
STATE=ROOT/'.build/wk-whole-kernel/accounting-gnu-id-current.json'
EXPECTED=(' '.join(map(str,range(4097)))+'\n').encode()


def check_outputs(parent,arm):
    boot=parent/'kvm'/arm
    for job in rows(boot/'measurement-jobs.csv.gz'):
        if job['workload']!='gnu-id':continue
        for suffix in ['.log.gz','-peer.log.gz']:
            value=gzip.decompress((boot/('job-'+job['job']+suffix)).read_bytes())
            assert value==EXPECTED,(arm,job['job'],suffix,len(value),value[:300])


def main():
    state=json.loads(STATE.read_text());assert state.get('rc')==0
    work,raw=Path(state['build']),Path(state['raw']);session=json.loads((HERE/'session.json').read_text());plan=json.loads((HERE/'plan.json').read_text())
    if not(raw/'preflight').exists():
        pilot=json.loads(json.dumps(plan));pilot.update(rounds=1,samples=1);pilot['evolution']['future_jobs']=8
        pp=work/'preflight-plan.json';pp.write_text(json.dumps(pilot));preflight=json.loads(json.dumps(session));preflight['files']['plan.json']=str(pp)
        state.update(phase='actual GNUid counted KVM preflight running',active='counted');STATE.write_text(json.dumps(state))
        begin=time.monotonic_ns();run_plan(preflight,ROOT,work/'preflight-runs',raw/'preflight','counted');check_outputs(raw/'preflight','counted')
        measured=int(rows(raw/'preflight/kvm/counted/measurement-summary.csv.gz')[0]['round_ns']);known=state['preparation_ns']+measured
        (work/'known-cost.ns').write_text(str(known))
        table(HERE,'charged-preparation',[dict(earlier_exploration_and_current_preparation_ns=state['preparation_ns'],counted_guest_round_ns=measured,
            charged_known_ns=known,counted_full_host_wall_ns=time.monotonic_ns()-begin,clock='CLOCK_MONOTONIC; inherited exploration charge explicitly scoped',
            scope='current successful guest work charged; boot/transport and historical construction excluded/unamortized')])
        state.update(phase='counted full-vector/real-entry preflight passed',actual_KVM_boots=1);STATE.write_text(json.dumps(state))
    else:assert gzip.decompress((raw/'preflight/kvm/counted/controller.rc.gz').read_bytes()).strip()==b'0'
    sys.path.insert(0,str(HERE));from report import readback
    readback(raw,HERE)
    if sys.argv[1:]==['--preflight']:return
    for arm in ['native-before','priced','native-after','priced-2','priced-3']:
        boot=raw/'main/kvm'/arm
        if boot.exists():assert gzip.decompress((boot/'controller.rc.gz').read_bytes()).strip()==b'0'
        else:
            state.update(phase='actual GNUid KVM running: '+arm,active=arm);STATE.write_text(json.dumps(state))
            run_plan(session,ROOT,work/'main-runs',raw/'main',arm)
        check_outputs(raw/'main',arm)
        state['actual_KVM_boots']=1+sum((raw/'main/kvm'/n/'controller.rc.gz').exists()for n in ['native-before','priced','native-after','priced-2','priced-3'])
        STATE.write_text(json.dumps(state));readback(raw,HERE)
    state.update(phase='complete: three GNUid prices and two shams; keep/rollback as measured',rc=0);STATE.write_text(json.dumps(state))


if __name__=='__main__':
    try:main()
    except Exception as error:
        state=json.loads(STATE.read_text());raw=Path(state['raw']);state.update(phase='actual GNUid attempt stopped; retained',error=repr(error),rc=1)
        state['actual_KVM_boots']=sum((raw/'preflight/kvm/counted').exists()for _ in [0])+sum((raw/'main/kvm'/n).exists()for n in ['native-before','priced','native-after','priced-2','priced-3'])
        STATE.write_text(json.dumps(state));(raw/'failure.json.gz').write_bytes(gzip.compress(json.dumps(state).encode(),mtime=0))
        with(HERE/'analysis.md').open('a')as f:f.write('\nActual stop: `'+repr(error).replace('`','')+'`. No failed/unexecuted suffix result or keep credited.\n')
        table(HERE,'progress',[dict(stage=state['phase'],actual_KVM_boots=state['actual_KVM_boots'],error=repr(error),new_linked_names=0)])
        submit(ROOT,[p for p in HERE.rglob('*')if p.is_file()and p.suffix in {'.py','.c','.md','.csv','.json'}],note='WK retains actual GNUid transfer stop; failed/unexecuted suffix not credited.')
        raise
