# VMA rotate and real callers

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Find contract fields through anonymous BTF records | 0/3 originals; emits enclosing contract; WK pending | Originals reject before execution |
| Require bounded input memory despite stored address bits | 0/3 originals; callback 151 clears NULL stop; WK pending | 2,048 separate-native KVM pairs, zero differences |
| Preserve enclosing coordinates in source write sets | 0/3 originals; two stores now produce the missing field row | Pending; originals still reject before writes |

**Current stops:** real callback 151: `R2 invalid mem access 'scalar'` at
instruction 12, after its parent-word load at 9; real callback 152:
`R8 invalid mem access 'scalar'` at 12, after its child load at 10.
Neither reaches rotate. Rotate's separate map diagnostic caller rejects
`arg#0 requires BTF object offset 136`; this is not a real-caller body verdict.
Saved WK `wk-20261013T084455Z` had rejected rotate beyond `rb_node +24`.
All scoped KVM checks retain actual callback/rotate bodies and admit none.
Both callbacks enter with `mem(sz=24)`: its loads supply scalars. The parent
field is also declared `unsigned long`, not a BTF pointer. The existing
pointer/tag KOperation preserves a supplied pointer; it cannot decode that
field into one. A nonzero test proves neither pointee nor enclosing allocation.

Five BTF host controls and 144 nullability controls pass. Anonymous-member
lookup changes capability discovery, preserving nominal identity/caller checks.
The shared nullability rule (U's rule, repaired on V's path) permits only stored
address bits/constant bit operations after a proved bounded input requirement;
numeric NULL tests, returned bits and reconstructed addresses still refuse.
It grants no stored-pointer capability. Family instructions remain unchanged;
nine globals verify at 584 processed instructions, baseline rejects at 582.
The first differential used the source name instead of the emitted BTF name:
it admitted but executed no BPF cases; the corrected invocation matches all pairs.

[CSV](VMA-REAL-CALLERS-20261013.csv) cites compressed raw
`results/v-vma-real-callers-20261013/`: all attempts, serial logs, objects,
commands and source/tool/image hashes. Private relink rebuilt 19 header-dependent
objects, yielding one VMA and one 8-member verifier record; this is no isolated
kernel/compiler gain. LLVM 18.1.3; L1 source `412d5c22e643`; selected source from
WK `20261013T140427Z`. No kernel patch, budget/per-CPU change, new KOperation or
whole-image run. Original execution, closure and BusyBox gains remain unproved.

The collector had attributed both aggregate stores to `rb_node +24`, outside
that type. It now consumes the validated prepared container view, yielding
`vm_area_struct.shared.rb_subtree_last`, offset 160, size 8. Source/class/offset
mismatches refuse; 36 existing field controls and generic container controls
pass, including a store before the embedded member. The latest three-object
KVM check loads this row with identical objects and retains the stops above.
It grants no pointer, nullability or lifetime fact. Compressed source tables,
controls and guest output are under `field-authority-scoped/` in the same raw run.
