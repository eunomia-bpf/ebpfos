#!/usr/bin/env python3
"""Read actual concurrent delta-pack Git jobs and native controls."""
import argparse,contextlib,csv,gzip,importlib.util,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
spec=importlib.util.spec_from_file_location('delta_concurrent_source_reader',HERE.parent/'git-crc-concurrent-20261021/report.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE
 with contextlib.redirect_stdout(io.StringIO()):reader.report(raw,dest)
 rows=list(csv.DictReader((dest/'results.csv').open()));state=json.loads(gzip.decompress((raw/'state.json.gz').read_bytes()))
 if not state['complete']:
  print((dest/'analysis.md').read_text(),flush=True);return
 counts={r['metric']:r['value']for r in rows if r['kind']=='count'}
 def span(kind,key,case,**filters):
  values=[float(r[key])for r in rows if r['kind']==kind and r['case']==case and r['workers']=='4'and all(r[k]==v for k,v in filters.items())];return f'{min(values):.3f}–{max(values):.3f}'
 def comparison(case,native):return span('native_comparison','ratio',case,arm='selected',native=native)
 outcomes=[]
 for case in ['calibration','future']:
  outcomes.append(f'{case}: forced four-byte replacement/native Linux-source mean batch time {comparison(case,"native-source")}x, versus default zlib {comparison(case,"native-zlib")}x; gain versus original compiled CRC {span("forced_gain","percent",case)}%')
 scaling=[float(r['throughput_vs_one_worker'])for r in rows if r['kind']=='scaling'and r['workers']=='4'and r['arm']=='selected']
 text='Two related-source Git packs each contain 32 objects (28 deltas, depth 1). At four concurrent index-pack jobs, '+('; '.join(outcomes))+f'. {counts["completed_KVM_boots"]}/{counts["attempted_KVM_boots"]} KVM guests check {int(counts["exact_Git_jobs"]):,} exact Git outputs/{counts["CRC_boundaries"]} CRC boundaries and {int(counts["compiled_provider_requests"]):,} compiled requests. Replacement throughput is {min(scaling):.3f}–{max(scaling):.3f}x its one-worker rate. CSV retains all 1/2/4-job and private-owner cells. Existing linked components/native public-API adapter; no compiler change, new agent decision or payback credit. All 24 arm orders rotate four positions; all 4 singleton workers/all 6 pairs are balanced, allocation/order reverses in copy2. Warm-batch timing includes fork/exec, dispatch and wait; checks follow timing. Shared host, four guest vCPUs, HPET, generic verifier extensions/cap 2,048 versus upstream 256. [CSV](results.csv); raw `'+str(raw.relative_to(ROOT))+'/`.\n'
 (dest/'analysis.md').write_text(text);(raw/'analysis.md.gz').write_bytes(gzip.compress(text.encode()));(raw/'executed-delta-report.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()));print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
