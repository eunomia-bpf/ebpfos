import Core.Availability
import Core.Separation

namespace Replacement

structure SwitchRequest where
  scope : Scope
  patch : Patch
  remaining : Patch
  outcome : Option Bool
  scopeOk : ∀ e ∈ patch, e.key.scope = scope

structure SwitchMachine where
  bindings : Bindings
  requests : Nat → Option SwitchRequest

structure AtomicRequest where
  scope : Scope
  patch : Patch
  outcome : Option Bool
  scopeOk : ∀ e ∈ patch, e.key.scope = scope

structure AtomicMachine where
  bindings : Bindings
  requests : Nat → Option AtomicRequest

def atomicRequest (r : SwitchRequest) : AtomicRequest := ⟨r.scope, r.patch, r.outcome, r.scopeOk⟩
def atomicView (s : SwitchMachine) : AtomicMachine :=
  ⟨s.bindings, fun id => (s.requests id).map atomicRequest⟩

inductive SwitchObservation where
  | invoke (id : Nat) (scope : Scope)
  | response (id : Nat) (committed : Bool)

/-- Preparation and responses of arbitrarily many scoped switches interleave.
Commit is enabled only after preparation; abort changes no running binding. -/
inductive SwitchStep : SwitchMachine → Option SwitchObservation → SwitchMachine → Prop where
  | invoke (s : SwitchMachine) (id : Nat) (sc : Scope) (p : Patch)
      (fresh : s.requests id = none) (scopeOk : ∀ e ∈ p, e.key.scope = sc) :
      SwitchStep s (some (.invoke id sc))
        { s with requests := put s.requests id (some ⟨sc, p, p, none, scopeOk⟩) }
  | prepare (s : SwitchMachine) (id : Nat) (r : SwitchRequest) (e : Edit) (rest : Patch)
      (found : s.requests id = some r) (pending : r.outcome = none) (remaining : r.remaining = e :: rest) :
      SwitchStep s none { s with requests := put s.requests id (some { r with remaining := rest }) }
  | commit (s : SwitchMachine) (id : Nat) (r : SwitchRequest)
      (found : s.requests id = some r) (pending : r.outcome = none) (ready : r.remaining = []) :
      SwitchStep s none
        { bindings := applyPatch r.patch s.bindings, requests := put s.requests id (some { r with outcome := some true }) }
  | abort (s : SwitchMachine) (id : Nat) (r : SwitchRequest)
      (found : s.requests id = some r) (pending : r.outcome = none) :
      SwitchStep s none { s with requests := put s.requests id (some { r with outcome := some false }) }
  | respond (s : SwitchMachine) (id : Nat) (r : SwitchRequest) (outcome : Bool)
      (found : s.requests id = some r) (done : r.outcome = some outcome) :
      SwitchStep s (some (.response id outcome)) { s with requests := put s.requests id none }

/-- The atomic specification has no preparation steps. Each successful switch
has exactly one publication between its invocation and response. -/
inductive AtomicStep : AtomicMachine → Option SwitchObservation → AtomicMachine → Prop where
  | idle (s : AtomicMachine) : AtomicStep s none s
  | invoke (s : AtomicMachine) (id : Nat) (sc : Scope) (p : Patch)
      (fresh : s.requests id = none) (scopeOk : ∀ e ∈ p, e.key.scope = sc) :
      AtomicStep s (some (.invoke id sc)) { s with requests := put s.requests id (some ⟨sc, p, none, scopeOk⟩) }
  | commit (s : AtomicMachine) (id : Nat) (r : AtomicRequest)
      (found : s.requests id = some r) (pending : r.outcome = none) :
      AtomicStep s none
        { bindings := applyPatch r.patch s.bindings, requests := put s.requests id (some { r with outcome := some true }) }
  | abort (s : AtomicMachine) (id : Nat) (r : AtomicRequest)
      (found : s.requests id = some r) (pending : r.outcome = none) :
      AtomicStep s none { s with requests := put s.requests id (some { r with outcome := some false }) }
  | respond (s : AtomicMachine) (id : Nat) (r : AtomicRequest) (outcome : Bool)
      (found : s.requests id = some r) (done : r.outcome = some outcome) :
      AtomicStep s (some (.response id outcome)) { s with requests := put s.requests id none }

theorem map_request_put (requests : Nat → Option SwitchRequest) (id : Nat) (r : Option SwitchRequest) :
    (fun i => (put requests id r i).map atomicRequest) =
      put (fun i => (requests i).map atomicRequest) id (r.map atomicRequest) := by
  funext i
  by_cases same : i = id <;> simp [put, same]

theorem switch_simulation {s u : SwitchMachine} {a : Option SwitchObservation}
    (step : SwitchStep s a u) : AtomicStep (atomicView s) a (atomicView u) := by
  cases step with
  | invoke id sc p fresh scopeOk =>
    simpa [atomicView, map_request_put, atomicRequest] using
      AtomicStep.invoke (atomicView s) id sc p (by simp [atomicView, fresh]) scopeOk
  | prepare id r e rest found pending remaining =>
    have unchanged : atomicView { s with requests := put s.requests id (some { r with remaining := rest }) } = atomicView s := by
      simp only [atomicView, map_request_put, Option.map_some, atomicRequest]
      congr 1
      exact put_current _ _ _ (by simp [found, atomicRequest])
    rw [unchanged]
    exact .idle _
  | commit id r found pending ready =>
    simpa [atomicView, map_request_put, atomicRequest] using
      AtomicStep.commit (atomicView s) id (atomicRequest r) (by simp [atomicView, found]) pending
  | abort id r found pending =>
    simpa [atomicView, map_request_put, atomicRequest] using
      AtomicStep.abort (atomicView s) id (atomicRequest r) (by simp [atomicView, found]) pending
  | respond id r outcome found done =>
    simpa [atomicView, map_request_put, atomicRequest] using
      AtomicStep.respond (atomicView s) id (atomicRequest r) outcome (by simp [atomicView, found]) done

/-- A history-preserving refinement into the atomic specification. Invocation
and response order is unchanged; only private preparation stutters. This is
at calculus granularity, not a machine-code text-patching proof. -/
theorem switch_linearizability {s u : SwitchMachine} {trace : List SwitchObservation}
    (run : Execution SwitchStep s trace u) : Execution AtomicStep (atomicView s) trace (atomicView u) := by
  induction run with
  | nil => exact .nil _
  | cons first rest ih => exact .cons (switch_simulation first) ih

/-- Once success is recorded, no second commit is enabled in that episode. -/
theorem commit_at_most_once (s : SwitchMachine) (id : Nat) (r : SwitchRequest)
    (found : s.requests id = some r) (success : r.outcome = some true)
    :
    ¬ (∃ r', s.requests id = some r' ∧ r'.outcome = none) := by
  rintro ⟨r', found', pending⟩
  have eq := Option.some.inj (found.symm.trans found')
  subst r'
  rw [success] at pending
  contradiction

end Replacement
