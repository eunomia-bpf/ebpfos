# U, V, P and RT

P/U: the wide-divisor branch of the two-digit unsigned128/64 divider can count
leading zeros in `unsigned(divisor>>32)` instead of repeatedly shifting the
entire64-bit divisor. The existing `divisor>=2^32` branch proves that word is
nonzero. Apply unsigned32-bit steps16,8,4,2 and a final one-bit count update;
then normalize the full divisor with one64-bit shift. `normalize.h` is the
exact implementation. Keep the other paths, both corrections per digit, result
words, source fault obligations and original fallback unchanged.

The prior generic LLVM recurrence recognizer still selects only the exact
old64-round quotient loop, with its sole live quotient and no extra effects.
This experiment changes the pure imported arithmetic helper, then inlines it;
no new function-name product rule or native helper is introduced. Integrate at
the decoded DIV64r/source arithmetic producer, rather than recognizing Linux
function names. The complete-product rewrite is composed unchanged.

On the same retained RT body:402→394 machine instructions,1309→1266 JIT bytes,
four fewer MOVABS constants,28→26 stack operands, ten spill slots unchanged.
All141 non-source/non-driver bodies keep identical normalized code. Native
calls,26 protected-read instructions and six NULL-check instructions remain.
The JIT source-line table and every machine edit are committed; source-line
attribution includes normal scheduling and is not an executed instruction trace.

This is a smaller arithmetic implementation, not a frame-size or nanosecond
result. The standalone full-result fixture with no explicit BPF CPU grows
932→973B; the saving is established for this BPFv3 quotient-only component,
not all arithmetic contexts. Repeated comparisons for the shift count and shifted value remain in
the emitted code. A future generic compiler change could share those decisions;
this prototype does not claim that removal.

V/U: no real object/lifetime/CPU-domain proof is added. Required protected reads
and NULL checks stay intact. No implication for the newer typed-global image
or WK closure count follows from this older component.

RT: the existing observer-free whole-group controller is reused, without a new
call-path mechanism. No per-call lookup, lock or argument adapter is introduced.
The source still calls its native lock/unlock operations. RT owns the complete
827-member publication and source execution count. Use the recorded recipe
rather than deleted raw derived objects. Diagnostic image loads retain the
historical2048 cap; coherent upstream256 replay remains open.
