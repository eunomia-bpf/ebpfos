#!/usr/bin/env python3
"""Report compiler/loader refusals separately from newly completed prices."""
import argparse,csv,gzip,io,json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def read(path):return json.loads(gzip.decompress(path.read_bytes()))
def report(raw,destination=None):
 destination=Path(destination)if destination else HERE;plan=read(raw/'plan.json.gz');state=read(raw/'state.json.gz');rows=[];compiled=loaded=priced=guests=requests=boundaries=0;prices=[];ratios=[]
 for target in plan['targets']:
  name=target['function'];folder=raw/name;outcome=read(folder/'outcome.json.gz');compiled+=int(outcome['compiled']);priced+=int(outcome['paired_complete']);paired=folder/'paired';admissions=[]
  for copy in ['copy-1','copy-2']:
   path=paired/copy/'admission.csv.gz'
   if path.exists():
    with gzip.open(path,'rt')as stream:admissions.extend(dict(row,copy=copy)for row in csv.DictReader(stream))
   path=paired/(copy+'-command.json.gz')
   if path.exists():rows.append(dict(kind='guest_image',function=name,copy=copy,image_sha256=read(path)['image_sha256']))
  admitted=len(admissions)==6 and all(row['status']=='admitted'for row in admissions);loaded+=int(admitted)
  rows.append(dict(kind='function_outcome',function=name,compiled=outcome['compiled'],admitted=admitted,paired_complete=outcome['paired_complete'],stage=outcome['phase'],compiler=plan['compiler_source_key'],prior_compiler=target['prior_compiler'],prior_owner=target['prior_owner'],prior_failure=target['prior_failure'],source_run=target['source']))
  for entry in outcome.get('compiler_results',[]):
   if entry['status']!='ready':rows.append(dict(kind='compiler_failure',function=name,message=entry['reason'],owner='SC call bindings'if any(word in entry['reason']for word in ['packet','transport'])else'V types'if any(word in entry['reason']for word in ['prototype','BTF','type version'])else'compiler stage'))
  if(paired/'state.json.gz').exists():guests+=read(paired/'state.json.gz')['KVM_boots']
  if outcome['paired_complete']:
   destination_child=ROOT/'.build/wk-whole-kernel/linked-frontier-readback'/raw.name/name;subprocess.run([sys.executable,HERE.parent/'witnessed-tnum-paired-20261020/report.py',paired,'--report-dir',destination_child],cwd=ROOT,capture_output=True,check=True)
   with(destination_child/'results.csv').open()as stream:data=list(csv.DictReader(stream))
   counts={row['metric']:row['value']for row in data if row['kind']=='count'};requests+=int(counts['timed_requests']);boundaries+=int(counts['boundary_checks']);rows.extend(dict(row,function=name)for row in data if row['kind']in ['call_price','inclusive_window','stock_jit_call','admission','clock_context'])
   for copy in ['1','2']:
    native=float(next(row['ns_per_call']for row in data if row['kind']=='call_price'and row['arm']=='native'and row['copy']==copy))
    for row in data:
     if row['kind']=='call_price'and row['copy']==copy and row['arm']!='native':price=float(row['ns_per_call']);ratio=price/native;prices.append(price);ratios.append(ratio);rows.append(dict(kind='native_comparison',function=name,copy=copy,arm=row['arm'],ns_per_call=price,ratio_native=ratio))
  else:
   rows.extend(dict(row,kind='admission',function=name)for row in admissions)
   for admission in admissions:
    if admission['status']=='admitted':continue
    path=paired/admission['copy']/(admission['arm']+'-verifier.log.gz')
    if path.exists():
     text=gzip.decompress(path.read_bytes()).decode();lines=[line for line in text.splitlines()if line.strip()and not line.startswith(('verification time','stack depth','processed '))];owner='V types'if any(word in text for word in ['arg#','BTF','typed write','type tag','untrusted nonnull'])else'U effects'if any(word in text for word in ['jump sequence','infinite loop','back-edge'])else'verifier; owner pending';rows.append(dict(kind='verifier_failure',function=name,copy=admission['copy'],arm=admission['arm'],message=' | '.join(lines[-3:]),verifier_tail=text[-6000:],owner=owner,source=str(path.relative_to(ROOT))))
   if(paired/'state.json.gz').exists()and read(paired/'state.json.gz').get('error'):rows.append(dict(kind='paired_failure',function=name,message=read(paired/'state.json.gz')['error']))
  if outcome.get('error'):rows.append(dict(kind='harness_failure',function=name,message=outcome['error']))
 for metric,value in [('targets',len(plan['targets'])),('compiled',compiled),('fully_loaded_paired_functions',loaded),('new_priced_names',priced),('coverage_priced_names',plan['historical_priced']+priced),('coverage_denominator',plan['denominator']),('KVM_attempts',guests),('matching_timed_requests',requests),('boundary_checks',boundaries),('complete',state['complete'])]:rows.append(dict(kind='count',metric=metric,value=value))
 measurements=f' New prices span {min(prices):.3f}–{max(prices):.3f}ns/call, {min(ratios):.3f}–{max(ratios):.3f}x native.'if prices else' No new price.'
 failures='; '.join(row['function']+': '+row['message']for row in rows if row['kind']=='compiler_failure')
 if not failures:failures='; '.join(dict.fromkeys(row['function']+': '+row['message']for row in rows if row['kind']=='verifier_failure'))
 text=f'Frozen compiler linking retries get_rr_interval_rt and tty_termios_encode_baud_rate, previously blocked by argument transport and body/caller types: {compiled}/2 compile, {loaded}/2 load all paired arms, {priced}/2 complete paired timing through 16,384 calls.{measurements} {guests} real KVM attempts retain {requests:,} matching timed requests and {boundaries:,} boundary checks; coverage {plan["historical_priced"]+priced}/279.{(" First failures: "+failures+".")if failures else""} The same retained source bodies, owned-map/table recipes and canonical initializers use standard compiled-unit linking and prepared-IR composition. Inputs, loop, hashing and test API remain included; compiler/packaging and shared-host changes prevent compiler-only attribution. No WK idiom fix, verifier change or application-benefit claim; canonical generic extensions/cap 2,048 versus upstream 256. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 fields=list(dict.fromkeys(key for row in rows for key in row));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000;destination.mkdir(parents=True,exist_ok=True);(destination/'analysis.md').write_text(text);(destination/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
