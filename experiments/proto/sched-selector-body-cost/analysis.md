# Setup and result

Raw `results/proto-sched-selector-body-cost-20261015-01/` retains separate
`attempts/04-native`, `07-compiled`, `08-peel`, `10-clean`, alternating
`11-paired`, and `rt-context-01` KVM records. Four CPUs/2 GiB, controller pinned
to CPU 0, TSC before/after, BPF statistics disabled. The four separate timing
arms use the same diagnostic image. Three independent objects of each form
stay resident in the paired guest, with native controls and alternating order.
[Guesses are excluded by recorded clocks/images](guests.csv).

Native and compiled code see the same native-layout `rq`, `task_struct`,
`rq_flags`, `cfs_rq` and `sched_entity` objects. Native BTF sizes and every named
non-bitfield field offset are checked against the native headers. Trees have
1/3/7/15/31/63/127/255 nodes, inserted in ascending order with Linux's real
`rb_link_node`/`rb_insert_color`. Their actual red-black balance is retained;
node count is not a measured path length. Other cases cover absent idle/stop
tasks, queued/unqueued stop tasks, FIFO/RR policy, zero/nonzero fair load and
1–8 ms slices. Objects are private and never installed into a scheduler queue.
Globals, including `sched_rr_timeslice`, remain real kernel storage.

Each input/copy/path has 63 single-call and 31 thirty-two-call windows.
Read-only calls reuse one object. Object construction, native reference call,
locks, IRQ/preemption setup, binding, program references, packet construction
and complete-byte comparisons lie outside the whole TSC window. After it,
every individual raw returned word is compared with the original native
function and all object bytes must be unchanged. Pointer returns are recorded
as object-relative offsets for comparison between guests. All 153,408 windows
and 1,721,760 timed source calls match. Warmups/reference calls are extra.
These are body/call-loop measurements, not measured BusyBox call frequencies,
packet construction costs or real-entry activation costs.

RT baseline object SHA256 is
`c88914d1ef381b3154c3c9dc25e90c2b617942f0887058c8e861e24576fbd264`.
Every full object retains 135 independently checked original GLOBAL bodies,
153 functions including helpers, and 842 writer declarations. There are
18 timing-object admissions plus two in RT's actual non-sleepable entry
context. That context checks baseline/peel at 15,517/15,503 processed
instructions and 3533/3541 slots, against the unchanged 1,000,000 limit.
[Normal loads](admissions.csv), [RT context](rt-context-admissions.csv).
The latter publishes no entry. All three emitted forms reproduce exactly
from the final C++ source; no verifier, kernel or JIT is changed.

# Changes and measured tradeoff

[shape.cpp](shape.cpp) recognizes a single-pointer loop with three numeric
iterators, a checked-read body and an existing source termination test.
It uses IR structure and the iterator operations, not function names. Its
one match is `__pick_last_entity`. The cleanup form runs ordinary InstCombine
and SimplifyCFG only there. This removes one conditional branch and 20 JIT
bytes without adding assumptions or discarding failure paths.

The delayed-setup form clones exactly the first source header/read before
iterator construction. If that visit finishes, it joins the original result
without constructing or destroying iterators. Otherwise it constructs all
three with their unchanged limits and enters the original first back-edge
check. Two PHIs carry the previous and next source node there, preserving
both the normal result and the existing iterator-exhaustion result. Every
later back edge still goes through the original checks. No source bound,
error return, new cap, saved external continuation or re-entering driver is
introduced. The first read is moved, not duplicated on the longer path.

Five host controls accept the original/restored shape and reject an inverted
exit, different constructor and a body memory-order effect. LLVM module
verification and normal BPF verification also pass. These finite checks are
not a general equivalence proof. All 134 other original computations remain
identical after resolving the stored function-address relocation; 133 are
raw-byte-identical. [Bytecode](bytecode.csv), [controls](controls.csv).

Paired window medians for the rightmost selector, ns/call; each column is
summarized across three loaded copies:

| Tree nodes | Baseline | Cleanup | Delayed setup |
|---|---:|---:|---:|
| 1 | 25.31 | 25.00 | 14.69 |
| 3 | 31.56 | 30.00 | 29.69 |
| 7 | 42.19 | 40.00 | 39.69 |
| 15 | 52.50 | 49.69 | 50.00 |
| 31 | 64.06 | 59.38 | 60.63 |
| 63 | 75.00 | 69.38 | 70.94 |
| 127 | 93.75 | 88.44 | 91.88 |
| 255 | 104.69 | 98.13 | 101.88 |

Trial-paired cleanup-minus-delayed differences, summarized independently,
are +10.31/+0.31/+0.31/+0.31/0/0/−1.88/−2.19 ns. These are not necessarily
differences between the table's independently summarized medians. Unchanged
root-selector placement moves by +0.31–0.63 ns in the same paired comparison,
so tiny savings do not establish a compiler win. Cleanup's baseline-relative
paired savings are 0.63–5.00 ns over the cases. All native controls, copies
and raw tails remain in [paired-latency.csv](paired-latency.csv),
[paired-savings.csv](paired-savings.csv), [paired-incremental.csv](paired-incremental.csv).

Delayed setup grows the rightmost JIT body 391 →423 bytes (cleanup 371).
It keeps 24 bytes of iterator state and adds one eight-byte spill, raising its
frame to 32 bytes. Static calls rise 15 →18 because the first checked read is
cloned; dynamically a one-node walk avoids six iterator calls. Larger walks
keep their iterator calls and incur the new register-pressure cost. This
explains the code shape, not an isolated nanosecond price for a spill.
The 31-window p99 is the maximum and is noisy: one delayed 31-node case reaches
720 ns/call while its median is 60.63 ns. No tails or negative samples are
removed, and no universal tail improvement follows.

# Checks, scope and remaining work

Five selectors read a saved argument through one BPF helper and their object
through another; stop selection has a third volatile-read helper. Their
caller bodies have no inline range guards, but [read-helpers.csv](read-helpers.csv)
shows the guards inside those separately verified BPF helpers. They are not
unchecked loads or native Linux calls. The two interval functions have two
inline protected-read guards each; fair interval also uses a hardware divide.
Apart from delayed setup's new spill, all seven have no register spills and
no source calls to native Linux. Loop costs here are numeric-iterator state,
not externally saved source state. [Code](code.csv), [frames](frames.csv),
[interfaces](interfaces.csv). [Handoff](handoff.md) ranks these with prior
controlled arithmetic measurements, keeping the 46 missing bodies explicit.

The retained first/root/last tree selectors have a correctness gap outside
these measurements: source returns NULL for an empty tree, but their lowered
IR tests the loaded node and takes a terminal KOperation before the nullable
container-result select. The delayed form preserves this existing failure;
it does not fix it. Raw `empty-source-readback.txt.gz` records source and exact
retained IR. This is host source readback with **zero empty-tree KVM cases**,
not a claimed executed miscompile or equivalence over empty inputs.
[Input domains](domains.csv). V must repair source-guard placement; U must
retain the source interface when resolving these packet-based entries.

All seven names remain own-admitted in WK's completed `161029Z` table of
168/827; 172810Z is still pending at extraction. The measured object is RT's
older fixed cohort, not a rebuild of that newer compiler/image/boundary.
Retained-object timing coverage is 89/135, leaving 46 untimed. Two of four
loop-containing bodies and two of five native-call bodies are now timed;
a complete workload-weighted or whole-set dynamic ranking remains open.
RT owns the BusyBox publication, whole-call drain and rollback journal.
This fixture adds zero real-entry credit. Its latest retained successful
cohort remains 87 installed, despite additional observers in later trials.

Native executable prefixes of 19,752 original sections and all 2,599,655
original BTF bytes remain identical. Only the native diagnostic is linked;
canonical IR/BTF/images are read in place. Raw failures retain a wrong native
field name, LLVM's private insertion API and an initial host CFG edit that
queried the old predecessor after adding the clone; corrected builds pass.
[Native retention](native-sections.csv), [BTF](btf.csv), [toolchain](toolchain.csv).

Replay: `run.py --out <raw> --stage build`, `image.py --out <raw>`, then
`run.py` stages `variants`, `native`, `compiled`, `clean`, `peel`, `paired`;
`context.py`, `report.py`, `audit.py`, `details.py` take the same `--out`.
All transformations are C++; Python only builds, runs guests and extracts data.


Retained artifacts: `results/proto-sched-selector-body-cost-20261015-01/work-retained.tar.gz` preserves 161 regular files and 10 symbolic links. Every regular-file hash and symbolic-link target was read back before removing only the owned prototype scratch after its analysis and data extracts were pushed. [Retention sizes/hash](retention.csv). Compressed guest output, verifier logs, extracts and receipts remain. Borrowed RT/canonical inputs were not removed. Restore this work tree from its archive before reusing the diagnostic image; rebuild from current matching RT inputs when needed.
