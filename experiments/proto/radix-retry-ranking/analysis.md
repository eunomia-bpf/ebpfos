# Radix lookup has a descent bound and a separate restart obligation

The selected real `__radix_tree_lookup` body rejects at a root-reload cycle.
Ordinary four-way partial unrolling of its descent loop does not change
that rejection. Native staged-reader comparisons show why a tree-height
budget cannot replace the source's restart: completion may require many
passes, and parent/slot outputs must describe the final root generation.

Raw: `results/proto-radix-retry-ranking-20261011/`. Two completed KVM guests
boot canonical Linux 7.1.8 `#10 SMP PREEMPT Tue Oct 6 18:08:32 UTC 2026`,
four CPUs and 4 GiB. One executes a static native user process; the other
performs four stock loads. LLVM/Clang is Ubuntu 18.1.3, BPF target v3,
canonical libbpf `cc0b`. The 256 MiB level-two verifier log buffer changes
diagnostic storage only. No BPF entry executes and no verifier rule or budget
changes. [guests.csv](guests.csv) retains identities, counts and raw paths.
The host compilation is preparation, not execution evidence.

## Real unit and ordinary compiler transformation

Only the historical WK row for this function is selected. [wk.csv](wk.csv)
records ID 20701, 51 root slots and 62 load slots. That cached row has a
root-load failure at instruction 28 and separate own-body evidence at
instruction 50 from another caller; those are not the same measurement.
The original row, cache record and selected unit are retained compressed.
Its ABI is root pointer, unsigned 64-bit index, optional node-output pointer
and optional slot-output pointer. It has no ordinary callees.

The IR contains nested loops: an inner node descent and an outer root
restart. On a retry slot, source line 769 jumps to `restart`, resets parent
to NULL, restores the root-head slot and reads the current root again.
This is distinct from a decrease in node shift along one descent. In
`radix_tree_shrink`, Linux publishes the child root before marking the old
bottom-node slot `RADIX_TREE_RETRY`; the old node may still be observed by
a reader. The prototype exercises this ordering with synthetic publishers,
not the kernel's actual shrinking routine.

The C++ control first applies LLVM loop simplification/LCSSA, then calls
LLVM `UnrollLoop` with count four on the inner loop. LLVM reports
`PartiallyUnrolled`, not full elimination. Every source exit and residual
loop remains, including the retry edge. [shape.csv](shape.csv) records two
natural loops and nesting depth two before and after. No arbitrary visit
cap or bytecode rewriting is involved. The transformed body is loaded but
not executed; the native stepped comparisons below use the original unit.

| Body / linkage | Root slots | Load slots | Processed | Total/peak states | First failure |
|---|---:|---:|---:|---:|---|
| Original global | 51 | 62 | 49 | 4/4 | infinite loop, instruction 28 |
| Partial-unroll global | 105 | 116 | 49 | 4/4 | infinite loop, instruction 28 |
| Original static | 51 | 62 | 15 | 1/1 | invalid scalar memory access |
| Partial-unroll static | 105 | 116 | 15 | 1/1 | invalid scalar memory access |

All roots use zero BPF stack. Global and static versions of each shape
have equal emitted body bytes. The global log follows a slot value 1026
through the retry branch, reloads the root and repeats the state at the
max-index test. Thus the observed first failure belongs to restart, rather
than exhausting inner descent, pending jumps or the million-instruction
limit. [admission.csv](admission.csv) retains verdicts, statistics and paths;
[btf.csv](btf.csv) retains function linkage. Rejected load counts describe
the assembled program; there are no successful translated counts here.

The static fixture does not reproduce the global memory contract. Its log
says `arg#0 type tag is not supported in static functions`, reads root head
from the entry's map allocation as a scalar, and rejects its subsequent
shift-byte dereference: `R0 invalid mem access 'scalar'`. The global instead
receives `untrusted_ptr_xarray` and a `rdonly_untrusted_mem` head from its
existing prototype. Changing linkage transfers neither this pointer
contract nor the annotation's interpretation. The static failures do not
say the restart is bounded or unbounded in caller context: verification
stops before reaching that question. No memory rule is changed to admit them.

## Native staged reader

The native fixture uses the saved Linux IR twice. One copy only renames the
root symbol and compiles it to x86; another replaces its three volatile
pointer loads (initial root, restarted root, descent slot) with an observer
that performs the actual load and records address/value. This observer can
publish the next private root before writing a retry marker into the old
slot. Plain shift-byte reads remain uninstrumented. The comparisons cover
the complete instrumented pointer-read arrays, not every source load or
SMP ordering event. Native code and instrumentation live only in this prototype.

The layout is recovered directly from the selected LLVM module:
16-byte root with head at offset 8; 576-byte node with shift at offset 0
and slots at offset 40. [layout.csv](layout.csv) records these offsets, and
the native fixture's C++ layout assertions match them. The paths are
manually constructed from private allocations, with shifts decreasing by
six and a payload in slot zero; other slots are empty. They are not created
with Linux radix-tree insert/delete APIs, and unused metadata fields are
not a complete Linux construction or augmentation invariant.

There are five depths (1,2,3,6,11), five retry schedules (0,1,5,65,257),
three final publication choices (another private path, direct payload,
empty root), five keys (0,1,63,64,ULONG_MAX), four output-pointer masks and
three action budgets. Only the selected active leaf slot triggers a staged
publication; misses and out-of-range lookups may finish before it. Retried
path generations alternate between two still-allocated paths. The native
uninstrumented unit is also called on the resulting stable root, with fresh
outputs, and agrees in all 1,500 source configurations. Each configuration
has three stepped comparisons, for 4,500 rows in [cases.csv](cases.csv).
[summary.csv](summary.csv) retains extracted totals and maxima.

The 56-byte cursor retains root, index, current entry, parent, slot,
completion answer and START/DESCEND/FINISH/DONE position. START rereads the
root, resets parent and restores the root slot; out-of-range lookup completes
with NULL without publishing outputs. DESCEND computes one source slot,
reads it, and checks retry before the zero-shift exit. FINISH writes whichever
optional caller outputs were supplied and then completes. Pending is a
control position, never a NULL answer. Caller output destinations and
private tree lifetimes remain outside the transported cursor; a full typed
re-entry interface would have to carry or retain them too.

Every pending return copies the cursor, clears its old storage and restores
it for re-entry. The buffers and nodes remain allocated at the same addresses.
No pointer-read-array, result, output-pointer or early-publication comparison
fails; the diagnostic watchdog is not reached.

| Actions per call | Comparisons | Pending returns |
|---|---:|---:|
| 1 | 1,500 | 115,952 |
| 4 | 1,500 | 28,488 |
| 16 | 1,500 | 6,820 |

The largest path test performs 2,838 descents, 3,096 observed pointer reads
and 3,097 one-action calls at depth eleven with 257 selected retries. In
600 rows, total descents exceed depth. A deliberately capped diagnostic
aborts those same 600 rows, rather than producing the source's completed
lookup. The cap's status stays separate from a source NULL result. These
numbers measure a chosen finite synchronous writer schedule, not a Linux
retry bound, an adversarial concurrency proof or an actual scheduler cost.

Another negative control skips resetting parent and slot at START after
retry. It changes 360 completed output comparisons, although the returned
payload/NULL can still agree. For a one-level path with one retry followed
by a direct root, source completion requires NULL parent and the root-head
slot; the broken reader retains the old leaf parent/slot. This is also why
NULL alone cannot encode pending or identify what was published: among rows
with both outputs supplied, 225 NULL answers leave both unchanged while
735 NULL answers update both. Counts include all three action budgets.
No output is published early in the correct step reader.

## What remains

Finite path height constrains a single pass through an unchanged tree, not
the restart count under mutation. Generic lowering needs exact restart
state and publication edges, typed node/slot lifetime, the original RCU
context and a compiled re-entry runtime. The synthetic native publisher
preserves a selected source publication order but establishes none of those
kernel construction or concurrency properties. The uninstrumented native
check uses the final stable layout, not the staged intermediate history.
No BPF continuation executes, no independent step-function admission is
claimed, and no WK fix or admission gain is installed.

Raw guest archives, serial logs, full compilation output, selected IR,
emitted objects and `work.tar.gz` remain compressed under the cited path.
The eight CSVs are each below 1 MB. Scratch may be retired only after this
analysis and the extracts are committed and pushed; compressed raw remains.
