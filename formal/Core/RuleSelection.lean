import Core.Composition

namespace Replacement.RuleSelection

/-- One rule result is a complete configuration. Scope describes the
observation/ownership domain, rather than attaching a version to an owner. -/
structure Choice where
  scope : Scope
  entries : Entry → Option Provider

structure Cache (Context : Type) where
  epoch : Nat
  context : Context
  choice : Choice

structure Origin (Context : Type) extends Cache Context where
  point : Nat
  boundary : Boundary

/-- The choice is the ordinary cached dispatch table. Origin is ghost lineage,
not a lookup that the live call path performs. -/
structure Task where
  origin : Nat
  choice : Choice
  localState : Nat

structure State (Context Resource : Type) where
  epoch : Nat
  rule : Context → Choice
  caches : Nat → Option (Cache Context)
  origins : Nat → Option (Origin Context)
  active : ThreadId → Option Task
  queued : Nat → Option Task
  resource : Resource
  resident : Provider → Prop

abbrev Behavior (Resource Observation : Type) :=
  Provider → Entry → Nat → Resource → Observation → Resource → Nat → Prop

def Coherent {Context} (origins : Nat → Option (Origin Context)) (task : Task) : Prop :=
  ∃ origin, origins task.origin = some origin ∧ task.choice = origin.choice

def Resident (resident : Provider → Prop) (choice : Choice) : Prop :=
  ∀ entry provider, choice.entries entry = some provider → resident provider

def CacheValid {Context Resource} (s : State Context Resource) (cache : Cache Context) : Prop :=
  cache.epoch ≤ s.epoch ∧ (cache.epoch = s.epoch → cache.choice = s.rule cache.context) ∧ Resident s.resident cache.choice

def TaskValid {Context Resource} (s : State Context Resource) (task : Task) : Prop :=
  Coherent s.origins task ∧ Resident s.resident task.choice

structure WellFormed {Context Resource} (s : State Context Resource) : Prop where
  caches : ∀ point cache, s.caches point = some cache → CacheValid s cache
  active : ∀ thread task, s.active thread = some task → TaskValid s task
  queued : ∀ slot task, s.queued slot = some task → TaskValid s task

/-- A cold cache invalidation cannot change a slot used by an active operation.
Queued work owns its own retained choice and does not reread this cache. -/
def Quiet {Context Resource} (s : State Context Resource) (point : Nat) : Prop :=
  ∀ thread task origin, s.active thread = some task → s.origins task.origin = some origin → origin.point ≠ point

inductive Event (Observation : Type) where
  | begin (thread root point : Nat) (scope : Scope) (epoch : Nat) (kind : Boundary)
  | action (thread root : Nat) (scope : Scope) (entry : Entry) (provider : Provider) (observation : Observation)
  | queued (root slot : Nat)
  | resumed (root slot thread : Nat)
  | cancelled (root slot : Nat)
  | finish (thread root : Nat)

def resolve {Context Resource} (mode : Mode) (s : State Context Resource) (task : Task) : Entry → Option Provider :=
  match mode with
  | .live => task.choice.entries
  | .fixed => fun entry => (s.origins task.origin).bind (fun origin => origin.choice.entries entry)

def Unreferenced {Context Resource} (s : State Context Resource) (provider : Provider) : Prop :=
  (∀ point cache, s.caches point = some cache → ∀ entry, cache.choice.entries entry ≠ some provider) ∧
  (∀ thread task, s.active thread = some task → ∀ entry, task.choice.entries entry ≠ some provider) ∧
  (∀ slot task, s.queued slot = some task → ∀ entry, task.choice.entries entry ≠ some provider)

/-- Legal transitions describe existing outer-boundary and lifetime contracts.
No epoch/rule/context test is added to action, enqueue or resume. -/
inductive Step {Context Resource Observation} (body : Behavior Resource Observation) (mode : Mode) :
    State Context Resource → Option (Event Observation) → State Context Resource → Prop where
  | resolve (s : State Context Resource) (point : Nat) (context : Context)
      (empty : s.caches point = none) (quiet : Quiet s point)
      (loaded : Resident s.resident (s.rule context)) :
      Step body mode s none {s with caches := put s.caches point (some ⟨s.epoch, context, s.rule context⟩)}
  | invalidate (s : State Context Resource) (point : Nat) (cache : Cache Context)
      (found : s.caches point = some cache) (stale : cache.epoch ≠ s.epoch) (quiet : Quiet s point) :
      Step body mode s none {s with caches := put s.caches point none}
  | update (s : State Context Resource) (rule : Context → Choice) :
      Step body mode s none {s with epoch := s.epoch + 1, rule := rule}
  | begin (s : State Context Resource) (thread root point : Nat) (cache : Cache Context) (kind : Boundary)
      (found : s.caches point = some cache) (current : cache.epoch = s.epoch)
      (idle : s.active thread = none) (fresh : s.origins root = none) :
      Step body mode s (some (.begin thread root point cache.choice.scope cache.epoch kind))
        {s with origins := put s.origins root (some ⟨cache, point, kind⟩)
                active := put s.active thread (some ⟨root, cache.choice, 0⟩)}
  | action (s : State Context Resource) (thread : Nat) (task : Task) (innerContext : Context)
      (entry : Entry) (provider : Provider) (observation : Observation) (resource : Resource) (next : Nat)
      (active : s.active thread = some task) (selected : resolve mode s task entry = some provider)
      (actual : body provider entry task.localState s.resource observation resource next) :
      Step body mode s (some (.action thread task.origin task.choice.scope entry provider observation))
        {s with resource := resource, active := put s.active thread (some {task with localState := next})}
  | enqueue (s : State Context Resource) (thread slot : Nat) (task : Task) (input : Nat)
      (active : s.active thread = some task) (empty : s.queued slot = none) :
      Step body mode s (some (.queued task.origin slot))
        {s with queued := put s.queued slot (some {task with localState := input})}
  | resume (s : State Context Resource) (slot thread : Nat) (task : Task)
      (found : s.queued slot = some task) (idle : s.active thread = none) :
      Step body mode s (some (.resumed task.origin slot thread))
        {s with queued := put s.queued slot none, active := put s.active thread (some task)}
  | cancel (s : State Context Resource) (slot : Nat) (task : Task)
      (found : s.queued slot = some task) :
      Step body mode s (some (.cancelled task.origin slot))
        {s with queued := put s.queued slot none}
  | finish (s : State Context Resource) (thread : Nat) (task : Task) (active : s.active thread = some task) :
      Step body mode s (some (.finish thread task.origin)) {s with active := put s.active thread none}
  | load (s : State Context Resource) (provider : Provider) :
      Step body mode s none {s with resident := fun p => s.resident p ∨ p = provider}
  | retire (s : State Context Resource) (provider : Provider) (safe : Unreferenced s provider) :
      Step body mode s none {s with resident := fun p => s.resident p ∧ p ≠ provider}

theorem coherent_insert {Context} (origins : Nat → Option (Origin Context)) (task : Task)
    (coherent : Coherent origins task) (root : Nat) (origin : Origin Context) (fresh : origins root = none) :
    Coherent (put origins root (some origin)) task := by
  obtain ⟨old, found, same⟩ := coherent
  have different : task.origin ≠ root := by intro equal; rw [equal, fresh] at found; cases found
  exact ⟨old, by simpa [put, different] using found, same⟩

theorem preservation {Context Resource Observation} {body : Behavior Resource Observation} {mode s u event}
    (wf : @WellFormed Context Resource s) (step : Step body mode s event u) : WellFormed u := by
  cases step with
  | resolve point context empty quiet loaded =>
    refine ⟨?_, wf.active, wf.queued⟩
    intro other cache found
    by_cases same : other = point
    · subst other
      cases Option.some.inj (by simpa [put] using found)
      exact ⟨Nat.le_refl _, fun _ => rfl, loaded⟩
    · exact wf.caches other cache (by simpa [put, same] using found)
  | invalidate point cache found stale quiet =>
    refine ⟨?_, wf.active, wf.queued⟩
    intro other cached present
    by_cases same : other = point
    · subst other; simp [put] at present
    · exact wf.caches other cached (by simpa [put, same] using present)
  | update rule =>
    refine ⟨?_, wf.active, wf.queued⟩
    intro point cache found
    obtain ⟨before, _, loaded⟩ := wf.caches point cache found
    change cache.epoch ≤ s.epoch + 1 ∧ (cache.epoch = s.epoch + 1 → cache.choice = rule cache.context) ∧ _
    exact ⟨by omega, fun equal => by omega, loaded⟩
  | begin thread root point cache kind found current idle fresh =>
    have loaded := (wf.caches point cache found).2.2
    refine ⟨wf.caches, ?_, ?_⟩
    · intro other task active
      by_cases same : other = thread
      · subst other
        cases Option.some.inj (by simpa [put] using active)
        exact ⟨⟨⟨cache, point, kind⟩, by simp [put], rfl⟩, loaded⟩
      · have prior := wf.active other task (by simpa [put, same] using active)
        exact ⟨coherent_insert _ task prior.1 root _ fresh, prior.2⟩
    · intro slot task present
      have prior := wf.queued slot task present
      exact ⟨coherent_insert _ task prior.1 root _ fresh, prior.2⟩
  | action thread task innerContext entry provider observation resource next active selected actual =>
    refine ⟨wf.caches, ?_, wf.queued⟩
    intro other running present
    by_cases same : other = thread
    · subst other
      cases Option.some.inj (by simpa [put] using present)
      exact wf.active thread task active
    · exact wf.active other running (by simpa [put, same] using present)
  | enqueue thread slot task input active empty =>
    refine ⟨wf.caches, wf.active, ?_⟩
    intro other queued present
    by_cases same : other = slot
    · subst other
      cases Option.some.inj (by simpa [put] using present)
      exact wf.active thread task active
    · exact wf.queued other queued (by simpa [put, same] using present)
  | resume slot thread task found idle =>
    refine ⟨wf.caches, ?_, ?_⟩
    · intro other running present
      by_cases same : other = thread
      · subst other
        cases Option.some.inj (by simpa [put] using present)
        exact wf.queued slot task found
      · exact wf.active other running (by simpa [put, same] using present)
    · intro other queued present
      by_cases same : other = slot
      · subst other; simp [put] at present
      · exact wf.queued other queued (by simpa [put, same] using present)
  | cancel slot task found =>
    refine ⟨wf.caches, wf.active, ?_⟩
    intro other queued present
    by_cases same : other = slot
    · subst other; simp [put] at present
    · exact wf.queued other queued (by simpa [put, same] using present)
  | finish thread task active =>
    refine ⟨wf.caches, ?_, wf.queued⟩
    intro other running present
    by_cases same : other = thread
    · subst other; simp [put] at present
    · exact wf.active other running (by simpa [put, same] using present)
  | load provider =>
    refine ⟨?_, ?_, ?_⟩
    · intro point cache found
      have prior := wf.caches point cache found
      exact ⟨prior.1, prior.2.1, fun e p chosen => Or.inl (prior.2.2 e p chosen)⟩
    · intro thread task found
      have prior := wf.active thread task found
      exact ⟨prior.1, fun e p chosen => Or.inl (prior.2 e p chosen)⟩
    · intro slot task found
      have prior := wf.queued slot task found
      exact ⟨prior.1, fun e p chosen => Or.inl (prior.2 e p chosen)⟩
  | retire provider safe =>
    refine ⟨?_, ?_, ?_⟩
    · intro point cache found
      have prior := wf.caches point cache found
      refine ⟨prior.1, prior.2.1, fun e p chosen => ⟨prior.2.2 e p chosen, ?_⟩⟩
      intro same; subst p; exact safe.1 point cache found e chosen
    · intro thread task found
      have prior := wf.active thread task found
      refine ⟨prior.1, fun e p chosen => ⟨prior.2 e p chosen, ?_⟩⟩
      intro same; subst p; exact safe.2.1 thread task found e chosen
    · intro slot task found
      have prior := wf.queued slot task found
      refine ⟨prior.1, fun e p chosen => ⟨prior.2 e p chosen, ?_⟩⟩
      intro same; subst p; exact safe.2.2 slot task found e chosen

theorem captured_choice {Context Resource} {s : State Context Resource} {task : Task}
    (coherent : Coherent s.origins task) (entry : Entry) : resolve .live s task entry = resolve .fixed s task entry := by
  obtain ⟨origin, found, same⟩ := coherent
  simp [resolve, found, same]

theorem reference_step {Context Resource Observation} {body : Behavior Resource Observation} {s u event}
    (wf : @WellFormed Context Resource s) (step : Step body .live s event u) : Step body .fixed s event u := by
  cases step with
  | resolve point context empty quiet loaded => exact .resolve s point context empty quiet loaded
  | invalidate point cache found stale quiet => exact .invalidate s point cache found stale quiet
  | update rule => exact .update s rule
  | begin thread root point cache kind found current idle fresh => exact .begin s thread root point cache kind found current idle fresh
  | action thread task innerContext entry provider observation resource next active selected actual =>
    exact .action s thread task innerContext entry provider observation resource next active
      ((captured_choice (wf.active thread task active).1 entry).symm.trans selected) actual
  | enqueue thread slot task input active empty => exact .enqueue s thread slot task input active empty
  | resume slot thread task found idle => exact .resume s slot thread task found idle
  | cancel slot task found => exact .cancel s slot task found
  | finish thread task active => exact .finish s thread task active
  | load provider => exact .load s provider
  | retire provider safe => exact .retire s provider safe

/-- Guarantee 1: identical outer-boundary, action and queued-work traces under
one captured outer decision, despite arbitrary rule updates and interleaving. -/
theorem consistency {Context Resource Observation} {body : Behavior Resource Observation} {s u trace}
    (wf : @WellFormed Context Resource s) (run : Execution (Step body .live) s trace u) :
    WellFormed u ∧ Execution (Step body .fixed) s trace u := by
  induction run with
  | nil => exact ⟨wf, .nil _⟩
  | cons first rest ih =>
    obtain ⟨formed, tail⟩ := ih (preservation wf first)
    exact ⟨formed, .cons (reference_step wf first) tail⟩

theorem infinite_consistency {Context Resource Observation} {body : Behavior Resource Observation}
    (states : Nat → State Context Resource) (labels : Nat → Option (Event Observation))
    (wf : WellFormed (states 0)) (run : Run (Step body .live) states labels) :
    (∀ n, WellFormed (states n)) ∧ Run (Step body .fixed) states labels := by
  have formed : ∀ n, WellFormed (states n) := by
    intro n
    induction n with
    | zero => exact wf
    | succ n ih => exact preservation ih (run n)
  exact ⟨formed, fun n => reference_step (formed n) (run n)⟩

/-- A reused cache is the current rule result at its stable context. The
current-epoch fact is an outer-boundary condition, not an ordinary-call test. -/
theorem outer_selection {Context Resource} {s : State Context Resource} (wf : WellFormed s)
    {point cache} (found : s.caches point = some cache) (current : cache.epoch = s.epoch) :
    cache.choice = s.rule cache.context := (wf.caches point cache found).2.1 current

theorem queued_resident {Context Resource} {s : State Context Resource} (wf : WellFormed s)
    {slot task entry provider} (pending : s.queued slot = some task) (selected : task.choice.entries entry = some provider) :
    s.resident provider := (wf.queued slot task pending).2 entry provider selected

/-- A root record cannot be rewritten by later epochs, inner calls or nested
queued work. The record is ghost history and does not retain native code. -/
theorem origin_step {Context Resource Observation} {body : Behavior Resource Observation} {mode s u event}
    (step : @Step Context Resource Observation body mode s event u) {root origin}
    (recorded : s.origins root = some origin) : u.origins root = some origin := by
  cases step with
  | begin thread freshRoot point cache kind found current idle fresh =>
    have different : root ≠ freshRoot := by intro same; rw [same, fresh] at recorded; cases recorded
    simpa [put, different] using recorded
  | resolve | invalidate | update | action | enqueue | resume | cancel | finish | load | retire => exact recorded

theorem origin_history {Context Resource Observation} {body : Behavior Resource Observation} {mode s u trace}
    (run : Execution (@Step Context Resource Observation body mode) s trace u) {root origin}
    (recorded : s.origins root = some origin) : u.origins root = some origin := by
  induction run with
  | nil => exact recorded
  | cons first rest ih => exact ih (origin_step first recorded)

/-- Any inner call, even from a different context, uses the root's complete
configuration. No property of the inner context is required. -/
theorem inner_choice {Context Resource} {s : State Context Resource} (wf : WellFormed s)
    {thread task entry provider} (active : s.active thread = some task)
    (selected : resolve .live s task entry = some provider) :
    ∃ origin, s.origins task.origin = some origin ∧ task.choice.scope = origin.choice.scope ∧
      origin.choice.entries entry = some provider := by
  obtain ⟨origin, found, same⟩ := (wf.active thread task active).1
  exact ⟨origin, found, congrArg Choice.scope same, by simpa [resolve, same] using selected⟩

theorem queued_blocks_retirement {Context Resource} {s : State Context Resource}
    {slot task entry provider} (pending : s.queued slot = some task)
    (selected : task.choice.entries entry = some provider) : ¬ Unreferenced s provider := by
  intro safe
  exact safe.2.2 slot task pending entry selected

/-- Raw memory is the original command interpreter; neither rules nor scopes
participate in the loads/stores. -/
def memoryBody (body : Body) : Behavior Heap (Command × Nat) :=
  fun p e localState heap observation nextHeap next =>
    body p e localState observation.1 observation.2 next ∧
    nextHeap = (execute observation.1 heap).1 ∧ observation.2 = (execute observation.1 heap).2

/-- Existing static separation facts apply to domains selected by a rule,
without binding a provider permanently to that domain. -/
theorem selected_memory_projection {body : Body} (cert : ScopeCertificate body)
    (choice : Choice) (provider : Provider) (entry localState : Nat) (heap nextHeap : Heap)
    (observation : Command × Nat) (next : Nat)
    (admitted : cert.admitted choice.scope provider)
    (actual : memoryBody body provider entry localState heap observation nextHeap next) :
    heapView cert.regions choice.scope nextHeap =
      (execute observation.1 (heapView cert.regions choice.scope heap)).1 ∧
    observation.2 = (execute observation.1 (heapView cert.regions choice.scope heap)).2 := by
  obtain ⟨frame, result⟩ := execute_projection cert.regions choice.scope heap observation.1
    (cert.footprint choice.scope provider entry localState observation.1 observation.2 next admitted actual.1)
  exact ⟨actual.2.1 ▸ frame, actual.2.2.trans result⟩

/-- Trace equivalence retains every action, result, version, boundary and
queue event; different logical operations remain truly interleaved. -/
def VersionConsistent {Context Resource Observation} (body : Behavior Resource Observation)
    (initial : State Context Resource) (trace : List (Event Observation)) : Prop :=
  ∃ final reference, Execution (Step body .fixed) initial reference final ∧ trace = reference

theorem guarantee_one {Context Resource Observation} {body : Behavior Resource Observation} {s u trace}
    (wf : @WellFormed Context Resource s) (run : Execution (Step body .live) s trace u) :
    VersionConsistent body s trace := ⟨u, trace, (consistency wf run).2, rfl⟩

theorem memory_invariant_step {Context} {body : Body} {env : Envelope} {s u : State Context Heap} {event}
    (covered : Covered body env) (supported : ∀ p, s.resident p → env.members p)
    (wf : WellFormed s) (valid : env.invariant s.resource)
    (step : Step (memoryBody body) .live s event u) : env.invariant u.resource := by
  cases step with
  | action thread task innerContext entry provider observation resource next active selected actual =>
    have resident := (wf.active thread task active).2 entry provider selected
    rw [actual.2.1]
    exact covered provider (supported provider resident) entry task.localState observation.1 observation.2 next
      s.resource actual.1 valid
  | resolve | invalidate | update | begin | enqueue | resume | cancel | finish | load | retire => exact valid

/-- Original local/mixed-trust certificates remain data obligations under
arbitrary operation-context rules. This is mathematical admission evidence. -/
def CheckedStep {Context} (body : Body) (env : Envelope)
    (s : State Context Heap) (event : Option (Event (Command × Nat))) (u : State Context Heap) : Prop :=
  Step (memoryBody body) .live s event u ∧
  (∀ p, s.resident p → env.members p) ∧ (∀ p, u.resident p → env.members p)

theorem mixed_composition {Context} {body : Body} {env : Envelope} {s u : State Context Heap} {trace}
    (evidence : MixedEvidence body env) (wf : WellFormed s) (valid : env.invariant s.resource)
    (run : Execution (CheckedStep body env) s trace u) :
    WellFormed u ∧ env.invariant u.resource ∧ Execution (Step (memoryBody body) .fixed) s trace u := by
  have final : env.invariant u.resource := by
    induction run with
    | nil => exact valid
    | cons first rest ih =>
      exact ih (preservation wf first.1)
        (memory_invariant_step (mixed_covered evidence) first.2.1 wf valid first.1)
  have admitted := execution_weaken (fun _ _ _ h => h.1) run
  exact ⟨(consistency wf admitted).1, final, (consistency wf admitted).2⟩


/-! Queued/in-flight configuration lineage and retirement obligations.
These results inspect the existing Step relation; no scheduler or admission
test is added, and no finite-time drain premise is silently introduced. -/

theorem task_choice_from_record {Context Resource} {s : State Context Resource}
    {task : Task} {origin : Origin Context} (valid : TaskValid s task)
    (recorded : s.origins task.origin = some origin) : task.choice = origin.choice := by
  obtain ⟨captured, found, choice⟩ := valid.1
  have same : captured = origin := Option.some.inj (found.symm.trans recorded)
  simpa [same] using choice

theorem queued_history_configuration {Context Resource Observation}
    {body : Behavior Resource Observation} {s u : State Context Resource} {trace}
    (wf : WellFormed s) (history : Execution (Step body .live) s trace u)
    {root : Nat} {origin : Origin Context} (recorded : s.origins root = some origin)
    {slot : Nat} {task : Task} (pending : u.queued slot = some task) (lineage : task.origin = root) :
    task.choice = origin.choice ∧ Resident u.resident origin.choice := by
  have formed := (consistency wf history).1
  have retained := origin_history history recorded
  have choice := task_choice_from_record (formed.queued slot task pending)
    (by simpa [lineage] using retained)
  exact ⟨choice, by simpa [choice] using (formed.queued slot task pending).2⟩

theorem active_history_configuration {Context Resource Observation}
    {body : Behavior Resource Observation} {s u : State Context Resource} {trace}
    (wf : WellFormed s) (history : Execution (Step body .live) s trace u)
    {root : Nat} {origin : Origin Context} (recorded : s.origins root = some origin)
    {thread : Nat} {task : Task} (active : u.active thread = some task) (lineage : task.origin = root) :
    task.choice = origin.choice ∧ Resident u.resident origin.choice := by
  have formed := (consistency wf history).1
  have retained := origin_history history recorded
  have choice := task_choice_from_record (formed.active thread task active)
    (by simpa [lineage] using retained)
  exact ⟨choice, by simpa [choice] using (formed.active thread task active).2⟩

theorem enqueue_preserves_lineage {Context Resource Observation}
    {body : Behavior Resource Observation} {mode} {s u : State Context Resource} {root slot}
    (actual : Step body mode s (some (.queued root slot)) u) :
    ∃ thread parent input, s.active thread = some parent ∧ parent.origin = root ∧
      u.queued slot = some { parent with localState := input } := by
  cases actual with
  | enqueue thread slot task input active empty =>
    exact ⟨thread, task, input, active, rfl, by simp [put]⟩

theorem resume_preserves_lineage {Context Resource Observation}
    {body : Behavior Resource Observation} {mode} {s u : State Context Resource} {root slot thread}
    (actual : Step body mode s (some (.resumed root slot thread)) u) :
    ∃ task, s.queued slot = some task ∧ task.origin = root ∧
      u.active thread = some task ∧ u.queued slot = none := by
  cases actual with
  | resume slot thread task found idle =>
    exact ⟨task, found, rfl, by simp [put], by simp [put]⟩

theorem action_history_configuration {Context Resource Observation}
    {body : Behavior Resource Observation} {s u v : State Context Resource} {trace}
    (wf : WellFormed s) (history : Execution (Step body .live) s trace u)
    {root : Nat} {origin : Origin Context} (recorded : s.origins root = some origin)
    {thread scope entry provider observation}
    (actual : Step body .live u (some (.action thread root scope entry provider observation)) v) :
    scope = origin.choice.scope ∧ origin.choice.entries entry = some provider ∧ u.resident provider := by
  have formed := (consistency wf history).1
  have retained := origin_history history recorded
  cases actual with
  | action thread task innerContext entry provider observation resource next active selected executed =>
    obtain ⟨captured, found, scope, bound⟩ := inner_choice formed active selected
    have same : captured = origin := Option.some.inj (found.symm.trans retained)
    subst captured
    exact ⟨scope, bound, (formed.active thread task active).2 entry provider selected⟩

theorem active_blocks_retirement {Context Resource} {s : State Context Resource}
    {thread task entry provider} (active : s.active thread = some task)
    (selected : task.choice.entries entry = some provider) : ¬ Unreferenced s provider := by
  intro drained
  exact drained.2.1 thread task active entry selected

/-- A disappearing resident provider can only come from the retire constructor.
The full cache/active/queue drain is extracted from that actual transition. -/
theorem retirement_requires_drain {Context Resource Observation}
    {body : Behavior Resource Observation} {mode} {s u : State Context Resource} {event provider}
    (actual : Step body mode s event u) (before : s.resident provider) (after : ¬ u.resident provider) :
    Unreferenced s provider := by
  cases actual with
  | retire retired safe =>
    by_cases same : provider = retired
    · subst retired
      exact safe
    · exact False.elim (after ⟨before, same⟩)
  | load loaded => exact False.elim (after (Or.inl before))
  | resolve | invalidate | update | begin | action | enqueue | resume | cancel | finish =>
    exact False.elim (after before)

theorem retired_state_has_no_references {Context Resource Observation}
    {body : Behavior Resource Observation} {mode} {s u : State Context Resource} {event provider}
    (wf : WellFormed s) (actual : Step body mode s event u) (gone : ¬ u.resident provider) :
    Unreferenced u provider := by
  have formed := preservation wf actual
  refine ⟨?_, ?_, ?_⟩
  · intro point cache found entry selected
    exact gone ((formed.caches point cache found).2.2 entry provider selected)
  · intro thread task found entry selected
    exact gone ((formed.active thread task found).2 entry provider selected)
  · intro slot task found entry selected
    exact gone ((formed.queued slot task found).2 entry provider selected)

theorem finish_keeps_queued_lease {Context Resource Observation}
    {body : Behavior Resource Observation} {mode} {s u : State Context Resource} {thread root}
    (wf : WellFormed s) (actual : Step body mode s (some (.finish thread root)) u)
    {slot child entry provider} (pending : s.queued slot = some child)
    (selected : child.choice.entries entry = some provider) :
    u.queued slot = some child ∧ u.resident provider := by
  cases actual with
  | finish thread task active =>
    exact ⟨pending, queued_resident wf pending selected⟩


/-- Successful cancellation removes only the pending token. It cannot discharge
an already running callback's independent lease. -/
theorem cancel_preserves_other_work {Context Resource Observation}
    {body : Behavior Resource Observation} {mode} {s u : State Context Resource} {root slot}
    (actual : Step body mode s (some (.cancelled root slot)) u) :
    u.active = s.active ∧ u.queued slot = none ∧
      ∀ other, other ≠ slot → u.queued other = s.queued other := by
  cases actual with
  | cancel slot task found =>
    exact ⟨rfl, by simp [put], fun other different => by simp [put, different]⟩

theorem cancellation_keeps_active_lease {Context Resource Observation}
    {body : Behavior Resource Observation} {mode} {s u : State Context Resource} {root slot}
    (wf : WellFormed s) (actual : Step body mode s (some (.cancelled root slot)) u)
    {thread task entry provider} (active : s.active thread = some task)
    (selected : task.choice.entries entry = some provider) :
    u.active thread = some task ∧ u.resident provider := by
  cases actual with
  | cancel slot queued found =>
    exact ⟨active, (wf.active thread task active).2 entry provider selected⟩

end Replacement.RuleSelection
