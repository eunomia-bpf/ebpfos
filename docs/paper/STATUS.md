# Evaluation questions

1. **Coverage:** How much of a real subsystem executes as verified code at its original entries, through Linux’s own callers? Report source functions, admissions, installed entries, observed entries and workload coverage separately.
2. **Overhead:** What are the per-call median and tail costs against the same native Linux, and the end-to-end costs of BusyBox and simple OS benchmarks? Separate removable observation from ordinary execution.
3. **Switching:** How long do verification, linking, publication and rollback take, and what latency or lost work does switching cause under load?
4. **Safety:** Does invalid replacement code fail admission, and do stale or failed updates preserve or restore the running implementation and application results? Distinguish restored code from recovered state.
5. **Usefulness:** Can an agent improve ordinary kernel code with no existing extension hook, verify and switch it live, and measure a workload benefit? Start with already linked memory, filesystem or driver functions; exclude the scheduler and retain unsuccessful changes.

Experiments and current evidence: [`experiments/eval/README.md`](../../experiments/eval/README.md). These are evaluation questions for the full system; partial results do not narrow its goal. The existing manuscript is historical and has not been updated or published by this lane.

Latest EV evidence:254 entries install and79 execute during fixed work.
Two native/compiled memory pairs now match the shared-pointer branch and
merge direction: native30ns median, unchanged compiled30–40ns. Removable
observation warms fields and includes tracing costs; these are not exact
production overheads. Two separate ordinary pairs retain58.8–61.7% benefit
from a policy that avoids merge work, despite a slower predicate. Eight
new KVM guests pass320 fixed workloads. Prior24 active-resident refusals
and persistent VMA/allocation failure after code rollback remain recorded.
Native changed-policy comparison, colder/more source states and functions,
full-subsystem execution and general state recovery remain open.
