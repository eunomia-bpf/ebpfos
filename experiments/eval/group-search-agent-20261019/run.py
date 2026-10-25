"""Run the frozen GNU tar proposal through the common named runtime."""
from pathlib import Path
import gzip
import json
import sys
import time

ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from runtime.measure.measure import run_plan
from runtime.measure.measurement import rows,table
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'))
from publication import submit
STATE=ROOT/'.build/wk-whole-kernel/group-search-agent-current.json'


def check_outputs(parent,arm):
    boot=parent/'kvm'/arm;hashes={};checked=[]
    for job in rows(boot/'measurement-jobs.csv.gz'):
        payload=gzip.decompress((boot/('job-'+job['job']+'.log.gz')).read_bytes()).decode().strip().split()
        if job['workload']=='permission-cost':
            assert len(payload)==3 and payload[:2]==['COST','8192'] and int(payload[2])>0,(job,payload)
        else:
            label='hot'if job['workload']=='tar-hot'else'last'
            assert len(payload)==4 and payload[:2]==['TAR',label] and int(payload[2])>0,(job,payload)
            identity=tuple(payload[2:]);assert hashes.setdefault(label,identity)==identity,(job,payload,hashes)
        checked.append(dict(boot=arm,job=job['job'],workload=job['workload'],variant=job['variant'],output=' '.join(payload),
            scope='archive bytes/hash or8192 complete access syscalls; child checks4097 groups and nonmember denial before every job'))
    return checked


def main():
    state=json.loads(STATE.read_text());assert state.get('rc')==0
    work,raw=Path(state['build']),Path(state['raw'])
    session=json.loads((HERE/'session.json').read_text());plan=json.loads((HERE/'plan.json').read_text())
    if not(raw/'preflight').exists():
        pilot=json.loads(json.dumps(plan));pilot.update(rounds=1,samples=1);pilot['evolution']['future_jobs']=8
        pp=work/'preflight-plan.json';pp.write_text(json.dumps(pilot))
        preflight=json.loads(json.dumps(session));preflight['files']['plan.json']=str(pp)
        (raw/'predeclared-protocol.json.gz').write_bytes(gzip.compress(json.dumps(dict(primary=plan,counted_preflight=pilot,
            primary_prices=['priced','priced-2','priced-3'],native_controls=['native-before','native-after'],
            charge='current preparation (first failed wall conservatively rounded) plus full counted guest work; common controller adds qualification; host boot/transport and historic construction excluded')).encode(),mtime=0))
        state.update(phase='actual KVM counted preflight running',active='counted');STATE.write_text(json.dumps(state))
        start=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)
        run_plan(preflight,ROOT,work/'preflight-runs',raw/'preflight','counted')
        table(HERE,'preflight-functional',check_outputs(raw/'preflight','counted'))
        measured=int(rows(raw/'preflight/kvm/counted/measurement-summary.csv.gz')[0]['round_ns'])
        known=state['preparation_ns']+measured;(work/'known-cost.ns').write_text(str(known))
        table(HERE,'charged-preparation',[dict(host_preparation_charge_ns=state['preparation_ns'],
            counted_guest_round_ns=measured,charged_known_ns=known,
            counted_complete_host_wall_ns=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)-start,
            scope='first failed preparation UTC upper bound plus measured repairMONOTONIC; guest/application/API RAW; host boot/transport excluded from decision charge')])
        state.update(phase='counted admission/output preflight passed',actual_KVM_boots=1+state.get('failed_KVM_boots',0));STATE.write_text(json.dumps(state))
    else:
        assert gzip.decompress((raw/'preflight/kvm/counted/controller.rc.gz').read_bytes()).strip()==b'0','failed first attempt retained; repair explicitly before resuming'
    sys.path.insert(0,str(HERE));from report import readback
    outcome=readback(raw,HERE)
    if not outcome['eligible_for_pricing']:
        state.update(phase='complete: zero compiled application entries; no primary price or benefit credit',rc=0)
        state.pop('error',None);STATE.write_text(json.dumps(state));return
    if sys.argv[1:]==['--preflight']:return
    for arm in ['native-before','priced','native-after','priced-2','priced-3']:
        boot=raw/'main/kvm'/arm
        if boot.exists():assert gzip.decompress((boot/'controller.rc.gz').read_bytes()).strip()==b'0'
        else:
            state.update(phase='actual KVM running: '+arm,active=arm);STATE.write_text(json.dumps(state))
            run_plan(session,ROOT,work/'main-runs',raw/'main',arm)
        check_outputs(raw/'main',arm)
        state['actual_KVM_boots']=1+state.get('failed_KVM_boots',0)+sum((raw/'main/kvm'/name/'controller.rc.gz').exists()for name in ['native-before','priced','native-after','priced-2','priced-3'])
        STATE.write_text(json.dumps(state));readback(raw,HERE)
    state.update(phase='six actual KVM boots complete; awaiting pushed evidence before retirement',rc=0);STATE.write_text(json.dumps(state))


if __name__=='__main__':
    try:main()
    except Exception as error:
        state=json.loads(STATE.read_text());raw=Path(state['raw']);state.update(phase='actual attempt stopped; diagnostic retained',error=repr(error),rc=1)
        state['actual_KVM_boots']=state.get('failed_KVM_boots',0)+sum((raw/p).exists()for p in ['preflight/kvm/counted','main/kvm/native-before','main/kvm/priced','main/kvm/native-after','main/kvm/priced-2','main/kvm/priced-3'])
        STATE.write_text(json.dumps(state));(raw/'run-failure.json.gz').write_bytes(gzip.compress(json.dumps(state).encode(),mtime=0))
        with(HERE/'analysis.md').open('a')as f:f.write('\nActual KVM/reader stop: `'+repr(error).replace('`','')+'`. Failed/unexecuted suffix receives no benefit or keep credit. Raw remains in the cited directory.\n')
        table(HERE,'progress',[dict(phase=state['phase'],actual_KVM_boots=state['actual_KVM_boots'],error=repr(error),new_linked_names=0)])
        submit(ROOT,[p for p in HERE.rglob('*')if p.is_file()and p.suffix in {'.py','.c','.json','.csv','.md'}],note='WK retains actual groups_search/GNUtar KVM or reader stop; no failed or unexecuted suffix credited.')
        raise
