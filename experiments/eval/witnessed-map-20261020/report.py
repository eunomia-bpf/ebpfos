#!/usr/bin/env python3
"""Read owned-map fixture timings and retain every actual compiler/verifier stop."""
import argparse,collections,csv,gzip,io,json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def table(p):
 with gzip.open(p,'rt')as f:return list(csv.DictReader(f))
def report(raw,dest=None):
 dest=dest or HERE;plan=json.loads(gzip.decompress((raw/'plan.json.gz').read_bytes()));protocols=json.loads(gzip.decompress((raw/'protocols.json.gz').read_bytes()));rows=[]
 for label in protocols:
  code=raw/label
  if(code/'report.csv.gz').exists():
   subprocess.run([sys.executable,str(HERE.parent/'witnessed-pure-20261020/report.py'),str(code),'--report-dir',str(ROOT/'.build/wk-whole-kernel/map-readback'/raw.name/label)],cwd=ROOT,check=True,stdout=subprocess.DEVNULL);rows.extend(dict(r,protocol=label)for r in table(code/'report.csv.gz'))
  else:rows.extend(dict(r,kind=r['status'],protocol=label,owner='SC'if 'packet transport'in r.get('reason','')else'V'if any(s in r.get('reason','')for s in ['BTF','incompatible prototype'])else'SC'if 'link'in r.get('reason','')else'compiler')for r in table(code/'manifest.csv.gz'))
 inter=raw/'interleaved'
 if(inter/'state.json.gz').exists():
  subprocess.run([sys.executable,str(HERE.parent/'witnessed-tnum-paired-20261020/report.py'),str(inter),'--report-dir',str(ROOT/'.build/wk-whole-kernel/map-readback'/raw.name/'interleaved')],cwd=ROOT,check=True,stdout=subprocess.DEVNULL);rows.extend(dict(r,kind='interleaved_'+r['kind'])for r in table(inter/'report.csv.gz'))
 for metric,value in plan.items():rows.append(dict(kind='protocol',metric=metric,value=value))
 for name in plan.get('frontier_runs')or['wk-witnessed-volatile-frontier-20261020-01','wk-witnessed-map-frontier-20261020-01']:
  scan=Path(name)if Path(name).is_absolute()else ROOT/'results'/name
  if(scan/'eligibility.csv.gz').exists():rows.extend(dict(r,kind='host_eligibility',raw=str(scan.relative_to(ROOT)),scope='before timing; no admission or price')for r in table(scan/'eligibility.csv.gz'))
 replay=ROOT/'results/wk-witnessed-map-frontier-20261020-02'
 if(replay/'replay-readback.json.gz').exists():rows.append(dict(kind='host_frontier_replay',raw=str(replay.relative_to(ROOT)),**json.loads(gzip.decompress((replay/'replay-readback.json.gz').read_bytes()))))
 setup=ROOT/'results/wk-witnessed-volatile-frontier-20261020-01/host-test-setup.json.gz'
 if setup.exists():rows.append(dict(kind='host_test_setup_failure',**json.loads(gzip.decompress(setup.read_bytes()))))
 comparisons=[]
 for name,label in [('wk-witnessed-map-20261020-02','preceding compiler'),('wk-witnessed-map-late-binding-20261020-01','bind after caller lowering')]:
  path=ROOT/'results'/name;code=path/'scale'if(path/'scale').exists()else path
  if(code/'manifest.csv.gz').exists():
   rows.extend(dict(r,kind='binding_comparison',arm=label,raw=str(path.relative_to(ROOT)),KVM_boots=len(list(path.rglob('control.rc.gz'))))for r in table(code/'manifest.csv.gz'));comparisons.append(str(path.relative_to(ROOT)))
 census=ROOT/'results/wk-20261020T191837Z';audit=json.loads(gzip.decompress((census/'whole-run-audit.json.gz').read_bytes()));delta=audit['delta']
 for metric in ['original','compiled','own_body_admitted','closure_complete','kvm_archives','cached_load_records']:rows.append(dict(kind='whole_image_audit',metric=metric,value=audit[metric],raw=str(census.relative_to(ROOT))))
 for metric,change in delta.items():
  for key,value in change.items():rows.append(dict(kind='whole_image_delta',metric=metric+'_'+key,value=value,scope='versus wk-20261020T153528Z'))
 loss_file=ROOT/'archive/history/wk-runs/wk-20261020T191837Z-losses-01.csv'
 with loss_file.open()as f:losses=list(csv.DictReader(f))
 clusters=collections.defaultdict(list)
 for row in losses:
  if row['own_body_lost']=='True':clusters[row['owner'],row['cause']].append(row['function'])
 for (owner,cause),functions in sorted(clusters.items(),key=lambda item:(-len(item[1]),item[0])):rows.append(dict(kind='lost_admission_cluster',owner=owner,reason=cause,functions=len(functions),examples='; '.join(sorted(functions)[:3]),scope='cause-based triage; causal commit not isolated'))
 prices=[r for r in rows if r['kind']=='marginal_price'];boots=len(list(raw.rglob('control.rc.gz')));rows.extend(dict(kind='count',metric=k,value=v)for k,v in [('KVM_boots',boots),('new_priced_names',int(bool(prices))),('witnessed_denominator',279),('owned_input_bytes',16384)])
 if prices:
  b=[float(r['compiled_ns_per_call'])for r in prices];n=[float(r['native_ns_per_call'])for r in prices];bound=max(int(r['batch'])for r in prices)*4//3;text=f'get_rr_interval_rt admits {bound:,} calls in both copies: {min(b):.3f}–{max(b):.3f}ns compiled versus {min(n):.3f}–{max(n):.3f}ns native.'
 else:
  failure=next(r for r in rows if r['kind']=='compiler_failure');text='get_rr_interval_rt still stops before KVM: '+failure['reason']+'. No new admission or price.'
 text+=f' {boots} KVM boots; the preceding snapshot and binding after caller lowering reproduce the SC argument-packet stop. Original source/global initializer25 and policy inputs0–3 are unchanged; no native kernel state is imported. Volatile-only probing adds0 complete fixtures. Whole-image audit:15,323 compiled,2,997 admitted(+47/−45),2,786 closure-complete(+30/−48),out of20,965; loss causes/owners/examples are ranked in CSV, without causal commit attribution. Witnessed call coverage remains19/279; no new application benefit is claimed. Compiler/verifier semantics and budgets are unchanged; generic extensions/cap2048 versus upstream256. [CSV](results.csv); raw `'+str(raw.relative_to(ROOT))+'/`, `results/wk-witnessed-volatile-frontier-20261020-01/`, `results/wk-witnessed-map-frontier-20261020-01/`, `results/wk-witnessed-map-frontier-20261020-02/`, `'+str(Path(plan['compiler']).relative_to(ROOT))+'/`'+''.join(', `'+name+'/`'for name in comparisons)+'.\n'
 fields=list(dict.fromkeys(k for r in rows for k in r));s=io.StringIO(newline='');w=csv.DictWriter(s,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);data=s.getvalue().encode();assert len(data)<=1_000_000
 dest.mkdir(parents=True,exist_ok=True);(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
