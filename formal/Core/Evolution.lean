import Core.Admission
import Core.ObjectRecovery

namespace Replacement.Evolution

/-- The switch protocol reads the running binding table; no second copy of
that table is stored. Admission and object ownership are ghost evidence. -/
structure Machine where
  system : Objects.System
  requests : Nat → Option SwitchRequest
  admitted : Provider → Prop

def switches (s : Machine) : SwitchMachine := ⟨s.system.world.machine.bindings, s.requests⟩
def atomic (s : Machine) : AtomicMachine := atomicView (switches s)

/-- Object birth/death changes only object keys. Factory changes still have
an invocation, one commit and a response in the switch protocol. -/
def ObjectPatch (patch : Patch) : Prop := ∀ edit ∈ patch, ∃ id, edit.key.scope = .object id

/-- The atomic switch specification permits explicit object lifecycle work
between switches. Such work cannot change a process/global factory binding. -/
inductive AtomicStep : AtomicMachine → Option SwitchObservation → AtomicMachine → Prop where
  | switching {s u event} (actual : Replacement.AtomicStep s event u) : AtomicStep s event u
  | objects (s : AtomicMachine) (patch : Patch) (owned : ObjectPatch patch) :
      AtomicStep s none { s with bindings := applyPatch patch s.bindings }

/-- The explicit lifecycle interference does not weaken factory publication:
a changed non-object key still identifies a successful atomic commit. -/
theorem factory_change_is_commit {s u event} (step : AtomicStep s event u) (key : Key)
    (factory : ∀ id, key.scope ≠ .object id) (changed : u.bindings key ≠ s.bindings key) :
    ∃ id request, s.requests id = some request ∧ request.outcome = none ∧
      u.bindings = applyPatch request.patch s.bindings ∧ event = none := by
  cases step with
  | switching actual =>
    cases actual with
    | commit id request found pending => exact ⟨id, request, found, pending, rfl, rfl⟩
    | idle => exact False.elim (changed rfl)
    | invoke => exact False.elim (changed rfl)
    | abort => exact False.elim (changed rfl)
    | respond => exact False.elim (changed rfl)
  | objects patch owned =>
    apply False.elim
    apply changed
    apply patch_frame
    rintro ⟨edit, member, equal⟩
    obtain ⟨id, scope⟩ := owned edit member
    exact factory id ((congrArg Key.scope equal).symm.trans scope)

structure WellFormed {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat) (s : Machine) : Prop where
  system : Objects.SystemWellFormed s.system
  calls : Objects.CallsLive s.system.world
  types : Objects.LayoutsValid layout s.system.world
  scope : ScopeAdmitted certificate s.system.world.machine
  published : ∀ key provider, s.system.world.machine.bindings key = some provider → s.admitted provider
  accepted : allRepresentations s.admitted invariants s.system.world.machine.heap
  certificates : LocalCertificates body invariants s.admitted

def load (s : Machine) (provider : Provider) : Machine :=
  { s with
    system := ⟨{ s.system.world with machine := { s.system.world.machine with
      resident := fun p => s.system.world.machine.resident p ∨ p = provider } }, s.system.registry, s.system.shared⟩
    admitted := fun p => s.admitted p ∨ p = provider }

/-- Every non-admission step carries the actual object/dependency transition.
Only newborn method tables require a new layout certificate. Ordinary command
execution still uses the original unmediated memory interpreter. -/
inductive Step {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat) :
    Machine → Option RunningObservation → Machine → Prop where
  | operate (s u : Machine) (event : Option Event)
      (actual : Objects.SystemStep body s.system event u.system)
      (sameMembers : u.admitted = s.admitted) (sameRequests : u.requests = s.requests)
      (patch : Patch) (owned : ObjectPatch patch)
      (bindings : u.system.world.machine.bindings = applyPatch patch s.system.world.machine.bindings)
      (types : ∀ id descriptor, u.system.world.objects id = some descriptor → s.system.world.objects id = none → Objects.Fits layout id descriptor)
      (scope : ScopeAdmitted certificate u.system.world.machine)
      (published : ∀ key provider, u.system.world.machine.bindings key = some provider → u.admitted provider) :
      Step certificate invariants layout s (event.map RunningObservation.operation) u
  | switching (s u : Machine) (event : Option SwitchObservation)
      (actual : SwitchStep (switches s) event (switches u))
      (running : Objects.SystemStep body s.system none u.system)
      (sameMembers : u.admitted = s.admitted)
      (types : ∀ id descriptor, u.system.world.objects id = some descriptor → s.system.world.objects id = none → Objects.Fits layout id descriptor)
      (scope : ScopeAdmitted certificate u.system.world.machine)
      (published : ∀ key provider, u.system.world.machine.bindings key = some provider → u.admitted provider) :
      Step certificate invariants layout s (event.map RunningObservation.switching) u
  | admit (s : Machine) (provider : Provider)
      (own : PreservesOwn body invariants provider)
      (peers : ∀ p, s.admitted p → p ≠ provider → TwoVersionObligations body invariants p provider)
      (initial : invariants provider s.system.world.machine.heap) :
      Step certificate invariants layout s none (load s provider)

theorem load_step (body : Body) (s : Machine) (provider : Provider) :
    Objects.SystemStep body s.system none (load s provider).system := by
  apply Objects.SystemStep.world
  · exact .ordinary _ _ none (.load s.system.world.machine provider) rfl rfl trivial
  · exact Or.inl rfl

theorem system_step {body certificate invariants layout s u event}
    (step : @Step body certificate invariants layout s event u) :
    Objects.SystemStep body s.system (event.bind operationObservation) u.system := by
  cases step with
  | operate u label actual => cases label <;> simpa [operationObservation] using actual
  | switching u label actual running => cases label <;> simpa [operationObservation] using running
  | admit provider own peers initial => exact load_step body s provider

theorem preservation {body certificate invariants layout s u event}
    (wf : @WellFormed body certificate invariants layout s)
    (step : Step certificate invariants layout s event u) : WellFormed certificate invariants layout u := by
  have actual := system_step step
  have world := Objects.system_world_step wf.system actual
  have formed := Objects.system_preservation wf.system actual
  have calls := Objects.calls_preserved wf.system.1 wf.calls world
  cases step with
  | operate u label actual sameMembers sameRequests patch owned bindings types scope published =>
    refine ⟨formed, calls, Objects.layouts_preserved wf.types ⟨world, types⟩, scope, published, ?_, ?_⟩
    · have valid := Objects.invariant_step _ (local_pairs_cover wf.certificates) wf.published wf.accepted world
      simpa [sameMembers] using valid
    · simpa [sameMembers] using wf.certificates
  | switching u label actual running sameMembers types scope published =>
    refine ⟨formed, calls, Objects.layouts_preserved wf.types ⟨world, types⟩, scope, published, ?_, ?_⟩
    · have valid := Objects.invariant_step _ (local_pairs_cover wf.certificates) wf.published wf.accepted world
      simpa [sameMembers] using valid
    · simpa [sameMembers] using wf.certificates
  | admit provider own peers initial =>
    exact ⟨formed, calls, wf.types, wf.scope, (fun key p bound => Or.inl (wf.published key p bound)),
      extend_accepted_state provider _ wf.accepted initial,
      extend_local_certificates wf.certificates provider own peers⟩

theorem atomic_step {body certificate invariants layout s u event}
    (step : @Step body certificate invariants layout s event u) :
    AtomicStep (atomic s) (event.bind switchObservation) (atomic u) := by
  cases step with
  | operate u label actual sameMembers sameRequests patch owned bindings types scope published =>
    have next : atomic u = { atomic s with bindings := applyPatch patch (atomic s).bindings } := by
      simp only [atomic, switches, atomicView]
      rw [sameRequests, bindings]
    have projected := AtomicStep.objects (atomic s) patch owned
    rw [← next] at projected
    cases label <;> simpa [switchObservation] using projected
  | switching u label actual running sameMembers types scope published =>
    have projected := AtomicStep.switching (switch_simulation actual)
    cases label <;> simpa [atomic, switchObservation] using projected
  | admit provider own peers initial => exact .switching (.idle _)

/-- Invocation, preparation, abort and response have actual transitions even
while object calls run: they only change private controller state. -/
theorem protocol_available {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat) (s : Machine)
    (wf : WellFormed certificate invariants layout s) (next : SwitchMachine)
    (event : Option SwitchObservation) (protocol : SwitchStep (switches s) event next)
    (unchanged : next.bindings = s.system.world.machine.bindings) :
    ∃ u, Step certificate invariants layout s (event.map RunningObservation.switching) u ∧
      u.system = s.system ∧ u.admitted = s.admitted ∧ u.requests = next.requests := by
  let u : Machine := { s with requests := next.requests }
  have view : switches u = next := by
    cases next with | mk bindings requests => simp_all [u, switches]
  have running : Objects.SystemStep body s.system none u.system :=
    .world _ _ none (Objects.stutter body s.system.world wf.system.1) (Or.inl rfl)
  refine ⟨u, .switching s u event (view ▸ protocol) running rfl ?_ wf.scope wf.published, rfl, rfl, rfl⟩
  intro id descriptor present absent
  change s.system.world.objects id = some descriptor at present
  rw [absent] at present
  contradiction

/-- A prepared switch can commit an actual admitted publication of the common
table. No reference behavior or post-state safety theorem is a premise. -/
theorem publication_available {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat)
    (s : Machine) (next : Objects.System) (id : Nat) (request : SwitchRequest)
    (found : s.requests id = some request) (pending : request.outcome = none)
    (ready : request.remaining = [])
    (running : Objects.SystemStep body s.system none next)
    (bindings : next.world.machine.bindings = applyPatch request.patch s.system.world.machine.bindings)
    (types : ∀ id descriptor, next.world.objects id = some descriptor → s.system.world.objects id = none → Objects.Fits layout id descriptor)
    (scope : ScopeAdmitted certificate next.world.machine)
    (published : ∀ key provider, next.world.machine.bindings key = some provider → s.admitted provider) :
    ∃ u, Step certificate invariants layout s none u ∧ u.system = next ∧
      u.admitted = s.admitted ∧ u.requests id = some { request with outcome := some true } := by
  let u : Machine := ⟨next, put s.requests id (some { request with outcome := some true }), s.admitted⟩
  have view : switches u = {
      bindings := applyPatch request.patch (switches s).bindings
      requests := put (switches s).requests id (some { request with outcome := some true }) } := by
    simp [u, switches, bindings]
  have actual := SwitchStep.commit (switches s) id request found pending ready
  rw [← view] at actual
  exact ⟨u, .switching s u none actual running rfl types scope published, rfl, rfl, by simp [u, put]⟩

/-- One evolving system supplies every projection: no initial invariant for
unproposed code, and no separate object or switch binding table. -/
theorem composition {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat)
    {s u : Machine} {trace : List RunningObservation}
    (wf : WellFormed certificate invariants layout s)
    (run : Execution (Step certificate invariants layout) s trace u) :
    WellFormed certificate invariants layout u ∧
    Execution (Replacement.Step body .fixed) s.system.world.machine
      (trace.filterMap operationObservation) u.system.world.machine ∧
    Execution AtomicStep (atomic s) (trace.filterMap switchObservation) (atomic u) ∧
    ∀ scope, Execution (IsolatedStep body certificate.regions scope)
      (scopeView certificate.regions scope s.system.world.machine)
      ((trace.filterMap operationObservation).filter (fun event => eventScope event == scope))
      (scopeView certificate.regions scope u.system.world.machine) := by
  induction run with
  | nil => exact ⟨wf, .nil _, .nil _, fun _ => .nil _⟩
  | @cons s mid u event trace first rest ih =>
    obtain ⟨final, fixedRest, atomicRest, scopesRest⟩ := ih (preservation wf first)
    have world := Objects.system_world_step wf.system (system_step first)
    have fixed := Execution.cons (Objects.fixed_step wf.system.1 world) fixedRest
    have linear := Execution.cons (atomic_step first) atomicRest
    refine ⟨final, ?_, ?_, ?_⟩
    · cases event with
      | none => simpa using fixed
      | some label => cases label <;> simpa [operationObservation] using fixed
    · cases event with
      | none => simpa using linear
      | some label => cases label <;> simpa [switchObservation] using linear
    · intro scope
      have step := Objects.scope_step certificate scope wf.system.1 wf.scope world
      have projected := Execution.cons step (scopesRest scope)
      cases event with
      | none => simpa [scopeLabel] using projected
      | some label => cases label with
        | switching label => simpa [operationObservation, scopeLabel] using projected
        | operation label =>
          by_cases same : eventScope label = scope <;> simpa [operationObservation, scopeLabel, same] using projected

/-- Infinite code admission, object lifetimes and switch episodes are witnessed
by the same explicit state stream. Fairness is not assumed or inferred. -/
theorem infinite_composition {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat)
    (states : Nat → Machine) (labels : Nat → Option RunningObservation)
    (initial : WellFormed certificate invariants layout (states 0))
    (run : Run (Step certificate invariants layout) states labels) :
    (∀ n, WellFormed certificate invariants layout (states n)) ∧
    InfiniteVersionConsistent body (fun n => (states n).system.world.machine)
      (fun n => (labels n).bind operationObservation) ∧
    Run AtomicStep (fun n => atomic (states n)) (fun n => (labels n).bind switchObservation) ∧
    ∀ scope, Run (IsolatedStep body certificate.regions scope)
      (fun n => scopeView certificate.regions scope (states n).system.world.machine)
      (fun n => scopeLabel scope ((labels n).bind operationObservation)) := by
  have formed : ∀ n, WellFormed certificate invariants layout (states n) := by
    intro n
    induction n with
    | zero => exact initial
    | succ n ih => exact preservation ih (run n)
  refine ⟨formed, ?_, (fun n => atomic_step (run n)), ?_⟩
  · intro n
    exact Objects.fixed_step (formed n).system.1 (Objects.system_world_step (formed n).system (system_step (run n)))
  · intro scope n
    exact Objects.scope_step certificate scope (formed n).system.1 (formed n).scope
      (Objects.system_world_step (formed n).system (system_step (run n)))

theorem members_monotone {body certificate invariants layout s u event}
    (step : @Step body certificate invariants layout s event u) :
    ∀ provider, s.admitted provider → u.admitted provider := by
  intro provider member
  cases step with
  | operate u label actual sameMembers => simpa [sameMembers] using member
  | switching u label actual running sameMembers => simpa [sameMembers] using member
  | admit new own peers initial => exact Or.inl member

theorem history_members {body certificate invariants layout s u trace}
    (run : Execution (@Step body certificate invariants layout) s trace u) :
    ∀ provider, s.admitted provider → u.admitted provider := by
  induction run with
  | nil => exact fun _ member => member
  | cons first rest ih => exact fun provider member => ih provider (members_monotone first provider member)

/-- A retained reader accepts current data after arbitrary later admissions,
births, switches and draining; no old heap is restored. -/
theorem backward_acceptance {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat)
    {s u : Machine} {trace : List RunningObservation}
    (wf : WellFormed certificate invariants layout s)
    (run : Execution (Step certificate invariants layout) s trace u)
    (provider : Provider) (old : s.admitted provider) :
    invariants provider u.system.world.machine.heap :=
  (composition certificate invariants layout wf run).1.accepted provider (history_members run provider old)

/-- New code families cannot change the layout expected by a method selected
on a surviving object. The lookup is justified, not assumed as a step premise. -/
theorem selected_layout {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat)
    {s u next : Machine} {trace : List RunningObservation}
    (wf : WellFormed certificate invariants layout s)
    (run : Execution (Step certificate invariants layout) s trace u)
    (thread id entry : Nat) (provider : Provider) (command : Command) (result : Nat)
    (descriptor : Objects.Descriptor) (live : u.system.world.objects id = some descriptor)
    (call : Step certificate invariants layout u
      (some (.operation (.action thread (.object id) entry provider command result))) next) :
    layout provider entry = descriptor.layout := by
  have final := (composition certificate invariants layout wf run).1
  have actual := Objects.system_world_step final.system (system_step call)
  have method := Objects.selected_method final.system.1 descriptor live actual
  exact final.types id descriptor live entry provider method

end Replacement.Evolution
