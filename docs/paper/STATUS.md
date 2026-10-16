# Evaluation questions

1. **Coverage:** How much of a real subsystem executes as verified code at its original entries, through Linux’s own callers? Report source functions, admissions, installed entries, observed entries and workload coverage separately.
2. **Overhead:** What are the per-call median and tail costs against the same native Linux, and the end-to-end costs of BusyBox and simple OS benchmarks? Separate removable observation from ordinary execution.
3. **Switching:** How long do verification, linking, publication and rollback take, and what latency or lost work does switching cause under load?
4. **Safety:** Does invalid replacement code fail admission, and do stale or failed updates preserve or restore the running implementation and application results? Distinguish restored code from recovered state.
5. **Usefulness:** Can an agent improve ordinary kernel code with no existing extension hook, verify and switch it live, and measure a workload benefit? Start with already linked memory, filesystem or driver functions; exclude the scheduler and retain unsuccessful changes.

Experiments and current evidence: [`experiments/eval/README.md`](../../experiments/eval/README.md). These are evaluation questions for the full system; partial results do not narrow its goal. The existing manuscript is historical and has not been updated or published by this lane.

Latest EV evidence: six serial packet-control KVM guests pass 60 jobs,
2,816 packets/382,976 checked bytes and 32 entry-byte checks.
All 48 loaded requests overlap packet delivery: 22 real retargets, 22 same-copy
requests and four initial publications. Retarget medians 2.857–5.748 ms;
same-copy medians 4.351–6.330 microseconds. Native has a 165.541 ms delivery tail;
no fixed switching penalty or causal disruption bound is inferred.
Analyses/CSVs: `experiments/eval/{switching,overhead,safety}/packet-*`;
raw `results/ev-eval-20261016-25/`. Per-entry costs/counts are not remeasured.

Prior separate results retain three observed ordinary driver entries (four
installed, flush uncalled), serial-session cost 1.013–1.055x native, and the
281-entry cohort's 92 observed entries/59 canonical BusyBox members. They
remain partial execution evidence, with whole-subsystem coverage open.

Usefulness remains the ordinary memory-policy proposal: the prior libsodium
explicit-unlock control lowers batch cost 61.2–62.5%; default locked batches
have 0 target calls and no policy benefit. Real active faulty-body refusals and
continued application work remain separate prior evidence. Those usefulness
results are not remeasured on this serial-driver image. Full-subsystem execution,
broad application benefit, all-entry per-call costs and general state recovery remain open.
Earlier ENOMEM after memory-code rollback and the inherited 2,048-subprogram
cap remain. No scheduler policy is used for usefulness.
