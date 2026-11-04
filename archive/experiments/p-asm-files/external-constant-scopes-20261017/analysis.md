# External constant scope dependencies

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Defer source scopes using external constant objects | 0 originals; 2 wrong source-binding controls corrected | KVM userspace C control: original 4, before 0, after 4; 40 host controls |
| Retained kernel boundary family | 9 existing scheduler entries linked together; 0 new, 0 lost in this retained set | 12,288 native PID/reference pairs, 0 differences; 11 invalid graphs refused; BusyBox/hotplug/rollback, 0 errors |

The same header can expose an initializer only to the compiled caller. An external-constant reference anywhere in the inline dependency closure now defers, including consumers of old inventories. All 4 real scope mappings retain exact identities; the 4-unit scheduler scope census remains 61 bodies, with 37 preemption disables/19 enables and 28 RCU locks/36 unlocks. The BPF family ELF is unchanged. Original-body admissions and individual scheduler hits remain unmeasured.

This is a bounded restriction, not universal source equivalence or the mixed-context/ops PoCs. Linux’s existing context analysis requires Clang 22.1; this Clang 18.1.3 rejects its late-attribute option. No context-analysis proof is claimed. No kernel, registration, verifier/budget change, timing study or whole-image batch. The L1 image inherits a 2048-subprogram cap versus upstream 256; print_dl_rq remains withheld.

Raw: `results/p-external-constant-scopes-20261017/`; executed receipts: `kvm/external-constant-final/`. Compressed preparation failures are diagnostics. Adjacent CSVs retain verdicts, counts and input identities. LLVM 18.1.3, KVM Linux 7.1.8 L1.

After `a1ca12f8dc53` and its analysis/CSVs were pushed, removed the remaining 50798592 allocated bytes of raw/scratch. This is a lower bound: an earlier partial cleanup stopped at a directory symlink before recording its freed bytes. The corrected cleanup saved its manifest first and unlinked aliases without following targets; compressed replay and all 41 active thin members remain in one P build root. [Retirement](retirement.csv), [attempts](cleanup-attempts.csv).
