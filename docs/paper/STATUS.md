# Evaluation questions

1. **Coverage:** How much of a real subsystem executes as verified code at its original entries, through Linux’s own callers? Report source functions, admissions, installed entries, observed entries and workload coverage separately.
2. **Overhead:** What are the per-call median and tail costs against the same native Linux, and the end-to-end costs of BusyBox and simple OS benchmarks? Separate removable observation from ordinary execution.
3. **Switching:** How long do verification, linking, publication and rollback take, and what latency or lost work does switching cause under load?
4. **Safety:** Does invalid replacement code fail admission, and do stale or failed updates preserve or restore the running implementation and application results? Distinguish restored code from recovered state.
5. **Usefulness:** Can an agent improve ordinary kernel code with no existing extension hook, verify and switch it live, and measure a workload benefit? Start with already linked memory, filesystem or driver functions; exclude the scheduler and retain unsuccessful changes.

Experiments and current evidence: [`experiments/eval/README.md`](../../experiments/eval/README.md). These are evaluation questions for the full system; partial results do not narrow its goal. The existing manuscript is historical and has not been updated or published by this lane.

Latest EV evidence: the native changed-policy control now runs. Two rebuilt
native images use the same complete C frontend outputs as the verified memory
replacement. In the256-word/snapshot record case, native cost falls53.8–54.1%
and verified cost53.5–60.1%, with two extra VMAs in both revisions. Eleven KVM
guests pass440 fixed jobs,8,650,752 transactions,4,224 COW snapshots and1,632
entry-byte checks. Counted windows observe57 compiled entries; native controls
observe the selected predicate only. Three new cold faulty admissions refuse.
Under BusyBox,33 compiled retargets have ordinary medians38.39/54.39ms;
three initial publications are separate. Same-image BusyBox1.173–1.558x and
accounting1.625–3.016x native remain mixed, variable workload costs. Native
images are boot-time controls; prior retained-process continuity keeps its
scope. Broad applications, current-code per-call costs, full-subsystem
execution, frame drain and state recovery remain open. Earlier late-limit
ENOMEM after code rollback remains. The inherited2,048-subprogram cap stays.
