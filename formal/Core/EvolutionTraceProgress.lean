import Core.EvolutionObserve

namespace Replacement.Evolution.Response

/-- Measures and work predicates on the original trace, without a supplied
watch stream. Completed episodes do not acquire fuel from later identifier reuse. -/
def traceFuel (id : Nat) (states : Nat → Machine) (labels : Nat → Option RunningObservation) (n : Nat) : Nat :=
  if seen id labels n then 0 else workFuel (states n) id

def traceWork (id : Nat) (states : Nat → Machine) (labels : Nat → Option RunningObservation) (n : Nat) : Prop :=
  seen id labels n = false ∧ workFuel (states (n + 1)) id < workFuel (states n) id

theorem trace_work_iff {body certificate invariants layout held id}
    (states : Nat → Machine) (labels : Nat → Option RunningObservation)
    (pending : (states 0).requests id ≠ none)
    (run : Run (@RetainedStep body certificate invariants layout held) states labels) (n : Nat) :
    traceWork id states labels n ↔
      Productive certificate invariants layout held id (observe id states labels) labels n := by
  have valid := valid_history (observe id states labels) labels (fun _ => pending) (observe_run states labels pending run) n
  constructor
  · rintro ⟨unfinished, decrease⟩
    exact ⟨unfinished, (productive_iff (run n) (valid unfinished)).mpr decrease⟩
  · rintro ⟨unfinished, work⟩
    exact ⟨unfinished, work_decreases work⟩

theorem trace_fair_response {body certificate invariants layout held id}
    (states : Nat → Machine) (labels : Nat → Option RunningObservation)
    (pending : (states 0).requests id ≠ none)
    (run : Run (@RetainedStep body certificate invariants layout held) states labels)
    (fair : FairProgress.WeaklyFair (traceFuel id states labels) (traceWork id states labels)) :
    ∃ turn decision, labels turn = some (.switching (.response id decision)) := by
  apply fair_response (observe id states labels) labels rfl pending (observe_run states labels pending run)
  intro start unfinished
  obtain ⟨turn, after, work⟩ := fair start unfinished
  exact ⟨turn, after, (trace_work_iff states labels pending run turn).mp work⟩

theorem trace_bounded_response {body certificate invariants layout held id}
    (states : Nat → Machine) (labels : Nat → Option RunningObservation) (gap : Nat)
    (pending : (states 0).requests id ≠ none)
    (run : Run (@RetainedStep body certificate invariants layout held) states labels)
    (scheduled : FairProgress.BoundedTurns (traceFuel id states labels) (traceWork id states labels) gap) :
    ∃ turn decision, turn < workFuel (states 0) id * gap ∧
      labels turn = some (.switching (.response id decision)) := by
  apply bounded_response (observe id states labels) labels gap rfl pending (observe_run states labels pending run)
  intro start unfinished
  obtain ⟨turn, after, before, work⟩ := scheduled start unfinished
  exact ⟨turn, after, before, (trace_work_iff states labels pending run turn).mp work⟩

/-- Joined safety and liveness on the original infinite execution. No caller
supplies a watch, per-step classification, or post-state safety premise. -/
theorem trace_fair_running_system {body : Body} (certificate : ScopeCertificate body) (invariants : RepresentationInvariants)
    (layout : Provider → Entry → Nat) (held : List RollbackCapability) (id : Nat)
    (states : Nat → Machine) (labels : Nat → Option RunningObservation)
    (wf : WellFormed certificate invariants layout (states 0))
    (pending : (states 0).requests id ≠ none)
    (run : Run (RetainedStep certificate invariants layout held) states labels)
    (fair : FairProgress.WeaklyFair (traceFuel id states labels) (traceWork id states labels)) :
    (∀ n, WellFormed certificate invariants layout (states n)) ∧
    InfiniteVersionConsistent body (fun n => (states n).system.world.machine)
      (fun n => (labels n).bind operationObservation) ∧
    Run AtomicStep (fun n => atomic (states n)) (fun n => (labels n).bind switchObservation) ∧
    (∀ scope, Run (IsolatedStep body certificate.regions scope)
      (fun n => scopeView certificate.regions scope (states n).system.world.machine)
      (fun n => scopeLabel scope ((labels n).bind operationObservation))) ∧
    (∃ turn decision, labels turn = some (.switching (.response id decision))) := by
  have joined := infinite_composition certificate invariants layout states labels wf (fun n => (run n).actual)
  exact ⟨joined.1, joined.2.1, joined.2.2.1, joined.2.2.2, trace_fair_response states labels pending run fair⟩

/-- Restart observation at any actual state. A later use of the same identifier
is a separate episode, tracked from its own suffix rather than an old latch. -/
theorem suffix_fair_response {body certificate invariants layout held id}
    (states : Nat → Machine) (labels : Nat → Option RunningObservation) (start : Nat)
    (pending : (states start).requests id ≠ none)
    (run : Run (@RetainedStep body certificate invariants layout held) states labels)
    (fair : FairProgress.WeaklyFair (traceFuel id (fun n => states (start + n)) (fun n => labels (start + n)))
      (traceWork id (fun n => states (start + n)) (fun n => labels (start + n)))) :
    ∃ turn decision, start ≤ turn ∧ labels turn = some (.switching (.response id decision)) := by
  obtain ⟨turn, decision, response⟩ := trace_fair_response (fun n => states (start + n)) (fun n => labels (start + n))
    (by simpa using pending) (fun n => by simpa [Nat.add_assoc] using run (start + n)) fair
  exact ⟨start + turn, decision, by omega, response⟩

theorem suffix_bounded_response {body certificate invariants layout held id}
    (states : Nat → Machine) (labels : Nat → Option RunningObservation) (start gap : Nat)
    (pending : (states start).requests id ≠ none)
    (run : Run (@RetainedStep body certificate invariants layout held) states labels)
    (scheduled : FairProgress.BoundedTurns (traceFuel id (fun n => states (start + n)) (fun n => labels (start + n)))
      (traceWork id (fun n => states (start + n)) (fun n => labels (start + n))) gap) :
    ∃ turn decision, start ≤ turn ∧ turn < start + workFuel (states start) id * gap ∧
      labels turn = some (.switching (.response id decision)) := by
  obtain ⟨turn, decision, bound, response⟩ := trace_bounded_response (fun n => states (start + n)) (fun n => labels (start + n)) gap
    (by simpa using pending) (fun n => by simpa [Nat.add_assoc] using run (start + n)) scheduled
  exact ⟨start + turn, decision, by omega, by simpa using Nat.add_lt_add_left bound start, response⟩

private theorem switch_invoked {s u : SwitchMachine} {id scope}
    (actual : SwitchStep s (some (.invoke id scope)) u) : u.requests id ≠ none := by
  cases actual
  simp [put]

/-- An actual invocation supplies the pending-state fact needed by the suffix
result. Other labels and silent machine transitions cannot fabricate it. -/
theorem invoked_pending {body certificate invariants layout s u event id scope}
    (actual : @Evolution.Step body certificate invariants layout s event u)
    (invoked : event = some (.switching (.invoke id scope))) : u.requests id ≠ none := by
  cases actual with
  | operate u label actual members requests => cases label <;> cases invoked
  | admit provider own peers initial => cases invoked
  | switching u label protocol running members types scopeOk published =>
    cases label with
    | none => cases invoked
    | some observation =>
      have equal := RunningObservation.switching.inj (Option.some.inj invoked)
      subst observation
      exact switch_invoked protocol

/-- Every invocation can be tracked independently, even when earlier episodes
used the same identifier. The fairness premise belongs to this suffix. -/
theorem invocation_fair_response {body certificate invariants layout held id scope}
    (states : Nat → Machine) (labels : Nat → Option RunningObservation) (start : Nat)
    (invoked : labels start = some (.switching (.invoke id scope)))
    (run : Run (@RetainedStep body certificate invariants layout held) states labels)
    (fair : FairProgress.WeaklyFair (traceFuel id (fun n => states (start + 1 + n)) (fun n => labels (start + 1 + n)))
      (traceWork id (fun n => states (start + 1 + n)) (fun n => labels (start + 1 + n)))) :
    ∃ turn decision, start < turn ∧ labels turn = some (.switching (.response id decision)) := by
  obtain ⟨turn, decision, after, response⟩ := suffix_fair_response states labels (start + 1)
    (invoked_pending (run start).actual invoked) run fair
  exact ⟨turn, decision, by omega, response⟩

theorem invocation_bounded_response {body certificate invariants layout held id scope}
    (states : Nat → Machine) (labels : Nat → Option RunningObservation) (start gap : Nat)
    (invoked : labels start = some (.switching (.invoke id scope)))
    (run : Run (@RetainedStep body certificate invariants layout held) states labels)
    (scheduled : FairProgress.BoundedTurns (traceFuel id (fun n => states (start + 1 + n)) (fun n => labels (start + 1 + n)))
      (traceWork id (fun n => states (start + 1 + n)) (fun n => labels (start + 1 + n))) gap) :
    ∃ turn decision, start < turn ∧ turn < start + 1 + workFuel (states (start + 1)) id * gap ∧
      labels turn = some (.switching (.response id decision)) := by
  obtain ⟨turn, decision, after, before, response⟩ := suffix_bounded_response states labels (start + 1) gap
    (invoked_pending (run start).actual invoked) run scheduled
  exact ⟨turn, decision, by omega, before, response⟩

end Replacement.Evolution.Response
