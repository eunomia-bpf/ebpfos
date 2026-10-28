import Core
import Instances.EBPFOS.CertifiedLeaves

namespace Replacement.EBPFOS.Evolving

open CertifiedLeaves

/-- The deployed instruction/source family supplies its local certificates;
initialization requires only actual structure, ownership and accepted data. -/
theorem initial_world (regions : Regions) (invariants : RepresentationInvariants)
    (layout : Provider → Entry → Nat) (s : Evolution.Machine)
    (wf : Objects.SystemWellFormed s.system) (calls : Objects.CallsLive s.system.world)
    (types : Objects.LayoutsValid layout s.system.world)
    (published : ∀ key provider, s.system.world.machine.bindings key = some provider → s.admitted provider)
    (accepted : allRepresentations s.admitted invariants s.system.world.machine.heap) :
    Evolution.WellFormed (leafScope result regions) invariants layout s :=
  ⟨wf, calls, types, (by intro key provider bound; trivial), published, accepted,
    deployed_local_contracts invariants s.admitted⟩

/-- Admission discharges own/peer obligations from the deployed certificate
family, and each loaded entry has a constructive complete instruction run.
It is not inferred from verifier acceptance or a sampled result. -/
theorem certified_admission (regions : Regions) (invariants : RepresentationInvariants)
    (layout : Provider → Entry → Nat) (s : Evolution.Machine) (provider : Provider)
    (accepted : invariants provider s.system.world.machine.heap) :
    Evolution.Step (leafScope result regions) invariants layout s none (Evolution.load s provider) ∧
    ∀ entry heap register localState,
      Execution (Scalar.Step (code provider entry)) ⟨0, register, heap, false⟩ [result provider entry]
        ⟨2, BitVec.ofNat 64 (result provider entry), heap, true⟩ ∧
      leafBody result provider entry localState (.emit (result provider entry)) (result provider entry) (localState + 1) := by
  refine ⟨.admit s provider ?_ ?_ accepted, ?_⟩
  · exact (deployed_local_contracts invariants (fun _ => True)).own provider trivial
  · intro p live different
    exact (deployed_local_contracts invariants (fun _ => True)).peers p provider trivial trivial different
  · intro entry heap register localState
    exact compiled_leaf provider entry (code provider entry) (deployed_certificate provider entry) heap register localState

/-- The body-side obligations are discharged, while cold native platform and
ownership contracts remain the explicit premise of the actual transitions. -/
theorem certified_evolution (regions : Regions) (invariants : RepresentationInvariants)
    (layout : Provider → Entry → Nat) {s u : Evolution.Machine} {trace : List RunningObservation}
    (wf : Objects.SystemWellFormed s.system) (calls : Objects.CallsLive s.system.world)
    (types : Objects.LayoutsValid layout s.system.world)
    (published : ∀ key provider, s.system.world.machine.bindings key = some provider → s.admitted provider)
    (accepted : allRepresentations s.admitted invariants s.system.world.machine.heap)
    (run : Execution (Evolution.Step (leafScope result regions) invariants layout) s trace u) :
    Evolution.WellFormed (leafScope result regions) invariants layout u ∧
    Execution (Replacement.Step (leafBody result) .fixed) s.system.world.machine
      (trace.filterMap operationObservation) u.system.world.machine ∧
    Execution Evolution.AtomicStep (Evolution.atomic s) (trace.filterMap switchObservation) (Evolution.atomic u) ∧
    ∀ scope, Execution (IsolatedStep (leafBody result) regions scope)
      (scopeView regions scope s.system.world.machine)
      ((trace.filterMap operationObservation).filter (fun event => eventScope event == scope))
      (scopeView regions scope u.system.world.machine) :=
  Evolution.composition (leafScope result regions) invariants layout
    (initial_world regions invariants layout s wf calls types published accepted) run

end Replacement.EBPFOS.Evolving
