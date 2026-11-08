# BusyBox pipe-write slice: preemption pair, 2026-10-02

The matching image and IR are those in
[`../m2-busybox-set/slice.md`](../../../experiments/m2-busybox-set/slice.md), image SHA-256
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`.
Clang and LLVM are 18.1.3. The stock verifier ran in a real four-vCPU KVM
guest. Raw paired runs and guest logs are in
`results/u-busybox-slice-preempt-20261002/`.

The x86-IR import pass now recognizes the `__preempt_count` per-CPU increment
and decrement pair and emits the stock `bpf_preempt_disable()` and
`bpf_preempt_enable()` kfuncs. It accepts the decrement's condition-code
result only when it feeds the source `llvm.assume` and the branch to
`preempt_schedule_thunk`; the native enable kfunc performs that scheduling.
Other per-CPU counters remain untouched. On an extracted pipe-path closure,
the pass replaced three increments and three decrements, and LLVM verified
the transformed IR. The associated preflight table identifies these forms
conditionally; the pass checks the actual global and uses before lowering.

| Same-image 16-function slice | BPF objects | Stock verifier admissions |
| --- | ---: | ---: |
| Control, `--preflight` | 1 | 1 |
| Candidate, `--preflight` | 1 | 1 |
| Candidate, direct compile without preflight | 1 | 1 |

**Measured change: 0 compiled, 0 verified.** Other x86 operations still stop
the 15 remaining roots. The direct compile confirms that preflight is not the
sole cause: the failures include backend selection, inline assembly, and LLVM
errors. The latest complete 1,021-function same-image set result remains
**122 compiled, 17 stock-verifier admissions**
(`results/m2-busybox-percpu16-20261002/full-local/coverage.tsv`); this step
did not rerun that full set and makes no global-count gain claim.

The guest separately loaded a minimal balanced kfunc pair and rejected an
unbalanced disable-only program with `BPF_EXIT instruction in main prog cannot
be used inside bpf_preempt_disable-ed region`. The guest reached
`F_GUEST_END`; its launcher exited 1 because `/f-exit` failed after the
verifier probes, so the evidence is the verifier log, not a successful
launcher exit. The slice remains **1/16 admitted and 0% composed execution**.
The source-derived object is not yet a working takeover or a safety proof;
arena-based compat isolation is not verification.
