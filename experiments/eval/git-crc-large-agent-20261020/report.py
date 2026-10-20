#!/usr/bin/env python3
"""Read the charged large-pack trial without changing its decision rule."""
import argparse,csv,gzip,importlib.util,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def report(raw,destination=None):
 destination=Path(destination)if destination else HERE;spec=importlib.util.spec_from_file_location('large_crc_base_report',HERE.parent/'git-crc-agent-20261020/report.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
 # Derive the exact keep decisions and future prices using the shared reader.
 base.report(raw,destination)
 selection=json.loads(gzip.decompress((raw/'selection.json.gz').read_bytes()));rows=list(csv.DictReader(io.StringIO((destination/'results.csv').read_text())));decisions=[r for r in rows if r['kind']=='decision'];counts={r['metric']:int(r['value'])for r in rows if r['kind']=='count'}
 for metric in ['object_bytes','objects','horizon','profile_run','selected_before_run_ns','reason']:rows.append(dict(kind='selection',metric=metric,value=selection[metric]))
 profile=Path(selection['profile_run']);profile_state=json.loads(gzip.decompress((profile/'state.json.gz').read_bytes()))
 rows.append(dict(kind='selection',metric='earlier_profile_KVM_boots',value=profile_state['KVM_boots'],source=str(profile.relative_to(ROOT))))
 rows.append(dict(kind='selection',metric='fee_scope_clarification',value='Host wall since original authoring through current boot launch, plus compiled calibration; earlier profile/failures/evaluations included. Current guest boot/base-load/setup before calibration, pre-prefix history, current post-decision reporting and billing excluded.'))
 fields=list(dict.fromkeys(k for r in rows for k in r));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode()
 if len(data)>1_000_000:raise ValueError('CSV exceeds 1 MB')
 state=json.loads(gzip.decompress((raw/'state.json.gz').read_bytes()))
 if decisions:
  span=lambda key:f'{min(float(r[key])for r in decisions):.3f}–{max(float(r[key])for r in decisions):.3f}'
  outcome=f'2MiB Git jobs: proposal medians improve {span("gain_percent")}% versus original and {span("unchanged_gain_percent")}% versus unchanged replacement; keeps {counts["keeps"]}/2. Selected futures cost {span("future_ratio_native_source")}x native source and {span("future_ratio_native_zlib")}x native zlib.'
  credit=[float(r['projected_credit_ns'])/1e9 for r in decisions];fee=[float(r['fee_ns'])/1e9 for r in decisions];outcome+=f' Projected savings {min(credit):.1f}–{max(credit):.1f}s; charges {min(fee):.1f}–{max(fee):.1f}s.'
 else:outcome='No completed larger-pack keep or benefit is claimed: '+state.get('error','trial incomplete')+'.'
 text=f'{outcome} {counts["KVM_boots"]} KVM boots check {counts["checked_Git_jobs"]:,} pack hashes/index files and {counts["checked_CRC_boundaries"]} CRC boundaries. Size was chosen after profiling; the 4,096-job horizon and 5%/24-of-32 two-control rule remain fixed. Charge includes prior search/profile/evaluation wall and current calibration; current boot/setup, pre-prefix history, later reporting and billing are excluded, so net is an upper bound. The public-zlib preload adapter and hook-free components match the earlier trial. Whole-job timings include startup, I/O and test-API transfers; shared-host noise is unisolated. Generic extensions/cap2048 versus upstream256 remain; limits unchanged. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 (destination/'analysis.md').write_text(text);(destination/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-large-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
