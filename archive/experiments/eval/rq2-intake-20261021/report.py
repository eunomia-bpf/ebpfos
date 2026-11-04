#!/usr/bin/env python3
"""Recheck inherited RQ2 coverage against each separate published protocol extract."""
import argparse,csv,gzip,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];BASE='archive/experiments/eval/overhead/'
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;dest.mkdir(parents=True,exist_ok=True)
 def read(path):return list(csv.DictReader(io.StringIO(gzip.decompress((raw/'extracts'/(path+'.gz')).read_bytes()).decode())))
 coverage=read(BASE+'scale-current-coverage.csv');summary=read(BASE+'scale-current-coverage-summary.csv')[0];scope=read(BASE+'scale-scope-summary.csv')[0];labels=[c.removesuffix('_classes')for c in coverage[0]if c.endswith('_classes')and c!='suspended_matched_classes'];rows=[];matched=set();priced=0
 for label in labels:
  source=BASE+'scale-'+('serio'if label=='narrow_results'else label.replace('_','-'))+'/scale-functions.csv';table={r['function']:r for r in read(source)}
  for row in coverage:
   name=row['function'];count=int(row[label+'_classes']or 0)
   if not count:continue
   actual=table[name];assert count==int(actual['matched_classes']);assert float(row[label+'_native_ns'])==float(actual['native_class_median_ns'])and float(row[label+'_compiled_ns'])==float(actual['compiled_class_median_ns']);matched.add(name);priced+=1
   native=float(actual['native_class_median_ns']);compiled=float(actual['compiled_class_median_ns']);rows.append(dict(kind='inherited_body_price',protocol=label,function=name,matched_classes=count,native_ns=native,compiled_ns=compiled,ratio_native=compiled/native if native else'',source=source,scope='traced inclusive body/callee spans; equal-weight matched input-class medians; entry binding excluded; pointer NULL state generally matched, mutable objects/history not equated'))
  source=BASE+'scale-'+('serio'if label=='narrow_results'else label.replace('_','-'))+'/scale-workload-ratios.csv'
  for row in read(source):
   if row['observation']!='plain':continue
   native=float(row['native_median_ns']);compiled=float(row['compiled_median_ns']);assert abs(float(row['ratio'])-compiled/native)<1e-10
   rows.append(dict(kind='inherited_probe_free_workload',protocol=label,workload=row['job'],repeat=row['repeat'],native_ns=native,compiled_ns=compiled,ratio_native=row['ratio'],native_samples=row['native_windows'],compiled_samples=row['compiled_windows'],source=source,scope='separate native Linux and partial-compiled boots on same L1 image; original compiled algorithm, no call probes; not a complete compiled kernel'))
 assert len(coverage)==int(summary['requested'])==279;assert len(matched)==sum(int(r['input_matched'])for r in coverage)==int(summary['input_matched'])==229
 assert sum(int(r['compiled_sampled'])for r in coverage)==int(summary['compiled_sampled'])==233;assert sum(int(r['active'])for r in coverage)==int(summary['active'])==235
 for row in coverage:rows.append(dict(kind='name_coverage',function=row['function'],module=row['module'],status=row['status'],active=row['active'],sampled=row['compiled_sampled'],body_matched=row['input_matched'],suspended_classes=row['suspended_matched_classes'],source=BASE+'scale-current-coverage.csv'))
 stops=read(BASE+'scale-current-stops.csv');unpriced={r['function']for r in coverage if r['input_matched']=='0'};assert len(unpriced)==50 and{r['function']for r in stops}==unpriced
 for row in stops:rows.append(dict(kind='remaining_stop',function=row['function'],protocol=row['protocol'],status=row['coverage_status'],stage=row['preparation_stage'],message=row['preparation_reason'],load_errnos=row['load_errnos'],observer_errnos=row['observer_errnos'],source=BASE+'scale-current-stops.csv'))
 current='archive/experiments/eval/witnessed-compiler-refresh-20261021/results.csv';wk=read(current);outcomes=[r for r in wk if r['kind']=='function_outcome'];assert len(outcomes)==20 and all(r['paired_complete']=='True'for r in outcomes)
 for row in wk:
  if row['kind']in ['call_price','function_outcome']:
   rows.append(dict(kind='controlled_'+row['kind'],function=row['function'],arm=row['arm'],copy=row['copy'],ns_per_call=row['ns_per_call'],status=row['status'],source=current,scope='separate controlled WK fixture; 16384-call request windows include input preparation/loop/hash/test API; price is not comparable with traced body spans'))
 if(raw/'prior-intake-failure.json.gz').exists():rows.append(dict(kind='prior_intake_failure',**json.loads(gzip.decompress((raw/'prior-intake-failure.json.gz').read_bytes()))))
 if(raw/'primary-raw-readback.json.gz').exists():
  replay=json.loads(gzip.decompress((raw/'primary-raw-readback.json.gz').read_bytes()));assert len(replay['tables'])==15 and all(r['byte_identical']for r in replay['tables']);rows.extend(dict(kind='primary_raw_replay',**r,source=replay['source'])for r in replay['tables'])
 if(raw/'compiler-delta-intake.json.gz').exists():
  change=json.loads(gzip.decompress((raw/'compiler-delta-intake.json.gz').read_bytes()));rows.extend(dict(kind='compiler_delta_intake',function=r['name'],status=r['after'],message=r['detail'],source=change['source'])for r in change['rows'])
 counts=dict(requested=279,inherited_body_matched=229,inherited_suspended_only=int(summary['suspended_only_matched']),inherited_sampled=233,inherited_active=235,unpriced=50,controlled_fixture_names=20,controlled_overlap_with_inherited_body_names=len(matched&{r['function']for r in outcomes}),inherited_protocols=len(labels),inherited_function_protocol_prices=priced,new_KVM_boots=0)
 for key,value in counts.items():rows.append(dict(kind='count',metric=key,value=value))
 text=f'WK takes over U RQ2 with 229/279 witnessed names having matched traced body classes, two further names matched only across suspension, 233 sampled and 235 active across separate images/replacement sets. This reader rechecks {priced} function/protocol prices against {len(labels)} published protocol extracts and preserves probe-free whole-workload ratios separately; all 50 body-unpriced names retain their recorded stops. Primary raw replay regenerates 15 tables byte-identically. The 20 WK controlled call fixtures stay a separate measurement method: traced spans include body/callees and observer effects but exclude entry binding, while controlled request windows include preparation/loop/hash/test API. Pointer NULL state generally matches; mutable kernel objects/history are not equated. No pooled price, added coverage or new KVM run; this is an extract rejoin, with upstream raw retained by the cited analyses. Historical generic verifier extensions/cap2,048 versus upstream256 remain; whole compiled-kernel overhead is unmeasured. [CSV](results.csv); raw snapshot `{raw.relative_to(ROOT)}/`.\n'
 fields=list(dict.fromkeys(k for r in rows for k in r));s=io.StringIO(newline='');writer=csv.DictWriter(s,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=s.getvalue().encode();assert len(data)<=1_000_000;(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,data in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(data))
 print(text)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
