# Preserve complete compiler products

| Rule | Advanced / admitted / lost | Differential test |
|---|---|---|
| Keep reachable compiler-generated helper definitions through typed unit linking and cloning | **5 /0 /0**, scoped first-stop comparison;7/8 regression roots now reach verification | 2,049 host result pairs;28 original/helper LLVM comparisons;14 paired KVM loads |

The unit assembler previously erased every non-root definition, including real
read and bounded-loop helpers emitted after source extraction. WK's compiled-unit
route now selects complete compiler products and retains their reachable helper
bodies. Ordinary source-selection mode and source-event obligations remain.
Private symbol namespaces retain distinct types and addresses; shared mutable
state still requires one binding. Existing24 pointee comparisons pass.
[Verdicts](compiled-unit-helpers-20261015-verdicts.csv),
[counts](compiled-unit-helpers-20261015-counts.csv),
[bodies](compiled-unit-helpers-20261015-bodies.csv).

All seven paired roots reach unchanged verifier checks; two already did before
this step. None admits. The eighth regression retains its unused-pointer ABI
refusal. No source body executes or boundary timing is measured. WK owns the
full-class batch. The mechanism adds no wrapper, native registration, verifier
change or budget increase.

Raw `results/p-binding-regressions-20261015/reachable-helper-products/` and
`helpers-replay-inputs.tar.gz` retain the KVM family and sources; earlier
attempts remain under the same run. Same Linux7.1.8#6 image, loader, authority and
limits as the preceding step; canonical inputs stay borrowed.
[Identities](compiled-unit-helpers-20261015-inputs.csv).

The remaining tracepoint stub is referenced by a constant source witness used
only as metadata, with no direct runtime call in this terminal unit. RT's existing
binder refuses despite equal complete logical source types; its direct-call
proof does not cover this code value. SC's source-value ABI mapping remains
needed. [Refusal and use counts](compiled-unit-helpers-20261015-remaining-abi.csv);
host-only evidence: `results/p-binding-regressions-20261015/abi-poc/`.
