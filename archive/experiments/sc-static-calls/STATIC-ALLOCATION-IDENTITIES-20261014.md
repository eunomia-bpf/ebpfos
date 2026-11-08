# Static allocation identity, October 14

| Group / generic rule | Size | Functions newly admitted | Differential test |
|---|---:|---:|---|
| WK native-initializer compilation losses: bind equality-only uses of private allocations through typed VAR symbols | 37 bodies; 4 changed | 1 scoped own body; 4 newly compile, 0 compilation losses | Not run; four real KVM load attempts, 34 host controls pass |

`vma_is_special_mapping` admits, including its real compiled reader, at
30 loaded instructions. The other changed originals stop before verification:
`__x64_sys_uprobe` needs `handle_syscall_uprobe`; `is_optimized` needs
`copy_from_vaddr`; `map_vdso_once` needs its mmap tracepoint binding.
No entry executes. [CSV](STATIC-ALLOCATION-IDENTITIES-20261014.csv) covers all
37 bodies. The 32 remaining initializer failures are retained; the previously
repaired unused witness compiles in both arms.

The rule retains source comparisons and requires matching BTF/debug storage,
persistent allocation, and exactly one local ELF OBJECT of the same extent.
Callback reads, stores, escapes, ambiguous symbols and invalid allocations
still refuse. No native registration or verifier rule changes. Existing M2
reachability ranks the changed group at 1,577 CORE / 14,852 image / 839 BusyBox
source closures (overlapping reach, not predicted admissions). The largest
75-root indirect group remains open on other writers.

Paired compilation uses identical selected WK prepared units and all 37
bodies, frozen compiler sources `837c1a95f673` plus this rule, and WK's recorded
pipeline/boundary. LLVM 18.1.3; KVM image `2ffcf02c2e54`, descriptor BTF
`bfa8c9a99cbd`, four CPUs / 4,096 MiB; limits unchanged. Baseline/candidate
share every pass except type recovery. WK owns the next full barrier table
and closure-complete count. Raw recipes, sources, failed setup attempts,
paired outputs and KVM triplets: `results/sc-static-allocation-identities-20261014/`;
compressed host evidence is `evidence.tar.gz`. Canonical artifacts were reused.
