# Nofault emission, preparation refusal and real callee verdicts

Raw: `results/wk-20261011T210138Z/nofault-preparation/`. [CSV extract](wk-20261011T210138Z-nofault-preparation.csv).

The current frozen batch independently compiles `copy_from_kernel_nofault` (91 instructions), `copy_from_kernel_nofault_allowed` (25) and `do_no_restart_syscall` (two). The caller newly emits versus `wk-20261011T175901Z`, whose standalone compilation stopped at an unbound incoming register. Its recorded source graph contains exactly these two compiled callees and no indirect edge. Nevertheless, its real image-route load preparation stops before codegen: eight stages succeed, then `assembly-requirements` returns one for `segmented opcode=MOV64rm; typed CPU/context storage binding required in copy_from_kernel_nofault`. All nine original compressed logs are retained. The caller has no load ELF and no verifier receipt; its own body is **not checked**, and its closure is incomplete.

One real KVM guest independently loads the two already-prepared callee objects with their complete compiled bodies as named global subprograms. Both retain their prior own-body admissions and close as source leaves. Thus this selected three-function graph is **3 compiled / 2 own-body admitted / 2 closure-complete**, with two fresh loads and zero reused verdicts. No compiler/preparation command or body execution runs in this selected control; the refusal is a readback of the active batch's actual preparation. Load time is 8.964006 seconds, containing control time 15.166676 seconds. These are selected costs, not full-image latency.

| Normalized cause, ranked alone | Selected nonadmitted originals |
|---|---:|
| inline assembly: typed CPU/context storage binding required | 1 |
| codegen: unimplemented opcode | 0 |
| dependency not compiled | 0 |

No uncompiled callee blocks this selected graph. The raw production-normalized cause is `assembly: typed CPU/context storage binding required`; opcode and source spelling remain diagnostic detail, rather than splitting the cause. This supplies no caller verifier rejection or attribution to one compiler change.

An independent 0.367343-second audit matches both complete raw triplets and exact cache payloads, re-parses named successes, matches global bindings and body bytes to the parent compiled definitions, and checks the preparation exits against the original logs. Both loaded ELFs equal the previous run's objects, but field-authority protocol changed, requiring these fresh checks. The actual guest uses KVM, four CPUs, 4096 MiB, L1 image `2cb639d4f871`, full BTF `f1a04c508003`, loader `34ab875dc7d3`, and the parent's field-authority protocol `864b45370428`; limits are unchanged. Entries are never executed.

Together with the earlier [two-root](wk-20261011T210138Z-ready-kvm.md), [changed-leaf](wk-20261011T210138Z-changed-ready-regressions.md) and [accounting caller/callee](wk-20261011T210138Z-account-system-gain.md) checks, four disjoint cohorts now cover **14 compiled / 12 admitted / 12 closed** originals, with 13 fresh loads and zero reused verdicts. `account_system_time` and `alt_reloc_selftest` newly admit; `llc_count_cores` has an own-body loop rejection; the nofault caller remains unchecked. The combined graph fixed point and common verifier context are retained in `combined-selected.json.gz` and the extract. Full-image admission and closure remain pending. Parent rows, objects and workers are untouched; private helper scripts and object/binary links are retired only after this analysis and CSV are pushed.
