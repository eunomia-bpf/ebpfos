"""Freeze execution readers and queue the verified shared-runtime change."""
from pathlib import Path
import gzip,hashlib,json,subprocess,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(HERE))
from runtime.measure.measurement import table
from report import report
from replay import check
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'));from publication import locked,submit_locked

def main():
 state_path=ROOT/'.build/wk-whole-kernel/global-resident-current.json';s=json.loads(state_path.read_text());raw,work=Path(s['raw']),Path(s['build'])
 result=report(raw,HERE)
 for label,args in [('host-controls',[sys.executable,'-m','unittest','runtime.tests.test_resident_versions','runtime.tests.test_kernel_switch','runtime.tests.test_kernel_selection','runtime.tests.test_kernel_trace','runtime.tests.test_complete_selection','runtime.tests.test_empty_history','runtime.tests.test_source_handoff']),('protocol-controls',[sys.executable,'experiments/rt-live/test_named_pipeline.py'])]:
  p=subprocess.run(args,cwd=ROOT,capture_output=True);(raw/(label+'.log.gz')).write_bytes(gzip.compress(p.stdout+p.stderr,mtime=0));p.check_returncode()
 # No target or compiled-manager code changes accompany the new host selector.
 previous=ROOT/'results/wk-entry-switch-kfunc-20261019T023516Z/consumed-inputs.zip'
 with zipfile.ZipFile(previous)as z:
  old=work/'previous-untimed.o';old.write_bytes(z.read('build/untimed-manager.o'))
  for name in ['v0.o','v1.o','fields-v0.tsv','fields-v1.tsv']:assert z.read('build/'+name)==(work/name).read_bytes()
 code=[]
 for tag,path in [('before',old),('after',work/'runtime/function_entries.bpf.o')]:
  out=work/(tag+'.syscall');subprocess.run(['llvm-objcopy-18','--dump-section','syscall='+str(out),str(path)],check=True);code.append(out.read_bytes())
 assert code[0]==code[1]
 table(HERE,'controls',[dict(check='shared timing/transaction/cohort controls',observations=41,result='pass',KVM_calls=0),dict(check='named global/task transcript controls',observations=22,result='pass',KVM_calls=0),dict(check='actual original/proposal objects andauthority unchanged',observations=4,result='byte-identical',KVM_calls=0),dict(check='untimed compiled manager syscall instructions unchanged',observations=len(code[0]),result='byte-identical',KVM_calls=0)])
 with zipfile.ZipFile(raw/'readers.zip','w',zipfile.ZIP_DEFLATED)as z:
  for name in ['runtime/measure/measurement.py','runtime/link/kernel_switch.py','runtime/link/transactions.py','experiments/eval/global-resident-versions/report.py']:z.write(ROOT/name,'repository/'+name)
 replayed=check(raw,HERE);table(HERE,'independent-readback',replayed)
 with zipfile.ZipFile(raw/'derived-build.zip','w',zipfile.ZIP_DEFLATED)as z:
  for p in work.rglob('*'):
   if p.is_file()and not p.is_symlink()and not any(x in p.relative_to(work).parts for x in ['guests','controls','old-control']):z.write(p,str(p.relative_to(work)))
 for p in raw.glob('*.zip'):
  with zipfile.ZipFile(p)as z:assert z.testzip()is None
 table(HERE,'archives',[dict(archive=str(p.relative_to(ROOT)),bytes=p.stat().st_size,CRC='pass',canonical_copies=0)for p in raw.glob('*.zip')])
 table(HERE,'inputs',[dict(name=name,bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())for name,p in [('controller',work/'runtime/controller'),('manager',work/'runtime/function_entries.bpf.o'),('measurement client',work/'measurement/function-measure'),('original body',work/'v0.o'),('proposal body',work/'v1.o')]])
 analysis='''# Select retained verified versions through the global service

Raw: `results/wk-global-resident-20261019T030441Z/`. **Eight real KVM boots: six measurement boots with 600 actual libsodium client jobs, plus two selector-control boots. No new linked names or policy proposals.** All use image `aa8331b8475b57d0676b27329adc333513a81245f5b35337f5c82a2bd6f7ad83`, four CPUs/4096 MiB, unchanged L1 verifier configuration and limits. The same source-derived original/cap64 objects and authority tables from the [completed memory loop](../agent-evolution-memory-20261018/analysis.md) are byte-identical. [Boots](boots.csv), [inputs](inputs.csv), [plans](plan-resident.json), [comparison](comparison.csv).

The global named service previously ignored `candidates`. A real guest with its pushed previous controller offers versions 1 and 2, then requests version 1: it acknowledges success but retains version 2. The updated shared transaction reader refuses this exact old transcript. The new global service resolves explicit candidate numbers only within its already owned, verified versions of that named function; zero, negative, out-of-range, missing or unowned selections remain function refusals. Malformed selectors and selectors combined with a catalog or unlink are rejected. The existing entry journal performs selection and recovery; no verifier, kernel, JIT, code cache or ordinary-call path is added. [Old behavior](old-selector-control.csv), [14 current requests](selector-controls.csv), [entry bytes](control-entry-bytes.csv).

The common measurement client now accepts `resident_versions` for global sessions as it already did for task sessions. Preflight still offers and actually verifies both bodies, then retains the returned logical candidate numbers. Eight subsequent selections use those exact owned versions. The reader checks both candidate bindings and the `resident` outcome stage; it cannot label re-offers as warm selection. Task candidate zero stays valid. Global versions start at one. Forty-one host controls and 22 named global/task transcript controls pass. The compiled manager's 1,216-byte syscall section is unchanged. [Controls](controls.csv).

| Probe-free measure | Catalog re-offer | Retained selection |
|---|---:|---:|
| Warm activation API median, 8 requests | 37.328 ms | 1.421 ms |
| Sum of those 8 requests | 407.028 ms | 12.565 ms |
| Actual target loads, including preflight | 10 | 2 |
| Measurement-client round, 100 jobs and cleanup | 4.439 s | 4.027 s |
| Full application gain against faster native neighbors and unchanged body | 36.781% | 37.366% |

The `full_guest_round_ns` field is the measurement client's interval from before service startup through preflight, all 100 jobs, requests and service close. It excludes host builds, VM boot, transport and proposal generation; it is not a complete agent-round timer. The counted arms independently show 32.853→1.579 ms warm API medians. Both priced arms win all 16 application pairs by at least 5%. These are separate boots with different actual code placement; the small difference between their application gains does **not** establish a speedup caused by retention. The observed full-round reduction is 9.28% in the priced pair; the deterministic saved work is eight target loads and eight manager loads per measured compiled boot. Activation times include IPC, journaling and entry readback, and are **not** isolated switch pauses or ordinary-call costs. The earlier [cold kfunc study](../entry-switch-kfunc/analysis.md) keeps actual kernel spans separate. [Application pairs](application-pairs.csv), [application summary](application-summary.csv), [loads](loads.csv).

The two four-arm analysis views share the same two native boots: their nominal 800 view jobs represent 600 distinct actual jobs, never 800 executions. All 600 actual jobs pass 2,457,600 measured secretbox/open pairs, 1,200 COW checks, 1,800 expected faults, 600 authentication refusals and full cleanup to zero tracked user-page VMAs/locked KB. Two removable-count boots observe 738,800 compiled calls in 80 linked primary jobs and zero in 120 native-phase jobs. All 84 measurement entry-byte checks and seven current selector-control byte checks match real exported targets or restored native bytes. The current controls exercise direct 1→2→1 selection and rollback back to version 2, then unlink/rollback and final native restoration. [Effects](application-effects.csv), [engagement](engagement.csv), [bytes](entry-bytes.csv), [cohort accounting](cohorts.csv).

This product improvement reuses an existing proposal; it is not another agent source-evolution decision or new in-place coverage. Global unlocked-buffer scope remains; private per-process memory selection, binding-only call cost and an uninstrumented whole pause are open. Broader PoC8 remains unaccepted at this point; the original deadline is unchanged.

Every primary table replays byte-identically from the eight original packed guest outputs, with zero compiler/KVM calls. Actual derived inputs, earlier controller, source snapshots and readers are compressed; canonical IR/BTF/images are borrowed. Raw and the owned build remain until exact analysis/key CSV push, followed by retirement and another replay. [Independent readback](independent-readback.csv), [archives](archives.csv).
'''
 with locked(ROOT)as phase:
  (HERE/'analysis.md').write_text(analysis)
  lesson=ROOT/'docs/lessons/performance-attribution.md';lesson.write_text(lesson.read_text()+'\nThe [October19 retained global-version study](../../experiments/eval/global-resident-versions/analysis.md) finds that the old service ignored explicit candidate numbers: a real request for1 kept2 while reporting success. Compare acknowledged bindings with the requested version, not only active names or transition history. The shared global service and transaction reader now enforce that request; actual malformed/unknown requests retain the prior binding and rollback passes. Actual target loads10→2 and warm API37.328→1.421ms distinguish retained selection from catalog re-offer; unchanged manager bytes and actual loaded-body receipts keep this separate from ordinary-call cost. Application gain37.366% in the retained boot does not causally explain its difference from36.781% in another placed-code boot. Raw: `results/wk-global-resident-20261019T030441Z/`.\n')
  status=ROOT/'experiments/wk-whole-kernel/STATUS.md';status.write_text(status.read_text().replace('**Broader PoC8 unaccepted**:','[Retained global selection](../eval/global-resident-versions/analysis.md):8KVM/600 jobs;warm API37.33→1.42ms,actual target loads10→2;37.366% application gain,0new names/proposals. **Broader PoC8 unaccepted**:'))
  paths=[HERE/'analysis.md',*HERE.glob('*.py'),*HERE.glob('*.csv'),*HERE.glob('*.json'),lesson,status]
  paths += [ROOT/name for name in ['runtime/link/host/function_link_service.h','runtime/link/host/function_measure.cpp','runtime/measure/measurement.py','runtime/link/transactions.py','runtime/tests/test_resident_versions.py','runtime/MEASUREMENT.md']]
  submit_locked(ROOT,phase,[str(p.relative_to(ROOT))for p in paths],note='WK implements minimal generic retained-version selection in the shared global service andactual requested-version readback,no waiting for another lane.8 KVM/600 real crypto jobs;old ignored selector reproduced/rejected,new14 request controls pass;warm API37.328→1.421ms,target loads10→2,application gain37.366%.0 new names/proposals;no kernel/verifier/budget orordinary-call change.41 host+22 transcript controls andpacked-output replay pass.')
 s['phase']='eight KVM/600 jobs andselector controls pass;primary replay checked;publication queued';state_path.write_text(json.dumps(s));print(json.dumps(dict(**result,primary_tables=len(replayed))),flush=True)

if __name__=='__main__':main()
