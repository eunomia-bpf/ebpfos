import Core.EvolutionTrust
import Core.EvolutionTraceProgress

namespace Replacement.EvolutionTrust

/-- Infinite mixed-trust execution retains every checked obligation from any
chosen position, including obligations checked by an intervening promotion. -/
theorem checked_later {body certificate invariants layout held}
    (states : Nat → World) (labels : Nat → Option RunningObservation)
    (run : Run (@Step body certificate invariants layout held) states labels)
    (start time : Nat) (after : start ≤ time) (obligation : LocalTrust.Obligation)
    (checked : LocalTrust.Checked (states start).tier obligation) :
    LocalTrust.Checked (states time).tier obligation := by
  obtain ⟨delta, rfl⟩ := Nat.exists_eq_add_of_le after
  induction delta with
  | zero => exact checked
  | succ delta ih => exact checked_after (run (start + delta)) obligation (ih (by omega))

/-- Admissions and proof-tier promotions may interleave with a pending request.
Fairness concerns productive request work, not merely scheduling these silent
steps. The annotation and work classification are derived from the raw run. -/
theorem fair_composition {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat)
    (held : List RollbackCapability) (id : Nat)
    (states : Nat → World) (labels : Nat → Option RunningObservation)
    (wf : WellFormed certificate invariants layout (states 0))
    (pending : (states 0).running.requests id ≠ none)
    (run : Run (Step certificate invariants layout held) states labels)
    (fair : FairProgress.WeaklyFair (Evolution.Response.traceFuel id (fun n => (states n).running) labels)
      (Evolution.Response.traceWork id (fun n => (states n).running) labels)) :
    (∀ n, WellFormed certificate invariants layout (states n)) ∧
    InfiniteVersionConsistent body (fun n => (states n).running.system.world.machine)
      (fun n => (labels n).bind operationObservation) ∧
    Run Evolution.AtomicStep (fun n => Evolution.atomic (states n).running) (fun n => (labels n).bind switchObservation) ∧
    (∀ scope, Run (IsolatedStep body certificate.regions scope)
      (fun n => scopeView certificate.regions scope (states n).running.system.world.machine)
      (fun n => scopeLabel scope ((labels n).bind operationObservation))) ∧
    (∃ turn decision, labels turn = some (.switching (.response id decision))) ∧
    (∀ start time, start ≤ time → ∀ obligation, LocalTrust.Checked (states start).tier obligation →
      LocalTrust.Checked (states time).tier obligation) := by
  obtain ⟨formed, actual⟩ := infinite_history states labels wf run
  have joined := Evolution.Response.trace_fair_running_system certificate invariants layout held id
    (fun n => (states n).running) labels wf.running pending actual fair
  exact ⟨formed, joined.2.1, joined.2.2.1, joined.2.2.2.1, joined.2.2.2.2,
    fun start time after obligation checked => checked_later states labels run start time after obligation checked⟩

theorem bounded_response {body certificate invariants layout held id}
    (states : Nat → World) (labels : Nat → Option RunningObservation) (gap : Nat)
    (wf : @WellFormed body certificate invariants layout (states 0))
    (pending : (states 0).running.requests id ≠ none)
    (run : Run (Step certificate invariants layout held) states labels)
    (scheduled : FairProgress.BoundedTurns (Evolution.Response.traceFuel id (fun n => (states n).running) labels)
      (Evolution.Response.traceWork id (fun n => (states n).running) labels) gap) :
    ∃ turn decision, turn < Evolution.workFuel (states 0).running id * gap ∧
      labels turn = some (.switching (.response id decision)) :=
  Evolution.Response.trace_bounded_response _ labels gap pending (infinite_history states labels wf run).2 scheduled

/-- Changing only proof evidence cannot count as completing controller work. -/
theorem promotion_not_productive (s : World) (provider : Provider) (id : Nat) :
    ¬ Evolution.workFuel ({ s with tier := LocalTrust.promote s.tier provider } : World).running id <
      Evolution.workFuel s.running id := Nat.lt_irrefl _

theorem admission_not_productive (s : World) (provider : Provider) (id : Nat) :
    ¬ Evolution.workFuel (Evolution.load s.running provider) id < Evolution.workFuel s.running id := Nat.lt_irrefl _

end Replacement.EvolutionTrust
