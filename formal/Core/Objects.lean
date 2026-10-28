import Core.Availability
import Core.Soundness
import Core.TwoVersion

namespace Replacement.Objects

/-- The saved method table and layout belong to the object, not its caller's
current view. References describe existing ownership, not added call counters. -/
structure Descriptor where
  installed : Patch
  layout : Nat

structure World where
  machine : State
  objects : Nat → Option Descriptor
  references : Nat → Option Nat

def empty : Bindings := fun _ => none

def methods (descriptor : Descriptor) (id : Nat) (entry : Entry) : Option Provider :=
  applyPatch descriptor.installed empty ⟨.object id, entry⟩

def ScopedObject (patch : Patch) (id : Nat) : Prop :=
  ∀ edit ∈ patch, edit.key.scope = .object id

def NoUsers (s : State) (id : Nat) : Prop :=
  ∀ thread operation, s.threads thread = some operation → operation.scope ≠ .object id

def WellFormed (s : World) : Prop :=
  Replacement.WellFormed s.machine ∧
  (∀ id descriptor, s.objects id = some descriptor → ScopedObject descriptor.installed id ∧
    ∀ entry, s.machine.bindings ⟨.object id, entry⟩ = methods descriptor id entry) ∧
  (∀ id, s.objects id = none → ∀ entry, s.machine.bindings ⟨.object id, entry⟩ = none) ∧
  (∀ reference id, s.references reference = some id → ∃ descriptor, s.objects id = some descriptor)

theorem patch_at (patch : Patch) (a b : Bindings) (key : Key) (same : a key = b key) :
    applyPatch patch a key = applyPatch patch b key := by
  induction patch generalizing a b with
  | nil => exact same
  | cons edit rest ih =>
    apply ih
    by_cases equal : key = edit.key <;> simp [put, equal, same]

theorem foreign_frame (patch : Patch) (id : Nat) (scopeOk : ScopedObject patch id)
    (bindings : Bindings) (key : Key) (different : key.scope ≠ .object id) :
    applyPatch patch bindings key = bindings key := by
  apply patch_frame
  rintro ⟨edit, member, equal⟩
  exact different ((congrArg Key.scope equal).symm.trans (scopeOk edit member))

theorem quiet_object (s : State) (id : Nat) (patch : Patch)
    (scopeOk : ScopedObject patch id) (quiet : NoUsers s id) : Quiescent s patch := by
  intro thread operation active entry declared
  rintro ⟨edit, member, equal⟩
  exact quiet thread operation active ((congrArg Key.scope equal).symm.trans (scopeOk edit member))

/-- Fresh creation and final destruction can change object keys. They keep
all active snapshots coherent using the same publication argument as the core. -/
theorem publication_preserves (s : State) (patch : Patch) (wf : Replacement.WellFormed s)
    (quiet : Quiescent s patch)
    (resident : ∀ key provider, applyPatch patch s.bindings key = some provider → s.resident provider) :
    Replacement.WellFormed { s with bindings := applyPatch patch s.bindings } := by
  refine ⟨resident, ?_⟩
  intro thread operation active entry declared
  exact (wf.2 thread operation active entry declared).trans
    (patch_frame patch s.bindings _ (quiet thread operation active entry declared)).symm

def create (s : World) (id reference : Nat) (patch : Patch) (layout : Nat) : World :=
  { machine := { s.machine with bindings := applyPatch patch s.machine.bindings }
    objects := put s.objects id (some ⟨patch, layout⟩)
    references := put s.references reference (some id) }

def remove (s : World) (id : Nat) (descriptor : Descriptor) : World :=
  { s with
    machine := { s.machine with bindings := applyPatch (inversePatch descriptor.installed empty) s.machine.bindings }
    objects := put s.objects id none }

/-- A call borrows an existing reference. This is a static lifetime premise,
not a lookup added to an object method. -/
def EntryReference (s : World) : Option Event → Prop
  | some (.begin _ (.object id) _) => ∃ reference, s.references reference = some id
  | _ => True

inductive Step (body : Body) : World → Option Event → World → Prop where
  | ordinary (s u : World) (event : Option Event)
      (actual : AdmissibleStep body s.machine event u.machine)
      (objects : u.objects = s.objects) (references : u.references = s.references)
      (borrowed : EntryReference s event) : Step body s event u
  | create (s : World) (id reference : Nat) (patch : Patch) (layout : Nat)
      (fresh : s.objects id = none) (freshReference : s.references reference = none)
      (scopeOk : ScopedObject patch id) (quiet : NoUsers s.machine id)
      (resident : ∀ key provider, applyPatch patch s.machine.bindings key = some provider → s.machine.resident provider) :
      Step body s none (create s id reference patch layout)
  | retain (s : World) (old reference id : Nat) (found : s.references old = some id)
      (fresh : s.references reference = none) :
      Step body s none { s with references := put s.references reference (some id) }
  | release (s : World) (reference : Nat) :
      Step body s none { s with references := put s.references reference none }
  | remove (s : World) (id : Nat) (descriptor : Descriptor)
      (found : s.objects id = some descriptor)
      (unreferenced : ∀ reference, s.references reference ≠ some id) (quiet : NoUsers s.machine id) :
      Step body s none (remove s id descriptor)

theorem ordinary_object_frame {body s u event} (actual : AdmissibleStep body s event u) (id entry : Nat) :
    u.bindings ⟨.object id, entry⟩ = s.bindings ⟨.object id, entry⟩ := by
  cases actual <;> try rfl
  case publish tx scopeOk objects quiet coherent resident =>
    apply patch_frame
    rintro ⟨edit, member, equal⟩
    exact objects edit member id (congrArg Key.scope equal)

theorem inverse_scoped (patch : Patch) (id : Nat) (scopeOk : ScopedObject patch id) :
    ScopedObject (inversePatch patch empty) id := by
  intro edit member
  obtain ⟨original, included, equal⟩ := inverse_keys patch empty edit member
  exact (congrArg Key.scope equal).trans (scopeOk original included)

theorem remove_empty (s : World) (id : Nat) (descriptor : Descriptor)
    (coherent : ∀ entry, s.machine.bindings ⟨.object id, entry⟩ = methods descriptor id entry) :
    ∀ entry, (remove s id descriptor).machine.bindings ⟨.object id, entry⟩ = none := by
  intro entry
  simp only [remove, inverse_is_undo]
  by_cases touched : touches descriptor.installed ⟨.object id, entry⟩
  · exact undo_restores _ _ _ _ touched
  · rw [undo_frame _ _ _ _ touched, coherent]
    exact patch_frame descriptor.installed empty _ touched

theorem remove_resident (s : World) (id : Nat) (descriptor : Descriptor) (wf : Replacement.WellFormed s.machine) :
    ∀ key provider, (remove s id descriptor).machine.bindings key = some provider → s.machine.resident provider := by
  intro key provider bound
  change applyPatch (inversePatch descriptor.installed empty) s.machine.bindings key = some provider at bound
  rw [inverse_is_undo] at bound
  by_cases touched : touches descriptor.installed key
  · rw [undo_restores _ _ _ _ touched] at bound
    cases bound
  · rw [undo_frame _ _ _ _ touched] at bound
    exact wf.1 key provider bound

theorem preservation {body : Body} {s u : World} {event : Option Event}
    (wf : WellFormed s) (step : Step body s event u) : WellFormed u := by
  obtain ⟨machine, live, dead, references⟩ := wf
  cases step with
  | ordinary u event actual objects refs borrowed =>
    refine ⟨Replacement.preservation machine actual, ?_, ?_, ?_⟩
    · intro id descriptor found
      obtain ⟨scopeOk, same⟩ := live id descriptor (objects ▸ found)
      exact ⟨scopeOk, fun entry => (ordinary_object_frame actual id entry).trans (same entry)⟩
    · intro id absent entry
      exact (ordinary_object_frame actual id entry).trans (dead id (objects ▸ absent) entry)
    · intro reference id found
      obtain ⟨descriptor, present⟩ := references reference id (refs ▸ found)
      exact ⟨descriptor, objects.symm ▸ present⟩
  | create id reference patch layout fresh freshReference scopeOk quiet resident =>
    refine ⟨publication_preserves s.machine patch machine (quiet_object _ _ _ scopeOk quiet) resident, ?_, ?_, ?_⟩
    · intro other descriptor found
      by_cases equal : other = id
      · subst other
        have same : descriptor = ⟨patch, layout⟩ := Option.some.inj (by simpa [create, put] using found) |>.symm
        subst descriptor
        exact ⟨scopeOk, fun entry => patch_at patch _ empty _ (dead id fresh entry)⟩
      · obtain ⟨original, same⟩ := live other descriptor (by simpa [create, put, equal] using found)
        exact ⟨original, fun entry =>
          (foreign_frame patch id scopeOk _ _ (by simpa using equal)).trans (same entry)⟩
    · intro other absent entry
      have different : other ≠ id := by intro equal; subst other; simp [create, put] at absent
      exact (foreign_frame patch id scopeOk _ _ (by simpa using different)).trans
        (dead other (by simpa [create, put, different] using absent) entry)
    · intro ref other found
      by_cases equal : ref = reference
      · subst ref
        have same : other = id := Option.some.inj (by simpa [create, put] using found) |>.symm
        subst other
        exact ⟨⟨patch, layout⟩, by simp [create, put]⟩
      · obtain ⟨descriptor, present⟩ := references ref other (by simpa [create, put, equal] using found)
        have different : other ≠ id := by intro same; subst other; rw [fresh] at present; contradiction
        exact ⟨descriptor, by simpa [create, put, different] using present⟩
  | retain old reference id found fresh =>
    refine ⟨machine, live, dead, ?_⟩
    intro ref other present
    by_cases equal : ref = reference
    · subst ref
      have same : other = id := Option.some.inj (by simpa [put] using present) |>.symm
      subst other
      exact references old id found
    · exact references ref other (by simpa [put, equal] using present)
  | release reference =>
    refine ⟨machine, live, dead, ?_⟩
    intro ref id found
    by_cases equal : ref = reference
    · subst ref; simp [put] at found
    · exact references ref id (by simpa [put, equal] using found)
  | remove id descriptor found unreferenced quiet =>
    obtain ⟨scopeOk, coherent⟩ := live id descriptor found
    have inverse := inverse_scoped descriptor.installed id scopeOk
    refine ⟨publication_preserves _ _ machine (quiet_object _ _ _ inverse quiet)
      (remove_resident s id descriptor machine), ?_, ?_, ?_⟩
    · intro other kept present
      have different : other ≠ id := by intro same; subst other; simp [remove, put] at present
      obtain ⟨own, same⟩ := live other kept (by simpa [remove, put, different] using present)
      exact ⟨own, fun entry =>
        (foreign_frame _ id inverse _ _ (by simpa using different)).trans (same entry)⟩
    · intro other absent entry
      by_cases equal : other = id
      · subst other; exact remove_empty s id descriptor coherent entry
      · exact (foreign_frame _ id inverse _ _ (by simpa using equal)).trans
          (dead other (by simpa [remove, put, equal] using absent) entry)
    · intro reference other present
      obtain ⟨kept, presentBefore⟩ := references reference other present
      have different : other ≠ id := by intro same; subst other; exact unreferenced reference present
      exact ⟨kept, by simpa [remove, put, different] using presentBefore⟩

end Replacement.Objects

namespace Replacement.Objects

theorem fixed_step {body s u event} (wf : WellFormed s) (step : Step body s event u) :
    Replacement.Step body .fixed s.machine event u.machine := by
  cases step with
  | ordinary u event actual objects references borrowed => exact Replacement.fixed_step wf.1 actual
  | create id reference patch layout fresh freshReference scopeOk quiet resident =>
    exact .publish s.machine ⟨.object id, [], s.machine.bindings, patch⟩
  | retain old reference id found fresh => exact .publish s.machine ⟨.global, [], s.machine.bindings, []⟩
  | release reference => exact .publish s.machine ⟨.global, [], s.machine.bindings, []⟩
  | remove id descriptor found unreferenced quiet =>
    exact .publish s.machine ⟨.object id, [], empty, inversePatch descriptor.installed empty⟩

/-- Logical operations retain their entry configuration even across the
creation and final destruction of arbitrarily many other objects. -/
theorem simulation {body s u trace} (wf : WellFormed s) (run : Execution (Step body) s trace u) :
    WellFormed u ∧ Execution (Replacement.Step body .fixed) s.machine trace u.machine := by
  induction run with
  | nil => exact ⟨wf, .nil _⟩
  | cons first rest ih =>
    have next := preservation wf first
    obtain ⟨final, history⟩ := ih next
    exact ⟨final, .cons (fixed_step wf first) history⟩

theorem version_consistency {body s u trace} (wf : WellFormed s) (run : Execution (Step body) s trace u) :
    VersionConsistent body s.machine trace := ⟨trace, ⟨u.machine, (simulation wf run).2⟩, rfl⟩

/-- Only destruction can discard an object's layout/table; a fresh allocation
cannot overwrite one that is still live. -/
theorem descriptor_fixed {body s u event} (step : Step body s event u) (id : Nat)
    (before after : Descriptor) (live : s.objects id = some before) (kept : u.objects id = some after) :
    before = after := by
  cases step with
  | ordinary u event actual objects references borrowed => exact Option.some.inj (live.symm.trans (objects ▸ kept))
  | create other reference patch layout fresh freshReference scopeOk quiet resident =>
    have different : id ≠ other := by intro same; subst id; rw [fresh] at live; contradiction
    exact Option.some.inj (live.symm.trans (by simpa [create, put, different] using kept))
  | retain old reference other found fresh => exact Option.some.inj (live.symm.trans kept)
  | release reference => exact Option.some.inj (live.symm.trans kept)
  | remove other descriptor found unreferenced quiet =>
    have different : id ≠ other := by intro same; subst id; simp [remove, put] at kept
    exact Option.some.inj (live.symm.trans (by simpa [remove, put, different] using kept))

def SurvivingStep (body : Body) (id : Nat) (s : World) (event : Option Event) (u : World) : Prop :=
  Step body s event u ∧ ∃ descriptor, u.objects id = some descriptor

/-- A live object's representation survives all caller-view switches and
reference transfers until that object's final destruction. -/
theorem descriptor_history {body id s u trace} (descriptor : Descriptor)
    (live : s.objects id = some descriptor) (run : Execution (SurvivingStep body id) s trace u) :
    u.objects id = some descriptor := by
  induction run with
  | nil => exact live
  | cons first rest ih =>
    obtain ⟨next, kept⟩ := first.2
    have same := descriptor_fixed first.1 id descriptor next live kept
    subst next
    exact ih kept

/-- Method code cannot be reclaimed merely because its original task switched
versions: the existing object's table still owns a resident binding. -/
theorem method_resident (s : World) (wf : WellFormed s) (id : Nat) (descriptor : Descriptor)
    (live : s.objects id = some descriptor) (entry : Entry) (provider : Provider)
    (method : methods descriptor id entry = some provider) : s.machine.resident provider :=
  wf.1.1 _ _ (((wf.2.1 id descriptor live).2 entry).trans method)

/-- Reference transfer cannot silently rebind an object to the caller's view. -/
theorem retained_reference (s : World) (old reference id : Nat)
    (found : s.references old = some id) (fresh : s.references reference = none) (body : Body) :
    ∃ u, Step body s none u ∧ u.references reference = some id ∧ u.objects = s.objects :=
  ⟨{ s with references := put s.references reference (some id) }, .retain s old reference id found fresh,
    by simp [put], rfl⟩

/-- An owned reference excludes final destruction in the very next step;
releasing it does not itself free the code or layout. -/
theorem reference_keeps_object {body s u event} (wf : WellFormed s) (step : Step body s event u)
    (reference id : Nat) (held : s.references reference = some id) :
    ∃ descriptor, s.objects id = some descriptor ∧ u.objects id = some descriptor := by
  obtain ⟨descriptor, live⟩ := wf.2.2.2 reference id held
  refine ⟨descriptor, live, ?_⟩
  cases step with
  | ordinary u event actual objects references borrowed => simpa [objects] using live
  | create other newReference patch layout fresh freshReference scopeOk quiet resident =>
    have different : id ≠ other := by intro same; subst id; rw [fresh] at live; contradiction
    simpa [create, put, different] using live
  | retain old ref other found fresh => exact live
  | release ref => exact live
  | remove other removed found unreferenced quiet =>
    have different : id ≠ other := by intro same; subst id; exact unreferenced reference held
    simpa [remove, put, different] using live

end Replacement.Objects

namespace Replacement.Objects

theorem call_has_owner {body s u thread id kind} (wf : WellFormed s)
    (step : Step body s (some (.begin thread (.object id) kind)) u) :
    ∃ reference descriptor, s.references reference = some id ∧ s.objects id = some descriptor := by
  cases step with
  | ordinary u event actual objects references borrowed =>
    obtain ⟨reference, held⟩ := borrowed
    obtain ⟨descriptor, live⟩ := wf.2.2.2 reference id held
    exact ⟨reference, descriptor, held, live⟩

def CertifiedStep {body : Body} (certificate : ScopeCertificate body) (env : Envelope)
    (s : World) (event : Option Event) (u : World) : Prop :=
  Step body s event u ∧ ScopeAdmitted certificate s.machine ∧ ScopeAdmitted certificate u.machine ∧
  (∀ key provider, s.machine.bindings key = some provider → env.members provider) ∧
  (∀ key provider, u.machine.bindings key = some provider → env.members provider)

theorem invariant_step {body s u event} (env : Envelope) (covered : Covered body env)
    (published : ∀ key provider, s.machine.bindings key = some provider → env.members provider)
    (accepted : env.invariant s.machine.heap) (step : Step body s event u) : env.invariant u.machine.heap := by
  cases step with
  | ordinary u event actual objects references borrowed =>
    exact Replacement.invariant_step covered published accepted actual
  | create => exact accepted
  | retain => exact accepted
  | release => exact accepted
  | remove => exact accepted

theorem scope_step {body s u event} (certificate : ScopeCertificate body) (scope : Scope)
    (wf : WellFormed s) (admitted : ScopeAdmitted certificate s.machine) (step : Step body s event u) :
    IsolatedStep body certificate.regions scope (scopeView certificate.regions scope s.machine)
      (scopeLabel scope event) (scopeView certificate.regions scope u.machine) := by
  cases step with
  | ordinary u event actual objects references borrowed => exact Replacement.scope_step certificate scope wf.1 admitted actual
  | create id reference patch layout fresh freshReference scopeOk quiet resident =>
    exact IsolatedStep.rebind _ (fun entry => applyPatch patch s.machine.bindings ⟨scope, entry⟩)
  | retain => exact IsolatedStep.idle _
  | release => exact IsolatedStep.idle _
  | remove id descriptor found unreferenced quiet =>
    exact IsolatedStep.rebind _ (fun entry => applyPatch (inversePatch descriptor.installed empty) s.machine.bindings ⟨scope, entry⟩)

theorem scoped_history {body s u trace} (certificate : ScopeCertificate body) (env : Envelope)
    (wf : WellFormed s) (run : Execution (CertifiedStep certificate env) s trace u) :
    ∀ scope, Execution (IsolatedStep body certificate.regions scope) (scopeView certificate.regions scope s.machine)
      (trace.filter (fun event => eventScope event == scope)) (scopeView certificate.regions scope u.machine) := by
  intro scope
  induction run with
  | nil => exact .nil _
  | @cons s mid u event trace first rest ih =>
    have next := ih (preservation wf first.1)
    have projected := scope_step certificate scope wf first.2.1 first.1
    have combined := Execution.cons projected next
    cases event with
    | none => simpa [scopeLabel] using combined
    | some e => by_cases same : eventScope e = scope <;> simpa [scopeLabel, same] using combined

theorem accepted_history {body s u trace} (certificate : ScopeCertificate body) (env : Envelope)
    (covered : Covered body env) (accepted : env.invariant s.machine.heap)
    (run : Execution (CertifiedStep certificate env) s trace u) : env.invariant u.machine.heap := by
  induction run with
  | nil => exact accepted
  | cons first rest ih => exact ih (invariant_step env covered first.2.2.2.1 accepted first.1)

/-- Creation/draining extend the same local-to-global guarantee: operation
configurations, all live representations and isolated scope traces survive
arbitrary lifetimes and interleavings. Ordinary memory remains unmediated. -/
theorem running_system {body s u trace} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (members : Provider → Prop)
    (localCertificates : LocalCertificates body invariants members)
    (wf : WellFormed s) (accepted : allRepresentations members invariants s.machine.heap)
    (run : Execution (CertifiedStep certificate (representationEnvelope members invariants)) s trace u) :
    WellFormed u ∧ VersionConsistent body s.machine trace ∧ allRepresentations members invariants u.machine.heap ∧
    ∀ scope, Execution (IsolatedStep body certificate.regions scope) (scopeView certificate.regions scope s.machine)
      (trace.filter (fun event => eventScope event == scope)) (scopeView certificate.regions scope u.machine) := by
  have actual := execution_weaken (fun _ _ _ step => step.1) run
  exact ⟨(simulation wf actual).1, version_consistency wf actual,
    accepted_history certificate _ (local_pairs_cover localCertificates) accepted run,
    scoped_history certificate _ wf run⟩

end Replacement.Objects

namespace Replacement.Objects

/-- Even after the final external reference is released, an in-flight object
operation prevents removal. The old layout and methods drain with that call. -/
theorem active_keeps_descriptor {body s u event} (step : Step body s event u) (id thread : Nat)
    (operation : Operation) (descriptor : Descriptor) (active : s.machine.threads thread = some operation)
    (scope : operation.scope = .object id) (live : s.objects id = some descriptor) :
    u.objects id = some descriptor := by
  cases step with
  | ordinary u event actual objects references borrowed => simpa [objects] using live
  | create other reference patch layout fresh freshReference scopeOk quiet resident =>
    have different : id ≠ other := by intro same; subst id; rw [fresh] at live; contradiction
    simpa [create, put, different] using live
  | retain => exact live
  | release => exact live
  | remove other removed found unreferenced quiet =>
    have different : id ≠ other := by intro same; subst id; exact quiet thread operation active scope
    simpa [remove, put, different] using live

theorem action_binding {body s u thread scope entry provider command result}
    (actual : AdmissibleStep body s (some (.action thread scope entry provider command result)) u) :
    s.bindings ⟨scope, entry⟩ = some provider := by
  cases actual with
  | action thread operation entry provider command next active declared bound run => exact bound

/-- The caller's current process configuration is irrelevant to the selected
method: object operations resolve through the object's original table. -/
theorem selected_method {body s u thread id entry provider command result}
    (wf : WellFormed s) (descriptor : Descriptor) (live : s.objects id = some descriptor)
    (step : Step body s (some (.action thread (.object id) entry provider command result)) u) :
    methods descriptor id entry = some provider := by
  cases step with
  | ordinary u event actual objects references borrowed =>
    exact ((wf.2.1 id descriptor live).2 entry).symm.trans (action_binding actual)

/-- Final removal is available once existing references and operations have
drained. It clears only this object's methods and keeps current heap data. -/
theorem removal_available (body : Body) (s : World) (id : Nat) (descriptor : Descriptor)
    (wf : WellFormed s) (live : s.objects id = some descriptor)
    (unreferenced : ∀ reference, s.references reference ≠ some id) (quiet : NoUsers s.machine id) :
    ∃ u, Step body s none u ∧ WellFormed u ∧ u.objects id = none ∧ u.machine.heap = s.machine.heap ∧
      ∀ entry, u.machine.bindings ⟨.object id, entry⟩ = none := by
  have step := Step.remove (body := body) s id descriptor live unreferenced quiet
  exact ⟨remove s id descriptor, step, preservation wf step, by simp [remove, put], rfl,
    remove_empty s id descriptor (wf.2.1 id descriptor live).2⟩

end Replacement.Objects

namespace Replacement.Objects

/-- Infinite object lifetimes and an unbounded stream of births/deaths use
explicit state streams, not an inference from finite stress tests. -/
theorem infinite_running_system {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (members : Provider → Prop)
    (localCertificates : LocalCertificates body invariants members)
    (states : Nat → World) (labels : Nat → Option Event)
    (wf : WellFormed (states 0)) (accepted : allRepresentations members invariants (states 0).machine.heap)
    (run : Run (CertifiedStep certificate (representationEnvelope members invariants)) states labels) :
    (∀ n, WellFormed (states n)) ∧
    InfiniteVersionConsistent body (fun n => (states n).machine) labels ∧
    (∀ n, allRepresentations members invariants (states n).machine.heap) ∧
    ∀ scope, Run (IsolatedStep body certificate.regions scope)
      (fun n => scopeView certificate.regions scope (states n).machine) (fun n => scopeLabel scope (labels n)) := by
  have formed : ∀ n, WellFormed (states n) := by
    intro n
    induction n with
    | zero => exact wf
    | succ n ih => exact preservation ih (run n).1
  have data : ∀ n, allRepresentations members invariants (states n).machine.heap := by
    intro n
    induction n with
    | zero => exact accepted
    | succ n ih => exact invariant_step _ (local_pairs_cover localCertificates) (run n).2.2.2.1 ih (run n).1
  exact ⟨formed, fun n => fixed_step (formed n) (run n).1, data,
    fun scope n => scope_step certificate scope (formed n) (run n).2.1 (run n).1⟩

end Replacement.Objects

namespace Replacement.Objects

/-- Retirement must account for object-owned method pointers, even if the
object has no current caller and its creating task has changed versions. -/
theorem object_prevents_retirement (s : World) (wf : WellFormed s) (id : Nat)
    (descriptor : Descriptor) (live : s.objects id = some descriptor) (entry : Entry) (provider : Provider)
    (method : methods descriptor id entry = some provider) : ¬ Unreferenced s.machine provider := by
  intro unreferenced
  exact unreferenced.1 _ (((wf.2.1 id descriptor live).2 entry).trans method)

end Replacement.Objects

namespace Replacement.Objects

/-- Active calls refer to live objects. With this invariant, freshness alone
proves creation quiescence; allocating an object needs no new stack check. -/
def CallsLive (s : World) : Prop :=
  ∀ thread operation, s.machine.threads thread = some operation →
    ∀ id, operation.scope = .object id → ∃ descriptor, s.objects id = some descriptor

theorem fresh_has_no_users (s : World) (calls : CallsLive s) (id : Nat) (fresh : s.objects id = none) :
    NoUsers s.machine id := by
  intro thread operation active scope
  obtain ⟨descriptor, live⟩ := calls thread operation active id scope
  rw [fresh] at live
  contradiction

theorem machine_calls_preserved (objects : Nat → Option Descriptor) (references : Nat → Option Nat)
    (validReferences : ∀ reference id, references reference = some id → ∃ descriptor, objects id = some descriptor)
    {body : Body} {before after : State} {event : Option Event}
    (calls : CallsLive ⟨before, objects, references⟩) (actual : AdmissibleStep body before event after)
    (borrowed : EntryReference ⟨before, objects, references⟩ event) : CallsLive ⟨after, objects, references⟩ := by
  intro thread operation active id scope
  cases actual with
  | begin t sc kind entries idle provided =>
    by_cases same : thread = t
    · subst thread
      have equal := Option.some.inj (by simpa [put] using active)
      subst operation
      have selected : sc = .object id := scope
      subst sc
      obtain ⟨reference, held⟩ := borrowed
      exact validReferences reference id held
    · exact calls thread operation (by simpa [put, same] using active) id scope
  | action t previous entry provider command next found declared bound run =>
    by_cases same : thread = t
    · subst thread
      have equal := Option.some.inj (by simpa [put] using active)
      subst operation
      exact calls t previous found id scope
    · exact calls thread operation (by simpa [put, same] using active) id scope
  | finish t previous found =>
    have different : thread ≠ t := by intro same; subst thread; simp [put] at active
    exact calls thread operation (by simpa [put, different] using active) id scope
  | publish => exact calls thread operation active id scope
  | load => exact calls thread operation active id scope
  | retire => exact calls thread operation active id scope

theorem calls_preserved {body s u event} (wf : WellFormed s) (calls : CallsLive s)
    (step : Step body s event u) : CallsLive u := by
  cases step with
  | ordinary u event actual objects references borrowed =>
    have kept := machine_calls_preserved s.objects s.references wf.2.2.2 calls actual borrowed
    simpa [CallsLive, objects] using kept
  | create newId reference patch layout fresh freshReference scopeOk quiet resident =>
    intro thread operation active id scope
    obtain ⟨descriptor, live⟩ := calls thread operation active id scope
    have different : id ≠ newId := by intro same; subst id; rw [fresh] at live; contradiction
    exact ⟨descriptor, by simpa [create, put, different] using live⟩
  | retain => exact calls
  | release => exact calls
  | remove removedId descriptor found unreferenced quiet =>
    intro thread operation active id scope
    obtain ⟨kept, live⟩ := calls thread operation active id scope
    have different : id ≠ removedId := by intro same; subst id; exact quiet thread operation active scope
    exact ⟨kept, by simpa [remove, put, different] using live⟩

theorem lifetime_history {body s u trace} (wf : WellFormed s) (calls : CallsLive s)
    (run : Execution (Step body) s trace u) : WellFormed u ∧ CallsLive u := by
  induction run with
  | nil => exact ⟨wf, calls⟩
  | cons first rest ih => exact ih (preservation wf first) (calls_preserved wf calls first)

/-- Publication of a freshly allocated object follows from existing lifetime
and residency facts; it requires no new per-call or allocation-time test. -/
theorem creation_available (body : Body) (s : World) (id reference : Nat) (patch : Patch) (layout : Nat)
    (wf : WellFormed s) (calls : CallsLive s) (fresh : s.objects id = none)
    (freshReference : s.references reference = none) (scopeOk : ScopedObject patch id)
    (resident : ∀ key provider, applyPatch patch s.machine.bindings key = some provider → s.machine.resident provider) :
    ∃ u, Step body s none u ∧ WellFormed u ∧ CallsLive u ∧ u.objects id = some ⟨patch, layout⟩ := by
  have step := Step.create (body := body) s id reference patch layout fresh freshReference scopeOk
    (fresh_has_no_users s calls id fresh) resident
  exact ⟨create s id reference patch layout, step, preservation wf step, calls_preserved wf calls step,
    by simp [create, put]⟩

end Replacement.Objects

namespace Replacement.Objects

/-- A method's accepted object layout is a static type/version fact. It is
checked when a factory's table is admitted, not on each method invocation. -/
def Fits (layout : Provider → Entry → Nat) (id : Nat) (descriptor : Descriptor) : Prop :=
  ∀ entry provider, methods descriptor id entry = some provider → layout provider entry = descriptor.layout

def LayoutsValid (layout : Provider → Entry → Nat) (s : World) : Prop :=
  ∀ id descriptor, s.objects id = some descriptor → Fits layout id descriptor

def TypedStep (body : Body) (layout : Provider → Entry → Nat)
    (s : World) (event : Option Event) (u : World) : Prop :=
  Step body s event u ∧
    ∀ id descriptor, u.objects id = some descriptor → s.objects id = none → Fits layout id descriptor

/-- Reuse the types of existing objects; only newly allocated tables need a
new certificate. Destruction and process-view changes cannot weaken a type. -/
theorem layouts_preserved {body layout s u event} (valid : LayoutsValid layout s)
    (step : TypedStep body layout s event u) : LayoutsValid layout u := by
  intro id descriptor live
  cases before : s.objects id with
  | none => exact step.2 id descriptor live before
  | some old =>
    have equal := descriptor_fixed step.1 id old descriptor before live
    subst descriptor
    exact valid id old before

theorem layouts_history {body layout s u trace} (valid : LayoutsValid layout s)
    (run : Execution (TypedStep body layout) s trace u) : LayoutsValid layout u := by
  induction run with
  | nil => exact valid
  | cons first rest ih => exact ih (layouts_preserved valid first)

/-- A method selected after any typed lifetime history expects exactly the
layout that this object retained, independently of the caller's current view. -/
theorem method_layout_after_history {body layout s u trace thread id entry provider command result next}
    (wf : WellFormed s) (valid : LayoutsValid layout s)
    (run : Execution (TypedStep body layout) s trace u) (descriptor : Descriptor)
    (live : u.objects id = some descriptor)
    (call : Step body u (some (.action thread (.object id) entry provider command result)) next) :
    layout provider entry = descriptor.layout := by
  have history := execution_weaken (fun _ _ _ step => step.1) run
  have final := (simulation wf history).1
  exact layouts_history valid run id descriptor live entry provider (selected_method final descriptor live call)

end Replacement.Objects
