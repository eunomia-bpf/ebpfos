import Core.WordRunning
import Core.TwoVersion
import Core.Availability

namespace Replacement.WordRunning

/-- Every ordinary write has its source width proved once for the body. -/
def Widths (body : Body) : Prop := ∀ p e l c r next, body p e l c r next → WordMemory.Fits c

theorem source_action {body} (widths : Widths body) (s : State) (t : ThreadId) (o : Operation)
    (e : Entry) (p : Provider) (c : Command) (next : Nat)
    (active : s.threads t = some o) (declared : e ∈ o.entries) (bound : s.bindings ⟨o.scope, e⟩ = some p)
    (run : body p e o.localState c (WordMemory.execute c s.bytes).2 next) :
    AdmissibleStep body s (some (.action t o.scope e p c (WordMemory.execute c s.bytes).2))
      {s with bytes := (WordMemory.execute c s.bytes).1, threads := put s.threads t (some {o with localState := next})} :=
  .action s t o e p c next active declared bound (widths _ _ _ _ _ _ run) run

/-- These are static scope and provider-membership facts, not memory guards. -/
def CertifiedStep {body} (certificate : ScopeCertificate body) (env : Envelope)
    (s : State) (event : Option Event) (u : State) : Prop :=
  AdmissibleStep body s event u ∧ ScopeAdmitted certificate (project s) ∧ ScopeAdmitted certificate (project u) ∧
  (∀ k p, s.bindings k = some p → env.members p) ∧ (∀ k p, u.bindings k = some p → env.members p)

theorem certified_step {body certificate env s u event} (step : @CertifiedStep body certificate env s event u) :
    CertifiedRunningStep certificate env (project s) event (project u) :=
  ⟨⟨project_step step.1, step.2.1, step.2.2.1⟩, ⟨project_step step.1, step.2.2.2⟩⟩

theorem certified_history {body certificate env s u trace}
    (run : Execution (@CertifiedStep body certificate env) s trace u) :
    Execution (CertifiedRunningStep certificate env) (project s) trace (project u) := by
  induction run with
  | nil => exact .nil _
  | cons first rest ih => exact .cons (certified_step first) ih

/-- Mixed-trust preservation and per-scope refinement follow from the byte
implementation. Native/trusted contracts remain exactly the stated evidence. -/
theorem mixed_guarantees {body} (certificate : ScopeCertificate body) (env : Envelope)
    (evidence : MixedEvidence body env) {s u trace} (formed : WellFormed (project s))
    (initial : env.invariant (WordMemory.view s.bytes))
    (run : Execution (CertifiedStep certificate env) s trace u) :
    Execution (Step body .fixed) s trace u ∧ VersionConsistent body (project s) trace ∧
    env.invariant (WordMemory.view u.bytes) ∧
    ∀ scope, Execution (IsolatedStep body certificate.regions scope) (scopeView certificate.regions scope (project s))
      (trace.filter (fun event => eventScope event == scope)) (scopeView certificate.regions scope (project u)) := by
  have source := running_system_guarantees certificate env evidence formed initial (certified_history run)
  exact ⟨(byte_trace_equivalence formed (execution_weaken (fun _ _ _ step => step.1) run)).1, source⟩

theorem local_pair_guarantees {body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (members : Provider → Prop)
    (pairs : LocalCertificates body invariants members) {s u trace} (formed : WellFormed (project s))
    (initial : allRepresentations members invariants (WordMemory.view s.bytes))
    (run : Execution (CertifiedStep certificate (representationEnvelope members invariants)) s trace u) :
    Execution (Step body .fixed) s trace u ∧ VersionConsistent body (project s) trace ∧
    allRepresentations members invariants (WordMemory.view u.bytes) ∧
    ∀ scope, Execution (IsolatedStep body certificate.regions scope) (scopeView certificate.regions scope (project s))
      (trace.filter (fun event => eventScope event == scope)) (scopeView certificate.regions scope (project u)) := by
  have source := two_version_composition certificate invariants members pairs formed initial (certified_history run)
  exact ⟨(byte_trace_equivalence formed (execution_weaken (fun _ _ _ step => step.1) run)).1, source⟩

theorem infinite_mixed_guarantees {body} (certificate : ScopeCertificate body) (env : Envelope)
    (evidence : MixedEvidence body env) (states : Nat → State) (labels : Nat → Option Event)
    (formed : WellFormed (project (states 0))) (initial : env.invariant (WordMemory.view (states 0).bytes))
    (run : Run (CertifiedStep certificate env) states labels) :
    Run (Step body .fixed) states labels ∧ InfiniteVersionConsistent body (fun n => project (states n)) labels ∧
    (∀ n, env.invariant (WordMemory.view (states n).bytes)) ∧
    ∀ scope, Run (IsolatedStep body certificate.regions scope)
      (fun n => scopeView certificate.regions scope (project (states n))) (fun n => scopeLabel scope (labels n)) := by
  have ordinary : Run (AdmissibleStep body) states labels := fun n => (run n).1
  have valid : ∀ n, env.invariant (WordMemory.view (states n).bytes) := by
    intro n
    induction n with
    | zero => exact initial
    | succ n ih => exact invariant_step (mixed_covered evidence) (run n).2.2.2.1 ih (project_step (run n).1)
  have wf : ∀ n, WellFormed (project (states n)) := by
    intro n
    induction n with
    | zero => exact formed
    | succ n ih => exact preservation ih (run n).1
  obtain ⟨bytes, source⟩ := infinite_byte_consistency states labels formed ordinary
  refine ⟨bytes, source, valid, ?_⟩
  intro scope n
  exact scope_step certificate scope (wf n) (run n).2.1 (project_step (run n).1)

/-- Reconstruct running metadata around current bytes. This does not copy
or restore an abstract heap in the executing state. -/
def represent (source : Replacement.State) (bytes : Bytes.Memory) : State :=
  ⟨source.bindings, bytes, source.threads, source.resident⟩

theorem project_represent (source : Replacement.State) (bytes : Bytes.Memory)
    (same : source.heap = WordMemory.view bytes) : project (represent source bytes) = source := by
  cases source
  simp_all [project, represent]

/-- Every silent core publication/load/retirement has an actual byte-state
transition that retains the entire current byte heap. -/
theorem reify_cold {body s u} (bytes : Bytes.Memory) (same : s.heap = WordMemory.view bytes)
    (step : Replacement.AdmissibleStep body s none u) :
    AdmissibleStep body (represent s bytes) none (represent u bytes) := by
  have decode := project_represent s bytes same
  cases step with
  | publish tx scopeOk objects quiet coherent resident =>
    exact .publish (represent s bytes) tx scopeOk objects (by simpa only [decode] using quiet) coherent resident
  | load p => exact .load (represent s bytes) p
  | retire p quiet => exact .retire (represent s bytes) p (by simpa only [decode] using quiet)

def rollback (s : State) (patch : Patch) (saved : Bindings) : State :=
  {s with bindings := undoPatch patch saved s.bindings}

theorem byte_rollback_available {body} (s : State) (tx : Transaction) (before : Bindings)
    (formed : WellFormed (project s)) (scopeOk : Scoped tx) (objects : ObjectBound tx.writes)
    (quiet : Quiescent (project s) tx.writes)
    (retained : ∀ k, touches tx.writes k → ∀ p, before k = some p → s.resident p) :
    AdmissibleStep body s none (rollback s tx.writes before) := by
  have source := Replacement.rollback_available (body := body) (project s) tx before formed scopeOk objects quiet retained
  simpa only [represent, project, Replacement.rollbackBindings, rollback] using reify_cold s.bytes rfl source

theorem byte_rollback_exactness (s : State) (patch : Patch) (saved : Bindings) :
    (rollback s patch saved).bytes = s.bytes ∧
    (∀ k, touches patch k → (rollback s patch saved).bindings k = saved k) ∧
    (∀ k, ¬ touches patch k → (rollback s patch saved).bindings k = s.bindings k) :=
  ⟨rfl, fun k touched => undo_restores patch saved s.bindings k touched,
    fun k untouched => undo_frame patch saved s.bindings k untouched⟩

theorem byte_rollback_runnable (s : State) (patch : Patch) (saved : Bindings) (required : List Key)
    (current : Runnable required s.resident s.bindings)
    (restored : ∀ k ∈ required, touches patch k → ∃ p, saved k = some p ∧ s.resident p) :
    Runnable required (rollback s patch saved).resident (rollback s patch saved).bindings := by
  intro k needed
  by_cases touched : touches patch k
  · obtain ⟨p, bound, resident⟩ := restored k needed touched
    exact ⟨p, ((byte_rollback_exactness s patch saved).2.1 k touched).trans bound, resident⟩
  · obtain ⟨p, bound, resident⟩ := current k needed
    exact ⟨p, ((byte_rollback_exactness s patch saved).2.2 k touched).trans bound, resident⟩

end Replacement.WordRunning
