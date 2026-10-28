import Core.Composition

namespace Replacement

/-- Promotion needs a proof for the promoted body and assumptions ONLY for
members still unverified. The old assumption for the promoted body is absent
from the theorem's hypotheses. -/
theorem promoted_coverage {body : Body} {env : Envelope} (tier : Provider → TrustTier) (promoted : Provider)
    (verified : ∀ p, env.members p → tier p = .verified → Respects body env p)
    (newProof : env.members promoted → Respects body env promoted)
    (remaining : ∀ p, env.members p → p ≠ promoted → tier p ≠ .verified → Respects body env p) :
    Covered body env := by
  intro p member
  by_cases same : p = promoted
  · subst p; exact newProof member
  · by_cases checked : tier p = .verified
    · exact verified p member checked
    · exact remaining p member same checked

def MixedStep {S E : Type} (verified environment : S → Option E → S → Prop)
    (s : S) (event : Option E) (u : S) : Prop := verified s event u ∨ environment s event u

/-- A verified body inside unverified code keeps a system invariant only if
its surrounding code preserves the verifier's assumptions. -/
theorem verified_with_environment {S E : Type} (verified environment : S → Option E → S → Prop)
    (safe : S → Prop)
    (bodyProof : ∀ s event u, safe s → verified s event u → safe u)
    (environmentContract : ∀ s event u, safe s → environment s event u → safe u)
    {s u : S} {trace : List E} (initial : safe s)
    (run : Execution (MixedStep verified environment) s trace u) : safe u := by
  induction run with
  | nil => exact initial
  | cons first rest ih =>
    apply ih
    rcases first with checked | other
    · exact bodyProof _ _ _ initial checked
    · exact environmentContract _ _ _ initial other

/-- Counterexample to an unconditional verified-tier claim: verified identity
steps cannot stop an unconstrained environment from corrupting shared state. -/
theorem unverified_environment_counterexample :
    ∃ (verified environment : Bool → Option Unit → Bool → Prop),
      (∀ s event u, s = true → verified s event u → u = true) ∧
      Execution (MixedStep verified environment) true [()] false := by
  let verified := fun (s : Bool) (_ : Option Unit) (u : Bool) => u = s
  let environment := fun (_ : Bool) (_ : Option Unit) (u : Bool) => u = false
  refine ⟨verified, environment, ?_, ?_⟩
  · intro s event u initial same
    exact same.trans initial
  · exact Execution.cons (a := some ()) (Or.inr rfl) (.nil false)

end Replacement
