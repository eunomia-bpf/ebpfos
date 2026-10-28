import Core.Objects
import Core.Staged

namespace Replacement.Objects

/-- Object lifetime and dependency leases share the actual method-binding
store. This is a representation equality, not a run-time identity check. -/
structure System where
  world : World
  registry : Registry
  shared : world.machine.bindings = registry.bindings

def SystemWellFormed (s : System) : Prop := WellFormed s.world ∧ RegistryWellFormed s.registry

inductive SystemStep (body : Body) : System → Option Event → System → Prop where
  | world (s u : System) (event : Option Event) (actual : Step body s.world event u.world)
      (leases : u.registry = s.registry ∨ ∃ event, RegistryStep s.registry event u.registry) :
      SystemStep body s event u
  | lifecycle (s u : System) (event : Option LinkEvent) (actual : RegistryStep s.registry event u.registry)
      (same : u.world = s.world) : SystemStep body s none u

theorem system_preservation {body s u event} (wf : SystemWellFormed s)
    (step : SystemStep body s event u) : SystemWellFormed u := by
  cases step with
  | world u event actual leases =>
    refine ⟨preservation wf.1 actual, ?_⟩
    rcases leases with same | ⟨label, transition⟩
    · simpa [same] using wf.2
    · exact registry_preservation wf.2 transition
  | lifecycle u event actual same => exact ⟨same ▸ wf.1, registry_preservation wf.2 actual⟩

theorem stutter (body : Body) (s : World) (wf : WellFormed s) : Step body s none s :=
  .ordinary s s none (admissible_stutter body s.machine wf.1) rfl rfl trivial

/-- Cold lease work erases to a silent world step. It cannot secretly change
object bindings because the registry and world are coupled through one table. -/
theorem system_world_step {body s u event} (wf : SystemWellFormed s)
    (step : SystemStep body s event u) : Step body s.world event u.world := by
  cases step with
  | world u event actual leases => exact actual
  | lifecycle u event actual same => simpa [same] using stutter body s.world wf.1

theorem system_simulation {body s u trace} (wf : SystemWellFormed s)
    (run : Execution (SystemStep body) s trace u) :
    SystemWellFormed u ∧ Execution (Step body) s.world trace u.world := by
  induction run with
  | nil => exact ⟨wf, .nil _⟩
  | cons first rest ih =>
    obtain ⟨final, history⟩ := ih (system_preservation wf first)
    exact ⟨final, .cons (system_world_step wf first) history⟩

/-- Lifetime safety and scoped dependency ordering hold simultaneously, rather
than for disconnected copies of the entry table. -/
theorem object_system_soundness {body s u trace} (wf : SystemWellFormed s)
    (run : Execution (SystemStep body) s trace u) :
    SystemWellFormed u ∧ VersionConsistent body s.world.machine trace := by
  obtain ⟨final, history⟩ := system_simulation wf run
  exact ⟨final, version_consistency wf.1 history⟩

def CertifiedSystemStep {body : Body} (certificate : ScopeCertificate body) (env : Envelope)
    (s : System) (event : Option Event) (u : System) : Prop :=
  SystemStep body s event u ∧ ScopeAdmitted certificate s.world.machine ∧ ScopeAdmitted certificate u.world.machine ∧
  (∀ key provider, s.world.machine.bindings key = some provider → env.members provider) ∧
  (∀ key provider, u.world.machine.bindings key = some provider → env.members provider)

theorem certified_world_history {body s u trace} (certificate : ScopeCertificate body) (env : Envelope)
    (wf : SystemWellFormed s) (run : Execution (CertifiedSystemStep certificate env) s trace u) :
    Execution (CertifiedStep certificate env) s.world trace u.world := by
  induction run with
  | nil => exact .nil _
  | cons first rest ih =>
    have actual := system_world_step wf first.1
    exact .cons ⟨actual, first.2⟩ (ih (system_preservation wf first.1))

/-- The local two-version proof method extends to object creation/draining,
reference transfer, ordinary threads and dependency lifecycle work together. -/
theorem object_system_guarantees {body s u trace} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (members : Provider → Prop)
    (localCertificates : LocalCertificates body invariants members)
    (wf : SystemWellFormed s) (accepted : allRepresentations members invariants s.world.machine.heap)
    (run : Execution (CertifiedSystemStep certificate (representationEnvelope members invariants)) s trace u) :
    SystemWellFormed u ∧ VersionConsistent body s.world.machine trace ∧
    allRepresentations members invariants u.world.machine.heap ∧
    ∀ scope, Execution (IsolatedStep body certificate.regions scope)
      (scopeView certificate.regions scope s.world.machine)
      (trace.filter (fun event => eventScope event == scope))
      (scopeView certificate.regions scope u.world.machine) := by
  have actual := execution_weaken (fun _ _ _ step => step.1) run
  have history := certified_world_history certificate _ wf run
  have result := running_system certificate invariants members localCertificates wf.1 accepted history
  exact ⟨(system_simulation wf actual).1, result.2⟩

end Replacement.Objects

namespace Replacement.Objects

/-- No active dependency can already resolve a fresh object's absent keys.
The dependency side of creation follows from preservation, not a new check. -/
theorem fresh_object_no_dependents (s : System) (wf : SystemWellFormed s) (id : Nat)
    (fresh : s.world.objects id = none) (patch : Patch) (scopeOk : ScopedObject patch id) :
    DependentsGone s.registry patch := by
  intro index lease found phase entry declared
  rintro ⟨edit, member, equal⟩
  have scope : lease.scope = .object id := (congrArg Key.scope equal).symm.trans (scopeOk edit member)
  have absent := wf.1.2.2.1 id fresh entry
  have ready := wf.2 index lease found phase entry declared
  have missing : s.registry.bindings ⟨lease.scope, entry⟩ = none := by
    rw [scope, ← s.shared]
    exact absent
  exact ready.2 (ready.1.symm.trans missing)

/-- Fresh allocation is available in the coupled system without checking
stacks or dependency consumers at allocation time. -/
theorem system_creation_available (body : Body) (s : System) (id reference : Nat) (patch : Patch) (layout : Nat)
    (wf : SystemWellFormed s) (calls : CallsLive s.world) (fresh : s.world.objects id = none)
    (freshReference : s.world.references reference = none) (scopeOk : ScopedObject patch id)
    (resident : ∀ key provider, applyPatch patch s.world.machine.bindings key = some provider → s.world.machine.resident provider) :
    ∃ u, SystemStep body s none u ∧ SystemWellFormed u ∧ CallsLive u.world ∧
      u.world.objects id = some ⟨patch, layout⟩ := by
  let world := create s.world id reference patch layout
  let registry := { s.registry with bindings := applyPatch patch s.registry.bindings }
  have shared : world.machine.bindings = registry.bindings := by simp [world, registry, create, s.shared]
  let u : System := ⟨world, registry, shared⟩
  have actual := Step.create (body := body) s.world id reference patch layout fresh freshReference scopeOk
    (fresh_has_no_users s.world calls id fresh) resident
  have publish := RegistryStep.publish s.registry patch (fresh_object_no_dependents s wf id fresh patch scopeOk)
  have step : SystemStep body s none u := .world s u none actual (Or.inr ⟨_, publish⟩)
  exact ⟨u, step, system_preservation wf step, calls_preserved wf.1 calls actual, by simp [u, world, create, put]⟩

theorem object_system_call_safety {body s u trace} (wf : SystemWellFormed s) (calls : CallsLive s.world)
    (run : Execution (SystemStep body) s trace u) : SystemWellFormed u ∧ CallsLive u.world := by
  obtain ⟨final, history⟩ := system_simulation wf run
  exact ⟨final, (lifetime_history wf.1 calls history).2⟩

end Replacement.Objects
