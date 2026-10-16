# Evaluation questions

1. **Coverage:** How much of a real subsystem executes as verified code at its original entries, through Linux’s own callers? Report source functions, admissions, installed entries, observed entries and workload coverage separately.
2. **Overhead:** What are the per-call median and tail costs against the same native Linux, and the end-to-end costs of BusyBox and simple OS benchmarks? Separate removable observation from ordinary execution.
3. **Switching:** How long do verification, linking, publication and rollback take, and what latency or lost work does switching cause under load?
4. **Safety:** Does invalid replacement code fail admission, and do stale or failed updates preserve or restore the running implementation and application results? Distinguish restored code from recovered state.
5. **Usefulness:** Can an agent improve ordinary kernel code with no existing extension hook, verify and switch it live, and measure a workload benefit? Start with already linked memory, filesystem or driver functions; exclude the scheduler and retain unsuccessful changes.

Experiments and current evidence: [`experiments/eval/README.md`](../../experiments/eval/README.md). These are evaluation questions for the full system; partial results do not narrow its goal. The existing manuscript is historical and has not been updated or published by this lane.

Latest evidence: 254 entries install; complete fixed-work observation reaches
79 compiled entries, including 49 scheduler originals and 52 BusyBox members.
An unchanged archived-controller replay confirms descriptor capacity caused
the earlier counting failure. Twenty-four repeated faulty admissions preserve
active compiled memory code and subsequent workloads. Two new ordinary memory
pairs retain a 59.1–60.9% narrow policy benefit; previous lifecycle tests show
that code rollback alone leaves fragmentation and allocation failure.
Native changed-policy comparison, matched per-call costs and full-subsystem
execution remain open. See the experiment index for analyses and CSVs.
