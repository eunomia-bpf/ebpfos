import Instances.EBPFOS.MixedTrust

namespace Replacement.EBPFOS.MixedTrust

/-- Actual scalar compiler evidence discharges verified body contracts. The
native transition, safety, private-work and scheduling certificates stay
explicit; loading a verified scalar leaf supplies none of those automatically. -/
theorem certified_implementation_response {Machine : Type}
    (compiled : Provider → Bool) (native : Body) (certificate : ScopeCertificate native)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat)
    (held : List RollbackCapability) (id : Nat)
    (machineStep : Machine → Option RunningObservation → Machine → Prop)
    (bridge : ExecutionBridge machineStep (EvolutionTrust.Step (scopeCertificate compiled certificate) invariants layout held))
    (progress : EvolutionTrust.PrivateProgress bridge id)
    (states : Nat → Machine) (labels : Nat → Option RunningObservation)
    (safe : bridge.memorySafe (states 0))
    (verified : ∀ p, (bridge.decode (states 0)).tier p = .verified → compiled p = true)
    (nativeContracts : ∀ obligation, LocalTrust.Relevant (bridge.decode (states 0)).running.admitted obligation →
      ¬ LocalTrust.Checked (bridge.decode (states 0)).tier obligation → LocalTrust.Holds (body compiled native) invariants obligation)
    (system : Objects.SystemWellFormed (bridge.decode (states 0)).running.system)
    (calls : Objects.CallsLive (bridge.decode (states 0)).running.system.world)
    (types : Objects.LayoutsValid layout (bridge.decode (states 0)).running.system.world)
    (scope : ScopeAdmitted (scopeCertificate compiled certificate) (bridge.decode (states 0)).running.system.world.machine)
    (published : ∀ key provider, (bridge.decode (states 0)).running.system.world.machine.bindings key = some provider →
      (bridge.decode (states 0)).running.admitted provider)
    (accepted : allRepresentations (bridge.decode (states 0)).running.admitted invariants
      (bridge.decode (states 0)).running.system.world.machine.heap)
    (pending : (bridge.decode (states 0)).running.requests id ≠ none)
    (run : Run machineStep states labels)
    (fair : FairProgress.WeaklyFair (fun n => HiddenProgress.rank progress.budget
      (EvolutionTrust.primary bridge id states labels n) (progress.remaining (states n)))
      (EvolutionTrust.implementationWork progress states labels)) :
    ∃ turn decision, labels turn = some (.switching (.response id decision)) := by
  have wf := initial_world compiled native certificate invariants layout (bridge.decode (states 0))
    verified nativeContracts system calls types scope published accepted
  exact (EvolutionTrust.fair_endpoint progress states labels safe wf pending run fair).2.2.2.2.2.2

end Replacement.EBPFOS.MixedTrust
