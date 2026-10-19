"""Check the actual keep/rollback decision and every future application job."""
from pathlib import Path
import gzip,json,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(HERE))
from runtime.measurement import table,table_rows,rows
from report import report
from replay import check
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from publication import locked,submit_locked

def main():
 state=json.loads((ROOT/'.build/wk-whole-kernel/minisign-current.json').read_text());raw=Path(state['raw'])/'deployment';out=HERE/'deployment'
 result=report(raw,out);assert result['keeps']==0
 with zipfile.ZipFile(raw/'readers.zip','w',zipfile.ZIP_DEFLATED)as z:
  z.writestr('repository/runtime/__init__.py','')
  for name in ['runtime/measurement.py','runtime/kernel_switch.py','runtime/transactions.py','experiments/eval/minisign-transfer-20261019/report.py']:z.write(ROOT/name,'repository/'+name)
 checks=check(raw,out);table(out,'packed-replay',checks)
 future=[]
 for label in ['counted','priced']:
  jobs=rows(raw/'kvm'/label/'measurement-jobs.csv.gz');f=[r for r in jobs if r['round']=='4'];assert len(f)==256
  assert all(r['linked']=='0'and r['variant']=='native'and r['exit_status']=='0'for r in f)
  pop=[r for r in table_rows(out,'engagement')if r['job']in {r['job']for r in f}]if label=='counted'else []
  assert all(r['timed_child_calls']=='0'and r['readback_child_calls']=='0'and r['wrapper_calls']=='0'for r in pop)
  future.append(dict(boot=label,jobs=256,variant='native',linked_jobs=0,command_failures=0,compiled_calls=0 if label=='counted'else'not measured',scope='actual future signing jobs after shared-controller rollback;counted control separate frompricing'))
 table(out,'future',future)
 initial=[];initialraw=Path(state['raw'])/'deployment-initial'
 for label in ['counted','priced']:
  b=initialraw/'kvm'/label;d=rows(b/'measurement-decision.csv.gz')[0];jobs=rows(b/'measurement-jobs.csv.gz')
  assert len(jobs)==356 and all(r['exit_status']=='0'for r in jobs)
  assert d['keep']=='0'and len([r for r in jobs if r['round']=='4'and r['variant']=='native'and r['linked']=='0'])==256
  initial.append(dict(boot=label,jobs=356,controller_rc=gzip.decompress((b/'controller.rc.gz').read_bytes()).decode().strip(),recorded_observed=d['observed'],expected_observed=int(label=='counted'),keep=0,future_native_jobs=256,guest_round_ns=rows(b/'measurement-summary.csv.gz')[0]['round_ns'],scope='initial counted decision omittedRT_MEASURE_OBSERVED;common reader refused;both actual pilots retained andcharged,not pooled withpriced final result'))
 table(out,'initial-attempts',initial)
 decisions=table_rows(out,'measurement-decisions');d=next(r for r in decisions if r['arm']=='priced')
 analysis=f'''# Packaged minisign deployment: measured rejection and live rollback

Raw: `{raw.relative_to(ROOT)}/`; initial pilots: `{initialraw.relative_to(ROOT)}/`. The agent offers the previously compiled cap64 memory policy for unchanged packaged minisign signing, using the same common verifier, entry selection and measurement service. This is an application-deployment proposal reusing a source variant; it adds no new source target, compiler policy variant or linked name.

The fixed horizon is **256 future signing jobs**, with at least 5% median gain and 75% of 16 qualifying wins required before payback. The priced decision measures **{100*float(d['median_gain']):+.3f}% complete-harness job gain**, **{d['wins']}/16 wins**, and **{int(d['projected_credit_ns'])/1e9:.6f} s projected credit** against **{int(d['charged_cost_ns'])/1e9:.3f} s charged measured cost**. It **rejects the deployment and restores native**. [Actual decision](measurement-decisions.csv), [every matched qualification pair](measurement-contrasts.csv), [actual future jobs](future.csv).

Both final KVM boots complete 100 qualification jobs and 256 future jobs each. All **512 actual future jobs run natively**, with zero compiled target observations in the counted control. All 5,696 timed minisign commands, 5,696 output verification commands and 712 tamper refusals pass in the final pair. Timing of ordinary application batches, complete validation harness windows, command API wall and complete guest rounds remains separate. The decision uses complete harness windows, while the preceding six-boot transfer reports ordinary command batches as its primary application window. They are not substituted for each other.

The initial counted pilot omitted the shared controller's `RT_MEASURE_OBSERVED=1` decision label despite loading its actual observer. The unchanged common reader rejects that mismatch. Both original pilots, their refusal log, real decisions and 512 native future jobs remain raw. The corrected final pair supplies the explicit observed flag; no recorded row is relabeled and no reader check is relaxed. [Initial attempts](initial-attempts.csv). Charged known cost includes **all six transfer guest rounds and both initial pilot guest rounds**; current qualification is added by the controller. Host package/client preparation, VM transport and agent wall are excluded, so this is a measured cost lower bound, not total experiment profit. The original memory bootstrap remains separately unamortized. [Fixed cost input](known-cost.csv).

Both final bodies freshly verify, bind at the real native entry, select as retained versions and restore the original bytes. The source object, global service, kernel image aa8331b8475b and limits remain those of the parent study: 4 CPUs, 4096 MiB, unchanged 1M instruction budget and inherited 2,048-subprogram cap versus upstream 256. Private per-process helper selection, source-equivalent/all-eBPF closure, isolated binding price and uninstrumented global pause remain open. The separate counted arm is excluded from application pricing.

All **{len(checks)} primary tables** replay byte-identically from two original packed outputs with no compiler or KVM call. [Replay](packed-replay.csv). Together with the preceding six-boot study and two retained pilots, this work has ten actual KVM boots; it reports one bounded failed application-deployment decision, not an additional successful agent loop.
'''
 with locked(ROOT)as phase:
  (out/'analysis.md').write_text(analysis)
  submit_locked(ROOT,phase,[str(p.relative_to(ROOT))for p in [*out.iterdir(),HERE/'deployment.py',Path(__file__),HERE/'report.py']if p.is_file()],note='WK actual packaged-minisign deployment rejects atfixed256-job horizon;both final boots run256 future jobs natively,zero counted target calls after rollback. Two mislabeled counted-decision pilots retained andcharged;unchanged common reader refused,explicit observed flag fixes launch. No new source variant,keep orlinked name.')
 print(json.dumps(dict(result=result,decision=d,primary_tables=len(checks))),flush=True)

if __name__=='__main__':main()
