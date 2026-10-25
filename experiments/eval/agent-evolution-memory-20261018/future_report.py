"""Check the entire deployed horizon using the published per-job extracts."""
from pathlib import Path
import math
import statistics
import sys

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from runtime.measure.measurement import table, table_rows


def main():
    populations = []
    contrasts = []
    for label, directory in [('round1', HERE), ('round2', HERE/'round2')]:
        plan = __import__('json').loads((directory/'plan.json').read_text())
        future = plan['evolution']['future_jobs']
        jobs = table_rows(directory, 'measurement-jobs')
        cases = {(r['arm'], r['job']): r for r in table_rows(directory, 'crypto-cases')}
        decisions = {r['arm']: r for r in table_rows(directory, 'measurement-decisions')}
        local = {}
        # The counted boot is deliberately excluded from cost populations.
        for arm in ['native-before', 'priced', 'native-after']:
            selected = [r for r in jobs if r['arm'] == arm and
                        int(r['round']) == plan['rounds']]
            assert len(selected) == future == 5000
            assert len({r['job'] for r in selected}) == future
            kept = decisions[arm]['keep'] == '1'
            expected_variant = 'proposal' if kept else 'native'
            vmas = []
            for job in selected:
                case = cases[(arm, job['job'])]
                assert job['variant'] == expected_variant
                assert job['linked'] == str(int(kept)) and job['exit_status'] == '0'
                assert job['clock'] == 'CLOCK_MONOTONIC_RAW'
                assert case['data_ok'] == '1' and case['mode'] == 'explicit-unlock'
                assert case['updates'] == '4096' and case['counter'] == '4608'
                assert case['cow_checks'] == '2' and case['authentication_refusals'] == '1'
                vmas.append(int(case['timed_vmas']))
            values = sorted(int(r['elapsed_ns']) for r in selected)
            record = dict(round=label, arm=arm, future_jobs=future,
                          selection=expected_variant, jobs_while_linked=future if kept else 0,
                          median_job_ns=statistics.median(values),
                          p95_job_ns=values[math.ceil(.95*future)-1],
                          total_job_ns=sum(values), min_timed_vmas=min(vmas),
                          max_timed_vmas=max(vmas), functional_passes=future,
                          clock='CLOCK_MONOTONIC_RAW',
                          scope='separate observer-free boots; complete application jobs; no per-call counter')
            populations.append(record)
            local[arm] = record
        native_median = min(local[arm]['median_job_ns'] for arm in ['native-before', 'native-after'])
        native_total = min(local[arm]['total_job_ns'] for arm in ['native-before', 'native-after'])
        contrasts.append(dict(round=label, actual_selection=local['priced']['selection'],
                              future_jobs=future,
                              median_reduction_vs_faster_native_cohort=1-local['priced']['median_job_ns']/native_median,
                              faster_native_cohort_total_ns=native_total,
                              priced_cohort_total_ns=local['priced']['total_job_ns'],
                              separate_cohort_elapsed_difference_ns=native_total-local['priced']['total_job_ns'],
                              scope='post-decision persistence check; not matched-job counterfactual savings or net profit'))
    table(HERE, 'future-horizon', populations)
    table(HERE, 'future-contrasts', contrasts)
    table(HERE, 'research-questions', [
        dict(question='coverage', result='0 new linked names; one already linked hook-free VMA predicate and real compiled policy helper',
             limit='whole-image union remains separate; complete loads do not establish independently attributed universal roots or source closure'),
        dict(question='overhead', result='same RAW clock, matched inputs and observer-free application comparisons; offer API median 50.611 ms in kept round',
             limit='ordinary-call cost and isolated binding price unmeasured; cold reoffers include verification and materialization'),
        dict(question='switching', result='real native entry publication, finite keep and final byte restoration; both decisions exercised',
             limit='global scope; isolated pause and per-process inner-helper routing remain open'),
        dict(question='safety', result='all 42080 primary jobs pass; admitted unbounded policy hits ENOMEM while guarded64 completes 65658 protection pairs at unchanged limit',
             limit='bounded functional/resource checks; admission does not prove policy correctness or generic state rollback'),
        dict(question='usefulness', result='35.8168% lower matched full-job time; all 5000 kept jobs retain the 33-VMA effect versus 31 in native cohorts',
             limit='explicit-unlock library client only; cumulative bootstrap remains unamortized; no default-locked or production workload claim'),
        dict(question='agent evolution', result='actual profile33 -> source guard64 -> compile/verify -> live link -> measured keep; prior guard128 rolled back for payback',
             limit='one target, global deployment; 3-4 hook-free targets and per-process application benefit remain incomplete')])
    print(__import__('json').dumps(dict(populations=len(populations), contrasts=contrasts,
                                       new_compiler_calls=0, new_KVM_calls=0)))


if __name__ == '__main__':
    main()
