# Measured sysfs equality scan and newline tails

Completed WK `wk-20261013T025513Z` records `sysfs_streq` rejected with
`loop_bound`. Its 843 overlapping BusyBox closure paths include a recorded
chain from traced `kmem_cache_alloc_noprof`, through initialization and
workqueue registration to `wq_affn_scope_store`. [priority.csv](priority.csv)
retains every edge and 1,089 allocator trace events. Callback reach is not
dynamic execution of that chain or a predicted admission gain.

Raw `results/proto-sysfs-streq-20261013-preflight/` contains the single canonical
leaf extraction, textual IR and extraction log; no guest ran. Raw
`results/proto-sysfs-streq-20261013-01/` retains the first completed separate
native/BPF KVM pair: frozen source, unchanged generic cut, commands, objects,
native oracle, verifier logs, exported data and serial output. Both directories
are compressed and indexed in [inputs.csv](inputs.csv). No source, controller,
object or reporting repair was needed for this pair.

There are 2,657 original calls, 2,657 observed-clone calls and 5,314 compiled
comparisons. Original, observed and the independent whole-string model agree.
The model tests equality or exactly one appended newline in either direction;
it does not reproduce the source's loop or tail read ordering. Both compiled
forms match every returned entry's read prefix, final result and unchanged
input, totaling 587,594 byte loads. Pending-result, access, test-run,
completed and invalid-phase errors are zero. See [native.csv](native.csv),
[cases.csv](cases.csv) and [coverage.csv](coverage.csv).

The one-step / sixteen-call forms return pending 142,614 / 8,174 times, with
maximum 2,048 / 128. The largest observation has 4,100 loads. Each form has
1,021 true and 1,636 false results. All eight-by-eight tail combinations,
all 255 nonzero prefix bytes, fifteen aliased inputs and 36 deliberate prefix
mismatches are covered. [tail-results.csv](tail-results.csv) retains the
64 zero-prefix tail results with exact left/right read sequences.

The observed uncut body rejects after 8,193 jumps / 204,831 processed
instructions, load -7. That differs from WK's loop-bound classification:
the image and private access adapter differ. Accepted forms process 290 / 376
instructions under the unchanged 1,000,000 limit. Both named global steps
and the global group verify independently. One source loop becomes zero step
loops; the unchanged 32-cell / 256-byte record has 26 spills. These are scoped
admission results, not an original WK typed-body or full-image gain.
[measurements.csv](measurements.csv) retains both rejections/admissions.

The latch has already advanced both pointers and read/tested the next left
byte before pending. Resumption must read only the right byte at the saved
position, comparing it to that saved left byte. Forward exits retain cached
bytes, left-zero flag and conditional next-byte reads. Newline versus `x`
reads left+1 even though the result is false. Equal strings or one appended
newline is not the same as removing one newline from both strings.
[README.md](README.md), [boundaries.csv](boundaries.csv),
[saved-values.csv](saved-values.csv) and [source-values.csv](source-values.csv)
give the exact compiler shape and full saved-value map for U.

Clang/LLVM 18.1.3 emitted BPF v3. Both guests use the recorded existing dirty
Linux diagnostic image #63, distinct from WK's current L1 image and pristine
upstream; [context.csv](context.csv) records its identity. Stock verifier
analyses, JIT and budgets remain unchanged. No KOperation is built.
Stable private inputs and checked fixture accesses do not establish live
kernel bounds/lifetime, caller contexts, continuation storage/runtime reentry
or component replacement.
