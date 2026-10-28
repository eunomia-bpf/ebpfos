import Instances.EBPFOS.Evolution

namespace Replacement.EBPFOS.MixedTrust

open CertifiedLeaves

/-- Which bodies have scalar compiler certificates is fixed independently of
their proof tier. Promotion never changes the body that executes. -/
def body (compiled : Provider → Bool) (native : Body) : Body :=
  fun p e l c r n => if compiled p then leafBody result p e l c r n else native p e l c r n

def scopeCertificate (compiled : Provider → Bool) {native : Body} (certificate : ScopeCertificate native) :
    ScopeCertificate (body compiled native) where
  regions := certificate.regions
  admitted := certificate.admitted
  footprint := by
    intro scope p e l c r n admitted run
    by_cases leaf : compiled p = true
    · have action : leafBody result p e l c r n := by simpa [body, leaf] using run
      obtain ⟨rfl, _, _⟩ := action
      trivial
    · exact certificate.footprint scope p e l c r n admitted (by simpa [body, leaf] using run)

/-- Checked contracts are proved from the actual scalar source semantics.
Native writers and effect pairs involving native bodies are not inferred. -/
theorem checked_contracts (compiled : Provider → Bool) (native : Body)
    (invariants : RepresentationInvariants) (tier : Provider → TrustTier)
    (verified : ∀ p, tier p = .verified → compiled p = true)
    (obligation : LocalTrust.Obligation) (checked : LocalTrust.Checked tier obligation) :
    LocalTrust.Holds (body compiled native) invariants obligation := by
  cases obligation with
  | own p =>
    intro e l c r n h run accepted
    have action : leafBody result p e l c r n := by simpa [body, verified p checked] using run
    obtain ⟨rfl, _, _⟩ := action
    exact accepted
  | preserves p q =>
    intro e l c r n h run accepted peer
    have action : leafBody result p e l c r n := by simpa [body, verified p checked] using run
    obtain ⟨rfl, _, _⟩ := action
    exact peer
  | effects p q =>
    apply Or.inr
    intro e f l m c d r s n k first second
    have left : leafBody result p e l c r n := by simpa [body, verified p checked.1] using first
    have right : leafBody result q f m d s k := by simpa [body, verified q checked.2] using second
    obtain ⟨rfl, _, _⟩ := left
    obtain ⟨rfl, _, _⟩ := right
    exact fun _ => ⟨rfl, rfl, rfl⟩

theorem evidence (compiled : Provider → Bool) (native : Body)
    (invariants : RepresentationInvariants) (tier : Provider → TrustTier) (members : Provider → Prop)
    (verified : ∀ p, tier p = .verified → compiled p = true)
    (nativeContracts : ∀ obligation, LocalTrust.Relevant members obligation →
      ¬ LocalTrust.Checked tier obligation → LocalTrust.Holds (body compiled native) invariants obligation) :
    LocalTrust.Evidence (body compiled native) invariants tier (LocalTrust.Relevant members) :=
  ⟨fun obligation _ checked => checked_contracts compiled native invariants tier verified obligation checked,
    nativeContracts⟩

/-- The selected scalar action has a whole instruction execution using the
actual LLVM/ELF exports. This supplies no execution bridge for native peers. -/
theorem checked_leaf_run (compiled : Provider → Bool) (native : Body) (tier : Provider → TrustTier)
    (verified : ∀ p, tier p = .verified → compiled p = true)
    (p : Provider) (checked : tier p = .verified) (entry : Entry) (heap : Heap)
    (register : Scalar.Word) (localState : Nat) :
    Execution (Scalar.Step (code p entry)) ⟨0, register, heap, false⟩ [result p entry]
      ⟨2, BitVec.ofNat 64 (result p entry), heap, true⟩ ∧
    body compiled native p entry localState (.emit (result p entry)) (result p entry) (localState + 1) := by
  have run := compiled_leaf p entry (code p entry) (deployed_certificate p entry) heap register localState
  exact ⟨run.1, by simpa [body, verified p checked] using run.2⟩

/-- The actual mixed body supplies local evidence at initialization. Native
scope, structure, lifetime and accepted-data facts remain explicit. -/
theorem initial_world (compiled : Provider → Bool) (native : Body) (certificate : ScopeCertificate native)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat) (s : EvolutionTrust.World)
    (verified : ∀ p, s.tier p = .verified → compiled p = true)
    (nativeContracts : ∀ obligation, LocalTrust.Relevant s.running.admitted obligation →
      ¬ LocalTrust.Checked s.tier obligation → LocalTrust.Holds (body compiled native) invariants obligation)
    (system : Objects.SystemWellFormed s.running.system) (calls : Objects.CallsLive s.running.system.world)
    (types : Objects.LayoutsValid layout s.running.system.world)
    (scope : ScopeAdmitted (scopeCertificate compiled certificate) s.running.system.world.machine)
    (published : ∀ key provider, s.running.system.world.machine.bindings key = some provider → s.running.admitted provider)
    (accepted : allRepresentations s.running.admitted invariants s.running.system.world.machine.heap) :
    EvolutionTrust.WellFormed (scopeCertificate compiled certificate) invariants layout s :=
  EvolutionTrust.initial_world (scopeCertificate compiled certificate) invariants layout s system calls types scope
    published accepted (evidence compiled native invariants s.tier s.running.admitted verified nativeContracts)

end Replacement.EBPFOS.MixedTrust
