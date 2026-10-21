#!/usr/bin/env python3
"""Keep forced proposal workload benefit separate from the preceding agent decision."""
import argparse,csv,gzip,importlib.util,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def read(path):return json.loads(gzip.decompress(path.read_bytes()))
def table(path):
 with gzip.open(path,'rt')as stream:return list(csv.DictReader(stream))
def report(raw,destination=None):
 destination=Path(destination)if destination else HERE;spec=importlib.util.spec_from_file_location('balanced_refresh_base',HERE.parent/'git-crc-balanced-20261021/report.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base);base.report(raw,destination)
 with(destination/'results.csv').open()as stream:rows=list(csv.DictReader(stream))
 source=Path(read(raw/'plan.json.gz')['source_run']);decisions=[row for row in table(source/'report.csv.gz')if row['kind']=='decision'];rows.extend(dict(row,kind='preceding_agent_decision',source=str(source.relative_to(ROOT)))for row in decisions)
 prior=table(raw/'prior-balanced.csv.gz')
 rows.extend(dict(row,kind='prior_compiler')for row in prior if row['kind']=='compiler')
 if(raw/'report-repair.json.gz').exists():rows.append(dict(kind='harness_repair',metric='image_receipt_reader',value='exclude host size commands from KVM image records; measurements complete before repair, zero new guests',source='report-failure.log.gz'))
 for row in list(rows):
  if row['kind']=='call_price':
   before=next(previous for previous in prior if previous['kind']=='call_price'and previous['arm']==row['arm']and previous['copy']==row['copy']);rows.append(dict(kind='snapshot_comparison',copy=row['copy'],arm=row['arm'],mean_job_ns=row['mean_job_ns'],prior_mean_job_ns=before['mean_job_ns'],ratio_prior=float(row['mean_job_ns'])/float(before['mean_job_ns']),scope='separate shared-host runs; changed compiler, not compiler-only attribution'))
 for label,folder in [('current',raw),('prior',ROOT/'results/wk-git-crc-balanced-20261021-01')]:
  for path in sorted(folder.glob('copy-*-command.json.gz')):
   command=read(path)
   if'image_sha256'in command:rows.append(dict(kind='guest_image',arm=label,metric=path.name,value=command['image_sha256']))
 text=(destination/'analysis.md').read_text();keeps=sum(row['keep']=='1'for row in decisions)
 text=text.replace('this fixture adds no agent decision, payback credit or whole-kernel performance claim.',f'this forces the existing proposal for measurement; the preceding replay kept {keeps}/{len(decisions)}, and this adds no decision, payback credit or whole-kernel performance claim.')
 if(raw/'report-repair.json.gz').exists():text=text.replace(' Shared host,',' Reader glob repaired after KVM; zero additional guests. Shared host,')
 fields=list(dict.fromkeys(key for row in rows for key in row));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000 and len(text.strip().splitlines())==1
 (destination/'analysis.md').write_text(text);(destination/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-refresh-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
