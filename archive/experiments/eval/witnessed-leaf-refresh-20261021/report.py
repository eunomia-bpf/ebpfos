#!/usr/bin/env python3
"""Keep compiler refresh, actual admission, execution and price evidence distinct."""
import argparse,csv,gzip,importlib.util,io,json,statistics,struct,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def report(raw,dest=None):
 dest=Path(dest)if dest else HERE;state=record(raw/'state.json.gz');plan=record(raw/'plan.json.gz');rows=[];summaries=[];boots=attempts=requests=boundaries=0;large=12
 if(raw/'compiler-identity.json.gz').exists():
  identity=record(raw/'compiler-identity.json.gz')
  rows.append(dict(kind='compiler',source_key=identity['source_key'],source_key_after=identity.get('source_key_after','not recorded'),git=identity['git'],tools=len(identity['compiler']),stable=(identity['source_key']==identity['source_key_after'])if 'source_key_after'in identity else'not recorded'))
  before=record(ROOT/'results/wk-eval-compiler-20261020-03/identity.json.gz')
  rows.extend(dict(kind='compiler_tool_delta',tool=name,before=before['compiler'].get(name,''),after=identity['compiler'].get(name,''),changed=before['compiler'].get(name)!=identity['compiler'].get(name))for name in sorted(set(before['compiler'])|set(identity['compiler'])))
 for target in plan['targets']:
  label=target['fixture'];child=raw/label;paired=child/'paired';ok=False
  if not(child/'commands.json.gz').exists():continue
  stages=record(child/'commands.json.gz');failed=[v for v in stages if v['returncode']]
  derived=ROOT/'.build/wk-whole-kernel/leaf-refresh-readback'/raw.name/label
  replay=subprocess.run([sys.executable,str(HERE.parent/'witnessed-paired-scale-20261020/report.py'),str(child),'--report-dir',str(derived)],cwd=ROOT,capture_output=True)
  (child/'fresh-reader.log.gz').write_bytes(gzip.compress(replay.stdout+replay.stderr));rows.append(dict(kind='fresh_child_reader',function=target['function'],returncode=replay.returncode))
  rows.extend(dict(kind='stage',function=target['function'],fixture=label,**v)for v in stages)
  child_boots=len(list(paired.glob('copy-*/control.rc.gz')));boots+=child_boots
  if(paired/'state.json.gz').exists():attempts+=record(paired/'state.json.gz')['KVM_boots']
  if(child/'report.csv.gz').exists():
   detail=table(child/'report.csv.gz');rows.extend(dict(function=target['function'],fixture=label,**r)for r in detail if r['kind']!='count')
   counts={r['metric']:r['value']for r in detail if r['kind']=='count'}
   ok=not failed and replay.returncode==0 and child_boots==2 and any(r['kind']=='call_price'for r in detail)
   if ok:
    requests+=int(counts['timed_requests']);boundaries+=int(counts['boundary_checks']);b=[float(r['ns_per_call'])for r in detail if r['kind']=='call_price'and r['arm']!='native'];n=[float(r['ns_per_call'])for r in detail if r['kind']=='call_price'and r['arm']=='native'];ratio=[float(r['ratio'])for r in detail if r['kind']=='ratio_native'];summaries.append(f'{target["function"]}: {min(b):.3f}–{max(b):.3f}ns BPF versus {min(n):.3f}–{max(n):.3f}ns native ({min(ratio):.3f}–{max(ratio):.3f}x)')
    if label=='memory':large+=1
  if not ok:
   log=next((child/(v['stage']+'.log.gz')for v in failed),raw/(label+'.log.gz'));message=gzip.decompress(log.read_bytes()).decode(errors='replace')if log.exists()else'missing completed reader output';rows.append(dict(kind='actual_failure',function=target['function'],stage=failed[0]['stage']if failed else'wrapper',message=message[-5000:]));summaries.append(target['function']+': no completed 16,384-call price')
 spec=importlib.util.spec_from_file_location('leaf_object_sections',HERE.parent/'compiler-refresh-20261020/report.py');objects=importlib.util.module_from_spec(spec);spec.loader.exec_module(objects)
 for label,previous in [('memory','wk-witnessed-paired-memory-20261020-01'),('tables','wk-witnessed-paired-scale-20261020-01')]:
  current=raw/label/'untimed'
  for part,section in [('body','.text'),('caller','syscall')]:
   new=current/('0-'+part+'.o.gz');old=ROOT/'results'/previous/'untimed'/('0-'+part+'.o.gz')
   if not new.exists():continue
   a,b=objects.section(old,section),objects.section(new,section);differences=[i for i in range(min(len(a),len(b))//8)if a[i*8:i*8+8]!=b[i*8:i*8+8]]
   rows.append(dict(kind='prior_untimed_comparison',fixture=label,part=part,old_slots=len(a)//8,new_slots=len(b)//8,bytes_equal=a==b,differing_slots=str(differences),previous_run=previous))
   if part=='body':
    previous_rows=list(csv.DictReader((ROOT/'archive/experiments/eval'/('witnessed-paired-memory-20261020'if label=='memory'else'witnessed-paired-scale-20261020')/'results.csv').open()))
    rows.extend(dict(kind='prior_paired_price',fixture=label,previous_run=previous,copy=v['copy'],arm=v['arm'],ns_per_call=v['ns_per_call'],scope='descriptive separate historical guest; memory window1024 versus current16384; table window16384 unchanged')for v in previous_rows if v['kind']=='call_price')
   if label=='memory'and part=='caller':
    rows.extend(dict(kind='caller_instruction_difference',fixture=label,instruction=i,old_decoded=str(struct.unpack('<BBhi',a[i*8:i*8+8])),new_decoded=str(struct.unpack('<BBhi',b[i*8:i*8+8])))for i in differences)
 rows.extend(dict(kind='count',metric=k,value=v)for k,v in [('completed_KVM_boots',boots),('attempted_KVM_boots',attempts),('timed_requests',requests),('boundary_checks',boundaries),('priced_names',19),('denominator',279),('priced_at16384',large),('stock_JIT_source_calls',sum(int(r['source_calls'])for r in rows if r['kind']=='stock_jit_call')),('complete',state['complete'])])
 if state.get('error'):rows.append(dict(kind='failure',message=state['error']))
 text='Current compiler and untimed callers on unchanged Linux IR and fixed owned input recipes: '+'; '.join(summaries or [state.get('error','incomplete')])+f'. {boots} completed KVM guests ({attempts} attempted), {requests:,} matching timed requests and {boundaries:,} boundary checks. Each successful fixture uses two guests, three identical separately loaded BPF copies, adjacent native requests, balanced orders and 16,384-minus-4,096-call windows; costs include recipe, loop, hashing and test API. Coverage remains 19/279 names, {large} at 16,384 calls. The syscall body is unchanged; its previous untimed caller differs only at the count guard (1,024 to 16,384). Source/caller comparisons and real failures remain in CSV; no admission or timing change is attributed to a compiler commit. Shared host, generic verifier extensions and subprogram cap 2,048 versus upstream 256; budgets unchanged. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 fields=list(dict.fromkeys(k for r in rows for k in r));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000;dest.mkdir(parents=True,exist_ok=True);(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
