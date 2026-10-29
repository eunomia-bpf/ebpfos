import Core.InPlaceReturn
import Instances.PluginHost.FiniteTransfer

namespace Replacement.Plugin.InPlaceHost
open FiniteTransfer

theorem grow_unique (count : Nat) (added : Bytes.Word) : (targets (InPlace.grow count 0 added)).Nodup := by
  simp only [InPlace.grow, targets, List.map_reverse]
  rw [List.Nodup, List.pairwise_reverse]
  exact List.Pairwise.imp (fun h => Ne.symm h) (population_unique count 0 0 added)

theorem growth_ready (s : EvolvingBytes.World) (count : Nat) (added : Bytes.Word)
    (original : ∀ cell, s.format.address cell = cell)
    (supported : ∀ cell : Nat, 2 * count ≤ cell → WordMemory.view s.bytes cell = 0) :
    Ready s (FiniteCopy.format count added) s.bytes (InPlace.grow count 0 added) := by
  intro cell outside
  have absent : cell ∉ targets (population count 0 0 added) := by
    simpa [InPlace.grow, targets, List.map_reverse] using outside
  have beyond : 3 * count ≤ cell := by rw [population_targets, List.mem_range'_1] at absent; omega
  have ready := FiniteCopy.ready_arena s count added original supported cell absent
  exact (supported cell (by omega)).trans ready

/-- A concrete joined epoch with no separate physical source/target heap. -/
theorem growth_epoch {body certificate invariants layout held} (s : EvolvingBytes.World)
    (count : Nat) (added : Bytes.Word) (original : ∀ cell, s.format.address cell = cell)
    (supported : ∀ cell : Nat, 2 * count ≤ cell → WordMemory.view s.bytes cell = 0)
    (quiet : ∀ thread, s.metadata.threads thread = none) :
    @EvolvingBytes.Step body certificate invariants layout held s none
      (InPlace.prepared s (FiniteCopy.format count added) (InPlace.grow count 0 added)) := by
  apply InPlace.epoch s _ (FiniteCopy.defaults count added) _ (InPlace.grow_safe count 0 added) (grow_unique count added)
  · intro move included
    exact FiniteCopy.valid_plan s count added original move (List.mem_reverse.mp included)
  · exact growth_ready s count added original supported
  · exact quiet

theorem return_targets (count : Nat) : targets (InPlace.returnAndClear count 0) = List.range (3 * count) := by
  have combined : List.range' 0 (3 * count) = List.range' 0 (2 * count) ++ List.range' (2 * count) count := by
    apply List.range'_eq_append_iff.mpr
    have length : 3 * count - 2 * count = count := by omega
    exact ⟨2 * count, by omega, rfl, by simp only [Nat.zero_add, length]⟩
  simp only [InPlace.returnAndClear, targets, List.map_append]
  simp only [InPlace.compact, Nat.zero_add]
  change targets (returnPopulation count 0 0) ++ targets (InPlace.fill (2 * count) count 0) = _
  rw [FiniteTransfer.return_targets, InPlace.fill_targets, ← combined]
  exact List.range_eq_range'.symm

theorem return_unique (count : Nat) : (targets (InPlace.returnAndClear count 0)).Nodup := by
  rw [return_targets]
  exact List.nodup_range

theorem return_values (s : EvolvingBytes.World) (count : Nat) (added : Bytes.Word)
    (current : s.format = FiniteCopy.format count added)
    (supported : ∀ cell : Nat, 3 * count ≤ cell → WordMemory.view s.bytes cell = 0) :
    Valid s Memory.original (InPlace.returnAndClear count 0) := by
  intro move included
  rcases List.mem_append.mp included with compact | clear
  · obtain ⟨slot, small, same⟩ := List.mem_map.mp compact
    subst move
    simp [Input.value, required, Memory.original, current, FiniteCopy.format, FiniteCopy.recordAddress,
      Bytes.read_toNat, WordMemory.view]
  · obtain ⟨slot, small, same⟩ := List.mem_map.mp clear
    subst move
    have beyond : 3 * count ≤ 3 * ((2 * count + slot) / 2) + (2 * count + slot) % 2 + 1 := by omega
    simp only [Input.value, required, Memory.original, id_eq, current, FiniteCopy.format, FiniteCopy.recordAddress]
    simpa using (supported _ beyond).symm

theorem return_ready (s : EvolvingBytes.World) (count : Nat) (added : Bytes.Word)
    (current : s.format = FiniteCopy.format count added)
    (supported : ∀ cell : Nat, 3 * count ≤ cell → WordMemory.view s.bytes cell = 0) :
    Ready s Memory.original s.bytes (InPlace.returnAndClear count 0) := by
  intro cell outside
  have beyond : 3 * count ≤ cell := by rw [return_targets, List.mem_range] at outside; omega
  have sourceBeyond : 3 * count ≤ 3 * (cell / 2) + cell % 2 + 1 := by omega
  simp only [required, Memory.original, id_eq, current, FiniteCopy.format, FiniteCopy.recordAddress]
  rw [supported cell beyond, supported _ sourceBeyond]

/-- Current fields return to the original format; retired capacity is really
cleared. The complete metadata is the same, including current proof tiers. -/
theorem return_epoch {body certificate invariants layout held} (s : EvolvingBytes.World)
    (count : Nat) (added : Bytes.Word) (current : s.format = FiniteCopy.format count added)
    (supported : ∀ cell : Nat, 3 * count ≤ cell → WordMemory.view s.bytes cell = 0)
    (quiet : ∀ thread, s.metadata.threads thread = none) :
    @EvolvingBytes.Step body certificate invariants layout held s none
      (InPlace.prepared s Memory.original (InPlace.returnAndClear count 0)) := by
  have defaults : EvolvingBytes.DefaultsFit Memory.original := by intro cell; change (0 : Nat) < 2^32; decide
  exact InPlace.epoch s Memory.original defaults _ (InPlace.return_safe count 0) (return_unique count)
    (return_values s count added current supported) (return_ready s count added current supported) quiet

end Replacement.Plugin.InPlaceHost
