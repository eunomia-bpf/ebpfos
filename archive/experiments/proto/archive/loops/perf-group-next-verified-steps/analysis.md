# Perf-group successor and match boundary, 2026-10-12

Raw attempts: `results/proto-perf-group-next-verified-steps-20261012-01/`
and `results/proto-perf-group-next-verified-steps-20261012-02/`. This completes
the question listed by the first perf-group search prototype. The
[core failure inventory](../../../../../../experiments/proto/archive/loops/core-verifier-loop-cuts/wk-core-failures.csv)
records the original iterator's loop refusal. WK now has scoped checks for
first native imports, but its completed full-run admission/closure ranking
is pending. No gain for newly unblocked callers is inferred here.

The selected real Linux body takes an event and optional PMU, with its
successor and comparator already inlined. The native diagnostic exports the
same arguments using the C calling convention rather than internal `fastcc`;
it removes tracing/debug/compiler metadata while preserving source instructions.
A separate clone records loads. The configured body has no cgroup loads.
The original first checks whether the RB parent/color word equals its own
node address. That unlinked node returns NULL immediately. A linked node with
a right child descends that subtree's left spine. Otherwise it climbs masked
parents until the current node was a left child, or the parent is NULL.

After obtaining a successor, the source loads the current and successor CPU
fields and tests 32-bit equality. A CPU mismatch returns NULL. An equal CPU
with NULL query PMU accepts without reading the successor's context. Otherwise
it loads `successor->pmu_ctx->pmu` and accepts only an equal identity. A PMU
mismatch returns NULL; it does not restart traversal to find a later match.
Successful return subtracts the original 48-byte RB offset to yield the event.

The C++ transformation checks configured debug layouts: event 1,304 bytes,
RB node 48, group index 72, context pointer 584, CPU 668; context 112 bytes
with PMU at zero; PMU 320 bytes. Fixtures sort complete CPU/PMU/group-index
tuples, build perfect balanced trees and place events/contexts separately.
All-black and red-leaf forms have equal black height. Queries cover current
positions, duplicates, reversed PMU address order, wildcard PMUs and a valid
absent PMU identity. CPU boundary values are arithmetic diagnostics, not real
CPU-registration evidence. Some PMU queries deliberately differ from the
current event's PMU to check the source's immediate-successor decision; they
do not establish a production iterator-caller invariant. Three unlinked
controls use a self-parent node outside any tree.

The existing generic cut is unchanged: two source backedges become pending
returns and resume at the original headers. The 144-byte record has 18 cells,
including 12 conservative spills. No source bound or height cap is introduced.
The primitive and entry use no BPF stack; the read helper uses eight bytes.
Parent/color integer loads are recognized by their mask/inttoptr or self-parent
comparison use. Only logged address portions are normalized, preserving low
tag bits, including the black NULL parent. The helper returns the actual word
unchanged to the source mask and equality test.

Unsplit rejects an infinite loop at instruction 33, after 47 processed
instructions/four states. Primitive and sixteen-call group admit independently
at 355/25 and 417/32 instructions/states, with the 1,000,000 limit unchanged.
Programs have 196/259 BPF slots and 984/1,269 JIT bytes. Both forms complete
all 2,187 requests: 4,374 matching answers, 37,998 identical ordered reads,
unchanged input arrays and zero errors. Native original and observation clone
also match the independent immediate-successor model. Coverage retains all
six exits: three unlinked, 504 exhausted, 56 CPU mismatch, 1,160 PMU mismatch,
232 wildcard matches and 232 explicit matches. Each unlinked control has one
self-parent read and no CPU/context access. All 313 wildcard queries skip the
context load. Both accepted and rejected explicit PMU checks end their trace
at that identity load; there is no later traversal.

Single-step execution returns pending 3,948 times: 2,184 subtree descents
and 1,764 parent climbs, at most seven per request. Every pending trace prefix
matches native and preserves the result sentinel. The group completes these
fixtures in one entry. Completed re-entry is idempotent; invalid phase 99
refuses without mutation. Call totals include those two controls. These nofault
reads and userspace re-entry isolate control flow; live typed memory, producer
validity, locking, lifetime and compiled runtime entry remain open.

Attempt one completes LLVM transformation/code generation but fails the C++
controller build: one extra unsigned CSV format conversion is rejected by
`-Werror`. Neither guest runs. Removing that extra conversion completes the
second build and both guests; the repair changes only the controller format string.
Frozen sources and failures from both attempts remain compressed. Each guest
uses the existing dirty Linux #63 image identified in the README, four vCPUs
and 1 GiB RAM; LLVM 18.1.3/BPF v3 compiles this selected source. Complete logs
retain the named independent successes and negative control. Canonical inputs
are read in place. This is not pristine upstream Linux or WK's current image,
and finite fixtures do not prove general equivalence. No product, native-set
registration, KOperation, whole-image batch, runtime timing or WK gain.
