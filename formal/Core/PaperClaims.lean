import Core.ScheduledSelection
import Core.TSORegions
import Core.Linearization
import Core.Recovery

namespace Replacement.PaperClaims

/-- One control model: the ORIGINAL logical-thread scheduler, TSO memory,
captured/queued tasks and switch controller. This is not a native executor. -/
structure State (Context : Type) where
  tasks : ScheduledSelection.State Context
  switches : SwitchMachine

def dispatch {Context} (scopeOf : Context → Scope) (bindings : Bindings) (context : Context) : RuleSelection.Choice :=
  ⟨scopeOf context, fun entry => bindings ⟨scopeOf context, entry⟩⟩

def Linked {Context} (scopeOf : Context → Scope) (s : State Context) : Prop :=
  s.tasks.rule = dispatch scopeOf s.switches.bindings

def publish {Context} (scopeOf : Context → Scope) (s : State Context) (id : Nat) (request : SwitchRequest) : State Context :=
  let bindings := applyPatch request.patch s.switches.bindings
  ⟨{s.tasks with epoch := s.tasks.epoch + 1, rule := dispatch scopeOf bindings},
    ⟨bindings, put s.switches.requests id (some {request with outcome := some true})⟩⟩

def taskScope {Context} (s : ScheduledSelection.State Context) : ScheduledSelection.Observation → Scope
  | .selection (.begin _ _ _ scope _ _) | .selection (.action _ _ scope _ _ _) => scope
  | .machine (.program owner _) => ((s.active owner).map (fun task => task.choice.scope)).getD .global
  | _ => .global

/-- The scope annotation is derived ghost observation, never a runtime lookup. -/
inductive Observation where
  | work (scope : Scope) (event : ScheduledSelection.Observation)
  | switching (event : SwitchObservation)

/-- Work is the existing scheduler relation, including migration, queue
capture/resume/cancel and every original TSO event. Rule publication is the
existing prepared switch commit and selector update on the SAME transition.
The conditions below are model contracts, not new production checks. -/
inductive Step {Context} (scopeOf : Context → Scope) (schema : TypedFields.Schema)
    (live : Nat → Nat → Prop) (components : InterleavedCalls.Components)
    (address : Provider → Entry → Nat) (mode : Mode) : State Context → Option Observation → State Context → Prop where
  | work (s : State Context) (next : ScheduledSelection.State Context) (event : Option ScheduledSelection.Observation)
      (actual : ScheduledSelection.Step schema live components address mode s.tasks event next)
      (sameRule : next.rule = s.tasks.rule) :
      Step scopeOf schema live components address mode s (event.map (fun label => .work (taskScope s.tasks label) label)) ⟨next, s.switches⟩
  | control (s : State Context) (next : SwitchMachine) (event : Option SwitchObservation)
      (actual : SwitchStep s.switches event next) (sameBindings : next.bindings = s.switches.bindings) :
      Step scopeOf schema live components address mode s (event.map Observation.switching) ⟨s.tasks, next⟩
  | commit (s : State Context) (id : Nat) (request : SwitchRequest)
      (found : s.switches.requests id = some request) (pending : request.outcome = none) (prepared : request.remaining = []) :
      Step scopeOf schema live components address mode s none (publish scopeOf s id request)

def workEvent : Observation → Option ScheduledSelection.Observation
  | .work _ event => some event
  | .switching _ => none

def switchEvent : Observation → Option SwitchObservation
  | .switching event => some event
  | .work _ _ => none

def observationScope : Observation → Scope
  | .work scope _ => scope
  | .switching _ => .global

def memoryEvent (event : Observation) : Option ConcurrentFields.Observation :=
  ScheduledSelection.memoryLabel (workEvent event)

private theorem tasks_step {Context scopeOf schema live components address mode s u event}
    (actual : @Step Context scopeOf schema live components address mode s event u) :
    RuleTSO.WithIdle (ScheduledSelection.Step schema live components address mode) s.tasks (event.bind workEvent) u.tasks := by
  cases actual with
  | work next event actual sameRule =>
    exact Or.inr (by cases event <;> simpa [workEvent] using actual)
  | control next event actual sameBindings =>
    exact Or.inl ⟨by cases event <;> rfl, rfl⟩
  | commit id request found pending prepared =>
    exact Or.inr (ScheduledSelection.Step.selection (RuleSelection.Step.update s.tasks _) True.intro)

private theorem switch_step {Context scopeOf schema live components address mode s u event}
    (actual : @Step Context scopeOf schema live components address mode s event u) :
    RuleTSO.WithIdle SwitchStep s.switches (event.bind switchEvent) u.switches := by
  cases actual with
  | work next event actual sameRule => exact Or.inl ⟨by cases event <;> rfl, rfl⟩
  | control next event actual sameBindings => exact Or.inr (by cases event <;> simpa [switchEvent] using actual)
  | commit id request found pending prepared => exact Or.inr (.commit s.switches id request found pending prepared)

private theorem project_history {S T E F : Type} {step : S → Option E → S → Prop}
    (target : T → Option F → T → Prop) (view : S → T) (label : E → Option F)
    (simulation : ∀ {s u event}, step s event u → RuleTSO.WithIdle target (view s) (event.bind label) (view u))
    {s u trace} (history : Execution step s trace u) :
    Execution target (view s) (trace.filterMap label) (view u) := by
  apply TSORegions.erase_idles
  induction history with
  | nil => exact .nil _
  | cons first rest ih =>
    have labels (event : Option E) (tail : List E) : (event.toList ++ tail).filterMap label = (event.bind label).toList ++ tail.filterMap label := by
      cases event with
      | none => rfl
      | some event => cases selected : label event <;> simp [selected]
    rw [labels]
    exact .cons (simulation first) ih

private theorem formed_step {Context scopeOf schema live components address mode s u event}
    (wf : RuleSelection.WellFormed s.tasks) (linked : Linked scopeOf s)
    (actual : @Step Context scopeOf schema live components address mode s event u) :
    RuleSelection.WellFormed u.tasks ∧ Linked scopeOf u := by
  have formed : RuleSelection.WellFormed u.tasks := by
    rcases tasks_step actual with idle | effect
    · exact idle.2 ▸ wf
    · exact ScheduledSelection.selection_preservation wf effect
  refine ⟨formed, ?_⟩
  cases actual with
  | work next event actual sameRule => exact sameRule.trans linked
  | control next event actual sameBindings => simpa only [Linked, sameBindings] using linked
  | commit => rfl

private theorem fixed_step {Context scopeOf schema live components address s u event}
    (wf : RuleSelection.WellFormed s.tasks)
    (actual : @Step Context scopeOf schema live components address .live s event u) :
    Step scopeOf schema live components address .fixed s event u := by
  cases actual with
  | work next event actual sameRule => exact .work s next event (ScheduledSelection.reference_step wf actual) sameRule
  | control next event actual sameBindings => exact .control s next event actual sameBindings
  | commit id request found pending prepared => exact .commit s id request found pending prepared

/-- Claim 1: one retained configuration for each logical operation, with
the very same whole concurrent history, including queued work and rollback. -/
theorem claim_1_configuration {Context scopeOf schema live components address s u trace}
    (wf : RuleSelection.WellFormed s.tasks) (linked : Linked scopeOf s)
    (history : Execution (@Step Context scopeOf schema live components address .live) s trace u) :
    RuleSelection.WellFormed u.tasks ∧ Linked scopeOf u ∧
      Execution (Step scopeOf schema live components address .fixed) s trace u := by
  induction history with
  | nil => exact ⟨wf, linked, .nil _⟩
  | cons first rest ih =>
    have next := formed_step wf linked first
    have tail := ih next.1 next.2
    exact ⟨tail.1, tail.2.1, .cons (fixed_step wf first) tail.2.2⟩

def scopeRegion (regions : Regions) (scope : Scope) : TSORegions.Region Nat {a : Nat // Visible regions scope a} where
  embed address := address.val
  select address := if visible : Visible regions scope address then some ⟨address, visible⟩ else none
  selected := by
    intro global localAddress
    by_cases visible : Visible regions scope global
    · simp only [dif_pos visible, Option.some.injEq]
      exact ⟨congrArg Subtype.val, fun same => Subtype.ext same⟩
    · rw [dif_neg visible]
      constructor
      · intro impossible; cases impossible
      · intro same
        exact False.elim (visible (same ▸ localAddress.property))

private theorem memory_history {Context scopeOf schema live components address mode s u trace}
    (history : Execution (@Step Context scopeOf schema live components address mode) s trace u) :
    Execution X86TSO.Step s.tasks.resource.shared (trace.filterMap memoryEvent) u.tasks.resource.shared := by
  apply project_history X86TSO.Step (fun state : State Context => state.tasks.resource.shared) memoryEvent _ history
  intro before after event actual
  rcases tasks_step actual with idle | effect
  · refine Or.inl ⟨?_, congrArg (fun value : ScheduledSelection.State Context => value.resource.shared) idle.2⟩
    cases event with
    | none => rfl
    | some event =>
      change ScheduledSelection.memoryLabel (workEvent event) = none
      have noneWork : workEvent event = none := idle.1
      rw [noneWork]
      rfl
  · have memory := ScheduledSelection.memory_step effect
    cases event <;> simpa [memoryEvent] using memory

/-- Component/environment footprint contract, supplied for all trust tiers.
It classifies original events and performs no runtime read or permission test. -/
def Footprint (regions : Regions) (trace : List Observation) : Prop :=
  ∀ event ∈ trace, match memoryEvent event with
    | some (.load _ address _) | some (.store _ address _) | some (.exchange _ address _ _) => Visible regions (observationScope event) address
    | _ => True

/-- Claim 2: each scope has an execution of the ORIGINAL isolated TSO
machine over exactly its private and declared shared addresses. Forwarded
reads and CPU FIFO ownership are preserved; foreign shared effects remain
environment effects. The whole logical history also has fixed resolution. -/
theorem claim_2_scope_system {Context scopeOf schema live components address s u trace}
    (regions : Regions) (scope : Scope)
    (wf : RuleSelection.WellFormed s.tasks) (linked : Linked scopeOf s)
    (history : Execution (@Step Context scopeOf schema live components address .live) s trace u)
    (footprint : Footprint regions trace) :
    Execution (Step scopeOf schema live components address .fixed) s trace u ∧
    Execution X86TSO.Step (TSORegions.project (scopeRegion regions scope) id s.tasks.resource.shared)
      (TSORegions.projectTrace (scopeRegion regions scope) id (trace.filterMap memoryEvent))
      (TSORegions.project (scopeRegion regions scope) id u.tasks.resource.shared) ∧
    (∀ cpu address, X86TSO.read (TSORegions.project (scopeRegion regions scope) id u.tasks.resource.shared) cpu address =
      X86TSO.read u.tasks.resource.shared cpu address.val) ∧
    (∀ event ∈ trace, observationScope event = scope →
      ((memoryEvent event).bind (TSORegions.projectEvent (scopeRegion regions scope) id)).map
        (TSORegions.extendEvent (scopeRegion regions scope) id) = memoryEvent event) := by
  refine ⟨(claim_1_configuration wf linked history).2.2,
    TSORegions.project_execution_exact (scopeRegion regions scope) id (memory_history history),
    (fun cpu address => TSORegions.read_project (scopeRegion regions scope) id _ cpu address), ?_⟩
  intro event member own
  have access := footprint event member
  cases memoryCase : memoryEvent event with
  | none => rfl
  | some physical =>
    cases physical with
    | fence => rfl
    | load cpu address value | store cpu address value | exchange cpu address before value =>
      have visible : Visible regions scope address := by simpa only [memoryCase, own] using access
      simp [TSORegions.projectEvent, TSORegions.extendEvent, scopeRegion, visible]

/-- Claim 3: an effect visible to a different scope must be declared shared.
Private code-binding patches also leave all other scopes' rule choices exact.
The footprint is the explicit static/mixed-trust component contract. -/
theorem claim_3_shared_only {Context scopeOf schema live components address s u trace}
    (regions : Regions)
    (wf : RuleSelection.WellFormed s.tasks) (linked : Linked scopeOf s)
    (history : Execution (@Step Context scopeOf schema live components address .live) s trace u)
    (footprint : Footprint regions trace) :
    Execution (Step scopeOf schema live components address .fixed) s trace u ∧
    (∀ event ∈ trace, ∀ peer, peer ≠ observationScope event →
      ConcurrentFields.Written (fun address _ => Visible regions peer address → regions address = none) (memoryEvent event)) ∧
    (∀ (patch : Patch) (owner : Scope), (∀ edit ∈ patch, edit.key.scope = owner) →
      ∀ context, scopeOf context ≠ owner →
        dispatch scopeOf (applyPatch patch u.switches.bindings) context = dispatch scopeOf u.switches.bindings context) := by
  refine ⟨(claim_1_configuration wf linked history).2.2, ?_, ?_⟩
  · intro event member peer different
    have access := footprint event member
    cases memoryCase : memoryEvent event with
    | none => trivial
    | some physical =>
      cases physical with
      | load | fence => trivial
      | store cpu address value | exchange cpu address before value =>
        simp only [memoryCase] at access
        intro visible
        rcases access with shared | own
        · exact shared
        · rcases visible with shared | theirs
          · exact shared
          · exact False.elim (different (Option.some.inj (theirs.symm.trans own)))
  · intro patch owner confined context different
    apply congrArg (RuleSelection.Choice.mk (scopeOf context))
    funext entry
    apply patch_frame
    rintro ⟨edit, member, same⟩
    have ownerKey := confined edit member
    have equal := congrArg Key.scope same
    exact different (equal.symm.trans ownerKey)

/-- Claim 4: all invocation/response histories refine the existing atomic
switch specification. A ready retained inverse request restores only bindings
and preserves the CURRENT data/FIFOs, migrated contexts, active and queued
work and origins, including independent foreign binding edits. -/
theorem claim_4_atomic_rollback {Context scopeOf schema live components address s u trace}
    (wf : RuleSelection.WellFormed s.tasks) (linked : Linked scopeOf s)
    (history : Execution (@Step Context scopeOf schema live components address .live) s trace u)
    (own foreign : Patch) (before : Bindings) (disjoint : DisjointPatches own foreign)
    (current : u.switches.bindings = applyPatch foreign (applyPatch own before))
    (id : Nat) (request : SwitchRequest) (found : u.switches.requests id = some request)
    (pending : request.outcome = none) (prepared : request.remaining = [])
    (inverse : request.patch = inversePatch own before)
    (retained : ∀ context, RuleSelection.Resident u.tasks.resident (dispatch scopeOf (applyPatch foreign before) context)) :
    Execution (Step scopeOf schema live components address .fixed) s trace u ∧
    Execution AtomicStep (atomicView s.switches) (trace.filterMap switchEvent) (atomicView u.switches) ∧
    ∃ rolled, Step scopeOf schema live components address .live u none rolled ∧
      rolled.switches.bindings = applyPatch foreign before ∧
      rolled.tasks.resource = u.tasks.resource ∧ rolled.tasks.active = u.tasks.active ∧
      rolled.tasks.queued = u.tasks.queued ∧ rolled.tasks.origins = u.tasks.origins ∧
      (∀ context, RuleSelection.Resident rolled.tasks.resident (rolled.tasks.rule context)) := by
  have switches := project_history SwitchStep (fun state : State Context => state.switches) switchEvent switch_step history
  refine ⟨(claim_1_configuration wf linked history).2.2, switch_linearizability switches,
    publish scopeOf u id request, .commit u id request found pending prepared, ?_, rfl, rfl, rfl, rfl, ?_⟩
  · change applyPatch request.patch u.switches.bindings = _
    rw [inverse, inverse_is_undo, current, recovery_exactness own foreign before disjoint]
  · intro context
    change RuleSelection.Resident u.tasks.resident (dispatch scopeOf (applyPatch request.patch u.switches.bindings) context)
    rw [inverse, inverse_is_undo, current, recovery_exactness own foreign before disjoint]
    exact retained context

end Replacement.PaperClaims
