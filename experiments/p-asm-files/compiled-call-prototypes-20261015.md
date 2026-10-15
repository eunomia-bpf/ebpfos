# Preserve compiled-call source prototypes

| Rule | Advanced / admitted / lost | Differential test |
|---|---|---|
| Retain every real provider's original C prototype during extraction | 5 typed-link refusals removed; with31d,7 named bindings advance,0 admitted,0 losses in scoped controls | 17 original bodies and allocated ELF/relocation comparisons unchanged;14 joined-body LLVM comparisons;15 KVM loads |

All eight WK regressions were checked together. Two now reach verifier checks;
five reach later missing generated-helper bodies. The eighth retains its actual
unused-pointer physical ABI mismatch. This does not restore all eight admissions.
[Verdicts](compiled-call-prototypes-20261015-verdicts.csv),
[counts](compiled-call-prototypes-20261015-counts.csv).

Previously, extraction discarded ordinary callees' source debug prototypes.
Matching-image recovery then supplied unrelated nested layouts, including a
160/168-byte `file` difference. Preserve the original interface; the ordinary
linker still checks complete source layouts and physical ABI, and the verifier
checks actual contracts. Proposed array/character comparison relaxations were
withdrawn; no matcher, verifier, budget or native registration changes.

The PoC replays freshly extracted canonical source facts onto saved terminal
products, preserving existing facts, instructions and physical interfaces.
[Source facts](compiled-call-prototypes-20261015-source-facts.csv),
[joined bodies](compiled-call-prototypes-20261015-joined-bodies.csv).
WK must rebuild extraction and compilation for the batch; cached old terminal
units cannot recover discarded facts. Existing24 pointee comparisons and native
import/unknown-extern controls pass. No source function executes, and no switch
or per-call cost is claimed.

Raw `results/p-binding-regressions-20261015/` retains failed attempts, frozen
binary recovery, replay sources and compressed KVM outputs. Original retained
sources and canonical IR/BTF/images are borrowed. Matching Linux7.1.8#6 image
`5b663475275d`;15 loads use the same loader, authority and unchanged limits.
[Input identities](compiled-call-prototypes-20261015-inputs.csv).
