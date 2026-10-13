# Resume a glob matcher inside its star and character-class loops

## Question

Can the existing loop cut admit `glob_match_str` while preserving its
last-star retry position, partly scanned character classes and bounded text
end? Completed WK `084455Z` records this previously unmeasured function on
**838 overlapping BusyBox paths**, state `not_checked`, cause `verifier_limit`.
The private uncut entry below reproduces a jump-limit refusal; this is not a
change to WK's own-body or closure totals. [priority.csv](priority.csv)
retains the selection.

WK's STATUS still names the same leading BusyBox bit/allocator loop blockers;
their READMEs already have measurements, as do the previous BusyBox next-layer
functions. This parsing function comes from WK's remaining BusyBox-path
failures. Existing prototype READMEs were checked before selecting it.

## Setup

Extract only the actual three-argument canonical LLVM 18.1.3 body from
`/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc`; its source is
`kernel/lib/glob.c`. There are no source callees or globals to substitute.
C++ [shape.cpp](shape.cpp) clones that body into a record entry and invokes
[the existing generic cut](../integer-parser-verified-steps/shape.cpp)
unchanged. The 784-byte record uses the existing full-width saved-value scheme;
no carried-state encoding is refined.

Run the original native body in one four-vCPU, 1-GiB KVM guest. A separate
native observation clone records each byte load and counts only taken source
backedges. The original still performs its own uninstrumented loads. A second
KVM guest admits and executes the uncut/split forms through the stock verifier
and JIT, with private read adapters. Both guests receive identical string
bytes and end-pointer choices. A bounded fixture has nonzero bytes after its
end, and need not have a NUL terminator there.

The 2,394 fixtures have explicit expected Boolean answers:

| Fixtures | Cases |
|---|---:|
| All 64 Linux `kernel/lib/tests/glob_kunit.c` cases, unbounded and bounded | 128 |
| Escaped literals for bytes 1–255, equal and different bytes, both text modes | 1,020 |
| Unsigned byte ranges 0x80–0xff and their complements, all 256 bytes, both modes | 1,024 |
| Consecutive stars, 1/2/8/32/128, before a literal suffix | 80 |
| Character classes with 1/2/8/32/128/1,024 spans; early/late match and no match | 36 |
| Repeated failed suffixes after a star, followed by success or final failure | 36 |
| Exact literals through 1,024 bytes | 10 |
| Missing class terminators, escapes, reversed ranges and ordinary slash/dot handling | 30 |
| End pointers 0–3 bytes into the same text | 24 |
| Embedded NUL before a bounded end | 6 |

Expected kernel cases are in [kernel_cases.h](kernel_cases.h); additional
fixtures and expected answers are ordinary C++ test setup in
[control.cpp](control.cpp). No pattern matcher is reimplemented for the BPF
form. There are 1,209 bounded and 1,185 unbounded fixtures; 1,217 expected
matches and 1,177 expected failures. Completion, invalid-phase and pending
result checks accompany every compiled comparison.

## Result

| Form | Admission | Processed instructions | BPF slots | JIT bytes | Comparisons | Pending returns |
|---|---|---:|---:|---:|---:|---:|
| Actual loop body through the same private reader | rejects at 8,193 jumps | 221,196 | — | — | 0 | 0 |
| One verified step | accepted | 737 | 541 | 3,206 | 2,394 | 38,984 |
| Sixteen ordinary calls to that step | accepted | 857 | 604 | 3,491 | 2,394 | 2,304 |

The baseline returns -E2BIG. Both accepted forms receive named independent
success for the step; the sixteen-call group also verifies on its own.
The instruction budget remains **1,000,000**. All **4,788 separate-native/JIT
comparisons pass**, zero errors, preserving exact Boolean results, input
bytes and **168,654 ordered byte reads**. All 2,394 original native calls
also match the expected answers and the observation clone. Each compiled form
reproduces 50,923 pattern reads and 33,404 text reads. No observed pattern read
passes its NUL, and no bounded text read reaches or passes its end pointer.

| Source loop | Native taken backedges | Single-step pending returns | Sixteen-call pending returns |
|---|---:|---:|---:|
| Token/retry loop | 28,806 | 28,806 | 1,704 |
| Consecutive-star loop | 2,864 | 2,864 | 160 |
| Character-class loop | 7,314 | 7,314 | 440 |

All three phases return and resume in both forms. The largest fixture needs
3,633 single-step or 227 sixteen-call pending returns; none hits the external
fixture guard. Every pending read sequence is an exact prefix of the native
sequence; done/invalid entries leave all bytes unchanged. First builds and
both guests pass. No admission retry, source cap or chosen semantic bound is
used. Maximum recorded reads in one original call are 7,269, below the
16,384-event diagnostic buffer.

Actual image: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0 and
binutils 2.42, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`;
LLVM 18.1.3/BPF `v3`. This diagnostic image differs from pristine upstream
and WK's L1 image. Verifier analyses and limits are unchanged.

## Exact transformation for U

C++ labels the original blocks before cloning. LoopInfo selects these three
natural backedges; all PHI incoming values are stored before pending returns.

| Phase | Cut edge | Work already completed before suspension | Resumption |
|---|---|---|---|
| 1 | `glob_match_str.bb.21 -> glob_match_str.bb.1` | Select the next pattern/text pointers and latest star's pattern/text retry pointers. A mismatch has already reset the pattern to the last star and advanced its retry text by one. | Re-enter the outer header with those four saved pointers; recompute the source text-end predicate for the new text position. Do not replay the completed branch; the next source iteration may reread bytes as required by a retry. |
| 2 | `glob_match_str.bb.6 -> glob_match_str.bb.2` | Read the byte after `*`; a NUL there has already returned true. Otherwise advance the pattern, set `back_pat` to that successor and `back_str` to the current text. The text pointer has not advanced. | Resume the repeated-star header with the saved pattern and retry pointers, current text and already computed read-eligibility predicate. Perform the next source token reads, including its second read of the lookahead address as a token. Do not repeat the completed lookahead operation. |
| 3 | `glob_match_str.bb.13 -> glob_match_str.bb.9` | Finish one class span, including range lookahead. Update the accumulated match byte, load the next span's first byte, advance the class cursor and test whether that byte closes the class. | Resume with saved match, cursor and already loaded next span byte. Preserve the current text byte, inversion flag and enclosing pattern/retry state. Do not restart the class or reload the next span byte. |

The source deliberately rereads the current text byte on successive stars,
and reads a star's lookahead address again as the next token. The cut preserves
those distinct load operations; it does not reuse the lookahead value to omit
a source read. Backtracking also deliberately rereads pattern/text bytes.

The repeated-star loop is inside the token loop. Its text cursor stays fixed,
so the source hoists `end == NULL || text < end` outside that inner loop.
Phase 2 must retain that value as well as the original optional end pointer.
At a bounded end, the source supplies a virtual zero byte and performs **no
text load**. The split preserves this path, including trailing-star success.

The class loop continues scanning even after finding a matching span, because
it still needs the closing bracket. Its accumulated match byte and inverted
flag therefore survive phase 3. A missing terminator or a range ending in
NUL takes the original literal-`[` path with the original pattern successor;
it does not invent a parse error or consume the partially scanned class.
A closing bracket branches to the original match/inversion test, with no
phase-3 pending return on that exit.

Literal, escaped-literal and class mismatches may use the last `*` retry
point. Saving only the current pattern/text cursors loses that point. Save
both `back_pat` and `back_str`; the outer latch selects updated retry values
before phase 1. Success and source failure store the full i1 answer as 0/1,
set phase 4 and return done. Source exits never become pending returns.

The record contains **98 cells, 784 bytes**: 24 cross-block values, 49 PHIs
and 19 existing generic PHI reload spills. Cell 0 is unused; 1/2/3 hold
pattern, text and optional end; 4 is phase; 5 is answer. Every saved cell is
64 bits; narrow i1/i8 values are zero-extended on storage and truncated on
reload by the unchanged cut. Key source cells are:

| Cells | Saved values |
|---|---|
| 6–8 | Captured pattern/text/end pointers |
| 9–10 | End-is-NULL and current text-read eligibility |
| 16 | Character-class inversion flag |
| 23–24 | Updated class match byte and advanced class cursor |
| 30–33 | Outer header's pattern, text, `back_pat`, `back_str` PHIs |
| 34–36 | Repeated-star header's pattern, `back_pat`, `back_str` PHIs |
| 42–46 | Enclosing class text byte, pattern positions and retry pointers |
| 47–49 | Class header's accumulated match byte, cursor and loaded span byte |
| 50–52 | Span's selected next byte, cursor and range upper endpoint |
| 74–77 | Outer latch's selected retry/pattern/text values |
| 78 | Source Boolean result PHI |
| 79–97 | Generic PHI reload spills needed when resuming inside nested loops |

[saved-values.csv](saved-values.csv) records **every** cell's actual defining
instruction and PHI inputs, including other literal/escape/class exits;
[source-values.csv](source-values.csv) links all named values to pre-cut IR.
The sixteen-call wrapper contains a straight-line sequence of ordinary calls,
returning early on done/invalid status. The external driver re-enters until
source completion; it does not truncate a match or retry count.

## What it teaches

A parser can have several distinct progress positions: current token, last
star retry, and current class span. Nested suspension must preserve the
positions and loaded bytes of its enclosing parser, not merely an induction
counter. This example also shows why an end-pointer test and a byte read are
different source operations: bounded end synthesizes zero without a load.
The existing generic cut handles these source distinctions without a new
encoding or per-function compiler rule.

These are immutable private strings and diagnostic read adapters. Live caller
pointer bounds/lifetimes, typed saved pointers and compiled runtime re-entry
remain open. No product code, full-image batch, native-set registration or
new KOperation is added. WK must measure any compiler integration gain.

[Short analysis](analysis.md), [measurements](measurements.csv),
[boundaries](boundaries.csv), [native edges/read bounds](native-edges.csv),
[native results](native.csv), [compiled comparisons](cases.csv) and
[attempts](attempts.csv) accompany compressed raw
`results/proto-glob-match-20261013-01/`. The source-only extraction is retained
under `results/proto-glob-match-20261013-preflight/`; both are cited in the
analysis. Python is limited to orchestration and report extraction.
