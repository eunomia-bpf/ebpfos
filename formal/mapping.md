# Formal theorem-to-implementation mapping (M7)

Mapped so far: F1 one-buffer ordering and finite snapshot-copy plans. This is
partial mapping, not closure of M7. The inventory is complete for
`Core/InPlaceTransfer.lean`, `Core/InPlaceRecords.lean`,
`Core/FiniteTransfer.lean` and `Core/FiniteRecords.lean`. Other modules still
need declaration-by-declaration mapping. No proof or design is changed.

## Inventory and evidence boundary

The F labels are work families in `docs/implementation.md`, not Lean namespaces:

- F1: local obligations/composition, byte running systems, finite copying and
  one-buffer ordering; the sections below cover the last two parts.
- F2: retained rollback, transfer, mixed trust and complete return episodes.
- F3: eBPFOS, plugin-host and rolling-upgrade instances.
- F4: paper statements and positioning; references to proved declarations,
  rather than an independent theorem namespace.
- F5: native arenas, typed pointer graphs, x86-TSO stop/publication/switching.
- F6: late-bound rule decisions, inherited queued work and graph epochs.
- Additional named proof families: foundation soundness/recovery/lifecycle/layout,
  separation, admission/composition, object lifetimes, controller progress,
  verified-body bridges; F7 scalar state contracts and F8 context/resource
  typing and derived obligations. These are pending mapping, not omitted
  because the milestone mentions only F1-F6.

Statements below summarize the actual declarations, including their premises.
The exact Lean signatures follow each table. Names in the first section are
under `Replacement.InPlace`; later sections state their namespace. A test
exercises a finite implementation illustration; it does not discharge the
universal theorem or a compiler/JIT premise.
`none` means no implementing product mechanism or no applicable execution
check was identified for that row, as qualified in its gap column.

The production counterpart inspected here captures separate source/backup
buffers (`runtime/link/epoch_capture.h:67`, `rt_epoch_snapshot_capture_all`)
and commits converted records (`runtime/link/epoch_snapshot.h:141`,
`rt_epoch_snapshot_commit`). `tools/componentizer/migrate/typed_migration.cpp:62`,
`main`, emits distinct `restrict source`/`restrict target` conversion functions
at lines 118-135; their clearing/copying order is not the one-buffer algorithm.
The exact two-retained-word/one-added-word growth and compaction implementations
are the native **illustration** in `formal/Instances/Examples/inplace_records.c`,
outside the production runtime/compiler/kernel/AOT paths. No corresponding
one-buffer plan executor was identified in those paths. The separate F5 graph
mover and F3 certified single-field store bridge require their own mappings;
they are not evidence for an arbitrary generated in-place loop.

## F1: one-buffer transfer and finite record ordering

| theorem | statement (short) | Lean name and file | implementing code (file:line, function) | test that exercises it (test path, or "none") | gap |
|---|---|---|---|---|---|
| input_frame | An allowed store leaves a remaining input value unchanged. | `Replacement.InPlace.input_frame`; `formal/Core/InPlaceTransfer.lean:20` | none; the generic input/plan executor has no product counterpart | none | G1: abstract input lemma; the record illustration is not a generic executor. |
| refines | Safe order and agreement on remaining inputs imply current-heap execution equals immutable-source copying. | `Replacement.InPlace.refines`; `formal/Core/InPlaceTransfer.lean:35` | none; snapshot counterpart: `runtime/link/epoch_capture.h:67`, `rt_epoch_snapshot_capture_all` | none | G1, G2: no general safe-plan extractor or C-loop refinement certificate. |
| snapshot | A safe plan executed on one heap equals copying from that heap held immutable. | `Replacement.InPlace.snapshot`; `formal/Core/InPlaceTransfer.lean:50` | none; separated-buffer counterpart: `runtime/link/epoch_snapshot.h:141`, `rt_epoch_snapshot_commit` | none | G1, G2: product capture/commit does not instantiate one-buffer execution. |
| terminates | A plan of length N has a complete execution of exactly N modeled stores. | `Replacement.InPlace.terminates`; `formal/Core/InPlaceTransfer.lean:58` | none; finite record counterpart: `formal/Instances/Examples/inplace_records.c:4`, `inplace_grow`, and `:13`, `inplace_compact` | none | G3: no native instruction, store-count or termination correspondence. |
| remaining | Each modeled write reduces the pending-plan length by exactly one. | `Replacement.InPlace.remaining`; `formal/Core/InPlaceTransfer.lean:64` | none; the product has no pending `InPlace.Cursor` | none | G3: a C loop index is not a proved model cursor. |
| wrong_order_loses_input | Writing constant 7 before reading cell 0 yields 7, whereas the saved-input specification yields 11. | `Replacement.InPlace.wrong_order_loses_input`; `formal/Core/InPlaceTransfer.lean:68` | none; negative fixture only | tests/test_inplace_records.py::test_inplace_records_order_and_frame (bad_input) | G1: checked counterexample, not an implementing production mechanism. |
| grow_safe | Reversed growth order satisfies the no-earlier-write/later-read condition for every count/base/default. | `Replacement.InPlace.grow_safe`; `formal/Core/InPlaceRecords.lean:12` | none in product; illustration: `formal/Instances/Examples/inplace_records.c:4`, `inplace_grow` | tests/test_inplace_records.py::test_inplace_records_order_and_frame | G1, G2: descending order exists in the illustration; arbitrary C/extracted-plan correspondence is open. |
| compact_safe | Forward compaction order satisfies that condition for every count/base. | `Replacement.InPlace.compact_safe`; `formal/Core/InPlaceRecords.lean:21` | none in product; illustration: `formal/Instances/Examples/inplace_records.c:13`, `inplace_compact` | tests/test_inplace_records.py::test_inplace_records_order_and_frame | G1, G2: ascending order exists in the illustration; arbitrary C/extracted-plan correspondence is open. |
| reverse_copy | Reversing a plan with distinct destinations preserves immutable-source copy results. | `Replacement.InPlace.reverse_copy`; `formal/Core/InPlaceRecords.lean:29` | none; no product snapshot-plan reversal | none | G1: algebraic plan lemma; testing a replacement Python/C model would not exercise product code. |
| grow_snapshot | In-place reversed growth equals the forward immutable-source population specification. | `Replacement.InPlace.grow_snapshot`; `formal/Core/InPlaceRecords.lean:42` | none in product; illustration: `formal/Instances/Examples/inplace_records.c:4`, `inplace_grow`; snapshot counterpart: `runtime/link/epoch_snapshot.h:141`, `rt_epoch_snapshot_commit` | tests/test_inplace_records.py::test_inplace_records_order_and_frame | G1, G2: native example checks fields against original bytes; no product in-place refinement. |
| compact_snapshot | In-place compaction equals copying the current retained fields from an immutable source. | `Replacement.InPlace.compact_snapshot`; `formal/Core/InPlaceRecords.lean:47` | none in product; illustration: `formal/Instances/Examples/inplace_records.c:13`, `inplace_compact` | tests/test_inplace_records.py::test_inplace_records_order_and_frame | G1, G2: finite example checks current fields; no product in-place refinement. |
| grow_word | Every live grown record contains the added default then both original retained words. | `Replacement.InPlace.grow_word`; `formal/Core/InPlaceRecords.lean:51` | none in product; illustration: `formal/Instances/Examples/inplace_records.c:4`, `inplace_grow` | tests/test_inplace_records.py::test_inplace_records_order_and_frame (existing example lines 22-29) | G1, G2: arbitrary counts/fields are proved only for the Lean algorithm. |
| compact_word | Every compacted retained field equals its current source field at offset 3*r+f+1. | `Replacement.InPlace.compact_word`; `formal/Core/InPlaceRecords.lean:58` | none in product; illustration: `formal/Instances/Examples/inplace_records.c:13`, `inplace_compact` | tests/test_inplace_records.py::test_inplace_records_order_and_frame (existing example lines 38-45) | G1, G2: current data is checked; native/compiler correspondence remains open. |
| grow_frame | Every byte outside the three-word-per-record growth arena is unchanged. | `Replacement.InPlace.grow_frame`; `formal/Core/InPlaceRecords.lean:65` | none in product; illustration: `formal/Instances/Examples/inplace_records.c:4`, `inplace_grow` | tests/test_inplace_records.py::test_inplace_records_order_and_frame (existing example lines 23-24) | G1, G4: example guard comparisons are finite, not all-address ownership proofs. |
| compact_frame | Every byte outside the two-word-per-record compaction target is unchanged, including its unused tail. | `Replacement.InPlace.compact_frame`; `formal/Core/InPlaceRecords.lean:71` | none in product; illustration: `formal/Instances/Examples/inplace_records.c:13`, `inplace_compact`; different product behavior: `runtime/link/epoch_snapshot.h:57`, `rt_epoch_snapshot_write` | tests/test_inplace_records.py::test_inplace_records_order_and_frame | G1, G5: existing example checks the tail; added host control checks both outer guards. Product commit clears managed tail bytes. |
| grow_length | The growth plan contains exactly 3*count moves. | `Replacement.InPlace.grow_length`; `formal/Core/InPlaceRecords.lean:77` | none; illustration: `formal/Instances/Examples/inplace_records.c:4`, `inplace_grow` has three C assignments per iteration | none | G3: no actual-store counting or compiler correspondence; functional output cannot establish a store count. |
| compact_length | The compaction plan contains exactly 2*count moves. | `Replacement.InPlace.compact_length`; `formal/Core/InPlaceRecords.lean:80` | none; illustration: `formal/Instances/Examples/inplace_records.c:13`, `inplace_compact` has two C assignments per iteration | none | G3: no actual-store counting or compiler correspondence. |
| forward_order_loses_fields | For one record, unsafe forward order destroys 11/22 into 7/7; reversed growth preserves 11/22. | `Replacement.InPlace.forward_order_loses_fields`; `formal/Core/InPlaceRecords.lean:85` | none in product; correct illustration: `formal/Instances/Examples/inplace_records.c:4`, `inplace_grow` | tests/test_inplace_records.py::test_inplace_records_order_and_frame (bad_fields/good_fields) | G1: the negative fixture is deliberately unsafe and is not a product migration. |
| grow_bounds | Every growth target lies in [base,base+3*count); each saved source lies in [base,base+2*count). | `Replacement.InPlace.grow_bounds`; `formal/Core/InPlaceRecords.lean:94` | none in product; illustration: `formal/Instances/Examples/inplace_records.c:4`, `inplace_grow` | tests/test_inplace_records.py::test_inplace_records_order_and_frame (finite allocation/guards only) | G4: no native address-fit, capacity, lifetime or all-access instrumentation certificate. |
| compact_bounds | Every compaction target lies in [base,base+2*count); each saved source lies in [base,base+3*count). | `Replacement.InPlace.compact_bounds`; `formal/Core/InPlaceRecords.lean:109` | none in product; illustration: `formal/Instances/Examples/inplace_records.c:13`, `inplace_compact` | tests/test_inplace_records.py::test_inplace_records_order_and_frame (finite allocation/guards only) | G4: guards cannot establish read bounds; native pointer/capacity/lifetime correspondence is open. |

### Gaps

- **G1 ? model/product connection:** the arbitrary `List Move`/`Safe` executor
  and its two-to-three-word record specialization have no identified product
  in-place implementation. The C illustration follows the intended record
  order, but there is no whole-C-function/extracted-loop refinement proof.
  Abstract input/frame/reversal lemmas therefore have no product test to add;
  a surrogate executor would only test a second implementation of the model.
- **G2 ? source and deployment:** no concrete generated plan exports the
  required safe ordering/input-agreement certificate for arbitrary migrations.
  Separate snapshot buffers avoid the ordering hazard by a different mechanism.
  Tests of their capture/commit path cannot close this one-buffer gap.
- **G3 ? work:** lengths and decreasing cursors count Lean word-store steps.
  Existing C loops and a terminating finite test do not establish exact native
  store counts or general source termination. Instrumenting a new model/copy
  would not prove correspondence to compiled code; this remains a gap rather
  than a synthetic counter test.
- **G4 ? native memory:** Nat cell bounds do not supply machine-address fit,
  live reserved capacity, object ownership, complete read bounds or lifetime.
  The existing native illustration has finite guards. These declarations do
  not prove compiler/JIT correctness, arbitrary pointer graphs or weak memory.
- **G5 ? tail semantics:** `inplace_compact` leaves unused tail bytes current;
  `rt_epoch_snapshot_write` explicitly zeroes `[target_bytes, storage_bytes)`.
  Do not map that product function to `compact_frame` without this difference.
  The separate `InPlaceReturn` cleared-return theorems still need mapping.

### Exact declarations

These signatures are transcribed from the two Lean sources (proof bodies
omitted), in their original `namespace Replacement.InPlace` with
`open FiniteTransfer`. The source locations in the table identify each proof.

`formal/Core/InPlaceTransfer.lean`:

```lean
theorem input_frame (bytes : Bytes.Memory) (written : Nat) (value : Bytes.Word) (input : Input)
    (separate : Avoid input written) :
    input.value (Bytes.write bytes (WordMemory.address written) value) = input.value bytes

theorem refines (source current : Bytes.Memory) (plan : List Move) (safe : Safe plan)
    (agree : ∀ move ∈ plan, move.input.value source = move.input.value current) :
    execute plan current = copy source plan current

theorem snapshot (bytes : Bytes.Memory) (plan : List Move) (safe : Safe plan) :
    execute plan bytes = copy bytes plan bytes

theorem terminates (bytes : Bytes.Memory) (plan : List Move) :
    Evolution.Steps Step plan.length ⟨plan, bytes⟩ [] ⟨[], execute plan bytes⟩

theorem remaining {before after event} (step : Step before event after) :
    after.pending.length + 1 = before.pending.length

theorem wrong_order_loses_input :
    let bytes := WordMemory.encode (fun cell => if cell = 0 then 11 else 0)
    let plan : List Move := [⟨0, .constant 7⟩, ⟨1, .saved 0⟩]
    WordMemory.view (execute plan bytes) 1 = 7 ∧
    WordMemory.view (copy bytes plan bytes) 1 = 11
```

`formal/Core/InPlaceRecords.lean`:

```lean
theorem grow_safe (count base : Nat) (added : Bytes.Word) : Safe (grow count base added)

theorem compact_safe (count base : Nat) : Safe (compact count base)

theorem reverse_copy (source target : Bytes.Memory) (plan : List Move) (unique : (targets plan).Nodup) :
    copy source plan.reverse target = copy source plan target

theorem grow_snapshot (bytes : Bytes.Memory) (count base : Nat) (added : Bytes.Word) :
    execute (grow count base added) bytes = copy bytes (population count base base added) bytes

theorem compact_snapshot (bytes : Bytes.Memory) (count base : Nat) :
    execute (compact count base) bytes = copy bytes (returnPopulation count base base) bytes

theorem grow_word (bytes : Bytes.Memory) (count base : Nat) (added : Bytes.Word)
    (record field : Nat) (live : record < count) (inside : field < 3) :
    WordMemory.view (execute (grow count base added) bytes) (base + 3 * record + field) =
      if field = 0 then added.toNat else WordMemory.view bytes (base + 2 * record + (field - 1))

theorem compact_word (bytes : Bytes.Memory) (count base record field : Nat)
    (live : record < count) (inside : field < 2) :
    WordMemory.view (execute (compact count base) bytes) (base + 2 * record + field) =
      WordMemory.view bytes (base + 3 * record + field + 1)

theorem grow_frame (bytes : Bytes.Memory) (count base : Nat) (added : Bytes.Word) (point : Nat)
    (outside : point < WordMemory.address base ∨ WordMemory.address (base + 3 * count) ≤ point) :
    execute (grow count base added) bytes point = bytes point

theorem compact_frame (bytes : Bytes.Memory) (count base point : Nat)
    (outside : point < WordMemory.address base ∨ WordMemory.address (base + 2 * count) ≤ point) :
    execute (compact count base) bytes point = bytes point

theorem grow_length (count base : Nat) (added : Bytes.Word) : (grow count base added).length = 3 * count

theorem compact_length (count base : Nat) : (compact count base).length = 2 * count

theorem forward_order_loses_fields :
    let bytes := WordMemory.encode (fun cell => if cell = 0 then 11 else if cell = 1 then 22 else 0)
    WordMemory.view (execute (population 1 0 0 7) bytes) 1 = 7 ∧
    WordMemory.view (execute (population 1 0 0 7) bytes) 2 = 7 ∧
    WordMemory.view (execute (grow 1 0 7) bytes) 1 = 11 ∧
    WordMemory.view (execute (grow 1 0 7) bytes) 2 = 22

theorem grow_bounds (count base : Nat) (added : Bytes.Word) (move : Move)
    (member : move ∈ grow count base added) :
    base ≤ move.target ∧ move.target < base + 3 * count ∧
    ∀ cell, move.input = .saved cell → base ≤ cell ∧ cell < base + 2 * count

theorem compact_bounds (count base : Nat) (move : Move) (member : move ∈ compact count base) :
    base ≤ move.target ∧ move.target < base + 2 * count ∧
    ∀ cell, move.input = .saved cell → base ≤ cell ∧ cell < base + 3 * count
```

### Validation of this increment

Validated in `yunwei356/ebpfos-dev` on 2026-11-02 UTC:

- `/workspaces/.agent-state/full-test/venv/bin/python -m pytest -q tests/test_inplace_records.py`:
  **1 passed**. The 42-line test builds/runs the existing native population
  illustration, both destructive-order fixtures, and compaction outer/tail
  guards. It runs without KVM.
- `make formal`: **Build completed successfully**, using
  `/workspaces/elan/bin/lake build --wfail`.
- Initial `python3 -m pytest` could not start because the default interpreter
  has no pytest. The existing full-test virtual environment above resolved it;
  no package/environment change was made.

No KVM execution, general product migration acceptance or milestone completion
is claimed by this increment. Pure abstract-plan/cursor statements marked
`none` remain proof-only; no surrogate runtime executor was added to test them.

## F1: finite stopped copy plans and record populations

This section inventories every theorem in `Core/FiniteTransfer.lean` and
`Core/FiniteRecords.lean`, under `Replacement.FiniteTransfer`. The source is
an immutable stopped snapshot in a separate buffer. `copy` performs one
four-byte store per `Move`; the record specialization has two retained words
and one added default. Pointer graphs, native allocation and general C/LLVM/JIT
refinement are separate obligations.

The concrete pipeline is `ComponentVersion.build_population_migration`
(`runtime/link/component_version.py:288`), the `RT_EPOCH_ENTRY` source template
(`runtime/link/epoch_population.bpf.c:21`), `VersionMigration::run`
(`tools/componentizer/migrate/version_pass.cpp:208`) and the capture/commit
adapters in `runtime/link/epoch_capture.h` / `epoch_snapshot.h`.
This is a counterpart map, not an extracted implementation proof.
The exact native record illustration is `epoch_forward_population` and
`epoch_return_population` in `formal/Instances/Examples/finite_records.c`.

Source-map discrepancy: `Instances/EBPFOS/README.md` lines 294-295 names
`core_fields.cpp` / `side_fields.cpp` for these copies and the population
converter. Current `tools/componentizer/migrate/core_fields.cpp:29`, `main`,
relocates field accesses and explicitly reports "no side storage or epoch"
at line 109. Its presence does not implement the finite-copy executor. The
converter and population callback above are the actual relevant paths; the
existing source-map/design/proof files are left unchanged.

| theorem | statement (short) | Lean name and file | implementing code (file:line, function) | test that exercises it (test path, or "none") | gap |
|---|---|---|---|---|---|
| unwritten | A cell outside all plan destinations keeps its initial target word. | `Replacement.FiniteTransfer.unwritten`; `formal/Core/FiniteTransfer.lean:28` | `runtime/link/epoch_snapshot.h:42`, `rt_epoch_snapshot_copy_bytes`, and `:141`, `rt_epoch_snapshot_commit` (partial) | tests/test_finite_transfer.py::test_finite_records_and_disjoint_publication (untouched words); runtime/tests/test_epoch_capture.py::test_enumerate_before_capture | FT1: concrete memcpy/clear extents must be included in the plan; whole-record clearing is not an arbitrary unwritten-word frame. |
| written | With distinct destinations, each planned word equals its saved input or constant. | `Replacement.FiniteTransfer.written`; `formal/Core/FiniteTransfer.lean:39` | `tools/componentizer/migrate/version_pass.cpp:208`, `VersionMigration::run`; `runtime/link/epoch_snapshot.h:141`, `rt_epoch_snapshot_commit` | tools/componentizer/migrate/test_version_pass.py::main (standalone converter test); tests/test_finite_transfer.py::test_finite_records_and_disjoint_publication | FT1: arbitrary field widths, padding and preserved ranges have no exported four-byte-plan certificate. |
| byte_frame | Every byte whose four-byte cell is not a destination remains unchanged. | `Replacement.FiniteTransfer.byte_frame`; `formal/Core/FiniteTransfer.lean:53` | `runtime/link/epoch_snapshot.h:42`, `rt_epoch_snapshot_copy_bytes` (partial); `formal/Instances/Examples/finite_records.c:4`, `epoch_forward_population` (illustration) | tests/test_finite_transfer.py::test_finite_records_and_disjoint_publication (word guards); tools/componentizer/migrate/test_version_pass.py::main (standalone converter test) (outside-target bytes) | FT1: frame applies to enumerated writes, including zeroed padding/tail; finite guards do not cover all byte addresses. |
| append | Copying concatenated plans equals copying the first plan then the second with the same immutable source. | `Replacement.FiniteTransfer.append`; `formal/Core/FiniteTransfer.lean:65` | `runtime/link/epoch_snapshot.h:141`, `rt_epoch_snapshot_commit` (sequential record loop counterpart) | tests/test_finite_transfer.py::test_finite_records_and_disjoint_publication (two prepared one-record publications) | FT2: the test exercises sequential concrete writes; no product List Move concatenation or whole-loop refinement exists. |
| commute | Distinct, disjoint destination plans on immutable sources commute with identical final bytes. | `Replacement.FiniteTransfer.commute`; `formal/Core/FiniteTransfer.lean:73` | `runtime/link/epoch_snapshot.h:141`, `rt_epoch_snapshot_commit`; `runtime/link/epoch_capture.h:67`, `rt_epoch_snapshot_capture_all` supplies disjoint-capture checks | tests/test_finite_transfer.py::test_finite_records_and_disjoint_publication (both commit orders, unchanged source frames) | FT2: tested only for prepared one-word disjoint records; complete concrete read/write footprints and ownership still require a bridge. |
| terminates | A plan of N moves has a complete execution of exactly N modeled stores. | `Replacement.FiniteTransfer.terminates`; `formal/Core/FiniteTransfer.lean:107` | none for model Cursor/Steps; counterpart: `runtime/link/epoch_population.bpf.c:21`, `RT_EPOCH_ENTRY` conversion loop | none | FT3: conversion calls, memcpy and clearing need not have one native store per move; no native progress/count proof. |
| exact | Distinct targets, correct planned values and correct untouched target words imply equality of the entire expected byte heap. | `Replacement.FiniteTransfer.exact`; `formal/Core/FiniteTransfer.lean:115` | `tools/componentizer/migrate/version_pass.cpp:208`, `VersionMigration::run` (conversion/default counterpart); `runtime/link/epoch_snapshot.h:141`, `rt_epoch_snapshot_commit` | tools/componentizer/migrate/test_version_pass.py::main (standalone converter test) (finite output bytes); tests/test_finite_transfer.py::test_finite_records_and_disjoint_publication | FT1, FT4: no certificate establishes Valid and Ready for the full product heap; padding/tail writes must be represented. |
| migrated_word | With fitting defaults, each mathematical epoch word equals its retained logical value or declared default. | `Replacement.FiniteTransfer.migrated_word`; `formal/Core/FiniteTransfer.lean:134` | `tools/componentizer/migrate/version_pass.cpp:208`, `VersionMigration::run` (retained-field copies/default stores, lines 261-286) | tools/componentizer/migrate/test_version_pass.py::main (standalone converter test) | FT4: BTF offsets/defaults are concrete data, not a checked bridge to the complete Format address/decoded-state map. |
| epoch | A distinct valid finite plan, ready untouched storage, fitting defaults and global operation quiescence construct the joined byte epoch. | `Replacement.FiniteTransfer.epoch`; `formal/Core/FiniteTransfer.lean:151` | `kernel/kernel/ebpfos/function_entry_epoch.h:65`, `entry_epoch_update`, and `:79`, `entry_epoch_apply`; `runtime/link/epoch_population.bpf.c:21`, `RT_EPOCH_ENTRY` | runtime/tests/test_owned_epoch_kvm.py::test_owned_epoch_transactions (existing KVM fixture, not rerun here) | FT4: affected native stack checks are not the premise that every modeled thread is idle; full metadata, population and compiler correspondence remain open. |
| remaining | Each modeled copy step reduces the pending-plan length by exactly one. | `Replacement.FiniteTransfer.remaining`; `formal/Core/FiniteTransfer.lean:164` | none for model Cursor; counterpart: `runtime/link/epoch_population.bpf.c:21`, `RT_EPOCH_ENTRY` loop index | none | FT3: no verified relation equates native loop state with the four-byte-plan cursor. |
| completion_invariant | Taking one modeled step preserves the result of completing the remaining copy. | `Replacement.FiniteTransfer.completion_invariant`; `formal/Core/FiniteTransfer.lean:167` | none for model Step; counterpart: `runtime/link/epoch_snapshot.h:141`, `rt_epoch_snapshot_commit` | none | FT3: no implementation exposes this cursor relation; testing a surrogate interpreter would not test production code. |
| population_targets | Growth targets are exactly the contiguous range [targetBase,targetBase+3*count). | `Replacement.FiniteTransfer.population_targets`; `formal/Core/FiniteRecords.lean:12` | `runtime/link/epoch_population.bpf.c:21`, `RT_EPOCH_ENTRY` uses contiguous converted workspace records; `formal/Instances/Examples/finite_records.c:4`, `epoch_forward_population` | tests/test_finite_transfer.py::test_finite_records_and_disjoint_publication (finite record fields/guards) | FT5: native published object addresses can be scattered; the workspace range and live target population need separate correspondence. |
| population_unique | Growth has no duplicate destination cells. | `Replacement.FiniteTransfer.population_unique`; `formal/Core/FiniteRecords.lean:17` | `runtime/link/epoch_capture.h:37`, `rt_epoch_snapshot_enumerate_add` checks live allocation disjointness; `formal/Instances/Examples/finite_records.c:4`, `epoch_forward_population` | runtime/tests/test_epoch_capture.py::test_enumerate_before_capture (capture overlap controls); tests/test_finite_transfer.py::test_finite_records_and_disjoint_publication | FT5: address disjointness does not prove arbitrary generated field-plan completeness or native ownership/lifetime. |
| population_length | The forward population plan has exactly 3*count moves. | `Replacement.FiniteTransfer.population_length`; `formal/Core/FiniteRecords.lean:22` | none for exact model count; counterpart: `runtime/link/epoch_population.bpf.c:21`, `RT_EPOCH_ENTRY` iterates count records | none | FT3: record iteration count is not the exact number of emitted/native four-byte stores. |
| population_word | Every live grown record has the added word and both saved retained words at the specified offsets. | `Replacement.FiniteTransfer.population_word`; `formal/Core/FiniteRecords.lean:25` | `tools/componentizer/migrate/version_pass.cpp:208`, `VersionMigration::run`; `runtime/link/epoch_population.bpf.c:21`, `RT_EPOCH_ENTRY`; exact native illustration: `formal/Instances/Examples/finite_records.c:4`, `epoch_forward_population` | tests/test_finite_transfer.py::test_finite_records_and_disjoint_publication (existing example lines 24-32); tools/componentizer/migrate/test_version_pass.py::main (standalone converter test) | FT1, FT5: exact two-to-three-word schema is illustrated; arbitrary product schema/loop extraction and JIT are not proved. |
| population_frame | Forward copying preserves every byte outside the three-word-per-record target arena. | `Replacement.FiniteTransfer.population_frame`; `formal/Core/FiniteRecords.lean:46` | `runtime/link/epoch_snapshot.h:141`, `rt_epoch_snapshot_commit` (per-owned-extent counterpart); `formal/Instances/Examples/finite_records.c:4`, `epoch_forward_population` | tests/test_finite_transfer.py::test_finite_records_and_disjoint_publication (existing example lines 25-27; source and target guards) | FT5: product frames include owned storage tail clears and possibly scattered objects, not necessarily a single contiguous 3*count arena. |
| return_targets | Return targets are exactly [targetBase,targetBase+2*count). | `Replacement.FiniteTransfer.return_targets`; `formal/Core/FiniteRecords.lean:62` | `runtime/link/component_version.py:288`, `ComponentVersion.build_population_migration` sets reverse strides/symbol; `formal/Instances/Examples/finite_records.c:6`, `epoch_return_population` | tests/test_finite_transfer.py::test_finite_records_and_disjoint_publication (returned records/guards) | FT5: stride selection alone does not construct the logical contiguous destination range for every live native object. |
| return_unique | Return has no duplicate destination cells. | `Replacement.FiniteTransfer.return_unique`; `formal/Core/FiniteRecords.lean:67` | `runtime/link/epoch_capture.h:37`, `rt_epoch_snapshot_enumerate_add`; `formal/Instances/Examples/finite_records.c:6`, `epoch_return_population` | runtime/tests/test_epoch_capture.py::test_enumerate_before_capture; tests/test_finite_transfer.py::test_finite_records_and_disjoint_publication | FT5: disjoint supplied targets are checked; complete reverse population/field-plan and lifetime certificates remain open. |
| return_length | The return population plan has exactly 2*count moves. | `Replacement.FiniteTransfer.return_length`; `formal/Core/FiniteRecords.lean:72` | none for exact model count; counterpart: `runtime/link/epoch_population.bpf.c:21`, `RT_EPOCH_ENTRY`, with reverse conversion | none | FT3: reverse conversion may also zero padding and managed tail; native stores are not counted by this theorem. |
| return_word | Every returned field equals the current saved new-layout field at sourceBase+3*record+field+1. | `Replacement.FiniteTransfer.return_word`; `formal/Core/FiniteRecords.lean:75` | `tools/componentizer/migrate/version_pass.cpp:208`, `VersionMigration::run` reverse generation; `formal/Instances/Examples/finite_records.c:6`, `epoch_return_population` | tests/test_finite_transfer.py::test_finite_records_and_disjoint_publication (existing example lines 35-51); tools/componentizer/migrate/test_version_pass.py::main (standalone converter test) | FT6: accepted return must recapture current data; `rt_epoch_snapshot_restore` uses a transaction backup and is not an implementation of this return theorem. |
| return_frame | Return copying preserves every byte outside the two-word-per-record target arena. | `Replacement.FiniteTransfer.return_frame`; `formal/Core/FiniteRecords.lean:90` | `formal/Instances/Examples/finite_records.c:6`, `epoch_return_population` (illustration); different product extent: `runtime/link/epoch_snapshot.h:57`, `rt_epoch_snapshot_write` | tests/test_finite_transfer.py::test_finite_records_and_disjoint_publication (existing example lines 42-43) | FT5, FT6: product shrink also clears managed storage tail; it cannot inherit this tighter frame without an explicit clear plan. |

### Gaps for finite copying

- **FT1: complete effect extraction.** No exported theorem relates arbitrary
  generated converter instructions, padding initialization, preserved byte
  ranges and tail clearing to the finite four-byte plan. In particular,
  `VersionMigration::run` clears the complete target record before field
  copies/defaults; a plan that lists only named fields cannot claim all other
  bytes remain untouched. The standalone converter test checks finite real
  outputs, not that missing refinement certificate.
- **FT2: composition.** The new short host test exercises the actual commit
  helper in both orders for two prepared disjoint one-word records and checks
  source-frame immutability. Arbitrary plan concatenation/commutation still
  needs sound native footprints, separation and a loop/compiler bridge.
- **FT3: modeled work.** Exact word-store counts, cursor decrease and remaining
  completion are statements about `FiniteTransfer.Step`. No native cursor
  relation or store-count/termination proof is supplied by a record-count loop.
  Adding a replacement interpreter or synthetic counter would not test the
  existing implementation, so these rows remain `none` with a documented gap.
- **FT4: whole epoch.** `Valid`, `Ready`, fitting defaults and global modeled
  quiescence are actual hypotheses. `Ready` concerns every uncovered target
  word; copying does not initialize an infinite exterior. Native boundary/stack
  checks must be connected to modeled operation footprints, and current
  metadata, whole live populations and compiled formats must be related.
  The existing KVM epoch fixture is named as a focused concrete counterpart;
  it was not run in this documentation/host-test increment and is not promoted
  to a general implementation certificate.
- **FT5: record/arena correspondence.** The theorem uses aligned contiguous
  four-byte fields and Nat offsets. Concrete allocation/lifetime, machine
  address fit and completeness of possibly scattered native populations
  remain explicit. The callback fails above its supplied temporary capacity;
  its record bound is not proof that all owned objects were discovered.
  Native guard examples do not prove all read/write bounds or allocator safety.
- **FT6: current-data return.** Reverse generated migration reads a current
  captured source. Failed-transaction backup restoration instead uses saved
  bytes (`runtime/link/epoch_snapshot.h:150`, `rt_epoch_snapshot_restore`).
  These operations cannot be interchanged. Product commit clears managed tail
  bytes, whereas the finite return plan writes only its two retained words;
  its tighter frame is established by the illustration, not that tail-clearing
  helper. A full product plan must include every clear.

### Exact finite-copy declarations

Signatures below retain every premise and omit only the proof bodies. Their
namespace is `Replacement.FiniteTransfer`.

`formal/Core/FiniteTransfer.lean`:

```lean
theorem unwritten (source target : Bytes.Memory) (plan : List Move) (cell : Nat)
    (outside : cell ∉ targets plan) :
    WordMemory.view (copy source plan target) cell = WordMemory.view target cell

theorem written (source target : Bytes.Memory) (plan : List Move)
    (unique : (targets plan).Nodup) (move : Move) (member : move ∈ plan) :
    WordMemory.view (copy source plan target) move.target = (move.input.value source).toNat

theorem byte_frame (source target : Bytes.Memory) (plan : List Move) (point : Nat)
    (outside : point / 4 ∉ targets plan) : copy source plan target point = target point

theorem append (source target : Bytes.Memory) (first second : List Move) :
    copy source (first ++ second) target = copy source second (copy source first target)

theorem commute (sourceA sourceB target : Bytes.Memory) (first second : List Move)
    (uniqueA : (targets first).Nodup) (uniqueB : (targets second).Nodup)
    (separate : ∀ cell ∈ targets first, cell ∉ targets second) :
    copy sourceB second (copy sourceA first target) = copy sourceA first (copy sourceB second target)

theorem terminates (source target : Bytes.Memory) (plan : List Move) :
    Evolution.Steps (Step source) plan.length ⟨plan, target⟩ [] ⟨[], copy source plan target⟩

theorem exact (source target expected : Bytes.Memory) (plan : List Move)
    (unique : (targets plan).Nodup)
    (values : ∀ move ∈ plan, (move.input.value source).toNat = WordMemory.view expected move.target)
    (ready : ∀ cell, cell ∉ targets plan → WordMemory.view target cell = WordMemory.view expected cell) :
    copy source plan target = expected

theorem migrated_word (s : EvolvingBytes.World) (format : EvolutionMemory.Format)
    (defaults : EvolvingBytes.DefaultsFit format) (cell : Nat) :
    WordMemory.view (EvolvingBytes.migrate s format).bytes cell = required s format cell

theorem epoch {body certificate invariants layout held} (s : EvolvingBytes.World)
    (format : EvolutionMemory.Format) (defaults : EvolvingBytes.DefaultsFit format)
    (target : Bytes.Memory) (plan : List Move) (unique : (targets plan).Nodup)
    (values : Valid s format plan) (ready : Ready s format target plan)
    (quiet : ∀ thread, s.metadata.threads thread = none) :
    @EvolvingBytes.Step body certificate invariants layout held s none
      ⟨format, s.metadata, copy s.bytes plan target⟩

theorem remaining {source before after event} (step : Step source before event after) :
    after.pending.length + 1 = before.pending.length

theorem completion_invariant {source before after event} (step : Step source before event after) :
    copy source before.pending before.bytes = copy source after.pending after.bytes
```

`formal/Core/FiniteRecords.lean`:

```lean
theorem population_targets (count sourceBase targetBase : Nat) (added : Bytes.Word) :
    targets (population count sourceBase targetBase added) = List.range' targetBase (3 * count)

theorem population_unique (count sourceBase targetBase : Nat) (added : Bytes.Word) :
    (targets (population count sourceBase targetBase added)).Nodup

theorem population_length (count sourceBase targetBase : Nat) (added : Bytes.Word) :
    (population count sourceBase targetBase added).length = 3 * count

theorem population_word (source target : Bytes.Memory) (count sourceBase targetBase : Nat)
    (added : Bytes.Word) (record field : Nat) (live : record < count) (inside : field < 3) :
    WordMemory.view (copy source (population count sourceBase targetBase added) target)
      (targetBase + 3 * record + field) =
      if field = 0 then added.toNat else WordMemory.view source (sourceBase + 2 * record + (field - 1))

theorem population_frame (source target : Bytes.Memory) (count sourceBase targetBase : Nat)
    (added : Bytes.Word) (point : Nat)
    (outside : point < WordMemory.address targetBase ∨ WordMemory.address (targetBase + 3 * count) ≤ point) :
    copy source (population count sourceBase targetBase added) target point = target point

theorem return_targets (count sourceBase targetBase : Nat) :
    targets (returnPopulation count sourceBase targetBase) = List.range' targetBase (2 * count)

theorem return_unique (count sourceBase targetBase : Nat) :
    (targets (returnPopulation count sourceBase targetBase)).Nodup

theorem return_length (count sourceBase targetBase : Nat) :
    (returnPopulation count sourceBase targetBase).length = 2 * count

theorem return_word (source target : Bytes.Memory) (count sourceBase targetBase : Nat)
    (record field : Nat) (live : record < count) (inside : field < 2) :
    WordMemory.view (copy source (returnPopulation count sourceBase targetBase) target)
      (targetBase + 2 * record + field) = WordMemory.view source (sourceBase + 3 * record + field + 1)

theorem return_frame (source target : Bytes.Memory) (count sourceBase targetBase point : Nat)
    (outside : point < WordMemory.address targetBase ∨ WordMemory.address (targetBase + 2 * count) ≤ point) :
    copy source (returnPopulation count sourceBase targetBase) target point = target point
```

### Validation of the finite-copy increment

Validated in `yunwei356/ebpfos-dev` on 2026-11-02 UTC:

- `/workspaces/.agent-state/full-test/venv/bin/python -m pytest -q tests/test_finite_transfer.py runtime/tests/test_epoch_capture.py`:
  **3 passed**. The new 47-line test runs the existing native finite-record
  illustration and the actual snapshot commit helper in both disjoint orders;
  existing capture/overlap controls pass as well. All run without KVM.
- `make formal`: **Build completed successfully**, via
  `/workspaces/elan/bin/lake build --wfail`.

Existing standalone converter and KVM test paths in the table identify their
scope; they were not rerun here. No new KVM result or M7 closure is claimed.
