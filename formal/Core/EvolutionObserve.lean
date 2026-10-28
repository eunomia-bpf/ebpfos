import Core.EvolutionResponse

namespace Replacement.Evolution.Response

/-- The request projection of productive work, independent of the containing
running system. This is proof evidence, not a controller-side discriminator. -/
inductive RequestWork (id : Nat) : Option SwitchRequest → Option SwitchObservation → Option SwitchRequest → Prop where
  | prepare (request : SwitchRequest) (edit : Edit) (rest : Patch)
      (pending : request.outcome = none) (remaining : request.remaining = edit :: rest) :
      RequestWork id (some request) none (some { request with remaining := rest })
  | commit (request : SwitchRequest) (pending : request.outcome = none) (ready : request.remaining = []) :
      RequestWork id (some request) none (some { request with outcome := some true })
  | abort (request : SwitchRequest) (pending : request.outcome = none) :
      RequestWork id (some request) none (some { request with outcome := some false })
  | respond (request : SwitchRequest) (outcome : Bool) (done : request.outcome = some outcome) :
      RequestWork id (some request) (some (.response id outcome)) none

/-- Inspect the plain switch machine before lifting through system projections.
An already present identifier cannot be invoked again before its response. -/
theorem switch_partition {s u : SwitchMachine} {event : Option SwitchObservation}
    (actual : SwitchStep s event u) (id : Nat) (present : s.requests id ≠ none) :
    RequestWork id (s.requests id) event (u.requests id) ∨
      (u.requests id = s.requests id ∧ responds id (event.map RunningObservation.switching) = false) := by
  cases actual with
  | invoke other scope patch fresh scopeOk =>
    have different : id ≠ other := by intro same; subst other; exact present fresh
    exact Or.inr ⟨by simp [put, different], rfl⟩
  | prepare other request edit rest found pending remaining =>
    by_cases same : id = other
    · subst other
      left
      simpa [put, found] using RequestWork.prepare (id := id) request edit rest pending remaining
    · exact Or.inr ⟨by simp [put, same], rfl⟩
  | commit other request found pending ready =>
    by_cases same : id = other
    · subst other
      left
      simpa [put, found] using RequestWork.commit (id := id) request pending ready
    · exact Or.inr ⟨by simp [put, same], rfl⟩
  | abort other request found pending =>
    by_cases same : id = other
    · subst other
      left
      simpa [put, found] using RequestWork.abort (id := id) request pending
    · exact Or.inr ⟨by simp [put, same], rfl⟩
  | respond other request outcome found done =>
    by_cases same : id = other
    · subst other
      left
      simpa [put, found] using RequestWork.respond (id := id) request outcome done
    · exact Or.inr ⟨by simp [put, same], by simp [responds, Ne.symm same]⟩

theorem lift_request_work {body certificate invariants layout held id s u event}
    (actual : @RetainedStep body certificate invariants layout held s
      (event.map RunningObservation.switching) u)
    (work : RequestWork id (s.requests id) event (u.requests id)) :
    WorkStep certificate invariants layout held id s (event.map RunningObservation.switching) u := by
  generalize before : s.requests id = old at work
  generalize after : u.requests id = new at work
  cases work with
  | prepare request edit rest pending remaining => exact .prepare s u request edit rest before pending remaining after actual
  | commit request pending ready => exact .commit s u request before pending ready after actual
  | abort request pending => exact .abort s u request before pending after actual
  | respond request outcome done => exact .respond s u request outcome before done after actual

/-- Every actual retained step is productive work for the outstanding episode
or preserves that request without responding to it. No classification premise. -/
theorem actual_partition {body certificate invariants layout held id s u event}
    (actual : @RetainedStep body certificate invariants layout held s event u)
    (present : s.requests id ≠ none) :
    WorkStep certificate invariants layout held id s event u ∨
      (u.requests id = s.requests id ∧ responds id event = false) := by
  have running := actual.actual
  cases running with
  | operate u label step members requests =>
    right
    refine ⟨congrFun requests id, ?_⟩
    cases label <;> rfl
  | admit provider own peers initial => exact Or.inr ⟨rfl, rfl⟩
  | switching u label protocol running members types scope published =>
    rcases switch_partition protocol id present with work | foreign
    · exact Or.inl (lift_request_work actual work)
    · exact Or.inr foreign

/-- On an actual outstanding episode, productive work is exactly strict
decrease of its finite request measure. Silent foreign steps cannot fake it. -/
theorem productive_iff {body certificate invariants layout held id s u event}
    (actual : @RetainedStep body certificate invariants layout held s event u)
    (present : s.requests id ≠ none) :
    WorkStep certificate invariants layout held id s event u ↔ workFuel u id < workFuel s id := by
  constructor
  · exact work_decreases
  · intro decrease
    rcases actual_partition actual present with work | foreign
    · exact work
    · have same : workFuel u id = workFuel s id := by simp [workFuel, foreign.1]
      rw [same] at decrease
      exact False.elim (Nat.lt_irrefl _ decrease)

theorem preserved_request_no_response {body certificate invariants layout held id s u event}
    (actual : @RetainedStep body certificate invariants layout held s event u)
    (present : s.requests id ≠ none) (same : u.requests id = s.requests id) :
    responds id event = false := by
  rcases actual_partition actual present with work | foreign
  · cases work with
    | prepare | commit | abort => rfl
    | respond u request outcome found done target actual =>
      exact False.elim (present (same.symm.trans target))
  · exact foreign.2

theorem step_latch {body certificate invariants layout held id s u event}
    (valid : Valid s id) (step : @Step body certificate invariants layout held id s event u) :
    u.completed = (s.completed || responds id event) := by
  cases step with
  | work u event unfinished actual => simp [unfinished]
  | foreign u event unfinished actual same =>
    simp [unfinished, preserved_request_no_response actual (valid unfinished) same]
  | later u event closed actual => simp [closed]

/-- Latch the first matching response in the trace. This is an observation of
past events, requiring no stored bit or check in any implementation. -/
def seen (id : Nat) (labels : Nat → Option RunningObservation) : Nat → Bool
  | 0 => false
  | n + 1 => seen id labels n || responds id (labels n)

theorem responds_iff (id : Nat) (event : Option RunningObservation) :
    responds id event = true ↔ ∃ decision, event = some (.switching (.response id decision)) := by
  cases event with
  | none => simp [responds]
  | some observation =>
    cases observation with
    | operation event => simp [responds]
    | switching event =>
      cases event with
      | invoke other scope => simp [responds]
      | response other decision =>
        by_cases same : other = id
        · subst other; simp [responds]
        · simp [responds, same]

/-- The latch is exactly the existence of an earlier response observation;
it is not an additional acceptance condition on the underlying run. -/
theorem seen_iff (id : Nat) (labels : Nat → Option RunningObservation) (n : Nat) :
    seen id labels n = true ↔
      ∃ turn decision, turn < n ∧ labels turn = some (.switching (.response id decision)) := by
  induction n with
  | zero => simp [seen]
  | succ n ih =>
    rw [seen, Bool.or_eq_true, ih, responds_iff]
    constructor
    · rintro (⟨turn, decision, earlier, response⟩ | ⟨decision, response⟩)
      · exact ⟨turn, decision, by omega, response⟩
      · exact ⟨n, decision, by omega, response⟩
    · rintro ⟨turn, decision, earlier, response⟩
      by_cases last : turn = n
      · subst turn; exact Or.inr ⟨decision, response⟩
      · exact Or.inl ⟨turn, decision, by omega, response⟩

def observe (id : Nat) (states : Nat → Machine) (labels : Nat → Option RunningObservation) (n : Nat) : Watch :=
  ⟨states n, seen id labels n⟩

theorem observe_step {body certificate invariants layout held id}
    (states : Nat → Machine) (labels : Nat → Option RunningObservation) (n : Nat)
    (valid : Valid (observe id states labels n) id)
    (actual : @RetainedStep body certificate invariants layout held (states n) (labels n) (states (n + 1))) :
    Step certificate invariants layout held id (observe id states labels n) (labels n) (observe id states labels (n + 1)) := by
  change Step certificate invariants layout held id (observe id states labels n) (labels n)
    ⟨states (n + 1), seen id labels n || responds id (labels n)⟩
  cases flag : seen id labels n with
  | true =>
    exact Step.later (id := id) _ _ _ flag actual
  | false =>
    rcases actual_partition actual (valid flag) with work | foreign
    · exact Step.work _ _ _ flag work
    · rw [foreign.2]
      exact Step.foreign _ _ _ flag actual foreign.1

/-- Canonical annotation of an arbitrary actual run, including all later
invocations that reuse the identifier. -/
theorem observe_run {body certificate invariants layout held id}
    (states : Nat → Machine) (labels : Nat → Option RunningObservation)
    (pending : (states 0).requests id ≠ none)
    (run : Run (@RetainedStep body certificate invariants layout held) states labels) :
    Run (Step certificate invariants layout held id) (observe id states labels) labels := by
  have valid : ∀ n, Valid (observe id states labels n) id := by
    intro n
    induction n with
    | zero => exact fun _ => pending
    | succ n ih => exact preservation ih (observe_step states labels n ih (run n))
  exact fun n => observe_step states labels n (valid n) (run n)

/-- Without held rollback capabilities, every running-system step already
has the required residency form; retaining no checkpoint adds no restriction. -/
theorem unheld_step {body certificate invariants layout s u event}
    (actual : @Evolution.Step body certificate invariants layout s event u) :
    RetainedStep certificate invariants layout [] s event u := by
  refine ⟨actual, system_ownership (system_step actual) ?_⟩
  rintro provider ⟨capability, member, rest⟩
  simp at member

theorem observe_unheld_run {body certificate invariants layout id}
    (states : Nat → Machine) (labels : Nat → Option RunningObservation)
    (pending : (states 0).requests id ≠ none)
    (run : Run (@Evolution.Step body certificate invariants layout) states labels) :
    Run (Step certificate invariants layout [] id) (observe id states labels) labels :=
  observe_run states labels pending (fun n => unheld_step (run n))

/-- Erasing and canonically annotating gives exactly the same set of actual
runs. No extra scheduling or step-shape restriction is hidden in the watch. -/
theorem observe_equivalence {body certificate invariants layout held id}
    (states : Nat → Machine) (labels : Nat → Option RunningObservation)
    (pending : (states 0).requests id ≠ none) :
    Run (Step certificate invariants layout held id) (observe id states labels) labels ↔
      Run (@RetainedStep body certificate invariants layout held) states labels := by
  constructor
  · intro run n; exact actual_step (run n)
  · exact observe_run states labels pending

/-- Every valid annotation is the trace-derived one, even after identifier
reuse. There is no discretionary ghost transition selecting completion. -/
theorem observation_unique {body certificate invariants layout held id}
    (states : Nat → Watch) (labels : Nat → Option RunningObservation)
    (initial : (states 0).completed = false) (pending : (states 0).running.requests id ≠ none)
    (run : Run (@Step body certificate invariants layout held id) states labels) :
    ∀ n, (states n).completed = seen id labels n := by
  have valid := valid_history states labels (fun _ => pending) run
  intro n
  induction n with
  | zero => exact initial
  | succ n ih =>
    rw [seen, ← ih]
    exact step_latch (valid n) (run n)

end Replacement.Evolution.Response
