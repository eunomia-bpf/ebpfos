#!/usr/bin/env python3
"""Check extraction completeness, signed prices and costs against the saved tables."""
import argparse
import csv
import gzip
import io
import json
import math
from pathlib import Path


def read(path):
    return list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))


def audit(raw, report):
    tables={p.name[:-7]:read(p) for p in (raw/'inputs').glob('*.csv.gz')}
    actual=list(csv.DictReader(report.open()))
    expected=set()
    for name,rows in tables.items():
        for index,r in enumerate(rows,2):
            selected=(name=='witnessed-joint-populations' and (r['kind']=='scaling_summary' or
                      (r['kind']=='population_summary' and r['cost_kind']=='marginal' and r['clock']=='task-clock'))
                or name=='openssl-sequential-scale' and r['kind']=='native_comparison'
                or name=='git-crc-matched-cpu' and r['kind'] in ['native_comparison','cpu_native_comparison']
                or name=='openssl-native-controls' and r['kind']=='comparison'
                or r['kind']=='decision'
                or name=='openssl-live-density' and r['kind']=='series_accounting'
                or name=='git-crc-live-heldout' and r['kind']=='count' and r['metric'] in ['completed_evaluation_ns', 'trial_reference_ns', 'trial_balance_ns', 'trial_prefix_balance_ns', 'recorded_partial_historical_charge_ns', 'disjoint_heldout_objects', 'calibration_objects', 'actual_proposal_production_jobs', 'published_exercised_owners', 'retained_proposals'])
            if selected:expected.add((name,index))
    assert len(actual)==len(expected) and {(r['source'],int(r['source_row']))for r in actual}==expected
    checked=0
    def equal(value,original):
        nonlocal checked
        assert value==str(original),(value,original)
        checked+=1
    for r in actual:
        source=r['source']; s=tables[source][int(r['source_row'])-2]
        if r['kind']=='function_call':
            assert s['kind']=='population_summary'
            for key in ['function','workers','clock','compiled_ns_min','compiled_ns_max','native_ns_min','native_ns_max',
                        'compiled_nonpositive_blocks','native_nonpositive_blocks','ratio_available']:
                equal(r[key],s[key])
            equal(r['ratio'],s['ratio_median_worst']);equal(r['ratio_p95'],s['ratio_p95_worst'])
            if int(r['compiled_nonpositive_blocks'])+int(r['native_nonpositive_blocks']):
                equal(r['ratio_available'],0);equal(r['ratio'],'')
        elif r['kind']=='function_scale':
            for key in ['function','clock']:equal(r[key],s[key])
            equal(r['workers'],s['low']+'->'+s['high'])
            for out,field in [('factor_min','compiled_factor_min'),('factor_max','compiled_factor_max'),
                              ('factor_p05_min','compiled_factor_p05_min'),('factor_p95_max','compiled_factor_p95_max')]:equal(r[out],s[field])
        elif r['kind'] in ['application_native','replacement_control']:
            for key in ['copy','workers','arm']:equal(r[key],s[key])
            git=source.startswith('git-');control=r['kind']=='replacement_control'
            equal(r['clock'],('task-clock' if s['kind'].startswith('cpu_') else 'wall') if git else s['clock'])
            equal(r['ratio'],s['ratio_sums' if control else 'ratio'])
            equal(r['ratio_p95'],s['ratio_p95' if control else 'paired_batch_ratio_p95' if git else 'paired_p95'])
            equal(r['ratio_median'],s['ratio_median' if control else 'paired_batch_ratio_median' if git else 'paired_median'])
            equal(r['reference'],s['reference' if control else 'native'])
            if not git and not control:equal(r['size'],s['size'])
            if not control:
                match=(s['arm'],s['native']) in ([('selected','native-candidate')] if git else [('original','native-16'),('proposal','native-128')])
                equal(r['matched'],int(match))
        elif r['kind']=='agent_decision':
            git=source.startswith('git-');copy=s['copy']
            for out,field in [('copy','copy'),('keep','keep_reuse' if git else 'keep_local'),('performance','performance'),
                              ('fee_ns','reuse_fee_used_ns' if git else 'local_fee_ns'),('forecast_credit_ns','credit_ns'),('future_jobs','future_jobs')]:equal(r[out],s[field])
            equal(r['keep'],int(int(r['performance']) and int(r['forecast_credit_ns'])>int(r['fee_ns'])))
            if git:
                costs={x['metric']:x['value'] for x in tables[source] if x['kind']=='mode_cost' and x['copy']==copy}
                for key,field in [('control_ns','baseline_total_ns'),('agent_ns','agent_total_ns'),('native_ns','native_total_ns')]:equal(r[key],costs[field])
                remainder=next(x['value']for x in tables[source]if x['kind']=='count' and x['metric']=='unassigned_execution_ns')
                equal(r['additional_remainder_ns'],remainder)
                diff=next(x['value']for x in tables[source]if x['copy']==copy and x['kind']=='mode_difference' and x['metric']=='unchanged_minus_agent_with_full_remainder_ns')
                equal(r['observed_balance_ns'],diff)
            else:
                costs=next(x for x in tables[source] if x['kind']=='mode_cost' and x['copy']==copy)
                for key in ['control_ns','agent_ns','native_ns']:equal(r[key],costs[key])
                equal(r['additional_remainder_ns'],0);equal(r['observed_balance_ns'],costs['unchanged_minus_agent_ns'])
            equal(r['observed_balance_ns'],int(r['control_ns'])-int(r['agent_ns'])-int(r['additional_remainder_ns']))
            assert math.isclose(float(r['native_mode_ratio']),(int(r['agent_ns'])+int(r['additional_remainder_ns']))/int(r['native_ns']),rel_tol=1e-14)
            checked+=1
        else:
            assert r['kind'] in ['sha_study','git_study']
            assert s['kind']==('series_accounting' if r['kind']=='sha_study' else 'count')
            equal(r['metric'],s['metric']);equal(r['value'],s['value'])
    calls=[r for r in actual if r['kind']=='function_call']
    assert len(calls)==145 and len({r['function']for r in calls})==29 and {r['workers']for r in calls}=={'1','2','4','8','16'}
    sha=[r for r in actual if r['kind']=='agent_decision' and r['source'].startswith('openssl-')]
    ledger={r['metric']:int(r['value']) for r in actual if r['kind']=='sha_study'}
    assert len(sha)==ledger['source_decisions']==12
    assert sum(int(r['keep'])for r in sha)==ledger['retained_proposals']==5
    assert sum(int(r['performance'])for r in sha)==ledger['source_speed_passes']
    assert sum(int(r['observed_balance_ns'])>0 for r in sha)==ledger['positive_standalone_comparisons']
    assert ledger['reference_ns']-ledger['series_evaluation_ns']==ledger['series_balance_ns']
    assert ledger['series_balance_ns']-ledger['pre_series_execution_ns']==ledger['balance_after_recorded_prefix_ns']
    assert ledger['nested_history_charged_once']==ledger['standalone_balances_not_summed']==1
    heldout=[r for r in actual if r['kind']=='agent_decision' and r['source']=='git-crc-live-heldout']
    trial={r['metric']:int(r['value']) for r in actual if r['kind']=='git_study'}
    assert len(heldout)==2 and sum(int(r['keep']) for r in heldout)==trial['retained_proposals']
    assert trial['actual_proposal_production_jobs']==sum(int(r['keep'])*int(r['future_jobs']) for r in heldout)
    assert trial['published_exercised_owners']==8*trial['retained_proposals']
    assert trial['disjoint_heldout_objects']==trial['calibration_objects']==32
    assert trial['trial_reference_ns']-trial['completed_evaluation_ns']==trial['trial_balance_ns']
    assert trial['trial_balance_ns']-trial['recorded_partial_historical_charge_ns']==trial['trial_prefix_balance_ns']
    original=tables['git-crc-live-heldout']
    # Check the shared preparation charged in each standalone control but only
    # once in the whole-study reference, independently of the producer reader.
    controls={r['copy']:int(r['value']) for r in original if r['kind']=='mode_cost' and r['metric']=='control_guest_ns'}
    shared={int(r['value']) for r in original if r['kind']=='mode_cost' and r['metric']=='shared_preparation_ns'}
    assert len(shared)==1 and trial['trial_reference_ns']==sum(controls.values())+shared.pop()
    return dict(source_tables=len(tables),extracted_rows=len(actual),checked_fields=checked,
                heldout_decisions=len(heldout),heldout_keeps=trial['retained_proposals'],heldout_study_balance_ns=trial['trial_balance_ns'],
                witnessed_functions=29,caller_cells=len(calls),all_blocks_positive_cells=sum(r['ratio_available']=='1'for r in calls),
                source_SHA_decisions=len(sha),source_SHA_keeps=ledger['retained_proposals'],source_SHA_study_balance_ns=ledger['series_balance_ns'],
                new_KVM_attempts=0,new_agent_decisions=0,new_savings_credit_ns=0)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
    proof=audit(a.raw,a.report)
    (a.raw/'independent-controls.json.gz').write_bytes(gzip.compress(json.dumps(proof).encode()))
    print(json.dumps(proof))


if __name__=='__main__':main()
