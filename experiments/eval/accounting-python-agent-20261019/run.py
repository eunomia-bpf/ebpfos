"""Run one short counted preflight and the frozen application decision cohort."""
from pathlib import Path
import gzip
import json
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from runtime.measure.measure import run_plan
from runtime.measure.measurement import report, rows, table
sys.path.insert(0, str(ROOT/'tools/eval/whole_image'))
from publication import submit
STATE = ROOT/'.build/wk-whole-kernel/accounting-python-current.json'


def check_outputs(raw, arm):
    boot = raw/'kvm'/arm
    for job in rows(boot/'measurement-jobs.csv.gz'):
        if job['workload'] != 'python-credentials': continue
        for suffix in ['.log.gz', '-peer.log.gz']:
            value = gzip.decompress((boot/('job-'+job['job']+suffix)).read_bytes())
            assert value == b'256 4097 8390656\n', (arm, job['job'], suffix, value[:500])


def main():
    state = json.loads(STATE.read_text())
    work, raw = Path(state['build']), Path(state['raw'])
    if sys.argv[1:] == ['--resume-main']:
        # Preserve completed guests when only their postprocessing stopped.
        session = json.loads((HERE/'session.json').read_text())
        sys.path.insert(0, str(HERE))
        from report import readback
        state.pop('error', None)
        for arm in ['native-before', 'priced', 'native-after', 'priced-2', 'priced-3']:
            boot = raw/'main/kvm'/arm
            if boot.exists():
                assert gzip.decompress((boot/'controller.rc.gz').read_bytes()).strip()==b'0'
            else:
                state.update(phase='KVM running: '+arm, active=arm); STATE.write_text(json.dumps(state))
                run_plan(session, ROOT, work/'main-runs', raw/'main', arm)
            check_outputs(raw/'main', arm)
            state['actual_KVM_boots']=1+state.get('failed_KVM_boots',0)+sum(
                (raw/'main/kvm'/name/'controller.rc.gz').exists()
                for name in ['native-before','priced','native-after','priced-2','priced-3'])
            STATE.write_text(json.dumps(state))
            readback(raw, HERE)
        state.update(phase='six eligible KVM boots complete; source/raw retirement waits for push',rc=0)
        STATE.write_text(json.dumps(state)); print(json.dumps(state),flush=True)
        return
    assert not (raw/'preflight').exists(), 'retain the first actual attempt'
    session = json.loads((HERE/'session.json').read_text())
    plan = json.loads((HERE/'plan.json').read_text())
    pilot = json.loads(json.dumps(plan))
    pilot.update(rounds=1, samples=1)
    pilot['evolution']['future_jobs'] = 8
    pp = work/'preflight-plan.json'; pp.write_text(json.dumps(pilot))
    preflight = json.loads(json.dumps(session))
    preflight['files']['plan.json'] = str(pp)
    (raw/'predeclared-protocol.json.gz').write_bytes(gzip.compress(json.dumps(dict(
        primary=plan, counted_preflight=pilot,
        charge='current preparation plus full counted guest round; primary qualification added by common controller; host boot/transport reported separately',
        primary_prices=['priced', 'priced-2', 'priced-3'], native_controls=['native-before','native-after'])).encode(), mtime=0))
    with (HERE/'analysis.md').open('a') as stream:
        stream.write('\nBefore KVM, the separate counted preflight is limited to one round/one sample and eight future jobs; it has no timing/keep credit. The primary plan stays 32 matched pairs and 1,024 future jobs per boot. Current preparation plus the full counted guest round is the known decision charge. Host boot/transport is reported separately, excluded from that charge and unamortized; this is not a net-profit criterion.\n')
    submit(ROOT, [Path(__file__), HERE/'analysis.md', HERE/'report.py'],
           note='WK freezes short counted preflight before KVM; primary1024-job horizon and32-pair gates unchanged; measured guest/bootstrap scopes explicit.')
    start = time.monotonic_ns()
    run_plan(preflight, ROOT, work/'pilot-runs', raw/'preflight', 'counted')
    check_outputs(raw/'preflight', 'counted')
    report(raw/'preflight', HERE/'preflight')
    measured = int(rows(raw/'preflight/kvm/counted/measurement-summary.csv.gz')[0]['round_ns'])
    known = state['preparation_ns'] + measured
    (work/'known-cost.ns').write_text(str(known))
    table(HERE, 'charged-preparation', [dict(current_preparation_ns=state['preparation_ns'],
        counted_guest_round_ns=measured, charged_known_ns=known,
        counted_host_round_ns=time.monotonic_ns()-start, clock='CLOCK_MONOTONIC',
        scope='host boot/transport and historical RT source/kernel work excluded from decision charge; no net-profit claim')])
    state.update(phase='counted entry/output preflight passed; primary pending', actual_KVM_boots=1+state.get('failed_KVM_boots',0))
    STATE.write_text(json.dumps(state))
    sys.path.insert(0, str(HERE))
    from report import readback
    readback(raw, HERE)
    for arm in ['native-before', 'priced', 'native-after', 'priced-2', 'priced-3']:
        state.update(phase='KVM running: '+arm, active=arm); STATE.write_text(json.dumps(state))
        run_plan(session, ROOT, work/'main-runs', raw/'main', arm)
        check_outputs(raw/'main', arm)
        state['actual_KVM_boots'] += 1
        state.update(phase=arm+' passed; readback pending')
        STATE.write_text(json.dumps(state))
        readback(raw, HERE)
    state.update(phase='six KVM boots complete; source/raw retirement waits for push', rc=0)
    STATE.write_text(json.dumps(state))
    print(json.dumps(state), flush=True)


if __name__ == '__main__':
    try: main()
    except Exception as error:
        state = json.loads(STATE.read_text()); state.update(phase='stopped; retain actual failure', error=repr(error))
        STATE.write_text(json.dumps(state))
        raw = Path(state['raw'])
        (raw/'failure.json.gz').write_bytes(gzip.compress(json.dumps(state).encode(), mtime=0))
        with (HERE/'analysis.md').open('a') as stream:
            stream.write('\nActual attempt stopped: `'+repr(error).replace('`','')+'`. No result for the failed or unexecuted suffix is claimed; outputs retained.\n')
        submit(ROOT, [HERE/'analysis.md', Path(__file__)], note='WK preserves actual interpreter-study stop; failed suffix receives no result or keep credit.')
        raise
