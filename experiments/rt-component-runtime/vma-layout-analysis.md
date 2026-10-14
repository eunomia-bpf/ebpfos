# VMA state layout migration and rollback

The [four-function VMA group](vma-group-analysis.md) now changes its owned
container from **2,944 to 3,008 bytes**, moving the retained state by64 bytes
and adding an unsigned field whose declared default is zero. The original
Linux memory descriptor, merge request, VMAs and anonymous-memory records keep
their layouts. The functions remain the original `vm_stat_account`,
`can_vma_merge_left`, `can_vma_merge_right` and `is_mergeable_anon_vma`, selected
from WK's completed open-boundary admissions. Their closure has no native
callee, indirect call or assembly. No native entry or KOperation was added.

Separate four-vCPU KVM native and compiled guests each pass **152 requests,
760 direct source calls, eight held calls, eight switches, 24 completed copies,
eight cancellations, eight partial-publication rollbacks, 125 expected refusals
and zero failures**. Original nested helper calls are additional to the760.
The fresh switching-only regression passes another144 requests and720 direct
calls in each guest. All four regression histories, both contracts and all
three executable objects equal the preceding VMA group. The extractor passes
**29 checks**. The44 CSVs are at most945,403 bytes each.

This is still a private owned graph driven by the acknowledged BusyBox
workload. It preserves RT's **twenty private BusyBox-path originals and zero
live Linux routes replaced**; it does not increase WK's admission count or
establish the80% BusyBox execution goal. Native original functions execute
only in the separate native guest. The compiled guest executes the compiled
C runtime, its generated migration and the compiled original functions.

## Generated migration

`contained_graph.cpp` reads the BTF of both actual C layouts. The generated C
covers144 pointer fields,185 scalar leaves including seven named bitfields,
and26 numeric storage regions occupying160 bytes. Four read-only leaves must
already agree with initialized destination storage. Six empty C records and
one fixed-end flexible tail contribute no payload or pointer targets.

Every pointer is validated before the first destination store. A populated
pointer must identify a retained contained subobject of the proper type; the
copy assigns its corresponding destination address through typed C expressions.
The populated VMA, anonymous-memory and list pointers are rebased, preserving
cycles and sharing. Pointer bits are never copied through numeric storage.
Qualified pointer types remain qualified. This fixture leaves their values
NULL; no non-NULL qualified-domain migration or lifetime transfer is claimed.

The actual source exposes two previously unsupported forms. Empty records
have no value bytes. Named integer bitfields are copied through their C
fields, retaining their BTF widths and underlying types; read-only bitfields
must already agree. Neither form supplies an addressable migration target.
An anonymous numeric union in each VMA exposes its16-byte representation as
`vm_start` and `vm_end`, with no full-size named alternative. The generator
requires a disjoint complete cover of numeric storage before emitting those
copies. It does not infer an active member or admit pointers into that union.

The prior host checks pass, with the old blanket bitfield refusal replaced by
positive bitfield tests. New host controls perform128 bidirectional copies and
256 refusals before stores, including signed and read-only bitfields, nonzero
anonymous numeric storage, empty-record addresses, qualified pointers and
reverse defaults. The previous tool refuses this shape. These are host
diagnostics, not verifier evidence. Running the actual new archived C++ tool
on the preceding dentry schema produces byte-identical migration C; no extra
KVM execution is claimed for that comparison.

Each version defines its own owned map, retaining complete record BTF. The
manager owns both allocations, and publication reuses the appropriate map.
Component lowering keeps canonical callable BTF; only the layout manager uses
the owned schema BTF. Logical imports still bind before the common ABI
lowering. Both exact owned type versions match the generated plan; linking
refuses a mismatched layout rather than coercing it.

## Drain, failure and publication

In every trial, an actual worker is held after accounting and left merging,
before right merging and the two anonymous-memory checks. Trials cover all
four CPUs. Closing entries refuses new work, migration and code release until
that worker actually returns. The controller explicitly reports these
synchronous test-run activations to the compiled runtime; this is not automatic
enumeration of Linux tasks, interrupt frames or saved returns.

After drain, the generated migration copies the current graph into the
inactive allocation. Cancellation leaves the live graph and both registrations
unchanged. The old version then accepts another request and completes five
more source calls. Subsequent publication copies that current state; it never
restores the earlier checkpoint. References into the other allocation and an
external operations pointer each refuse before stores in all eight trials.
Four reverse trials also refuse a non-default added field before stores.
Wrong candidates, tokens and object ordinals cannot access the inventory.

The runtime refuses code-only publication for a changed layout. A deliberately
stale second registration fails after the first was applied; its inverse
restores the registry, retains the old code/type binding and leaves both entries
closed. A fresh selection, drain and copy then publish both entries and the new
layout in one epoch. Final removal reverses both registrations. The two entry
cells are supplied by this fixture; these functions do not demonstrate discovery
or transfer of Linux callbacks, timers or work registrations.

The extractor reconstructs every byte of normalized active state, including
partial progress during the held call. It checks both complete normalized
allocations at copied/publication observations and72 complete-record unchanged
checks around refusal/cancellation. All16 input patterns, all accounting
classes and all four merge outcomes occur. Eleven requests exercise the case
where both individual anonymous checks pass but right merging refuses because
the left and right mappings have different anonymous roots. The added default,
read-only values, list topology, counters and completed work survive both
migration directions and rollback.

## Admission and timings

The L1 image is Linux7.1.8, SHA256
`2922b6f3174a5d65008254680fb89734b263aea6ae45e0da4f019677cf5c357a`;
Clang/LLVM18.1.3 emits the actual objects. The retained compiler records in the
raw and [context](vma-layout-context.csv) identify both frozen pass suites:
WK's component recipe and the previously admitted runtime recipe. Complete
local tool sources, tools, IR, BTF, objects, commands and verifier logs are
retained compressed. The canonical IR, canonical BTF and image are read in
place.

Both component versions independently check all four original global entries:
3050/3071 processed instructions,1147/1150 slots and19 function records.
The complete layout runtime admits at **156,782 processed instructions** under
the unchanged **1,000,000** limit. The native guest also loads the component
objects to compare the loading protocol, but calls their native originals.
The compiled guest loads and calls the compiled runtime and originals.

| Median transport measurement | Native | Compiled |
|---|---:|---:|
| Prepare replacement |30.897 ms|27.199 ms|
| Final copy |2.560 us|10.645 us|
| Publish code, entries and layout |1.776 us|8.360 us|
| Final drain/retry/copy/publication interval |267.038 us|382.593 us|
| Whole closed interval, including injected failures |1.775 ms|1.958 ms|
| Close old program |79.988 us|90.267 us|
| Ordinary request with five direct calls |1.411 us|2.735 us|

Eight switch trials and128 ordinary requests supply these samples. Timings
include the test-run/control transport; the whole closed interval also includes
state observation and deliberate failures. They do not isolate migration
instructions, direct-call overhead or production switch latency, and do not
establish zero switchability cost. Source calls inside the object remain direct.
The native kernel traces record7360/9740 `can_vma_merge_left` events during
the native/compiled workloads, including transport activity. Those events
establish neither live compiled routing nor an isolated BusyBox call count.

## Attempts and retained evidence

[Attempts](vma-layout-attempts.csv) records all six raw roots:

- `results/rt-vma-layout-20261014-01/`: host generation refuses the empty
  `mm_cid` record before any guest.
- `results/rt-vma-layout-20261014-02/`: the old bitfield-negative assertion
  stops the host regression; the new supported behavior gets positive controls.
- `results/rt-vma-layout-20261014-03/`: an orchestration tuple error stops
  before schema generation or any guest.
- `results/rt-vma-layout-20261014-04/`: contract extraction refuses the
  declaration-only storage root omitted from emitted BTF. Strong owned-map
  definitions repair it; no contract check is relaxed.
- `results/rt-vma-layout-20261014-05/`: both final guests pass. It also retains
  host repair notes, the later dentry C comparison and final extraction.
- `results/rt-vma-layout-regression-20261014-01/`: both fresh regression guests
  pass with complete preceding histories, executable objects and contracts.

[Results](vma-layout-results.csv), [checks](vma-layout-differential.csv),
[plan](vma-layout-migration-plan.csv), [programs](vma-layout-programs.csv),
[verifier](vma-layout-verifier.csv), [timings](vma-layout-timings.csv),
[cases](vma-layout-cases.csv), the eight ownership parts and eight migration
parts retain the small committed evidence. The remaining CSVs retain observer
layouts, selected WK rows, compiler context, host checks, decoded state and
individual timings. Raw archives stay available.

These finite schedules establish the supplied graph's behavior. Complete
Linux object/alias discovery, live locking and qualified-pointer lifetimes,
all layout users and producers, sleeping/interrupt handover, physical storage
retirement, complete effect discovery and live BusyBox routing remain open.
The runtime itself has not been replaced. No whole-image batch, kernel change,
new native import, verifier relaxation or new KOperation was used.
