# Access-window and REP contracts, 2026-10-12

[October 13 queued-image follow-up/CSV](copy-contracts-20261013.md) confirms
the retained contracts and records the shared loader ownership repair.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| STAC returns a non-null opaque reference; CLAC consumes it without granting memory authority | 0; U/V own hub argument contracts, WK measures originals | Existing [window family](file-user-windows-20261012.md): 1,024 separate-native/L1 pairs, zero differences. Ten fresh load controls pass, zero executions. |
| REP checks both byte extents and requires non-null buffers when count is nonzero | 0; no production rule changed | Existing [REP family](rep-flags-20261012.md): 1,024 separate-native/L1 pairs, zero differences. Six fresh NULL/maybe-NULL load controls pass, zero executions. |

Literal NULL source/destination reject at count eight and admit at count zero.
HASH lookup sources retain `map_value_or_null`: eight-byte copies reject at
`arg#2`, zero-byte copies admit. The initial ARRAY lookup admitted, causing the
controller's expected-rejection assertion to fail. Its constant in-range key
is already non-null under `can_elide_value_nullness`; this was a mistaken
control expectation, not a contract failure. Raw retains that attempt.

The window's acquire service has no `KF_RET_NULL`; close rejects NULL. Its
empty token rejects byte reads/writes, and opening the window does not admit
a direct NULL dereference. REP's proof copies the same byte count to both
checked service arguments; `arg:nonnull-size` and source `arg:readonly` remain
on the real service. It consumes kernel buffers; STAC does not turn a scalar
user address into one. V must retain the directional source role and checked
user-address consumer when applying U's inferred contracts to the copy hubs.
This audit establishes no inference over real callers or writers.

An LLVM 18 host check of `projectRegisterResults` removes an encoding operand
and a forwarded pointer result: the retained buffer moves from argument one
to zero with `nonnull` and `dereferenceable(1)` intact; module verification
passes. Ordinary parameter attributes are remapped by `CloneFunctionInto`.
No compiler patch is needed for this case.

Raw: `results/p-nonnull-contracts-20261012/`, retained compressed as
`results/p-nonnull-contracts-20261012.tar.gz`; [key CSV](nonnull-contracts-20261012.csv).
All fresh KVM controls used fixture-free Linux 7.1.8 #28, kernel `fd131b2a4`,
canonical configuration and the frozen IDTR-round plugins; exact image/BTF
hashes and commands are retained. Prior differential runs are cited, not
re-executed. Guests used `GuestProcess`, bounded timeout, power-off and host
cleanup; no owned guest survives. No whole-image run or canonical asset copy.
