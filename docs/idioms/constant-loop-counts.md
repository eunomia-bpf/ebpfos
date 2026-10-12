# Constant loop counts

A pointer-equality loop may have a known constant number of iterations in
LLVM while its BPF pointer comparison does not prune the backedge in the stock
verifier. The observed assembly pilot is the ten-round table loop in
`blake2s_compress_ssse3`. Its first BPF object reaches a table read at offset
162 of a 160-byte read-only map after following an impossible eleventh round.
LLVM ScalarEvolution reports nine backedges. Raw failure and analysis:
`results/p-asm-blake-20261007/bpf-verifier.log` and `scalar-evolution.log`.

The C++ pass `constant_loop_counts.cpp` uses ScalarEvolution's exact,
unpredicated constant backedge count. It requires a loop preheader, one latch
and that latch as the only exiting block. It keeps every source instruction
and side effect, adds an unsigned 64-bit iteration PHI starting at zero, and
replaces only the latch branch condition with `iteration < backedges` (or its
inverse for the other branch orientation). Symbolic counts, multiple exits
and noncanonical loops remain unchanged. Counts exceeding 63 active bits are
left unchanged so the extra increment cannot wrap.

For every execution reaching the preheader, the original loop traverses its
backedge exactly N times, by the compiler's exact count analysis. Induction
gives iteration k at the kth visit to the header: the PHI starts at zero and
each backedge increments it once. The new condition takes the backedge for
k=0 through N-1 and exits at k=N. Both loops therefore execute the same blocks
in the same order N+1 times, preserving their memory operations, calls and
other effects. An entry branch that skips the loop still skips it. No bound,
runtime cap, failure path, verifier rule or instruction budget is changed.
LLVM's usual dead-code removal can discard the old condition computation only
where it has no other observable use.

This is a scalar induction-variable transformation keyed by IR and an existing
compiler analysis. It has no function-name cases or assembly-text matching.
Its execution coverage is recorded in the assembly lane's
[status](../../experiments/p-asm-files/STATUS.md); host tests alone are compiler
diagnostics, not kernel admission or an equivalence proof.

For sparse bitmap enumeration, `bitmap_scan_bounds.h` proves a different
bound before the zero-count intrinsic is expanded. The cursor starts at a
proved constant C below the source limit;
ANDing with an all-ones word shifted by that cursor clears every earlier bit.
A source check excludes the zero word. Its least set bit is therefore at least
the cursor and below the word width; adding one strictly advances the cursor.
The source unsigned backedge comparison supplies the maximum cursor. A
redundant iteration test exposes B-C visits for source limit B while retaining source exits and
effects. A merged cursor is accepted only when source zero checks prove its
progressing input reaches the backedge. The rule grants no memory fact.
[Core regression and separate-native control](../../experiments/u-imports/bitmap-scan-regression-20261011.md).
[Nonzero starts and separate-native control](../../experiments/u-imports/bitmap-start-20261012.md)
remove the earlier zero-only restriction: xstate starts at2 and permits62 visits.

The source may mask its cursor after adding one. That mask must retain the
largest possible `cttz(filtered_word)+1`, derived from the filtered word's
known high zero bits. AND 255 bounds that sum by eight: AND 15 preserves it,
while AND 7 can wrap it to zero and is refused. An unrestricted 64-bit word
still requires retaining 64. This refines the scalar progress proof and
grants no memory, phase or pointer fact. [CPU-scan regression pair and
separate-native control](../../experiments/u-imports/bitmap-cpu-regressions-20261012.md).

For a carried bitmap, `bitmap_word_progress.h` proves progress by the number
of set bits. The source must check the initial word is nonzero and take the
backedge only when the updated word is nonzero. The update must clear one
bit selected by the exact word's low-bit scan. A carried index must match
its word on both the initial and backedge inputs. The rule recognizes the
zero-count intrinsic or the complete scalar/vector binary-search arithmetic:
each successive low-bit zero test chooses the shifted or unchanged word,
and distinct power-of-two terms encode those choices without carries.
Unresolved index/word relations, stale scans and malformed terms refuse.
Literal undefined or poisoned initial words also refuse.

For a nonzero word this scan returns one of its set-bit positions. Clearing
that bit preserves every other bit and decreases the number of set bits by
exactly one. A32- or64-bit word therefore permits at most32 or64 visits.
The compiler retains the source branch and adds a redundant iteration
predicate at the latch. Source exits, accesses and effects remain; the rule
changes no verifier limit and proves no valid array access, pointer, publication
state or lifetime. The arithmetic recognition does not rewrite the scan.
[Timer core and separate-native control](../../experiments/u-imports/bitmap-word-20261012.md)
records one focused original admission, with next WK acceptance pending.
