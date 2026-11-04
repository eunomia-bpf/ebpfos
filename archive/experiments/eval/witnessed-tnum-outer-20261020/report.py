#!/usr/bin/env python3
"""Report transport-inclusive paired burst prices for untimed callers."""
import argparse,csv,gzip,importlib.util,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def report(raw,report_dir=None):
 destination=Path(report_dir)if report_dir else HERE;timing=raw/'timing';state=json.loads(gzip.decompress((timing/'state.json.gz').read_bytes()))
 if not state['complete']:raise ValueError('outer timing incomplete; raw failure retained')
 for copy in [1,2]:
  with gzip.open(timing/f'copy-{copy}/cases.csv.gz','rt')as f:
   if any(int(r['inner_sum_ns'])for r in csv.DictReader(f)):raise ValueError('caller still contains per-request timing')
 spec=importlib.util.spec_from_file_location('outer_paired_base',HERE.parent/'witnessed-tnum-paired-20261020/report.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base);base.report(timing,destination)
 rows=list(csv.DictReader((destination/'results.csv').open()));prior=list(csv.DictReader(io.StringIO(gzip.decompress((raw/'prior-clock.csv.gz').read_bytes()).decode())))
 for r in rows:
  r['zero_call_request_ns']=r.pop('zero_bracket_ns','')
  value=r.pop('inner_ns','')
  if value:r['outer_window_ns']=value
 effects=[r for r in rows if r['kind']=='paired_difference'];prices=[r for r in rows if r['kind']=='call_price'];latest_effect=[r for r in effects if r['arm']=='latest'];controls=[r for r in effects if r['arm']=='older-copy'];clocks=[r for r in rows if r['kind']=='clock_context']
 rows.extend(dict(r,kind='inner_clock_'+r['kind'],evidence='prior per-request timing; same source/compiler snapshots, separate KVM guests')for r in prior if r['kind']in ['call_price','paired_difference','clock_context','count'])
 source=json.loads(gzip.decompress((raw/'source-code-readback.json.gz').read_bytes()));rows.extend(dict(r,kind='source_code_comparison')for r in source)
 for current in effects:
  old=next(r for r in prior if r['kind']=='paired_difference'and r['arm']==current['arm']and r['copy']==current['copy']);rows.append(dict(kind='method_comparison',copy=current['copy'],arm=current['arm'],metric='paired_difference_IQR_width_ns',value=float(current['q75'])-float(current['q25']),inner_clock=float(old['q75'])-float(old['q25']),scope='outer includes transport/control; separate runs under shared host load'))
 span=lambda arm:(min(float(r['ns_per_call'])for r in prices if r['arm']==arm),max(float(r['ns_per_call'])for r in prices if r['arm']==arm));latest=span('latest');older=span('older');native=span('native');ratio=[float(r['ratio'])for r in latest_effect];deltas=[float(r['ns_per_call'])for r in latest_effect];wins=[r['positive_blocks']for r in latest_effect]
 priors=json.loads(gzip.decompress((raw/'prior-runs.json.gz').read_bytes()))if(raw/'prior-runs.json.gz').exists()else[]
 for name in priors:
  path=Path(name);state=json.loads(gzip.decompress((path/'timing/state.json.gz').read_bytes()));clock=list(csv.DictReader(io.StringIO(gzip.decompress((path/'timing/copy-1/clock.csv.gz').read_bytes()).decode())))[0];rows.append(dict(kind='prior_attempt',raw=str(path.relative_to(ROOT)),KVM_boots=state['KVM_boots'],status='timing rejected',reason='clock changed: '+clock['start']+' -> '+clock['end'],scope='compiled programs admitted; no timing from the transient-clock copy accepted'))
 for kind in ['stage','refine']:
  if not(raw/('caller-'+kind+'.csv.gz')).exists():continue
  with gzip.open(raw/('caller-'+kind+'.csv.gz'),'rt')as f:rows.extend(dict(r,kind='caller_'+kind,scope='host compiler diagnostic',owner='P'if r.get('last_pass')=='ebpfos-source-loop-iterators'else'')for r in csv.DictReader(f))
 fields=list(dict.fromkeys(k for r in rows for k in r));s=io.StringIO(newline='');writer=csv.DictWriter(s,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=s.getvalue().encode()
 if len(data)>1_000_000:raise ValueError('CSV exceeds1MB')
 diagnostic='; caller 48→83 slots first differs at P’s source-loop-iterators pass'if any(r['kind']=='caller_refine'for r in rows)else''
 names='/'.join(r['selected']for r in clocks);text=(f'Untimed tnum_step callers, outer {names} burst timing: latest {latest[0]:.3f}–{latest[1]:.3f}ns, earlier {older[0]:.3f}–{older[1]:.3f}ns, native {native[0]:.3f}–{native[1]:.3f}ns per call; latest/earlier ratios {ratio[0]:.3f}x/{ratio[1]:.3f}x. Paired latest−earlier differences {min(deltas):.3f}–{max(deltas):.3f}ns ({wins[0]}/48,{wins[1]}/48 positive blocks); identical-copy IQR bounds {min(float(r["q25"])for r in controls):.3f} to {max(float(r["q75"])for r in controls):.3f}ns. Two KVM guests check 6,291,456 requests/1,024 boundaries; six stock-JIT source calls remain. Caller timer reads are omitted; Linux IR and source bodies stay unchanged (80 slots){diagnostic}. Paired 64−16-call estimates include recipe/loop/sum and varying test-API/control cost; shared-host effects remain. Coverage 18/279; generic extensions/cap 2048 versus upstream 256, budgets unchanged. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`'+(' and earlier '+', '.join('`'+str(Path(n).relative_to(ROOT))+'/`'for n in priors)if priors else '')+'.\n')
 destination.mkdir(parents=True,exist_ok=True);(destination/'analysis.md').write_text(text);(destination/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
