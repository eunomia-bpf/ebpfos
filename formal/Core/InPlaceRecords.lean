import Core.InPlaceTransfer

namespace Replacement.InPlace
open FiniteTransfer

/-- Growth copies high addresses first: private retained word, public word,
then added constant. This is the reverse of the snapshot plan. -/
def grow (count base : Nat) (added : Bytes.Word) : List Move := (population count base base added).reverse
/-- Compaction reads low records first, before their source words are reused. -/
def compact (count base : Nat) : List Move := returnPopulation count base base

theorem grow_safe (count base : Nat) (added : Bytes.Word) : Safe (grow count base added) := by
  rw [Safe, grow, List.pairwise_reverse, population, List.pairwise_map]
  apply List.pairwise_lt_range.imp
  intro earlier later ordered
  by_cases constant : earlier % 3 = 0
  · simp [constant, Avoid]
  · simp only [if_neg constant, Avoid]
    omega

theorem compact_safe (count base : Nat) : Safe (compact count base) := by
  rw [Safe, compact, returnPopulation, List.pairwise_map]
  apply List.pairwise_lt_range.imp
  intro earlier later ordered
  change base + 3 * (later / 2) + later % 2 + 1 ≠ base + earlier
  omega

/-- Reordering distinct destinations preserves snapshot copy semantics. -/
theorem reverse_copy (source target : Bytes.Memory) (plan : List Move) (unique : (targets plan).Nodup) :
    copy source plan.reverse target = copy source plan target := by
  apply FiniteTransfer.exact
  · simp only [targets, List.map_reverse]
    change ((targets plan).reverse).Nodup
    rw [List.Nodup, List.pairwise_reverse]
    exact List.Pairwise.imp (fun h => Ne.symm h) unique
  · intro move included
    exact (written source target plan unique move (List.mem_reverse.mp included)).symm
  · intro cell outside
    have absent : cell ∉ targets plan := by simpa [targets, List.map_reverse] using outside
    exact (unwritten source target plan cell absent).symm

theorem grow_snapshot (bytes : Bytes.Memory) (count base : Nat) (added : Bytes.Word) :
    execute (grow count base added) bytes = copy bytes (population count base base added) bytes := by
  rw [snapshot bytes _ (grow_safe count base added)]
  exact reverse_copy bytes bytes _ (population_unique count base base added)

theorem compact_snapshot (bytes : Bytes.Memory) (count base : Nat) :
    execute (compact count base) bytes = copy bytes (returnPopulation count base base) bytes :=
  snapshot bytes _ (compact_safe count base)

theorem grow_word (bytes : Bytes.Memory) (count base : Nat) (added : Bytes.Word)
    (record field : Nat) (live : record < count) (inside : field < 3) :
    WordMemory.view (execute (grow count base added) bytes) (base + 3 * record + field) =
      if field = 0 then added.toNat else WordMemory.view bytes (base + 2 * record + (field - 1)) := by
  rw [grow_snapshot]
  exact population_word bytes bytes count base base added record field live inside

theorem compact_word (bytes : Bytes.Memory) (count base record field : Nat)
    (live : record < count) (inside : field < 2) :
    WordMemory.view (execute (compact count base) bytes) (base + 2 * record + field) =
      WordMemory.view bytes (base + 3 * record + field + 1) := by
  rw [compact_snapshot]
  exact return_word bytes bytes count base base record field live inside

theorem grow_frame (bytes : Bytes.Memory) (count base : Nat) (added : Bytes.Word) (point : Nat)
    (outside : point < WordMemory.address base ∨ WordMemory.address (base + 3 * count) ≤ point) :
    execute (grow count base added) bytes point = bytes point := by
  rw [grow_snapshot]
  exact population_frame bytes bytes count base base added point outside

theorem compact_frame (bytes : Bytes.Memory) (count base point : Nat)
    (outside : point < WordMemory.address base ∨ WordMemory.address (base + 2 * count) ≤ point) :
    execute (compact count base) bytes point = bytes point := by
  rw [compact_snapshot]
  exact return_frame bytes bytes count base base point outside

theorem grow_length (count base : Nat) (added : Bytes.Word) : (grow count base added).length = 3 * count := by
  simp [grow, population]

theorem compact_length (count base : Nat) : (compact count base).length = 2 * count := by
  simp [compact, returnPopulation]

/-- The ordinary forward snapshot order is unsafe when the same bytes are
also the source: even one record loses both original retained words. -/
theorem forward_order_loses_fields :
    let bytes := WordMemory.encode (fun cell => if cell = 0 then 11 else if cell = 1 then 22 else 0)
    WordMemory.view (execute (population 1 0 0 7) bytes) 1 = 7 ∧
    WordMemory.view (execute (population 1 0 0 7) bytes) 2 = 7 ∧
    WordMemory.view (execute (grow 1 0 7) bytes) 1 = 11 ∧
    WordMemory.view (execute (grow 1 0 7) bytes) 2 = 22 := by decide

/-- Actual input/output cells stay inside the caller's declared finite arena.
Allocation, machine-address fit and lifetime are separate original contracts. -/
theorem grow_bounds (count base : Nat) (added : Bytes.Word) (move : Move)
    (member : move ∈ grow count base added) :
    base ≤ move.target ∧ move.target < base + 3 * count ∧
    ∀ cell, move.input = .saved cell → base ≤ cell ∧ cell < base + 2 * count := by
  obtain ⟨slot, included, same⟩ := List.mem_map.mp (List.mem_reverse.mp member)
  subst move
  have small := List.mem_range.mp included
  refine ⟨by simp, by simpa using Nat.add_lt_add_left small base, ?_⟩
  intro cell input
  by_cases constant : slot % 3 = 0
  · simp [constant] at input
  · simp only [if_neg constant, Input.saved.injEq] at input
    subst cell
    omega

theorem compact_bounds (count base : Nat) (move : Move) (member : move ∈ compact count base) :
    base ≤ move.target ∧ move.target < base + 2 * count ∧
    ∀ cell, move.input = .saved cell → base ≤ cell ∧ cell < base + 3 * count := by
  obtain ⟨slot, included, same⟩ := List.mem_map.mp member
  subst move
  have small := List.mem_range.mp included
  refine ⟨by simp, by simpa using Nat.add_lt_add_left small base, ?_⟩
  intro cell input
  simp only [Input.saved.injEq] at input
  subst cell
  omega

end Replacement.InPlace
