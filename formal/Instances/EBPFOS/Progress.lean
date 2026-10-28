import Instances.EBPFOS.Evolution

namespace Replacement.EBPFOS.Progress

open CertifiedLeaves

/-- The exported scalar family discharges body obligations. Scheduling and
native cold-step progress remain explicit; verifier load does not imply them. -/
theorem certified_fair_response (regions : Regions) (invariants : RepresentationInvariants)
    (layout : Provider → Entry → Nat) (held : List RollbackCapability) (id : Nat)
    (states : Nat → Evolution.Response.Watch) (labels : Nat → Option RunningObservation)
    (system : Objects.SystemWellFormed (states 0).running.system)
    (calls : Objects.CallsLive (states 0).running.system.world)
    (types : Objects.LayoutsValid layout (states 0).running.system.world)
    (published : ∀ key provider, (states 0).running.system.world.machine.bindings key = some provider → (states 0).running.admitted provider)
    (accepted : allRepresentations (states 0).running.admitted invariants (states 0).running.system.world.machine.heap)
    (initial : (states 0).completed = false) (pending : (states 0).running.requests id ≠ none)
    (run : Run (Evolution.Response.Step (leafScope result regions) invariants layout held id) states labels)
    (fair : FairProgress.WeaklyFair (fun n => Evolution.Response.fuel (states n) id)
      (Evolution.Response.Productive (leafScope result regions) invariants layout held id states labels)) :
    (∀ n, Evolution.WellFormed (leafScope result regions) invariants layout (states n).running) ∧
    InfiniteVersionConsistent (leafBody result) (fun n => (states n).running.system.world.machine)
      (fun n => (labels n).bind operationObservation) ∧
    (∃ turn decision, labels turn = some (.switching (.response id decision))) := by
  have joined := Evolution.Response.fair_running_system (leafScope result regions) invariants layout held id states labels
    (Evolving.initial_world regions invariants layout (states 0).running system calls types published accepted)
    initial pending run fair
  exact ⟨joined.1, joined.2.1, joined.2.2.2.2⟩

end Replacement.EBPFOS.Progress
