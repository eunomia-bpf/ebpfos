import Core.TwoVersion

namespace Replacement.LocalTrust

/-- The direction of a preservation obligation matters: the writer is checked
against the reader's declared invariant, even when the reader is native. -/
inductive Obligation where
  | own (provider : Provider)
  | preserves (writer reader : Provider)
  | effects (left right : Provider)

def Holds (body : Body) (invariants : RepresentationInvariants) : Obligation → Prop
  | .own p => PreservesOwn body invariants p
  | .preserves p q => PreservesPeer body invariants p q
  | .effects p q => IdenticalBodies body p q ∨
      ∀ e f l m c d r s n k, body p e l c r n → body q f m d s k → Independent c d

def Relevant (members : Provider → Prop) : Obligation → Prop
  | .own p => members p
  | .preserves p q | .effects p q => members p ∧ members q ∧ p ≠ q

/-- Representation preservation is a writer obligation. Comparing two actual
effect bodies requires both to be verified; a native peer remains an explicit
assumption even after the other body is promoted. -/
def Checked (tier : Provider → TrustTier) : Obligation → Prop
  | .own p | .preserves p _ => tier p = .verified
  | .effects p q => tier p = .verified ∧ tier q = .verified

structure Evidence (body : Body) (invariants : RepresentationInvariants)
    (tier : Provider → TrustTier) (obligations : Obligation → Prop) : Prop where
  proved : ∀ obligation, obligations obligation → Checked tier obligation → Holds body invariants obligation
  assumed : ∀ obligation, obligations obligation → ¬ Checked tier obligation → Holds body invariants obligation

theorem discharge {body invariants tier obligations}
    (evidence : Evidence body invariants tier obligations) :
    ∀ obligation, obligations obligation → Holds body invariants obligation := by
  intro obligation relevant
  by_cases checked : Checked tier obligation
  · exact evidence.proved obligation relevant checked
  · exact evidence.assumed obligation relevant checked

theorem local_obligations {body invariants members}
    (certificates : LocalCertificates body invariants members) :
    ∀ obligation, Relevant members obligation → Holds body invariants obligation := by
  intro obligation relevant
  cases obligation with
  | own p => exact certificates.own p relevant
  | preserves p q => exact (certificates.peers p q relevant.1 relevant.2.1 relevant.2.2).oldPreservesNew
  | effects p q => exact (certificates.peers p q relevant.1 relevant.2.1 relevant.2.2).effects

theorem certificates {body invariants members}
    (obligations : ∀ obligation, Relevant members obligation → Holds body invariants obligation) :
    LocalCertificates body invariants members := by
  refine ⟨(fun p member => obligations (.own p) member), ?_⟩
  intro p q left right different
  exact ⟨obligations (.own p) left, obligations (.own q) right,
    obligations (.preserves p q) ⟨left, right, different⟩,
    obligations (.preserves q p) ⟨right, left, Ne.symm different⟩,
    obligations (.effects p q) ⟨left, right, different⟩⟩

theorem mixed_certificates {body invariants tier members}
    (evidence : Evidence body invariants tier (Relevant members)) :
    LocalCertificates body invariants members := certificates (discharge evidence)

def promote (tier : Provider → TrustTier) (provider : Provider) : Provider → TrustTier :=
  fun p => if p = provider then .verified else tier p

theorem checked_monotone (tier : Provider → TrustTier) (provider : Provider) (obligation : Obligation)
    (checked : Checked tier obligation) : Checked (promote tier provider) obligation := by
  have keep : ∀ p, tier p = .verified → promote tier provider p = .verified := by
    intro p verified
    simp [promote, verified]
  cases obligation with
  | own p => exact keep p checked
  | preserves p q => exact keep p checked
  | effects p q => exact ⟨keep p checked.1, keep q checked.2⟩

/-- No old assumption is an argument here. Old checked proofs are reused;
newly checked obligations need proofs; only still-unchecked obligations are
assumed. This includes effect pairs with an unverified peer. -/
theorem promotion {body invariants tier obligations} (provider : Provider)
    (oldProofs : ∀ obligation, obligations obligation → Checked tier obligation → Holds body invariants obligation)
    (newProofs : ∀ obligation, obligations obligation → Checked (promote tier provider) obligation →
      ¬ Checked tier obligation → Holds body invariants obligation)
    (remaining : ∀ obligation, obligations obligation → ¬ Checked (promote tier provider) obligation →
      Holds body invariants obligation) :
    Evidence body invariants (promote tier provider) obligations := by
  refine ⟨?_, remaining⟩
  intro obligation relevant checked
  by_cases old : Checked tier obligation
  · exact oldProofs obligation relevant old
  · exact newProofs obligation relevant checked old

theorem assumptions_shrink (tier : Provider → TrustTier) (provider : Provider) (obligation : Obligation)
    (remaining : ¬ Checked (promote tier provider) obligation) : ¬ Checked tier obligation :=
  fun checked => remaining (checked_monotone tier provider obligation checked)

theorem promoted_writer_checked (tier : Provider → TrustTier) (writer reader : Provider) :
    Checked (promote tier writer) (.own writer) ∧
    Checked (promote tier writer) (.preserves writer reader) := by
  simp [Checked, promote]

theorem native_peer_still_assumed (tier : Provider → TrustTier) (writer reader : Provider)
    (different : reader ≠ writer) (native : tier reader ≠ .verified) :
    ¬ Checked (promote tier writer) (.effects writer reader) := by
  simp [Checked, promote, different, native]

/-- Only obligations made relevant by this admission need new evidence.
In particular no old pair or future provider is rechecked. -/
def Added (members : Provider → Prop) (provider : Provider) (obligation : Obligation) : Prop :=
  Relevant (fun p => members p ∨ p = provider) obligation ∧ ¬ Relevant members obligation

theorem extend_evidence {body invariants tier members} (provider : Provider)
    (old : Evidence body invariants tier (Relevant members))
    (new : Evidence body invariants tier (Added members provider)) :
    Evidence body invariants tier (Relevant (fun p => members p ∨ p = provider)) := by
  constructor
  · intro obligation relevant checked
    by_cases previous : Relevant members obligation
    · exact old.proved obligation previous checked
    · exact new.proved obligation ⟨relevant, previous⟩ checked
  · intro obligation relevant unchecked
    by_cases previous : Relevant members obligation
    · exact old.assumed obligation previous unchecked
    · exact new.assumed obligation ⟨relevant, previous⟩ unchecked

theorem extend_certificates {body invariants tier members} (provider : Provider)
    (old : LocalCertificates body invariants members)
    (new : Evidence body invariants tier (Added members provider)) :
    LocalCertificates body invariants (fun p => members p ∨ p = provider) := by
  apply certificates
  intro obligation relevant
  by_cases previous : Relevant members obligation
  · exact local_obligations old obligation previous
  · exact discharge new obligation ⟨relevant, previous⟩

end Replacement.LocalTrust
