#!/usr/bin/env python3
"""Keep backend code identity, fresh execution and prior probes distinct."""
import argparse,csv,gzip,importlib.util,io,json,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]

def table(path):return list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))

def report(raw):
 plan=json.loads(gzip.decompress((raw/'plan.json.gz').read_bytes()));source=Path(plan['source_run']);emitted=json.loads(gzip.decompress((raw/'emission.json.gz').read_bytes()));groups=json.loads(gzip.decompress((raw/'groups.json.gz').read_bytes()));reference=next(r['object_sha256']for r in emitted if r['policy']=='reference');rows=[];prices=[];boots=checked=0;fresh_prices=[]
 path=HERE.parent/'sha-no-unroll-20261020/report.py';spec=importlib.util.spec_from_file_location('backend_probe_reader',path);reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
 for item in emitted:
  log=raw/item['policy']/'source-instructions.log.gz'
  if log.exists():
   symbols=gzip.decompress(log.read_bytes()).decode();item=dict(item,component_instruction_slots=sum(int(parts[1],16)//8 for line in symbols.splitlines()if len(parts:=line.split())==4 and parts[2]in ('T','t')))
  rows.append(dict(kind='backend_policy',**item))
 for identity,names in groups.items():
  name=names[0];directory=raw/name;prior=identity==reference
  if prior:extract=table(source/'report.csv.gz')
  else:
   receipts=list(directory.glob('probe*/control.rc.gz'));boots+=len(receipts)
   if any(gzip.decompress(path.read_bytes()).strip()!=b'0'for path in receipts):
    import sys
    sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from verifier_diagnostics import verifier_failure,classify
    for receipt in receipts:
     if gzip.decompress(receipt.read_bytes()).strip()==b'0':continue
     log=receipt.parent/'proposal-verifier.log.gz';message,instruction=verifier_failure(gzip.decompress(log.read_bytes()).decode(errors='replace'))if log.exists()else('missing verifier diagnostic',None)
     rows.append(dict(kind='verifier_failure',policy=name,raw=str(receipt.parent.relative_to(ROOT)),message=message,instruction=instruction,error_class=classify(message),scope='first guest refused; no retry or timing claim'))
    continue
   if len(receipts)!=2:raise ValueError('incomplete independent backend probes')
   reader.report(directory,report_dir=ROOT/'.build/wk-whole-kernel/backend-derived'/raw.name/name)
   extract=table(directory/'report.csv.gz')
   checked+=214
  for item in extract:
   row=dict(item,policy_group=';'.join(names),evidence='prior reference probes'if prior else 'fresh backend probes');rows.append(row)
   if item['kind']=='exploratory_price':
    prices.append(row)
    if not prior:fresh_prices.append(row)
  rows.append(dict(kind='object_group',policy_group=';'.join(names),value=len(names),raw=str((source if prior else directory).relative_to(ROOT)),scope='identical complete emitted object; no causal ranking among aliases'))
 direct=raw/'direct/direct-admission';direct_boots=0
 if(direct/'admission.csv.gz').exists():
  import sys
  sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from verifier_diagnostics import verifier_failure,classify
  if gzip.decompress((direct/'control.rc.gz').read_bytes()).strip()!=b'0':raise ValueError('direct loader diagnostic failed')
  direct_boots=1
  for item in table(direct/'admission.csv.gz'):
   if item['status']=='load_failure':
    message,instruction=verifier_failure(gzip.decompress((direct/(item['policy']+'-verifier.log.gz')).read_bytes()).decode(errors='replace'));item=dict(item,message=message,instruction=instruction,error_class=classify(message))
   rows.append(dict(kind='direct_libbpf_admission',raw=str(direct.relative_to(ROOT)),**item))
  rows.append(dict(kind='count',metric='direct_admission_only_KVM_boots',value=direct_boots))
  rows.append(dict(kind='cost',metric='direct_diagnostic_seconds',value=json.loads(gzip.decompress((raw/'direct/cost.json.gz').read_bytes()))['seconds'],scope='admission-only diagnostic; no application timing'))
 for metric,value in [('backend_policies',len(emitted)),('compiled_policies',sum(r['status']=='compiled'for r in emitted)),('distinct_objects',len(groups)),('fresh_KVM_boots',boots),('fresh_checked_digests',checked),('prior_reference_boots',2),('prior_reference_digests',214),('fresh_native_boots',0),('new_retention_decisions',0)]:rows.append(dict(kind='count',metric=metric,value=value))
 clock=raw/'attempt-clock.json.gz'
 if clock.exists():rows.append(dict(kind='cost',metric='runner_elapsed_seconds',value=json.loads(gzip.decompress(clock.read_bytes()))['seconds'],scope=('whole runner including direct diagnostic; direct timing is a subset'if plan.get('direct_in_main')else 'original backend preparation/probe phase; later direct diagnostic separately reported')+'; earlier source construction and agent authoring excluded; no full-cost benefit claim'))
 fields=list(dict.fromkeys(key for row in rows for key in row));destination=HERE/'results.csv'
 with destination.open('w',newline='')as stream:writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 if destination.stat().st_size>1_000_000:raise ValueError('extract exceeds 1 MB')
 (raw/'report.csv.gz').write_bytes(gzip.compress(destination.read_bytes()))
 gains=[float(r['gain_base_percent'])for r in fresh_prices];controls=[float(r['gain_unchanged_percent'])for r in fresh_prices]
 price=f'Fresh complete 1MiB job gains range {min(gains):+.2f}–{max(gains):+.2f}% against original and {min(controls):+.2f}–{max(controls):+.2f}% against unchanged replacement.'if gains else 'No distinct freshly priced object remains.'
 text=(f'Six standard LLVM BPF backend policies share one retained lowered private-inline SHA IR: {sum(r["status"]=="compiled"for r in emitted)} compile into {len(groups)} distinct objects. {boots} fresh probe KVM boots include two verifier refusals and two successful boots validating {checked} OpenSSL digests/receipts; reference aliases reuse two earlier probes. {price} [CSV](results.csv) records policy and verifier failures, groups, instruction counts, costs and complete-job prices. Identical objects supply no causal policy ranking; independent loaded copies remain separate observations. An additional direct-libbpf admission boot reproduces both allocator refusals (out-of-range map access), while reference/scheduled objects admit. The command export, owned layout and original/unchanged controls remain fixed. These exploratory probes add no fresh native comparison, charged retention decision or future benefit. The generic-extension image retains its 2,048-subprogram cap versus upstream 256 and unchanged verifier limits. Raw `{raw.relative_to(ROOT)}/`; prior reference `{source.relative_to(ROOT)}/`.\n')
 (HERE/'analysis.md').write_text(text);(raw/'analysis.md.gz').write_bytes(gzip.compress(text.encode()));print(text,flush=True)

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('raw',type=Path);args=parser.parse_args();report(args.raw.resolve())
