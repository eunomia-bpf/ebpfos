import Core.Availability
import Core.Staged

namespace Replacement

/-- A cold snapshot of affected bindings. Only programs named by touched keys
are retained, not every program in the running system. -/
structure RollbackCapability where
  transaction : Transaction
  before : Bindings
  scopeOk : Scoped transaction
  objects : ObjectBound transaction.writes

structure CapabilityState where
  machine : State
  held : List RollbackCapability

def ProtectedCode (held : List RollbackCapability) (p : Provider) : Prop :=
  ∃ capability ∈ held, ∃ key, touches capability.transaction.writes key ∧ capability.before key = some p

def CapabilitiesValid (s : CapabilityState) : Prop :=
  ∀ p, ProtectedCode s.held p → s.machine.resident p

def CapabilityWellFormed (s : CapabilityState) : Prop := WellFormed s.machine ∧ CapabilitiesValid s

/-- Checkpoint capture/retirement is cold ownership bookkeeping. Ordinary
operations keep their original direct-memory steps. -/
inductive CapabilityStep (body : Body) : CapabilityState → Option Event → CapabilityState → Prop where
  | operation (s u : CapabilityState) (event : Event)
      (actual : AdmissibleStep body s.machine (some event) u.machine) (same : u.held = s.held) :
      CapabilityStep body s (some event) u
  | publish (s : CapabilityState) (transaction : Transaction)
      (actual : AdmissibleStep body s.machine none
        { s.machine with bindings := applyPatch transaction.writes s.machine.bindings }) :
      CapabilityStep body s none
        ⟨{ s.machine with bindings := applyPatch transaction.writes s.machine.bindings }, s.held⟩
  | load (s : CapabilityState) (p : Provider) :
      CapabilityStep body s none ⟨{ s.machine with resident := fun q => s.machine.resident q ∨ q = p }, s.held⟩
  | retire (s : CapabilityState) (p : Provider) (quiet : Unreferenced s.machine p)
      (unprotected : ¬ ProtectedCode s.held p) :
      CapabilityStep body s none ⟨{ s.machine with resident := fun q => s.machine.resident q ∧ q ≠ p }, s.held⟩
  | capture (s : CapabilityState) (transaction : Transaction) (scopeOk : Scoped transaction)
      (objects : ObjectBound transaction.writes) :
      CapabilityStep body s none
        ⟨s.machine, ⟨transaction, s.machine.bindings, scopeOk, objects⟩ :: s.held⟩
  | release (s : CapabilityState) (kept : List RollbackCapability)
      (subset : ∀ capability ∈ kept, capability ∈ s.held) :
      CapabilityStep body s none ⟨s.machine, kept⟩

theorem capability_actual_step {body : Body} {s u : CapabilityState} {event : Option Event}
    (wf : CapabilityWellFormed s) (step : CapabilityStep body s event u) :
    AdmissibleStep body s.machine event u.machine := by
  cases step with
  | operation u event actual same => exact actual
  | publish transaction actual => exact actual
  | load p => exact .load s.machine p
  | retire p quiet unprotected => exact .retire s.machine p quiet
  | capture transaction scopeOk objects => exact admissible_stutter body s.machine wf.1
  | release kept subset => exact admissible_stutter body s.machine wf.1

theorem operation_resident_unchanged {body : Body} {s u : State} {event : Event}
    (step : AdmissibleStep body s (some event) u) : u.resident = s.resident := by
  cases step <;> rfl

/-- Holding a rollback checkpoint prevents code reclamation until the caller
releases it. This derives the retention premise of rollback_available. -/
theorem capability_preservation {body : Body} {s u : CapabilityState} {event : Option Event}
    (wf : CapabilityWellFormed s) (step : CapabilityStep body s event u) : CapabilityWellFormed u := by
  have actual := capability_actual_step wf step
  refine ⟨preservation wf.1 actual, ?_⟩
  cases step with
  | operation u event actual same =>
    have unchanged := operation_resident_unchanged actual
    intro p heldProof
    rw [unchanged]
    exact wf.2 p (by simpa [same] using heldProof)
  | publish transaction actual => exact wf.2
  | load p => exact fun q heldProof => Or.inl (wf.2 q heldProof)
  | retire p quiet unprotected =>
    intro q heldProof
    refine ⟨wf.2 q heldProof, ?_⟩
    intro same
    subst q
    exact unprotected heldProof
  | capture transaction scopeOk objects =>
    intro p heldProof
    obtain ⟨capability, member, key, touched, bound⟩ := heldProof
    rcases List.mem_cons.mp member with same | old
    · subst capability
      exact wf.1.1 key p bound
    · exact wf.2 p ⟨capability, old, key, touched, bound⟩
  | release kept subset =>
    intro p heldProof
    obtain ⟨capability, member, key, touched, bound⟩ := heldProof
    exact wf.2 p ⟨capability, subset capability member, key, touched, bound⟩

theorem capability_execution {body : Body} {s u : CapabilityState} {trace : List Event}
    (wf : CapabilityWellFormed s) (run : Execution (CapabilityStep body) s trace u) :
    CapabilityWellFormed u ∧ Execution (AdmissibleStep body) s.machine trace u.machine := by
  induction run with
  | nil => exact ⟨wf, .nil _⟩
  | cons first rest ih =>
    have next := capability_preservation wf first
    obtain ⟨final, tail⟩ := ih next
    exact ⟨final, .cons (capability_actual_step wf first) tail⟩

/-- A held checkpoint is available after any allowed intervening history,
once affected operations reach boundaries. Data and unrelated bindings stay
current; no code reload or ordinary-call check is introduced. -/
theorem retained_return_available {body : Body} (s : CapabilityState) (capability : RollbackCapability)
    (wf : CapabilityWellFormed s) (held : capability ∈ s.held)
    (quiet : Quiescent s.machine capability.transaction.writes) :
    ∃ u, CapabilityStep body s none u ∧ u.machine.heap = s.machine.heap ∧
      (∀ key, touches capability.transaction.writes key → u.machine.bindings key = capability.before key) ∧
      (∀ key, ¬ touches capability.transaction.writes key → u.machine.bindings key = s.machine.bindings key) := by
  have retained : ∀ key, touches capability.transaction.writes key → ∀ p,
      capability.before key = some p → s.machine.resident p := by
    intro key touched p bound
    exact wf.2 p ⟨capability, held, key, touched, bound⟩
  have restore := rollback_available (body := body) s.machine capability.transaction capability.before wf.1
    capability.scopeOk capability.objects quiet retained
  let reverse : Transaction := ⟨capability.transaction.scope, [], capability.before,
    inversePatch capability.transaction.writes capability.before⟩
  let next : CapabilityState :=
    ⟨{ s.machine with bindings := applyPatch reverse.writes s.machine.bindings }, s.held⟩
  refine ⟨next, ?_, rfl, ?_, ?_⟩
  · exact .publish s reverse (by simpa [reverse, rollbackBindings, inverse_is_undo] using restore)
  · intro key touched
    simpa [next, reverse, inverse_is_undo] using
      undo_restores capability.transaction.writes capability.before s.machine.bindings key touched
  · intro key untouched
    simpa [next, reverse, inverse_is_undo] using
      undo_frame capability.transaction.writes capability.before s.machine.bindings key untouched

end Replacement

namespace Replacement

/-- The retention condition is necessary: a verifier-consistent publication
cannot restore a binding whose program is no longer resident. -/
theorem unretained_return_impossible {body : Body} (s : State) (before : Bindings)
    (wf : WellFormed s) (key : Key) (p : Provider) (bound : before key = some p)
    (gone : ¬ s.resident p) : ¬ AdmissibleStep body s none { s with bindings := before } := by
  intro step
  have restored := preservation wf step
  exact gone (restored.1 key p bound)

/-- Availability survives any intervening allowed history while the checkpoint
is held; the caller supplies boundary quiescence, not a guessed inverse law. -/
theorem return_after_history {body : Body} {s u : CapabilityState} {trace : List Event}
    (wf : CapabilityWellFormed s) (run : Execution (CapabilityStep body) s trace u)
    (capability : RollbackCapability) (held : capability ∈ u.held)
    (quiet : Quiescent u.machine capability.transaction.writes) :
    ∃ next, CapabilityStep body u none next ∧ next.machine.heap = u.machine.heap ∧
      (∀ key, touches capability.transaction.writes key → next.machine.bindings key = capability.before key) ∧
      (∀ key, ¬ touches capability.transaction.writes key → next.machine.bindings key = u.machine.bindings key) :=
  retained_return_available u capability (capability_execution wf run).1 held quiet

end Replacement

namespace Replacement

/-- Returning a held complete checkpoint leaves every required entry runnable,
including unrelated entries that have legitimately changed in the meantime. -/
theorem retained_return_runnable {body : Body} (s : CapabilityState) (capability : RollbackCapability)
    (wf : CapabilityWellFormed s) (held : capability ∈ s.held)
    (quiet : Quiescent s.machine capability.transaction.writes) (required : List Key)
    (oldProvided : ∀ key ∈ required, touches capability.transaction.writes key → ∃ p, capability.before key = some p)
    (current : Runnable required s.machine.resident s.machine.bindings) :
    ∃ u, CapabilityStep body s none u ∧ u.machine.heap = s.machine.heap ∧
      Runnable required u.machine.resident u.machine.bindings := by
  obtain ⟨u, step, data, restored, frame⟩ := retained_return_available s capability wf held quiet
  have next := capability_preservation wf step
  refine ⟨u, step, data, ?_⟩
  intro key member
  by_cases touched : touches capability.transaction.writes key
  · obtain ⟨p, bound⟩ := oldProvided key member touched
    have target := (restored key touched).trans bound
    exact ⟨p, target, next.1.1 key p target⟩
  · obtain ⟨p, bound, resident⟩ := current key member
    have target := (frame key touched).trans bound
    exact ⟨p, target, next.1.1 key p target⟩

end Replacement

namespace Replacement

/-- Return in the coupled dependency/thread system. Existing consumers must
release affected dependencies; the inverse touches no additional key. -/
theorem retained_system_return {body : Body} (s : SystemState) (capability : RollbackCapability)
    (held : List RollbackCapability) (member : capability ∈ held)
    (wf : SystemWellFormed s) (valid : CapabilitiesValid ⟨s.machine, held⟩)
    (quiet : Quiescent s.machine capability.transaction.writes)
    (ordered : DependentsGone s.registry capability.transaction.writes) :
    ∃ u, SystemStep body s none u ∧ SystemWellFormed u ∧ u.machine.heap = s.machine.heap ∧
      (∀ key, touches capability.transaction.writes key → u.machine.bindings key = capability.before key) ∧
      (∀ key, ¬ touches capability.transaction.writes key → u.machine.bindings key = s.machine.bindings key) := by
  let patch := inversePatch capability.transaction.writes capability.before
  let machine := rollbackBindings s.machine capability.transaction.writes capability.before
  let registry := { s.registry with bindings := applyPatch patch s.registry.bindings }
  have same : machine.bindings = registry.bindings := by
    simp only [machine, registry, rollbackBindings, patch, inverse_is_undo, s.shared]
  let u : SystemState := ⟨machine, registry, same⟩
  have retained : ∀ key, touches capability.transaction.writes key → ∀ p,
      capability.before key = some p → s.machine.resident p := by
    intro key touched p bound
    exact valid p ⟨capability, member, key, touched, bound⟩
  have actual := rollback_available (body := body) s.machine capability.transaction capability.before wf.1
    capability.scopeOk capability.objects quiet retained
  have inverseOrdered : DependentsGone s.registry patch := by
    intro i lease found phase e declared touched
    obtain ⟨edit, contains, key⟩ := touched
    obtain ⟨original, originalMember, sameKey⟩ := inverse_keys capability.transaction.writes capability.before edit contains
    exact ordered i lease found phase e declared ⟨original, originalMember, sameKey.symm.trans key⟩
  have lifecycle := RegistryStep.publish s.registry patch inverseOrdered
  refine ⟨u, .link s u actual lifecycle,
    ⟨preservation wf.1 actual, registry_preservation wf.2 lifecycle⟩, rfl, ?_, ?_⟩
  · intro key touched
    exact undo_restores _ _ _ key touched
  · intro key untouched
    exact undo_frame _ _ _ key untouched

end Replacement
