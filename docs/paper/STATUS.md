# Evaluation questions

1. **Coverage:** How much of a real subsystem executes as verified code at its original entries, through Linux’s own callers? Report source functions, admissions, installed entries, observed entries and workload coverage separately.
2. **Overhead:** What are the per-call median and tail costs against the same native Linux, and the end-to-end costs of BusyBox and simple OS benchmarks? Separate removable observation from ordinary execution.
3. **Switching:** How long do verification, linking, publication and rollback take, and what latency or lost work does switching cause under load?
4. **Safety:** Does invalid replacement code fail admission, and do stale or failed updates preserve or restore the running implementation and application results? Distinguish restored code from recovered state.
5. **Usefulness:** Can an agent improve ordinary kernel code with no existing extension hook, verify and switch it live, and measure a workload benefit? Start with already linked memory, filesystem or driver functions; exclude the scheduler and retain unsuccessful changes.

Experiments and current evidence: [`experiments/eval/README.md`](../../experiments/eval/README.md). These are evaluation questions for the full system; partial results do not narrow its goal. The existing manuscript is historical and has not been updated or published by this lane.

Latest EV evidence: the complete original and modified mm/vma.c now supply
both memory replacements; the earlier fragment-only compilation gap is closed
for this function. Six successful KVM guests retain272 installed entries and
pass192 fixed jobs,6,979,626 record transactions,714 fork/COW snapshots and
1,659 entry-byte checks. Stable-batch reductions are62.1%/54.0%, with two extra
closed-table VMAs. Streams span36 requests(33 changes/3 controls); ordinary
changed-request medians28.11/16.00ms. Six active faulty admissions refuse.
Batch windows observe47 compiled entries; earlier88 full-workload coverage
keeps its scope. BusyBox1.010–1.049x/accounting1.254–1.813x native are mixed
costs. Matching native/compiled-original roots contain51/171 instructions;
these bodies have no new isolated per-call timing. The first omitted-pass
recipe rejects both memory bodies and supplies no benefit. Earlier late-limit
ENOMEM after code rollback remains. Native changed-policy comparison, broad
applications, all-entry per-call costs, full-subsystem execution and general
state recovery remain open on the inherited2,048-subprogram image.
