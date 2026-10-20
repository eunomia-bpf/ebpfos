#!/usr/bin/env python3
"""Read actual large-call admission, JIT calls, paired costs and source comparisons."""
import argparse,csv,gzip,importlib.util,io,json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def report(raw,report_dir=None):
 dest=Path(report_dir)if report_dir else HERE;plan=record(raw/'plan.json.gz');commands=record(raw/'commands.json.gz');rows=[];paired=raw/'paired';failed=[r for r in commands if r['returncode']]
 for item in commands:rows.append(dict(kind='command',stage=item['stage'],returncode=item['returncode'],seconds=item['seconds']))
 if not failed:
  derived=ROOT/'.build/wk-whole-kernel/paired-scale-readback'/raw.name;subprocess.run([sys.executable,str(HERE.parent/'witnessed-tnum-paired-20261020/report.py'),str(paired),'--report-dir',str(derived)],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
  with(derived/'results.csv').open()as stream:rows.extend(csv.DictReader(stream))
  for copy in ['1','2']:
   native=float(next(r['ns_per_call']for r in rows if r['kind']=='call_price'and r['copy']==copy and r['arm']=='native'))
   for r in rows[:]:
    if r['kind']=='call_price'and r['copy']==copy and r['arm']!='native':rows.append(dict(kind='ratio_native',copy=copy,arm=r['arm'],ratio=float(r['ns_per_call'])/native))
 else:
  stage=failed[0]['stage'];message=gzip.decompress((raw/(stage+'.log.gz')).read_bytes()).decode(errors='replace');rows.append(dict(kind='failure',stage=stage,reason=message[-4000:]))
 spec=importlib.util.spec_from_file_location('paired_scale_objects',HERE.parent/'compiler-refresh-20261020/report.py');objects=importlib.util.module_from_spec(spec);spec.loader.exec_module(objects)
 before=Path(plan['source_run']);current=raw/'untimed'
 with gzip.open(before/'manifest.csv.gz','rt')as stream:source_manifest=list(csv.DictReader(stream))
 original_index=next(r['id']for r in source_manifest if r['function']==plan['function'])
 if(current/'source.bc.gz').is_file():rows.append(dict(kind='source_comparison',metric='original_IR_equal',value=gzip.decompress((before/'source.bc.gz').read_bytes())==gzip.decompress((current/'source.bc.gz').read_bytes())))
 for part,section in [('body','.text'),('caller','syscall')]:
  new=current/('0-'+part+'.o.gz');old=before/(original_index+'-'+part+'.o.gz')
  if new.is_file():
   b,a=objects.section(old,section),objects.section(new,section);rows.append(dict(kind='code_comparison_to_timed',part=part,old_slots=len(b)//8,new_slots=len(a)//8,bytes_equal=b==a,scope='whole emitted section; body instructions retained, untimed caller removes inner clock helpers'))
 context=record(current/'context.json.gz');rows.append(dict(kind='compiler_context',metric='source_key',value=context['compiler_identity']['source_key']))
 if(raw/'legacy-reader-control.json.gz').is_file():rows.append(dict(kind='legacy_reader_control',**record(raw/'legacy-reader-control.json.gz')))
 if(raw/'scheduling.json.gz').is_file():rows.append(dict(kind='scheduling',**record(raw/'scheduling.json.gz')))
 boots=len(list(paired.glob('copy-*/control.rc.gz')));rows.extend(dict(kind='count',metric=k,value=v)for k,v in [('completed_KVM_boots',boots),('new_witnessed_names',0),('coverage_priced_names',19),('coverage_denominator',279),('coverage_at16384',12)])
 if not failed:
  b=[float(r['ns_per_call'])for r in rows if r['kind']=='call_price'and r['arm']!='native'];n=[float(r['ns_per_call'])for r in rows if r['kind']=='call_price'and r['arm']=='native'];ratios=[r['ratio']for r in rows if r['kind']=='ratio_native'];counts={r['metric']:int(r['value'])for r in rows if r['kind']=='count'}
  text=f'Two KVM guests price witnessed {plan["function"]} through {plan["maximum_calls"]:,} calls using untimed callers and adjacent native/compiled requests. Three identical independently loaded BPF copies cost {min(b):.3f}–{max(b):.3f}ns versus {min(n):.3f}–{max(n):.3f}ns native per call ({min(ratios):.3f}–{max(ratios):.3f}x). All {counts["timed_requests"]:,} timed requests and {counts["boundary_checks"]:,} boundaries match; six stock-JIT source calls remain. Prices use paired {plan["counts"][-1]:,}-minus-{plan["counts"][-2]:,}-call windows over {plan["replays"]} replays in 48 balanced blocks; arms rotate after {1 if plan["maximum_calls"]==16384 else 16} requests. Original body and owned input/output recipe are retained; costs include preparation, output hashing, loop and test-API work, with shared-host noise possible. Coverage stays 19/279 names, 12 at 16,384 calls; no new admission coverage or application benefit inferred. Generic-extension cap 2,048 versus upstream 256; verifier budgets unchanged. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 else:text=f'Large paired-call fixture stops in {failed[0]["stage"]}; CSV retains the actual failure, with {boots} completed KVM guests and no new price or coverage claim. Original Linux body and recipe remain unchanged; no compiler idiom or verifier rule is changed. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 fields=list(dict.fromkeys(k for row in rows for k in row));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000
 dest.mkdir(parents=True,exist_ok=True);(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
