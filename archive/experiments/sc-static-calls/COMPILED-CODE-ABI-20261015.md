# Checked code-value ABI at compiled-unit joins

| Rule / group | Advanced; admitted; lost | Differential test |
| --- | --- | --- |
| Share the existing unused-pointer import proof with every compiled-unit join; all8 reported P/SC regression roots | 1 binding removed; admission unmeasured; 0 codegen losses | Seven paired load objects byte-identical;24 ABI controls;24 pointee comparisons;2,049 native host result pairs |

The ordinary linker now applies the checked physical mapping in either unit order. Complete logical source records, actual provider unused-input proof and register contracts remain mandatory, including the linker's existing ByRef/SwiftAsync distinctions. Metadata constants keep their source witness; no runtime call or adapter body is invented. Ordinary source-selection mode stays unchanged. Five prior standalone import controls also pass.

`hrtimer_try_to_cancel` now passes its metadata-only stub binding, then refuses at `hrtimer_active`: its caller passes a scalar-tail packet, whereas the provider expects a typed hrtimer object. That transport obligation goes to P/V; the packet marker is retained. No KVM, admission, execution or whole-module result is claimed. WK owns the next acceptance measurement.

[Counts](COMPILED-CODE-ABI-20261015-counts.csv), [eight roots](COMPILED-CODE-ABI-20261015-regressions.csv), [controls](COMPILED-CODE-ABI-20261015-controls.csv), [identities](COMPILED-CODE-ABI-20261015-identities.csv). Raw `results/sc-compiled-abi-20261015/evidence.tar.gz` retains frozen sources,17 real terminal products, both linker arms, derived objects and initial header/include/test-harness failures. Canonical IR/BTF/images remain borrowed; raw is compressed.
