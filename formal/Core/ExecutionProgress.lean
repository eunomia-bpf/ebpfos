import Core.EvolutionTrustProgress
import Core.HiddenProgress

namespace Replacement.EvolutionTrust

/-- A semantic certificate for finite private implementation work. It does
not follow from verifier admission or forward simulation. All fields are proof
data, with no corresponding counter or test required in the running code. -/
structure PrivateProgress {Machine : Type} {body certificate invariants layout held}
    {machineStep : Machine → Option RunningObservation → Machine → Prop}
    (bridge : ExecutionBridge machineStep (@Step body certificate invariants layout held)) (id : Nat) where
  remaining : Machine → Nat
  budget : Nat
  bounded : ∀ s, bridge.memorySafe s → remaining s ≤ budget
  work : Machine → Option RunningObservation → Machine → Prop
  stable : ∀ s event u, machineStep s event u →
    Evolution.workFuel (bridge.decode u).running id = Evolution.workFuel (bridge.decode s).running id → remaining u ≤ remaining s
  productive : ∀ s event u, machineStep s event u → work s event u →
    Evolution.workFuel (bridge.decode s).running id ≠ 0 ∧
    (Evolution.workFuel (bridge.decode u).running id < Evolution.workFuel (bridge.decode s).running id ∨
      (Evolution.workFuel (bridge.decode u).running id = Evolution.workFuel (bridge.decode s).running id ∧ remaining u < remaining s))

def primary {Machine : Type} {body certificate invariants layout held machineStep}
    (bridge : ExecutionBridge (Machine := Machine) machineStep (@Step body certificate invariants layout held))
    (id : Nat) (states : Nat → Machine) (labels : Nat → Option RunningObservation) : Nat → Nat :=
  Evolution.Response.traceFuel id (fun n => (bridge.decode (states n)).running) labels

def implementationWork {Machine : Type} {body certificate invariants layout held machineStep bridge id}
    (progress : @PrivateProgress Machine body certificate invariants layout held machineStep bridge id)
    (states : Nat → Machine) (labels : Nat → Option RunningObservation) (n : Nat) : Prop :=
  Evolution.Response.seen id labels n = false ∧ progress.work (states n) (labels n) (states (n + 1))

theorem implementation_history {Machine : Type} {body certificate invariants layout held machineStep}
    (bridge : ExecutionBridge (Machine := Machine) machineStep (@Step body certificate invariants layout held))
    (states : Nat → Machine) (labels : Nat → Option RunningObservation)
    (safe : bridge.memorySafe (states 0)) (wf : WellFormed certificate invariants layout (bridge.decode (states 0)))
    (run : Run machineStep states labels) :
    (∀ n, bridge.memorySafe (states n)) ∧
    (∀ n, WellFormed certificate invariants layout (bridge.decode (states n))) ∧
    Run (Evolution.RetainedStep certificate invariants layout held) (fun n => (bridge.decode (states n)).running) labels := by
  have safety : ∀ n, bridge.memorySafe (states n) := by
    intro n
    induction n with
    | zero => exact safe
    | succ n ih => exact bridge.safeStep _ _ _ ih (run n)
  exact ⟨safety, infinite_history _ labels wf (fun n => bridge.simulation _ _ _ (run n))⟩

private theorem progress_facts {Machine : Type} {body certificate invariants layout held machineStep bridge id}
    (progress : @PrivateProgress Machine body certificate invariants layout held machineStep bridge id)
    (states : Nat → Machine) (labels : Nat → Option RunningObservation)
    (safe : bridge.memorySafe (states 0)) (wf : WellFormed certificate invariants layout (bridge.decode (states 0)))
    (pending : (bridge.decode (states 0)).running.requests id ≠ none)
    (run : Run machineStep states labels) :
    (∀ n, progress.remaining (states n) ≤ progress.budget) ∧
    (∀ n, primary bridge id states labels (n + 1) ≤ primary bridge id states labels n) ∧
    (∀ n, primary bridge id states labels (n + 1) = primary bridge id states labels n →
      primary bridge id states labels n ≠ 0 → progress.remaining (states (n + 1)) ≤ progress.remaining (states n)) ∧
    (∀ n, implementationWork progress states labels n → primary bridge id states labels n ≠ 0 ∧
      (primary bridge id states labels (n + 1) < primary bridge id states labels n ∨
        (primary bridge id states labels (n + 1) = primary bridge id states labels n ∧
          progress.remaining (states (n + 1)) < progress.remaining (states n)))) := by
  have actual := implementation_history bridge states labels safe wf run
  have watched := Evolution.Response.observe_run (fun n => (bridge.decode (states n)).running) labels pending actual.2.2
  refine ⟨(fun n => progress.bounded _ (actual.1 n)), (fun n => Evolution.Response.nonincrease (watched n)), ?_, ?_⟩
  · intro n same unfinished
    cases before : Evolution.Response.seen id labels n with
    | true => simp [primary, Evolution.Response.traceFuel, before] at unfinished
    | false =>
      cases after : Evolution.Response.seen id labels (n + 1) with
      | true => simp [primary, Evolution.Response.traceFuel, after] at same; exact False.elim (unfinished same.symm)
      | false =>
        exact progress.stable _ _ _ (run n) (by simpa [primary, Evolution.Response.traceFuel, before, after] using same)
  · rintro n ⟨before, selected⟩
    have productive := progress.productive _ _ _ (run n) selected
    have unfinished : primary bridge id states labels n ≠ 0 := by
      simpa [primary, Evolution.Response.traceFuel, before] using productive.1
    refine ⟨unfinished, ?_⟩
    cases after : Evolution.Response.seen id labels (n + 1) with
    | true => left; simpa [primary, Evolution.Response.traceFuel, after] using Nat.pos_of_ne_zero unfinished
    | false => simpa [primary, Evolution.Response.traceFuel, before, after] using productive.2

private theorem response_of_zero {Machine : Type} {body certificate invariants layout held machineStep}
    (bridge : ExecutionBridge (Machine := Machine) machineStep (@Step body certificate invariants layout held))
    (states : Nat → Machine) (labels : Nat → Option RunningObservation) (id time : Nat)
    (pending : (bridge.decode (states 0)).running.requests id ≠ none)
    (run : Run (Evolution.RetainedStep certificate invariants layout held) (fun n => (bridge.decode (states n)).running) labels)
    (zero : primary bridge id states labels time = 0) :
    ∃ turn decision, turn < time ∧ labels turn = some (.switching (.response id decision)) := by
  let watched := Evolution.Response.observe id (fun n => (bridge.decode (states n)).running) labels
  have annotated := Evolution.Response.observe_run _ labels pending run
  have valid := Evolution.Response.valid_history watched labels (fun _ => pending) annotated time
  exact Evolution.Response.response_before watched labels rfl annotated time (Evolution.Response.zero_completed _ _ valid zero)

/-- End-to-end response transport with explicit private-work progress, while
all mixed-trust safety guarantees and accumulated checked proofs persist. -/
theorem fair_endpoint {Machine : Type} {body certificate invariants layout held machineStep bridge id}
    (progress : @PrivateProgress Machine body certificate invariants layout held machineStep bridge id)
    (states : Nat → Machine) (labels : Nat → Option RunningObservation)
    (safe : bridge.memorySafe (states 0)) (wf : WellFormed certificate invariants layout (bridge.decode (states 0)))
    (pending : (bridge.decode (states 0)).running.requests id ≠ none)
    (run : Run machineStep states labels)
    (fair : FairProgress.WeaklyFair (fun n => HiddenProgress.rank progress.budget
      (primary bridge id states labels n) (progress.remaining (states n))) (implementationWork progress states labels)) :
    (∀ n, bridge.memorySafe (states n)) ∧
    (∀ n, WellFormed certificate invariants layout (bridge.decode (states n))) ∧
    InfiniteVersionConsistent body (fun n => (bridge.decode (states n)).running.system.world.machine)
      (fun n => (labels n).bind operationObservation) ∧
    Run Evolution.AtomicStep (fun n => Evolution.atomic (bridge.decode (states n)).running) (fun n => (labels n).bind switchObservation) ∧
    (∀ scope, Run (IsolatedStep body certificate.regions scope)
      (fun n => scopeView certificate.regions scope (bridge.decode (states n)).running.system.world.machine)
      (fun n => scopeLabel scope ((labels n).bind operationObservation))) ∧
    (∀ start time, start ≤ time → ∀ obligation, LocalTrust.Checked (bridge.decode (states start)).tier obligation →
      LocalTrust.Checked (bridge.decode (states time)).tier obligation) ∧
    (∃ turn decision, labels turn = some (.switching (.response id decision))) := by
  have facts := progress_facts progress states labels safe wf pending run
  obtain ⟨time, zero⟩ := HiddenProgress.fair_completion progress.budget _ _ _ facts.1 facts.2.1 facts.2.2.1 facts.2.2.2 fair
  have history := implementation_history bridge states labels safe wf run
  obtain ⟨turn, decision, earlier, response⟩ := response_of_zero bridge states labels id time pending history.2.2 zero
  have model : Run (Step certificate invariants layout held) (fun n => bridge.decode (states n)) labels :=
    fun n => bridge.simulation _ _ _ (run n)
  have joined := infinite_composition certificate invariants layout held _ labels wf model
  exact ⟨history.1, joined.1, joined.2.1, joined.2.2.1, joined.2.2.2,
    fun start time after obligation checked => checked_later _ labels model start time after obligation checked,
    turn, decision, response⟩

theorem bounded_endpoint {Machine : Type} {body certificate invariants layout held machineStep bridge id}
    (progress : @PrivateProgress Machine body certificate invariants layout held machineStep bridge id)
    (states : Nat → Machine) (labels : Nat → Option RunningObservation) (gap : Nat)
    (safe : bridge.memorySafe (states 0)) (wf : WellFormed certificate invariants layout (bridge.decode (states 0)))
    (pending : (bridge.decode (states 0)).running.requests id ≠ none)
    (run : Run machineStep states labels)
    (scheduled : FairProgress.BoundedTurns (fun n => HiddenProgress.rank progress.budget
      (primary bridge id states labels n) (progress.remaining (states n))) (implementationWork progress states labels) gap) :
    ∃ turn decision, turn < HiddenProgress.rank progress.budget (primary bridge id states labels 0)
      (progress.remaining (states 0)) * gap ∧ labels turn = some (.switching (.response id decision)) := by
  have facts := progress_facts progress states labels safe wf pending run
  obtain ⟨time, deadline, zero⟩ := HiddenProgress.bounded_completion progress.budget gap _ _ _ facts.1 facts.2.1 facts.2.2.1 facts.2.2.2 scheduled
  have history := implementation_history bridge states labels safe wf run
  obtain ⟨turn, decision, earlier, response⟩ := response_of_zero bridge states labels id time pending history.2.2 zero
  exact ⟨turn, decision, Nat.lt_of_lt_of_le earlier deadline, response⟩

end Replacement.EvolutionTrust
