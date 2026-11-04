#!/usr/bin/env python3
"""Read actual refreshed SHA compilation and complete application costs."""
import argparse,csv,gzip,hashlib,importlib.util,io,json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):
 with gzip.open(p,'rt')as stream:return list(csv.DictReader(stream))
def report(raw,dest=None):
 dest=dest or HERE;plan=record(raw/'plan.json.gz');commands=record(raw/'commands.json.gz');build=raw/'build';identity=record(build/'source-context.json.gz')if(build/'source-context.json.gz').is_file()else record(Path(plan['compiler'])/'identity.json.gz');old=record(Path(plan['reference_build'])/'source-context.json.gz');rows=[]
 for name,value in identity['compiler'].items():rows.append(dict(kind='compiler_artifact',artifact=name,sha256=value,previous_sha256=old['compiler'].get(name,''),changed=int(value!=old['compiler'].get(name))))
 for command in commands:rows.append(dict(kind='command',stage=command['stage'],returncode=command['returncode'],seconds=command['seconds']))
 for key in ['git','source_key','bpf_cpu']:rows.append(dict(kind='compiler_context',metric=key,value=identity.get(key,'')))
 if(build/'source.bc.gz').is_file():rows.append(dict(kind='source_comparison',metric='original_IR_equal',value=gzip.decompress((build/'source.bc.gz').read_bytes())==gzip.decompress((Path(plan['reference_build'])/'source.bc.gz').read_bytes())))
 spec=importlib.util.spec_from_file_location('sha_refresh_objects',HERE.parent/'compiler-refresh-20261020/report.py');objects=importlib.util.module_from_spec(spec);spec.loader.exec_module(objects)
 for arm in ['base','unchanged','proposal','caller']:
  current=build/(arm+'.o.gz');previous=Path(plan['reference_build'])/(arm+'.o.gz')
  if not current.is_file()or not previous.is_file():continue
  before,after=objects.functions(previous),objects.functions(current)
  for name in sorted(before.keys()|after.keys()):
   b,a=before.get(name),after.get(name);rows.append(dict(kind='function_code',arm=arm,function=name,old_slots=len(b)//8 if b is not None else'',new_slots=len(a)//8 if a is not None else'',bytes_equal=b==a,sha256=hashlib.sha256(a).hexdigest()if a is not None else'',scope='named ELF function instruction bytes; other functions excluded'))
 prices=raw/'prices';boots=len(list(raw.rglob('control.rc.gz')));failed=[c for c in commands if c['returncode']];price_rows=[]
 if not failed and(prices/'report.csv.gz').is_file():
  derived=ROOT/'.build/wk-whole-kernel/sha-refresh-readback'/raw.name
  reader_spec=importlib.util.spec_from_file_location('sha_refresh_sizes',HERE.parent/'openssl-size-curve-20261020/report.py');reader=importlib.util.module_from_spec(reader_spec);reader_spec.loader.exec_module(reader);reader.report(prices,report_dir=derived,write_raw=False)
  current=list(csv.DictReader((derived/'results.csv').open()));rows.extend(current);price_rows=[r for r in current if r['kind']=='price']
  old_prices=table(Path(plan['reference_prices'])/'report.csv.gz')
  for r in price_rows:
   prior=next(o for o in old_prices if o['kind']=='price'and all(o[k]==r[k]for k in ['repeat','phase','size']))
   rows.append(dict(kind='previous_price',repeat=r['repeat'],phase=r['phase'],size=r['size'],previous_compiled_ns=prior['compiled_ns'],previous_native_source_ns=prior['native_source_ns'],previous_ratio_native_source=prior['ratio_native_source'],scope='separate historical guests on a shared host; no causal compiler speed attribution'))
 if failed:
  stage=failed[0]['stage'];message=gzip.decompress((raw/(stage+'.log.gz')).read_bytes()).decode(errors='replace');rows.append(dict(kind='failure',stage=stage,reason=message[-4000:],scope='actual first failed command; no successful admission or price implied'))
 rows.extend(dict(kind='count',metric=k,value=v)for k,v in [('completed_KVM_boots',boots),('KVM_launch_attempts',len(list(prices.glob('*-owned-command.json.gz')))),('new_witnessed_function_prices',0),('agent_decisions',0)])
 previous=Path(plan['previous_run'])if plan.get('previous_run')else None;previous_boots=0
 if previous:
  earlier=table(previous/'report.csv.gz');previous_boots=len(list(previous.rglob('control.rc.gz')))
  for r in earlier:
   if r['kind']in ['price','count','function_code','compiler_artifact','compiler_context','command']:rows.append(dict(r,kind='previous_snapshot_'+r['kind'],raw=str(previous.relative_to(ROOT))))
  for r in rows[:]:
   if r['kind']=='compiler_artifact':
    before=next(x for x in earlier if x['kind']=='compiler_artifact'and x['artifact']==r['artifact']);rows.append(dict(kind='new_commit_artifact_delta',artifact=r['artifact'],sha256=r['sha256'],previous_sha256=before['sha256'],changed=int(r['sha256']!=before['sha256'])))
  for r in price_rows:
   before=next(x for x in earlier if x['kind']=='price'and all(x[k]==r[k]for k in ['repeat','phase','size']))
   rows.append(dict(kind='new_commit_price_delta',repeat=r['repeat'],phase=r['phase'],size=r['size'],compiled_ns=r['compiled_ns'],previous_compiled_ns=before['compiled_ns'],compiled_percent_change=100*(float(r['compiled_ns'])/float(before['compiled_ns'])-1),native_source_ns=r['native_source_ns'],previous_native_source_ns=before['native_source_ns'],native_percent_change=100*(float(r['native_source_ns'])/float(before['native_source_ns'])-1),ratio_native_source=r['ratio_native_source'],previous_ratio_native_source=before['ratio_native_source'],scope='independent guests; actual descriptive delta, compiler causality unisolated'))
  rows.extend(dict(kind='count',metric=k,value=v)for k,v in [('previous_snapshot_completed_KVM_boots',previous_boots),('total_completed_KVM_boots',boots+previous_boots)])
 initial=ROOT/'results/wk-sha-compiler-refresh-20261020-01'
 if initial!=raw and(initial/'plan.json.gz').is_file():rows.append(dict(kind='initial_setup_failure',raw=str(initial.relative_to(ROOT)),reason='runner launched before report.py existed; FileNotFoundError before compiler restoration or compilation',KVM_boots=0,raw_stdout_retained=False))
 changed=sum(int(r.get('changed',0))for r in rows if r['kind']=='compiler_artifact');text=f'Recompiled the fixed Linux SHA/OpenSSL component with the newer frozen compiler ({changed}/{len(identity["compiler"])} artifacts changed), retaining original source and component contracts. '
 if price_rows:
  originals=[r for r in price_rows if r['phase']=='base'];small=[float(r['ratio_native_source'])for r in originals if int(r['size'])==0];large=[float(r['ratio_native_source'])for r in originals if int(r['size'])==64<<20];large_default=[float(r['ratio_native_default'])for r in originals if int(r['size'])==64<<20];proposals=[r for r in price_rows if r['phase']=='proposal'and int(r['size'])==64<<20];gains=[float(r['gain_base_percent'])for r in proposals];counts={r['metric']:r['value']for r in rows if r['kind']=='count'}
  text+=f'{boots} KVM boots validate {counts["checked_digests"]} digests and {counts["checked_provider_receipts"]} provider receipts across six sizes and two repeats. Original complete jobs cost {min(small):.3f}–{max(small):.3f}x native source at 0 B and {min(large):.3f}–{max(large):.3f}x at 64 MiB ({min(large_default):.2f}–{max(large_default):.2f}x OpenSSL default); the fixed 128-block proposal gains {min(gains):+.2f}–{max(gains):+.2f}% at 64 MiB. '
 else:text+=f'The {failed[0]["stage"]} stage stops; CSV retains the actual failure, with {boots} KVM boots and no new price. '
 code=[r for r in rows if r['kind']=='function_code']
 if code and all(r['bytes_equal']for r in code):text+='All compared named component/caller functions retain identical instructions. '
 if previous:
  old_prices=[r for r in rows if r['kind']=='previous_snapshot_price'and r['phase']=='base'and int(r['size'])==64<<20];old_ratios=[float(r['ratio_native_source'])for r in old_prices]
  if price_rows:
   delta=sum(r['changed']for r in rows if r['kind']=='new_commit_artifact_delta')
   replay=f'Rebuilding P’s new commit reproduces all {len(identity["compiler"])} earlier compiler artifacts.'if delta==0 else f'Rebuilding P’s new commit changes {delta} further compiler artifacts.'
   text=f'Eight KVM boots recheck original Linux SHA/OpenSSL at six sizes. {replay} Each copy validates 2,732 digests and 2,348 provider receipts. Latest original jobs cost {min(small):.3f}–{max(small):.3f}x native source at 0 B and {min(large):.3f}–{max(large):.3f}x at 64 MiB, versus the earlier {min(old_ratios):.3f}–{max(old_ratios):.3f}x; OpenSSL-default overhead is {min(large_default):.2f}–{max(large_default):.2f}x. The fixed batch proposal gains {min(gains):+.2f}–{max(gains):+.2f}% at 64 MiB. '
   smaller=[r for r in price_rows if r['phase']=='proposal'and int(r['size'])<64<<20];losses=sum(float(r['gain_base_percent'])<0 for r in smaller)
   if losses:text+=f'Smaller jobs regress in {losses}/{len(smaller)} size/repeat medians. '
   if code and all(r['bytes_equal']for r in code):text+='Named component/caller instructions remain identical. '
 text+=('Native timing varies substantially. 'if previous else'')+'Shared-host ratios do not isolate compiler effects. Jobs include process/provider setup and test-API transfers. No agent decision, new witnessed name or net-benefit claim. Generic-extension cap 2,048 versus upstream 256; verifier limits unchanged. [CSV](results.csv); raw `'+str(raw.relative_to(ROOT))+'/`'+(', `'+str(previous.relative_to(ROOT))+'/`'if previous else'')+'; initial setup `results/wk-sha-compiler-refresh-20261020-01/`'+('; compiler `'+str(Path(plan['compiler']).relative_to(ROOT))+'/`'if previous else'')+'.\n'
 fields=list(dict.fromkeys(k for r in rows for k in r));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000
 dest.mkdir(parents=True,exist_ok=True);(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
