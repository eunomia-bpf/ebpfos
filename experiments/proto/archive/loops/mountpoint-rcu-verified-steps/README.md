# Returning mount-parent traversal and sequence wait

## Question

Can the unchanged loop-cut transformation make Linux's
`choose_mountpoint_rcu` pass the verifier while preserving both its ancestor
walk and the path writes that happen before its sequence wait finishes?

Completed WK `wk-20261012T212637Z` records `loop_bound: infinite loop detected
at insn #`, with own admission and closure false. The retained table has a
direct `handle_dots -> choose_mountpoint_rcu` edge; BusyBox's canonical trace
records two `handle_dots` events. The 843 affected paths are overlapping graph
reach, not measured calls to this callee or an expected admission gain.
Selection checked the existing prototype READMEs and found no previous
measurement of this function. See [priority.csv](priority.csv).

## Small setup

Extract just this function from the canonical linked IR, without copying the
whole IR, BTF or image. Its four physical arguments remain pointers to a
mount, root path, output path and output sequence. The configured mount is
312 bytes; parent, mountpoint and embedded vfsmount begin at offsets 16, 24
and 32. The dentry sequence begins at offset 4. Paths have two pointer fields
at offsets 0 and 8. C++ checks these source layouts before transforming them.

The C++ LLVM program retains the original control flow and uses the existing
[integer-parser cut](../integer-parser-verified-steps/shape.cpp) unchanged.
It compares the uncut function, one returning step, and a group of sixteen
ordinary calls to that step. The existing assembly lowering handles PAUSE
and empty compiler barriers; this adds no KOperation, bound, source rewrite
or product compiler rule. Python only orchestrates and extracts reports.

Source reads and writes use checked private arrays. Pointer bits describe
locations within those arrays; they grant no authority over live kernel
objects. The adapter logs each source access in order. Its short byte loops
are unrolled when compiling the adapter, independently of the source loops.
The record uses the existing full-width cells, with no packing or further
encoding refinement.

Run two separate four-CPU, 1 GiB KVM guests. Native executes the original
canonical Linux body on a stable, even sequence and checks its return, path,
sequence and absence of other writes against a small ancestor model. A clone
of that body observes its reads and writes under a deterministic writer:
before sequence reads, leave it odd for 1, 17 or 257 reads, then publish 2.
The original stable control starts with that final even value; it does not
claim to run the unscheduled original on a permanently odd sequence.
The BPF guest executes the admitted entries through `BPF_PROG_TEST_RUN`,
with no native Linux call servicing the compiled traversal.

There are 322 cases: parent depths 0, 1, 2, 8, 33 and 128; absent, first,
middle and last candidate mountpoints; root boundaries with matching and
different mounts; immediate self-parent exits; even sequence values 0, 2
and `0xfffffffe`; and the three odd waits. False returns must preserve both
outputs. Every entry's access prefix and output fields are checked against
the native observation. Completion checks all 65,536 input/output bytes
after normalizing pointer addresses. Completed and invalid phases must
return without any further change.

## Exact transformation for U

Source block labels below are assigned once, before cloning or cutting.
Both loops are natural loops; the wait follows the selected ancestor and
has no edge back to the ancestor walk.

| Phase | Taken back edge and cut condition | Saved state and direct resumption |
|---|---|---|
| 1 | Source block `20` (`bb.4`) to `6` (`bb.1`), when the child's mountpoint equals the parent's mount root | Save the parent as the next current mount, with the root/output arguments and root-dentry field address. Return pending after the edge stores. Resume at the parent load for this next mount, then repeat the self-parent and root-boundary tests. There have been no output writes. |
| 2 | `.preheader` (`bb.6`) to itself, after a sequence reread is still odd | Preserve the sequence address, output-sequence pointer and latest sequence/exit values. The record also retains the chosen parent and mountpoint. Return pending after that failed reread. Resume at the existing PAUSE lowering and reread that same sequence. Do not repeat the ancestor walk, root tests or the two path stores. |

The source's first sequence read remains in block `24` (`bb.5`). An odd
first read enters the wait immediately within the same step; only a taken
wait back edge returns pending. In block `24`, `path->mnt` is stored first,
then `path->dentry`, then the sequence is read. Thus a phase-2 pending return
already exposes the chosen path, while `*seqp` and the function result stay
untouched. Once an even reread succeeds, its value reaches the original exit
join, is stored through `seqp`, and the function completes with true. The
self-parent and root-boundary exits complete with false without these stores.

The transformation demotes values used outside their defining blocks,
including PHIs and exit joins; it repeats cross-block demotion after PHI
demotion. All predecessor stores execute before the pending return. It then
replaces those spill locations with the existing 64-bit record cells and
redirects only the taken back edges. The record is 22 cells / 176 bytes,
including 16 spills. The two source loops leave zero loops in the step.

| Cells | Exact contents |
|---|---|
| 0–3 | Original mount, root-path, output-path and output-sequence arguments |
| 4 | Phase: 0 first entry, 1 next ancestor, 2 same sequence wait, 3 complete |
| 5 | Final Boolean result, written only at source completion |
| 6–9 | Captured copies of the four arguments |
| 10 | Address of `root->dentry` |
| 11–12 | Loaded parent and child mountpoint |
| 13 | Address of the chosen dentry sequence |
| 14–15 | Initial and repeated sequence read values, preserving 32-bit semantics |
| 16 | Current-mount PHI's incoming value: initially the argument, then the parent |
| 17–18 | Chosen parent and mountpoint at the ancestor-loop exit |
| 19 | Sequence exit PHI: the last successful or failed read |
| 20 | Boolean return PHI |
| 21 | Current-mount PHI reload saved for its cross-block uses |

Status is 0 pending, 1 complete, 2 null-record or invalid phase. The sixteen
call group stops as soon as a call completes or returns invalid. A later
entry continues the same source call; it does not impose a maximum number
of source iterations. The driver ceiling of 32,768 entries and observer
capacity of 4,096 events are diagnostic failure limits. The largest measured
case needs 384 source steps and 774 events; neither limit truncates a result.

## Result and what it teaches

| Form | Load | Processed instructions, limit 1,000,000 | Executed comparisons |
|---|---|---:|---:|
| Uncut | Infinite loop detected at instruction 79 | 124 | 0 |
| Returning step | Accepted; named global step independently checked | 547 | 322 |
| Sixteen-call group | Accepted; named step and group independently checked | 610 | 322 |

All 644 comparisons match, including 93,812 reads, 1,584 writes and 26,251
pending returns. There are zero result, access, ordering, final-byte,
pending-output, completed-phase or invalid-phase errors. In both permanently
odd controls, 64 entries remain pending at phase 2: the path is already
written, while the output sequence and final result remain untouched. They
perform 65 / 1,025 sequence reads for the one / sixteen-call forms. This is
a bounded observation of continued waiting, not a termination proof.

The useful compiler rule is to cut after the source's edge updates and
resume the original header with its saved values. This preserves effects
already performed before a wait, including path stores; restarting the
function would repeat those stores and the walk. The result answers this
control-flow question on private data. Live RCU lifetime, memory ordering,
typed pointer writes, legal caller context, record placement and compiled
runtime re-entry still need the product compiler/runtime rules.

Compiler: Clang/LLVM 18.1.3, BPF v3. The reused image identifies itself as
Linux `7.1.8-00269-gb809cfaaf37b-dirty`, build #63, GCC 13.3 / binutils 2.42;
[context.csv](context.csv) gives its hash. Its verifier analyses, JIT and
budgets are unchanged. This is the existing dirty diagnostic image, not a
pristine upstream-image claim or the current WK L1 image. No whole-image
admission or closure gain has been measured.

## Evidence and reproduction

See [analysis.md](analysis.md), [measurements.csv](measurements.csv),
[native.csv](native.csv), [cases.csv](cases.csv),
[boundaries.csv](boundaries.csv), [permanent-odd.csv](permanent-odd.csv)
and [inputs.csv](inputs.csv). Compressed source, build logs, objects,
verifier logs, native observations and KVM outputs remain untracked under
`results/proto-mountpoint-rcu-20261013-preflight/` and
`results/proto-mountpoint-rcu-20261013-01/`.

```sh
python3 experiments/proto/archive/loops/mountpoint-rcu-verified-steps/run.py \
  --out results/proto-mountpoint-rcu-rerun
python3 experiments/proto/archive/loops/mountpoint-rcu-verified-steps/extract.py \
  --raw results/proto-mountpoint-rcu-rerun \
  --preflight results/proto-mountpoint-rcu-20261013-preflight
```
