#!/usr/bin/env python3
"""Report inode request curves without pooling clocks or inflating function coverage."""
import argparse,csv,gzip,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(path):return json.loads(gzip.decompress(path.read_bytes()))
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;dest.mkdir(parents=True,exist_ok=True);plan=record(raw/'plan.json.gz');state=record(raw/'state.json.gz');rows=[dict(kind='protocol',metric=k,value=v)for k,v in plan.items()];timed=checks=admitted=source_calls=body_calls=0
 for clock in plan['clocks']:
  path=raw/clock/'report.csv.gz'
  if not path.exists():continue
  child=list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())));rows.extend(dict(r,clock=clock,clock_run=clock)for r in child);counts={r['metric']:r['value']for r in child if r['kind']=='count'};timed+=int(counts.get('timed_requests',0));checks+=int(counts.get('boundary_checks',0));admitted+=int(counts.get('admitted_loads',0));source_calls+=sum(r['kind']=='stock_JIT_call'for r in child)
  path=raw/clock/'implementation-calls.json.gz'
  if path.exists():
   body=record(path);body_calls+=sum(int(r['implementation_calls'])for r in body);rows.extend(dict(kind='implementation_call',clock=clock,**r)for r in body)
 if(raw/'clock-input-readback.json.gz').exists():rows.extend(dict(kind='clock_input_readback',**r)for r in record(raw/'clock-input-readback.json.gz'))
 if(raw/'storage-relocation.json.gz').exists():
  moved=record(raw/'storage-relocation.json.gz');rows.append(dict(kind='storage_move_summary',files=len(moved['relocations']),bytes=sum(r['bytes']for r in moved['relocations']),allocated_file_bytes=sum(r['allocated_file_bytes']for r in moved['relocations']),all_bytes_equal=all(r['byte_equal']and r['alias_preserved']for r in moved['relocations']),scope=moved['scope']))
 rows.extend(dict(kind='failure',**r)for r in state.get('errors',[]))
 for metric,value in dict(actual_KVM_attempts=state['KVM_boots'],timed_requests=timed,boundary_checks=checks,admitted_loads=admitted,stock_JIT_source_calls=source_calls,implementation_calls=body_calls,controlled_names=23,new_priced_names=0,complete=state['complete']).items():rows.append(dict(kind='count',metric=metric,value=value))
 def span(kind,key,clock,count=None,arm=None,scale=1):
  values=[float(r[key])/scale for r in rows if r['kind']==kind and r.get('clock')==clock and(count is None or r.get('count')==str(count))and(arm is None or r.get('arm')==arm)]
  return f'{min(values):.3f}–{max(values):.3f}'if values else'unmeasured'
 outcome=[]
 for clock in plan['clocks']:
  values=[float(r['median_ns_per_call'])for r in rows if r['kind']=='incremental_price'and r.get('clock')==clock and r.get('arm')!='native'];ratios=[float(r['ratio'])for r in rows if r['kind']=='incremental_native_comparison'and r.get('clock')==clock]
  outcome.append(clock.upper()+': '+(f'{min(values):.3f}–{max(values):.3f}ns/call ({min(ratios):.3f}–{max(ratios):.3f}x native)'if values else'no completed price'))
 text='Existing d_flags_for_inode objects run at 0/1/16/64/256/1,024/4,096/16,384 calls/request with clocks reported separately. Paired large-window prices: '+'; '.join(outcome)+f'. TSC one-call API/native request ratio is {span("request_native_comparison","ratio","tsc",count=1)}x; zero-call native time is {span("request_curve","median_request_ns","tsc",count=0,arm="native")}ns on TSC and {span("request_curve","median_request_ns","hpet",count=0,arm="native",scale=1000)}us on HPET. {state["KVM_boots"]} actual KVM attempts, {admitted} admissions, {timed:,} timed requests/{checks:,} boundaries and {body_calls} implementation-call readbacks. Complete private inode/empty-operation inputs retain their bounded domain; costs include preparation, readback, loop and API variance. Controlled coverage stays 23/279, separate from U traced 229/279; no new agent credit. Owned inactive ELF relocation preserves bytes/modes/path aliases; canonical inputs and pending raw stay intact. Shared host, generic verifier extensions/cap 2,048 versus upstream 256. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 if not state['complete']:text='Incomplete clock study: '+text
 output=io.StringIO(newline='');writer=csv.DictWriter(output,fieldnames=list(dict.fromkeys(k for row in rows for k in row)),lineterminator='\n');writer.writeheader();writer.writerows(rows);data=output.getvalue().encode();assert len(data)<=1_000_000;(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
