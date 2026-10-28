import Core.EvolutionTrust
import Core.EvolutionEpisodes

namespace Replacement.EvolutionTrust

structure AvailableStep {body : Body} (certificate : ScopeCertificate body) (invariants : RepresentationInvariants)
    (layout : Provider → Entry → Nat) (held : List RollbackCapability) (required : List Key)
    (s : World) (event : Option RunningObservation) (u : World) : Prop where
  actual : Step certificate invariants layout held s event u
  before : Runnable required s.running.system.world.machine.resident s.running.system.world.machine.bindings
  after : Runnable required u.running.system.world.machine.resident u.running.system.world.machine.bindings
  tiers : u.tier = s.tier
  members : u.running.admitted = s.running.admitted

/-- The constructed return path changes neither the admitted family nor its
tier classifications. Saved bindings are not saved proof annotations. -/
theorem lift_available {body certificate invariants layout held required n s u trace}
    (run : Evolution.Steps (@Evolution.AvailableStep body certificate invariants layout held required) n s trace u)
    (tier : Provider → TrustTier) :
    Evolution.Steps (AvailableStep certificate invariants layout held required) n ⟨s, tier⟩ trace ⟨u, tier⟩ ∧
    u.admitted = s.admitted := by
  induction run with
  | nil => exact ⟨.nil _, rfl⟩
  | @cons n before mid after event trace first rest ih =>
    exact ⟨.cons ⟨.running ⟨before, tier⟩ ⟨mid, tier⟩ event first.actual first.members rfl,
      first.before, first.after, rfl, first.members⟩ ih.1, ih.2.trans first.members⟩

/-- A complete retained return after mixed-trust admission/promotion history.
It retains current evidence and data while restoring the saved touched code.
All native boundary, ownership and environment assumptions remain explicit. -/
theorem complete_return {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat)
    {s current : World} {trace : List RunningObservation} (capability : RollbackCapability)
    (captured : capability.before = s.running.system.world.machine.bindings)
    (wf : WellFormed certificate invariants layout s)
    (run : Execution (Step certificate invariants layout [capability]) s trace current)
    (quiet : Quiescent current.running.system.world.machine capability.transaction.writes)
    (ordered : DependentsGone current.running.system.registry capability.transaction.writes)
    (required : List Key)
    (oldProvided : ∀ key ∈ required, touches capability.transaction.writes key → ∃ provider, capability.before key = some provider)
    (runnable : Runnable required current.running.system.world.machine.resident current.running.system.world.machine.bindings)
    (id : Nat) (fresh : current.running.requests id = none) :
    ∃ final, Evolution.Steps (AvailableStep certificate invariants layout [capability] required)
      ((inversePatch capability.transaction.writes capability.before).length + 3) current
      [.switching (.invoke id capability.transaction.scope), .switching (.response id true)] final ∧
      WellFormed certificate invariants layout final ∧ final.running.requests id = none ∧
      final.tier = current.tier ∧ final.running.admitted = current.running.admitted ∧
      final.running.system.world.objects = current.running.system.world.objects ∧
      final.running.system.world.references = current.running.system.world.references ∧
      final.running.system.world.machine.heap = current.running.system.world.machine.heap ∧
      (∀ key, touches capability.transaction.writes key → final.running.system.world.machine.bindings key = capability.before key) ∧
      (∀ key, ¬ touches capability.transaction.writes key → final.running.system.world.machine.bindings key = current.running.system.world.machine.bindings key) := by
  obtain ⟨cut, actual⟩ := history wf run
  obtain ⟨final, path, formed, closed, objects, references, data, restored, frame⟩ := Evolution.complete_return
    certificate invariants layout capability captured wf.running actual quiet ordered required oldProvided runnable id fresh
  obtain ⟨lifted, members⟩ := lift_available path current.tier
  have finalEvidence : LocalTrust.Evidence body invariants current.tier (LocalTrust.Relevant final.admitted) := by
    rw [members]; exact cut.evidence
  exact ⟨⟨final, current.tier⟩, lifted, ⟨formed, finalEvidence⟩, closed, rfl, members,
    objects, references, data, restored, frame⟩

/-- The complete private abort path also preserves evidence without waiting
for running calls or changing any heap, object or admitted provider. -/
theorem complete_abort {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat)
    (held : List RollbackCapability) (s : World) (wf : WellFormed certificate invariants layout s)
    (id : Nat) (scope : Scope) (patch : Patch) (fresh : s.running.requests id = none)
    (scopeOk : ∀ edit ∈ patch, edit.key.scope = scope) :
    ∃ final, Evolution.Steps (Step certificate invariants layout held) 3 s
      [.switching (.invoke id scope), .switching (.response id false)] final ∧
      WellFormed certificate invariants layout final ∧ final.running.requests id = none ∧
      final.tier = s.tier ∧ final.running.system = s.running.system ∧ final.running.admitted = s.running.admitted := by
  obtain ⟨final, path, closed, system, members⟩ := Evolution.complete_abort
    certificate invariants layout held s.running wf.running id scope patch fresh scopeOk
  have lift {n before after trace}
      (run : Evolution.Steps (Evolution.PrivateStep certificate invariants layout held) n before trace after) :
      Evolution.Steps (Step certificate invariants layout held) n ⟨before, s.tier⟩ trace ⟨after, s.tier⟩ := by
    induction run with
    | nil => exact .nil _
    | @cons n before mid after event trace first rest ih =>
      exact .cons (.running ⟨before, s.tier⟩ ⟨mid, s.tier⟩ event first.actual first.members rfl) ih
  have lifted := lift path
  have formed := (history wf lifted.execution).1
  exact ⟨⟨final, s.tier⟩, lifted, formed, closed, rfl, system, members⟩

end Replacement.EvolutionTrust
