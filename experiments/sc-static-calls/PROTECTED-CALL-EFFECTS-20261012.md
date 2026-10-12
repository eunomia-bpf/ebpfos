# Compiled CALL source effects

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Index protected CALLs as direct source calls, normalize their actuals and registration operands, retain callee writers | WK pending; no admission claimed | Frozen before/after on `_copy_from_user`, `_copy_to_user`, `rep_movs_alternative`: two duplicate opaque writers removed, six inputs recovered, all six callee store classifications unchanged |

The compiler's callee operand is neither formal zero nor an address escape.
Private callable inputs can close over their actual producers; genuine
escapes still refuse. Static-call updates and tracepoint registrations use
the normalized operands too. Missing bodies and malformed records remain
opaque. The existing generic controls fail before the rule and pass after it,
including protected key updates, registration rendering, address escapes
and preservation of real callback stores. Initial registration checks had
reporting disabled; the corrected control enables it. A separate wrong-input
filename attempt is retained as a diagnostic failure.
The plugin builds and the test source passes its syntax check.

Only three named bodies materialize from WK's leased prepared cache input
`3fba83f51a52d2a6c26c6f0a955f962ba538f7c0574a572a31d146b47e41a4c9`.
Compiler dependencies are frozen at `2b6f2efae` (LLVM 18.1.3). Module/native
caller and memory uncertainty remain; APIC dispatch stays open. No full
compiler round, canonical asset copy or KVM run was started.

[Key CSV](protected-call-effects-20261012.csv). Raw commands, frozen versions,
paired queries, generic controls and input receipt:
`results/sc-protected-call-effects-20261012T052111Z/`, retained compressed as
`results/sc-protected-call-effects-20261012T052111Z.tar.gz`.
