import Core.ObjectSystem
import Core.Capabilities

namespace Replacement.Objects

def coreView (s : System) : SystemState := ⟨s.world.machine, s.registry, s.shared⟩

def replaceSystem (s : System) (next : SystemState) : System :=
  ⟨{ s.world with machine := next.machine }, next.registry, next.shared⟩

/-- Existing core protocol steps preserve object ownership and methods. This
lifts their actual transition, rather than assuming an object-system result. -/
theorem lift_core_step {body : Body} (s : System) (next : SystemState) {event : Option Event}
    (actual : Replacement.SystemStep body (coreView s) event next)
    (borrowed : EntryReference s.world event) : SystemStep body s event (replaceSystem s next) := by
  cases actual with
  | thread next event actual same =>
    exact .world s _ event (.ordinary s.world _ event actual rfl rfl borrowed) (Or.inl same)
  | link next actual lifecycle =>
    exact .world s _ none (.ordinary s.world _ none actual rfl rfl trivial) (Or.inr ⟨_, lifecycle⟩)
  | lifecycle next event actual same =>
    apply SystemStep.lifecycle s (replaceSystem s next) event actual
    change ({ s.world with machine := next.machine } : World) = s.world
    rw [same]
    rfl

/-- Returning the factory changes future selection, not existing objects.
Required entries created since the checkpoint need no old snapshot binding:
only touched keys must have a saved runnable provider. -/
theorem factory_return (body : Body) (s : System) (capability : RollbackCapability)
    (held : List RollbackCapability) (member : capability ∈ held)
    (wf : SystemWellFormed s) (calls : CallsLive s.world)
    (layout : Provider → Entry → Nat) (types : LayoutsValid layout s.world)
    (valid : CapabilitiesValid ⟨s.world.machine, held⟩)
    (quiet : Quiescent s.world.machine capability.transaction.writes)
    (ordered : DependentsGone s.registry capability.transaction.writes)
    (required : List Key)
    (oldProvided : ∀ key ∈ required, touches capability.transaction.writes key → ∃ provider, capability.before key = some provider)
    (current : Runnable required s.world.machine.resident s.world.machine.bindings) :
    ∃ u, SystemStep body s none u ∧ SystemWellFormed u ∧ CallsLive u.world ∧ LayoutsValid layout u.world ∧
      u.world.objects = s.world.objects ∧ u.world.references = s.world.references ∧
      u.world.machine.heap = s.world.machine.heap ∧
      Runnable required u.world.machine.resident u.world.machine.bindings ∧
      (∀ key, touches capability.transaction.writes key → u.world.machine.bindings key = capability.before key) ∧
      (∀ key, ¬ touches capability.transaction.writes key → u.world.machine.bindings key = s.world.machine.bindings key) := by
  have coreWellFormed : Replacement.SystemWellFormed (coreView s) := ⟨wf.1.1, wf.2⟩
  obtain ⟨next, actual, coreFinal, data, restored, frame⟩ :=
    retained_system_return (body := body) (coreView s) capability held member coreWellFormed valid quiet ordered
  let u := replaceSystem s next
  have lifted : SystemStep body s none u := lift_core_step s next actual trivial
  have final := system_preservation wf lifted
  have safeCalls := calls_preserved wf.1 calls (system_world_step wf lifted)
  refine ⟨u, lifted, final, safeCalls, types, rfl, rfl, data, ?_, restored, frame⟩
  intro key included
  by_cases touched : touches capability.transaction.writes key
  · obtain ⟨provider, bound⟩ := oldProvided key included touched
    have selected := (restored key touched).trans bound
    exact ⟨provider, selected, final.1.1.1 key provider selected⟩
  · obtain ⟨provider, bound, resident⟩ := current key included
    have selected := (frame key touched).trans bound
    exact ⟨provider, selected, final.1.1.1 key provider selected⟩

end Replacement.Objects

namespace Replacement.Objects

/-- Once callers, references and dependency consumers have drained, removal
is an actual coupled-system step and does not rewind any ordinary data. -/
theorem system_removal_available (body : Body) (s : System) (id : Nat) (descriptor : Descriptor)
    (wf : SystemWellFormed s) (calls : CallsLive s.world) (live : s.world.objects id = some descriptor)
    (unreferenced : ∀ reference, s.world.references reference ≠ some id)
    (quiet : NoUsers s.world.machine id) (ordered : DependentsGone s.registry descriptor.installed) :
    ∃ u, SystemStep body s none u ∧ SystemWellFormed u ∧ CallsLive u.world ∧
      u.world.objects id = none ∧ u.world.machine.heap = s.world.machine.heap ∧
      ∀ entry, u.world.machine.bindings ⟨.object id, entry⟩ = none := by
  let patch := inversePatch descriptor.installed empty
  let world := remove s.world id descriptor
  let registry := { s.registry with bindings := applyPatch patch s.registry.bindings }
  have shared : world.machine.bindings = registry.bindings := by simp [world, registry, remove, patch, s.shared]
  let u : System := ⟨world, registry, shared⟩
  have actual := Step.remove (body := body) s.world id descriptor live unreferenced quiet
  have orderedInverse : DependentsGone s.registry patch := by
    intro index lease found phase entry declared touched
    obtain ⟨edit, member, equal⟩ := touched
    obtain ⟨original, originalMember, same⟩ := inverse_keys descriptor.installed empty edit member
    exact ordered index lease found phase entry declared ⟨original, originalMember, same.symm.trans equal⟩
  have publish := RegistryStep.publish s.registry patch orderedInverse
  have step : SystemStep body s none u := .world s u none actual (Or.inr ⟨_, publish⟩)
  exact ⟨u, step, system_preservation wf step, calls_preserved wf.1 calls actual,
    by simp [u, world, remove, put], rfl, remove_empty s.world id descriptor (wf.1.2.1 id descriptor live).2⟩

end Replacement.Objects
