import Core.Recovery

namespace Replacement

def Runnable (required : List Key) (resident : Provider → Prop) (b : Bindings) : Prop :=
  ∀ k ∈ required, ∃ p, b k = some p ∧ resident p

/-- Preparation edits a private candidate, leaving the running table intact. -/
inductive Controller where
  | preparing (remaining : Patch) (candidate : Bindings)
  | finished (committed : Bool) (bindings : Bindings)

def running (old : Bindings) : Controller → Bindings
  | .preparing _ _ => old
  | .finished _ b => b

def fuel : Controller → Nat
  | .preparing p _ => p.length + 1
  | .finished _ _ => 0

inductive ControllerStep (old : Bindings) (valid : Bindings → Prop) : Controller → Controller → Prop where
  | prepare (e : Edit) (es : Patch) (candidate : Bindings) :
      ControllerStep old valid (.preparing (e :: es) candidate)
        (.preparing es (put candidate e.key e.value))
  | commit (candidate : Bindings) (checked : valid candidate) :
      ControllerStep old valid (.preparing [] candidate) (.finished true candidate)
  | abort (remaining : Patch) (candidate : Bindings) :
      ControllerStep old valid (.preparing remaining candidate) (.finished false old)

inductive Counted {S : Type} (step : S → S → Prop) : Nat → S → S → Prop where
  | nil (s : S) : Counted step 0 s s
  | cons {n s mid u} : step s mid → Counted step n mid u → Counted step (n + 1) s u

theorem controller_decreases {old valid s u} (step : ControllerStep old valid s u) : fuel u < fuel s := by
  cases step with
  | prepare e es candidate => exact Nat.lt_succ_self _
  | commit candidate checked => exact Nat.zero_lt_succ _
  | abort remaining candidate => exact Nat.zero_lt_succ _

/-- The bound counts scheduled controller transitions, not arbitrary scheduler
stutters or time spent waiting for an operation boundary. -/
theorem controller_bound {old valid s u n}
    (run : Counted (ControllerStep old valid) n s u) : n ≤ fuel s := by
  induction run with
  | nil => exact Nat.zero_le _
  | cons step rest ih =>
    exact Nat.le_trans (Nat.succ_le_succ ih) (Nat.succ_le_of_lt (controller_decreases step))

theorem preparation_completes (old candidate : Bindings) (valid : Bindings → Prop) (p : Patch)
    (checked : valid (applyPatch p candidate)) :
    Counted (ControllerStep old valid) (p.length + 1) (.preparing p candidate)
      (.finished true (applyPatch p candidate)) := by
  induction p generalizing candidate with
  | nil => exact .cons (.commit candidate checked) (.nil _)
  | cons e es ih => exact .cons (.prepare e es candidate) (ih _ checked)

theorem abort_available (old candidate : Bindings) (valid : Bindings → Prop) (p : Patch) :
    Counted (ControllerStep old valid) 1 (.preparing p candidate) (.finished false old) :=
  .cons (.abort p candidate) (.nil _)

theorem controller_preserves_runnable {old required resident s u}
    (initial : Runnable required resident (running old s))
    (step : ControllerStep old (Runnable required resident) s u) :
    Runnable required resident (running old u) := by
  cases step with
  | prepare => exact initial
  | commit candidate checked => exact checked
  | abort => exact initial

theorem controller_runnable {old required resident s u n}
    (initial : Runnable required resident (running old s))
    (run : Counted (ControllerStep old (Runnable required resident)) n s u) :
    Runnable required resident (running old u) := by
  induction run with
  | nil => exact initial
  | cons step rest ih => exact ih (controller_preserves_runnable initial step)

/-- Current data is carried forward at publication or rollback, never replaced
by the values from the start of preparation. -/
def bindCurrentData (s : State) (b : Bindings) : State := { s with bindings := b }

theorem publish_keeps_current_data (s : State) (b : Bindings) :
    (bindCurrentData s b).heap = s.heap := rfl

def inversePatch : Patch → Bindings → Patch
  | [], _ => []
  | e :: es, before => inversePatch es (put before e.key e.value) ++ [⟨e.key, before e.key⟩]

theorem patch_append (p q : Patch) (b : Bindings) :
    applyPatch (p ++ q) b = applyPatch q (applyPatch p b) := by
  induction p generalizing b with
  | nil => rfl
  | cons e es ih => exact ih _

theorem inverse_is_undo (p : Patch) (before current : Bindings) :
    applyPatch (inversePatch p before) current = undoPatch p before current := by
  induction p generalizing before current with
  | nil => rfl
  | cons e es ih => simp [inversePatch, patch_append, applyPatch, undoPatch, ih]

theorem inverse_keys (p : Patch) (before : Bindings) (e : Edit)
    (member : e ∈ inversePatch p before) : ∃ original ∈ p, e.key = original.key := by
  induction p generalizing before with
  | nil => simp [inversePatch] at member
  | cons x xs ih =>
    rcases List.mem_append.mp member with h | h
    · obtain ⟨y, hy, same⟩ := ih _ h
      exact ⟨y, by simp [hy], same⟩
    · have eq : e = ⟨x.key, before x.key⟩ := by simpa using h
      exact ⟨x, by simp, by simp [eq]⟩

theorem inverse_quiescent (s : State) (p : Patch) (before : Bindings)
    (quiet : Quiescent s p) : Quiescent s (inversePatch p before) := by
  intro t o active e he
  rintro ⟨edit, member, key⟩
  obtain ⟨old, hold, same⟩ := inverse_keys p before edit member
  exact quiet t o active e he ⟨old, hold, same.symm.trans key⟩

/-- A retained inverse is an actual admissible return step once users reach
their boundary. Dependency leases are an additional system-level condition. -/
theorem rollback_available {body : Body} (s : State) (tx : Transaction) (before : Bindings)
    (wf : WellFormed s) (scopeOk : Scoped tx) (objects : ObjectBound tx.writes)
    (quiet : Quiescent s tx.writes)
    (retained : ∀ k, touches tx.writes k → ∀ p, before k = some p → s.resident p) :
    AdmissibleStep body s none (rollbackBindings s tx.writes before) := by
  let reverse : Transaction := ⟨tx.scope, [], before, inversePatch tx.writes before⟩
  have rs : Scoped reverse := by
    intro e he
    obtain ⟨old, hold, same⟩ := inverse_keys tx.writes before e he
    exact (congrArg Key.scope same).trans (scopeOk old hold)
  have ro : ObjectBound reverse.writes := by
    intro e he id eq
    obtain ⟨old, hold, same⟩ := inverse_keys tx.writes before e he
    exact objects old hold id ((congrArg Key.scope same).symm.trans eq)
  have rr : ∀ k p, applyPatch reverse.writes s.bindings k = some p → s.resident p := by
    intro k p bound
    change applyPatch (inversePatch tx.writes before) s.bindings k = some p at bound
    rw [inverse_is_undo] at bound
    by_cases touched : touches tx.writes k
    · rw [undo_restores tx.writes before s.bindings k touched] at bound
      exact retained k touched p bound
    · rw [undo_frame tx.writes before s.bindings k touched] at bound
      exact wf.1 k p bound
  have h := AdmissibleStep.publish (body := body) s reverse rs ro
    (inverse_quiescent s tx.writes before quiet)
    (by simp [reverse, ResolutionMatches]) rr
  simpa [reverse, rollbackBindings, inverse_is_undo] using h

end Replacement
