import Core.TwoVersion

namespace Replacement

/-- The admitted set grows as code is loaded. Future versions need not satisfy
an invariant in the initial state before they have even been proposed. -/
structure AdmissionState where
  machine : State
  admitted : Provider → Prop

def AdmissionWellFormed {body : Body} (cert : ScopeCertificate body)
    (invariants : RepresentationInvariants) (s : AdmissionState) : Prop :=
  WellFormed s.machine ∧ ScopeAdmitted cert s.machine ∧
  (∀ k p, s.machine.bindings k = some p → s.admitted p) ∧
  allRepresentations s.admitted invariants s.machine.heap ∧
  LocalCertificates body invariants s.admitted

inductive AdmissionStep {body : Body} (cert : ScopeCertificate body) (invariants : RepresentationInvariants) :
    AdmissionState → Option Event → AdmissionState → Prop where
  | execute (s u : AdmissionState) (event : Option Event)
      (actual : AdmissibleStep body s.machine event u.machine)
      (same : u.admitted = s.admitted) (scopeOk : ScopeAdmitted cert u.machine)
      (published : ∀ k p, u.machine.bindings k = some p → u.admitted p) :
      AdmissionStep cert invariants s event u
  | admit (s : AdmissionState) (new : Provider)
      (own : PreservesOwn body invariants new)
      (beside : ∀ p, s.admitted p → p ≠ new → TwoVersionObligations body invariants p new)
      (initial : invariants new s.machine.heap) :
      AdmissionStep cert invariants s none
        ⟨{ s.machine with resident := fun q => s.machine.resident q ∨ q = new },
          fun p => s.admitted p ∨ p = new⟩

/-- Every local admission is a real load step in the same execution model. -/
theorem admission_actual_step {body : Body} {cert : ScopeCertificate body} {invariants : RepresentationInvariants}
    {s u : AdmissionState} {event : Option Event} (step : AdmissionStep cert invariants s event u) :
    AdmissibleStep body s.machine event u.machine := by
  cases step with
  | execute u event actual same scopeOk published => exact actual
  | admit new own beside initial => exact .load s.machine new

theorem admission_preservation {body : Body} {cert : ScopeCertificate body} {invariants : RepresentationInvariants}
    {s u : AdmissionState} {event : Option Event} (wf : AdmissionWellFormed cert invariants s)
    (step : AdmissionStep cert invariants s event u) : AdmissionWellFormed cert invariants u := by
  rcases wf with ⟨formed, scopeOk, published, accepted, certificates⟩
  cases step with
  | execute u event actual same targetScope targetPublished =>
    have data := invariant_step (local_pairs_cover certificates) published accepted actual
    refine ⟨preservation formed actual, targetScope, targetPublished, ?_, ?_⟩
    · simpa [same] using data
    · simpa [same] using certificates
  | admit new own beside initial =>
    exact ⟨preservation formed (AdmissibleStep.load (body := body) s.machine new), scopeOk,
      (fun k p bound => Or.inl (published k p bound)),
      extend_accepted_state new s.machine.heap accepted initial,
      extend_local_certificates certificates new own beside⟩

/-- Incremental composition for whole histories of admissions, switches and
rollbacks: the initial world quantifies only over initially admitted code. -/
theorem admission_composition {body : Body} (cert : ScopeCertificate body) (invariants : RepresentationInvariants)
    {s u : AdmissionState} {trace : List Event} (wf : AdmissionWellFormed cert invariants s)
    (run : Execution (AdmissionStep cert invariants) s trace u) :
    AdmissionWellFormed cert invariants u ∧
    Execution (Step body .fixed) s.machine trace u.machine ∧
    ∀ sc, Execution (IsolatedStep body cert.regions sc) (scopeView cert.regions sc s.machine)
      (trace.filter (fun e => eventScope e == sc)) (scopeView cert.regions sc u.machine) := by
  induction run with
  | nil => exact ⟨wf, .nil _, fun _ => .nil _⟩
  | @cons s mid u event trace first rest ih =>
    have actual := admission_actual_step first
    have next := admission_preservation wf first
    obtain ⟨final, fixedRest, scopeRest⟩ := ih next
    refine ⟨final, .cons (fixed_step wf.1 actual) fixedRest, ?_⟩
    intro sc
    have projected := scope_step cert sc wf.1 wf.2.1 actual
    have combined := Execution.cons projected (scopeRest sc)
    cases event with
    | none => simpa [scopeLabel] using combined
    | some e =>
      by_cases same : eventScope e = sc <;> simpa [scopeLabel, same] using combined

end Replacement

namespace Replacement

/-- The admitted family may grow without a finite bound. Each moment keeps
its currently admitted invariants; the reference and scope runs are explicit
infinite projections of the same running state stream. -/
theorem infinite_admission_composition {body : Body} (cert : ScopeCertificate body)
    (invariants : RepresentationInvariants) (states : Nat → AdmissionState) (labels : Nat → Option Event)
    (initial : AdmissionWellFormed cert invariants (states 0))
    (run : Run (AdmissionStep cert invariants) states labels) :
    (∀ n, AdmissionWellFormed cert invariants (states n)) ∧
    InfiniteVersionConsistent body (fun n => (states n).machine) labels ∧
    ∀ sc, Run (IsolatedStep body cert.regions sc)
      (fun n => scopeView cert.regions sc (states n).machine) (fun n => scopeLabel sc (labels n)) := by
  have formed : ∀ n, AdmissionWellFormed cert invariants (states n) := by
    intro n
    induction n with
    | zero => exact initial
    | succ n ih => exact admission_preservation ih (run n)
  refine ⟨formed, ?_, ?_⟩
  · intro n
    exact fixed_step (formed n).1 (admission_actual_step (run n))
  · intro sc n
    exact scope_step cert sc (formed n).1 (formed n).2.1 (admission_actual_step (run n))

end Replacement
