# VMA rotate and real callers

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Find contract fields through anonymous BTF records | 0/3 originals; emits enclosing contract; WK pending | Originals reject before execution |
| Require bounded input memory despite stored address bits | 0/3 originals; callback 151 clears NULL stop; WK pending | 2,048 separate-native KVM pairs, zero differences |

**Current stops:** rotate: `arg#0 requires BTF object offset 136` from its
map diagnostic caller; callback 151: `R2 invalid mem access 'scalar'` after
loading its parent word; callback 152: `R8 invalid mem access 'scalar'`.
Saved WK `wk-20261013T084455Z` had rejected rotate beyond `rb_node +24`.
All three scoped KVM checks retain actual callback/rotate bodies and admit none.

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
