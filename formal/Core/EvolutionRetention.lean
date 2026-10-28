import Core.Evolution

namespace Replacement.Evolution

/-- Original cold code ownership: ordinary steps keep residency, loads add a
provider, and retirement removes only code absent from every held checkpoint.
These are transition forms, not a post-state safety assumption. -/
inductive ResidencyStep (held : List RollbackCapability) : (Provider → Prop) → (Provider → Prop) → Prop where
  | keep (resident : Provider → Prop) : ResidencyStep held resident resident
  | load (resident : Provider → Prop) (provider : Provider) :
      ResidencyStep held resident (fun p => resident p ∨ p = provider)
  | retire (resident : Provider → Prop) (provider : Provider) (unprotected : ¬ ProtectedCode held provider) :
      ResidencyStep held resident (fun p => resident p ∧ p ≠ provider)

theorem code_retention {held before after}
    (retained : ∀ provider, ProtectedCode held provider → before provider)
    (step : ResidencyStep held before after) :
    ∀ provider, ProtectedCode held provider → after provider := by
  cases step with
  | keep => exact retained
  | load provider => exact fun p owned => Or.inl (retained p owned)
  | retire provider unprotected =>
    intro p owned
    refine ⟨retained p owned, ?_⟩
    intro same
    subst p
    exact unprotected owned

/-- A real inverse publication already owns its saved code through the
restored bindings. That fact justifies its cold residency transition. -/
theorem primitive_ownership {held body s u event}
    (step : AdmissibleStep body s event u)
    (retained : ∀ provider, ProtectedCode held provider → u.resident provider) :
    ResidencyStep held s.resident u.resident := by
  cases step with
  | retire provider quiet => exact .retire _ provider (fun owned => (retained provider owned).2 rfl)
  | load provider => exact .load _ provider
  | begin | action | finish | publish => exact .keep _

theorem world_ownership {held body s u event}
    (step : Objects.Step body s event u)
    (retained : ∀ provider, ProtectedCode held provider → u.machine.resident provider) :
    ResidencyStep held s.machine.resident u.machine.resident := by
  cases step with
  | ordinary u event actual objects references borrowed => exact primitive_ownership actual retained
  | create | retain | release | remove => exact .keep _

theorem system_ownership {held body s u event}
    (step : Objects.SystemStep body s event u)
    (retained : ∀ provider, ProtectedCode held provider → u.world.machine.resident provider) :
    ResidencyStep held s.world.machine.resident u.world.machine.resident := by
  cases step with
  | world u event actual leases => exact world_ownership actual retained
  | lifecycle u event actual same => simpa [same] using ResidencyStep.keep (held := held) s.world.machine.resident

structure RetainedStep {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat)
    (held : List RollbackCapability) (s : Machine) (event : Option RunningObservation) (u : Machine) : Prop where
  actual : Step certificate invariants layout s event u
  reclaim : ResidencyStep held s.system.world.machine.resident u.system.world.machine.resident

theorem retained_history {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat) (held : List RollbackCapability)
    {s u : Machine} {trace : List RunningObservation}
    (wf : WellFormed certificate invariants layout s)
    (retained : ∀ provider, ProtectedCode held provider → s.system.world.machine.resident provider)
    (run : Execution (RetainedStep certificate invariants layout held) s trace u) :
    WellFormed certificate invariants layout u ∧
    (∀ provider, ProtectedCode held provider → u.system.world.machine.resident provider) ∧
    Execution (Step certificate invariants layout) s trace u := by
  induction run with
  | nil => exact ⟨wf, retained, .nil _⟩
  | cons first rest ih =>
    obtain ⟨final, codeHeld, history⟩ := ih (preservation wf first.actual)
      (code_retention retained first.reclaim)
    exact ⟨final, codeHeld, .cons first.actual history⟩

/-- Every held checkpoint captured from the initial running table is retained
through later code admission, object ownership work and switch episodes. -/
theorem captured_retention {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat)
    {s u : Machine} {trace : List RunningObservation} (capability : RollbackCapability)
    (captured : capability.before = s.system.world.machine.bindings)
    (wf : WellFormed certificate invariants layout s)
    (run : Execution (RetainedStep certificate invariants layout [capability]) s trace u) :
    WellFormed certificate invariants layout u ∧
    (∀ provider, ProtectedCode [capability] provider → u.system.world.machine.resident provider) ∧
    Execution (Step certificate invariants layout) s trace u := by
  apply retained_history certificate invariants layout [capability] wf ?_ run
  intro provider owned
  obtain ⟨saved, member, key, touched, bound⟩ := owned
  have same : saved = capability := by simpa using member
  subst saved
  rw [captured] at bound
  exact wf.system.1.1.1 key provider bound

theorem infinite_retention {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat)
    (held : List RollbackCapability) (states : Nat → Machine) (labels : Nat → Option RunningObservation)
    (initial : WellFormed certificate invariants layout (states 0))
    (retained : ∀ provider, ProtectedCode held provider → (states 0).system.world.machine.resident provider)
    (run : Run (RetainedStep certificate invariants layout held) states labels) :
    ∀ n, WellFormed certificate invariants layout (states n) ∧
      ∀ provider, ProtectedCode held provider → (states n).system.world.machine.resident provider := by
  intro n
  induction n with
  | zero => exact ⟨initial, retained⟩
  | succ n ih => exact ⟨preservation ih.1 (run n).actual, code_retention ih.2 (run n).reclaim⟩

/-- Private abort remains available in one step even while object operations
run. It does not change any running selection, ownership or ordinary data. -/
theorem abort_available {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat)
    (held : List RollbackCapability) (s : Machine) (wf : WellFormed certificate invariants layout s)
    (id : Nat) (request : SwitchRequest) (found : s.requests id = some request)
    (pending : request.outcome = none) :
    ∃ u, RetainedStep certificate invariants layout held s none u ∧ u.system = s.system ∧
      u.requests id = some { request with outcome := some false } := by
  have protocol := SwitchStep.abort (switches s) id request found pending
  obtain ⟨u, step, system, members, requests⟩ :=
    protocol_available certificate invariants layout s wf _ none protocol rfl
  refine ⟨u, ⟨step, ?_⟩, system, ?_⟩
  · rw [system]
    exact .keep _
  · rw [requests]
    simp [put]

/-- The inverse publication is characterized by saved values at touched keys
and framing everywhere else, including object entries born after capture. -/
theorem inverse_bindings (patch : Patch) (before current restored : Bindings)
    (changed : ∀ key, touches patch key → restored key = before key)
    (frame : ∀ key, ¬ touches patch key → restored key = current key) :
    restored = applyPatch (inversePatch patch before) current := by
  rw [inverse_is_undo]
  funext key
  by_cases touched : touches patch key
  · exact (changed key touched).trans (undo_restores patch before current key touched).symm
  · exact (frame key touched).trans (undo_frame patch before current key touched).symm

/-- A prepared retained return is an actual successful switch in the combined
machine, after an arbitrary mixed history. Its data, object population and
required newborn entries remain current. -/
theorem return_after_evolution {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat)
    {s u : Machine} {trace : List RunningObservation} (capability : RollbackCapability)
    (captured : capability.before = s.system.world.machine.bindings)
    (wf : WellFormed certificate invariants layout s)
    (run : Execution (RetainedStep certificate invariants layout [capability]) s trace u)
    (quiet : Quiescent u.system.world.machine capability.transaction.writes)
    (ordered : DependentsGone u.system.registry capability.transaction.writes)
    (required : List Key)
    (oldProvided : ∀ key ∈ required, touches capability.transaction.writes key → ∃ provider, capability.before key = some provider)
    (current : Runnable required u.system.world.machine.resident u.system.world.machine.bindings)
    (id : Nat) (request : SwitchRequest) (found : u.requests id = some request)
    (pending : request.outcome = none) (ready : request.remaining = [])
    (inverse : request.patch = inversePatch capability.transaction.writes capability.before) :
    ∃ next, RetainedStep certificate invariants layout [capability] u none next ∧
      WellFormed certificate invariants layout next ∧
      next.requests id = some { request with outcome := some true } ∧
      next.system.world.objects = u.system.world.objects ∧
      next.system.world.references = u.system.world.references ∧
      next.system.world.machine.heap = u.system.world.machine.heap ∧
      Runnable required next.system.world.machine.resident next.system.world.machine.bindings ∧
      (∀ key, touches capability.transaction.writes key → next.system.world.machine.bindings key = capability.before key) ∧
      (∀ key, ¬ touches capability.transaction.writes key → next.system.world.machine.bindings key = u.system.world.machine.bindings key) ∧
      next.admitted = u.admitted := by
  obtain ⟨final, retained, history⟩ := captured_retention certificate invariants layout capability captured wf run
  obtain ⟨target, actual, targetWF, calls, types, objects, references, data, runnable, restored, frame⟩ :=
    Objects.factory_return body u.system capability [capability] (by simp) final.system final.calls
      layout final.types retained quiet ordered required oldProvided current
  have scope : ScopeAdmitted certificate target.world.machine := by
    intro key provider bound
    by_cases touched : touches capability.transaction.writes key
    · apply wf.scope key provider
      rw [← captured, ← restored key touched]
      exact bound
    · apply final.scope key provider
      rw [← frame key touched]
      exact bound
  have published : ∀ key provider, target.world.machine.bindings key = some provider → u.admitted provider := by
    intro key provider bound
    by_cases touched : touches capability.transaction.writes key
    · apply history_members history provider
      apply wf.published key provider
      rw [← captured, ← restored key touched]
      exact bound
    · apply final.published key provider
      rw [← frame key touched]
      exact bound
  have bindings : target.world.machine.bindings = applyPatch request.patch u.system.world.machine.bindings := by
    rw [inverse]
    exact inverse_bindings _ _ _ _ restored frame
  have newborn : ∀ id descriptor, target.world.objects id = some descriptor → u.system.world.objects id = none → Objects.Fits layout id descriptor := by
    intro id descriptor present absent
    rw [objects, absent] at present
    contradiction
  obtain ⟨next, step, system, members, response⟩ := publication_available certificate invariants layout u target id request
    found pending ready actual bindings newborn scope published
  have codeHeld : ∀ provider, ProtectedCode [capability] provider → next.system.world.machine.resident provider := by
    intro provider owned
    obtain ⟨saved, member, key, touched, bound⟩ := owned
    have same : saved = capability := by simpa using member
    subst saved
    rw [system]
    exact targetWF.1.1.1 key provider ((restored key touched).trans bound)
  exact ⟨next, ⟨step, system_ownership (system_step step) codeHeld⟩,
    preservation final step, response, system ▸ objects, system ▸ references, system ▸ data,
    system ▸ runnable, system ▸ restored, system ▸ frame, members⟩

end Replacement.Evolution
