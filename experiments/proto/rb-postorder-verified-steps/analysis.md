# Postorder successor with a shared child-selection latch

`rb_next_postorder` follows the prior constant-table prototype's list. The
completed WK BusyBox table records five overlapping paths and a loop-bound
rejection. Current native-aware admission/ranking remains pending at selection.
The ranking is priority evidence, not a claim of five new admissions. No
whole-image batch was run.

## What ran

`results/proto-rb-postorder-20261012-preflight/` retains one recursive extraction
from canonical `20261006-2d3e88d9f/linked-ir.bc`, read in place. Its body already
inlines the deepest-node helper; there is one loop, no real callee and no
assembly. LLVM's existing shared latch selects either left or right. The C++
prototype applies the unchanged generic cut and records actual source loads.

`results/proto-rb-postorder-20261012-01/` retains frozen sources, generic cut,
LLVM 18.1.3 builds, derived objects/IR, commands and compressed KVM evidence.
Separate native and compiled guests use four vCPUs, 1 GiB RAM and the existing
#63 dirty Linux image identified in the README and guest command records.
The actual image differs from pristine upstream and WK's current L1 image.
There is no verifier/JIT or budget change.

Native runs 3,413 original and observation-clone calls. Independent recursive
left/right/parent enumeration provides each expected successor. Compiled
execution runs 6,826 comparisons with one/sixteen calls per entry. Both guest
controllers return zero: two forms admit, all outputs and 22,762 ordered reads
match, source memory stays unchanged, and no diagnostic access fails. No
native function supplies an operation to the compiled body.

`results/proto-rb-postorder-20261012-02/` loads the same byte-identical accepted
objects on the same image with complete named 64-MiB verifier logs.
Both `postorder_step` forms verify independently; `parser_group_16` also
verifies independently. This guest does not execute the source.

## What the measurements show

Uncut rejects with `infinite loop detected at insn 35` after 53 processed
instructions and five total/peak states. It is unexecuted. One/sixteen-call
forms need 204/267 processed instructions, 16/24 total and peak states, with
the 1,000,000-instruction limit unchanged. Code is 138/201 BPF slots and
756/1,041 JIT bytes. The diagnostic map occupies 61,472 bytes; the unchanged
saved record is 120 bytes with nine spills. One source loop becomes zero
remaining loops after its one shared backedge is cut.

The native trace parser distinguishes five outcomes: NULL input, finished root,
parent return after a right node, parent return without a right sibling, and
sibling descent. It checks the packed parent mask while retaining low-bit
observations. During descent it requires a left read first, a right read only
if left is NULL, and a return at a leaf. The 984 left and 625 right continuations
are independently derived from source reads and equal all single-step phase
counts. Resumption never repeats the original parent/sibling reads.

All 1,686 pending prefixes preserve the native trace and result sentinel.
One/sixteen-call forms make 1,609/77 pending returns, maximum 254/15 per request,
without capping Linux's work. Completed and invalid-phase re-entry preserve the
full record and input. No timing or performance result is claimed.

Fifty fixed trees supply every node and a NULL query. The report composes the
measured successor addresses, independently of the source's parent/descent
algorithm, and compares each sequence against recursive enumeration: every
node appears once, the last node is the root, and its result is NULL. This is
composition of separately measured successor calls on unchanged trees, not
execution of a compiled Linux traversal caller. Six perfect all-black trees
through 255 nodes satisfy red-black invariants. Other chains, populated forks
and parent-bit patterns are explicitly diagnostic topologies, not a proof of
valid red-black coloring or concurrent deletion.

## Scope and checks

The source uses the configured 24-byte node layout. Native code accesses real
private pointers; trace/result normalization supplies comparable addresses.
Packed-word normalization preserves the low two bits; it changes observation
only, not Linux's integer mask or the saved-state representation. Compiled
source reads use checked fixture storage. Live pointer lifetime, reader
synchronization, typed result authority and compiled runtime entry remain open.

No compiler/controller build or guest attempt failed. The borrowed unused
parser main's existing non-void-return warning remains retained and uninvoked.
Frozen execution sources match the published files; the unchanged cut matches
its snapshot; repeated CSV extraction is byte-identical and all scripts parse.
Expanded work is removed; compressed evidence remains untracked.

The README gives U exact cut placement, saved cells and resumption. No native-set
registration, product change, new KOperation or WK admission gain is claimed.
Next distinct candidate: `tree_contains_unbindable`, pending WK re-ranking.

[Measurements](measurements.csv), [boundaries](boundaries.csv),
[native edges](native-edges.csv), [sequences](sequences.csv),
[coverage](coverage.csv), [attempts](attempts.csv).
Publication extraction uses `--raw results/proto-rb-postorder-20261012-01
--retry results/proto-rb-postorder-20261012-02`; every CSV is at most 1 MiB.
