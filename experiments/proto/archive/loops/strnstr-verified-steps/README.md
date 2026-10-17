# Returning steps for length-limited substring search

## Question

Can the unchanged generic loop cut admit canonical `strnstr` and its real
inlined comparison while retaining the outer candidate when a nested
comparison returns pending? Does it preserve word-to-byte fallback and the
source's length-limited search across embedded NUL bytes?

Completed WK `wk-20261013T025513Z` records an own-body `verifier_limit`
rejection: the jump sequence is too complex. Its BusyBox closure table puts
this callee behind 843 overlapping paths. A recorded path begins at
`kmem_cache_alloc_noprof` (1,089 trace events), proceeds through tracing
initialization and filter callbacks, then
`filter_build_regex -> regex_match_middle -> strnstr`.
[priority.csv](priority.csv) retains every recorded edge. This is WK's
closure graph, including callback alternatives; the trace does not establish
that this particular chain executed. The 843 paths are not dynamic callee
counts or predicted admission gains. Existing READMEs contained no measured
question for this function.

## Small setup

Extract only `strnstr` and its actual `memcmp` callee from the canonical IR
at `/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc`. Needle-length
scanning is already inlined in the canonical body. C++ LLVM code in
[shape.cpp](shape.cpp) inlines the actual comparison for BPF and observed
native emission, then uses the existing
[generic cut](../integer-parser-verified-steps/shape.cpp) unchanged.
The separately executed native original keeps its real comparison call;
rename that helper symbol to avoid replacing the controller's libc symbol.
There are no rewritten source algorithms, new KOperations or product changes.

The controller runs 3,241 private input fixtures: counts and needle lengths
around 8/16/32-byte boundaries, aligned and unaligned starts, empty and
too-long needles, early/middle/last matches, misses and long equal prefixes,
overlapping matches, a match just outside the supplied count, embedded NUL
bytes, all 255 nonzero byte values, long 4,095-byte inputs, full-width counts
with early completion, and eleven aliased needle/haystack inputs.
The model enumerates candidate positions and tests byte equality; it does
not reproduce the source's word scan or word-to-byte fallback.

A private access adapter checks byte and eight-byte loads, preserving their
unaligned little-endian values and recording offset, width and value. BPF
uses private scalar addresses into a bounded map image, not live kernel
pointers. The original native body, its observed clone and the independent
model agree. A separate real KVM run loads the BPF objects and executes their
entries with `BPF_PROG_TEST_RUN`, using the saved native read sequence.
No native source call supplies the compiled search result.

## Exact transformation for U

The source has four loops after inlining. Label each original function's
blocks before inlining; `.i` labels denote the real comparison's inlined
blocks. Demote cross-block values, demote PHIs, and demote generated PHI
reloads used outside their header. All incoming PHI stores execute before
a taken back edge returns pending. Redirect only the following edges:

| Phase | Exact cut and source condition | Saved state | Direct resumption |
|---|---|---|---|
| 1 | Original `strnstr` block 4 (`bb.1`) to itself after a nonzero needle byte | Next needle cursor; original input and needle pointers; full-width count; length/return exit joins | Read the next needle byte. Do not reread the preceding bytes or restart the length scan. The terminating NUL follows the original forward exit, which computes the pointer difference once. |
| 2 | Original `strnstr` block 20 (`bb.5`) to `.preheader` (`bb.4`), after comparison differs and the decremented range is still at least the needle length | Candidate pointer plus one; remaining range minus one; fixed needle pointer and computed length; nested/return joins | Initialize the comparison for the next candidate. The range comparison and decrement have already happened before pending; do not repeat them or the length scan. |
| 3 | Original `memcmp` block 11 (`bb.2.i`) to `.preheader` (`bb.1.i`), after equal words and more than seven bytes remain | Both comparison cursors plus eight; comparison count minus eight; outer candidate and remaining range | Read the next pair of eight-byte words. Keep the outer candidate unchanged; do not restart this comparison or advance the candidate. |
| 4 | Original `memcmp` block 29 (`bb.6.i`) to `.loopexit6` (`bb.5.i`), after equal bytes and a nonzero decremented comparison count | Both comparison cursors plus one; comparison count minus one; outer candidate and remaining range | Read the next byte pair. On a mismatch, follow the original comparison exit, which advances the candidate only after the comparison finishes. |

On a differing word, the source does **not** advance either comparison
cursor: the forward branch starts byte comparison at that same word's
addresses. It retains the full comparison remainder. After equal words
exhaust the word scan, the original remainder joins feed the byte scan.
A completed equal comparison returns the saved outer candidate; a completed
unequal comparison may take phase 2 or finish with NULL. Empty needles
return the original input pointer, even for count zero. Needle length is
read before the source checks whether the supplied count is sufficient.
The candidate scan has no haystack-NUL test; adding one would change Linux.

The unchanged record is **46 full-width 64-bit cells / 368 bytes**, including
40 spills. Four source loops become zero loops in the returning step.

| Cells | Contents |
|---|---|
| 0–2; 3 | Original haystack pointer, needle pointer and 64-bit count; reserved unused argument |
| 4; 5 | Phase (0 start, 1–4 resume, 5 complete); result pointer bits |
| 6–19 | Fourteen original cross-block values, including arguments, computed length and advanced cursors/counts |
| 20–37 | Eighteen source PHIs: length cursor, outer candidate/range, word/byte cursors/counts, remainder/return joins |
| 38–45 | Eight generated cross-block PHI reloads, from cells 23, 22, 26, 25, 24, 35, 34 and 33 |

Cell 20 holds the needle scan cursor; cells 22–23 hold the outer remaining
range and candidate. Cells 24–26 hold the word comparison's two cursors and
count; cells 33–35 hold the byte comparison's count and two cursors. Cells
27–32 preserve the word remainder and mismatch joins. Cell 36 holds the
comparison result and cell 37 the final search pointer.
[saved-values.csv](saved-values.csv) maps every saved cell to its exact
definition and all PHI incoming values; [source-values.csv](source-values.csv)
retains the surrounding definitions. The carried-state encoding is unchanged.

Status is 0 pending, 1 complete, 2 null record or invalid phase. Pending
returns leave result cell 5 unchanged. Completed/invalid reentries make no
changes. The second form makes at most sixteen ordinary step calls per
entry, stopping on completion or invalid status. There is no new source-work
cap. Diagnostic ceilings of 32,768 driver entries and 8,192 observed loads
fail instead of publishing a shortened result.

## Result

| Form | Admission | Processed instructions / unchanged limit | BPF instruction slots | JIT bytes | Comparisons | Pending returns |
|---|---|---|---|---|---|---|
| Uncut observed source | Rejected: 8,193 jumps too complex, load -7 | 207,014 / 1,000,000 | — | — | 0 | — |
| One returning step | Accepted | 334 / 1,000,000 | 251 | 1,476 | 3,241 | 226,610 |
| Up to sixteen calls | Accepted | 397 / 1,000,000 | 314 | 1,761 | 3,241 | 13,349 |

Both global steps verify independently; the sixteen-call group verifies
independently too. All **6,482 compiled comparisons** match separate Linux
execution and the observed read prefix after every entry: **966,162 ordered
loads**, including **308,200 eight-byte loads**. Results, input bytes, access
checks, test runs, pending-result preservation and complete/invalid reentries
have zero errors. There are 1,379 non-NULL and 1,862 NULL results per form.

| Returning phase | One step | Sixteen-call group |
|---|---|---|
| Needle scan | 77,988 | 4,019 |
| Next candidate | 85,035 | 4,962 |
| Next word pair | 26,441 | 2,530 |
| Next byte pair | 37,146 | 1,838 |

Every phase returned and resumed in real BPF entries in both forms. Maximum
pending counts are 4,611 / 288; maximum observed loads are 8,192. In 142
fixtures, the source finds a match after an embedded NUL byte; both compiled
forms preserve it. Sixteen cases have counts greater than 32-bit unsigned
maximum and finish early. Eleven aliased inputs agree as well.
See [measurements.csv](measurements.csv), [coverage.csv](coverage.csv),
[reads.csv](reads.csv), [special-cases.csv](special-cases.csv) and
[cases.csv](cases.csv).

## What it teaches and scope

A nested comparison must retain the outer candidate and range while its
inner cursors advance. Resume the original header; preserve the mismatch
forward edge that restarts byte comparison at a differing word. Reset inner
cursors only when the completed comparison advances to a new candidate.
Count exhaustion and needle termination are separate source conditions;
haystack NUL is not an exit for this canonical body.

This measures stable private input buffers. It does not establish live
kernel bounds/lifetime, typed source access, caller contexts, continuation
placement, runtime reentry or component replacement. Fixture access checks
are observation transport, not product memory lowering. No whole-image
admission or closure gain is measured.

Clang/LLVM 18.1.3 targets BPF v3. Both guests use existing Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63, image SHA-256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
This dirty diagnostic image is distinct from WK's current L1 image and
pristine upstream. Verifier analyses, JIT and budgets are unchanged for this
prototype; [context.csv](context.csv) records the actual identities.

## Evidence and reproduction

[analysis.md](analysis.md) and [inputs.csv](inputs.csv) cite
`results/proto-strnstr-20261013-preflight/` and
`results/proto-strnstr-20261013-01/`. Raw source leaves, frozen code, commands,
objects, verifier logs and separate KVM output are compressed and untracked.
Canonical whole IR, BTF and images are reused in place. The first execution
pair completed without source, controller or object repair.

```sh
python3 experiments/proto/archive/loops/strnstr-verified-steps/run.py --out results/proto-strnstr-rerun
python3 experiments/proto/archive/loops/strnstr-verified-steps/extract.py --raw results/proto-strnstr-rerun --preflight results/proto-strnstr-20261013-preflight
```

The runner accepts `--source` for a compressed selected-leaf bitcode file.
It never runs a whole-image batch. The extractor's exact source-cell mapping
is reporting code and does not change executed objects or the generic cut.
