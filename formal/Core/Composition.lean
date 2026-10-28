import Core.Separation

namespace Replacement

/-- A common representation invariant and source-function contract carried by
an installed version's summary. New versions inherit this envelope; checking
only their predecessor's concrete commands is insufficient. -/
structure Envelope where
  invariant : Heap → Prop
  members : Provider → Prop

/-- Local semantic certificate. Preservation is relative to the common
invariant, not a fresh invariant that forgets earlier versions. -/
def Respects (body : Body) (env : Envelope) (p : Provider) : Prop :=
  ∀ e l c r n h, body p e l c r n → env.invariant h →
    env.invariant (execute c h).1

def Covered (body : Body) (env : Envelope) : Prop :=
  ∀ p, env.members p → Respects body env p

def extendEnvelope (env : Envelope) (p : Provider) : Envelope :=
  { env with members := fun q => env.members q ∨ q = p }

/-- One new certificate extends a proved running-system summary. Existing
members need no new proofs, and the old invariant is retained exactly. -/
theorem extend_covered (body : Body) (env : Envelope) (p : Provider)
    (old : Covered body env) (new : Respects body env p) :
    Covered body (extendEnvelope env p) := by
  intro q member
  rcases member with hq | rfl
  · exact old q hq
  · exact new

/-- Semantic component composition over arbitrarily many members and threads.
The original interleaving is kept, including all accepted data effects. -/
theorem invariant_step {body : Body} {env : Envelope} {s u : State} {a : Option Event}
    (covered : Covered body env)
    (published : ∀ k p, s.bindings k = some p → env.members p)
    (valid : env.invariant s.heap) (step : AdmissibleStep body s a u) :
    env.invariant u.heap := by
  cases step with
  | begin => exact valid
  | finish => exact valid
  | load => exact valid
  | retire => exact valid
  | publish => exact valid
  | action t o e p c next active declared bound run =>
    exact covered p (published _ p bound) e o.localState c _ next s.heap run valid

def EnvelopeStep (body : Body) (env : Envelope) (s : State) (a : Option Event) (u : State) : Prop :=
  AdmissibleStep body s a u ∧
  (∀ k p, s.bindings k = some p → env.members p) ∧
  (∀ k p, u.bindings k = some p → env.members p)

theorem system_invariant {body : Body} {env : Envelope} {s u : State} {trace : List Event}
    (covered : Covered body env) (valid : env.invariant s.heap)
    (run : Execution (EnvelopeStep body env) s trace u) : env.invariant u.heap := by
  induction run with
  | nil => exact valid
  | cons step rest ih => exact ih (invariant_step covered step.2.1 valid step.1)

/-- A common accepted-state envelope makes return to any retained historical
version safe for data. This does not rewind current values or I/O. -/
theorem backward_acceptance {body : Body} {env : Envelope} {s u : State} {trace : List Event}
    (covered : Covered body env) (valid : env.invariant s.heap)
    (run : Execution (EnvelopeStep body env) s trace u)
    (accepts : Provider → Heap → Prop)
    (old : Provider) (contract : ∀ h, env.invariant h → accepts old h) : accepts old u.heap :=
  contract u.heap (system_invariant covered valid run)

inductive TrustTier where
  | verified | trusted | native
  deriving DecidableEq

/-- Proof evidence is supplied for verified bodies; other tiers are explicit
contract assumptions. No assertion of Linux verifier or compiler correctness
is hidden in this interface. -/
structure MixedEvidence (body : Body) (env : Envelope) where
  tier : Provider → TrustTier
  verified : ∀ p, env.members p → tier p = .verified → Respects body env p
  assumed : ∀ p, env.members p → tier p ≠ .verified → Respects body env p

theorem mixed_covered {body : Body} {env : Envelope} (evidence : MixedEvidence body env) :
    Covered body env := by
  intro p hp
  by_cases verified : evidence.tier p = .verified
  · exact evidence.verified p hp verified
  · exact evidence.assumed p hp verified

/-- Promoting any member to verified discharges its former assumption. The
remaining contract assumptions can only shrink. -/
theorem promotion_reduces_assumptions (tier : Provider → TrustTier) (p q : Provider)
    (unverified : (fun r => if r = p then TrustTier.verified else tier r) q ≠ .verified) :
    tier q ≠ .verified := by
  by_cases same : q = p
  · simp [same] at unverified
  · simpa [same] using unverified

/-- Running-system data safety together with fixed-configuration traces,
conditional exactly on the stated evidence for its trust tiers. -/
theorem mixed_system_soundness {body : Body} {env : Envelope} {s u : State} {trace : List Event}
    (evidence : MixedEvidence body env) (wf : WellFormed s) (valid : env.invariant s.heap)
    (run : Execution (EnvelopeStep body env) s trace u) :
    VersionConsistent body s trace ∧ env.invariant u.heap :=
  ⟨core_soundness wf (execution_weaken (fun _ _ _ h => h.1) run),
    system_invariant (mixed_covered evidence) valid run⟩

end Replacement

namespace Replacement

def CertifiedRunningStep {body : Body} (cert : ScopeCertificate body) (env : Envelope)
    (s : State) (a : Option Event) (u : State) : Prop :=
  SeparatedStep cert s a u ∧ EnvelopeStep body env s a u

/-- The headline applies to the running system, with any number of scopes,
versions and interleaved operations. Local certificates provide a shared
accepted-state envelope and separation; there is no memory mediation. -/
theorem running_system_guarantees {body : Body} (cert : ScopeCertificate body)
    (env : Envelope) (evidence : MixedEvidence body env)
    {s u : State} {trace : List Event} (wf : WellFormed s) (valid : env.invariant s.heap)
    (run : Execution (CertifiedRunningStep cert env) s trace u) :
    VersionConsistent body s trace ∧ env.invariant u.heap ∧
    ∀ sc, Execution (IsolatedStep body cert.regions sc) (scopeView cert.regions sc s)
      (trace.filter (fun e => eventScope e == sc)) (scopeView cert.regions sc u) := by
  have envelopeRun := execution_weaken (fun _ _ _ h => h.2) run
  have separationRun := execution_weaken (fun _ _ _ h => h.1) run
  have safety := mixed_system_soundness evidence wf valid envelopeRun
  exact ⟨safety.1, safety.2, fun sc => per_scope_refinement cert sc wf separationRun⟩

end Replacement
