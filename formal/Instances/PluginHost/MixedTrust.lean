import Instances.PluginHost.Episodes

namespace Replacement.Plugin.MixedTrust

open Replacement.Plugin.Objects Replacement.Plugin.Episodes

def start : EvolutionTrust.World := ⟨Episodes.start, fun _ => .native⟩
def oldMethod : Provider := ⟨10, 1⟩
def promoted : EvolutionTrust.World := { start with tier := LocalTrust.promote start.tier oldMethod }

/-- These are proofs for the abstract read-only host body. Its native C
implementation still needs a compiler, allocation and memory-model bridge. -/
theorem start_wellFormed : EvolutionTrust.WellFormed scopeCertificate invariants expectedLayout start := by
  refine ⟨Episodes.start_wellFormed, ?_⟩
  constructor <;> intro obligation relevant classification <;>
    exact LocalTrust.local_obligations (localContracts invariants _) obligation relevant

theorem promote_old_method : EvolutionTrust.Step scopeCertificate invariants expectedLayout [saved] start none promoted := by
  apply EvolutionTrust.Step.promote start oldMethod
  · intro obligation relevant checked previous
    exact LocalTrust.local_obligations (localContracts invariants _) obligation relevant
  · intro obligation relevant remaining
    exact LocalTrust.local_obligations (localContracts invariants _) obligation relevant

theorem native_peer_effects_explicit :
    LocalTrust.Checked promoted.tier (.preserves oldMethod ⟨20, 2⟩) ∧
    ¬ LocalTrust.Checked promoted.tier (.effects oldMethod ⟨20, 2⟩) :=
  ⟨(LocalTrust.promoted_writer_checked start.tier oldMethod ⟨20, 2⟩).2,
    LocalTrust.native_peer_still_assumed start.tier oldMethod ⟨20, 2⟩ (by decide) (by decide)⟩

private theorem lift_preloaded {s u trace}
    (run : Execution (Evolution.RetainedStep scopeCertificate invariants expectedLayout [saved]) s trace u)
    (all : ∀ provider, s.admitted provider) (tier : Provider → TrustTier) :
    Execution (EvolutionTrust.Step scopeCertificate invariants expectedLayout [saved]) ⟨s, tier⟩ trace ⟨u, tier⟩ := by
  induction run with
  | nil => exact .nil _
  | @cons before mid after event trace first rest ih =>
    have next : ∀ provider, mid.admitted provider := fun p => Evolution.members_monotone first.actual p (all p)
    have same : mid.admitted = before.admitted := funext (fun p => propext ⟨fun _ => all p, fun _ => next p⟩)
    exact .cons (.running ⟨before, tier⟩ ⟨mid, tier⟩ event first same rfl) (ih next)

theorem promotion_then_upgrade : ∃ cut,
    Execution (EvolutionTrust.Step scopeCertificate invariants expectedLayout [saved]) start
      [.switching (.invoke 0 (.process 0)), .switching (.response 0 true)] cut ∧
    cut.running.system = secondSystem ∧ cut.running.requests 0 = none ∧ cut.tier = promoted.tier := by
  obtain ⟨cut, run, system, fresh⟩ := upgrade_and_birth
  have forward := lift_preloaded run (by intro p; trivial) promoted.tier
  exact ⟨⟨cut, promoted.tier⟩, .cons promote_old_method forward, system, fresh, rfl⟩

/-- Promotion precedes a real upgrade and new-layout birth. Complete return
keeps that promotion, both live layouts and their direct-read observations. -/
theorem promoted_two_layout_return : ∃ cut final,
    Execution (EvolutionTrust.Step scopeCertificate invariants expectedLayout [saved]) start
      [.switching (.invoke 0 (.process 0)), .switching (.response 0 true)] cut ∧
    Evolution.Steps (EvolutionTrust.AvailableStep scopeCertificate invariants expectedLayout [saved] required) 4 cut
      [.switching (.invoke 0 (.process 0)), .switching (.response 0 true)] final ∧
    final.tier oldMethod = .verified ∧ final.tier ⟨20, 2⟩ = .native ∧
    final.running.system.world.machine.bindings factoryKey = some ⟨0, 1⟩ ∧
    final.running.system.world.objects 10 = some ⟨objectPatch 10 1, 1⟩ ∧
    final.running.system.world.objects 20 = some ⟨objectPatch 20 2, 2⟩ ∧
    (execute (.read 40) final.running.system.world.machine.heap).2 = 11 ∧
    (execute (.read 81) final.running.system.world.machine.heap).2 = 22 := by
  obtain ⟨cut, run, system, fresh, tiers⟩ := promotion_then_upgrade
  have quiet : Quiescent cut.running.system.world.machine saved.transaction.writes := by
    rw [system]
    intro thread operation active; cases active
  have ordered : DependentsGone cut.running.system.registry saved.transaction.writes := by
    rw [system]
    intro index lease found; cases found
  have oldProvided : ∀ key ∈ required, touches saved.transaction.writes key → ∃ provider, saved.before key = some provider := by
    intro key included touched
    obtain ⟨edit, member, same⟩ := touched
    have equal : edit = ⟨factoryKey, some ⟨0, 2⟩⟩ := by simpa [saved, checkpoint, factoryPatch] using member
    subst edit; subst key
    exact ⟨⟨0, 1⟩, rfl⟩
  have runnable : Runnable required cut.running.system.world.machine.resident cut.running.system.world.machine.bindings := by
    rw [system]; exact required_now
  obtain ⟨final, episode, formed, closed, currentTiers, members, objects, references, data, restored, frame⟩ :=
    EvolutionTrust.complete_return scopeCertificate invariants expectedLayout saved rfl start_wellFormed run
      quiet ordered required oldProvided runnable 0 fresh
  refine ⟨cut, final, run, ?_, ?_, ?_, ?_, ?_, ?_, ?_, ?_⟩
  · simpa [saved, checkpoint, factoryPatch, inversePatch] using episode
  · rw [currentTiers, tiers]; simp [promoted, LocalTrust.promote]
  · rw [currentTiers, tiers]; decide
  · exact restored factoryKey ⟨⟨factoryKey, some ⟨0, 2⟩⟩, by simp [saved, checkpoint, factoryPatch], rfl⟩
  · rw [objects, system]; rfl
  · rw [objects, system]; rfl
  · rw [data, system]; rfl
  · rw [data, system]; rfl

end Replacement.Plugin.MixedTrust
