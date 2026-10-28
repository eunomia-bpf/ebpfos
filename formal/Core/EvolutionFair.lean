import Core.EvolutionProgress
import Core.FairProgress

namespace Replacement.Evolution

/-- One already-invoked episode interleaved with actual foreign work. Foreign
steps preserve only this request, not the whole machine. This stream tracks
one episode; identifier reuse starts a separate stream after its response. -/
inductive EpisodeStep {body : Body} (certificate : ScopeCertificate body) (invariants : RepresentationInvariants)
    (layout : Provider → Entry → Nat) (held : List RollbackCapability) (id : Nat) :
    Machine → Option RunningObservation → Machine → Prop where
  | work {s u event} (actual : WorkStep certificate invariants layout held id s event u) :
      EpisodeStep certificate invariants layout held id s event u
  | foreign {s u event} (actual : RetainedStep certificate invariants layout held s event u)
      (request : u.requests id = s.requests id) : EpisodeStep certificate invariants layout held id s event u

theorem episode_actual {body certificate invariants layout held id s u event}
    (step : @EpisodeStep body certificate invariants layout held id s event u) :
    RetainedStep certificate invariants layout held s event u := by
  cases step with
  | work actual => exact work_actual actual
  | foreign actual => exact actual

theorem episode_nonincrease {body certificate invariants layout held id s u event}
    (step : @EpisodeStep body certificate invariants layout held id s event u) :
    workFuel u id ≤ workFuel s id := by
  cases step with
  | work actual => exact Nat.le_of_lt (work_decreases actual)
  | foreign actual same => simp [workFuel, same]

theorem fuel_zero (s : Machine) (id : Nat) : workFuel s id = 0 ↔ s.requests id = none := by
  cases found : s.requests id with
  | none => simp [workFuel, found]
  | some request => cases outcome : request.outcome <;> simp [workFuel, found, outcome]

/-- Work is enabled for every outstanding request: private abort is available
while calls run, and a completed decision can respond. Commit need not be
enabled for this disjunctive completion guarantee. -/
theorem work_enabled {body : Body} (certificate : ScopeCertificate body) (invariants : RepresentationInvariants)
    (layout : Provider → Entry → Nat) (held : List RollbackCapability) (s : Machine)
    (wf : WellFormed certificate invariants layout s) (id : Nat) (outstanding : s.requests id ≠ none) :
    ∃ event u, WorkStep certificate invariants layout held id s event u := by
  cases found : s.requests id with
  | none => exact False.elim (outstanding found)
  | some request =>
    cases outcome : request.outcome with
    | none =>
      let u := requestOnly s (put s.requests id (some { request with outcome := some false }))
      have actual := private_protocol certificate invariants layout held s wf
        (put s.requests id (some { request with outcome := some false })) none
        (SwitchStep.abort (switches s) id request found outcome)
      exact ⟨none, u, .abort s u request found outcome (by simp [u, requestOnly, put]) actual.actual⟩
    | some decision =>
      let u := requestOnly s (put s.requests id none)
      have actual := respond_available certificate invariants layout held s wf id request decision found outcome
      exact ⟨some (.switching (.response id decision)), u,
        .respond s u request decision found outcome (by simp [u, requestOnly, put]) actual.actual⟩

def Productive {body : Body} (certificate : ScopeCertificate body) (invariants : RepresentationInvariants)
    (layout : Provider → Entry → Nat) (held : List RollbackCapability) (id : Nat)
    (states : Nat → Machine) (labels : Nat → Option RunningObservation) (time : Nat) : Prop :=
  WorkStep certificate invariants layout held id (states time) (labels time) (states (time + 1))

theorem fair_completion {body certificate invariants layout held id}
    (states : Nat → Machine) (labels : Nat → Option RunningObservation)
    (run : Run (@EpisodeStep body certificate invariants layout held id) states labels)
    (fair : FairProgress.WeaklyFair (fun n => workFuel (states n) id)
      (Productive certificate invariants layout held id states labels)) :
    ∃ time, (states time).requests id = none := by
  obtain ⟨time, zero⟩ := FairProgress.eventually_zero (fun n => workFuel (states n) id)
    (Productive certificate invariants layout held id states labels)
    (fun n => episode_nonincrease (run n)) (fun _ step => work_decreases step) fair
  exact ⟨time, (fuel_zero _ _).mp zero⟩

theorem bounded_completion {body certificate invariants layout held id}
    (states : Nat → Machine) (labels : Nat → Option RunningObservation) (gap : Nat)
    (run : Run (@EpisodeStep body certificate invariants layout held id) states labels)
    (scheduled : FairProgress.BoundedTurns (fun n => workFuel (states n) id)
      (Productive certificate invariants layout held id states labels) gap) :
    ∃ time, time ≤ workFuel (states 0) id * gap ∧ (states time).requests id = none := by
  obtain ⟨time, bound, zero⟩ := FairProgress.bounded_zero (fun n => workFuel (states n) id)
    (Productive certificate invariants layout held id states labels) gap
    (fun n => episode_nonincrease (run n)) (fun _ step => work_decreases step) scheduled
  exact ⟨time, bound, (fuel_zero _ _).mp zero⟩

/-- Safety and eventual completion are about the same interleaved state
stream. Fairness constrains scheduling; it does not supply a safety premise. -/
theorem fair_running_system {body : Body} (certificate : ScopeCertificate body) (invariants : RepresentationInvariants)
    (layout : Provider → Entry → Nat) (held : List RollbackCapability) (id : Nat)
    (states : Nat → Machine) (labels : Nat → Option RunningObservation)
    (wf : WellFormed certificate invariants layout (states 0))
    (run : Run (EpisodeStep certificate invariants layout held id) states labels)
    (fair : FairProgress.WeaklyFair (fun n => workFuel (states n) id)
      (Productive certificate invariants layout held id states labels)) :
    (∀ n, WellFormed certificate invariants layout (states n)) ∧
    InfiniteVersionConsistent body (fun n => (states n).system.world.machine)
      (fun n => (labels n).bind operationObservation) ∧
    Run AtomicStep (fun n => atomic (states n)) (fun n => (labels n).bind switchObservation) ∧
    (∀ scope, Run (IsolatedStep body certificate.regions scope)
      (fun n => scopeView certificate.regions scope (states n).system.world.machine)
      (fun n => scopeLabel scope ((labels n).bind operationObservation))) ∧
    (∃ time, (states time).requests id = none) := by
  have joined := infinite_composition certificate invariants layout states labels wf
    (fun n => (episode_actual (run n)).actual)
  exact ⟨joined.1, joined.2.1, joined.2.2.1, joined.2.2.2, fair_completion states labels run fair⟩

end Replacement.Evolution
