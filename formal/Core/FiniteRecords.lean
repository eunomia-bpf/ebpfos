import Core.FiniteTransfer

namespace Replacement.FiniteTransfer

/-- A finite population with two retained words per record and one added
word. All offsets are static; the list describes the stopped copy loop. -/
def population (count sourceBase targetBase : Nat) (added : Bytes.Word) : List Move :=
  (List.range (3 * count)).map fun slot =>
    ⟨targetBase + slot, if slot % 3 = 0 then .constant added
      else .saved (sourceBase + 2 * (slot / 3) + (slot % 3 - 1))⟩

theorem population_targets (count sourceBase targetBase : Nat) (added : Bytes.Word) :
    targets (population count sourceBase targetBase added) = List.range' targetBase (3 * count) := by
  simp only [targets, population, List.map_map, List.range'_eq_map_range]
  rfl

theorem population_unique (count sourceBase targetBase : Nat) (added : Bytes.Word) :
    (targets (population count sourceBase targetBase added)).Nodup := by
  rw [population_targets]
  exact List.nodup_range'

theorem population_length (count sourceBase targetBase : Nat) (added : Bytes.Word) :
    (population count sourceBase targetBase added).length = 3 * count := by simp [population]

theorem population_word (source target : Bytes.Memory) (count sourceBase targetBase : Nat)
    (added : Bytes.Word) (record field : Nat) (live : record < count) (inside : field < 3) :
    WordMemory.view (copy source (population count sourceBase targetBase added) target)
      (targetBase + 3 * record + field) =
      if field = 0 then added.toNat else WordMemory.view source (sourceBase + 2 * record + (field - 1)) := by
  have small : 3 * record + field < 3 * count := by omega
  have quotient : (3 * record + field) / 3 = record := by omega
  have remainder : (3 * record + field) % 3 = field := by omega
  let move : Move := ⟨targetBase + (3 * record + field),
    if field = 0 then .constant added else .saved (sourceBase + 2 * record + (field - 1))⟩
  have member : move ∈ population count sourceBase targetBase added := by
    apply List.mem_map.mpr
    exact ⟨3 * record + field, List.mem_range.mpr small, by simp only [quotient, remainder]; rfl⟩
  have result := written source target _ (population_unique count sourceBase targetBase added) move member
  have same : targetBase + (3 * record + field) = targetBase + 3 * record + field := by omega
  by_cases zero : field = 0
  · simpa [move, zero, Input.value, same] using result
  · simpa [move, zero, Input.value, same, Bytes.read_toNat, WordMemory.view] using result

/-- The bound covers the entire finite population. No source record is
silently skipped by a work limit, and target storage outside the arena stays. -/
theorem population_frame (source target : Bytes.Memory) (count sourceBase targetBase : Nat)
    (added : Bytes.Word) (point : Nat)
    (outside : point < WordMemory.address targetBase ∨ WordMemory.address (targetBase + 3 * count) ≤ point) :
    copy source (population count sourceBase targetBase added) target point = target point := by
  apply byte_frame
  rw [population_targets]
  simp only [List.mem_range']
  unfold WordMemory.address at outside
  omega

/-- Return copies the two currently retained words, leaving the added field
behind. The source is the current new-layout snapshot. -/
def returnPopulation (count sourceBase targetBase : Nat) : List Move :=
  (List.range (2 * count)).map fun slot =>
    ⟨targetBase + slot, .saved (sourceBase + 3 * (slot / 2) + slot % 2 + 1)⟩

theorem return_targets (count sourceBase targetBase : Nat) :
    targets (returnPopulation count sourceBase targetBase) = List.range' targetBase (2 * count) := by
  simp only [targets, returnPopulation, List.map_map, List.range'_eq_map_range]
  rfl

theorem return_unique (count sourceBase targetBase : Nat) :
    (targets (returnPopulation count sourceBase targetBase)).Nodup := by
  rw [return_targets]
  exact List.nodup_range'

theorem return_length (count sourceBase targetBase : Nat) :
    (returnPopulation count sourceBase targetBase).length = 2 * count := by simp [returnPopulation]

theorem return_word (source target : Bytes.Memory) (count sourceBase targetBase : Nat)
    (record field : Nat) (live : record < count) (inside : field < 2) :
    WordMemory.view (copy source (returnPopulation count sourceBase targetBase) target)
      (targetBase + 2 * record + field) = WordMemory.view source (sourceBase + 3 * record + field + 1) := by
  have small : 2 * record + field < 2 * count := by omega
  have quotient : (2 * record + field) / 2 = record := by omega
  have remainder : (2 * record + field) % 2 = field := by omega
  let move : Move := ⟨targetBase + (2 * record + field), .saved (sourceBase + 3 * record + field + 1)⟩
  have member : move ∈ returnPopulation count sourceBase targetBase := by
    apply List.mem_map.mpr
    exact ⟨2 * record + field, List.mem_range.mpr small, by simp only [quotient, remainder]; rfl⟩
  have result := written source target _ (return_unique count sourceBase targetBase) move member
  have same : targetBase + (2 * record + field) = targetBase + 2 * record + field := by omega
  simpa [move, Input.value, same, Bytes.read_toNat, WordMemory.view] using result

theorem return_frame (source target : Bytes.Memory) (count sourceBase targetBase point : Nat)
    (outside : point < WordMemory.address targetBase ∨ WordMemory.address (targetBase + 2 * count) ≤ point) :
    copy source (returnPopulation count sourceBase targetBase) target point = target point := by
  apply byte_frame
  rw [return_targets]
  simp only [List.mem_range']
  unfold WordMemory.address at outside
  omega

end Replacement.FiniteTransfer
