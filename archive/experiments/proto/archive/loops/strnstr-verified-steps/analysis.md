# Measured length-limited substring search

Completed WK `wk-20261013T025513Z` reports `strnstr` rejected with
`verifier_limit: The sequence of # jumps is too complex.` Its 843 overlapping
BusyBox closure paths and recorded chain from traced `kmem_cache_alloc_noprof`
are retained in [priority.csv](priority.csv). The chain includes tracing
callback alternatives, ending `filter_build_regex -> regex_match_middle ->
strnstr`; it does not establish dynamic execution of that chain.

Raw `results/proto-strnstr-20261013-preflight/` contains the single canonical
function/helper extraction, textual IR and extraction log. No guest ran
during preflight. Raw `results/proto-strnstr-20261013-01/` retains the first
complete pair: frozen source and unchanged generic cut, commands, emitted
objects, native observations, verifier logs, exported files and KVM serial
output. Both directories are compressed and indexed by
[inputs.csv](inputs.csv). No whole-image run or canonical asset copy occurred.

Separate real KVM runs completed 3,241 original native calls, 3,241 observed
clone calls and 6,482 BPF comparisons. The actual native comparison symbol
is isolated from libc; its original body still executes. Original, observed
and independent byte-equality model agree. The first pair needed no source,
controller or executable repair. Initial report extraction incorrectly
expected every uncut load failure to return -22; the retained failure is -7
for jump complexity. Correcting only that report assertion completed extraction.

The uncut observed source rejects after 8,193 jumps / 207,014 processed
instructions. The one-step and sixteen-call forms admit after 334 / 397
processed instructions with unchanged 1,000,000 limit. Both named global
steps and the global group verify independently. Four source loops become
zero step loops; the unchanged full-width record has 46 cells, 368 bytes
and 40 spills. See [measurements.csv](measurements.csv).

All four cut phases return and resume through BPF entries in both forms.
One-step counts are 77,988 needle-scan, 85,035 candidate, 26,441 word and
37,146 byte pending returns; grouped counts are 4,019 / 4,962 / 2,530 / 1,838.
Maximum pending counts are 4,611 / 288. Across both forms, 966,162 ordered
loads match, including 308,200 eight-byte loads. Every returned entry's
read prefix matches the native observation; final input preservation,
results, access status, pending result, complete/invalid reentry and test-run
errors are zero. [native.csv](native.csv), [cases.csv](cases.csv),
[reads.csv](reads.csv) and [coverage.csv](coverage.csv) retain those counts.

Each form has 1,379 non-NULL and 1,862 NULL results. There are 142 successful
matches beyond an embedded NUL byte, sixteen above-32-bit counts with early
completion and eleven aliased inputs. Long equal prefixes exercise word
advance and byte fallback at the same differing-word addresses. The largest
fixture reaches the 8,192-load diagnostic capacity without overflow.
[special-cases.csv](special-cases.csv) retains the source-visible boundaries.

[README.md](README.md) gives exact edge conditions, saved state and direct
resumption. [boundaries.csv](boundaries.csv), [saved-values.csv](saved-values.csv)
and [source-values.csv](source-values.csv) map the record for U. The result
shows that nested comparison cursors can advance across returns while
retaining the outer candidate, range and forward exits. It does not refine
the existing encoding or infer a new source-work bound.

Clang/LLVM 18.1.3 emitted BPF v3. Both guests use the same existing dirty
Linux #63 diagnostic image, distinct from WK's current L1 image and pristine
upstream; [context.csv](context.csv) records its full identity. Stock verifier
analyses, JIT and budgets remain unchanged. No new KOperation is built.
Stable private inputs and checked fixture accesses do not establish live
kernel pointer lifetime/bounds, caller context, runtime state placement or
reentry, component replacement or a whole-image admission gain.
