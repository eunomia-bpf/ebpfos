# A finite LLVM cut of the real bitmap loop

The stock verifier admits the actual compiled finite step and both groups without
a caller extent cap, at 117/143/263 processed instructions. The unchanged source
root still reaches 1,000,001. Separate native KVM execution completes 24,591
source/step/oracle comparisons without mismatches, while twelve changed-argument
controls show why the source's captured bitmap value must remain frozen. This
measures one source loop cut and its required caller contract, not a compiled
kernel re-entry runtime or a new WK admission.

## Selected source and transformation

This analysis cites `results/proto-bitmap-loop-step-20261011/`.
[The selected WK row](wk.csv) is only `__bitmap_weight`, ID 15145, from
completed WK `wk-20261011T002309Z`. Its cache key is
`22ceb5255ed2e714b4e65396baf6dcb948e167ce72dc3df088ba938a1f9964aa`.
The saved lowered body has 92 BPF slots and reached the stock instruction-work
limit in WK and the [popcount-boundary prototype](../archive/loops/bitmap-popcount-boundary/README.md).
The earlier prototype outlined arithmetic but retained the loop. This question
instead cuts its backedge into a pending return. It is not another measurement
of the earlier helper or a timing study.

The original Linux operation (`lib/bitmap.c:339`, `BITMAP_WEIGHT`) counts complete
64-bit words, then masks any final partial word before counting it. Its saved
LLVM body has one single-block loop with an i64 word-index PHI and an i32
accumulator PHI. [cut.cpp](cut.cpp) clones that body into a four-argument
`bitmap_step(bits, scalar_tail, word_index, sum)` function. It replaces the
PHI entry values with scalar inputs and redirects only the backedge to a new
pending return. The latch's original source-completion condition still reaches
the original exit and partial-word code. The original memory read helper and
every population-count operand remain. A last full-word iteration may also
read/count the final partial word in the same call: the quantum counts full-word
loop iterations, not every memory access.

The word index is passed as u32 and widened back to the original i64 arithmetic.
This representation can hold all valid source indices because the unsigned
32-bit bit extent divided by 64 is at most 67,108,863. The completed source
result remains an i32 count. Pending returns pack the updated index into the
high 32 bits and count into the low 32 bits; completion sets bit 63 and retains
the count. Valid source indices fit below the flag. This encoding assumes
valid resumption state initialized at zero and taken from prior pending results;
ordinary BTF scalar parameters do not independently prove that protocol.

The physical ABI changes and needs a new complete debug/BTF description.
The diagnostic step has four named parameters with their actual scalar/tail
types. Copied source debug intrinsics are removed from this newly described ABI,
and its instruction locations use that diagnostic scope. The cut's obsolete
loop metadata is removed. Full original source metadata remains in the saved
input. This does not install a product debug/type recovery scheme or write
authority. All compiler code and controls remain under this prototype.

Two additional global functions call the same step up to four or sixteen times
in ordinary acyclic code, returning immediately when complete. They decode
only pending results before the next call. Their LLVM bodies retain every
step invocation; there is no bytecode rewriting. Their emitted step bodies
are byte-identical across all three objects. [Shape data](shape.csv) records
one original loop and zero loops in each transformed module. LLVM verifies
each module; `llc-18` emits BPF v3 without a subsequent LLVM optimization pass.

## Real KVM runs and stock admission

[Guest records](guests.csv) retain two completed four-vCPU, 4-GiB KVM runs of
canonical stock Linux 7.1.8 #10 SMP PREEMPT, using
`/workspaces/canonical/20261006-2d3e88d9f/image.bzImage` in place. Clang/LLVM is
18.1.3 and QEMU is 8.2.2. Canonical BTF is read in place. The existing frozen
proof driver, libbpf C API loader/BTF reader and KVM transport are reused and
captured in raw. No canonical IR, BTF or image is copied and no whole-image
compilation/load batch runs.

The stock guest loads four objects: the unchanged global source body, the
global one-iteration step and its two global groups. Length and resume inputs
are unrestricted scalars. The entry's volatile globals prevent specialization
of its resume operands; independent function verification must check their
BTF prototypes. The entry invokes only one quantum and is never attached or
executed. It is a loading fixture, not the complete-operation driver.

| Object | Independently checked body | Body slots | Step slots beside wrapper | Processed instructions | Total / peak states | Verdict |
| ---: | --- | ---: | ---: | ---: | ---: | --- |
| 0 | original `__bitmap_weight` | 92 | — | 1,000,001 | 8,626 / 8,626 | instruction-work limit |
| 1 | one-iteration `bitmap_step` | 100 | included | 117 | 6 / 6 | admitted |
| 2 | four-call `bitmap_group_4` | 39 | 100 | 143 | 9 / 9 | admitted |
| 3 | sixteen-call `bitmap_group_16` | 159 | 100 | 263 | 21 / 21 | admitted |

The original root's independent check starts but does not finish. Every admitted
object retains named independent successes for its primitive and unchanged read
helper; the two groups also have their own named independent successes. The
three admitted objects have `max_states_per_insn=0`; the original has 4. The
original's complete level-two log is 150,496,933 bytes, under the frozen loader's
256-MiB buffer, ending in the stock one-million-work failure and summary.

[Admission](admission.csv) retains processed instructions, maximum states per
instruction, total/peak states, emitted slots and stack. [Named checks](named-checks.csv)
separate attempted and successful independent checks; [BTF](btf.csv) retains
actual FUNC linkage and parameter counts. On failed loads the frozen loader
cannot query `global_functions`, so zero is not a claim of local BTF. On successful
loads its errno can be stale; rc determines success. Queried translated slots
and failed-load libbpf assembled slots are distinguished by rc.

The original root uses 24 stack bytes; the step and both groups use zero LLVM
stack bytes. The primitive is 100 slots, compared with the original 92; the
four-/sixteen-call wrappers add 39/159 slots beside one copy of that primitive.
These are static sizes, not execution cycles, frame-store counts or transport
costs. A finite step's admission does not admit the complete unbounded re-entry
loop of a future compiled runtime.

## Native completion and scalar state

The separate native guest executes x86-64 builds of the same saved original
LLVM body and the same transformed LLVM step/group bodies. The caller in
[native.cpp](native.cpp) keeps calling until the returned completion flag is
set and compares the completed result with the original and an independent
per-bit oracle. It reconstructs a `Cursor` containing two u32 scalars (eight
bytes); the test source uses two slots and erases the abandoned slot. Scalars
pass through registers at the step ABI; no resident frame layout, relocation
cost or actual memory-copy cost is claimed.

[Case data](cases.csv) contains 8,192 private allocated bitmap inputs covering
every extent 0–4,096 and 16 pattern classes: zero, all-one, alternating masks,
single bit, one cleared bit and ten deterministic random classes. Five separate
NULL-tail controls use extents 0, 1, 64, 4,096 and UINT_MAX; the original guard
returns zero without dereferencing or iterating. They do not execute an enormous
bitmap traversal. At three quanta there are **24,591 comparisons**, all with
zero mismatches. [Native summary](native-summary.csv):

| Quantum | Inputs | Pending returns | Maximum calls per complete operation |
| ---: | ---: | ---: | ---: |
| 1 | 8,197 | 250,031 | 64 |
| 4 | 8,197 | 59,531 | 16 |
| 16 | 8,197 | 11,906 | 4 |

The total is **321,468 pending returns**. Each call count matches
`ceil(max(floor(bits/64),1)/quantum)` for allocated inputs; NULL-tail controls
complete in one call. The source's partial-word arm is included at the last
full-word completion, or directly when no full word is present. A compiler
quantum therefore partitions work without returning a completed prefix.

Two deliberately wrong one-iteration callers isolate the carried values.
Resetting the accumulated count after a pending return changes **7,440** final
answers. Resetting the word index prevents completion in **7,936** cases,
stopped by a diagnostic 97-call watchdog. All correct cases complete within
64 calls. The watchdog characterizes the wrong control; it is not installed
in a source operation or treated as successful completion. These cases do
not execute rejected BPF, and finite private data coverage is not a proof over
all bitmaps or concurrent readers/writers.

## Captured arguments are a separate obligation

Eight scalar bytes do not include the original bit extent, bitmap pointer,
argument-record storage or their lifetime. The saved ABI initially reads an
encoded bitmap address from `scalar_tail`. The cut re-enters that prelude,
so that record must preserve the original value. Pure expressions such as
`bits >> 6` may be recomputed from fixed arguments; a changed memory-loaded
argument cannot be treated that way.

[Argument-record controls](argument-record.csv) provide twelve native cases:
six extents (128, 129, 255, 512, 1,024, 4,096) and both all-one/zero bitmap
directions. After the first pending result, the caller changes its encoded
argument cell to name the opposite bitmap. The unchanged source reference
was run with the original captured bitmap. Re-reading the changed cell gives
a different result in all **12/12** cases, while resuming with a frozen copy
of its original encoded value matches in all **12/12**. Both arrays remain
allocated and unchanged, isolating the argument value rather than content
mutation or faults. This is a staged argument-record diagnostic, not a
concurrent invocation of a live kernel bitmap function.

The result supports a fixed argument/capture contract for this cut. It does
not justify encoding arbitrary kernel pointers as unchecked scalar state;
the compiled runtime still needs typed pointer transport, object extent,
lifetime, original context and legal re-entry. None is supplied merely by
independent admission of scalar parameters.

## Failed host attempts and retained evidence

[Attempts](attempts.csv) retains three host failures preceding the completed
run. Attempt 1 fails C++ compilation on an omitted IntrinsicInst header and
the wrong LLVM 18 cloning-enum spelling. Attempt 2 constructs the primitive
but LLVM verification rejects foreign source locations in its obsolete loop
metadata and missing locations on copied calls. Attempt 3 constructs the
primitive but rejects missing locations on the group's new calls. No failed
attempt boots a guest. The final transformer uses LLVM 18's actual API,
removes obsolete loop metadata and describes both copied and new calls under
their correct ABI scopes. No verifier result is attributed to a host build.

The campaign has **four completed stock program-load attempts**, **one native
executor run**, **two completed KVM guests**, and **zero BPF executions**.
The native executor additionally performs the twelve argument-record controls.
No cycles are measured, no product pass or verifier rule changes, and no new
WK function or closure admission is credited. The source root remains subject
to its original standalone failure; the new steps are separate derived bodies.

Ten adjacent CSVs total 507,944 bytes and retain the key counts/results; each
is below 1 MB.
`attempt-1/` through `attempt-3/` retain failed sources, inputs, compiler output
and work archives. The final raw files retain the selected input, original and
cut IR/objects, native comparisons, complete stock logs, BTF/stack reports,
serial streams and transport archives. Scratch duplicates are removed only
after this analysis and its CSVs are pushed and each archive is compared byte
for byte. Raw remains compressed.

The existing [bounded-step](../../../archive/lessons/bounded-step-context-and-cost.md),
[captured-invariant](../../../archive/lessons/checkpoint-scalar-snapshots.md) and
[cloned-debug-scope](../../../archive/lessons/cloned-retained-debug-scopes.md) lessons
are updated with this evidence. No new annotation, product gate or authority
model is introduced by the prototype.
