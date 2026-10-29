import Core.InPlaceRecords
import Core.FiniteReturn

namespace Replacement.InPlace
open FiniteTransfer

def prepared (s : EvolvingBytes.World) (format : EvolutionMemory.Format) (plan : List Move) : EvolvingBytes.World :=
  ⟨format, s.metadata, execute plan s.bytes⟩

theorem prepared_eq (s : EvolvingBytes.World) (format : EvolutionMemory.Format)
    (defaults : EvolvingBytes.DefaultsFit format) (plan : List Move) (safe : Safe plan)
    (unique : (targets plan).Nodup) (values : Valid s format plan) (ready : Ready s format s.bytes plan) :
    prepared s format plan = EvolvingBytes.migrate s format := by
  unfold prepared
  rw [snapshot s.bytes plan safe]
  exact FiniteTransfer.prepared_eq s format defaults s.bytes plan unique values ready

theorem epoch {body certificate invariants layout held} (s : EvolvingBytes.World)
    (format : EvolutionMemory.Format) (defaults : EvolvingBytes.DefaultsFit format)
    (plan : List Move) (safe : Safe plan) (unique : (targets plan).Nodup)
    (values : Valid s format plan) (ready : Ready s format s.bytes plan)
    (quiet : ∀ thread, s.metadata.threads thread = none) :
    @EvolvingBytes.Step body certificate invariants layout held s none (prepared s format plan) := by
  rw [prepared_eq s format defaults plan safe unique values ready]
  exact .epoch s format defaults quiet

theorem future {body certificate invariants layout held s after trace}
    (widths : WordRunning.Widths body)
    (wf : @EvolutionTrust.WellFormed body certificate invariants layout (EvolvingBytes.project s))
    (run : Execution (EvolutionTrust.Step certificate invariants layout held) (EvolvingBytes.project s) trace after)
    (format : EvolutionMemory.Format) (defaults : EvolvingBytes.DefaultsFit format)
    (plan : List Move) (safe : Safe plan) (unique : (targets plan).Nodup)
    (values : Valid s format plan) (ready : Ready s format s.bytes plan) :
    ∃ u, Execution (EvolvingBytes.Step certificate invariants layout held) (prepared s format plan) trace u ∧
      EvolvingBytes.project u = after ∧ u.format = format := by
  rw [prepared_eq s format defaults plan safe unique values ready]
  exact EvolvingBytes.migration_future widths wf run format defaults

theorem available_epoch {body certificate invariants layout held required} (s : EvolvingBytes.World)
    (format : EvolutionMemory.Format) (defaults : EvolvingBytes.DefaultsFit format)
    (plan : List Move) (safe : Safe plan) (unique : (targets plan).Nodup)
    (values : Valid s format plan) (ready : Ready s format s.bytes plan)
    (quiet : ∀ thread, s.metadata.threads thread = none)
    (runnable : Runnable required s.metadata.resident s.metadata.bindings) :
    @EvolvingBytes.AvailableStep body certificate invariants layout held required s none (prepared s format plan) :=
  ⟨epoch s format defaults plan safe unique values ready quiet, runnable, runnable, rfl, rfl⟩

theorem available_future {body certificate invariants layout held required s after trace n}
    (widths : WordRunning.Widths body)
    (wf : @EvolutionTrust.WellFormed body certificate invariants layout (EvolvingBytes.project s))
    (run : Evolution.Steps (EvolutionTrust.AvailableStep certificate invariants layout held required)
      n (EvolvingBytes.project s) trace after)
    (format : EvolutionMemory.Format) (defaults : EvolvingBytes.DefaultsFit format)
    (plan : List Move) (safe : Safe plan) (unique : (targets plan).Nodup)
    (values : Valid s format plan) (ready : Ready s format s.bytes plan) :
    ∃ u, Evolution.Steps (EvolvingBytes.AvailableStep certificate invariants layout held required)
      n (prepared s format plan) trace u ∧ EvolvingBytes.project u = after ∧ u.format = format := by
  rw [prepared_eq s format defaults plan safe unique values ready]
  exact EvolvingBytes.realize_available widths wf run (EvolvingBytes.migrate s format)
    (EvolvingBytes.migration_preserves_state s format defaults)

theorem execute_append (bytes : Bytes.Memory) (first second : List Move) :
    execute (first ++ second) bytes = execute second (execute first bytes) := by
  induction first generalizing bytes with
  | nil => rfl
  | cons move rest ih => exact ih _

/-- A finite clear/fill is explicit stopped work, never an implicit reset. -/
def fill (start count : Nat) (value : Bytes.Word) : List Move :=
  (List.range count).map fun slot => ⟨start + slot, .constant value⟩

theorem fill_targets (start count : Nat) (value : Bytes.Word) : targets (fill start count value) = List.range' start count := by
  simp only [fill, targets, List.map_map, List.range'_eq_map_range]
  rfl

theorem fill_safe (start count : Nat) (value : Bytes.Word) : Safe (fill start count value) := by
  rw [Safe, fill, List.pairwise_map]
  exact List.Pairwise.imp (fun _ => trivial) List.pairwise_lt_range

theorem fill_word (bytes : Bytes.Memory) (start count : Nat) (value : Bytes.Word) (cell : Nat)
    (inside : start ≤ cell ∧ cell < start + count) :
    WordMemory.view (execute (fill start count value) bytes) cell = value.toNat := by
  rw [snapshot bytes _ (fill_safe start count value)]
  have unique : (targets (fill start count value)).Nodup := by rw [fill_targets]; exact List.nodup_range'
  have member : (⟨cell, .constant value⟩ : Move) ∈ fill start count value := by
    apply List.mem_map.mpr
    exact ⟨cell - start, List.mem_range.mpr (by omega), by congr 1; omega⟩
  exact written bytes bytes _ unique _ member

theorem fill_unwritten (bytes : Bytes.Memory) (start count : Nat) (value : Bytes.Word) (cell : Nat)
    (outside : ¬ (start ≤ cell ∧ cell < start + count)) :
    WordMemory.view (execute (fill start count value) bytes) cell = WordMemory.view bytes cell := by
  rw [snapshot bytes _ (fill_safe start count value)]
  apply unwritten
  rwa [fill_targets, List.mem_range'_1]

/-- Retained fields first, then exactly the retired capacity, initialized to
zero when the old representation requires that stronger postcondition. -/
def returnAndClear (count base : Nat) : List Move := compact count base ++ fill (base + 2 * count) count 0

theorem return_safe (count base : Nat) : Safe (returnAndClear count base) := by
  rw [Safe, returnAndClear, List.pairwise_append]
  refine ⟨compact_safe count base, fill_safe _ _ _, ?_⟩
  intro first included later member
  obtain ⟨slot, small, same⟩ := List.mem_map.mp member
  subst later
  trivial

theorem return_length (count base : Nat) : (returnAndClear count base).length = 3 * count := by
  simp only [returnAndClear, List.length_append, compact_length, fill, List.length_map, List.length_range]
  omega

theorem return_retained (bytes : Bytes.Memory) (count base record field : Nat)
    (live : record < count) (inside : field < 2) :
    WordMemory.view (execute (returnAndClear count base) bytes) (base + 2 * record + field) =
      WordMemory.view bytes (base + 3 * record + field + 1) := by
  rw [returnAndClear, execute_append, fill_unwritten _ _ _ _ _ (by omega)]
  exact compact_word bytes count base record field live inside

theorem retired_zero (bytes : Bytes.Memory) (count base cell : Nat)
    (inside : base + 2 * count ≤ cell ∧ cell < base + 3 * count) :
    WordMemory.view (execute (returnAndClear count base) bytes) cell = 0 := by
  rw [returnAndClear, execute_append]
  exact fill_word _ _ _ _ cell (by omega)

theorem return_untouched (bytes : Bytes.Memory) (count base cell : Nat)
    (outside : cell < base ∨ base + 3 * count ≤ cell) :
    WordMemory.view (execute (returnAndClear count base) bytes) cell = WordMemory.view bytes cell := by
  rw [returnAndClear, execute_append, fill_unwritten _ _ _ _ _ (by omega), compact_snapshot]
  apply unwritten
  rw [return_targets, List.mem_range'_1]
  omega

theorem return_frame (bytes : Bytes.Memory) (count base point : Nat)
    (outside : point < WordMemory.address base ∨ WordMemory.address (base + 3 * count) ≤ point) :
    execute (returnAndClear count base) bytes point = bytes point := by
  have cells : point / 4 < base ∨ base + 3 * count ≤ point / 4 := by
    unfold WordMemory.address at outside
    omega
  calc
    execute (returnAndClear count base) bytes point =
        WordMemory.encode (WordMemory.view (execute (returnAndClear count base) bytes)) point :=
      congrArg (fun heap => heap point) (WordMemory.encode_view _).symm
    _ = WordMemory.encode (WordMemory.view bytes) point := by
      unfold WordMemory.encode
      rw [return_untouched bytes count base (point / 4) cells]
    _ = bytes point := congrArg (fun heap => heap point) (WordMemory.encode_view _)

/-- Exact byte return needs the original unused tail to be zero. Without
this premise only retained fields and the outside frame are restored. -/
theorem round_trip (bytes : Bytes.Memory) (count base : Nat) (added : Bytes.Word)
    (emptyTail : ∀ cell, base + 2 * count ≤ cell → cell < base + 3 * count → WordMemory.view bytes cell = 0) :
    execute (returnAndClear count base) (execute (grow count base added) bytes) = bytes := by
  have words : WordMemory.view (execute (returnAndClear count base) (execute (grow count base added) bytes)) = WordMemory.view bytes := by
    funext (cell : Nat)
    by_cases live : base ≤ cell ∧ cell < base + 2 * count
    · let index := cell - base
      have recordLive : index / 2 < count := by dsimp [index]; omega
      have fieldInside : index % 2 < 2 := Nat.mod_lt index (by omega)
      have location : base + 2 * (index / 2) + index % 2 = cell := by dsimp [index]; omega
      conv => lhs; arg 2; rw [← location]
      rw [return_retained _ count base (index / 2) (index % 2) recordLive fieldInside]
      have newLocation : base + 3 * (index / 2) + index % 2 + 1 = base + 3 * (index / 2) + (index % 2 + 1) := by omega
      rw [newLocation, grow_word _ count base added (index / 2) (index % 2 + 1) recordLive (by omega)]
      have nonzero : index % 2 + 1 ≠ 0 := Nat.succ_ne_zero _
      simpa only [nonzero, ↓reduceIte, Nat.add_sub_cancel] using congrArg (WordMemory.view bytes) location
    · by_cases tail : base + 2 * count ≤ cell ∧ cell < base + 3 * count
      · rw [retired_zero _ count base cell tail, emptyTail cell tail.1 tail.2]
      · have outside : cell < base ∨ base + 3 * count ≤ cell := by omega
        rw [return_untouched _ count base cell outside, grow_snapshot]
        apply unwritten
        rw [population_targets, List.mem_range'_1]
        omega
  rw [← WordMemory.encode_view (execute (returnAndClear count base) (execute (grow count base added) bytes)), words, WordMemory.encode_view]

/-- In place, the ambient frame is also part of the current input heap.
Agreement there, and on retained fields, suffices for equal complete returns. -/
theorem return_ignores_added (one two : Bytes.Memory) (count base : Nat)
    (retained : ∀ record, record < count → ∀ field, field < 2 →
      WordMemory.view one (base + 3 * record + field + 1) = WordMemory.view two (base + 3 * record + field + 1))
    (ambient : ∀ cell, cell < base ∨ base + 3 * count ≤ cell → WordMemory.view one cell = WordMemory.view two cell) :
    execute (returnAndClear count base) one = execute (returnAndClear count base) two := by
  have words : WordMemory.view (execute (returnAndClear count base) one) =
      WordMemory.view (execute (returnAndClear count base) two) := by
    funext (cell : Nat)
    by_cases live : base ≤ cell ∧ cell < base + 2 * count
    · let index := cell - base
      have recordLive : index / 2 < count := by dsimp [index]; omega
      have fieldInside : index % 2 < 2 := Nat.mod_lt index (by omega)
      have location : base + 2 * (index / 2) + index % 2 = cell := by dsimp [index]; omega
      rw [← location, return_retained _ count base (index / 2) (index % 2) recordLive fieldInside,
        return_retained _ count base (index / 2) (index % 2) recordLive fieldInside]
      exact retained _ recordLive _ fieldInside
    · by_cases tail : base + 2 * count ≤ cell ∧ cell < base + 3 * count
      · rw [retired_zero _ count base cell tail, retired_zero _ count base cell tail]
      · have outside : cell < base ∨ base + 3 * count ≤ cell := by omega
        rw [return_untouched _ count base cell outside, return_untouched _ count base cell outside]
        exact ambient cell outside
  rw [← WordMemory.encode_view (execute (returnAndClear count base) one), words, WordMemory.encode_view]

theorem clearing_changes_nonzero_spare :
    let bytes := WordMemory.encode (fun cell => if cell = 2 then 99 else 0)
    WordMemory.view (execute (returnAndClear 1 0) (execute (grow 1 0 7) bytes)) 2 = 0 ∧
    WordMemory.view bytes 2 = 99 := by decide

end Replacement.InPlace
