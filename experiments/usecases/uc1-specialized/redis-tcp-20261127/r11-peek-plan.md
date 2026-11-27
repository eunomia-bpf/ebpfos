# Eleventh version: initialized bounded receive staging

R10 receive stops at the numeric-parser byte load with a cursor5200 from
the peek buffer base17440, reaching map end22640. The unchanged Native
callee has an unconstrained positive int return in that replay; no relation
between the requested4096-byte maximum and its return has been established
for the checker. The source must not manufacture such a return contract.

R11 clears the existing4096-byte peek buffer before the same Native call
and parses its requested window, min(len,4096). This adds initialization,
not a validation branch, loop cap, Native contract or change to the
compiler/verifier. The actual Native return still controls the existing
error branch, the real subsequent receive and stream accounting. Send,
cleanup, maps, parser and publication premises are unchanged.

The source argument is limited to RESP2 command framing. Every supported
command ends in a CRLF after its final bulk argument. A zero-filled suffix
cannot supply either byte, so a positive parse of the padded window must
end within the bytes actually peeked. Complete commands return the same
frame length and arguments; partial input may change from incomplete to
invalid, but neither result selects the fast path. Binary bulk contents
and pipelining remain permitted. This argument assumes the actual Native
callee writes the bytes it reports and does not write beyond its requested
window, as required by the existing source, not a new verifier annotation.

The existing host diagnostic now compares every exact and zero-padded
prefix of binary GET/SET and CONFIG commands, plus a full window of leading
numeric zeros. It asserts only preservation of positive complete-frame
results. ASan/UBSan is a host diagnostic, not admission or execution proof.
Compile with the existing producer, then retain the first ordinary/item19
report. All prior failures stay. Added buffer clearing has an unmeasured
cost; no benefit, publication, cache hit or request measurement is claimed.
