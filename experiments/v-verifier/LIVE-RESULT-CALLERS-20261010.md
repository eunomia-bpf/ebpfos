# Live integer results in callers

| Rule / check | Functions newly admitted | Differential test |
|---|---|---|
| Already pushed live integer-result BTF repair (`4907f340b`), applied to the real `fill_from_stack` / `arg_join_imprecise` call | **0 scoped**. Stale aggregate-return rejection disappears; stock then rejects the caller at the unchanged 8,192-jump limit. Containing WK delta pending | Prior actual callee: 4,096 separate native/eBPF KVM pairs, zero differences ([report/CSVs](PRUNED-INTEGER-RESULT-20261010.md)); not rerun. Caller never executed |

WK's fourth early selection rejects the caller's callee prototype. One scoped
before/after stock KVM check retains every real body and normal WK stages,
changing only the ABI plugin. Both executable sections are byte-identical,
492 load instructions. Baseline: rc −22, 12,001 processed instructions;
pushed rule: rc −28, 130,564 processed instructions, no independent global
successes. This is a failure transition, not an admission or loop repair.
No new compiler, pointer or write rule is added. RTC measurement sizing is
being repaired by WK. Completed canonical WK `132432` has no V-owned losses.

Linux 7.1.8 #10 / four vCPUs; LLVM 18.1.3/BPF v3, verifier limits unchanged.
[Key CSV](LIVE-RESULT-CALLERS-20261010.csv). Raw:
`results/v-live-result-callers-20261010.tar.gz`: commands, both objects and
lowered units, source bodies, actual ABI plugin/loader, identities and complete
stock logs. Canonical IR/BTF/images and WK prepared IR are referenced in place.
