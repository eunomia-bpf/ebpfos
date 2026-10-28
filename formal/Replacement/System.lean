import Replacement.Lifecycle

namespace Replacement

/-- Thread execution and dependency lifecycles share ONE binding table.
The equality is mathematical representation, not an identity check in code. -/
structure SystemState where
  machine : State
  registry : Registry
  shared : machine.bindings = registry.bindings

/-- Ordinary execution, atomic link publication, and cold preparation may all
interleave. A link must satisfy both the thread and dependency disciplines. -/
inductive SystemStep (body : Body) :
    SystemState → Option Event → SystemState → Prop where
  | thread (s u : SystemState) (a : Option Event)
      (step : AdmissibleStep body s.machine a u.machine)
      (registry : u.registry = s.registry) : SystemStep body s a u
  | link (s u : SystemState)
      (step : AdmissibleStep body s.machine none u.machine)
      (lifecycle : RegistryStep s.registry (some .publish) u.registry) :
      SystemStep body s none u
  | lifecycle (s u : SystemState) (a : Option LinkEvent)
      (step : RegistryStep s.registry a u.registry)
      (machine : u.machine = s.machine) : SystemStep body s none u

def SystemWellFormed (s : SystemState) : Prop :=
  WellFormed s.machine ∧ RegistryWellFormed s.registry

/-- Joint soundness and preservation for the coupled concurrent system. -/
theorem system_simulation {body : Body} {s u : SystemState} {tr : List Event}
    (wf : SystemWellFormed s) (run : Execution (SystemStep body) s tr u) :
    Execution (Step body .fixed) s.machine tr u.machine ∧ SystemWellFormed u := by
  induction run with
  | nil => exact ⟨.nil _, wf⟩
  | @cons s mid u a tr step rest ih =>
    cases step with
    | thread mid a step registry =>
      have next : SystemWellFormed mid := ⟨preservation wf.1 step, by simpa [registry] using wf.2⟩
      obtain ⟨tail, final⟩ := ih next
      exact ⟨.cons (fixed_step wf.1 step) tail, final⟩
    | link mid step lifecycle =>
      have next : SystemWellFormed mid := ⟨preservation wf.1 step, registry_preservation wf.2 lifecycle⟩
      obtain ⟨tail, final⟩ := ih next
      exact ⟨.cons (fixed_step wf.1 step) tail, final⟩
    | lifecycle mid a step machine =>
      have next : SystemWellFormed mid := ⟨by simpa [machine] using wf.1, registry_preservation wf.2 step⟩
      obtain ⟨tail, final⟩ := ih next
      exact ⟨by simpa [machine] using tail, final⟩

theorem system_soundness {body : Body} {s u : SystemState} {tr : List Event}
    (wf : SystemWellFormed s) (run : Execution (SystemStep body) s tr u) :
    VersionConsistent body s.machine tr :=
  ⟨tr, ⟨u.machine, (system_simulation wf run).1⟩, rfl⟩

end Replacement
