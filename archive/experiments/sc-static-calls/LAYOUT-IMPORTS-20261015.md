# Repack private arguments for the actual compiled provider

| Rule / group | Advanced; admitted; lost | Differential test |
| --- | --- | --- |
| Source-indexed packet layouts; all3 remaining scheduler packet-layout pairs | 2 joins; admission unmeasured;0 scoped losses | Both emit BPF; both provider bodies unchanged;29 previous joins byte-identical across all34 ABI-stop pairs |

The generic unit join recovers exact original SSA arguments and emits the provider's declared packet layout, including ordinary-to-packet calls. Complete source signatures, original positions, widths, ABI flags and private initialized storage remain checked. Retained packet member types distinguish address words from same-width promoted fields; pointer words cannot become scalar registers. A pointer required in a register must remain available as its original SSA pointer; no `inttoptr` is introduced. Each new packet has call-scoped lifetime markers and verifier-visible storage; reads widen call memory effects. Incompatible contracts, captures and unknown mappings refuse. `entity_lag` retains its promoted-field stop: physical slot3 is absent from the retained three-argument source signature. No field order is guessed.

83 controls and8,224 native host comparisons pass, including register permutations, pointer/scalar transport, effectful argument evaluation, two-call lifetimes and an optimized pure-call memory-effect control. Existing69 packet/35 extension controls,24 pointee comparisons and2,049 helper comparisons pass. These are host/LLVM/codegen diagnostics; no new KVM, original admission, execution or whole-module result is claimed. WK owns acceptance.

[Counts](LAYOUT-IMPORTS-20261015-counts.csv), [all34 pairs](LAYOUT-IMPORTS-20261015-functions.csv), [controls](LAYOUT-IMPORTS-20261015-controls.csv), [identities](LAYOUT-IMPORTS-20261015-identities.csv). Compressed raw: `results/sc-packet-layouts-20261015/evidence.tar.gz`, retaining45 terminal WK172810 units, exact recipe chains, both compiler arms, controls and failed preparations. Canonical IR/BTF/images remain borrowed.
