import Core.EvolutionRetention

namespace Replacement.Evolution

/-- Counted observable histories are mathematical witnesses, not counters
inserted into ordinary execution. Silent preparation steps still count. -/
inductive Steps {S E : Type} (step : S → Option E → S → Prop) : Nat → S → List E → S → Prop where
  | nil (s : S) : Steps step 0 s [] s
  | cons {n s mid u event trace} : step s event mid → Steps step n mid trace u →
      Steps step (n + 1) s (event.toList ++ trace) u

theorem Steps.execution {S E : Type} {step : S → Option E → S → Prop} {n s u trace}
    (run : Steps step n s trace u) : Execution step s trace u := by
  induction run with
  | nil => exact .nil _
  | cons first rest ih => exact .cons first ih

theorem Steps.append {S E : Type} {step : S → Option E → S → Prop} {n m s mid u first second}
    (left : Steps step n s first mid) (right : Steps step m mid second u) :
    Steps step (n + m) s (first ++ second) u := by
  induction left with
  | nil => simpa using right
  | cons head tail ih => simpa [Nat.add_assoc, Nat.add_comm, Nat.add_left_comm, List.append_assoc] using Steps.cons head (ih right)

theorem Steps.weaken {S E : Type} {first second : S → Option E → S → Prop} {n s u trace}
    (convert : ∀ s event u, first s event u → second s event u)
    (run : Steps first n s trace u) : Steps second n s trace u := by
  induction run with
  | nil => exact .nil _
  | cons head tail ih => exact .cons (convert _ _ _ head) ih

def requestOnly (s : Machine) (requests : Nat → Option SwitchRequest) : Machine := { s with requests := requests }

/-- Private work changes neither the running system nor its admitted family. -/
structure PrivateStep {body : Body} (certificate : ScopeCertificate body) (invariants : RepresentationInvariants)
    (layout : Provider → Entry → Nat) (held : List RollbackCapability)
    (s : Machine) (event : Option RunningObservation) (u : Machine) : Prop where
  actual : RetainedStep certificate invariants layout held s event u
  system : u.system = s.system
  members : u.admitted = s.admitted

theorem private_protocol {body : Body} (certificate : ScopeCertificate body) (invariants : RepresentationInvariants)
    (layout : Provider → Entry → Nat) (held : List RollbackCapability) (s : Machine)
    (wf : WellFormed certificate invariants layout s) (requests : Nat → Option SwitchRequest)
    (event : Option SwitchObservation)
    (actual : SwitchStep (switches s) event (switches (requestOnly s requests))) :
    PrivateStep certificate invariants layout held s (event.map RunningObservation.switching) (requestOnly s requests) := by
  obtain ⟨u, step, system, members, sameRequests⟩ := protocol_available certificate invariants layout s wf _ event actual rfl
  have same : u = requestOnly s requests := by
    cases u with | mk us ur ua => simp_all [requestOnly, switches]
  subst u
  exact ⟨⟨step, .keep _⟩, rfl, rfl⟩

theorem private_system {body certificate invariants layout held n s u trace}
    (run : Steps (@PrivateStep body certificate invariants layout held) n s trace u) :
    u.system = s.system ∧ u.admitted = s.admitted := by
  induction run with
  | nil => exact ⟨rfl, rfl⟩
  | cons first rest ih => exact ⟨ih.1.trans first.system, ih.2.trans first.members⟩

theorem private_runnable {body certificate invariants layout held n s u trace required}
    (current : Runnable required s.system.world.machine.resident s.system.world.machine.bindings)
    (run : Steps (@PrivateStep body certificate invariants layout held) n s trace u) :
    Runnable required u.system.world.machine.resident u.system.world.machine.bindings := by
  rw [(private_system run).1]
  exact current

def invocation (scope : Scope) (patch : Patch) (scopeOk : ∀ edit ∈ patch, edit.key.scope = scope) : SwitchRequest :=
  ⟨scope, patch, patch, none, scopeOk⟩

theorem invoke_available {body : Body} (certificate : ScopeCertificate body) (invariants : RepresentationInvariants)
    (layout : Provider → Entry → Nat) (held : List RollbackCapability) (s : Machine)
    (wf : WellFormed certificate invariants layout s) (id : Nat) (scope : Scope) (patch : Patch)
    (fresh : s.requests id = none) (scopeOk : ∀ edit ∈ patch, edit.key.scope = scope) :
    PrivateStep certificate invariants layout held s (some (.switching (.invoke id scope)))
      (requestOnly s (put s.requests id (some (invocation scope patch scopeOk)))) :=
  private_protocol certificate invariants layout held s wf (put s.requests id (some (invocation scope patch scopeOk))) (some (.invoke id scope)) (SwitchStep.invoke (switches s) id scope patch fresh scopeOk)

theorem respond_available {body : Body} (certificate : ScopeCertificate body) (invariants : RepresentationInvariants)
    (layout : Provider → Entry → Nat) (held : List RollbackCapability) (s : Machine)
    (wf : WellFormed certificate invariants layout s) (id : Nat) (request : SwitchRequest) (outcome : Bool)
    (found : s.requests id = some request) (done : request.outcome = some outcome) :
    PrivateStep certificate invariants layout held s (some (.switching (.response id outcome)))
      (requestOnly s (put s.requests id none)) :=
  private_protocol certificate invariants layout held s wf (put s.requests id none) (some (.response id outcome)) (SwitchStep.respond (switches s) id request outcome found done)

/-- Preparation in the joined machine takes exactly the remaining edit count.
Every intermediate step preserves the actual system and old entry availability;
operations need not have reached their publication boundary yet. -/
theorem preparation_completes {body : Body} (certificate : ScopeCertificate body) (invariants : RepresentationInvariants)
    (layout : Provider → Entry → Nat) (held : List RollbackCapability) (s : Machine)
    (wf : WellFormed certificate invariants layout s) (id : Nat) (request : SwitchRequest)
    (found : s.requests id = some request) (pending : request.outcome = none) :
    ∃ u, Steps (PrivateStep certificate invariants layout held) request.remaining.length s [] u ∧
      u.requests id = some { request with remaining := [] } ∧
      u.system = s.system ∧ u.admitted = s.admitted ∧
      ∀ other, other ≠ id → u.requests other = s.requests other := by
  generalize remaining : request.remaining = edits
  induction edits generalizing s request with
  | nil =>
    refine ⟨s, .nil _, ?_, rfl, rfl, fun _ _ => rfl⟩
    have same : { request with remaining := [] } = request := by
      cases request; simp_all
    rw [same]; exact found
  | cons edit rest ih =>
    let nextRequest := { request with remaining := rest }
    let mid := requestOnly s (put s.requests id (some nextRequest))
    have first : PrivateStep certificate invariants layout held s none mid :=
      private_protocol certificate invariants layout held s wf (put s.requests id (some nextRequest)) none
        (SwitchStep.prepare (switches s) id request edit rest found pending remaining)
    have nextWF := preservation wf first.actual.actual
    obtain ⟨u, tail, ready, system, members, frame⟩ := ih mid nextWF nextRequest (by simp [mid, requestOnly, put]) pending rfl
    refine ⟨u, .cons first tail, ready, system.trans first.system, members.trans first.members, ?_⟩
    intro other different
    rw [frame other different]
    simp [mid, requestOnly, put, different]

/-- Work scheduled for one already-invoked episode. Fresh invocation starts
a new episode after response; unrelated threads are not controller work. -/
inductive WorkStep {body : Body} (certificate : ScopeCertificate body) (invariants : RepresentationInvariants)
    (layout : Provider → Entry → Nat) (held : List RollbackCapability) (id : Nat) :
    Machine → Option RunningObservation → Machine → Prop where
  | prepare (s u : Machine) (request : SwitchRequest) (edit : Edit) (rest : Patch)
      (found : s.requests id = some request) (pending : request.outcome = none)
      (remaining : request.remaining = edit :: rest)
      (target : u.requests id = some { request with remaining := rest })
      (actual : RetainedStep certificate invariants layout held s none u) :
      WorkStep certificate invariants layout held id s none u
  | commit (s u : Machine) (request : SwitchRequest)
      (found : s.requests id = some request) (pending : request.outcome = none)
      (ready : request.remaining = [])
      (target : u.requests id = some { request with outcome := some true })
      (actual : RetainedStep certificate invariants layout held s none u) :
      WorkStep certificate invariants layout held id s none u
  | abort (s u : Machine) (request : SwitchRequest)
      (found : s.requests id = some request) (pending : request.outcome = none)
      (target : u.requests id = some { request with outcome := some false })
      (actual : RetainedStep certificate invariants layout held s none u) :
      WorkStep certificate invariants layout held id s none u
  | respond (s u : Machine) (request : SwitchRequest) (outcome : Bool)
      (found : s.requests id = some request) (done : request.outcome = some outcome)
      (target : u.requests id = none)
      (actual : RetainedStep certificate invariants layout held s (some (.switching (.response id outcome))) u) :
      WorkStep certificate invariants layout held id s (some (.switching (.response id outcome))) u

def workFuel (s : Machine) (id : Nat) : Nat :=
  match s.requests id with
  | none => 0
  | some request => match request.outcome with
    | none => request.remaining.length + 2
    | some _ => 1

theorem work_decreases {body certificate invariants layout held id s u event}
    (step : @WorkStep body certificate invariants layout held id s event u) :
    workFuel u id < workFuel s id := by
  cases step with
  | prepare u request edit rest found pending remaining target actual =>
    simp [workFuel, found, target, pending, remaining]
  | commit u request found pending ready target actual => simp [workFuel, found, target, pending, ready]
  | abort u request found pending target actual => simp [workFuel, found, target, pending]
  | respond u request outcome found done target actual => simp [workFuel, found, target, done]

/-- Every scheduled work history of one episode is bounded, including early
abort. This is not a bound on scheduler stutters or waits for quiescence. -/
theorem work_bound {body certificate invariants layout held id n s u trace}
    (run : Steps (@WorkStep body certificate invariants layout held id) n s trace u) :
    n ≤ workFuel s id := by
  induction run with
  | nil => exact Nat.zero_le _
  | cons first rest ih =>
    exact Nat.le_trans (Nat.succ_le_succ ih) (Nat.succ_le_of_lt (work_decreases first))

theorem work_actual {body certificate invariants layout held id s u event}
    (step : @WorkStep body certificate invariants layout held id s event u) :
    RetainedStep certificate invariants layout held s event u := by
  cases step <;> assumption

end Replacement.Evolution
