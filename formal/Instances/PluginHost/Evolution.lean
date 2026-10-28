import Instances.PluginHost.Objects

namespace Replacement.Plugin.Evolving

open Replacement.Plugin.Objects

/-- An old object is already live; generation-two code has not been admitted. -/
def initial : Evolution.Machine :=
  ⟨⟨first, ⟨first.machine.bindings, fun _ => none⟩, rfl⟩, fun _ => none, fun provider => provider.version = 1⟩

def invariants : RepresentationInvariants := fun _ _ => True

private theorem initial_binding (key : Key) (provider : Provider)
    (bound : first.machine.bindings key = some provider) :
    (key = factoryKey ∧ provider = ⟨0, 1⟩) ∨ (key = ⟨.object 10, 0⟩ ∧ provider = ⟨10, 1⟩) := by
  by_cases object : key = ⟨.object 10, 0⟩
  · right
    subst key
    exact ⟨rfl, (Option.some.inj (by simpa [first, Objects.create, objectPatch, applyPatch, put] using bound)).symm⟩
  · have original : initialBindings key = some provider := by
      simpa [first, Objects.create, objectPatch, applyPatch, put, object] using bound
    by_cases factory : key = factoryKey
    · left; subst key
      exact ⟨rfl, (Option.some.inj (by simpa [initialBindings] using original)).symm⟩
    · simp [initialBindings, factory] at original

theorem initial_wellFormed : Evolution.WellFormed scopeCertificate invariants expectedLayout initial := by
  have firstWF := Objects.preservation Replacement.Plugin.Objects.initial_wellFormed (first_step objectBody).1
  have firstCalls := Objects.calls_preserved Replacement.Plugin.Objects.initial_wellFormed initial_calls (first_step objectBody).1
  have firstTypes := Objects.layouts_preserved initial_layouts (first_step objectBody)
  refine ⟨⟨firstWF, ?_⟩, firstCalls, firstTypes, ?_, ?_, ?_, localContracts invariants _⟩
  · intro index lease found; cases found
  · intro key provider bound
    rcases initial_binding key provider bound with ⟨rfl, rfl⟩ | ⟨rfl, rfl⟩ <;>
      simp [scopeCertificate, factoryKey]
  · intro key provider bound
    rcases initial_binding key provider bound with ⟨rfl, rfl⟩ | ⟨rfl, rfl⟩ <;> rfl
  · intro provider admitted; trivial

def busy : Evolution.Machine :=
  { initial with system := ⟨{ first with machine := { first.machine with threads := put first.machine.threads 0 (some ⟨.object 10, .objectCall, [0], first.machine.bindings, 0⟩) } },
      initial.system.registry, rfl⟩ }

theorem begin_old_call : Evolution.Step scopeCertificate invariants expectedLayout initial
    (some (.operation (.begin 0 (.object 10) .objectCall))) busy := by
  have ready : Provided first.machine (.object 10) [0] := by
    intro entry member
    have equal : entry = 0 := by simpa using member
    subst entry
    exact ⟨⟨10, 1⟩, rfl, trivial⟩
  have actual : Objects.Step objectBody first (some (.begin 0 (.object 10) .objectCall)) busy.system.world :=
    .ordinary _ _ _ (.begin _ 0 (.object 10) .objectCall [0] rfl ready) rfl rfl ⟨110, rfl⟩
  apply Evolution.Step.operate initial busy _ (.world _ _ _ actual (Or.inl rfl)) rfl rfl [] (by simp [Evolution.ObjectPatch]) rfl
  · intro id descriptor present absent
    change first.objects id = some descriptor at present
    change first.objects id = none at absent
    rw [absent] at present; contradiction
  · exact initial_wellFormed.scope
  · exact initial_wellFormed.published

def factoryLoaded := Evolution.load busy ⟨0, 2⟩
def bothLoaded := Evolution.load factoryLoaded ⟨20, 2⟩

theorem admit_factory : Evolution.Step scopeCertificate invariants expectedLayout busy none factoryLoaded :=
  .admit busy ⟨0, 2⟩ ((localContracts invariants (fun _ => True)).own _ trivial)
    (by intro p live different; exact (localContracts invariants (fun _ => True)).peers p ⟨0, 2⟩ trivial trivial different) trivial

theorem admit_object : Evolution.Step scopeCertificate invariants expectedLayout factoryLoaded none bothLoaded :=
  .admit factoryLoaded ⟨20, 2⟩ ((localContracts invariants (fun _ => True)).own _ trivial)
    (by intro p live different; exact (localContracts invariants (fun _ => True)).peers p ⟨20, 2⟩ trivial trivial different) trivial

theorem live_admission_prefix :
    Execution (Evolution.Step scopeCertificate invariants expectedLayout) initial
      [RunningObservation.operation (.begin 0 (.object 10) .objectCall)] bothLoaded :=
  .cons begin_old_call (.cons admit_factory (.cons admit_object (.nil _)))

def savedFactory : RollbackCapability :=
  { Replacement.Plugin.Objects.checkpoint with before := initial.system.world.machine.bindings }

/-- The same concrete admissions retain the old factory, rather than assuming
it is still resident at the time of a later return. -/
theorem retained_admission_prefix :
    Execution (Evolution.RetainedStep scopeCertificate invariants expectedLayout [savedFactory]) initial
      [RunningObservation.operation (.begin 0 (.object 10) .objectCall)] bothLoaded :=
  by
    have begin : Evolution.RetainedStep scopeCertificate invariants expectedLayout [savedFactory] initial
        (some (.operation (.begin 0 (.object 10) .objectCall))) busy := ⟨begin_old_call, .keep _⟩
    have factory : Evolution.RetainedStep scopeCertificate invariants expectedLayout [savedFactory] busy none factoryLoaded :=
      ⟨admit_factory, .load _ ⟨0, 2⟩⟩
    have object : Evolution.RetainedStep scopeCertificate invariants expectedLayout [savedFactory] factoryLoaded none bothLoaded :=
      ⟨admit_object, .load _ ⟨20, 2⟩⟩
    exact .cons begin (.cons factory (.cons object (.nil _)))

theorem saved_factory_retained :
    ∀ provider, ProtectedCode [savedFactory] provider → bothLoaded.system.world.machine.resident provider :=
  (Evolution.captured_retention scopeCertificate invariants expectedLayout savedFactory rfl
    initial_wellFormed retained_admission_prefix).2.1

/-- Both generations are admitted while the old object call remains active.
No future generation was included in the initial provider family. -/
theorem new_code_during_old_call :
    ¬ initial.admitted ⟨0, 2⟩ ∧ ¬ initial.admitted ⟨20, 2⟩ ∧
    bothLoaded.admitted ⟨0, 2⟩ ∧ bothLoaded.admitted ⟨20, 2⟩ ∧
    bothLoaded.system.world.machine.threads 0 =
      some ⟨.object 10, .objectCall, [0], first.machine.bindings, 0⟩ ∧
    bothLoaded.system.world.objects 10 = some ⟨objectPatch 10 1, 1⟩ ∧
    Evolution.WellFormed scopeCertificate invariants expectedLayout bothLoaded := by
  refine ⟨by simp [initial], by simp [initial], Or.inl (Or.inr rfl), Or.inr rfl, rfl, rfl, ?_⟩
  exact (Evolution.composition scopeCertificate invariants expectedLayout initial_wellFormed live_admission_prefix).1

def afterRead : Evolution.Machine :=
  { bothLoaded with system := ⟨{ bothLoaded.system.world with machine :=
      { bothLoaded.system.world.machine with threads := (put bothLoaded.system.world.machine.threads 0
        (some ⟨.object 10, .objectCall, [0], first.machine.bindings, 11⟩)) } },
      bothLoaded.system.registry, rfl⟩ }

/-- Newly admitted code does not change the old object's direct field read. -/
theorem old_read_after_admission : Evolution.Step scopeCertificate invariants expectedLayout bothLoaded
    (some (.operation (.action 0 (.object 10) 0 ⟨10, 1⟩ (.read 40) 11))) afterRead := by
  have wf := new_code_during_old_call.2.2.2.2.2.2
  let operation : Operation := ⟨.object 10, .objectCall, [0], first.machine.bindings, 0⟩
  have actual : Objects.Step objectBody bothLoaded.system.world
      (some (.action 0 (.object 10) 0 ⟨10, 1⟩ (.read 40) 11)) afterRead.system.world := by
    apply Objects.Step.ordinary
    · exact .action (body := objectBody) bothLoaded.system.world.machine 0 operation 0 ⟨10, 1⟩ (.read 40) 11 rfl (by simp [operation]) rfl (by
        simp [objectBody, operation]; rfl)
    · rfl
    · rfl
    · trivial
  apply Evolution.Step.operate bothLoaded afterRead _ (.world _ _ _ actual (Or.inl rfl)) rfl rfl [] (by simp [Evolution.ObjectPatch]) rfl
  · intro id descriptor present absent
    change bothLoaded.system.world.objects id = some descriptor at present
    rw [absent] at present; contradiction
  · exact wf.scope
  · exact wf.published

/-- Later factory publications, object lifetimes and returns use the joined
model, with the instance's local obligations already discharged. -/
theorem continuing_guarantees {next : Evolution.Machine} {trace : List RunningObservation}
    (run : Execution (Evolution.Step scopeCertificate invariants expectedLayout) bothLoaded trace next) :
    Evolution.WellFormed scopeCertificate invariants expectedLayout next ∧
    Execution (Replacement.Step objectBody .fixed) initial.system.world.machine
      (([RunningObservation.operation (.begin 0 (.object 10) .objectCall)] ++ trace).filterMap operationObservation) next.system.world.machine ∧
    Execution Evolution.AtomicStep (Evolution.atomic initial)
      (([RunningObservation.operation (.begin 0 (.object 10) .objectCall)] ++ trace).filterMap switchObservation) (Evolution.atomic next) := by
  have joined : Execution (Evolution.Step scopeCertificate invariants expectedLayout) initial
      ([RunningObservation.operation (.begin 0 (.object 10) .objectCall)] ++ trace) next :=
    .cons begin_old_call (.cons admit_factory (.cons admit_object run))
  have proved := Evolution.composition scopeCertificate invariants expectedLayout initial_wellFormed joined
  exact ⟨proved.1, proved.2.1, proved.2.2.1⟩

end Replacement.Plugin.Evolving
