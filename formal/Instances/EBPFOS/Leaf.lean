import Instances.EBPFOS.Scalar

namespace Replacement.EBPFOS

/-- The LLVM source leaf's observable command. Source results are supplied by
the exported whole-definition certificate, not inferred from verifier load. -/
def leafBody (value : Provider → Entry → Nat) : Body :=
  fun p e localState command result next =>
    command = .emit (value p e) ∧ result = value p e ∧ next = localState + 1

def leafScope (value : Provider → Entry → Nat) (regions : Regions) : ScopeCertificate (leafBody value) where
  regions := regions
  admitted := fun _ _ => True
  footprint := by
    intro sc p e localState command result next admitted run
    obtain ⟨rfl, _, _⟩ := run
    trivial

def leafCertificates (value : Provider → Entry → Nat) (invariants : RepresentationInvariants)
    (members : Provider → Prop) : LocalCertificates (leafBody value) invariants members where
  own := by
    intro p live e l c r n h run accepted
    obtain ⟨rfl, _, _⟩ := run
    exact accepted
  peers := by
    intro p q hp hq different
    have own : ∀ p, PreservesOwn (leafBody value) invariants p := by
      intro p e l c r n h run accepted
      obtain ⟨rfl, _, _⟩ := run
      exact accepted
    refine ⟨own p, own q, ?_, ?_, Or.inr ?_⟩
    · intro e l c r n h run accepted peer
      obtain ⟨rfl, _, _⟩ := run
      exact peer
    · intro e l c r n h run accepted peer
      obtain ⟨rfl, _, _⟩ := run
      exact peer
    · intro e f l m c d r s n k first second
      obtain ⟨rfl, _, _⟩ := first
      obtain ⟨rfl, _, _⟩ := second
      exact fun _ => ⟨rfl, rfl, rfl⟩

/-- A compiled leaf produces precisely the command certified for its source,
for every initial heap and register value. No extra operation is executed. -/
theorem compiled_leaf {value : Provider → Entry → Nat} (p : Provider) (e : Entry)
    (code : Scalar.Program) (certificate : Scalar.Certificate code (value p e))
    (h : Heap) (r : Scalar.Word) (localState : Nat) :
    Execution (Scalar.Step code) ⟨0, r, h, false⟩ [value p e]
      ⟨2, BitVec.ofNat 64 (value p e), h, true⟩ ∧
    leafBody value p e localState (.emit (value p e)) (value p e) (localState + 1) :=
  ⟨Scalar.scalar_terminates certificate h r, rfl, rfl, rfl⟩

/-- Every admitted configuration of certified scalar leaves gets the same
scoped theorem. The cold boundary, dependency and retained-code disciplines
remain the explicit runtime contract, shared by all trust tiers. -/
theorem leaf_running_system (value : Provider → Entry → Nat) (regions : Regions)
    (invariants : RepresentationInvariants) (members : Provider → Prop)
    {s u : State} {trace : List Event} (wf : WellFormed s)
    (accepted : allRepresentations members invariants s.heap)
    (run : Execution (CertifiedRunningStep (leafScope value regions)
      (representationEnvelope members invariants)) s trace u) :
    VersionConsistent (leafBody value) s trace ∧ allRepresentations members invariants u.heap ∧
    ∀ sc, Execution (IsolatedStep (leafBody value) regions sc) (scopeView regions sc s)
      (trace.filter (fun event => eventScope event == sc)) (scopeView regions sc u) :=
  two_version_composition (leafScope value regions) invariants members
    (leafCertificates value invariants members) wf accepted run

end Replacement.EBPFOS
