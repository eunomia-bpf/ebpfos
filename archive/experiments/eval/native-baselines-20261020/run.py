#!/usr/bin/env python3
"""Compare retained complete jobs against native source and OpenSSL controls."""
import argparse,collections,csv,gzip,hashlib,io,json,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def table(path):
 with gzip.open(path,'rt')as stream:return list(csv.DictReader(stream))
def report(source,out,destination=HERE):
 episode=source/'episode';original=table(source/'report.csv.gz')
 retained=[r for r in original if r['kind']=='application_job'];observed=[];rows=[];ratios=[];future_ratios=[];expected={};digests=0
 for repeat in (1,2):
  arms={mode:table(episode/f'{mode}-{repeat}/jobs.csv.gz')for mode in ('native','compiled')}
  decision=table(episode/f'compiled-{repeat}/decision.csv.gz')[0]
  if decision['keep']!='0' or decision['future_jobs']!='128':raise ValueError('this analysis requires the recorded rejected 128-job trials')
  for mode,jobs in arms.items():
   if gzip.decompress((episode/f'{mode}-{repeat}/control.rc.gz').read_bytes()).strip()!=b'0':raise ValueError('guest failed')
   for r in jobs:observed.append(dict(r,repeat=str(repeat),mode=mode))
   paths=list((episode/f'{mode}-{repeat}').glob('*.digest.gz'))
   if len(paths)!=len(jobs):raise ValueError('missing job digest')
   for path in paths:
    size=int(path.name.rsplit('-',1)[-1].split('.')[0])
    if size not in expected:
     pattern=bytes((i*29+7)&255 for i in range(256));expected[size]=hashlib.sha256((pattern*((size+255)//256))[:size]).hexdigest()
    if gzip.decompress(path.read_bytes()).decode().rsplit('=',1)[-1].strip()!=expected[size]:raise ValueError('digest mismatch')
    digests+=1
  def sample(mode,phase,epoch):
   selected=[r for r in arms[mode]if r['phase']==phase and (int(r['block'])<32 if epoch=='calibration'else 20000<=int(r['block'])<20128)]
   if any(int(r['size'])!=64<<20 for r in selected):raise ValueError('application size changed')
   values=[int(r['job_ns'])for r in selected]
   count=32 if epoch=='calibration'else 128
   if len(values)!=count:raise ValueError('job count changed')
   q=statistics.quantiles(values,n=4,method='inclusive')
   rows.append(dict(kind='job_distribution',repeat=repeat,mode=mode,phase=phase,epoch=epoch,jobs=count,median_ns=statistics.median(values),q25_ns=q[0],q75_ns=q[2],total_ns=sum(values),scope='complete 64MiB jobs; process startup, file I/O and component test-API transfers included'))
   return statistics.median(values)
  builtin=sample('native','builtin','calibration')
  for phase in ('base','unchanged','proposal'):
   native=sample('native',phase,'calibration');compiled=sample('compiled',phase,'calibration')
   ratio=compiled/builtin;ratios.append((phase,ratio))
   rows.append(dict(kind='calibration_ratio',repeat=repeat,phase=phase,epoch='calibration',ratio_native_source=compiled/native,ratio_openssl_default=ratio,native_source_ratio_openssl_default=native/builtin,scope='ratios of medians from the same copy; native source uses the kernel SHA implementation; builtin uses OpenSSL default provider and follows each source triplet; 32 jobs per arm; separate KVM guests'))
  native=sample('native','base','future');compiled=sample('compiled','base','future');future_ratios.append(compiled/native)
  rows.append(dict(kind='future_ratio',repeat=repeat,phase='original',epoch='future',ratio_native_source=compiled/native,scope='128 recorded future jobs per arm; OpenSSL default provider was not timed in this phase; no default-provider future ratio inferred'))
 keys=('repeat','mode','phase','block','size','job_ns','compiled','version')
 encode=lambda r:tuple(r[k]for k in keys)
 if collections.Counter(map(encode,retained))!=collections.Counter(map(encode,observed)):raise ValueError('retained parent report differs from raw jobs')
 rows.extend(dict(kind='recorded_job',**r)for r in observed)
 for metric,value in [('retained_KVM_boots',4),('additional_KVM_boots',0),('matching_job_digests',digests),('keeps',0),('recorded_compiled_future_jobs',256),('recorded_native_future_jobs',256)]:rows.append(dict(kind='count',metric=metric,value=value))
 fields=list(dict.fromkeys(k for r in rows for k in r));destination.mkdir(parents=True,exist_ok=True)
 stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode()
 if len(data)>1_000_000:raise ValueError('CSV exceeds 1 MB')
 base=[v for phase,v in ratios if phase=='base'];proposal=[v for phase,v in ratios if phase=='proposal']
 native_default=[r['native_source_ratio_openssl_default']for r in rows if r['kind']=='calibration_ratio'and r['phase']=='base']
 text=(f'Reanalysis of four retained KVM boots ({digests} matching job digests; no new boots) distinguishes two native controls for complete 64MiB OpenSSL jobs. Original compiled SHA costs {min(base):.3f}–{max(base):.3f}x OpenSSL’s default provider during calibration; the inline proposal costs {min(proposal):.3f}–{max(proposal):.3f}x. The native source oracle itself costs {min(native_default):.3f}–{max(native_default):.3f}x default. Each ratio compares 32-job medians within a copy, across separate native/BPF guests. Both 128-job trials reject the proposal, so all 256 compiled future jobs use the original at {min(future_ratios):.3f}–{max(future_ratios):.3f}x the native kernel-source oracle; default-provider future cost is unmeasured. Timings include process startup, file I/O and test-API transfers; these are application costs, not isolated call or kernel-wide overhead. The earlier charged evaluation establishes no positive application benefit. [CSV](results.csv) includes every job and per-copy quartiles; two copies describe variation, not a confidence interval. Raw `{source.relative_to(ROOT)}/`; reanalysis `{out.relative_to(ROOT)}/`.\n')
 (destination/'results.csv').write_bytes(data);(destination/'analysis.md').write_text(text)
 out.mkdir(parents=True,exist_ok=True)
 for name,body in [('report.csv.gz',data),('analysis.md.gz',text.encode()),('executed-reader.py.gz',Path(__file__).read_bytes())]:(out/name).write_bytes(gzip.compress(body))
 (out/'inputs.json.gz').write_bytes(gzip.compress(json.dumps(dict(source=str(source),scope='host reanalysis of retained KVM jobs; no new execution')).encode()))
 print(text,end='')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-agent-sha-cost-20261020-01');p.add_argument('--report-dir',type=Path,default=HERE);a=p.parse_args();report(a.source_run.resolve(),a.out.resolve(),a.report_dir.resolve())
