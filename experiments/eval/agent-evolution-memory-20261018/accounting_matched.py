"""Retain the clock diagnostic; reuse bodies and rerun matched measurement only."""
from pathlib import Path
import gzip,json,subprocess,sys,time,zipfile

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from runtime.measure.measure import run_plan
from runtime.measure.measurement import rows


def main():
    state=json.loads((ROOT/'.build/wk-whole-kernel/agent-accounting-current.json').read_text())
    raw,work,out=map(Path,[state['raw'],state['build'],state['out']])
    diagnostic=dict(error='mixed command and kernel timing clocks',application_clock='CLOCK_MONOTONIC_RAW',
                    kernel_selection_clock='CLOCK_MONOTONIC',completed_guests=4,
                    functional_group_outputs='all selected/native-peer BusyBox outputs checked',
                    new_source_compiles=0,new_entry_compiles=0)
    (raw/'mixed-clock-reader-refusal.json.gz').write_bytes(gzip.compress(json.dumps(diagnostic).encode(),mtime=0))
    begin=time.monotonic_ns()
    with zipfile.ZipFile(raw/'matched/consumed-inputs.zip')as archive:
        assert archive.read('build/getgroups-cost')==(work/'getgroups-cost').read_bytes()
    (raw/'plan-name-collision.json.gz').write_bytes(gzip.compress(json.dumps(dict(
        error='measurement input changed between arms: plan.json',completed_guests=1,
        reason='unused RAW plan used the same archive name as the normalized selected MONOTONIC plan',
        repair='supply only the selected plan under the standard guest plan.json name',
        source_recompiles=0,entry_recompiles=0,workload_recompiles=0)).encode(),mtime=0))
    plan=json.loads((out/'measurement-plan.json').read_text())
    plan['clock']='CLOCK_MONOTONIC'
    plan['workloads'].append(dict(name='ordinary-getgroups',argv=['/getgroups-cost','@OUTPUT@']))
    old_cost=int((work/'known-cost.ns').read_text())
    # Keep prior diagnostic costs visible; never relabel their RAW durations.
    prior=[json.loads(gzip.decompress(p.read_bytes()))for folder in ['measurement','matched']for p in sorted((raw/folder).glob('*-host.json.gz'))]
    charged=old_cost+sum(r['elapsed_ns']for r in prior)+time.monotonic_ns()-begin
    (work/'known-cost-matched-v2.ns').write_text(str(charged)+'\n')
    (raw/'matched-v2-cost-inputs.json.gz').write_bytes(gzip.compress(json.dumps(dict(previous_known_cost_ns=old_cost,
        diagnostic_boot_durations=prior,current_setup_ns=time.monotonic_ns()-begin,current_setup_clock='CLOCK_MONOTONIC',
        known_cost_ns=charged,scope='historical preparation/diagnostic durations retain their recorded clocks;no cross-clock timestamp subtraction or overall net-profit claim')).encode(),mtime=0))
    plan['evolution']['known_cost_file']='/known-cost-matched-v2.ns'
    (work/'plan-matched-v2.json').write_text(json.dumps(plan))
    session=json.loads((out/'session.json').read_text());session['measurement']='plan.json'
    session['files'].update({'plan.json':str(work/'plan-matched-v2.json'),
        'known-cost-matched-v2.ns':str(work/'known-cost-matched-v2.ns'),'getgroups-cost':str(work/'getgroups-cost')})
    (out/'matched-plan-v2.json').write_text(json.dumps(plan,indent=2)+'\n')
    (raw/'matched-v2-run-source.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
    for arm in ['counted','native-before','priced','native-after']:
        run_plan(session,ROOT,work/'matched-v2-runs',raw/'matched-v2',arm)
        boot=raw/'matched-v2/kvm'/arm
        for job in rows(boot/'measurement-jobs.csv.gz'):
            if job['workload']!='busybox-id':continue
            for suffix in ['.log.gz','-peer.log.gz']:
                values=list(map(int,gzip.decompress((boot/('job-'+job['job']+suffix)).read_bytes()).decode().split()))
                assert sorted(set(values))==list(range(257)),(arm,job['job'])
        print('matched BusyBox output checked '+arm,flush=True)


if __name__=='__main__':main()
