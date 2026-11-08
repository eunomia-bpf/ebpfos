# SC admission regression: source initializer storage

| Rule / group | Size | Functions newly admitted | Differential test |
|---|---:|---:|---|
| Keep available-external source initializers from becoming load-driver storage; SC-owned admission losses | 1 root | 1 restored in scoped load | Paired KVM: missing extern BTF → admitted; all 72 code bytes unchanged; entry not executed |

`flush_tlb_one_user` retains its original three instructions. The old driver
emitted source-only `init_mm` storage, reviving `init_top_pgt`; the compiler's
original object had neither allocation nor extern. The before load object
matches WK's object exactly. Existing initializer-witness controls pass
194 assertions. [CSV](initializer-witness-driver-20261014.csv).

LLVM 18.1.3; frozen `bd50987d7b37` plus this generic driver repair, matching
L1 image `2922b6f3174a` / BTF `1e8a7570b1a3`, four CPUs / 4,096 MiB.
Budgets and source bodies remain unchanged. Raw paired KVM triplets,
commands, objects and source snapshots:
`results/sc-initializer-witness-driver-20261014/`.
No execution differential; WK aggregate admission/closure acceptance pending.
