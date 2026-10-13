# VMA rotate and real callers

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Find contract fields through anonymous BTF records | 0/3 originals; emits enclosing contract; WK pending | Originals reject before execution |
| Require bounded input memory despite stored address bits | 0/3 originals; callback 151 clears NULL stop; WK pending | 2,048 separate-native KVM pairs, zero differences |
| Preserve enclosing coordinates in source write sets | 0/3 originals; two stores now produce the missing field row | Pending; originals still reject before writes |
| Supply validated native enclosing objects in the measurement entry | 1 scoped leaf; 0 real callers; WK pending | Load only; original differential pending |

**Still blocked:** real callback 151 rejects `R2 invalid mem access 'scalar'`
at instruction 12 after its parent-word load at 9; callback 152 rejects
`R8 invalid mem access 'scalar'` at 12 after its child load at 10. Neither
reaches rotate. The latest typed VMA+136 input admits rotate independently
at 87 processed instructions; the previous map input stopped before its body.
Real-caller closure, BusyBox gain and original execution remain unproved.

The measurement change preserves original instructions through type lowering;
both real-caller objects are byte-identical. Source record/layout and member
offset must agree with the image before stock task/VMA producers are selected.
Three-original, generic task, unsupported-type, legacy-image, stale-view and
SRet host controls pass. This repairs measurement inputs, not pointer storage.
The integer parent field and memory-loaded children still lack provenance.

Earlier controls: five BTF images, 144 required-input cases and 36 field cases
pass. The generic stored-address family matches 2,048 separate-native KVM pairs;
its first wrong-root attempt executed none. Enclosing write coordinates now
identify two stores of `shared.rb_subtree_last`, offset 160, size 8. No field
read promotion, new KOperation, per-CPU change or kernel patch is added.

[CSV](VMA-REAL-CALLERS-20261013.csv) cites compressed raw
`results/v-vma-real-callers-20261013/`, including `native-input-scoped/` for
the latest three-object KVM check and all source/tool/image identities.
LLVM 18.1.3; scoped L1 source `412d5c22e643`, with 19 coherent header-dependent
objects; selected source from WK `20261013T140427Z`. Canonical inputs stay in
place. Completed WK `140427Z` froze before these repairs: rotate still rejects
beyond `rb_node` at +24; callback 151 rejects nullable input at 9; callback 152
rejects its scalar child at 12. [Saved receipts/CSV](WK-TYPE-READBACK-20261013.md)
keep this context separate from the later scoped check. Containing full-run
acceptance and the original differential remain pending. No whole-image run.
