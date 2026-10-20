#!/usr/bin/env python3
"""Validate the charged episode, then price every executed future control."""
import argparse,csv,gzip,importlib.util,io,json,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def table(path):
 with gzip.open(path,'rt')as stream:return list(csv.DictReader(stream))
def report(raw,report_dir=None):
 destination=Path(report_dir)if report_dir else HERE
 path=HERE.parent/'agent-sha-cost-20261020/episode_report.py';spec=importlib.util.spec_from_file_location('charged_future_reader',path);reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
 intermediate=ROOT/'.build/wk-whole-kernel/future-derived'/raw.parent.name
 reader.report(raw,intermediate,future_jobs=1024,native_default_future=True,include_jobs=False)
 rows=list(csv.DictReader((intermediate/'results.csv').open()))
 host_sample=raw.parent/'host-load-sample.json.gz'
 if host_sample.exists():
  sample=json.loads(gzip.decompress(host_sample.read_bytes()))
  for metric in ['qemu_processes','logical_cpus','load_average_1min']:rows.append(dict(kind='host_condition',metric=metric,value=sample[metric],scope=sample['scope']+'; sample '+sample['utc']))
 for repeat in (1,2):
  arms={mode:table(raw/f'{mode}-{repeat}/jobs.csv.gz')for mode in ('native','compiled')}
  future=[r for r in arms['native']if 20000<=int(r['block'])<21024]
  for block in range(1024):
   paired=[r['phase']for r in future if int(r['block'])==20000+block]
   if paired!=(['base','builtin']if(block+repeat)&1 else['builtin','base']):raise ValueError('native future order differs from declared order')
  for mode,phase in [('native','base'),('native','builtin'),('compiled','proposal'if next(r for r in rows if r['kind']=='decision'and r['repeat']==str(repeat))['keep']=='1'else'base')]:
   samples={int(r['block'])-20000:int(r['job_ns'])for r in arms[mode]if r['phase']==phase and 20000<=int(r['block'])<21024}
   if len(samples)!=1024:raise ValueError('future sample missing')
   for begin in range(0,1024,16):
    values=[samples[i]for i in range(begin,begin+16)];q=statistics.quantiles(values,n=4,method='inclusive')
    rows.append(dict(kind='future_window',repeat=repeat,mode=mode,phase=phase,first_job=begin,jobs=16,median_ns=statistics.median(values),q25_ns=q[0],q75_ns=q[2],total_ns=sum(values)))
 counts={r['metric']:int(r['value'])for r in rows if r['kind']=='count'};future=[r for r in rows if r['kind']=='future_price'];native=[float(r['ratio_native'])for r in future];default=[float(r['ratio_openssl_default'])for r in future];net=[float(r['accounted_net_benefit_ns'])/1e9 for r in future]
 fields=list(dict.fromkeys(k for r in rows for k in r));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode()
 if len(data)>1_000_000:raise ValueError('CSV exceeds 1 MB')
 text=(f'Four fresh KVM boots record complete 64MiB OpenSSL jobs over predeclared 1,024-job futures: {counts["compiled_future_jobs"]:,} compiled, {counts["native_future_jobs"]:,} native-source and {counts["native_default_future_jobs"]:,} OpenSSL-default jobs. Native source/default order alternates and reverses between copies; compiled jobs run separately. Selected compiled jobs cost {min(native):.3f}–{max(native):.3f}x native source and {min(default):.3f}–{max(default):.3f}x default (ratios of per-copy medians). Shared-host load was not isolated; ratios are descriptive. Fixed 5%/24-of-32 wins and charged payback keep {counts["keeps"]}/2 proposals; accounted net benefit is {min(net):+.2f}–{max(net):+.2f}s, an upper bound after omitted development, startup, reporting and billing costs. All {counts["validated_digests"]:,} digests and {counts["validated_receipts"]:,} provider receipts match. Timings include process startup, file reads and test-API transfers; this is application cost for one hook-free linked component, not whole-kernel overhead. Generic verifier extensions and the 2048-versus-upstream256 subprogram cap remain; verifier limits unchanged. [CSV](results.csv) retains decisions and 16-job windows; every job remains compressed under `{raw.relative_to(ROOT)}/`.\n')
 destination.mkdir(parents=True,exist_ok=True);(destination/'results.csv').write_bytes(data);(destination/'analysis.md').write_text(text)
 for name,body in [('report.csv.gz',data),('analysis.md.gz',text.encode()),('executed-final-report.py.gz',Path(__file__).read_bytes()),('executed-common-reader.py.gz',path.read_bytes())]:(raw/name).write_bytes(gzip.compress(body))
 print(text,flush=True)
if __name__=='__main__':p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
