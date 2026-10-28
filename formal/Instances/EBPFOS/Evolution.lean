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

/-- The deployed body obligations also support a whole retained-return
episode. Native boundary, lease and ownership contracts remain explicit;
the caller need not supply an already prepared request. -/
theorem certified_complete_return (regions : Regions) (invariants : RepresentationInvariants)
    (layout : Provider → Entry → Nat) {s current : Evolution.Machine} {trace : List RunningObservation}
    (capability : RollbackCapability) (captured : capability.before = s.system.world.machine.bindings)
    (wf : Objects.SystemWellFormed s.system) (calls : Objects.CallsLive s.system.world)
    (types : Objects.LayoutsValid layout s.system.world)
    (published : ∀ key provider, s.system.world.machine.bindings key = some provider → s.admitted provider)
    (accepted : allRepresentations s.admitted invariants s.system.world.machine.heap)
    (run : Execution (Evolution.RetainedStep (leafScope result regions) invariants layout [capability]) s trace current)
    (quiet : Quiescent current.system.world.machine capability.transaction.writes)
    (ordered : DependentsGone current.system.registry capability.transaction.writes)
    (required : List Key)
    (oldProvided : ∀ key ∈ required, touches capability.transaction.writes key → ∃ provider, capability.before key = some provider)
    (runnable : Runnable required current.system.world.machine.resident current.system.world.machine.bindings)
    (id : Nat) (fresh : current.requests id = none) :
    ∃ final, Evolution.Steps (Evolution.AvailableStep (leafScope result regions) invariants layout [capability] required)
      ((inversePatch capability.transaction.writes capability.before).length + 3) current
      [.switching (.invoke id capability.transaction.scope), .switching (.response id true)] final ∧
      final.requests id = none ∧ final.system.world.machine.heap = current.system.world.machine.heap ∧
      (∀ key, touches capability.transaction.writes key → final.system.world.machine.bindings key = capability.before key) ∧
      (∀ key, ¬ touches capability.transaction.writes key → final.system.world.machine.bindings key = current.system.world.machine.bindings key) := by
  obtain ⟨final, episode, safe, closed, objects, references, data, restored, frame⟩ := Evolution.complete_return
    (leafScope result regions) invariants layout capability captured
    (initial_world regions invariants layout s wf calls types published accepted) run quiet ordered required
    oldProvided runnable id fresh
  exact ⟨final, episode, closed, data, restored, frame⟩

end Replacement.EBPFOS.Evolving
