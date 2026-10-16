# U, V, P and RT

U/P: `decisions.h` resolves independent pairs of i32/i64 selects with the same
scalar ICmp condition. Both roots must share a block, and every selected
operand must already be available before the first root. Loads/effects/calls
between roots, pointers, wider results, different conditions and unavailable
inputs refuse. No Linux or generated helper name selects the rule.

Exact shape: split at the first selection; the predecessor branches on one
freeze of the original condition to two empty arms. Both arms enter the join.
Replace each select with a PHI using its original true/false operands on those
arms. Leave every operand computation and original effect in place. Preserve
source metadata except select branch weights, which are not PHI metadata.
Freezing avoids introducing immediate branch UB from an old poison select;
it refines undefined choices and changes no defined input result.

The helper's four pairs become four decisions before inlining. Normal
InstCombine/ADCE for the unchanged complete-product rewrite run afterwards.
The ordinary backend then schedules the paired updates on the same branch:
four repeated CMP/Jcc pairs and associated operand/boolean copies disappear.
Apply late enough that SimplifyCFG does not simply recreate independent selects;
compare emitted code, rather than assuming an IR diamond guarantees a gain.

Same retained source body:394→369 instructions,1266→1197B,30→26 comparisons,
54→50 jumps,26→25 stack operands; ten spill slots unchanged. Source-attributed
normalization region46→22 instructions, with scheduling attribution caveats.
All141 non-source/non-driver functions retain identical normalized code.
No outlined arithmetic call, global load or saved inter-program loop record
is added. The old divider fallback, both digit corrections,26 protected-read
instructions, six NULL-check instructions and two source native calls remain.

Each BPFv3 arithmetic form matches65,536 separate native q/r records; all
32 normalization shifts and three invalid controls are covered. The full-result
fixture also shrinks917→892 JIT bytes. These checks are not a scheduler-state
differential or timing result.

This is a compiler prototype outside the product. Its four-pair instance is
not evidence that every integer select pair should branch: code size, register
pressure, proof work and actual target behavior still need checking. Source
upper-word/signed product corrections and the divider's native fault obligations
remain separate; do not alter them while integrating this shape.

V/U: typed input/lifetime/nonnull obligations remain. No check is removed merely
because native Linux uses a direct load. RT: reuse the recorded recipe and your
existing observer-free group controller; no call-path lookup/lock/argument
adapter is introduced. Native lock/unlock calls are source operations.
The historical image cap2048 is unchanged; upstream256 replay, complete827
activation and the few-nanosecond target remain open. No timing study here.
