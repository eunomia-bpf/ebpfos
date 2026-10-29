import Core.FiniteReturn
import Instances.PluginHost.ByteEpoch

namespace Replacement.Plugin.FiniteCopy

/-- Two retained host fields and one new private field, for every live record.
The source/target arrays are stopped; original hot-path field accesses remain. -/
theorem live_record (source target : Bytes.Memory) (count oldBase newBase : Nat)
    (added : Bytes.Word) (record : Nat) (live : record < count) :
    let converted := FiniteTransfer.copy source (FiniteTransfer.population count oldBase newBase added) target
    WordMemory.view converted (newBase + 3 * record) = added.toNat ∧
    WordMemory.view converted (newBase + 3 * record + 1) = WordMemory.view source (oldBase + 2 * record) ∧
    WordMemory.view converted (newBase + 3 * record + 2) = WordMemory.view source (oldBase + 2 * record + 1) := by
  refine ⟨?_, ?_, ?_⟩
  · simpa using FiniteTransfer.population_word source target count oldBase newBase added record 0 live (by decide)
  · simpa using FiniteTransfer.population_word source target count oldBase newBase added record 1 live (by decide)
  · simpa using FiniteTransfer.population_word source target count oldBase newBase added record 2 live (by decide)

theorem unchanged_return (source temporary : Bytes.Memory) (count oldBase newBase : Nat) (added : Bytes.Word) :
    FiniteTransfer.copy (FiniteTransfer.copy source (FiniteTransfer.population count oldBase newBase added) temporary)
      (FiniteTransfer.returnPopulation count newBase oldBase) source = source :=
  FiniteTransfer.round_trip source temporary count oldBase newBase added

theorem current_return (current target : Bytes.Memory) (count newBase oldBase record : Nat) (live : record < count) :
    let returned := FiniteTransfer.copy current (FiniteTransfer.returnPopulation count newBase oldBase) target
    WordMemory.view returned (oldBase + 2 * record) = WordMemory.view current (newBase + 3 * record + 1) ∧
    WordMemory.view returned (oldBase + 2 * record + 1) = WordMemory.view current (newBase + 3 * record + 2) := by
  constructor
  · simpa using FiniteTransfer.return_word current target count newBase oldBase record 0 live (by decide)
  · simpa using FiniteTransfer.return_word current target count newBase oldBase record 1 live (by decide)

/-- A whole finite owned arena, zero outside its live records. This concrete
format discharges uncovered-storage facts without an infinite copy loop. -/
def recordAddress (cell : Nat) : Nat := 3 * (cell / 2) + cell % 2 + 1
def recordLogical (cell : Nat) : Option Nat :=
  if cell % 3 = 0 then none else some (2 * (cell / 3) + (cell % 3 - 1))

theorem record_inverse (cell : Nat) : recordLogical (recordAddress cell) = some cell := by
  have remainder : cell % 2 < 2 := Nat.mod_lt cell (by omega)
  have quotient : (3 * (cell / 2) + cell % 2 + 1) / 3 = cell / 2 := by omega
  have part : (3 * (cell / 2) + cell % 2 + 1) % 3 = cell % 2 + 1 := by omega
  simp only [recordLogical, recordAddress, part, quotient]
  rw [if_neg (by omega)]
  congr 1
  omega

def format (count : Nat) (added : Bytes.Word) : EvolutionMemory.Format :=
  ⟨recordAddress, recordLogical, record_inverse, fun cell => if cell < 3 * count then added.toNat else 0⟩

theorem defaults (count : Nat) (added : Bytes.Word) : EvolvingBytes.DefaultsFit (format count added) := by
  intro cell
  change (if cell < 3 * count then added.toNat else 0) < 2^32
  split
  · exact added.isLt
  · decide

theorem valid_plan (s : EvolvingBytes.World) (count : Nat) (added : Bytes.Word)
    (original : ∀ cell, s.format.address cell = cell) :
    FiniteTransfer.Valid s (format count added) (FiniteTransfer.population count 0 0 added) := by
  intro move included
  obtain ⟨slot, small, rfl⟩ := List.mem_map.mp included
  have bound := List.mem_range.mp small
  by_cases privateField : slot % 3 = 0
  · simp [FiniteTransfer.Input.value, FiniteTransfer.required, format, recordLogical, privateField, bound]
  · simp [FiniteTransfer.Input.value, FiniteTransfer.required, format, recordLogical, privateField, original,
      Bytes.read_toNat, WordMemory.view]

theorem ready_arena (s : EvolvingBytes.World) (count : Nat) (added : Bytes.Word)
    (original : ∀ cell, s.format.address cell = cell)
    (supported : ∀ cell, 2 * count ≤ cell → WordMemory.view s.bytes cell = 0) :
    FiniteTransfer.Ready s (format count added) (fun _ => 0) (FiniteTransfer.population count 0 0 added) := by
  intro cell outside
  have beyond : 3 * count ≤ cell := by
    rw [FiniteTransfer.population_targets, List.mem_range'_1] at outside
    omega
  by_cases privateField : cell % 3 = 0
  · simp [FiniteTransfer.required, format, recordLogical, privateField, Nat.not_lt.mpr beyond, WordMemory.view, Bytes.readNat]
  · have sourceBeyond : 2 * count ≤ 2 * (cell / 3) + (cell % 3 - 1) := by omega
    change WordMemory.view (fun _ => 0) cell = _
    simp only [FiniteTransfer.required, format, recordLogical, if_neg privateField, original]
    rw [supported _ sourceBeyond]
    rfl

theorem finite_epoch {body certificate invariants layout held} (s : EvolvingBytes.World)
    (count : Nat) (added : Bytes.Word) (original : ∀ cell, s.format.address cell = cell)
    (supported : ∀ cell, 2 * count ≤ cell → WordMemory.view s.bytes cell = 0)
    (quiet : ∀ thread, s.metadata.threads thread = none) :
    @EvolvingBytes.Step body certificate invariants layout held s none
      (FiniteTransfer.prepared s (format count added) (fun _ => 0) (FiniteTransfer.population count 0 0 added)) :=
  FiniteTransfer.epoch s (format count added) (defaults count added) _ _
    (FiniteTransfer.population_unique count 0 0 added) (valid_plan s count added original)
    (ready_arena s count added original supported) quiet

end Replacement.Plugin.FiniteCopy
