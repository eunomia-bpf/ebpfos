# Returning radix-tree tag lookup

## Question

Can splitting Linux's `radix_tree_tag_get` at its descent back edge admit the
function with unchanged verifier limits, preserving the encoded child,
selected tag bit and special retry-entry exit?

Completed WK `wk-20261012T212637Z` records `loop_bound: infinite loop detected
at insn #`, own admission false and closure false. Its table has the path
`alloc_pid -> idr_replace -> radix_tree_tag_get`; the canonical BusyBox trace
records seven `alloc_pid` events. This callee is selected through those
recorded call edges, rather than a direct callee trace. The 843 overlapping
blocked paths are graph reach, not a measured invocation count or predicted
admission gain. Selection found no earlier measurement in the prototype
READMEs. See [priority.csv](priority.csv).

## Small setup

Extract only the canonical function. It takes a root pointer, an unsigned
64-bit index and an unsigned 32-bit tag, and returns an integer Boolean.
The configured root's flags and head are at offsets 4 and 8. A node is
576 bytes: its shift byte is at offset 0, its 64 child slots begin at 40,
and its three 64-bit tag words begin at 552. C++ checks these layouts.

The C++ LLVM program uses the existing
[integer-parser loop cut](../integer-parser-verified-steps/shape.cpp) unchanged.
The three forms are uncut, one returning step, and sixteen ordinary calls
to that step. The existing instruction lowering converts the memory bit
test to a word load and selected-bit calculation, preserving its barriers.
No new KOperation, native registration, verifier rule, source loop bound,
product compiler code or record encoding is introduced.

Native executes the original canonical body, including its `btq` instruction.
Its observation body imports the existing lowered function and records every
source read, including the tag-word load. Both run separately from BPF in a
native KVM guest and must match a small lookup model on identical fixtures.
The BPF guest loads the compiled objects, then executes the admitted entries
through `BPF_PROG_TEST_RUN`. It makes no native Linux lookup call.

The private adapter checks array offsets and logs offset, width, pointer
classification and value for each source read. It normalizes actual native
array addresses, preserving the low pointer-tag bits and the numeric entries
1, 7 and 1,026. These scalar addresses describe checked private data; they
do not establish authority over live Linux nodes. Source output and access
order are tested independently of live RCU synchronization.

There are 1,716 fixtures: roots with zero through eleven internal levels;
all three tags; zero, maximum and alternating-bit indices; absent root tags;
cleared first or last node tags; ordinary leaves and value entries; retry
entries at the first or last descent; indices beyond the root's maximum;
and neighboring-slot misses. Additional cases exercise every one of the 64
tag-bit positions for all three tags, at heights 1, 2 and 11. All shifts are
valid configured-tree shifts from 0 through 60. Full-width indices include
`UINT64_MAX`; no signed narrowing is introduced.

## Exact transformation for U

The source first tests the root tag, reads the root head, and computes the
root maximum index. Those checks remain before the loop. Source block `28`
(`bb.5`) tests whether the current encoded entry's low two bits equal 2.
For an internal node it clears those bits to obtain the node address, reads
the shift, selects `(index >> shift) & 63`, loads that child, then tests the
selected tag bit. A clear tag completes with 0. A non-internal entry completes
with 1.

There is one cut: source block `47` (`bb.7`) to `28` (`bb.5`), after the tag
test succeeded and the selected child was compared against
`RADIX_TREE_RETRY`, whose configured value is 1,026. The retry branch remains
an immediate source return of 1. Only the other, taken back edge saves the
encoded child into the current-node PHI's incoming cell, writes phase 1,
and returns pending. The child retains all its low pointer-tag bits.

Resume directly at block `28` with that child. Test its internal-node bits
again; a leaf finishes without another read. An internal child descends
using the saved index and tag. Do not reread the root tag/head or recompute
the initial maximum. The selected child slot is loaded before its tag word,
including on a clear-tag exit, exactly as in the source. Retry comparisons
precede pending returns so the retry marker is never resumed as a node.

The existing cut demotes cross-block values and PHIs, repeats cross-block
demotion after PHI demotion, and makes the predecessor stores execute before
the returning edge. Its record is 18 existing 64-bit cells / 144 bytes,
including 12 spills. Zero source loops remain inside the returning step.

| Cells | Exact contents |
|---|---|
| 0–2 | Original root pointer, 64-bit index and 32-bit tag argument |
| 3 | Reserved argument cell, unused |
| 4 | Phase: 0 first entry, 1 current encoded child, 2 complete |
| 5 | Final integer result, written only on source completion |
| 6–8 | Captured root pointer, index and tag |
| 9–10 | Loaded root head and its integer bits |
| 11 | Maximum index computed from the root node shift |
| 12 | Tag widened for tag-word address calculation |
| 13 | Current encoded entry converted to integer bits |
| 14 | Selected encoded child loaded from a node slot |
| 15 | Maximum-index PHI, including the direct-root case's zero |
| 16 | Current-node PHI incoming entry: root head initially, selected child on the cut |
| 17 | Integer return PHI |

Status is 0 pending, 1 complete, 2 null record or invalid phase. Completion
and invalid-phase entries leave the record and source data unchanged. The
sixteen-call group stops on completion or invalid status. It publishes no
source work cap: if still pending after sixteen calls, another entry would
continue the same lookup. In these finite trees the maximum is twelve steps,
so every sixteen-call group completes in one entry. The one-step form
exercises up to eleven pending returns. The driver's 32,768-entry ceiling
and observer's 128-event capacity are diagnostic failure limits, not source
bounds; the largest observed case has 36 reads.

## Result and what it teaches

| Form | Load | Processed instructions, limit 1,000,000 | Executed comparisons |
|---|---|---:|---:|
| Uncut | Infinite loop at instruction 72 | 113 | 0 |
| Returning step | Accepted; named global step independently checked | 316 | 1,716 |
| Sixteen-call group | Accepted; named step and group independently checked | 406 | 1,716 |

All 3,432 comparisons match the separately run original Linux and observation
body, including 46,272 ordered reads and 5,460 pending returns. All input
bytes remain unchanged. Result, read-prefix, access, pending-result,
completed-phase and invalid-phase errors are zero. Each form covers 1,032
true and 684 false outcomes. The 264 retry cases per form finish after the
selected tag test without reading the retry marker as a node.

The compiler lesson is to preserve the selected encoded child and cut only
after the source's successful tag and non-retry tests. Resume the original
header with that child; a successful descent to a leaf needs a later header
visit even though it requires no further memory read. The initial root
checks occur once per source call, not once per returning step.

These measurements answer that control-flow question on private trees.
Live typed node pointers, RCU lifetime, exclusion of tag/deletion races,
caller authority, legal contexts, record placement and compiled runtime
re-entry remain product compiler/runtime obligations. Linux's source itself
requires excluding tag modification and node deletion for a reliable result.
No whole-image admission or closure gain has been measured.

Clang/LLVM 18.1.3 targets BPF v3. Both four-CPU, 1 GiB KVM guests reuse Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, build #63, GCC 13.3 / binutils 2.42.
[context.csv](context.csv) records its hash. Its verifier analyses, JIT and
budgets are unchanged. This is the existing dirty diagnostic image, not a
pristine upstream image or the current WK L1 image.

## Evidence and reproduction

[analysis.md](analysis.md), [measurements.csv](measurements.csv),
[native.csv](native.csv), [cases.csv](cases.csv),
[boundaries.csv](boundaries.csv), [tag-slots.csv](tag-slots.csv),
[retry-exits.csv](retry-exits.csv) and [preparation.csv](preparation.csv)
retain the measured results and preparation diagnostics. Compressed raw
source, commands, IR, objects, verifier logs, native observations and KVM
output remain untracked in `results/proto-radix-tag-20261013-preflight/` and
`results/proto-radix-tag-20261013-01/`. Canonical IR, BTF and images were reused
in place.

```sh
python3 experiments/proto/archive/loops/radix-tag-verified-steps/run.py \
  --out results/proto-radix-tag-rerun
python3 experiments/proto/archive/loops/radix-tag-verified-steps/extract.py \
  --raw results/proto-radix-tag-rerun \
  --preflight results/proto-radix-tag-20261013-preflight
```
