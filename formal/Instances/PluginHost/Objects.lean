import Core

namespace Replacement.Plugin.Objects

open Replacement.Objects

def objectPatch (id generation : Nat) : Patch := [⟨⟨.object id, 0⟩, some ⟨id, generation⟩⟩]
def factoryKey : Key := ⟨.process 0, 0⟩
def factoryPatch : Patch := [⟨factoryKey, some ⟨0, 2⟩⟩]
def initialBindings (key : Key) : Option Provider := if key = factoryKey then some ⟨0, 1⟩ else none

def initial : World :=
  ⟨⟨initialBindings, fun address => if address = 40 then 11 else if address = 81 then 22 else 0,
    fun _ => none, fun _ => True⟩, fun _ => none, fun _ => none⟩

def expectedLayout (provider : Provider) (_entry : Entry) := provider.version

theorem patch_scope (id generation : Nat) : ScopedObject (objectPatch id generation) id := by
  intro edit member
  have same : edit = ⟨⟨.object id, 0⟩, some ⟨id, generation⟩⟩ := by simpa [objectPatch] using member
  subst edit; rfl

theorem patch_fits (id generation : Nat) : Fits expectedLayout id ⟨objectPatch id generation, generation⟩ := by
  intro entry provider bound
  by_cases same : entry = 0
  · subst entry
    have equal : (⟨id, generation⟩ : Provider) = provider := Option.some.inj
      (by simpa [methods, objectPatch, applyPatch, put, empty] using bound)
    subst provider; rfl
  · simp [methods, objectPatch, applyPatch, put, empty, same] at bound

theorem initial_wellFormed : Replacement.Objects.WellFormed initial := by
  refine ⟨⟨?_, ?_⟩, ?_, ?_, ?_⟩
  · intro key provider bound; trivial
  · intro thread operation active; cases active
  · intro id descriptor present; cases present
  · intro id absent entry; rfl
  · intro reference id present; cases present

theorem initial_calls : CallsLive initial := by intro thread operation active; cases active

theorem initial_layouts : LayoutsValid expectedLayout initial := by intro id descriptor live; cases live

/-- Constructive typed allocation: the old certificates are reused and the
factory supplies only the newly allocated object's method/layout certificate. -/
theorem typed_creation {body : Body} (s : World) (id reference generation : Nat)
    (fresh : s.objects id = none) (freshReference : s.references reference = none)
    (quiet : NoUsers s.machine id)
    (resident : ∀ key provider, applyPatch (objectPatch id generation) s.machine.bindings key = some provider → s.machine.resident provider) :
    TypedStep body expectedLayout s none (create s id reference (objectPatch id generation) generation) := by
  refine ⟨.create s id reference _ generation fresh freshReference (patch_scope _ _) quiet resident, ?_⟩
  intro other descriptor live absent
  by_cases same : other = id
  · subst other
    have equal : descriptor = ⟨objectPatch id generation, generation⟩ := Option.some.inj
      (by simpa [create, put] using live) |>.symm
    subst descriptor
    exact patch_fits id generation
  · have present : s.objects other = some descriptor := by simpa [create, put, same] using live
    rw [absent] at present
    contradiction

def first : World := create initial 10 110 (objectPatch 10 1) 1
def upgraded : World := { first with machine := { first.machine with bindings := applyPatch factoryPatch first.machine.bindings } }
def second : World := create upgraded 20 220 (objectPatch 20 2) 2

theorem first_step (body : Body) : TypedStep body expectedLayout initial none first :=
  typed_creation initial 10 110 1 rfl rfl (by intro thread operation active; cases active)
    (by intro key provider bound; trivial)

theorem upgrade_step (body : Body) : TypedStep body expectedLayout first none upgraded := by
  have actual : AdmissibleStep body first.machine none upgraded.machine := by
    apply AdmissibleStep.publish (body := body) first.machine ⟨.process 0, [], initialBindings, factoryPatch⟩
    · intro edit member
      have same : edit = ⟨factoryKey, some ⟨0, 2⟩⟩ := by simpa [factoryPatch] using member
      subst edit; rfl
    · intro edit member id
      have same : edit = ⟨factoryKey, some ⟨0, 2⟩⟩ := by simpa [factoryPatch] using member
      subst edit; intro impossible; cases impossible
    · intro thread operation active; cases active
    · intro entry declared; cases declared
    · intro key provider bound; trivial
  refine ⟨.ordinary first upgraded none actual rfl rfl trivial, ?_⟩
  intro id descriptor live absent
  change first.objects id = some descriptor at live
  rw [absent] at live
  contradiction

theorem second_step (body : Body) : TypedStep body expectedLayout upgraded none second :=
  typed_creation upgraded 20 220 2 rfl rfl (by intro thread operation active; cases active)
    (by intro key provider bound; trivial)

theorem lifetime_execution (body : Body) : Execution (TypedStep body expectedLayout) initial [] second :=
  .cons (first_step body) (.cons (upgrade_step body) (.cons (second_step body) (.nil _)))

theorem second_wellFormed (body : Body) : Replacement.Objects.WellFormed second :=
  (simulation initial_wellFormed (execution_weaken (fun _ _ _ step => step.1) (lifetime_execution body))).1

theorem layouts_coexist : LayoutsValid expectedLayout second ∧
    second.objects 10 = some ⟨objectPatch 10 1, 1⟩ ∧ second.objects 20 = some ⟨objectPatch 20 2, 2⟩ :=
  ⟨layouts_history initial_layouts (lifetime_execution (fun _ _ _ _ _ _ => True)), rfl, rfl⟩

def checkpoint : RollbackCapability where
  transaction := ⟨.process 0, [], initialBindings, factoryPatch⟩
  before := initialBindings
  scopeOk := by
    intro edit member
    have same : edit = ⟨factoryKey, some ⟨0, 2⟩⟩ := by simpa [factoryPatch] using member
    subst edit; rfl
  objects := by
    intro edit member id
    have same : edit = ⟨factoryKey, some ⟨0, 2⟩⟩ := by simpa [factoryPatch] using member
    subst edit; intro impossible; cases impossible

def secondSystem : System := ⟨second, ⟨second.machine.bindings, fun _ => none⟩, rfl⟩
def required : List Key := [factoryKey, ⟨.object 10, 0⟩, ⟨.object 20, 0⟩]

theorem required_now : Runnable required second.machine.resident second.machine.bindings := by
  intro key included
  rcases List.mem_cons.mp included with rfl | tail
  · exact ⟨⟨0, 2⟩, rfl, trivial⟩
  rcases List.mem_cons.mp tail with rfl | tail
  · exact ⟨⟨10, 1⟩, rfl, trivial⟩
  have same : key = ⟨.object 20, 0⟩ := by simpa using tail
  subst key
  exact ⟨⟨20, 2⟩, rfl, trivial⟩

/-- Both required object entries were absent from the checkpoint. Return
still exists and preserves their original, different layouts. -/
theorem return_preserves_newborn_objects (body : Body) :
    ∃ u, Replacement.Objects.SystemStep body secondSystem none u ∧ Replacement.Objects.SystemWellFormed u ∧
      LayoutsValid expectedLayout u.world ∧ Runnable required u.world.machine.resident u.world.machine.bindings ∧
      u.world.objects 10 = some ⟨objectPatch 10 1, 1⟩ ∧ u.world.objects 20 = some ⟨objectPatch 20 2, 2⟩ ∧
      u.world.machine.bindings factoryKey = some ⟨0, 1⟩ ∧
      (execute (.read 40) u.world.machine.heap).2 = 11 ∧
      (execute (.read 81) u.world.machine.heap).2 = 22 := by
  have wf : Replacement.Objects.SystemWellFormed secondSystem := ⟨second_wellFormed body, by intro index lease found; cases found⟩
  have calls := (lifetime_history initial_wellFormed initial_calls
    (execution_weaken (fun _ _ _ step => step.1) (lifetime_execution body))).2
  have oldProvided : ∀ key ∈ required, touches checkpoint.transaction.writes key → ∃ provider, checkpoint.before key = some provider := by
    intro key included touched
    obtain ⟨edit, member, equal⟩ := touched
    have same : edit = ⟨factoryKey, some ⟨0, 2⟩⟩ := by simpa [checkpoint, factoryPatch] using member
    subst edit
    subst key
    exact ⟨⟨0, 1⟩, rfl⟩
  obtain ⟨u, step, final, safeCalls, types, objects, references, data, runnable, restored, frame⟩ :=
    factory_return body secondSystem checkpoint [checkpoint] (by simp) wf calls expectedLayout layouts_coexist.1
      (by intro provider held; trivial) (by intro thread operation active; cases active)
      (by intro index lease found; cases found) required oldProvided required_now
  refine ⟨u, step, final, types, runnable, ?_, ?_, ?_, ?_, ?_⟩
  · rw [objects]; rfl
  · rw [objects]; rfl
  · exact restored factoryKey ⟨⟨factoryKey, some ⟨0, 2⟩⟩, by simp [checkpoint, factoryPatch], rfl⟩
  · rw [data]; rfl
  · rw [data]; rfl

end Replacement.Plugin.Objects

namespace Replacement.Plugin.Objects

open Replacement.Objects

/-- Logical field addresses encode a captured object pointer and its compiled
layout. The native methods use different field offsets with no version test. -/
def objectBody (provider : Provider) (_entry : Entry) (localState : Nat)
    (command : Command) (result next : Nat) : Prop :=
  if provider.component = 0 then
    command = .emit provider.version ∧ result = provider.version ∧ next = localState + 1
  else command = .read (provider.component * 4 + if provider.version = 1 then 0 else 1) ∧ next = localState + result

def regions (address : Address) : Option Scope := some (.object (address / 4))

def scopeCertificate : ScopeCertificate objectBody where
  regions := regions
  admitted := fun scope provider => if provider.component = 0 then scope = .process 0 else scope = .object provider.component
  footprint := by
    intro scope provider entry localState command result next admitted run
    by_cases factory : provider.component = 0
    · simp [objectBody, factory] at run
      obtain ⟨rfl, _, _⟩ := run
      trivial
    · simp [objectBody, factory] at run
      obtain ⟨rfl, _⟩ := run
      have ownScope : scope = .object provider.component := by simpa [factory] using admitted
      subst scope
      apply Or.inr
      change some (Scope.object ((provider.component * 4 + if provider.version = 1 then 0 else 1) / 4)) = some (Scope.object provider.component)
      congr 2
      split <;> omega

theorem body_heap_frame {provider entry localState command result next} (heap : Heap)
    (run : objectBody provider entry localState command result next) : (execute command heap).1 = heap := by
  unfold objectBody at run
  split at run
  · obtain ⟨rfl, _, _⟩ := run; rfl
  · obtain ⟨rfl, _⟩ := run; rfl

def localContracts (invariants : RepresentationInvariants) (members : Provider → Prop) :
    LocalCertificates objectBody invariants members where
  own := by
    intro provider live entry localState command result next heap run valid
    rw [body_heap_frame heap run]
    exact valid
  peers := by
    intro p q hp hq different
    have own : ∀ p, PreservesOwn objectBody invariants p := by
      intro provider entry localState command result next heap run valid
      rw [body_heap_frame heap run]
      exact valid
    refine ⟨own p, own q, ?_, ?_, Or.inr ?_⟩
    · intro entry localState command result next heap run ownValid peerValid
      rw [body_heap_frame heap run]; exact peerValid
    · intro entry localState command result next heap run ownValid peerValid
      rw [body_heap_frame heap run]; exact peerValid
    · intro e f l m c d r s n k first second heap
      simp only [body_heap_frame heap first, body_heap_frame heap second]
      trivial

/-- Full scoped/interleaved guarantees, rather than just the finite metadata
witness, apply to arbitrary admitted object-host histories. -/
theorem object_host_guarantees (invariants : RepresentationInvariants) (members : Provider → Prop)
    {s u : World} {trace : List Event} (wf : Replacement.Objects.WellFormed s)
    (accepted : allRepresentations members invariants s.machine.heap)
    (run : Execution (CertifiedStep scopeCertificate (representationEnvelope members invariants)) s trace u) :
    Replacement.Objects.WellFormed u ∧ VersionConsistent objectBody s.machine trace ∧
    allRepresentations members invariants u.machine.heap ∧
    ∀ scope, Execution (IsolatedStep objectBody regions scope) (scopeView regions scope s.machine)
      (trace.filter (fun event => eventScope event == scope)) (scopeView regions scope u.machine) :=
  running_system scopeCertificate invariants members (localContracts invariants members) wf accepted run

end Replacement.Plugin.Objects
