"""Freeze readers, independently replay outputs, and publish the bounded result."""
from pathlib import Path
import gzip,json,subprocess,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(HERE))
from report import report
from replay import check
from runtime.measure.measurement import table,table_rows
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'))
from publication import locked,submit_locked

def main():
 state_path=ROOT/'.build/wk-whole-kernel/entry-switch-kfunc-current.json';s=json.loads(state_path.read_text());raw,work=Path(s['raw']),Path(s['build'])
 result=report(raw,HERE)
 names=['runtime.tests.test_kernel_switch','runtime.tests.test_kernel_selection','runtime.tests.test_kernel_trace','runtime.tests.test_batch_empty_selection','runtime.tests.test_batch_report','runtime.tests.test_source_handoff']
 p=subprocess.run([sys.executable,'-m','unittest',*names],cwd=ROOT,capture_output=True);(raw/'shared-controls.log.gz').write_bytes(gzip.compress(p.stdout+p.stderr,mtime=0));p.check_returncode()
 controls=table_rows(HERE,'controls');controls.append(dict(check='shared timing/cohort/handoff controls',bytes=0,result='42 pass',KVM_calls=0));table(HERE,'controls',controls)
 with zipfile.ZipFile(raw/'reader-inputs.zip','w',zipfile.ZIP_DEFLATED)as z:
  for n in ['runtime/measure/measurement.py','runtime/link/kernel_switch.py','experiments/eval/entry-switch-kfunc/report.py']:
   z.write(ROOT/n,'repository/'+n)
 replayed=check(raw,HERE);table(HERE,'independent-readback',replayed)
 # Actual compiled controller/manager/source are already compressed in consumed
 # inputs. Preserve build recipes, earlier refusal and source separately.
 with zipfile.ZipFile(raw/'build-inputs.zip','w',zipfile.ZIP_DEFLATED)as z:
  for p in work.rglob('*'):
   if p.is_file()and not p.is_symlink()and 'guests'not in p.relative_to(work).parts:z.write(p,str(p.relative_to(work)))
 for path in [raw/'consumed-inputs.zip',raw/'reader-inputs.zip',raw/'build-inputs.zip',raw/'build-attempt-1-source.zip']:
  with zipfile.ZipFile(path)as z:assert z.testzip()is None
 table(HERE,'archives',[dict(archive=str(p.relative_to(ROOT)),bytes=p.stat().st_size,CRC='pass',canonical_copies=0)for p in raw.glob('*.zip')])
 compiler=subprocess.check_output(['clang-18','--version'],text=True).splitlines()[0]
 table(HERE,'tools',[dict(tool='manager/controller compiler',identity=compiler),dict(tool='guest verifier',identity='L1 aa8331b8475b57d0676b27329adc333513a81245f5b35337f5c82a2bd6f7ad83;unchanged1M instruction budget/inherited2048 subprogram cap versus upstream256'),dict(tool='memory bodies',identity='exact original/cap64 objects from pushed memory loop;not freshly changed by this timing study')])
 analysis='''# Cold switch cost and application benefit

Raw: `results/wk-entry-switch-kfunc-20261019T023516Z/`. **Six real KVM boots, 600 libsodium client jobs, 0 new linked names and no new agent decision.** Every boot uses image `aa8331b8475b57d0676b27329adc333513a81245f5b35337f5c82a2bd6f7ad83`, four CPUs and 4096 MiB, with the same verifier configuration and limits. The actual original/cap64 memory bodies come from the [bounded global agent loop](../agent-evolution-memory-20261018/analysis.md). The real client and all clocks match the preceding [stock trace study](../entry-switch-trace/analysis.md). [Boots](boots.csv), [inputs](inputs.csv), [tools](tools.csv), [plan](plan.json).

The shared compiled manager optionally brackets `bpf_ebpfos_function_entries_switch` with `bpf_ktime_get_ns`. A cold map records operands, result and sequence; the named host service reads it around the acknowledged request. The preceding state query and subsequent recovery attempt are outside the bracket. No kernel, verifier or ordinary-call instrumentation changes. Without the flag, the actual 1,216-byte syscall section is byte-identical to the previous manager. All 42 shared timing, cohort and handoff controls pass. The first controller build missed existing batch callers when adding the timing stream; its failure and source remain compressed. An optional stream repairs that interface. [Controls](controls.csv).

| Measurement | Timed boot 0 | Timed boot 1 |
|---|---:|---:|
| Publication kfunc, 10 samples, median | 1.686 ms | 1.374 ms |
| Restoration kfunc, 10 samples, median | 109.244 ms | 83.376 ms |
| Shutdown native no-op, one sample | 430 ns | 240 ns |
| Adjacent clock reads, publish/restore medians | 65/40 ns | 35/30 ns |
| Full publication API, 10 samples, median | 37.149 ms | 32.915 ms |

All 42 fresh observations agree with requested operands and kernel/control results; each manager's sequence is contiguous. Forty switch spans fit inside their unique client command windows; the two final shutdown no-ops follow those commands. Restoration ranges are 23.419–229.284 ms and 24.511–175.474 ms. Clock controls are reported separately and never subtracted. The kfunc includes its own checks, draining, patching and possible descheduling. **It is not an isolated global pause or binding-only cost.** API wall also includes catalog re-offer, verification, materialization, IPC and journaling: this service reloads each offered version, so these are not warm-selection costs. Restore/native-noop API populations are mixed. [Kernel costs](measurement-kernel-switch-costs.csv), [command costs](measurement-command-costs.csv), [containment](contained-switches.csv). Prior boots' 3.5–3.9 µs common stopper medians describe a separate instrumented interval; subtracting them cannot isolate drain time.

The **untimed, probe-free priced arm** retains **35.6675% lower complete application wall**, with 16/16 pairs at least 5% better than both faster native neighbors and unchanged compiled code. Native-only sham gains are −1.0513% and −4.1634%, with 1/16 and 0/16 wins. Timed/counting arms remain controls. All 600 jobs complete 4,096 measured secretbox/open pairs: 2,457,600 pairs, 1,200 COW checks, 1,800 expected fault checks and 600 authentication refusals. Every cleanup leaves zero tracked user-page VMAs and locked KB. Removable counters observe 369,400 compiled calls across 40 linked primary jobs and zero across 60 native-phase jobs. All 84 entry-byte checks match the actual compiled export or restored native bytes; all 80 retained load attempts return zero. [Application pairs](application-pairs.csv), [summary](application-summary.csv), [effects](application-effects.csv), [engagement](engagement.csv), [entry checks](entry-bytes.csv), [loads](load-attempts.csv).

This remains global activation with explicitly unlocked buffers. It adds no kept proposal, source-equivalence proof or per-process memory demonstration. Binding-only ordinary-call cost and an uninstrumented whole switch pause remain open. Broader PoC8 is unaccepted; the fixed deadline remains 03:26 UTC. [Research-question scopes](research-questions.csv).

The archived reader reproduces all **16 primary CSVs byte-identically** from original packed guest outputs, with zero compiler/KVM calls. Actual derived inputs, failed source, build recipes and readers are compressed. Canonical IR/BTF/images are borrowed. Raw remains until the exact analysis and key CSVs are pushed. [Readback](independent-readback.csv), [archives](archives.csv).
'''
 analysis+='\nPrimary replay tables: '+str(len(replayed))+'.\n'
 analysis+='\nThe updated optional reader also replays the preceding real RAW-clock memory loop: eight tables and 21,308 rows retain identical execution fields. Only two previously corrected human-readable scope labels differ. No optional timing observations are invented for an untimed old manager; no compiler or KVM calls are made. [Legacy compatibility](legacy-compatibility.csv).\n'
 with locked(ROOT)as phase:
  (HERE/'analysis.md').write_text(analysis)
  status=ROOT/'experiments/wk-whole-kernel/STATUS.md';text=status.read_text();needle='Broader PoC8 unaccepted;binding price/private per-process path open.'
  text=text.replace(needle,'[Cold kfunc](../eval/entry-switch-kfunc/analysis.md):6KVM/600 jobs,35.668% priced gain;publish1.37–1.69ms/restore83.38–109.24ms medians,not isolated pause. Broader PoC8 unaccepted;binding price/private per-process path open.')
  status.write_text(text)
  lesson=ROOT/'docs/lessons/performance-attribution.md'
  lesson.write_text(lesson.read_text()+'\nThe [October19 cold kfunc follow-up/CSVs](../../experiments/eval/entry-switch-kfunc/analysis.md) keeps publication(1.37–1.69ms),restoration(83.38–109.24ms),native no-op(240/430ns) andAPI walls separate. Forty command-associated spans plus2 shutdown no-ops come from actual optional manager clocks;no clock-control subtraction. Restore/native-noop API mixtures cannot stand infor an all-restore population. The kfunc includes drains anddescheduling;neither it norAPIwall is a global pause. Do not subtract prior boots\' stopper medians to fabricate a drain price. A separate untimed arm still gains35.668% on600 total real-library jobs;this adds0 links oragent decisions. Raw: `results/wk-entry-switch-kfunc-20261019T023516Z/`.\n')
  paths=[HERE/'analysis.md',*HERE.glob('*.py'),*HERE.glob('*.csv'),HERE/'plan.json',status,lesson]
  paths += [ROOT/n for n in ['runtime/link/include/function_switch_timing.h','runtime/link/kernel_switch.py','runtime/tests/test_kernel_switch.py','runtime/link/host/function_link_service.h','runtime/measure/measurement.py','runtime/MEASUREMENT.md','experiments/rt-live/function_entries.bpf.c','experiments/rt-live/entry_build.py']]
  submit_locked(ROOT,phase,[str(p.relative_to(ROOT))for p in paths],note='WK cold switch kfunc measurement:6 actual KVM/600 real crypto jobs,35.668% probe-free application gain;42 fresh kernel spans separate publication/restoration/native no-op;0 new links oragent decision. Shared optional cold observation,default1216-byte syscall unchanged;42 host controls andpacked-output replay pass. No kernel/verifier orbudget change;broader PoC8 remains unaccepted.')
 s.update(phase='six KVM/600 jobs and42 cold spans checked;compressed primary replay passed;publication queued');state_path.write_text(json.dumps(s));print(json.dumps(dict(**result,primary_tables=len(replayed))),flush=True)

if __name__=='__main__':main()
