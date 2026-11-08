# Long source bounds through synchronous callbacks

The generic C++ loop rule now covers source maximum counts above a single
stock `bpf_loop` invocation. **148/148** representative eBPF records match a
separate native Linux guest, including calls crossing 8,388,608 source steps.
**Original admission gains: zero; containing WK acceptance pending.**
The allocator's original jump rejection becomes a nullable field rejection.
The last-bit scan's transformed load has no completed verdict.

The latest completed WK remains `212637Z`: U owns197 infinite-loop and184
jump-limit failures. No new completed U regression attribution appeared.
`pcpu_next_md_free_region` blocks848 overlapping BusyBox paths;
`_find_last_bit` blocks846 in the hypothetical next layer. Those are source
reach counts, not predicted admission or closure gains. The focused inputs
come from active WK `025513Z`; no whole-image batch was started.

[The compiler rule](../../tools/componentizer/idioms/bounded_loop_callbacks.h)
still requires one natural source loop and an unpredicated finite maximum,
with all source cycles covered by the returning cut. It now accepts maximum
backedges B where B+1 fits64 bits. Each helper invocation retains its stock
limit of2^23 callbacks. When more are needed, a synchronous outer callback
invokes2^23 inner callbacks and checks the saved source completion phase.
Ceiling division supplies enough groups; at most three levels cover every
accepted bound. Once the original return is reached, each enclosing callback
returns the helper's stop value. Rounding therefore executes no extra source
iteration and never substitutes a partial result.

Original arguments are saved once in the original call's private stack
record; pointer spills keep their verifier types. The caller's stack and
execution context stay live throughout the synchronous helper calls. No
native entry, KOperation, kernel change, new annotation, inserted source
NULL check or changed verifier budget is involved. Argument, field,
reference, lock, callback depth and combined-stack checks still apply.

LLVM's maximum for the allocator is2,149,580,798 backedges: its signed32-bit
index advances without signed wrap, with the source signed comparison against
`nr_pages` controlling continuation. The wrapper covers2,149,580,799 steps
with two callback levels and a72-byte record. LLVM proves the descending
last-bit index needs at most288,230,376,151,711,743 backedges; its three-level
wrapper covers288,230,376,151,711,744 steps with a48-byte record. Neither
bound is a producer annotation or a diagnostic capacity inserted into source.

The focused before/after checks use the same registered-L1 kernel and frozen
WK stages, changing only this compiler pass:

| Original | Instruction slots before / after | Measured outcome |
|---|---:|---|
| `pcpu_next_md_free_region` |130 /118| Before:8,193-jump limit after294,893 processed instructions. After:nullable `pcpu_chunk.md_blocks` arithmetic,60 processed. No admission. |
| `_find_last_bit` |101 /149| Before log contains the1,000,001-instruction rejection; its final8-MiB level-one log remains full and loader return isENOSPC. After loader reports `Killed`, with no verdict. |
| `_find_next_bit` |117 /117| Byte-identical objects reject the same infinite loop at236 processed instructions. No finite source maximum, so unchanged. |

The last-bit after attempt used a1-GiB guest. A separate4-GiB retry lost its
controller session and produced no returned verifier record; the short serial
and exact retry script remain in raw. No matching guest remained afterward.
Cumulative host OOM kills were28, but there was no before measurement or
per-PID event, so the retry's cause is unassigned. Neither missing result is a
verifier rejection or admission. The next-layer group measurement remains
required. Allocator pointer arithmetic must satisfy the same every-writer
nullability and publication obligations as other source fields; this pass
adds no field fact and its rejected original never executes.

The representative source has one loop with an unsigned64-bit source limit
and one with a literal8,388,610 limit, both with real early status exits.
Their proved maxima select three and two levels. The actual fixture admits
both named global bodies at923 processed instructions,104 total/143 peak
states. Every call completes in one invocation. The148 comparisons comprise
76 live calls and72 source-checked NULL calls. They check returned counts,
zero-work behavior, reads before the final limit test, exactly-once prefixes,
wrapping sums, and unchanged neighboring words. Four live cases execute
8,388,608 or8,388,609 steps, crossing the inner helper boundary; huge source
limits also exit early through all three levels. An independent scalar
expectation checks the same records. This executes the generic composition,
not allocator shared objects or canonical bitmap storage.

Host diagnostics retain108 previous source comparisons plus two NULL cases.
Seven refusal bodies remain unchanged: wrapping shifted index, unbounded
retry, small loop, nested source loops, address-observed local storage,
arbitrary subtraction and signed minimum. Two new source controls check the
large bounds and five static, named callback prototypes. Host checks are
compiler diagnostics. No execution coverage is promoted to a general proof.

Raw: `results/u-nested-callbacks-20261013/`, including compressed complete
scoped logs, log-capacity retries, guest commands/serials, all differential
records, selected source/products and the complete compiler header snapshot.
The [CSV](nested-loop-callbacks-20261013.csv) extracts identities, verdicts,
bounds and every paired record. The [runner](nested-loop-callbacks-20261013.py)
replays only selected compilation and guests. Kernel image:
`11d33b167c3eff45a75a9aaeae7329227c53f093c60fb1d7ebb2984477d41ab2`;
separate native image:
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Completed guests use four CPUs/1,024 MiB, LLVM/Clang18.1.3. Compiler headers
freeze`c6925b715` plus this loop header/registration. Final re-preparation
checks every scoped object and the fixture remain byte-identical to those
actually measured. Annotations added **0**, total **1**.
