# Read-only object arguments

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Preserve a read-only argument's complete BTF object view when the function writes elsewhere; bind new interfaces from exact source parameters | Pending WK; eight arguments change in eight of the 141 scalar-failure functions | 2,048 separate-native KVM pairs, zero differences; 1,240 distinct results |

The existing untrusted BTF contract and complete read-use/layout proof remain.
Writes through that argument, mismatched prototypes/layouts, ambiguous names,
pointer exports and qualified interfaces retain their exclusions. No pointer
cast, trust, nullability fact, kernel change or KOperation is added.

The eight scoped originals retain identical instructions and existing object
contracts; typing is idempotent. Twenty host controls pass, including separate
output writes, new interfaces, layout mismatches and unchanged writer refusals.

The shared control verifies eight globals at 514 processed instructions.
Its baseline also matches 64 native cases through outlined readers; this is
semantic compatibility, not original admission gain. An initial pointer/NULL
selection rejects its emitted pointer mask before execution and is retained.
LLVM 18.1.3; L1 `11d33b167c3e`, native Linux `b068d04e3e74`; limits unchanged.

[Key CSV](READ-ONLY-OBJECT-ARGUMENTS-20261013.csv) cites compressed raw members in
`results/v-read-only-object-arguments-20261013/raw.tar.gz`. WK `212637` supplies
the saved failures; no original load loop or whole-image run was launched.
