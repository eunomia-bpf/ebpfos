# Formal theorem-to-implementation mapping (M7)

First increment: F1, one-buffer transfer and finite record ordering. This is a
partial mapping, not closure of M7. The theorem inventory below is complete
for `Core/InPlaceTransfer.lean` and `Core/InPlaceRecords.lean`; later sections
still need declaration-by-declaration mapping. No proof or design is changed.

## Inventory and evidence boundary

The F labels are work families in `docs/implementation.md`, not Lean namespaces:

- F1: local obligations/composition, byte running systems, finite copying and
  one-buffer ordering; this increment covers only the last part.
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
The exact Lean signatures follow the table. All names are under
`Replacement.InPlace`. A test exercises a finite implementation illustration;
it does not discharge the universal theorem or a compiler/JIT premise.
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
  The separate `InPlaceReturn` cleared-return theorems need the next section.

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
