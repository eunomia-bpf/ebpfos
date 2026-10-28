import Core.EvolutionFair
import Core.EvolutionTrust

namespace Replacement.Evolution.Response

/-- A ghost observation of one episode. After its response, arbitrary actual
execution may continue, including new invocations reusing the identifier. -/
structure Watch where
  running : Machine
  completed : Bool

def responds (id : Nat) : Option RunningObservation → Bool
  | some (.switching (.response other _)) => other == id
  | _ => false

inductive Step {body : Body} (certificate : ScopeCertificate body) (invariants : RepresentationInvariants)
    (layout : Provider → Entry → Nat) (held : List RollbackCapability) (id : Nat) :
    Watch → Option RunningObservation → Watch → Prop where
  | work (s : Watch) (u : Machine) (event : Option RunningObservation) (unfinished : s.completed = false)
      (actual : WorkStep certificate invariants layout held id s.running event u) :
      Step certificate invariants layout held id s event ⟨u, responds id event⟩
  | foreign (s : Watch) (u : Machine) (event : Option RunningObservation) (unfinished : s.completed = false)
      (actual : RetainedStep certificate invariants layout held s.running event u)
      (request : u.requests id = s.running.requests id) :
      Step certificate invariants layout held id s event ⟨u, false⟩
  | later (s : Watch) (u : Machine) (event : Option RunningObservation) (closed : s.completed = true)
      (actual : RetainedStep certificate invariants layout held s.running event u) :
      Step certificate invariants layout held id s event ⟨u, true⟩

def Valid (s : Watch) (id : Nat) : Prop := s.completed = false → s.running.requests id ≠ none
def fuel (s : Watch) (id : Nat) : Nat := if s.completed then 0 else workFuel s.running id

theorem actual_step {body certificate invariants layout held id s u event}
    (step : @Step body certificate invariants layout held id s event u) :
    RetainedStep certificate invariants layout held s.running event u.running := by
  cases step with
  | work u event unfinished actual => exact work_actual actual
  | foreign u event unfinished actual request => exact actual
  | later u event closed actual => exact actual

theorem preservation {body certificate invariants layout held id s u event}
    (valid : Valid s id) (step : @Step body certificate invariants layout held id s event u) : Valid u id := by
  cases step with
  | foreign u event unfinished actual same => intro _; rw [same]; exact valid unfinished
  | later => intro impossible; cases impossible
  | work u event unfinished actual =>
    cases actual with
    | prepare u request edit rest found pending remaining target actual => simp [Valid, responds, target]
    | commit u request found pending ready target actual => simp [Valid, responds, target]
    | abort u request found pending target actual => simp [Valid, responds, target]
    | respond u request outcome found done target actual => simp [Valid, responds]

theorem zero_completed (s : Watch) (id : Nat) (valid : Valid s id) (zero : fuel s id = 0) : s.completed = true := by
  cases flag : s.completed with
  | true => rfl
  | false =>
    have absent : s.running.requests id = none := (fuel_zero s.running id).mp (by simpa [fuel, flag] using zero)
    exact False.elim (valid flag absent)

theorem fuel_le (s : Watch) (id : Nat) : fuel s id ≤ workFuel s.running id := by
  cases flag : s.completed <;> simp [fuel, flag]

theorem productive_decreases {body certificate invariants layout held id s u event}
    (unfinished : s.completed = false)
    (work : @WorkStep body certificate invariants layout held id s.running event u.running) :
    fuel u id < fuel s id := by
  have bound := fuel_le u id
  have decrease := work_decreases work
  simpa [fuel, unfinished] using Nat.lt_of_le_of_lt bound decrease

theorem nonincrease {body certificate invariants layout held id s u event}
    (step : @Step body certificate invariants layout held id s event u) : fuel u id ≤ fuel s id := by
  cases step with
  | work u event unfinished actual => exact Nat.le_of_lt (productive_decreases unfinished actual)
  | foreign u event unfinished actual same => simp [fuel, unfinished, workFuel, same]
  | later u event closed actual => simp [fuel, closed]

theorem newly_completed {body certificate invariants layout held id s u event}
    (step : @Step body certificate invariants layout held id s event u)
    (before : s.completed = false) (after : u.completed = true) :
    ∃ decision, event = some (.switching (.response id decision)) := by
  cases step with
  | foreign => cases after
  | later u event closed actual => rw [before] at closed; cases closed
  | work u event unfinished actual =>
    cases actual with
    | prepare | commit | abort => cases after
    | respond u request outcome => exact ⟨outcome, rfl⟩

theorem completed_step {body certificate invariants layout held id s u event}
    (step : @Step body certificate invariants layout held id s event u)
    (closed : s.completed = true) : u.completed = true := by
  cases step <;> simp_all

def Productive {body : Body} (certificate : ScopeCertificate body) (invariants : RepresentationInvariants)
    (layout : Provider → Entry → Nat) (held : List RollbackCapability) (id : Nat)
    (states : Nat → Watch) (labels : Nat → Option RunningObservation) (time : Nat) : Prop :=
  (states time).completed = false ∧
    WorkStep certificate invariants layout held id (states time).running (labels time) (states (time + 1)).running

theorem valid_history {body certificate invariants layout held id}
    (states : Nat → Watch) (labels : Nat → Option RunningObservation) (initial : Valid (states 0) id)
    (run : Run (@Step body certificate invariants layout held id) states labels) : ∀ n, Valid (states n) id := by
  intro n
  induction n with
  | zero => exact initial
  | succ n ih => exact preservation ih (run n)

theorem response_before {body certificate invariants layout held id}
    (states : Nat → Watch) (labels : Nat → Option RunningObservation)
    (initial : (states 0).completed = false)
    (run : Run (@Step body certificate invariants layout held id) states labels)
    (time : Nat) (completed : (states time).completed = true) :
    ∃ turn decision, turn < time ∧ labels turn = some (.switching (.response id decision)) := by
  induction time with
  | zero => rw [initial] at completed; cases completed
  | succ time ih =>
    cases previous : (states time).completed with
    | false =>
      obtain ⟨decision, response⟩ := newly_completed (run time) previous completed
      exact ⟨time, decision, by omega, response⟩
    | true =>
      obtain ⟨turn, decision, earlier, response⟩ := ih previous
      exact ⟨turn, decision, by omega, response⟩

theorem fair_response {body certificate invariants layout held id}
    (states : Nat → Watch) (labels : Nat → Option RunningObservation)
    (initial : (states 0).completed = false) (pending : (states 0).running.requests id ≠ none)
    (run : Run (@Step body certificate invariants layout held id) states labels)
    (fair : FairProgress.WeaklyFair (fun n => fuel (states n) id)
      (Productive certificate invariants layout held id states labels)) :
    ∃ turn decision, labels turn = some (.switching (.response id decision)) := by
  have valid := valid_history states labels (fun _ => pending) run
  obtain ⟨time, zero⟩ := FairProgress.eventually_zero (fun n => fuel (states n) id)
    (Productive certificate invariants layout held id states labels)
    (fun n => nonincrease (run n)) (fun _ step => productive_decreases step.1 step.2) fair
  obtain ⟨turn, decision, earlier, response⟩ := response_before states labels initial run time (zero_completed _ _ (valid time) zero)
  exact ⟨turn, decision, response⟩

theorem bounded_response {body certificate invariants layout held id}
    (states : Nat → Watch) (labels : Nat → Option RunningObservation) (gap : Nat)
    (initial : (states 0).completed = false) (pending : (states 0).running.requests id ≠ none)
    (run : Run (@Step body certificate invariants layout held id) states labels)
    (scheduled : FairProgress.BoundedTurns (fun n => fuel (states n) id)
      (Productive certificate invariants layout held id states labels) gap) :
    ∃ turn decision, turn < workFuel (states 0).running id * gap ∧
      labels turn = some (.switching (.response id decision)) := by
  have valid := valid_history states labels (fun _ => pending) run
  obtain ⟨time, bound, zero⟩ := FairProgress.bounded_zero (fun n => fuel (states n) id)
    (Productive certificate invariants layout held id states labels) gap
    (fun n => nonincrease (run n)) (fun _ step => productive_decreases step.1 step.2) scheduled
  obtain ⟨turn, decision, earlier, response⟩ := response_before states labels initial run time (zero_completed _ _ (valid time) zero)
  refine ⟨turn, decision, ?_, response⟩
  simpa [fuel, initial] using Nat.lt_of_lt_of_le earlier bound

theorem fair_running_system {body : Body} (certificate : ScopeCertificate body) (invariants : RepresentationInvariants)
    (layout : Provider → Entry → Nat) (held : List RollbackCapability) (id : Nat)
    (states : Nat → Watch) (labels : Nat → Option RunningObservation)
    (wf : WellFormed certificate invariants layout (states 0).running)
    (initial : (states 0).completed = false) (pending : (states 0).running.requests id ≠ none)
    (run : Run (Step certificate invariants layout held id) states labels)
    (fair : FairProgress.WeaklyFair (fun n => fuel (states n) id)
      (Productive certificate invariants layout held id states labels)) :
    (∀ n, WellFormed certificate invariants layout (states n).running) ∧
    InfiniteVersionConsistent body (fun n => (states n).running.system.world.machine)
      (fun n => (labels n).bind operationObservation) ∧
    Run AtomicStep (fun n => atomic (states n).running) (fun n => (labels n).bind switchObservation) ∧
    (∀ scope, Run (IsolatedStep body certificate.regions scope)
      (fun n => scopeView certificate.regions scope (states n).running.system.world.machine)
      (fun n => scopeLabel scope ((labels n).bind operationObservation))) ∧
    (∃ turn decision, labels turn = some (.switching (.response id decision))) := by
  have joined := infinite_composition certificate invariants layout (fun n => (states n).running) labels wf
    (fun n => (actual_step (run n)).actual)
  exact ⟨joined.1, joined.2.1, joined.2.2.1, joined.2.2.2, fair_response states labels initial pending run fair⟩

/-- A genuinely admissible infinite run can starve a pending controller.
Static safety alone cannot imply its eventual response. -/
theorem unfair_stutter {body : Body} (certificate : ScopeCertificate body) (invariants : RepresentationInvariants)
    (layout : Provider → Entry → Nat) (held : List RollbackCapability) (id : Nat) (s : Machine)
    (wf : WellFormed certificate invariants layout s) (pending : s.requests id ≠ none) :
    Run (Step certificate invariants layout held id) (fun _ => ⟨s, false⟩) (fun _ => none) ∧
    ¬ FairProgress.WeaklyFair (fun _ => fuel ⟨s, false⟩ id)
      (Productive certificate invariants layout held id (fun _ => ⟨s, false⟩) (fun _ => none)) := by
  refine ⟨(fun _ => .foreign ⟨s, false⟩ s none rfl (EvolutionTrust.idle wf) rfl), ?_⟩
  intro fair
  have positive : fuel ⟨s, false⟩ id ≠ 0 := by
    intro zero
    exact pending ((fuel_zero s id).mp zero)
  obtain ⟨time, after, selected⟩ := fair 0 (fun _ _ => positive)
  have impossible := work_decreases selected.2
  exact Nat.lt_irrefl _ impossible

end Replacement.Evolution.Response
