import Core.ThreadScheduling

namespace Replacement.ScheduledSelection

abbrev State (Context : Type) := RuleSelection.State Context ThreadScheduling.State
abbrev Behavior := RuleSelection.Behavior ThreadScheduling.State ThreadScheduling.Observation

/-- A dispatch executes the existing scheduler's actual CALL to the supplied
provider/entry address. The address table is model input, not native evidence. -/
def dispatchBody (schema : TypedFields.Schema) (live : Nat → Nat → Prop)
    (components : InterleavedCalls.Components) (address : Provider → Entry → Nat) : Behavior :=
  fun provider entry localState before event after next =>
    ∃ thread cpu, event = .program thread (.call cpu (address provider entry)) ∧
      ThreadScheduling.Step schema live components before (some event) after ∧ next = localState + 1

/-- The action and the saved machine context name the same logical operation.
This is a model correspondence premise, not a new production test. -/
def ActionOwner : Option (RuleSelection.Event ThreadScheduling.Observation) → Prop
  | some (.action thread _ _ _ _ (.program owner _)) => owner = thread
  | some (.action _ _ _ _ _ _) => False
  | _ => True

def Background : Option ThreadScheduling.Observation → Prop
  | some (.program _ (.call _ _)) => False
  | _ => True

inductive Observation where
  | selection (event : RuleSelection.Event ThreadScheduling.Observation)
  | machine (event : ThreadScheduling.Observation)

/-- Only dispatch CALLs belong to selector actions. Callee fields, returns,
preemption, migration and physical-buffer flushes interleave individually. -/
inductive Step {Context} (schema : TypedFields.Schema) (live : Nat → Nat → Prop)
    (components : InterleavedCalls.Components) (address : Provider → Entry → Nat) (mode : Mode) :
    State Context → Option Observation → State Context → Prop where
  | selection {s u event}
      (actual : RuleSelection.Step (dispatchBody schema live components address) mode s event u)
      (owner : ActionOwner event) :
      Step schema live components address mode s (event.map Observation.selection) u
  | background (s : State Context) (event : Option ThreadScheduling.Observation) (next : ThreadScheduling.State)
      (actual : ThreadScheduling.Step schema live components s.resource event next)
      (ordinary : Background event) :
      Step schema live components address mode s (event.map Observation.machine)
        (ThreadScheduling.withResource s next)

theorem selected_call_step {Context schema live components address mode} (s : State Context)
    (innerContext : Context) (cpu : Nat) (task : RuleSelection.Task) (entry : Entry) (provider : Provider)
    (next : ThreadScheduling.State) (active : s.active (s.resource.running cpu) = some task)
    (selected : RuleSelection.resolve mode s task entry = some provider)
    (actual : ThreadScheduling.Step schema live components s.resource
      (some (.program (s.resource.running cpu) (.call cpu (address provider entry)))) next) :
    Step schema live components address mode s
      (some (.selection (.action (s.resource.running cpu) task.origin task.choice.scope entry provider
        (.program (s.resource.running cpu) (.call cpu (address provider entry))))))
      {s with resource := next, active := (put s.active (s.resource.running cpu)
        (some {task with localState := task.localState + 1}))} :=
  .selection (.action s (s.resource.running cpu) task innerContext entry provider _ next
    (task.localState + 1) active selected ⟨s.resource.running cpu, cpu, rfl, actual, rfl⟩) rfl

theorem selection_preservation {Context schema live components address mode s u event}
    (wf : @RuleSelection.WellFormed Context ThreadScheduling.State s)
    (actual : Step schema live components address mode s event u) : RuleSelection.WellFormed u := by
  cases actual with
  | selection actual owner => exact RuleSelection.preservation wf actual
  | background event next actual ordinary => exact ThreadScheduling.rule_resource_wellformed s next wf

theorem reference_step {Context schema live components address s u event}
    (wf : @RuleSelection.WellFormed Context ThreadScheduling.State s)
    (actual : Step schema live components address .live s event u) :
    Step schema live components address .fixed s event u := by
  cases actual with
  | selection actual owner => exact .selection (RuleSelection.reference_step wf actual) owner
  | background event next actual ordinary => exact .background s event next actual ordinary

theorem consistency {Context schema live components address s u trace}
    (wf : @RuleSelection.WellFormed Context ThreadScheduling.State s)
    (run : Execution (Step schema live components address .live) s trace u) :
    RuleSelection.WellFormed u ∧ Execution (Step schema live components address .fixed) s trace u := by
  induction run with
  | nil => exact ⟨wf, .nil _⟩
  | cons first _ ih =>
    obtain ⟨formed, tail⟩ := ih (selection_preservation wf first)
    exact ⟨formed, .cons (reference_step wf first) tail⟩

theorem infinite_consistency {Context schema live components address} (states : Nat → State Context)
    (labels : Nat → Option Observation) (wf : RuleSelection.WellFormed (states 0))
    (run : Run (Step schema live components address .live) states labels) :
    (∀ turn, RuleSelection.WellFormed (states turn)) ∧
      Run (Step schema live components address .fixed) states labels := by
  have formed : ∀ turn, RuleSelection.WellFormed (states turn) := by
    intro turn
    induction turn with
    | zero => exact wf
    | succ turn ih => exact selection_preservation ih (run turn)
  exact ⟨formed, fun turn => reference_step (formed turn) (run turn)⟩

def schedulerLabel : Option Observation → Option ThreadScheduling.Observation
  | some (.selection (.action _ _ _ _ _ event)) => some event
  | some (.machine event) => some event
  | _ => none

theorem scheduler_step {Context schema live components address mode s u event}
    (actual : @Step Context schema live components address mode s event u) :
    RuleTSO.WithIdle (ThreadScheduling.Step schema live components)
      s.resource (schedulerLabel event) u.resource := by
  cases actual with
  | selection actual owner =>
    cases actual with
    | action thread task innerContext entry provider observation resource next active selected executed =>
      obtain ⟨_, _, _, instruction, _⟩ := executed
      exact Or.inr instruction
    | resolve | invalidate | update | begin | enqueue | resume | cancel | finish | load | retire =>
      exact Or.inl ⟨rfl, rfl⟩
  | background event next actual ordinary =>
    cases event <;> exact Or.inr actual

def schedulerTrace (trace : List Observation) : List ThreadScheduling.Observation :=
  trace.flatMap (fun event => (schedulerLabel (some event)).toList)

theorem scheduler_machine_trace (trace : List ThreadScheduling.Observation) :
    schedulerTrace (trace.map Observation.machine) = trace := by
  induction trace with
  | nil => rfl
  | cons event rest ih => simpa only [List.map_cons, schedulerTrace, List.flatMap_cons, schedulerLabel, List.cons_append,
      List.nil_append] using congrArg (List.cons event) ih

theorem scheduler_trace_append (event : Option Observation) (trace : List Observation) :
    schedulerTrace (event.toList ++ trace) = (schedulerLabel event).toList ++ schedulerTrace trace := by
  cases event with
  | none => rfl
  | some event => cases event <;> simp [schedulerTrace]

theorem scheduler_execution {Context schema live components address mode s u trace}
    (run : Execution (@Step Context schema live components address mode) s trace u) :
    Execution (ThreadScheduling.Step schema live components) s.resource (schedulerTrace trace) u.resource := by
  apply TSORegions.erase_idles
  induction run with
  | nil => exact .nil _
  | cons first _ ih =>
    rw [scheduler_trace_append]
    exact .cons (scheduler_step first) ih

theorem scheduler_run {Context schema live components address mode} (states : Nat → State Context)
    (labels : Nat → Option Observation) (run : Run (Step schema live components address mode) states labels) :
    Run (RuleTSO.WithIdle (ThreadScheduling.Step schema live components)) (fun turn => (states turn).resource)
      (fun turn => schedulerLabel (labels turn)) := fun turn => scheduler_step (run turn)

theorem typed_step {Context schema live authority components address mode s u event}
    (certified : InterleavedCalls.Certified schema authority components)
    (typed : ThreadScheduling.WellFormed schema live authority components s.resource)
    (actual : @Step Context schema live components address mode s event u) :
    ThreadScheduling.WellFormed schema live authority components u.resource := by
  rcases scheduler_step actual with idle | effect
  · exact idle.2 ▸ typed
  · exact ThreadScheduling.preservation certified typed effect

theorem typed_execution {Context schema live authority components address mode s u trace}
    (certified : InterleavedCalls.Certified schema authority components)
    (typed : ThreadScheduling.WellFormed schema live authority components s.resource)
    (run : Execution (@Step Context schema live components address mode) s trace u) :
    ThreadScheduling.WellFormed schema live authority components u.resource :=
  ThreadScheduling.execution_typed certified typed (scheduler_execution run)

theorem typed_run {Context schema live authority components address mode} (states : Nat → State Context)
    (labels : Nat → Option Observation) (certified : InterleavedCalls.Certified schema authority components)
    (initial : ThreadScheduling.WellFormed schema live authority components (states 0).resource)
    (run : Run (Step schema live components address mode) states labels) :
    ∀ turn, ThreadScheduling.WellFormed schema live authority components (states turn).resource := by
  intro turn
  induction turn with
  | zero => exact initial
  | succ turn ih => exact typed_step certified ih (run turn)

def memoryLabel (event : Option Observation) : Option ConcurrentFields.Observation :=
  ThreadScheduling.memoryLabel (schedulerLabel event)

theorem memory_step {Context schema live components address mode s u event}
    (actual : @Step Context schema live components address mode s event u) :
    RuleTSO.WithIdle X86TSO.Step s.resource.shared (memoryLabel event) u.resource.shared := by
  rcases scheduler_step actual with idle | effect
  · exact Or.inl ⟨by rw [memoryLabel, idle.1]; rfl, congrArg ThreadScheduling.State.shared idle.2⟩
  · exact ThreadScheduling.memory_step effect

def memoryTrace (trace : List Observation) : List ConcurrentFields.Observation :=
  ThreadScheduling.memoryTrace (schedulerTrace trace)

theorem memory_execution {Context schema live components address mode s u trace}
    (run : Execution (@Step Context schema live components address mode) s trace u) :
    Execution X86TSO.Step s.resource.shared (memoryTrace trace) u.resource.shared :=
  ThreadScheduling.memory_execution_exact (scheduler_execution run)

theorem memory_run {Context schema live components address mode} (states : Nat → State Context)
    (labels : Nat → Option Observation) (run : Run (Step schema live components address mode) states labels) :
    Run (RuleTSO.WithIdle X86TSO.Step) (fun turn => (states turn).resource.shared)
      (fun turn => memoryLabel (labels turn)) := fun turn => memory_step (run turn)

theorem joint_execution {Context schema live authority components address s u trace}
    (certified : InterleavedCalls.Certified schema authority components)
    (wf : @RuleSelection.WellFormed Context ThreadScheduling.State s)
    (typed : ThreadScheduling.WellFormed schema live authority components s.resource)
    (run : Execution (Step schema live components address .live) s trace u) :
    RuleSelection.WellFormed u ∧ ThreadScheduling.WellFormed schema live authority components u.resource ∧
      Execution (Step schema live components address .fixed) s trace u ∧
      Execution (ThreadScheduling.Step schema live components) s.resource (schedulerTrace trace) u.resource ∧
      Execution X86TSO.Step s.resource.shared (memoryTrace trace) u.resource.shared :=
  ⟨(consistency wf run).1, typed_execution certified typed run, (consistency wf run).2,
    scheduler_execution run, memory_execution run⟩

/-- A real data/background step followed by the ORIGINAL selected CALL. Only
the selected task's local state advances; captures and queued work are kept.
The source resource changes are actual old scheduler steps, not a desired
post-state bridge. -/
theorem background_selected_call {Context schema live authority components address}
    (s : State Context) (innerContext : Context) (cpu : Nat) (task : RuleSelection.Task)
    (entry : Entry) (provider : Provider) (dataEvent : ConcurrentFields.Observation)
    (middle final : ThreadScheduling.State)
    (certified : InterleavedCalls.Certified schema authority components)
    (wf : RuleSelection.WellFormed s) (typed : ThreadScheduling.WellFormed schema live authority components s.resource)
    (active : s.active (s.resource.running cpu) = some task)
    (selected : RuleSelection.resolve .live s task entry = some provider)
    (metadata : ThreadScheduling.Step schema live components s.resource
      (some (.program (s.resource.running cpu) (.data dataEvent))) middle)
    (call : ThreadScheduling.Step schema live components middle
      (some (.program (s.resource.running cpu) (.call cpu (address provider entry)))) final) :
    let next := {s with
      resource := final
      active := put s.active (s.resource.running cpu) (some {task with localState := task.localState + 1})}
    let trace := [Observation.machine (.program (s.resource.running cpu) (.data dataEvent)),
      .selection (.action (s.resource.running cpu) task.origin task.choice.scope entry provider
        (.program (s.resource.running cpu) (.call cpu (address provider entry))))]
    Execution (Step schema live components address .live) s trace next ∧
      Execution (Step schema live components address .fixed) s trace next ∧
      RuleSelection.WellFormed next ∧ ThreadScheduling.WellFormed schema live authority components next.resource ∧
      next.queued = s.queued ∧ next.origins = s.origins ∧ next.resident = s.resident ∧
      next.active (s.resource.running cpu) = some {task with localState := task.localState + 1} ∧
      ∀ other, other ≠ s.resource.running cpu → next.active other = s.active other := by
  let stored := ThreadScheduling.withResource s middle
  have first : Step schema live components address .live s
      (some (.machine (.program (s.resource.running cpu) (.data dataEvent)))) stored :=
    .background s _ middle metadata True.intro
  have running := ThreadScheduling.program_running metadata
  have second := selected_call_step (schema := schema) (live := live) (components := components)
    (address := address) (mode := Mode.live) stored innerContext cpu task entry provider final
    (by simpa [stored, ThreadScheduling.withResource, running] using active) selected
    (by simpa [stored, ThreadScheduling.withResource, running] using call)
  have history : Execution (Step schema live components address .live) s
      [Observation.machine (.program (s.resource.running cpu) (.data dataEvent)),
        .selection (.action (s.resource.running cpu) task.origin task.choice.scope entry provider
          (.program (s.resource.running cpu) (.call cpu (address provider entry))))]
      {s with
        resource := final
        active := put s.active (s.resource.running cpu) (some {task with localState := task.localState + 1})} := by
    refine Execution.cons first ?_
    simpa [stored, ThreadScheduling.withResource, running] using Execution.cons second (Execution.nil _)
  have joint := joint_execution certified wf typed history
  refine ⟨history, joint.2.2.1, joint.1, joint.2.1, rfl, rfl, rfl, ?_, ?_⟩
  · simp [put]
  · intro other different; simp [put, different]

theorem joint_run {Context schema live authority components address} (states : Nat → State Context)
    (labels : Nat → Option Observation) (certified : InterleavedCalls.Certified schema authority components)
    (wf : RuleSelection.WellFormed (states 0))
    (typed : ThreadScheduling.WellFormed schema live authority components (states 0).resource)
    (run : Run (Step schema live components address .live) states labels) :
    (∀ turn, RuleSelection.WellFormed (states turn)) ∧
      (∀ turn, ThreadScheduling.WellFormed schema live authority components (states turn).resource) ∧
      Run (Step schema live components address .fixed) states labels ∧
      Run (RuleTSO.WithIdle (ThreadScheduling.Step schema live components))
        (fun turn => (states turn).resource) (fun turn => schedulerLabel (labels turn)) ∧
      Run (RuleTSO.WithIdle X86TSO.Step) (fun turn => (states turn).resource.shared)
        (fun turn => memoryLabel (labels turn)) :=
  ⟨(infinite_consistency states labels wf run).1, typed_run states labels certified typed run,
    (infinite_consistency states labels wf run).2, scheduler_run states labels run, memory_run states labels run⟩

theorem origin_step {Context schema live components address mode s u event root origin}
    (actual : @Step Context schema live components address mode s event u)
    (recorded : s.origins root = some origin) : u.origins root = some origin := by
  cases actual with
  | selection actual owner => exact RuleSelection.origin_step actual recorded
  | background => exact recorded

theorem origin_history {Context schema live components address mode s u trace root origin}
    (run : Execution (@Step Context schema live components address mode) s trace u)
    (recorded : s.origins root = some origin) : u.origins root = some origin := by
  induction run with
  | nil => exact recorded
  | cons first _ ih => exact ih (origin_step first recorded)

theorem queued_configuration {Context schema live components address s u trace root origin slot task}
    (wf : @RuleSelection.WellFormed Context ThreadScheduling.State s)
    (history : Execution (Step schema live components address .live) s trace u)
    (recorded : s.origins root = some origin) (pending : u.queued slot = some task)
    (lineage : task.origin = root) :
    task.choice = origin.choice ∧ RuleSelection.Resident u.resident origin.choice := by
  have formed := (consistency wf history).1
  obtain ⟨captured, found, same⟩ := (formed.queued slot task pending).1
  rw [lineage] at found
  have equal := Option.some.inj (found.symm.trans (origin_history history recorded))
  subst captured
  exact ⟨same, same ▸ (formed.queued slot task pending).2⟩

theorem active_configuration {Context schema live components address s u trace root origin thread task}
    (wf : @RuleSelection.WellFormed Context ThreadScheduling.State s)
    (history : Execution (Step schema live components address .live) s trace u)
    (recorded : s.origins root = some origin) (active : u.active thread = some task)
    (lineage : task.origin = root) :
    task.choice = origin.choice ∧ RuleSelection.Resident u.resident origin.choice ∧
      ∀ entry provider, origin.choice.entries entry = some provider → ¬ RuleSelection.Unreferenced u provider := by
  have formed := (consistency wf history).1
  obtain ⟨captured, found, same⟩ := (formed.active thread task active).1
  rw [lineage] at found
  have equal := Option.some.inj (found.symm.trans (origin_history history recorded))
  subst captured
  refine ⟨same, same ▸ (formed.active thread task active).2, ?_⟩
  intro entry provider selected
  exact RuleSelection.active_blocks_retirement active (by simpa [same] using selected)

theorem call_component {schema live components s u thread cpu target}
    (actual : ThreadScheduling.Step schema live components s (some (.program thread (.call cpu target))) u) :
    ∃ function, components target = some function ∧
      (u.threads thread).control.code = function.code ∧ (u.threads thread).control.pc = target := by
  cases actual with
  | program label next instruction =>
    generalize callEq : some (InterleavedCalls.Observation.call cpu target) = event at instruction
    cases instruction with
    | field selected instruction rest head => simp at callEq
    | exit selected frame rest unreachable head saved => simp at callEq
    | environment event next actual rely => cases event <;> simp at callEq
    | call selected destination function rest framePointer freshStack head found allocated =>
      obtain ⟨rfl, rfl⟩ := InterleavedCalls.Observation.call.inj (Option.some.inj callEq)
      exact ⟨function, found, by simp [ThreadScheduling.commit, ThreadScheduling.take,
        ThreadScheduling.actor, InterleavedCalls.enter, TypedCalls.enter, put],
        by simp [ThreadScheduling.commit, ThreadScheduling.take, ThreadScheduling.actor,
          InterleavedCalls.enter, TypedCalls.enter, put]⟩

/-- This binds an actual selected CALL to both its running logical context
and its immutable captured origin, after arbitrary queued/migrating history. -/
theorem dispatch_configuration {Context schema live components address s u trace v root origin thread scope entry provider event}
    (wf : @RuleSelection.WellFormed Context ThreadScheduling.State s)
    (history : Execution (Step schema live components address .live) s trace u)
    (recorded : s.origins root = some origin)
    (actual : Step schema live components address .live u
      (some (.selection (.action thread root scope entry provider event))) v) :
    ∃ cpu, event = .program thread (.call cpu (address provider entry)) ∧
      u.resource.running cpu = thread ∧ scope = origin.choice.scope ∧
      origin.choice.entries entry = some provider ∧ u.resident provider := by
  have formed := (consistency wf history).1
  have retained := origin_history history recorded
  generalize labelEq : some (Observation.selection (.action thread root scope entry provider event)) = label at actual
  cases actual with
  | @selection after selected action owner =>
    cases selected with
    | none => simp at labelEq
    | some selected =>
      have eventEq : RuleSelection.Event.action thread root scope entry provider event = selected :=
        Observation.selection.inj (Option.some.inj labelEq)
      subst selected
      cases action with
      | action thread task innerContext entry provider observation resource next active selected executed =>
        obtain ⟨logical, cpu, observed, instruction, _⟩ := executed
        subst event
        have equal : logical = thread := owner
        subst logical
        have running := (ThreadScheduling.program_thread instruction).1
        obtain ⟨captured, found, sameScope, chosen⟩ := RuleSelection.inner_choice formed active selected
        have same : captured = origin := Option.some.inj (found.symm.trans retained)
        subst captured
        exact ⟨cpu, rfl, running.symm, sameScope, chosen, (formed.active thread task active).2 entry provider selected⟩
  | background event next instruction ordinary => cases event <;> simp at labelEq

theorem dispatch_entered {Context schema live components address s u trace v root origin thread scope entry provider event}
    (wf : @RuleSelection.WellFormed Context ThreadScheduling.State s)
    (history : Execution (Step schema live components address .live) s trace u)
    (recorded : s.origins root = some origin)
    (actual : Step schema live components address .live u
      (some (.selection (.action thread root scope entry provider event))) v) :
    ∃ cpu function, event = .program thread (.call cpu (address provider entry)) ∧
      u.resource.running cpu = thread ∧ scope = origin.choice.scope ∧
      origin.choice.entries entry = some provider ∧ u.resident provider ∧
      components (address provider entry) = some function ∧
      (v.resource.threads thread).control.code = function.code ∧
      (v.resource.threads thread).control.pc = address provider entry := by
  obtain ⟨cpu, observed, running, sameScope, chosen, resident⟩ := dispatch_configuration wf history recorded actual
  rcases scheduler_step actual with idle | instruction
  · cases idle.1
  · change ThreadScheduling.Step schema live components u.resource (some event) v.resource at instruction
    rw [observed] at instruction
    obtain ⟨function, found, code, pc⟩ := call_component instruction
    exact ⟨cpu, function, observed, running, sameScope, chosen, resident, found, code, pc⟩

def StableStep {Context} (schema : TypedFields.Schema) (live : Nat → Nat → Prop)
    (components : InterleavedCalls.Components) (address : Provider → Entry → Nat) (mode : Mode)
    (invariant : Heap → Prop) (s : State Context) (event : Option Observation) (u : State Context) : Prop :=
  Step schema live components address mode s event u ∧
    ConcurrentFields.Written (ConcurrentFields.Preserves invariant) (memoryLabel event)

theorem invariant_step {Context schema live components address mode invariant s u event}
    (valid : ConcurrentFields.Committed invariant (ThreadScheduling.view s.resource).data)
    (actual : @StableStep Context schema live components address mode invariant s event u) :
    ConcurrentFields.Committed invariant (ThreadScheduling.view u.resource).data := by
  rcases scheduler_step actual.1 with idle | effect
  · exact idle.2 ▸ valid
  · exact ThreadScheduling.invariant_step valid ⟨effect, actual.2⟩

theorem invariant_execution {Context schema live components address mode invariant s u trace}
    (valid : ConcurrentFields.Committed invariant (ThreadScheduling.view s.resource).data)
    (run : Execution (@StableStep Context schema live components address mode invariant) s trace u) :
    ConcurrentFields.Committed invariant (ThreadScheduling.view u.resource).data := by
  induction run with
  | nil => exact valid
  | cons first _ ih => exact ih (invariant_step valid first)

theorem invariant_run {Context schema live components address mode invariant} (states : Nat → State Context)
    (labels : Nat → Option Observation)
    (initial : ConcurrentFields.Committed invariant (ThreadScheduling.view (states 0).resource).data)
    (run : Run (StableStep schema live components address mode invariant) states labels) :
    ∀ turn, ConcurrentFields.Committed invariant (ThreadScheduling.view (states turn).resource).data := by
  intro turn
  induction turn with
  | zero => exact initial
  | succ turn ih => exact invariant_step ih (run turn)

/-- Lift actual ordinary scheduler events without changing captured metadata.
The already existing Background classification is an explicit model premise;
this theorem adds no constructor, classifier or production refusal. -/
theorem background_execution {Context schema live components address mode}
    (template : State Context) {before after : ThreadScheduling.State} {trace}
    (actual : Execution (ThreadScheduling.Step schema live components) before trace after)
    (ordinary : ∀ event ∈ trace, Background (some event)) :
    Execution (Step schema live components address mode)
      (ThreadScheduling.withResource template before) (trace.map Observation.machine)
      (ThreadScheduling.withResource template after) := by
  induction actual with
  | nil => exact .nil _
  | @cons before middle after event trace first rest ih =>
    have allowed : Background event := by
      cases event with
      | none => trivial
      | some event => exact ordinary event (by simp)
    have head : Step schema live components address mode (ThreadScheduling.withResource template before)
        (event.map Observation.machine) (ThreadScheduling.withResource template middle) :=
      .background (ThreadScheduling.withResource template before) event middle first allowed
    have tail := ih (fun event member => ordinary event (by simp [member]))
    cases event <;> simpa using Execution.cons head tail

end Replacement.ScheduledSelection
