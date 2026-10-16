# Evaluation questions

1. **Coverage:** How much of a real subsystem executes as verified code at its original entries, through Linux’s own callers? Report source functions, admissions, installed entries, observed entries and workload coverage separately.
2. **Overhead:** What are the per-call median and tail costs against the same native Linux, and the end-to-end costs of BusyBox and simple OS benchmarks? Separate removable observation from ordinary execution.
3. **Switching:** How long do verification, linking, publication and rollback take, and what latency or lost work does switching cause under load?
4. **Safety:** Does invalid replacement code fail admission, and do stale or failed updates preserve or restore the running implementation and application results? Distinguish restored code from recovered state.
5. **Usefulness:** Can an agent improve ordinary kernel code with no existing extension hook, verify and switch it live, and measure a workload benefit? Start with already linked memory, filesystem or driver functions; exclude the scheduler and retain unsuccessful changes.

Experiments and current evidence: [`experiments/eval/README.md`](../../experiments/eval/README.md). These are evaluation questions for the full system; partial results do not narrow its goal. The existing manuscript is historical and has not been updated or published by this lane.

Latest EV evidence: six KVM guests run a protected-record workload with the
existing ordinary memory policy and272 selected entries.240 fixed jobs,288
record cases,2,304 fork/COW snapshots and4.7million transactions pass; all1,632
entry-byte snapshots match. Per-case allocation-lifetime benefit is52.9–72.0%
against original compiled decisions; the256-word snapshot case retains52.9/
54.6%. The policy holds two extra VMAs until teardown. Record-job windows
observe55 compiled entries; prior full-workload coverage stays88. BusyBox
cost is1.002–1.051x native, accounting1.405–1.839x. Switch medians13.93/10.78ms
are under BusyBox; record processes start after selecting a version. Earlier
fragmentation/ENOMEM after code rollback remains. This synthetic workload
adds data/snapshot/lifetime costs but no production-application claim. Native
changed-policy comparison, full modified-source compilation, all-entry per-
call costs, full-subsystem execution and general state recovery remain open.
The partial native-Linux image retains its inherited2,048-subprogram cap.
