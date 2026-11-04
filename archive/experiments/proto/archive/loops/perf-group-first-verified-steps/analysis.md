# Perf-group first-match search, 2026-10-12

Raw: `results/proto-perf-group-first-verified-steps-20261012-01/`.
This completes the question listed by the trace-array lookup prototype.
The [core failure inventory](../../../../../../experiments/proto/archive/loops/core-verifier-loop-cuts/wk-core-failures.csv)
records the original `perf_event_groups_first` loop rejection. The new
native-set stage's completed WK admission result is still pending; the latest
BusyBox report uses the earlier cohort. No post-native caller gain is inferred.

The real selected Linux body already contains `rb_find_first` and its group
comparator. Its optimized internal signature is `(root_node, i32 cpu, pmu)`:
the original `groups->tree.rb_node` load has become the first argument and
the cgroup argument has disappeared. There are no cgroup loads. The native
controller calls this actual signature, exposing it with the C calling
convention instead of the original internal `fastcc`. Source instructions
stay intact; the tracing attribute, debug information and compiler ABI metadata
are removed for the diagnostic link. A separate clone records source reads.
This is not a run of a reconstructed four-argument wrapper or of a libc
replacement. It supplies no cgroup-enabled result.

The source compares signed CPU numbers first. Equal CPU numbers compare
PMU identities through `event->pmu_ctx->pmu` only when the query PMU is non-NULL.
A smaller query descends left; a larger one descends right. An equal tuple
saves the current RB node and descends left. At a NULL child the saved node,
if any, becomes an enclosing event by subtracting the original 48-byte offset.
Returning at the first equality or returning the last visited node would
change this source behavior. Group index orders duplicate tuples in the
fixture tree but is deliberately ignored by the source's partial match.

The C++ pass checks the original debug layouts before constructing the fixture
interface: event 1,304 bytes, group node 48, group index 72, PMU-context pointer
584 and CPU 668; context 112 bytes with PMU at zero; PMU 320 bytes. Events and
contexts have separate placement permutations. Six PMU identities occupy
original-sized objects, with forward/reverse address order; five can appear
in events and the sixth supplies a valid absent identity. Perfect all-black
trees with 1, 3, 7, 31, 127 or 255 nodes have equal black height and full
CPU/PMU/group-index order. Two additional empty-root controls return NULL.
Unused event/context bytes carry sentinels. The CPU boundaries include
INT_MIN and INT_MAX as comparator diagnostics, not as real CPU-registration
evidence. No live event producer or synchronization invariant is established.

The existing generic backedge cut is reused unchanged. Its 27 full-width
record cells occupy 216 bytes, including 21 conservative spills. One source
backedge becomes a pending return and resume at the source header. The cursor
and best candidate survive that boundary. The group performs at most sixteen
ordinary calls to the same primitive, stopping as soon as it completes.
No source height, key-count or iteration cap is added. The cut and entry
use no BPF stack space; the diagnostic read helper uses eight bytes.

Unsplit rejects for an infinite loop at instruction 52, after 264 processed
instructions and 20 states. The primitive and group admit independently at
301/24 and 403/32 processed instructions/states, with the 1,000,000 limit
unchanged. Loaded programs contain 198/261 BPF slots and 1,058/1,343 JIT bytes.
Both forms execute all 1,766 requests: 3,532 matching answers, 40,184 matching
ordered reads, unchanged inputs and zero errors. Native original and clone
also agree with the independent linear equality search. There are 494 matches
and 1,272 misses; 110 answers differ from the last visited event, exercising
the saved candidate. All 253 wildcard queries skip the context load; 100 match.
Explicit queries perform 2,402 context loads and produce 394 matches.

Single-step execution has 5,880 pending returns, at most seven per request.
Every pending trace prefix is compared with native; the result sentinel must
remain untouched. The group completes these finite fixtures in one entry.
Completed re-entry returns complete without mutation, and invalid phase 99
refuses without changing state. Call totals include those two controls.
Four-byte scalar reads and eight-byte pointer reads retain their source widths;
the adapter returns the loaded value unchanged and normalizes addresses only
in comparison logs. These nofault reads do not admit the original live typed
event/context/PMU memory contract. Userspace re-entry is diagnostic transport.

Both guests use the existing dirty Linux #63 image identified in the README,
with four vCPUs and 1 GiB RAM, compiled by GCC 13.3.0/binutils 2.42. Selected
BPF uses LLVM 18.1.3/v3. The first build and both guests pass; complete verifier
logs retain the named primitive/group successes and unsplit refusal. Frozen
sources, derived units, objects, identities, commands and guest output remain
compressed under the raw path. Canonical assets are read in place. This is
not a pristine stock or current WK image result, and finite fixture matches
do not prove general equivalence. No product pass, native registration,
KOperation or full batch is built; no runtime timing or WK gain is claimed.
