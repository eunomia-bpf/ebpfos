import Instances.PluginHost.Evolution

namespace Replacement.Plugin.Episodes

open Replacement.Plugin.Objects

def invariants : RepresentationInvariants := fun _ _ => True

def start : Evolution.Machine := { Evolving.initial with admitted := fun _ => True }
def saved : RollbackCapability := { checkpoint with before := start.system.world.machine.bindings }

theorem start_wellFormed : Evolution.WellFormed scopeCertificate invariants expectedLayout start :=
  ⟨Evolving.initial_wellFormed.system, Evolving.initial_wellFormed.calls, Evolving.initial_wellFormed.types,
    Evolving.initial_wellFormed.scope, (by intro key provider bound; trivial),
    (by intro provider live; trivial), localContracts invariants _⟩

private theorem binding_scope (machine : State) (previous : ScopeAdmitted scopeCertificate machine)
    (key : Key) (provider : Provider) (allowed : scopeCertificate.admitted key.scope provider) :
    ∀ other actual, applyPatch [⟨key, some provider⟩] machine.bindings other = some actual →
      scopeCertificate.admitted other.scope actual := by
  intro other actual bound
  by_cases same : other = key
  · subst other
    have equal : provider = actual := Option.some.inj (by simpa [applyPatch, put] using bound)
    subst actual; exact allowed
  · apply previous other actual
    simpa [applyPatch, put, same] using bound

def upgradedSystem : Replacement.Objects.System :=
  ⟨upgraded, ⟨upgraded.machine.bindings, fun _ => none⟩, rfl⟩

private theorem upgraded_scope : ScopeAdmitted scopeCertificate upgraded.machine :=
  binding_scope first.machine start_wellFormed.scope factoryKey ⟨0, 2⟩ (by simp [scopeCertificate, factoryKey])

private theorem second_scope : ScopeAdmitted scopeCertificate second.machine :=
  binding_scope upgraded.machine upgraded_scope ⟨.object 20, 0⟩ ⟨20, 2⟩ (by simp [scopeCertificate])

private theorem actual_upgrade : Replacement.Objects.SystemStep objectBody start.system none upgradedSystem :=
  .world _ _ none (upgrade_step objectBody).1
    (Or.inr ⟨some .publish, .publish start.system.registry factoryPatch (by intro index lease found; cases found)⟩)

private theorem actual_birth : Replacement.Objects.SystemStep objectBody upgradedSystem none secondSystem :=
  .world _ _ none (second_step objectBody).1
    (Or.inr ⟨some .publish, .publish upgradedSystem.registry (objectPatch 20 2) (by intro index lease found; cases found)⟩)

/-- A real forward factory episode creates the new-layout object before its
response. Both generations are loaded at this checkpoint; the earlier dynamic
admission prefix is a separate instance using the same body. -/
theorem upgrade_and_birth : ∃ cut,
    Execution (Evolution.RetainedStep scopeCertificate invariants expectedLayout [saved]) start
      [.switching (.invoke 0 (.process 0)), .switching (.response 0 true)] cut ∧
    cut.system = secondSystem ∧ cut.requests 0 = none := by
  let request := Evolution.invocation (.process 0) factoryPatch checkpoint.scopeOk
  let invoked := Evolution.requestOnly start (put start.requests 0 (some request))
  have invoke := Evolution.invoke_available scopeCertificate invariants expectedLayout [saved] start start_wellFormed
    0 (.process 0) factoryPatch rfl checkpoint.scopeOk
  have invokedWF := Evolution.preservation start_wellFormed invoke.actual.actual
  obtain ⟨ready, preparations, found, system, members, frame⟩ := Evolution.preparation_completes
    scopeCertificate invariants expectedLayout [saved] invoked invokedWF 0 request
      (by simp [invoked, Evolution.requestOnly, put]) rfl
  have same : ready.system = start.system := system
  have running : Replacement.Objects.SystemStep objectBody ready.system none upgradedSystem := by
    rw [same]; exact actual_upgrade
  have bindings : upgradedSystem.world.machine.bindings = applyPatch factoryPatch ready.system.world.machine.bindings := by
    rw [same]; rfl
  have newTypes : ∀ id descriptor, upgradedSystem.world.objects id = some descriptor →
      ready.system.world.objects id = none → Replacement.Objects.Fits expectedLayout id descriptor := by
    rw [same]
    exact (upgrade_step objectBody).2
  have published : ∀ key provider, upgradedSystem.world.machine.bindings key = some provider → ready.admitted provider := by
    intro key provider bound
    rw [members]
    trivial
  obtain ⟨committed, commit, committedSystem, committedMembers, outcome⟩ := Evolution.publication_available
    scopeCertificate invariants expectedLayout ready upgradedSystem 0 { request with remaining := [] }
      found rfl rfl running bindings newTypes upgraded_scope published
  have ownership : Evolution.ResidencyStep [saved] ready.system.world.machine.resident committed.system.world.machine.resident := by
    rw [committedSystem, same]
    exact .keep _
  have commitStep : Evolution.RetainedStep scopeCertificate invariants expectedLayout [saved] ready none committed := ⟨commit, ownership⟩
  let born : Evolution.Machine := { committed with system := secondSystem }
  have birth : Evolution.Step scopeCertificate invariants expectedLayout committed none born := by
    apply Evolution.Step.operate committed born none ?_ rfl rfl (objectPatch 20 2) ?_ ?_ ?_ second_scope ?_
    · have step : Replacement.Objects.SystemStep objectBody committed.system none born.system := by
        rw [committedSystem]; exact actual_birth
      exact step
    · intro edit member
      exact ⟨20, patch_scope 20 2 edit member⟩
    · rw [committedSystem]; rfl
    · rw [committedSystem]
      exact (second_step objectBody).2
    · intro key provider bound
      change committed.admitted provider
      rw [committedMembers, members]
      trivial
  have birthOwnership : Evolution.ResidencyStep [saved] committed.system.world.machine.resident born.system.world.machine.resident := by
    rw [committedSystem]; exact .keep _
  have bornStep : Evolution.RetainedStep scopeCertificate invariants expectedLayout [saved] committed none born := ⟨birth, birthOwnership⟩
  have readyWF := (Evolution.captured_retention scopeCertificate invariants expectedLayout saved rfl start_wellFormed
    (Execution.cons invoke.actual (preparations.weaken (fun _ _ _ step => step.actual)).execution)).1
  have committedWF := Evolution.preservation readyWF commit
  have bornWF := Evolution.preservation committedWF birth
  have respond := Evolution.respond_available scopeCertificate invariants expectedLayout [saved] born bornWF 0
    { request with remaining := [], outcome := some true } true outcome rfl
  let cut := Evolution.requestOnly born (put born.requests 0 none)
  have afterPreparations : Execution (Evolution.RetainedStep scopeCertificate invariants expectedLayout [saved]) ready
      [.switching (.response 0 true)] cut := .cons commitStep (.cons bornStep (.cons respond.actual (.nil _)))
  have whole := Execution.cons invoke.actual
    (Evolution.execution_append (preparations.weaken (fun _ _ _ step => step.actual)).execution afterPreparations)
  exact ⟨cut, whole, rfl, by simp [cut, Evolution.requestOnly, put]⟩

/-- Full return after an actual factory upgrade and a newborn object, with
runnable proofs on every step of the four-transition return episode. -/
theorem two_layout_complete_return : ∃ cut final,
    Execution (Evolution.RetainedStep scopeCertificate invariants expectedLayout [saved]) start
      [.switching (.invoke 0 (.process 0)), .switching (.response 0 true)] cut ∧
    Evolution.Steps (Evolution.AvailableStep scopeCertificate invariants expectedLayout [saved] required) 4 cut
      [.switching (.invoke 0 (.process 0)), .switching (.response 0 true)] final ∧
    final.requests 0 = none ∧ final.system.world.machine.bindings factoryKey = some ⟨0, 1⟩ ∧
    final.system.world.objects 10 = some ⟨objectPatch 10 1, 1⟩ ∧
    final.system.world.objects 20 = some ⟨objectPatch 20 2, 2⟩ ∧
    (execute (.read 40) final.system.world.machine.heap).2 = 11 ∧
    (execute (.read 81) final.system.world.machine.heap).2 = 22 := by
  obtain ⟨cut, history, system, fresh⟩ := upgrade_and_birth
  have quiet : Quiescent cut.system.world.machine saved.transaction.writes := by
    rw [system]
    intro thread operation active
    cases active
  have ordered : DependentsGone cut.system.registry saved.transaction.writes := by
    rw [system]
    intro index lease found
    cases found
  have oldProvided : ∀ key ∈ required, touches saved.transaction.writes key → ∃ provider, saved.before key = some provider := by
    intro key included touched
    obtain ⟨edit, member, same⟩ := touched
    have equal : edit = ⟨factoryKey, some ⟨0, 2⟩⟩ := by simpa [saved, checkpoint, factoryPatch] using member
    subst edit; subst key
    exact ⟨⟨0, 1⟩, rfl⟩
  have runnable : Runnable required cut.system.world.machine.resident cut.system.world.machine.bindings := by
    rw [system]; exact required_now
  obtain ⟨final, episode, wf, released, objects, references, data, restored, frame⟩ := Evolution.complete_return
    scopeCertificate invariants expectedLayout saved rfl start_wellFormed history quiet ordered required oldProvided runnable 0 fresh
  refine ⟨cut, final, history, ?_, released, ?_, ?_, ?_, ?_, ?_⟩
  · simpa [saved, checkpoint, factoryPatch, inversePatch] using episode
  · exact restored factoryKey ⟨⟨factoryKey, some ⟨0, 2⟩⟩, by simp [saved, checkpoint, factoryPatch], rfl⟩
  · rw [objects, system]; rfl
  · rw [objects, system]; rfl
  · rw [data, system]; rfl
  · rw [data, system]; rfl

end Replacement.Plugin.Episodes
