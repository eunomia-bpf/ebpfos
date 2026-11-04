#!/usr/bin/env python3
"""Compare complete Git batch times and paired block ratios against native."""
import argparse,collections,csv,gzip,io,json,math,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def table(path):
 with gzip.open(path,'rt')as stream:return list(csv.DictReader(stream))
def quantile(values,percent):return sorted(values)[math.ceil(len(values)*percent/100)-1]
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;dest.mkdir(parents=True,exist_ok=True);plan=json.loads(gzip.decompress((raw/'plan.json.gz').read_bytes()));source=table(raw/'source-batches.csv.gz');prior=table(raw/'source-report.csv.gz')
 cells={};groups=collections.defaultdict(list)
 for row in source:
  key=(row['case'],int(row['copy']),int(row['workers']),row['arm'],int(row['block']),int(row['replay']))
  if key in cells or row['stage']!='timed'or int(row['batch_ns'])<=0 or int(row['jobs'])!=key[2]:raise ValueError('source timing cell differs')
  cells[key]=int(row['batch_ns']);groups[key[:4]].append(row)
 if len(source)!=2*2*3*4*24*4 or len(groups)!=2*2*3*4:raise ValueError('incomplete Git batch population')
 block_means={};means={};samples={}
 for key,group in groups.items():
  if {(int(row['block']),int(row['replay']))for row in group}!={(b,r)for b in range(24)for r in range(4)}:raise ValueError('incomplete four-replay blocks')
  block_means[key]=[sum(cells[*key,b,r]for r in range(4))/4 for b in range(24)];means[key]=sum(block_means[key])/24;samples[key]=[cells[*key,b,r]for b in range(24)for r in range(4)]
 # The derived means must reproduce every previously published measurement.
 previous={(row['case'],int(row['copy']),int(row['workers']),row['arm']):float(row['mean_batch_ns'])for row in prior if row['kind']=='price'}
 if means!=previous:raise ValueError('derived means differ from source report')
 rows=[]
 for case in plan['cases']:
  for copy in [1,2]:
   for workers in plan['workers']:
    for arm in plan['arms'][:2]:
     key=(case,copy,workers,arm);elapsed=samples[key];blocks=block_means[key]
     for reference in ['native-source','native-zlib']+(['original']if arm=='selected'else[]):
      ref=(case,copy,workers,reference);ref_elapsed=samples[ref];ref_blocks=block_means[ref];ratios=[value/base for value,base in zip(blocks,ref_blocks)]
      p95=quantile(elapsed,95);ref_p95=quantile(ref_elapsed,95);ratio=means[key]/means[ref]
      rows.append(dict(case=case,copy=copy,workers=workers,arm=arm,reference=reference,batches=96,blocks=24,replays=4,mean_batch_ns=means[key],reference_mean_batch_ns=means[ref],mean_batch_ratio=ratio,mean_gain_percent=100*(1-ratio),batch_p95_ns=p95,reference_batch_p95_ns=ref_p95,separate_batch_p95_ratio=p95/ref_p95,separate_batch_p95_gain_percent=100*(1-p95/ref_p95),median_paired_block_ratio=statistics.median(ratios),p95_paired_block_ratio=quantile(ratios,95),blocks_faster=sum(value<1 for value in ratios),blocks_at_least_5pct_faster=sum(value<=.95 for value in ratios),jobs_per_second=workers*1e9/means[key],reference_jobs_per_second=workers*1e9/means[ref],new_KVM_boots=0,agent_credit_ns=0))
 def span(case,reference,key):
  values=[row[key]for row in rows if row['case']==case and row['workers']==4 and row['arm']=='selected'and row['reference']==reference];return f'{min(values):.3f}–{max(values):.3f}'
 text=f'Forcing the existing four-byte CRC replacement instead of original compiled Linux CRC reduces mean four-worker Git batch time by {span("uniform","original","mean_gain_percent")}% on uniform input and {span("source","original","mean_gain_percent")}% on source input. Its paired block-ratio p95 versus native Linux-source is {span("uniform","native-source","p95_paired_block_ratio")}x uniform/{span("source","native-source","p95_paired_block_ratio")}x source; ratios of separate p95 batch times are {span("uniform","native-source","separate_batch_p95_ratio")}x/{span("source","native-source","separate_batch_p95_ratio")}x, respectively. CSV keeps both native baselines, the original compiled component and all 1/2/4-worker cells. Nearest-rank quantiles use 96 complete batches or 24 four-replay block means per arm; the statistics differ. Four existing KVM guests checked 10,816 exact Git jobs/1,920 CRC boundaries with private compiled owners. Makespan includes fork/exec, dispatch and wait; output checks followed timing. This derivation adds no KVM runs, agent decisions or savings credit. Shared host, four vCPUs, HPET, generic verifier extensions/cap 2,048 versus upstream 256; no individual-job tail or population guarantee. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`, source `{Path(plan["source_run"]).relative_to(ROOT)}/`.\n'
 stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000
 (dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
