import Core.EvolvingByteReturn
import Instances.PluginHost.Memory

namespace Replacement.Plugin.ByteEpoch
open Replacement.Plugin.Objects Replacement.Plugin.Episodes

def original := Memory.original
def extended := Memory.extended

theorem widths : WordRunning.Widths objectBody := by
  intro p e l c r next source
  by_cases factory : p.component = 0
  · obtain ⟨rfl, _, _⟩ := (by simpa [objectBody, factory] using source : c = .emit p.version ∧ r = p.version ∧ next = l + 1)
    trivial
  · obtain ⟨rfl, _⟩ := (by simpa [objectBody, factory] using source : c = .read (p.component * 4 + if p.version = 1 then 0 else 1) ∧ next = l + r)
    trivial

theorem initial_bounded : WordMemory.Bounded MixedTrust.start.running.system.world.machine.heap := by
  change ∀ cell, (if cell = 40 then 11 else if cell = 81 then 22 else 0) < 2^32
  intro cell
  split <;> first | decide | (split <;> decide)

def initial : EvolvingBytes.World :=
  ⟨original, EvolutionMemory.metadata MixedTrust.start, WordMemory.encode MixedTrust.start.running.system.world.machine.heap⟩

theorem initial_project : EvolvingBytes.project initial = MixedTrust.start := by
  change EvolutionMemory.assemble (EvolutionMemory.metadata MixedTrust.start)
    (original.decode (WordMemory.view (WordMemory.encode MixedTrust.start.running.system.world.machine.heap))) = MixedTrust.start
  rw [WordMemory.view_encode _ initial_bounded]
  exact EvolutionMemory.assemble_metadata _

theorem initial_wellFormed : EvolutionTrust.WellFormed scopeCertificate invariants expectedLayout (EvolvingBytes.project initial) := by
  rw [initial_project]
  exact MixedTrust.start_wellFormed

theorem upgrade_and_transfer : ∃ current,
    Execution (EvolvingBytes.Step scopeCertificate invariants expectedLayout [saved]) initial
      [.switching (.invoke 0 (.process 0)), .switching (.response 0 true)] current ∧
    current.format = extended ∧ WordMemory.view current.bytes 0 = 123 ∧
    (EvolvingBytes.project current).running.system = secondSystem ∧
    current.metadata.requests 0 = none ∧ current.metadata.tier = MixedTrust.promoted.tier := by
  obtain ⟨cut, run, system, fresh, tier⟩ := MixedTrust.promotion_then_upgrade
  obtain ⟨physical, history, related, format⟩ := EvolvingBytes.realize_history widths MixedTrust.start_wellFormed run initial initial_project
  have quiet : ∀ thread, physical.metadata.threads thread = none := by
    intro thread
    change (EvolvingBytes.project physical).running.system.world.machine.threads thread = none
    rw [related, system]; rfl
  have defaults : EvolvingBytes.DefaultsFit extended := by intro cell; change (99 : Nat) < 2^32; decide
  let transferred := EvolvingBytes.migrate physical extended
  let current : EvolvingBytes.World := {transferred with bytes := Bytes.write transferred.bytes (WordMemory.address 0) 123}
  have transfer : EvolvingBytes.Step scopeCertificate invariants expectedLayout [saved] physical none transferred := .epoch physical extended defaults quiet
  have privateStep : EvolvingBytes.Step scopeCertificate invariants expectedLayout [saved] transferred none current := .privateWrite transferred 0 123 rfl
  have whole := Evolution.execution_append history (Execution.cons transfer (.cons privateStep (.nil _)))
  have currentProjection : EvolvingBytes.project current = cut := by
    change EvolutionMemory.assemble transferred.metadata (extended.decode (WordMemory.view (Bytes.write transferred.bytes (WordMemory.address 0) 123))) = cut
    rw [WordMemory.view_write, EvolutionMemory.private_write extended _ 0 _ rfl]
    exact (EvolvingBytes.migration_preserves_state physical extended defaults).trans related
  refine ⟨current, whole, rfl, ?_, ?_, ?_, ?_⟩
  · change WordMemory.view (Bytes.write transferred.bytes (WordMemory.address 0) 123) 0 = 123
    rw [WordMemory.view_write]
    simp [put]
  · rw [currentProjection]; exact system
  · change (EvolvingBytes.project current).running.requests 0 = none
    rw [currentProjection]; exact fresh
  · change (EvolvingBytes.project current).tier = MixedTrust.promoted.tier
    rw [currentProjection]; exact tier

theorem return_after_private_field : ∃ current final,
    Execution (EvolvingBytes.Step scopeCertificate invariants expectedLayout [saved]) initial
      [.switching (.invoke 0 (.process 0)), .switching (.response 0 true)] current ∧
    current.format = extended ∧ WordMemory.view current.bytes 0 = 123 ∧
    Evolution.Steps (EvolvingBytes.AvailableStep scopeCertificate invariants expectedLayout [saved] required) 5 current
      [.switching (.invoke 0 (.process 0)), .switching (.response 0 true)] final ∧
    final.format = original ∧ final.metadata.bindings factoryKey = some ⟨0, 1⟩ ∧
    final.metadata.objects 10 = some ⟨objectPatch 10 1, 1⟩ ∧ final.metadata.objects 20 = some ⟨objectPatch 20 2, 2⟩ ∧
    final.metadata.tier MixedTrust.oldMethod = .verified ∧ WordMemory.view final.bytes 40 = 11 ∧ WordMemory.view final.bytes 81 = 22 := by
  obtain ⟨current, run, currentFormat, privateValue, system, fresh, currentTier⟩ := upgrade_and_transfer
  have quiet : ∀ thread, current.metadata.threads thread = none := by
    intro thread
    change (EvolvingBytes.project current).running.system.world.machine.threads thread = none
    rw [system]; rfl
  have ordered : DependentsGone current.metadata.registry saved.transaction.writes := by
    change DependentsGone (EvolvingBytes.project current).running.system.registry saved.transaction.writes
    rw [system]
    intro index lease found; cases found
  have oldProvided : ∀ key ∈ required, touches saved.transaction.writes key → ∃ provider, saved.before key = some provider := by
    intro key included touched
    obtain ⟨edit, member, same⟩ := touched
    have equal : edit = ⟨factoryKey, some ⟨0, 2⟩⟩ := by simpa [saved, checkpoint, factoryPatch] using member
    subst edit; subst key
    exact ⟨⟨0, 1⟩, rfl⟩
  have runnable : Runnable required current.metadata.resident current.metadata.bindings := by
    change Runnable required (EvolvingBytes.project current).running.system.world.machine.resident (EvolvingBytes.project current).running.system.world.machine.bindings
    rw [system]; exact required_now
  obtain ⟨final, episode, formed, format, closed, tier, members, objects, references, data, restored, frame⟩ :=
    EvolvingBytes.complete_return scopeCertificate invariants expectedLayout widths saved rfl (by intro cell; change (0 : Nat) < 2^32; decide)
      initial_wellFormed run quiet ordered required oldProvided runnable 0 fresh
  have finalHeap : WordMemory.view final.bytes = secondSystem.world.machine.heap := by
    change final.format.decode (WordMemory.view final.bytes) = (EvolvingBytes.project current).running.system.world.machine.heap at data
    rw [format, system] at data
    exact data
  refine ⟨current, final, run, currentFormat, privateValue, ?_, format, ?_, ?_, ?_, ?_, ?_, ?_⟩
  · simpa [saved, checkpoint, factoryPatch, inversePatch] using episode
  · exact restored factoryKey ⟨⟨factoryKey, some ⟨0, 2⟩⟩, by simp [saved, checkpoint, factoryPatch], rfl⟩
  · rw [objects]
    change (EvolvingBytes.project current).running.system.world.objects 10 = _
    rw [system]; rfl
  · rw [objects]
    change (EvolvingBytes.project current).running.system.world.objects 20 = _
    rw [system]; rfl
  · rw [tier, currentTier]; simp [MixedTrust.promoted, LocalTrust.promote]
  · rw [finalHeap]; rfl
  · rw [finalHeap]; rfl

end Replacement.Plugin.ByteEpoch
