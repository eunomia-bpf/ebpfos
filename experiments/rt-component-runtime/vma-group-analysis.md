# VMA merge policy and memory accounting

Four more WK open-boundary-admitted BusyBox functions now load and switch as
one component: `vm_stat_account`, `can_vma_merge_left`, `can_vma_merge_right`
and `is_mergeable_anon_vma`. They belong to the memory-range update paths in
`mm/mmap.c` and `mm/vma.c`: accounting changes persistent memory counters;
the other three decide whether neighboring mappings and their anonymous-memory
sharing relationships permit merging. Calls between them stay inside one BPF
object. This selection has no native callees, indirect calls or assembly.
[Selection](vma-group-selection.csv) records the actual four admitted/closed
WK rows; [candidates](vma-group-candidates.csv) records fourteen small source
units inspected before choosing this group. No whole-image batch ran.

Separate native/eBPF four-vCPU KVM guests each match **144 requests, 720 direct
source calls, eight held calls, eight switches, eight registration rollbacks,
49 expected refusals and zero failures**. The original left/right functions
also call the real anonymous-memory helper internally; those calls are not
included in the 720 direct-entry count. All four original entries retain
independent global BTF contracts. There is no native implementation fallback
on the compiled execution path.

This is a private owned graph under the acknowledged BusyBox workload, with
native Linux run separately. Four additional BusyBox-path originals bring the
RT private coverage to **twenty**; **zero live Linux routes are replaced**.
It does not change WK's admission counts or establish the 80% execution goal.

## State, calls and switching

The 2944-byte owned record contains one memory descriptor, a merge request,
four VMAs, two anonymous-memory identities, eight chain records, observations
and a marker. VMA fields are aligned within the record. Original kernel layouts
come from canonical BTF, with source logical descriptions retained. The fixed
record has no flexible-array payload. Only the accounting function changes
kernel-owned fields: `total_vm`, `data_vm`, `exec_vm` and `stack_vm`. Fixture C
constructs the private input graph; it does not replace any original function
body or perform an actual Linux mapping merge.

Sixteen patterns cover adjacency and page-offset mismatches, ignored soft-dirty
flags, a real flag mismatch, NULL/shared/distinct anonymous roots, and singular
or shared chains in the target, middle and copied-from mapping. A NULL
anonymous root has an empty list. All four left/right outcomes occur. Ten
requests exercise the cross-side check: both individual anonymous checks pass,
left merging succeeds, but right merging must refuse because left and right
have different anonymous roots. This makes the right function's Boolean input
observable. Address and counter wrap cases are C arithmetic diagnostics; they
are not claims about valid live Linux mappings or complete constructors.

Each request accounts pages, checks left merging, then checks right merging
and both anonymous sides. An actual worker on each of the four CPUs is held
after the first two calls. Trials move the worker among four CPUs; private
input mutation is serialized. Closing entries refuses new work, publication,
drain completion and code release until that worker really returns. Preparation
reuses the existing owned and hold maps, preserving current values while a call
is held. All nine loaded objects have distinct program IDs and retain one owned
map ID in each guest.

The compiled C runtime checks the symbol, callable BTF and owned type versions,
publishes a second compiled object, and closes the drained old descriptor.
Calls inside the object are direct. Source contracts bind before common ABI
lowering, preserving the argument conventions fixed in the preceding inode
step. The same compiled runtime manages two supplied registration cells. In
each trial the second registration is deliberately stale after the first has
applied; its inverse restores the registry and leaves the old version and all
completed accounting work intact. Final removal reverses both registrations.
These are supplied entries, not discovery of Linux callback registrations.

## Header mismatches repaired before loading

The initial typed import refuses `vm_stat_account`. BTF encodes both a GNU
zero-element array and a C flexible array with count zero. Its generated C
header spells the memory descriptor's `char flexible_array[]` as `[0]`, while
the original logical source description retains a flexible bound of minus one.
Equal fixed sizes do not establish equal source declarations.

The C++ header printer now recovers this distinction from source debug types
when the named record, member, size and offset match the BTF field. C output
retains the flexible declaration; explicit zero-element arrays stay zero.
Conflicting retained descriptions refuse. No flexible capacity, lifetime or
extra accessible bytes are inferred, and import checks remain strict.

A separate host check finds that C++ assigns one byte to an empty C record.
For this group the old observer reports 144/200-byte merge/VMA records instead
of the C producer's 136/192 bytes. Named empty record declarations now contain
a zero-element byte member only under `__cplusplus`. The C declaration and
its emitted BTF stay unchanged. C++ observers retain the zero C extent; they
never access a flexible payload.

The [host controls](vma-group-host-c-layout.csv) reproduce both old failures:
a genuine flexible-bound mismatch refuses linking, and old C++ member offsets
drift. The corrected C prototype links and all measured C/C++ sizes agree.
The actual group additionally compares **41 C/C++ size/offset facts**, with
33 directly named facts/extents checked against emitted BTF. Source-derived
size and offset assertions protect the fields that exposed the drift. Existing
fifteen enum/prototype and five unwind/link controls still pass. No verifier
semantics, limits or original Linux body are changed.

## Differential results and timings

The [26 checks](vma-group-differential.csv) compare complete native/compiled
case, ownership, held-call, verdict and layout histories. An independent model
reconstructs every normalized state byte, including all pointer selectors and
unused bytes. It checks forty reset batches, every accounting class, ten
unsigned counter wraps, and the results of all five direct calls per request.
Held observations are checked against partial progress: accounting and left
merging are new, while later output fields still retain the previous request.
Publication and rollback preserve current post-return state.

Normalization compares pointer values with actual typed target offsets. The
native root address is known; the compiled root address is recovered from its
memory-descriptor link. This does not independently prove the anchor's absolute
kernel address. Pointer normalization belongs to the report transport and supplies no product
pointer or write permission.

Two additional dentry regression guests reproduce all four preceding histories,
both contracts and all three executable objects' sections. The common manager
also remains byte-identical to that preceding verified runtime. The final
component versions admit at **3050/3051 processed instructions**, with
1147/1146 instruction slots and nineteen function records. The unchanged
manager admits at **4990**. Every component log retains all four independently
checked original entries; the verifier limit remains 1,000,000.

Medians from [the timing extract](vma-group-timings.csv):

| Operation | Native | Compiled |
|---|---:|---:|
| Preparation and load | 29.045 ms | 44.468 ms |
| Publication | 1.470 µs | 7.136 µs |
| Closed interval through publication | 231.580 µs | 376.868 µs |
| Ordinary five-call fixture request | 1.320 µs | 2.761 µs |
| Old descriptor close | 79.095 µs | 89.117 µs |

These include the test-run interface, fixture observations, deliberate refusal
and rollback work, and a shared host's scheduling effects. They do not isolate
ordinary switch overhead or establish performance close to native. The native
kernel trace observes `can_vma_merge_left` during the workload and transport;
it is not evidence that BusyBox called the private compiled copy.

## Evidence and remaining scope

Raw data is compressed and untracked. [Attempts](vma-group-attempts.csv)
distinguish host refusal from executed tests:

- `results/rt-next-selection-20261014-01/`: fourteen selected source units,
  generated types and candidate diagnostics; no KVM and no whole-image run.
- `results/rt-vma-group-20261014-01/`: source prototype refusal, host C/C++
  layout drift and the corrected import diagnostic; no guest executed.
- `results/rt-vma-group-20261014-02/`: both guests pass an earlier construction
  that populated every chain; actual executed source is retained separately
  from a later unexecuted edit. Host-test preparation corrections remain
  distinguishable from product failures.
- `results/rt-vma-group-20261014-03/`: both guests pass with empty chains for
  NULL anonymous roots and complete middle/copied-from bounds. Supplemental
  C layout facts also execute. This case set predates the stronger cross-side
  compatibility case.
- `results/rt-vma-group-20261014-04/`: final two passing guests and all 26 checks,
  including ten cross-side compatibility requests. The final runner includes
  C layout collection before the guests; actual compiler binaries and the
  complete local tool source dependencies are archived.
- `results/rt-vma-dentry-regression-20261014-01/`: two passing preceding-group
  regression guests after the header fix.

The frozen WK compiler suite and the previously verified runtime suite remain
separate and are recorded with the actual L1 image and libbpf identities in
[context](vma-group-context.csv). The newer runtime ledger-bound compiler issue
remains independent. No new native import, KOperation, kernel edit or whole-image
admission claim is made. The graph and two entry cells are supplied; complete
Linux route/user/reference discovery, source registration effects, this group's
layout migration, interrupt contexts and general physical retirement remain
open. Canonical IR, BTF and images were read in place, never copied.
