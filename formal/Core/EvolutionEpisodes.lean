import Core.EvolutionProgress

namespace Replacement.Evolution

theorem execution_append {S E : Type} {step : S → Option E → S → Prop} {s mid u first second}
    (left : Execution step s first mid) (right : Execution step mid second u) :
    Execution step s (first ++ second) u := by
  induction left with
  | nil => simpa using right
  | cons head tail ih => simpa [List.append_assoc] using Execution.cons head (ih right)

/-- Availability annotations are proved for a constructed history. They are
not checks performed on an ordinary call or assumptions about a future heap. -/
structure AvailableStep {body : Body} (certificate : ScopeCertificate body) (invariants : RepresentationInvariants)
    (layout : Provider → Entry → Nat) (held : List RollbackCapability) (required : List Key)
    (s : Machine) (event : Option RunningObservation) (u : Machine) : Prop where
  actual : RetainedStep certificate invariants layout held s event u
  before : Runnable required s.system.world.machine.resident s.system.world.machine.bindings
  after : Runnable required u.system.world.machine.resident u.system.world.machine.bindings
  members : u.admitted = s.admitted

theorem private_available {body certificate invariants layout held required n s u trace}
    (current : Runnable required s.system.world.machine.resident s.system.world.machine.bindings)
    (run : Steps (@PrivateStep body certificate invariants layout held) n s trace u) :
    Steps (AvailableStep certificate invariants layout held required) n s trace u := by
  induction run with
  | nil => exact .nil _
  | @cons n before mid after event trace first rest ih =>
    have next : Runnable required mid.system.world.machine.resident mid.system.world.machine.bindings := by rw [first.system]; exact current
    exact .cons ⟨first.actual, current, next, first.members⟩ (ih next)

theorem inverse_scope (capability : RollbackCapability) :
    ∀ edit ∈ inversePatch capability.transaction.writes capability.before, edit.key.scope = capability.transaction.scope := by
  intro edit member
  obtain ⟨old, included, same⟩ := inverse_keys capability.transaction.writes capability.before edit member
  exact (congrArg Key.scope same).trans (capability.scopeOk old included)

/-- A whole retained-return episode, not an assumed ready request. After the
publication boundary it takes one invocation, one step per inverse edit, one
commit and one response. Every intermediate state keeps required code runnable. -/
theorem complete_return {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat)
    {s current : Machine} {trace : List RunningObservation} (capability : RollbackCapability)
    (captured : capability.before = s.system.world.machine.bindings)
    (wf : WellFormed certificate invariants layout s)
    (run : Execution (RetainedStep certificate invariants layout [capability]) s trace current)
    (quiet : Quiescent current.system.world.machine capability.transaction.writes)
    (ordered : DependentsGone current.system.registry capability.transaction.writes)
    (required : List Key)
    (oldProvided : ∀ key ∈ required, touches capability.transaction.writes key → ∃ provider, capability.before key = some provider)
    (runnable : Runnable required current.system.world.machine.resident current.system.world.machine.bindings)
    (id : Nat) (fresh : current.requests id = none) :
    ∃ final, Steps (AvailableStep certificate invariants layout [capability] required)
      ((inversePatch capability.transaction.writes capability.before).length + 3) current
      [.switching (.invoke id capability.transaction.scope), .switching (.response id true)] final ∧
      WellFormed certificate invariants layout final ∧ final.requests id = none ∧
      final.system.world.objects = current.system.world.objects ∧
      final.system.world.references = current.system.world.references ∧
      final.system.world.machine.heap = current.system.world.machine.heap ∧
      (∀ key, touches capability.transaction.writes key → final.system.world.machine.bindings key = capability.before key) ∧
      (∀ key, ¬ touches capability.transaction.writes key → final.system.world.machine.bindings key = current.system.world.machine.bindings key) := by
  let patch := inversePatch capability.transaction.writes capability.before
  let request := invocation capability.transaction.scope patch (inverse_scope capability)
  let invoked := requestOnly current (put current.requests id (some request))
  have cut := (captured_retention certificate invariants layout capability captured wf run).1
  have invoke := invoke_available certificate invariants layout [capability] current cut id
    capability.transaction.scope patch fresh (inverse_scope capability)
  have invokedWF := preservation cut invoke.actual.actual
  have invokedRunnable : Runnable required invoked.system.world.machine.resident invoked.system.world.machine.bindings := runnable
  obtain ⟨ready, preparations, found, system, members, frame⟩ :=
    preparation_completes certificate invariants layout [capability] invoked invokedWF id request
      (by simp [invoked, requestOnly, put]) rfl
  have same : ready.system = current.system := system
  have preparedRun : Execution (RetainedStep certificate invariants layout [capability]) current
      [.switching (.invoke id capability.transaction.scope)] ready :=
    .cons invoke.actual (preparations.weaken (fun _ _ _ step => step.actual)).execution
  have mixed := execution_append run preparedRun
  have readyQuiet : Quiescent ready.system.world.machine capability.transaction.writes := by rw [same]; exact quiet
  have readyOrdered : DependentsGone ready.system.registry capability.transaction.writes := by rw [same]; exact ordered
  have readyRunnable : Runnable required ready.system.world.machine.resident ready.system.world.machine.bindings := by rw [same]; exact runnable
  obtain ⟨committed, commit, committedWF, outcome, objects, references, data, committedRunnable, restored, untouched, committedMembers⟩ :=
    return_after_evolution certificate invariants layout capability captured wf mixed readyQuiet readyOrdered required
      oldProvided readyRunnable id { request with remaining := [] } found rfl rfl rfl
  let response := requestOnly committed (put committed.requests id none)
  have respond := respond_available certificate invariants layout [capability] committed committedWF id
    { request with remaining := [], outcome := some true } true outcome rfl
  have responseRunnable : Runnable required response.system.world.machine.resident response.system.world.machine.bindings := committedRunnable
  have invokeSafe : AvailableStep certificate invariants layout [capability] required current
      (some (.switching (.invoke id capability.transaction.scope))) invoked := ⟨invoke.actual, runnable, invokedRunnable, rfl⟩
  have invocationPath : Steps (AvailableStep certificate invariants layout [capability] required) 1 current
      [.switching (.invoke id capability.transaction.scope)] invoked := .cons invokeSafe (.nil _)
  have preparationPath := private_available invokedRunnable preparations
  have commitSafe : AvailableStep certificate invariants layout [capability] required ready none committed :=
    ⟨commit, readyRunnable, committedRunnable, committedMembers⟩
  have commitPath : Steps (AvailableStep certificate invariants layout [capability] required) 1 ready [] committed :=
    .cons commitSafe (.nil _)
  have respondSafe : AvailableStep certificate invariants layout [capability] required committed
      (some (.switching (.response id true))) response := ⟨respond.actual, committedRunnable, responseRunnable, rfl⟩
  have responsePath : Steps (AvailableStep certificate invariants layout [capability] required) 1 committed
      [.switching (.response id true)] response := .cons respondSafe (.nil _)
  have path := ((invocationPath.append preparationPath).append commitPath).append responsePath
  rw [same] at objects references data untouched
  refine ⟨response, ?_, preservation committedWF respond.actual.actual, ?_, objects, references, data, restored, untouched⟩
  · have count : 1 + request.remaining.length + 1 + 1 = patch.length + 3 := by
      change 1 + patch.length + 1 + 1 = patch.length + 3
      omega
    rw [count] at path
    simpa [patch] using path
  · simp [response, requestOnly, put]

/-- Abort is a complete request/response episode even while operations run;
it never waits for publication quiescence or changes running state. -/
theorem complete_abort {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat)
    (held : List RollbackCapability) (s : Machine) (wf : WellFormed certificate invariants layout s)
    (id : Nat) (scope : Scope) (patch : Patch) (fresh : s.requests id = none)
    (scopeOk : ∀ edit ∈ patch, edit.key.scope = scope) :
    ∃ final, Steps (PrivateStep certificate invariants layout held) 3 s
      [.switching (.invoke id scope), .switching (.response id false)] final ∧
      final.requests id = none ∧ final.system = s.system ∧ final.admitted = s.admitted := by
  let request := invocation scope patch scopeOk
  let invoked := requestOnly s (put s.requests id (some request))
  have invoke := invoke_available certificate invariants layout held s wf id scope patch fresh scopeOk
  have invokedWF := preservation wf invoke.actual.actual
  let aborted := requestOnly invoked (put invoked.requests id (some { request with outcome := some false }))
  have abort : PrivateStep certificate invariants layout held invoked none aborted :=
    private_protocol certificate invariants layout held invoked invokedWF (put invoked.requests id (some { request with outcome := some false })) none
      (SwitchStep.abort (switches invoked) id request (by simp [invoked, requestOnly, switches, put]) rfl)
  have abortedWF := preservation invokedWF abort.actual.actual
  let final := requestOnly aborted (put aborted.requests id none)
  have respond := respond_available certificate invariants layout held aborted abortedWF id
    { request with outcome := some false } false (by simp [aborted, requestOnly, put]) rfl
  have first : Steps (PrivateStep certificate invariants layout held) 1 s [.switching (.invoke id scope)] invoked :=
    .cons invoke (.nil _)
  have second : Steps (PrivateStep certificate invariants layout held) 1 invoked [] aborted := .cons abort (.nil _)
  have third : Steps (PrivateStep certificate invariants layout held) 1 aborted [.switching (.response id false)] final :=
    .cons respond (.nil _)
  exact ⟨final, (first.append second).append third, by simp [final, requestOnly, put], rfl, rfl⟩

end Replacement.Evolution
