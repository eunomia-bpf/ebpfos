# Selected per-CPU area source effects

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Recover bounded source-variable spans from the existing per-CPU area layout; retain every callback overlay and encoded code value | Pending WK; three false writers removed in three CORE bodies | Six actual bodies LLVM-verified and unchanged; static/indirect compiler controls pass; no KVM |

On WK `115921`'s prepared IR, scoped unattributed writers fall **3 → 0**:
`ct_kernel_enter_state`, `ct_kernel_exit_state`, `local_clock_noinstr`.
Their saved image reach is **14,354 / 14,350 / 14,347**, overlapping priorities,
not admissions. Six other assembly summaries match. Canonical IR already
reports zero; its source symbols disappear into area byte addresses during
preparation. The compiler checks both BTF images, existing mappings and
complete spans without changing pointers, instructions or verifier rules.

APIC and clock remain open: the partial query leaves **21,433** source bodies
unread. The first overlay control failed because its declaration did not
dominate the tested write; the corrected control and encoded-address controls
pass. An existing control then caught absent-kind registration; the reader
now enumerates existing tags to keep discovery read-only. WK pruned its
prepared IR before that metadata-only repair could repeat the actual-body pair;
the earlier pair is retained. The final canonical six-body query matches
its baseline exactly. [Key CSV](selected-area-effects-20261011.csv). Raw frozen compilers,
paired queries, commands and failed/passing controls:
`results/sc-core-atomic-effects-20261011/`, compressed after publication to
`results/sc-core-atomic-effects-20261011.tar.gz`. Canonical inputs are referenced
in place. WK's next full admission/closure delta and separate native/eBPF
differential remain pending.
