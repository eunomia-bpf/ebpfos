#!/usr/bin/env python3
"""Keep call prices, complete-job comparisons and agent costs in separate rows."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIELDS = ('kind source source_row function copy workers size clock arm reference matched '
          'compiled_ns_min compiled_ns_max native_ns_min native_ns_max '
          'compiled_nonpositive_blocks native_nonpositive_blocks ratio_available '
          'ratio ratio_median ratio_p95 factor_min factor_max factor_p05_min factor_p95_max '
          'keep performance fee_ns forecast_credit_ns future_jobs control_ns agent_ns '
          'native_ns additional_remainder_ns observed_balance_ns native_mode_ratio metric value scope').split()


def build(raw):
    tables = {p.name[:-7]: list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
              for p in (raw / 'inputs').glob('*.csv.gz')}
    rows = []
    for source in sorted(tables):
        for index, r in enumerate(tables[source], 2):
            base = dict(source=source, source_row=index)
            if source == 'witnessed-joint-populations':
                if r['kind'] == 'population_summary' and r['cost_kind'] == 'marginal' and r['clock'] == 'task-clock':
                    rows.append(dict(base, kind='function_call', function=r['function'], workers=r['workers'],
                        clock=r['clock'], **{k:r[k] for k in ['compiled_ns_min','compiled_ns_max','native_ns_min','native_ns_max',
                        'compiled_nonpositive_blocks','native_nonpositive_blocks','ratio_available']},
                        ratio=r['ratio_median_worst'], ratio_p95=r['ratio_p95_worst'],
                        scope='1024-to-16384 additional calls; caller loop included; six compiled/two native copy-arm cells; empirical tails'))
                elif r['kind'] == 'scaling_summary':
                    rows.append(dict(base, kind='function_scale', function=r['function'], clock=r['clock'],
                        workers=r['low']+'->'+r['high'], factor_min=r['compiled_factor_min'],
                        factor_max=r['compiled_factor_max'], factor_p05_min=r['compiled_factor_p05_min'],
                        factor_p95_max=r['compiled_factor_p95_max'], scope=r['unit']+'; sequential population windows; empirical tails'))
            elif source == 'openssl-sequential-scale' and r['kind'] == 'native_comparison':
                matched = (r['arm'],r['native']) in [('original','native-16'),('proposal','native-128')]
                rows.append(dict(base, kind='application_native', copy=r['copy'], workers=r['workers'], size=r['size'],
                    clock=r['clock'], arm=r['arm'], reference=r['native'], matched=int(matched), ratio=r['ratio'],
                    ratio_median=r['paired_median'], ratio_p95=r['paired_p95'], scope='ratio is summed-time ratio; paired median/p95 empirical; OpenSSL complete process/provider/test-API job'))
            elif source == 'git-crc-matched-cpu' and r['kind'] in ['native_comparison','cpu_native_comparison']:
                rows.append(dict(base, kind='application_native', copy=r['copy'], workers=r['workers'],
                    clock='task-clock' if r['kind'].startswith('cpu_') else 'wall', arm=r['arm'], reference=r['native'],
                    matched=int((r['arm'],r['native'])==('selected','native-candidate')), ratio=r['ratio'],
                    ratio_median=r['paired_batch_ratio_median'], ratio_p95=r['paired_batch_ratio_p95'], scope='ratio is summed-time ratio; paired median/p95 empirical; Git mixed index-pack complete process/provider/test-API job'))
            elif source == 'openssl-native-controls' and r['kind'] == 'comparison':
                rows.append(dict(base, kind='replacement_control', copy=r['copy'], workers=r['workers'], clock=r['clock'],
                    arm=r['arm'], reference=r['reference'], ratio=r['ratio_sums'], ratio_median=r['ratio_median'], ratio_p95=r['ratio_p95'],
                    scope='ratio is summed-time ratio; paired median/p95 empirical; 64MiB OpenSSL; forced publication/restoration outside timing; no agent credit'))
            elif r['kind'] == 'decision':
                copy = r['copy']
                git = source.startswith('git-')
                if git:
                    values = {x['metric']:x['value'] for x in tables[source] if x['copy']==copy and x['kind'] in ['mode_cost','mode_difference']}
                    control, agent, native = (values[k] for k in ['baseline_total_ns','agent_total_ns','native_total_ns'])
                    balance, ratio = (values[k] for k in ['unchanged_minus_agent_with_full_remainder_ns','agent_over_native_ratio'])
                    remainder = next(x['value'] for x in tables[source] if x['kind']=='count' and x['metric']=='unassigned_execution_ns')
                else:
                    mode = next(x for x in tables[source] if x['kind']=='mode_cost' and x['copy']==copy)
                    control,agent,native,balance,ratio = (mode[k] for k in ['control_ns','agent_ns','native_ns','unchanged_minus_agent_ns','agent_over_native'])
                    remainder = '0'
                rows.append(dict(base, kind='agent_decision', copy=copy, keep=r['keep_reuse' if git else 'keep_local'],
                    performance=r['performance'], fee_ns=r['reuse_fee_used_ns' if git else 'local_fee_ns'],
                    forecast_credit_ns=r['credit_ns'], future_jobs=r['future_jobs'], control_ns=control, agent_ns=agent,
                    native_ns=native, additional_remainder_ns=remainder, observed_balance_ns=balance, native_mode_ratio=ratio,
                    scope='standalone mode; full observer remainder charged; native reference may use different algorithm/batching; nested history excluded'))
            elif source == 'git-crc-live-heldout' and r['kind'] == 'count' and r['metric'] in ['completed_evaluation_ns', 'trial_reference_ns', 'trial_balance_ns', 'trial_prefix_balance_ns', 'recorded_partial_historical_charge_ns', 'disjoint_heldout_objects', 'calibration_objects', 'actual_proposal_production_jobs', 'published_exercised_owners', 'retained_proposals']:
                rows.append(dict(base, kind='git_study', metric=r['metric'], value=r['value'], scope='held-out Git trial; whole observer interval; diagnostics charged; shared preparation once; standalone balances not additive; partial earlier history separate'))
            elif source == 'openssl-live-density' and r['kind'] == 'series_accounting':
                rows.append(dict(base, kind='sha_study', metric=r['metric'], value=r['value'], scope=r['method']))
    return rows


def paragraph(rows, raw):
    calls = [r for r in rows if r['kind']=='function_call']
    positive = sum(r['compiled_nonpositive_blocks']==r['native_nonpositive_blocks']=='0' for r in calls)
    near = {r['function'] for r in calls if r['ratio_available']=='1' and float(r['ratio'])<=1.1}
    near = [f for f in near if all(r['ratio_available']=='1' and float(r['ratio'])<=1.1 for r in calls if r['function']==f)]
    sha = [r for r in rows if r['kind']=='agent_decision' and r['source'].startswith('openssl-')]
    uniform = [int(r['observed_balance_ns'])/1e9 for r in rows if r['kind']=='agent_decision' and r['source']=='git-crc-live-agent']
    source = [int(r['observed_balance_ns'])/1e9 for r in rows if r['kind']=='agent_decision' and r['source']=='git-crc-live-source']
    study = {r['metric']:r['value'] for r in rows if r['kind']=='sha_study'}
    heldout = [r for r in rows if r['kind']=='agent_decision' and r['source']=='git-crc-live-heldout']
    heldout_study = {r['metric']:r['value'] for r in rows if r['kind']=='git_study'}
    gains = [int(r['observed_balance_ns'])/1e9 for r in heldout]
    native = [float(r['native_mode_ratio']) for r in heldout]
    git_cpu = [float(r['ratio']) for r in rows if r['kind']=='application_native' and r['source']=='git-crc-matched-cpu' and r['matched']==1 and r['clock']=='task-clock' and r['workers'] in ['8','16']]
    sha_cpu = [float(r['ratio']) for r in rows if r['kind']=='application_native' and r['source']=='openssl-sequential-scale' and r['arm']=='proposal' and r['matched']==1 and r['clock']=='task-clock' and r['size']=='67108864' and r['workers'] in ['8','16']]
    return (f'WK evaluation: 29/279 witnessed functions at 1/2/4/8/16 callers; {positive}/{len(calls)} task-clock cells '
        f'are positive in every paired block, and {len(near)} functions stay within 10% of native at all five populations. '
        f'Hook-free Git CRC evolution on 32 disjoint held-out uniform objects keeps {sum(int(r["keep"]) for r in heldout)}/2 proposals, '
        f'with {heldout_study["actual_proposal_production_jobs"]} candidate production jobs and charged standalone savings '
        f'{min(gains):.3f}–{max(gains):.3f} s; native-original mode ratios {min(native):.3f}–{max(native):.3f}x compare different algorithms. '
        f'The held-out study balance is {int(heldout_study["trial_balance_ns"])/1e9:+.3f} s, charging all six study guests and shared preparation once. '
        f'Source-input Git keeps 0/2; SHA keeps {sum(int(r["keep"]) for r in sha)}/{len(sha)} across six cases with study balance '
        f'{int(study["series_balance_ns"])/1e9:+.3f} s. Earlier histories are separate; standalone balances are not additive. '
        f'At 8/16 callers, matched complete-job summed-CPU ratios are {min(git_cpu):.3f}–{max(git_cpu):.3f}x for mixed Git and {min(sha_cpu):.3f}–{max(sha_cpu):.3f}x for 64MiB SHA batch128; paired medians/tails are separate CSV fields. Call prices include caller loops; '
        'sixteen callers share eight CPUs; task-clock can include host descheduling. Generic verifier extensions/cap 2,048 versus upstream 256 remain. '
        'Lifetime profit, whole compiled-kernel overhead and all-eBPF BusyBox are unmeasured. Thirteen KVM-backed tables reread; '
        f'no new execution, decision or credit. [CSV](results.csv); snapshots `{raw}`.\n')



def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path,default=HERE);a=p.parse_args()
    rows=build(a.raw);a.report_dir.mkdir(parents=True,exist_ok=True)
    with (a.report_dir/'results.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=FIELDS,lineterminator='\n');writer.writeheader();writer.writerows(rows)
    (a.report_dir/'analysis.md').write_text(paragraph(rows,a.raw))
    for name, output in [('results.csv','report.csv.gz'),('analysis.md','analysis.md.gz')]:
        (a.raw/output).write_bytes(gzip.compress((a.report_dir/name).read_bytes()))


if __name__=='__main__':main()
