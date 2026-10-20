#!/usr/bin/env python3
"""Keep refreshed compiler/workload results separate from historical snapshot timing."""
import argparse,csv,gzip,importlib.util,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def report(raw,report_dir=None):
 destination=Path(report_dir)if report_dir else HERE;spec=importlib.util.spec_from_file_location('latest_crc_base',HERE.parent/'git-crc-agent-20261020/report.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base);base.report(raw,destination)
 rows=list(csv.DictReader((destination/'results.csv').open()));decisions=[r for r in rows if r['kind']=='decision'];counts={r['metric']:int(r['value'])for r in rows if r['kind']=='count'};state=json.loads(gzip.decompress((raw/'state.json.gz').read_bytes()));plan=json.loads(gzip.decompress((raw/'rerun-plan.json.gz').read_bytes()));prior=list(csv.DictReader(io.StringIO(gzip.decompress((raw/'prior-report.csv.gz').read_bytes()).decode())))
 rows.extend(dict(r,kind='prior_'+r['kind'],source=plan['reference_run'])for r in prior if r['kind']in ['decision','compiler','count'])
 for metric in ['object_bytes','objects','horizon','selected_before_run_ns','reference_run','scope']:rows.append(dict(kind='rerun',metric=metric,value=plan[metric]))
 span=lambda key:f'{min(float(r[key])for r in decisions):.3f}–{max(float(r[key])for r in decisions):.3f}'
 if decisions:
  credit=[float(r['projected_credit_ns'])/1e9 for r in decisions];fee=[float(r['fee_ns'])/1e9 for r in decisions];outcome=f'Latest-compiler 2MiB Git trial: proposal jobs improve {span("gain_percent")}% versus original and {span("unchanged_gain_percent")}% versus unchanged replacement; keeps {counts["keeps"]}/2. Selected futures cost {span("future_ratio_native_source")}x native-source and {span("future_ratio_native_zlib")}x native-zlib. Projected savings {min(credit):.1f}–{max(credit):.1f}s versus {min(fee):.1f}–{max(fee):.1f}s charged.'
 else:outcome='Latest-compiler trial stopped: '+state.get('error','no decision completed')+'. No refreshed application benefit or keep is claimed.'
 if(raw/'compiler-code-delta.csv.gz').exists():
  with gzip.open(raw/'compiler-code-delta.csv.gz','rt')as f:rows.extend(dict(r,kind='compiler_code_delta')for r in csv.DictReader(f))
 if(raw/'input-code-readback.json.gz').exists():
  check=json.loads(gzip.decompress((raw/'input-code-readback.json.gz').read_bytes()));rows.append(dict(kind='input_code_comparison',metric='source_IR_equal',value=check['source_IR_equal']));rows.extend(dict(kind='input_code_comparison',metric=n,value=v)for n,v in check['native_object_equal'].items())
 for label,folder in [('latest',raw),('reference',Path(plan['reference_run']))]:
  context=json.loads(gzip.decompress((folder/'context.json.gz').read_bytes()));rows.append(dict(kind='compiler_snapshot',arm=label,metric='source_key',value=context['compiler_identity']['source_key']))
 prior_decisions={r['repeat']:r for r in prior if r['kind']=='decision'}
 for current in decisions:
  previous=prior_decisions.get(current['repeat'])
  if previous:
   for metric in ['gain_percent','future_ratio_native_source','future_ratio_native_zlib','original_median_ns','proposal_median_ns']:
    rows.append(dict(kind='snapshot_delta',repeat=current['repeat'],metric=metric,value=float(current[metric])-float(previous[metric]),latest=current[metric],reference=previous[metric],scope='same copy index in sequential compiler/workload runs; gain deltas in percentage points; shared-host effects not isolated'))
 fields=list(dict.fromkeys(k for r in rows for k in r));s=io.StringIO(newline='');w=csv.DictWriter(s,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);data=s.getvalue().encode()
 if len(data)>1_000_000:raise ValueError('CSV exceeds1MB')
 previous_gain=' Previous proposal gain '+f'{min(float(r["gain_percent"])for r in prior_decisions.values()):.3f}–{max(float(r["gain_percent"])for r in prior_decisions.values()):.3f}%.'if prior_decisions else''
 text=f'{outcome}{previous_gain} {counts["KVM_boots"]} KVM boots; {counts["checked_Git_jobs"]:,} exact pack/index checks, {counts["checked_CRC_boundaries"]} CRC boundaries. Same proposal, inputs, 4096-job horizon and 5%/24-of-32 two-control rule; original authoring prefix stays charged. Current boot/setup, pre-prefix history, post-decision reporting and billing remain excluded; accounted net is incomplete. Public userspace-zlib adapter, hook-free linked components and full source passes; no compiler fix or verifier-limit change. Historical snapshot data stay labeled; shared-host timing differences are descriptive. Generic extensions/cap 2048 versus upstream 256 remain. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 destination.mkdir(parents=True,exist_ok=True);(destination/'analysis.md').write_text(text);(destination/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
