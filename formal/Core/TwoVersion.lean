import Core.Composition

namespace Replacement

/-- A version's representation invariant. The subject remains the running
system; local pairs are the certificates used to compose it. -/
abbrev RepresentationInvariants := Provider → Heap → Prop

def PreservesOwn (body : Body) (invariants : RepresentationInvariants) (p : Provider) : Prop :=
  ∀ e l c r n h, body p e l c r n → invariants p h → invariants p (execute c h).1

/-- One side of the two-version rely/guarantee obligation. Reads, outputs and
pure steps preserve the heap; writes must preserve the peer's invariant. -/
def PreservesPeer (body : Body) (invariants : RepresentationInvariants) (p q : Provider) : Prop :=
  ∀ e l c r n h, body p e l c r n → invariants p h → invariants q h →
    invariants q (execute c h).1

def IdenticalBodies (body : Body) (old new : Provider) : Prop :=
  ∀ e l c r n, body old e l c r n ↔ body new e l c r n

structure TwoVersionObligations (body : Body) (invariants : RepresentationInvariants)
    (old new : Provider) : Prop where
  oldOwn : PreservesOwn body invariants old
  newOwn : PreservesOwn body invariants new
  oldPreservesNew : PreservesPeer body invariants old new
  newPreservesOld : PreservesPeer body invariants new old
  effects : IdenticalBodies body old new ∨
    ∀ e f l m c d r s n k, body old e l c r n → body new f m d s k → Independent c d

/-- Every currently coexisting pair, rather than a transitive leap from two
adjacent concrete versions, supplies its own local obligation. -/
structure LocalCertificates (body : Body) (invariants : RepresentationInvariants)
    (members : Provider → Prop) : Prop where
  own : ∀ p, members p → PreservesOwn body invariants p
  peers : ∀ p q, members p → members q → p ≠ q → TwoVersionObligations body invariants p q

def allRepresentations (members : Provider → Prop) (invariants : RepresentationInvariants) (h : Heap) : Prop :=
  ∀ p, members p → invariants p h

def representationEnvelope (members : Provider → Prop) (invariants : RepresentationInvariants) : Envelope :=
  ⟨allRepresentations members invariants, members⟩

/-- Local two-version preservation implies the existing global envelope
certificate. It does not assume whole-system preservation as a premise. -/
theorem local_pairs_cover {body : Body} {invariants : RepresentationInvariants} {members : Provider → Prop}
    (certificates : LocalCertificates body invariants members) :
    Covered body (representationEnvelope members invariants) := by
  intro p hp e l c r n h run accepted q hq
  by_cases same : p = q
  · subst q
    exact certificates.own p hp e l c r n h run (accepted p hp)
  · exact (certificates.peers p q hp hq same).oldPreservesNew e l c r n h run
      (accepted p hp) (accepted q hq)

theorem independent_symmetry {c d : Command} (independent : Independent c d) : Independent d c := by
  intro h
  obtain ⟨memory, first, second⟩ := independent h
  exact ⟨memory.symm, second, first⟩

def TwoVersionObligations.flip {body : Body} {invariants : RepresentationInvariants}
    {old new : Provider} (pair : TwoVersionObligations body invariants old new) :
    TwoVersionObligations body invariants new old where
  oldOwn := pair.newOwn
  newOwn := pair.oldOwn
  oldPreservesNew := pair.newPreservesOld
  newPreservesOld := pair.oldPreservesNew
  effects := by
    rcases pair.effects with identical | independent
    · exact Or.inl (fun e l c r n => (identical e l c r n).symm)
    · exact Or.inr (by
        intro e f l m c d r s n k first second
        exact independent_symmetry (independent f e m l d c s r k n second first))

/-- Add a version by checking only its own contract and local pairs with the
versions it will actually run beside. Existing pair proofs are reused. -/
theorem extend_local_certificates {body : Body} {invariants : RepresentationInvariants}
    {members : Provider → Prop} (old : LocalCertificates body invariants members) (new : Provider)
    (own : PreservesOwn body invariants new)
    (beside : ∀ p, members p → p ≠ new → TwoVersionObligations body invariants p new)
    :
    LocalCertificates body invariants (fun p => members p ∨ p = new) := by
  constructor
  · intro p hp
    rcases hp with hp | rfl
    · exact old.own p hp
    · exact own
  · intro p q hp hq different
    rcases hp with hp | rfl
    · rcases hq with hq | rfl
      · exact old.peers p q hp hq different
      · exact beside p hp different
    · rcases hq with hq | rfl
      · exact (beside q hq (Ne.symm different)).flip
      · exact False.elim (different rfl)

/-- Installing a new member must establish its invariant on current data;
this is a concrete link/transfer premise, not an unstated consequence of the
old versions' invariants. -/
theorem extend_accepted_state {members : Provider → Prop} {invariants : RepresentationInvariants}
    (new : Provider) (h : Heap) (old : allRepresentations members invariants h)
    (initial : invariants new h) : allRepresentations (fun p => members p ∨ p = new) invariants h := by
  intro p member
  rcases member with member | rfl
  · exact old p member
  · exact initial

/-- The central local-to-global theorem: any number of coexisting versions
and scopes preserve all accepted representations and each scope's trace. -/
theorem two_version_composition {body : Body} (scopeCertificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (members : Provider → Prop)
    (certificates : LocalCertificates body invariants members)
    {s u : State} {trace : List Event} (wf : WellFormed s)
    (initial : allRepresentations members invariants s.heap)
    (run : Execution (CertifiedRunningStep scopeCertificate (representationEnvelope members invariants)) s trace u) :
    VersionConsistent body s trace ∧ allRepresentations members invariants u.heap ∧
    ∀ sc, Execution (IsolatedStep body scopeCertificate.regions sc) (scopeView scopeCertificate.regions sc s)
      (trace.filter (fun e => eventScope e == sc)) (scopeView scopeCertificate.regions sc u) := by
  let evidence : MixedEvidence body (representationEnvelope members invariants) := {
    tier := fun _ => .verified
    verified := fun p hp _ => local_pairs_cover certificates p hp
    assumed := by intro p hp impossible; exact False.elim (impossible rfl) }
  exact running_system_guarantees scopeCertificate _ evidence wf initial run

end Replacement

namespace Replacement

/-- Infinite execution is proved directly, with explicit projected state and
label streams; this is not an extrapolation from a finite test bound. -/
theorem infinite_two_version_composition {body : Body} (scopeCertificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (members : Provider → Prop)
    (certificates : LocalCertificates body invariants members)
    (states : Nat → State) (labels : Nat → Option Event)
    (wf : WellFormed (states 0)) (initial : allRepresentations members invariants (states 0).heap)
    (run : Run (CertifiedRunningStep scopeCertificate (representationEnvelope members invariants)) states labels) :
    InfiniteVersionConsistent body states labels ∧
    (∀ n, allRepresentations members invariants (states n).heap) ∧
    ∀ sc, Run (IsolatedStep body scopeCertificate.regions sc)
      (fun n => scopeView scopeCertificate.regions sc (states n)) (fun n => scopeLabel sc (labels n)) := by
  have formed : ∀ n, WellFormed (states n) := by
    intro n
    induction n with
    | zero => exact wf
    | succ n ih => exact preservation ih (run n).1.1
  have accepted : ∀ n, allRepresentations members invariants (states n).heap := by
    intro n
    induction n with
    | zero => exact initial
    | succ n ih =>
      exact invariant_step (local_pairs_cover certificates) (run n).2.2.1 ih (run n).2.1
  refine ⟨infinite_soundness wf (fun n => (run n).1.1), accepted, ?_⟩
  intro sc n
  exact scope_step scopeCertificate sc (formed n) (run n).1.2.1 (run n).1.1

end Replacement
