import Core.EvolutionMemory
import Core.EvolutionTrustRecovery

namespace Replacement.EvolutionMemory

theorem private_default (s : World) (format : Format) (address : Address)
    (unmapped : format.logical address = none) :
    (migrate s format).heap address = format.default address := by
  simp [migrate, Format.encode, unmapped]

/-- Returning a representation preserves current retained values. Extra
implementation fields may be initialized; their old bytes are not promised. -/
theorem representation_return (s : World) (intermediate : Format) :
    project (migrate (migrate s intermediate) s.format) = project s := by simp

structure AvailableStep {body : Body} (certificate : ScopeCertificate body) (invariants : RepresentationInvariants)
    (layout : Provider → Entry → Nat) (held : List RollbackCapability) (required : List Key)
    (s : World) (event : Option RunningObservation) (u : World) : Prop where
  actual : Step certificate invariants layout held s event u
  before : Runnable required s.metadata.resident s.metadata.bindings
  after : Runnable required u.metadata.resident u.metadata.bindings
  tiers : u.metadata.tier = s.metadata.tier
  members : u.metadata.admitted = s.metadata.admitted

theorem realize_available {body certificate invariants layout held required n before after trace}
    (wf : @EvolutionTrust.WellFormed body certificate invariants layout before)
    (run : Evolution.Steps (EvolutionTrust.AvailableStep certificate invariants layout held required) n before trace after)
    (s : World) (same : project s = before) :
    ∃ u, Evolution.Steps (AvailableStep certificate invariants layout held required) n s trace u ∧
      project u = after ∧ u.format = s.format := by
  induction run generalizing s with
  | nil => exact ⟨s, .nil _, same, rfl⟩
  | @cons n before mid after event trace first rest ih =>
    have formed : EvolutionTrust.WellFormed certificate invariants layout (project s) := by rw [same]; exact wf
    have actual : EvolutionTrust.Step certificate invariants layout held (project s) event mid := by rw [same]; exact first.actual
    have projected := project_next formed actual
    have previous : Runnable required s.metadata.resident s.metadata.bindings := by
      change Runnable required (project s).running.system.world.machine.resident (project s).running.system.world.machine.bindings
      rw [same]; exact first.before
    have upcoming : Runnable required (next s event mid).metadata.resident (next s event mid).metadata.bindings := first.after
    have tiers : (next s event mid).metadata.tier = s.metadata.tier := by
      change mid.tier = (project s).tier
      rw [same]; exact first.tiers
    have members : (next s event mid).metadata.admitted = s.metadata.admitted := by
      change mid.running.admitted = (project s).running.admitted
      rw [same]; exact first.members
    obtain ⟨u, tail, final, format⟩ := ih (EvolutionTrust.preservation wf first.actual)
      (next s event mid) projected
    exact ⟨u, .cons ⟨.running s event mid actual, previous, upcoming, tiers, members⟩ tail, final, format⟩

/-- A global representation epoch followed by the complete inverse-binding
episode. The one extra epoch transition does not bound migration instructions
or population traversal. All transfer and code ownership premises are explicit. -/
theorem complete_return {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat)
    {s current : World} {trace : List RunningObservation} (capability : RollbackCapability)
    (captured : capability.before = s.metadata.bindings)
    (wf : EvolutionTrust.WellFormed certificate invariants layout (project s))
    (run : Execution (Step certificate invariants layout [capability]) s trace current)
    (quiet : ∀ thread, current.metadata.threads thread = none)
    (ordered : DependentsGone current.metadata.registry capability.transaction.writes)
    (required : List Key)
    (oldProvided : ∀ key ∈ required, touches capability.transaction.writes key → ∃ provider, capability.before key = some provider)
    (runnable : Runnable required current.metadata.resident current.metadata.bindings)
    (id : Nat) (fresh : current.metadata.requests id = none) :
    ∃ final, Evolution.Steps (AvailableStep certificate invariants layout [capability] required)
      ((inversePatch capability.transaction.writes capability.before).length + 4) current
      [.switching (.invoke id capability.transaction.scope), .switching (.response id true)] final ∧
      EvolutionTrust.WellFormed certificate invariants layout (project final) ∧
      final.format = s.format ∧ final.metadata.requests id = none ∧
      final.metadata.tier = current.metadata.tier ∧ final.metadata.admitted = current.metadata.admitted ∧
      final.metadata.objects = current.metadata.objects ∧ final.metadata.references = current.metadata.references ∧
      final.format.decode final.heap = current.format.decode current.heap ∧
      (∀ key, touches capability.transaction.writes key → final.metadata.bindings key = capability.before key) ∧
      (∀ key, ¬ touches capability.transaction.writes key → final.metadata.bindings key = current.metadata.bindings key) := by
  obtain ⟨cut, actual⟩ := history wf run
  have quietKeys : Quiescent (project current).running.system.world.machine capability.transaction.writes := by
    intro thread operation active
    change current.metadata.threads thread = some operation at active
    rw [quiet thread] at active
    cases active
  obtain ⟨target, episode, targetWF, closed, tiers, members, objects, references, data, restored, frame⟩ :=
    EvolutionTrust.complete_return certificate invariants layout capability captured wf actual quietKeys ordered
      required oldProvided runnable id fresh
  let migrated := migrate current s.format
  obtain ⟨final, returned, same, format⟩ := realize_available cut episode migrated (migration_preserves_state current s.format)
  have epoch : AvailableStep certificate invariants layout [capability] required current none migrated :=
    ⟨.epoch current s.format quiet, runnable, runnable, rfl, rfl⟩
  have first : Evolution.Steps (AvailableStep certificate invariants layout [capability] required) 1 current [] migrated :=
    .cons epoch (.nil _)
  have path := first.append returned
  refine ⟨final, ?_, ?_, format, ?_, ?_, ?_, ?_, ?_, ?_, ?_, ?_⟩
  · have count : 1 + ((inversePatch capability.transaction.writes capability.before).length + 3) =
        (inversePatch capability.transaction.writes capability.before).length + 4 := by omega
    simpa [count] using path
  · rw [same]; exact targetWF
  · change (project final).running.requests id = none
    rw [same]; exact closed
  · change (project final).tier = (project current).tier
    rw [same]; exact tiers
  · change (project final).running.admitted = (project current).running.admitted
    rw [same]; exact members
  · change (project final).running.system.world.objects = (project current).running.system.world.objects
    rw [same]; exact objects
  · change (project final).running.system.world.references = (project current).running.system.world.references
    rw [same]; exact references
  · change (project final).running.system.world.machine.heap = (project current).running.system.world.machine.heap
    rw [same]; exact data
  · change ∀ key, touches capability.transaction.writes key → (project final).running.system.world.machine.bindings key = capability.before key
    rw [same]; exact restored
  · change ∀ key, ¬ touches capability.transaction.writes key → (project final).running.system.world.machine.bindings key = (project current).running.system.world.machine.bindings key
    rw [same]; exact frame

end Replacement.EvolutionMemory
