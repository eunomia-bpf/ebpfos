# VMA page-protection layout migration

The page-protection component now switches its owned record from 3,328 to
3,392 bytes and back using BTF-generated migration. A new reserved word moves
the retained VMA/file/mapping/inode/superblock/backing state by 64 bytes;
Linux's original inner types and original function bodies remain unchanged.
Both native and compiled four-vCPU KVM guests complete 152 requests, 456
direct original-function calls, 24 copies, eight cancellations, eight switches,
eight publication rollbacks and 133 expected refusals with zero failures.

This extends the [preceding code-only step](protection-group-analysis.md).
The two BusyBox roots are `vma_set_page_prot` and `vma_wants_writenotify`, with
`vma_fs_can_writeback` retained for closure. They execute through private typed
component entries alongside BusyBox. Live Linux mmap calls still run in the
native L1 kernel: **live routes replaced remain zero**. Current-checker private
coverage stays ten original BusyBox functions, historical private coverage 26,
with sixteen historical originals awaiting current-checker recheck. This is
not 80% execution-path replacement or general object/user discovery.

## Native counterexample and compiler correction

The first native KVM attempt, `results/rt-protection-layout-20261014-01/`,
completes the workload but reports 14 failures: seven cancellation copies
return `-ERANGE` for valid changed VMA flags, followed by their expected-copy
state mismatches. Later copies happen to pass after another source operation
changes the flags. A later success cannot excuse the earlier refusal; this
attempt never starts the compiled guest.

Linux exposes the same numeric union storage through a const `vm_flags` view
and a mutable `flags.__vma_flags` member. The old generator treats any const
alternative as making the whole union read-only, requiring the inactive
object's flags to equal the current active flags before copying. They differ
in seven trials. This is a conservative generator restriction, not verifier
rejection or a reason to overwrite the const view.

C++ `contained_graph.cpp` now selects a named, full-size, offset-zero mutable
member of a pointer-free anonymous numeric union. It copies through that
actual C member. The member and all of its contained values must have no
const qualification; an enclosing const object keeps the old equality-only
path. Missing or partial writable covers remain read-only. No pointer union,
function address, qualifier cast, integer address reconstruction, verifier
rule or budget is added. In this graph, the VMA flags and inode link-count
unions acquire writable covers; four genuinely read-only leaves remain.

The new host diagnostic performs 128 round-trip copies and 320 pre-store
refusals covering const enclosing objects, const-only unions, partial covers,
external references and non-default inverses. The actual old generator refuses
all 64 valid mutable-view inputs. Existing graph and empty-union host controls
also pass. Host diagnostics are distinct from the actual KVM execution below.

The full plan retains all 213 pointer leaves, 335 scalar leaves, 41 numeric
storage leaves covering 212 bytes, one empty record and seven empty union
views (26 zero-valued leaves). All **195 ordinary pointer target sets are
identical to the first native-counterexample plan**; their cells move 64 bytes.
The largest void-reference domain retains 757 actual addressable subobjects.
The existing sixteen-leaf validation and copying phases finish all checks
before any destination store. No target, field or migration work is truncated.

## Actual inputs and execution

Final layout raw output: `results/rt-protection-layout-20261014-03/`.
Fresh code-only regression: `results/rt-protection-layout-regression-20261014-01/`.
Both contain compressed logs, commands, full guest histories, emitted objects,
selected IR, generated C, actual tool sources/binaries and work archives.
Canonical IR, BTF and images are read in place; only selected modules are
retained. The already-frozen provider is
`results/rt-protection-selection-20261014-02/`. Completed WK reference verdicts
come from `20261014T093522Z`, whereas the actual selected source was frozen
from `20261014T112157Z` preparation. Fresh admission checks the actual objects;
this is not an isolated same-input WK compiler delta.

The L1 image is Linux 7.1.8 with the generic 215e4ffe8 argument-checking
correction, read from
`.build/wk-typed-store-20261014T092314Z/image/arch/x86/boot/bzImage`, SHA256
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
Each guest has four vCPUs and 1 GiB RAM. LLVM 18.1.3 component and C-runtime
compiler recipes are restored separately from the same retained recipes as
the preceding component step. [Context](protection-layout-context.csv)
records the actual compiler and library identities. No kernel change, new
native import, KOperation or whole-image batch is used.

`run_protection.py --layout` compiles the generated C and existing product C
migration/loading/entry/effect runtime through the project pipeline. The C++
libbpf controller supplies test transport and observation. Source symbol,
logical prototype and physical ABI checks precede common lowering; original
functions stay direct BPF subprogram calls. Each component has its own actual
owned-layout map and BTF publication contract, checked against the planning
schema. Native original Linux bodies run in a separate guest; compiled calls
have no native fallback. The native controller also load-checks the component
objects while executing the originals through native C calls.

The complete compiled migration runtime admits at **228,674 processed
instructions** under the unchanged 1,000,000 limit. Components admit at
1,207 / 1,235 processed instructions; both original roots are checked
independently, and the helper implementation is checked in caller context.
The two versions have 610 / 607 translated slots and 12 function records.
[Verifier output](protection-layout-verifier.csv) and
[program observations](protection-layout-programs.csv) retain all nine
independent loads in each guest.

## Migration, cancellation and rollback

`extract_protection_layout.py` independently computes Linux's protection-table
lookup, preserved PTE/protection-key bits, write/shared tests and mapping
writeback conditions. It reconstructs every normalized active owned byte,
including partial held-call progress and rejected external references.
Actual C/C++ sizes and offsets agree with emitted BTF, including the source
flags-union offset. Original protection-table, supported-mask and noop backing
object initializers remain retained; no fabricated state definition is used.

A call is held after its first predicate and before the setter. The runtime
closes entry admission; drain, migration, release and another entry refuse
while the actual call remains in flight. Only after return may the complete
owned record be migrated. File/mapping/inode/superblock/backing references
are rebuilt through typed C subobject selectors; six typed graph cells have
normalization rules, and unused reference cells remain NULL. Operations-table
cells are NULL at these copy points; non-NULL callback migration is not claimed.

Eight copied inactive candidates are cancelled. The old entry reopens and
completes another source operation, which the later migration must retain.
A deliberately stale second entry registration then makes publication fail
after applying the first; its inverse restores the current registry, leaves
the current owned state intact and keeps entries closed. A fresh drain and
copy of **current** state precedes successful publication. No old pre-drain
snapshot replaces completed work. Both entries and the owned layout publish
in one epoch. Final removal applies registration inverses and empties their
runtime registry. These are runtime entry effects; the original protection
functions do not register timers or work items.

There are 24 external-reference refusals across file, ordinary void and const
operations-table domains, and four inverse-default refusals. Every rejection
occurs before stores; 88 full-record unchanged checks retain both objects.
Inactive copy storage is not a second runnable layout. The constant protection
table and original mutable mask/noop maps stay shared, with their map IDs
retained across all nine loads; old/new owned maps keep distinct stable IDs.

All **34 comparisons** pass. The final layout pair has 166 ownership/migration
observations, eight held calls and 88 full-record unchanged checks per guest.
The independent model retains all 32 flags patterns and five mapping cases,
41 protection changes, three true direct predicates and three nested
write-notify decisions. BusyBox completes 128 file-workload rounds in each
guest; native L1 traces contain 5,639 / 8,599 predicate events. These trace
events establish native workload reach, not compiled entry routing.

[Checks](protection-layout-differential.csv),
[results](protection-layout-results.csv),
[decoded state](protection-layout-states.csv),
[migration plan](protection-layout-migration-plan.csv) and complete case,
ownership and migration CSVs retain the evidence. All 53 CSVs are at most
369,053 bytes.

The code-only regression retains all preceding complete histories and all
three executable objects while completing 144 requests, 432 direct calls,
eight switches and eight registration rollbacks per separate guest. It checks
that the optional layout fixture and artifact-reader repair preserve the
preceding compiled entry behavior; it is not a rerun of every historical
migration runtime.

## Archive comparison counterexample

Host probe `results/rt-protection-layout-probe-20261014-01/` found a separate
reporting bug: `retained_work_members` matched basenames anywhere in a work
archive. For the signal run, `work/prior-vma/generated.c` (671,107 bytes) silently
replaced `work/generated.c` (1,338,665 bytes). The root schema survived a later
archive position, producing a false comparison of two different components.
Both initial and corrected comparison reports remain compressed.

The shared orchestration reader now requests exact `work/<name>` members;
subdirectories cannot replace root files or supply a missing root. Direct
and nested archive tests pass. The corrected root signal file also equals
its independently retained top-level compressed output. This repair affects
artifact selection, not generated source algorithms or kernel semantics.

Corrected host regeneration leaves load-average and signal migration C
byte-identical. Previous VMA and dentry migration C changes where complete
mutable union members replace equality-only numeric views; no fresh KVM
execution of those earlier migration objects is claimed. Their pointer sets
and existing generic host restrictions remain. The new VMA protection KVM
pair exercises the actual changed-flags counterexample.

## Timing and scope

| Observation | Native median | Compiled median |
| --- | ---: | ---: |
| Prepare/load next component | 30.225 ms | 16.582 ms |
| Successful publication transport | 2.140 µs | 36.585 µs |
| Final copy | 10.120 µs | 76.285 µs |
| Final drain/copy/failure/retry interval | 376.658 µs | 2,087.090 µs |
| Whole closed interval, including cancellation/refusal tests | 2.412 ms | 11.871 ms |
| Retire old program reference | 88.107 µs | 114.025 µs |
| Ordinary three-call request | 1.350 µs | 27.320 µs |

Switch statistics each have eight samples; ordinary requests have 128.
Compiled ordinary samples range from 18.160 to 186.890 µs. The kernel reports
unstable TSC/inter-CPU skew in the raw boot logs. These are descriptive
transport observations; [timing CSV](protection-layout-timings.csv) and all
per-mode samples retain their practical limits.

Times include test transport, scheduling and map observations; the closed
interval includes deliberately failed publication and recovery. Preparation
finishes before admission closes. Ordinary timings measure a three-call
fixture request, with entry reservation/release outside the timed interval.
They do not isolate switchability cost or establish zero overhead or speedup.
Raw timing ranges remain in the CSVs.

This is an owned enclosing-record layout change, not relayout of Linux's VMA
internals, arbitrary allocations or externally observable addresses. All users
and both roots are explicit in this test. Live Linux routing, complete object/
alias/producer discovery, non-NULL callback state, locking/lifetime handover,
physical reclamation and general runtime self-replacement remain open.

[Attempts](protection-layout-attempts.csv) cite all five raw roots. The second
layout attempt, `results/rt-protection-layout-20261014-02/`, stops before any
guest on a syntax error in the new host test; its corrected test passes with
the retained actual tools. Final source, failed test and corrected test are
kept separately. Neither host setup failure is verifier admission evidence.

Reproduce with the selected inputs retained in the preceding component run:

```sh
python3 archive/experiments/rt-component-runtime/run_protection.py --layout --out results/NEW-PROTECTION-LAYOUT
python3 archive/experiments/rt-component-runtime/run_protection.py --out results/NEW-PROTECTION-REGRESSION
python3 archive/experiments/rt-component-runtime/extract_protection_layout.py \
  --run results/NEW-PROTECTION-LAYOUT --regression results/NEW-PROTECTION-REGRESSION
```

The extractor also reads the small retained probe/first-failure reports for
counterexample and default-output comparisons, rather than inventing another
execution of those runs.
