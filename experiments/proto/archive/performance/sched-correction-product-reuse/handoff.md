# U, V, P and RT

U/P: `reuse.h` recognizes ordinary i64 products `x*y` and `(x±1)*y`, including
commuted operands and explicit subtraction. It has no Linux/helper-name rule.
Two matches occur in `cputime_adjust`, one in each quotient digit's correction.
The full quotient/remainder fixture has the same two matches.

Exact shape: find the nearest common dominator of both products; insert before
the first product there, or before its terminator when both are in descendants.
Require x/y availability and exclude EH-pad insertion. Form a new unflagged
base product, replace old base uses and replace the adjusted product by base±y.
Keep original nodes until all candidates are processed; then remove only
trivially dead instructions in changed functions. No CFG, load, store, call,
condition or verifier obligation changes. No InstCombine follows this rewrite
that could recreate the original multiplied expression.

The equality is modulo2^64. Do not copy old nuw/nsw flags to a product moved
outside its guard: that would introduce poison on previously defined paths.
Only y gains a use. Freeze y once per reuse site unless LLVM's existing
isGuaranteedNotToBeUndefOrPoison proves it defined at insertion. Use that same
frozen value for the product and add/subtract. x has one replacement use and
needs no additional freeze. The actual source pair needs two factor freezes.
Freezing removes no defined source behavior and adds no input assumption.

The undef control makes this obligation visible: with x1 and y undef,
`(x-1)*y` must remain0. Original/final optimize to `return0`; removing the shared
freeze optimizes to `return undef`. Defined source-input arithmetic comparisons
do not detect that compiler-semantic error. Ten positive/four negative LLVM
controls and1.4million host diagnostic comparisons pass, including undef-factor
and undef-x/zero-factor controls. Host diagnostics are separate from KVM.

Final source body:369→362 instructions/1197→1167B,13→11 static IMULs,
25→20 RBP accesses,10→9 slots/80→72B; DIV saves remain13 PUSH/12 POP sites.
Both corrected products use SUB. The high divisor word stays in RBX rather than
a frame slot. The old low-word slot is relocated, and its first reload also
disappears. A correct conservative two-input-freeze form instead has367
instructions/1189B/ten slots, so freeze placement matters to emitted code.

V: all26 protected-read instructions, six NULL-check instructions, six source
loads, four stores, two assembly blocks and two native calls stay. The old
64-round fallback and both quotient corrections stay. No bytecode, verifier,
JIT, native instruction contract or limit change occurs.

RT: use your existing direct group controller/object recipe. There is no new
entry mechanism, per-call lookup/lock, argument adapter or saved inter-program
loop record. The same135 bindings are a validation cohort, not growth of the
full active scheduler set. Typed-global/BPFv4 replay, full827 activation and
coherent upstream256-cap admission remain separate. No new timing or claim of
the few-nanosecond target follows from static code reduction.
