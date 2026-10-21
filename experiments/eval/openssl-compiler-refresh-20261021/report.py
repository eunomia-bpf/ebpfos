#!/usr/bin/env python3
"""Keep current OpenSSL prices, prior prices and actual build/load failures separate."""
import argparse,csv,gzip,importlib.util,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def read(path):return json.loads(gzip.decompress(path.read_bytes()))
def report(raw,destination=None):
 destination=Path(destination)if destination else HERE;plan=read(raw/'plan.json.gz');state=read(raw/'state.json.gz');rows=[]
 if(raw/'commands.json.gz').exists():rows.extend(dict(record,kind='stage')for record in read(raw/'commands.json.gz'))
 prior_source=Path(read(Path(plan['prior_run'])/'plan.json.gz')['source_run'])
 for label,folder in [('current',raw/'build'),('prior',prior_source)]:
  path=folder/'source-context.json.gz'
  if path.exists():rows.append(dict(kind='compiler_snapshot',arm=label,metric='source_key',value=read(path)['source_key']))
 if state['complete']:
  spec=importlib.util.spec_from_file_location('openssl_current_paired',HERE.parent/'openssl-paired-20261020/report.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base);base.report(raw/'paired',destination,write_raw=False)
  with(destination/'results.csv').open()as stream:rows.extend(csv.DictReader(stream))
  with gzip.open(raw/'prior-prices.csv.gz','rt')as stream:prior=[row for row in csv.DictReader(stream)if row['kind']=='price']
  for row in list(rows):
   if row['kind']=='price':
    previous=next(old for old in prior if old['repeat']==row['repeat']and old['size']==row['size']and old['phase']==row['phase']);rows.append(dict(kind='snapshot_comparison',repeat=row['repeat'],size=row['size'],phase=row['phase'],paired_ratio_native=row['paired_ratio_native'],prior_paired_ratio_native=previous['paired_ratio_native'],ratio_prior_compiled_median=float(row['compiled_ns'])/float(previous['compiled_ns']),scope='same source/recipe/protocol, changed compiler and shared-host runs; no isolated causal attribution'))
  text=(destination/'analysis.md').read_text().replace('Original bodies, native provider and BPF objects are reused unchanged.','Original bodies, wrappers and fixed batching proposal are recompiled through the new frozen compiler; prior/current/native prices and both compiler keys remain in the CSV; separate shared-host runs do not isolate compiler effects.').replace(f'Raw `{(raw/"paired").relative_to(ROOT)}/`; source `{(raw/"build").relative_to(ROOT)}/`.',f'Raw `{raw.relative_to(ROOT)}/`.')
 else:
  for path in sorted((raw/'build').glob('*.gz'),key=lambda value:value.stat().st_mtime):
   try:header,_,message=gzip.decompress(path.read_bytes()).partition(b'\n');record=json.loads(header)
   except (ValueError,UnicodeError):continue
   if isinstance(record,dict)and record.get('rc'):
    rows.append(dict(kind='compiler_failure',stage=path.name,returncode=record['rc'],message=message.decode(errors='replace')[-6000:],source=str(path.relative_to(ROOT))));break
  rows.append(dict(kind='actual_failure',stage=state['phase'],message=state.get('error','incomplete run')))
  for path in sorted((raw/'paired').glob('paired-*/control.rc.gz')):rows.append(dict(kind='guest_exit',guest=path.parent.name,value=gzip.decompress(path.read_bytes()).decode().strip()))
  text=f'Frozen-compiler OpenSSL replay stopped: {state.get("error",state["phase"])}. {state["KVM_boots"]} actual KVM attempts; no current overhead, batching benefit or retention claim. The original Linux SHA source, fixed component wrappers and paired six-size workload remain selected; the CSV records the first real compiler failure or guest exit and available compiler keys. This is a public-userspace-provider fixture with native Linux as a separate oracle; whole-kernel overhead is unmeasured. No WK idiom fix, verifier change or budget increase. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 fields=list(dict.fromkeys(key for row in rows for key in row));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000 and len(text.strip().splitlines())==1;destination.mkdir(parents=True,exist_ok=True);(destination/'analysis.md').write_text(text);(destination/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-refresh-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
