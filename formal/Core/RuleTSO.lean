import Core.RuleSelection
import Core.ConcurrentFields

namespace Replacement.RuleTSO
open ConcurrentFields

abbrev State (Context : Type) := RuleSelection.State Context Machine
abbrev Observation := RuleSelection.Event (Option ConcurrentFields.Observation)
abbrev Behavior := RuleSelection.Behavior Machine (Option ConcurrentFields.Observation)

/-- The component model's action must execute the claimed field-machine
transition. This is the model composition interface, not a compiler axiom. -/
def BodyBridge (schema : TypedFields.Schema) (live : Nat → Nat → Prop) (body : Behavior) : Prop :=
  ∀ provider entry localState before event after next,
    body provider entry localState before event after next →
      ConcurrentFields.Step schema live before event after

/-- A concrete finite field-program instance of the bridge. The provider,
entry and local program offset determine the actual remaining component code;
the model relation does not admit an unrelated CPU instruction as that body. -/
def fieldBody (schema : TypedFields.Schema)
    (components : Provider → Entry → List TypedFields.Instruction) : Behavior :=
  fun provider entry localState before event after next =>
    ∃ cpu instruction rest,
      (components provider entry).drop localState = instruction :: rest ∧
      before.code cpu = (components provider entry).drop localState ∧
      event = some (ConcurrentFields.observation before cpu instruction) ∧
      after = issue schema before cpu instruction rest ∧ next = localState + 1

theorem field_body_bridge (schema : TypedFields.Schema) (live : Nat → Nat → Prop)
    (components : Provider → Entry → List TypedFields.Instruction) :
    BodyBridge schema live (fieldBody schema components) := by
  intro provider entry localState before event after next actual
  obtain ⟨cpu, instruction, rest, head, bound, observed, executed, _⟩ := actual
  rw [observed, executed]
  exact .instruction before cpu instruction rest (bound.trans head)

def afterFlush {Context} (s : State Context) (next : Shared) : State Context :=
  {s with resource := {s.resource with shared := next}}

/-- Original rule steps are unchanged. Natural flushes can happen without an
active operation, including after its finish; they execute only existing TSO
silent steps. No new source instruction or production gate is introduced. -/
inductive Step {Context} (body : Behavior) (mode : Mode) :
    State Context → Option Observation → State Context → Prop where
  | selection {s u event} (actual : RuleSelection.Step body mode s event u) : Step body mode s event u
  | flush (s : State Context) (next : Shared) (actual : X86TSO.Step s.resource.shared none next) :
      Step body mode s none (afterFlush s next)

theorem flush_wellformed {Context} (s : State Context) (next : Shared)
    (wf : RuleSelection.WellFormed s) : RuleSelection.WellFormed (afterFlush s next) :=
  ⟨wf.caches, wf.active, wf.queued⟩

theorem preservation {Context body mode s u event} (wf : @RuleSelection.WellFormed Context Machine s)
    (actual : Step body mode s event u) : RuleSelection.WellFormed u := by
  cases actual with
  | selection actual => exact RuleSelection.preservation wf actual
  | flush next actual => exact flush_wellformed s next wf

theorem reference_step {Context body s u event} (wf : @RuleSelection.WellFormed Context Machine s)
    (actual : Step body .live s event u) : Step body .fixed s event u := by
  cases actual with
  | selection actual => exact .selection (RuleSelection.reference_step wf actual)
  | flush next actual => exact .flush s next actual

theorem consistency {Context body s u trace} (wf : @RuleSelection.WellFormed Context Machine s)
    (run : Execution (Step body .live) s trace u) :
    RuleSelection.WellFormed u ∧ Execution (Step body .fixed) s trace u := by
  induction run with
  | nil => exact ⟨wf, .nil _⟩
  | cons first _ ih =>
    obtain ⟨formed, tail⟩ := ih (preservation wf first)
    exact ⟨formed, .cons (reference_step wf first) tail⟩

theorem infinite_consistency {Context body} (states : Nat → State Context)
    (labels : Nat → Option Observation) (wf : RuleSelection.WellFormed (states 0))
    (run : Run (Step body .live) states labels) :
    (∀ turn, RuleSelection.WellFormed (states turn)) ∧ Run (Step body .fixed) states labels := by
  have formed : ∀ turn, RuleSelection.WellFormed (states turn) := by
    intro turn
    induction turn with
    | zero => exact wf
    | succ turn ih => exact preservation ih (run turn)
  exact ⟨formed, fun turn => reference_step (formed turn) (run turn)⟩

/-- Erase outer-boundary/queue metadata but retain the exact data observation
of every action, including its actual load result. -/
def dataLabel : Option Observation → Option ConcurrentFields.Observation
  | some (.action _ _ _ _ _ event) => event
  | _ => none

/-- Reflexive silent closure for metadata bookkeeping only. An idle is not
claimed to be an actual X86TSO flush. -/
def WithIdle {S E : Type} (step : S → Option E → S → Prop) (s : S) (event : Option E) (u : S) : Prop :=
  (event = none ∧ s = u) ∨ step s event u

theorem data_step {Context schema live body mode s u event}
    (bridge : BodyBridge schema live body) (actual : @Step Context body mode s event u) :
    WithIdle (ConcurrentFields.Step schema live) s.resource (dataLabel event) u.resource := by
  cases actual with
  | selection actual =>
    cases actual with
    | action thread task innerContext entry provider event resource next active selected executed =>
      exact Or.inr (bridge provider entry task.localState s.resource event resource next executed)
    | resolve | invalidate | update | begin | enqueue | resume | cancel | finish | load | retire =>
      exact Or.inl ⟨rfl, rfl⟩
  | flush next actual => exact Or.inr (.environment s.resource none next actual True.intro)

theorem memory_step {Context schema live body mode s u event}
    (bridge : BodyBridge schema live body) (actual : @Step Context body mode s event u) :
    WithIdle X86TSO.Step s.resource.shared (dataLabel event) u.resource.shared := by
  rcases data_step bridge actual with idle | effect
  · exact Or.inl ⟨idle.1, congrArg Machine.shared idle.2⟩
  · exact Or.inr (ConcurrentFields.step_memory effect)

def dataTrace (trace : List Observation) : List ConcurrentFields.Observation :=
  trace.flatMap (fun event => (dataLabel (some event)).toList)

theorem data_trace_append (event : Option Observation) (trace : List Observation) :
    dataTrace (event.toList ++ trace) = (dataLabel event).toList ++ dataTrace trace := by
  cases event with
  | none => rfl
  | some event => cases event <;> simp [dataTrace, dataLabel]

theorem memory_execution {Context schema live body mode s u trace}
    (bridge : BodyBridge schema live body) (run : Execution (@Step Context body mode) s trace u) :
    Execution (WithIdle X86TSO.Step) s.resource.shared (dataTrace trace) u.resource.shared := by
  induction run with
  | nil => exact .nil _
  | cons first _ ih =>
    rw [data_trace_append]
    exact .cons (memory_step bridge first) ih

theorem memory_run {Context schema live body mode} (states : Nat → State Context)
    (labels : Nat → Option Observation) (bridge : BodyBridge schema live body)
    (run : Run (Step body mode) states labels) :
    Run (WithIdle X86TSO.Step) (fun turn => (states turn).resource.shared)
      (fun turn => dataLabel (labels turn)) := fun turn => memory_step bridge (run turn)

theorem typed_step {Context schema live authority body mode s u event}
    (bridge : BodyBridge schema live body) (typed : WellTyped schema live authority s.resource)
    (actual : @Step Context body mode s event u) : WellTyped schema live authority u.resource := by
  rcases data_step bridge actual with idle | effect
  · exact idle.2 ▸ typed
  · exact ConcurrentFields.step_typed typed effect

theorem typed_execution {Context schema live authority body mode s u trace}
    (bridge : BodyBridge schema live body) (typed : WellTyped schema live authority s.resource)
    (run : Execution (@Step Context body mode) s trace u) : WellTyped schema live authority u.resource := by
  induction run with
  | nil => exact typed
  | cons first _ ih => exact ih (typed_step bridge typed first)

theorem typed_run {Context schema live authority body mode} (states : Nat → State Context)
    (labels : Nat → Option Observation) (bridge : BodyBridge schema live body)
    (initial : WellTyped schema live authority (states 0).resource) (run : Run (Step body mode) states labels) :
    ∀ turn, WellTyped schema live authority (states turn).resource := by
  intro turn
  induction turn with
  | zero => exact initial
  | succ turn ih => exact typed_step bridge ih (run turn)

def StableBody (invariant : Heap → Prop) (body : Behavior) : Prop :=
  ∀ provider entry localState before event after next,
    body provider entry localState before event after next → Written (Preserves invariant) event

theorem written_step {Context invariant body mode s u event} (stable : StableBody invariant body)
    (actual : @Step Context body mode s event u) : Written (Preserves invariant) (dataLabel event) := by
  cases actual with
  | selection actual =>
    cases actual with
    | action thread task innerContext entry provider event resource next active selected executed =>
      exact stable provider entry task.localState s.resource event resource next executed
    | resolve | invalidate | update | begin | enqueue | resume | cancel | finish | load | retire => trivial
  | flush => trivial

theorem invariant_step {Context schema live invariant body mode s u event}
    (bridge : BodyBridge schema live body) (stable : StableBody invariant body)
    (valid : Committed invariant s.resource) (actual : @Step Context body mode s event u) :
    Committed invariant u.resource := by
  rcases data_step bridge actual with idle | effect
  · exact idle.2 ▸ valid
  · exact ConcurrentFields.invariant_step valid ⟨effect, written_step stable actual⟩

theorem invariant_execution {Context schema live invariant body mode s u trace}
    (bridge : BodyBridge schema live body) (stable : StableBody invariant body)
    (valid : Committed invariant s.resource) (run : Execution (@Step Context body mode) s trace u) :
    Committed invariant u.resource := by
  induction run with
  | nil => exact valid
  | cons first _ ih => exact ih (invariant_step bridge stable valid first)

theorem invariant_run {Context schema live invariant body mode} (states : Nat → State Context)
    (labels : Nat → Option Observation) (bridge : BodyBridge schema live body)
    (stable : StableBody invariant body) (initial : Committed invariant (states 0).resource)
    (run : Run (Step body mode) states labels) :
    ∀ turn, Committed invariant (states turn).resource := by
  intro turn
  induction turn with
  | zero => exact initial
  | succ turn ih => exact invariant_step bridge stable ih (run turn)

theorem origin_step {Context body mode s u event root origin}
    (actual : @Step Context body mode s event u) (recorded : s.origins root = some origin) :
    u.origins root = some origin := by
  cases actual with
  | selection actual => exact RuleSelection.origin_step actual recorded
  | flush => exact recorded

theorem origin_history {Context body mode s u trace root origin}
    (run : Execution (@Step Context body mode) s trace u) (recorded : s.origins root = some origin) :
    u.origins root = some origin := by
  induction run with
  | nil => exact recorded
  | cons first _ ih => exact ih (origin_step first recorded)

theorem queued_configuration {Context body s u trace root origin slot task}
    (wf : @RuleSelection.WellFormed Context Machine s) (history : Execution (Step body .live) s trace u)
    (recorded : s.origins root = some origin) (pending : u.queued slot = some task)
    (lineage : task.origin = root) :
    task.choice = origin.choice ∧ RuleSelection.Resident u.resident origin.choice := by
  have formed := (consistency wf history).1
  have retained := origin_history history recorded
  have choice := RuleSelection.task_choice_from_record (formed.queued slot task pending)
    (by simpa [lineage] using retained)
  exact ⟨choice, by simpa [choice] using (formed.queued slot task pending).2⟩

theorem active_configuration {Context body s u trace root origin thread task}
    (wf : @RuleSelection.WellFormed Context Machine s) (history : Execution (Step body .live) s trace u)
    (recorded : s.origins root = some origin) (active : u.active thread = some task)
    (lineage : task.origin = root) :
    task.choice = origin.choice ∧ RuleSelection.Resident u.resident origin.choice := by
  have formed := (consistency wf history).1
  have retained := origin_history history recorded
  have choice := RuleSelection.task_choice_from_record (formed.active thread task active)
    (by simpa [lineage] using retained)
  exact ⟨choice, by simpa [choice] using (formed.active thread task active).2⟩

theorem retirement_requires_drain {Context body mode s u event provider}
    (actual : @Step Context body mode s event u) (before : s.resident provider)
    (gone : ¬ u.resident provider) : RuleSelection.Unreferenced s provider := by
  cases actual with
  | selection actual => exact RuleSelection.retirement_requires_drain actual before gone
  | flush => exact False.elim (gone before)

theorem action_configuration {Context body s u v trace root origin thread scope entry provider observation}
    (wf : @RuleSelection.WellFormed Context Machine s) (history : Execution (Step body .live) s trace u)
    (recorded : s.origins root = some origin)
    (actual : Step body .live u (some (.action thread root scope entry provider observation)) v) :
    scope = origin.choice.scope ∧ origin.choice.entries entry = some provider ∧ u.resident provider := by
  have formed := (consistency wf history).1
  have retained := origin_history history recorded
  cases actual with
  | selection actual =>
    cases actual with
    | action thread task innerContext entry provider observation resource next active selected executed =>
      obtain ⟨captured, found, sameScope, bound⟩ := RuleSelection.inner_choice formed active selected
      have same : captured = origin := Option.some.inj (found.symm.trans retained)
      subst captured
      exact ⟨sameScope, bound, (formed.active thread task active).2 entry provider selected⟩

theorem finish_then_flush {Context body mode} (s : State Context) (thread : Nat)
    (task : RuleSelection.Task) (active : s.active thread = some task) (next : Shared)
    (flush : X86TSO.Step s.resource.shared none next) :
    ∃ middle final, Step body mode s (some (.finish thread task.origin)) middle ∧
      Step body mode middle none final ∧ final.active thread = none ∧
      final.origins = s.origins ∧ final.resource.shared = next := by
  let middle : State Context := {s with active := put s.active thread none}
  refine ⟨middle, afterFlush middle next, .selection (.finish s thread task active), .flush middle next flush, ?_, rfl, rfl⟩
  simp [afterFlush, middle, put]

theorem joint_execution {Context schema live authority body s u trace}
    (bridge : BodyBridge schema live body) (wf : @RuleSelection.WellFormed Context Machine s)
    (typed : WellTyped schema live authority s.resource) (run : Execution (Step body .live) s trace u) :
    RuleSelection.WellFormed u ∧ WellTyped schema live authority u.resource ∧
      Execution (Step body .fixed) s trace u ∧
      Execution (WithIdle X86TSO.Step) s.resource.shared (dataTrace trace) u.resource.shared :=
  ⟨(consistency wf run).1, typed_execution bridge typed run,
    (consistency wf run).2, memory_execution bridge run⟩

theorem joint_run {Context schema live authority body} (states : Nat → State Context)
    (labels : Nat → Option Observation) (bridge : BodyBridge schema live body)
    (wf : RuleSelection.WellFormed (states 0))
    (typed : WellTyped schema live authority (states 0).resource) (run : Run (Step body .live) states labels) :
    (∀ turn, RuleSelection.WellFormed (states turn)) ∧
      (∀ turn, WellTyped schema live authority (states turn).resource) ∧
      Run (Step body .fixed) states labels ∧
      Run (WithIdle X86TSO.Step) (fun turn => (states turn).resource.shared)
        (fun turn => dataLabel (labels turn)) :=
  ⟨(infinite_consistency states labels wf run).1, typed_run states labels bridge typed run,
    (infinite_consistency states labels wf run).2, memory_run states labels bridge run⟩

/-- For the concrete provider/entry-bound finite field fragment, the bridge
is proved above, rather than passed as an arbitrary simulation assumption. -/
theorem field_execution {Context schema live authority}
    (components : Provider → Entry → List TypedFields.Instruction) {s u : State Context} {trace}
    (wf : RuleSelection.WellFormed s) (typed : WellTyped schema live authority s.resource)
    (run : Execution (Step (fieldBody schema components) .live) s trace u) :
    RuleSelection.WellFormed u ∧ WellTyped schema live authority u.resource ∧
      Execution (Step (fieldBody schema components) .fixed) s trace u ∧
      Execution (WithIdle X86TSO.Step) s.resource.shared (dataTrace trace) u.resource.shared :=
  joint_execution (field_body_bridge schema live components) wf typed run

/-- A provider/entry/offset-bound field instruction constructs the original
selector action in both modes. LOAD and STORE share this proof; no native
execution, scheduler ownership or source code-position correspondence is assumed. -/
theorem selected_field_action {Context} (schema : TypedFields.Schema)
    (components : Provider → Entry → List TypedFields.Instruction) (s : State Context)
    (thread cpu : Nat) (task : RuleSelection.Task) (innerContext : Context)
    (entry : Entry) (provider : Provider) (instruction : TypedFields.Instruction)
    (rest : List TypedFields.Instruction) (wf : RuleSelection.WellFormed s)
    (active : s.active thread = some task)
    (selected : RuleSelection.resolve .live s task entry = some provider)
    (head : (components provider entry).drop task.localState = instruction :: rest)
    (code : s.resource.code cpu = (components provider entry).drop task.localState) :
    let resource := ConcurrentFields.issue schema s.resource cpu instruction rest
    let event := some (ConcurrentFields.observation s.resource cpu instruction)
    let next : State Context := {s with
      resource := resource
      active := put s.active thread (some {task with localState := task.localState + 1})}
    Step (fieldBody schema components) .live s
        (some (.action thread task.origin task.choice.scope entry provider event)) next ∧
      Step (fieldBody schema components) .fixed s
        (some (.action thread task.origin task.choice.scope entry provider event)) next ∧
      RuleSelection.WellFormed next := by
  let resource := ConcurrentFields.issue schema s.resource cpu instruction rest
  let event := some (ConcurrentFields.observation s.resource cpu instruction)
  have body : fieldBody schema components provider entry task.localState s.resource event resource
      (task.localState + 1) := ⟨cpu, instruction, rest, head, code, rfl, rfl, rfl⟩
  have action := Step.selection (RuleSelection.Step.action s thread task innerContext entry provider
    event resource (task.localState + 1) active selected body)
  exact ⟨action, reference_step wf action, preservation wf action⟩

end Replacement.RuleTSO
