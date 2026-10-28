import Instances.PluginHost.MixedTrust

namespace Replacement.Plugin.Memory

open Replacement.Plugin.Objects Replacement.Plugin.Episodes

def original : EvolutionMemory.Format := ⟨id, some, fun _ => rfl, fun _ => 0⟩
def extended : EvolutionMemory.Format :=
  ⟨Nat.succ, (fun a => match a with | 0 => none | n + 1 => some n), fun _ => rfl, fun _ => 99⟩
def initial : EvolutionMemory.World := EvolutionMemory.represented original MixedTrust.start

theorem initial_wellFormed : EvolutionTrust.WellFormed scopeCertificate invariants expectedLayout (EvolutionMemory.project initial) := by
  simpa [initial] using MixedTrust.start_wellFormed

/-- The private field has a real direct write, while both retained object
values remain in the same logical state after the representation epoch. -/
theorem upgrade_and_transfer : ∃ current,
    Execution (EvolutionMemory.Step scopeCertificate invariants expectedLayout [saved]) initial
      [.switching (.invoke 0 (.process 0)), .switching (.response 0 true)] current ∧
    current.format = extended ∧ current.heap 0 = 123 ∧
    (EvolutionMemory.project current).running.system = secondSystem ∧
    current.metadata.requests 0 = none ∧ current.metadata.tier = MixedTrust.promoted.tier := by
  obtain ⟨cut, run, system, fresh, tier⟩ := MixedTrust.promotion_then_upgrade
  obtain ⟨physical, history, related, format⟩ := EvolutionMemory.realize_history MixedTrust.start_wellFormed run
    initial (EvolutionMemory.project_represented original MixedTrust.start)
  have quiet : ∀ thread, physical.metadata.threads thread = none := by
    intro thread
    change (EvolutionMemory.project physical).running.system.world.machine.threads thread = none
    rw [related, system]; rfl
  let transferred := EvolutionMemory.migrate physical extended
  let current : EvolutionMemory.World := { transferred with heap := put transferred.heap 0 123 }
  have transfer : EvolutionMemory.Step scopeCertificate invariants expectedLayout [saved] physical none transferred := .epoch physical extended quiet
  have privateStep : EvolutionMemory.Step scopeCertificate invariants expectedLayout [saved] transferred none current :=
    .privateWrite transferred 0 123 rfl
  have whole := Evolution.execution_append history (Execution.cons transfer (.cons privateStep (.nil _)))
  have currentProjection : EvolutionMemory.project current = cut := by
    change EvolutionMemory.assemble transferred.metadata (extended.decode (put transferred.heap 0 123)) = cut
    rw [EvolutionMemory.private_write extended transferred.heap 0 123 rfl]
    exact (EvolutionMemory.migration_preserves_state physical extended).trans related
  refine ⟨current, whole, rfl, ?_, ?_, ?_, ?_⟩
  · simp [current, put]
  · rw [currentProjection]; exact system
  · change (EvolutionMemory.project current).running.requests 0 = none
    rw [currentProjection]; exact fresh
  · change (EvolutionMemory.project current).tier = MixedTrust.promoted.tier
    rw [currentProjection]; exact tier

theorem return_after_private_field : ∃ current final,
    Execution (EvolutionMemory.Step scopeCertificate invariants expectedLayout [saved]) initial
      [.switching (.invoke 0 (.process 0)), .switching (.response 0 true)] current ∧
    current.format = extended ∧ current.heap 0 = 123 ∧
    Evolution.Steps (EvolutionMemory.AvailableStep scopeCertificate invariants expectedLayout [saved] required) 5 current
      [.switching (.invoke 0 (.process 0)), .switching (.response 0 true)] final ∧
    final.format = original ∧ final.metadata.bindings factoryKey = some ⟨0, 1⟩ ∧
    final.metadata.objects 10 = some ⟨objectPatch 10 1, 1⟩ ∧
    final.metadata.objects 20 = some ⟨objectPatch 20 2, 2⟩ ∧
    final.metadata.tier MixedTrust.oldMethod = .verified ∧
    final.heap 40 = 11 ∧ final.heap 81 = 22 := by
  obtain ⟨current, run, currentFormat, privateValue, system, fresh, currentTier⟩ := upgrade_and_transfer
  have quiet : ∀ thread, current.metadata.threads thread = none := by
    intro thread
    change (EvolutionMemory.project current).running.system.world.machine.threads thread = none
    rw [system]; rfl
  have ordered : DependentsGone current.metadata.registry saved.transaction.writes := by
    change DependentsGone (EvolutionMemory.project current).running.system.registry saved.transaction.writes
    rw [system]
    intro index lease found; cases found
  have oldProvided : ∀ key ∈ required, touches saved.transaction.writes key → ∃ provider, saved.before key = some provider := by
    intro key included touched
    obtain ⟨edit, member, same⟩ := touched
    have equal : edit = ⟨factoryKey, some ⟨0, 2⟩⟩ := by simpa [saved, checkpoint, factoryPatch] using member
    subst edit; subst key
    exact ⟨⟨0, 1⟩, rfl⟩
  have runnable : Runnable required current.metadata.resident current.metadata.bindings := by
    change Runnable required (EvolutionMemory.project current).running.system.world.machine.resident
      (EvolutionMemory.project current).running.system.world.machine.bindings
    rw [system]; exact required_now
  obtain ⟨final, episode, formed, format, closed, tier, members, objects, references, data, restored, frame⟩ :=
    EvolutionMemory.complete_return scopeCertificate invariants expectedLayout saved rfl initial_wellFormed run
      quiet ordered required oldProvided runnable 0 fresh
  have finalHeap : final.heap = secondSystem.world.machine.heap := by
    change final.format.decode final.heap = (EvolutionMemory.project current).running.system.world.machine.heap at data
    rw [format, system] at data
    exact data
  refine ⟨current, final, run, currentFormat, privateValue, ?_, format, ?_, ?_, ?_, ?_, ?_, ?_⟩
  · simpa [saved, checkpoint, factoryPatch, inversePatch] using episode
  · exact restored factoryKey ⟨⟨factoryKey, some ⟨0, 2⟩⟩, by simp [saved, checkpoint, factoryPatch], rfl⟩
  · change final.metadata.objects 10 = _
    rw [objects]
    change (EvolutionMemory.project current).running.system.world.objects 10 = _
    rw [system]; rfl
  · rw [objects]
    change (EvolutionMemory.project current).running.system.world.objects 20 = _
    rw [system]; rfl
  · rw [tier, currentTier]; simp [MixedTrust.promoted, LocalTrust.promote]
  · rw [finalHeap]; rfl
  · rw [finalHeap]; rfl

end Replacement.Plugin.Memory
