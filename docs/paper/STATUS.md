# Evaluation questions

1. **Coverage:** How much of a real subsystem executes as verified code at its original entries, through Linux’s own callers? Report source functions, admissions, installed entries, observed entries and workload coverage separately.
2. **Overhead:** What are the per-call median and tail costs against the same native Linux, and the end-to-end costs of BusyBox and simple OS benchmarks? Separate removable observation from ordinary execution.
3. **Switching:** How long do verification, linking, publication and rollback take, and what latency or lost work does switching cause under load?
4. **Safety:** Does invalid replacement code fail admission, and do stale or failed updates preserve or restore the running implementation and application results? Distinguish restored code from recovered state.
5. **Usefulness:** Can an agent improve ordinary kernel code with no existing extension hook, verify and switch it live, and measure a workload benefit? Start with already linked memory, filesystem or driver functions; exclude the scheduler and retain unsuccessful changes.

Experiments and current evidence: [`experiments/eval/README.md`](../../experiments/eval/README.md). These are evaluation questions for the full system; partial results do not narrow its goal. The existing manuscript is historical and has not been updated or published by this lane.

Latest EV evidence: a new agent memory-policy revision adds a single-user
condition, is verified and switched live, retains57.0–58.0% benefit in a
single-thread process, and prevents arena growth in the measured threaded
cases. Observed multi-user deferrals fall33,600→0 across84,800 calls per
policy. Seven guests pass368 jobs,800 static resource cases and224 threaded
cases;12 faulty live admissions refuse. Late fragmentation/ENOMEM still
survives code rollback twice. The current whole-cohort result remains267
installed/85 observed on its separate matching image. The revised C fragment
is not a whole modified-kernel source build. Native changed-policy comparison,
full-subsystem execution and general state recovery remain open.
