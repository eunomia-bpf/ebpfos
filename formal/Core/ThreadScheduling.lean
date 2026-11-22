import Core.InterleavedCalls

namespace Replacement.ThreadScheduling

structure Context where
  registers : Nat → Nat
  types : TypedFields.RegisterTypes
  control : InterleavedCalls.Control

structure State where
  shared : ConcurrentFields.Shared
  threads : Nat → Context
  running : Nat → Nat

def ContextTyped (schema : TypedFields.Schema) (live : Nat → Nat → Prop)
    (authority : TypedFields.Authority) (components : InterleavedCalls.Components) (context : Context) : Prop :=
  TypedFields.RegistersTyped context.types live context.registers ∧
  InterleavedCalls.CodeTyped schema authority components context.types context.control.output context.control.code ∧
  InterleavedCalls.StackTyped schema live authority components context.control.output context.control.frames

structure WellFormed (schema : TypedFields.Schema) (live : Nat → Nat → Prop)
    (authority : Nat → TypedFields.Authority) (components : InterleavedCalls.Components) (s : State) : Prop where
  shared : ConcurrentFields.SharedTyped schema live s.shared
  threads : ∀ thread, ContextTyped schema live (authority thread) components (s.threads thread)
  unique : ∀ one two, s.running one = s.running two → one = two

/-- The saved context has one logical owner. Only its current CPU projects it
into the existing field/call machine; physical CPU buffers are not renamed. -/
def view (s : State) : InterleavedCalls.State :=
  ⟨⟨s.shared, (fun cpu => (s.threads (s.running cpu)).registers),
    (fun cpu => (s.threads (s.running cpu)).types),
    (fun cpu => InterleavedCalls.fields (s.threads (s.running cpu)).control.code)⟩,
    fun cpu => (s.threads (s.running cpu)).control⟩

def take (s : InterleavedCalls.State) (cpu : Nat) : Context :=
  ⟨s.data.registers cpu, s.data.types cpu, s.control cpu⟩

def commit (s : State) (cpu : Nat) (next : InterleavedCalls.State) : State :=
  ⟨next.data.shared, put s.threads (s.running cpu) (take next cpu), s.running⟩

def eventCPU : ConcurrentFields.Observation → Nat
  | .load cpu _ _ => cpu | .store cpu _ _ => cpu | .fence cpu => cpu | .exchange cpu _ _ _ => cpu

def actor : InterleavedCalls.Observation → Nat
  | .data event => eventCPU event | .call cpu _ => cpu | .exit cpu _ => cpu

theorem take_view (s : State) (cpu : Nat) : take (view s) cpu = s.threads (s.running cpu) := rfl

theorem commit_native (s : State) (cpu : Nat) (next : InterleavedCalls.State) :
    InterleavedCalls.native (view (commit s cpu next)) cpu = InterleavedCalls.native next cpu := by
  simp [InterleavedCalls.native, view, commit, take, put]

theorem view_typed {schema live authority components} (s : State)
    (wf : WellFormed schema live authority components s) :
    InterleavedCalls.WellFormed schema live (fun cpu => authority (s.running cpu)) components (view s) := by
  refine ⟨⟨wf.shared, ?_, ?_⟩, ?_, ?_, ?_⟩
  · intro cpu; exact (wf.threads (s.running cpu)).1
  · intro cpu; exact InterleavedCalls.prefix_certificate (wf.threads (s.running cpu)).2.1
  · intro cpu; exact (wf.threads (s.running cpu)).2.1
  · intro cpu; rfl
  · intro cpu; exact (wf.threads (s.running cpu)).2.2

theorem view_certified {schema authority components} (s : State)
    (certified : InterleavedCalls.Certified schema authority components) :
    InterleavedCalls.Certified schema (fun cpu => authority (s.running cpu)) components :=
  fun cpu target function found => certified (s.running cpu) target function found

/-- Locality is derived from the actual existing transition, not supplied as
an arbitrary scheduler simulation premise. -/
theorem program_locality {schema live components s u label cpu}
    (actual : InterleavedCalls.Step schema live components s label u)
    (acts : label.map actor = some cpu) (other : Nat) (different : other ≠ cpu) :
    take u other = take s other := by
  cases actual with
  | field selected instruction rest head =>
    have same : selected = cpu := by
      cases instruction <;> simpa [actor, eventCPU, ConcurrentFields.observation] using acts
    subst selected
    cases instruction <;> simp [take, InterleavedCalls.fieldStep, ConcurrentFields.issue, put, different]
  | call selected target function rest framePointer freshStack head found allocated =>
    have same : selected = cpu := by simpa [actor] using acts
    subst selected
    simp [take, InterleavedCalls.enter, InterleavedCalls.install, put, different]
  | exit selected frame rest unreachable head saved =>
    have same : selected = cpu := by simpa [actor] using acts
    subst selected
    simp [take, InterleavedCalls.leave, InterleavedCalls.install, put, different]
  | environment => rfl

theorem context_commit (s : State) (cpu : Nat) (next : InterleavedCalls.State)
    (unique : ∀ one two, s.running one = s.running two → one = two)
    (locality : ∀ other, other ≠ cpu → take next other = take (view s) other) (other : Nat) :
    (commit s cpu next).threads (s.running other) = take next other := by
  by_cases same : other = cpu
  · simp [commit, put, same]
  · have different : s.running other ≠ s.running cpu := fun equal => same (unique other cpu equal)
    simpa only [commit, put, if_neg different, take_view] using (locality other same).symm

theorem commit_simulation {schema live authority components} (s : State) (next : InterleavedCalls.State)
    (label : InterleavedCalls.Observation) (wf : WellFormed schema live authority components s)
    (nextTyped : InterleavedCalls.WellFormed schema live (fun cpu => authority (s.running cpu)) components next)
    (actual : InterleavedCalls.Step schema live components (view s) (some label) next) :
    view (commit s (actor label) next) = next := by
  have contexts := context_commit s (actor label) next wf.unique
    (program_locality actual rfl)
  have controls : (view (commit s (actor label) next)).control = next.control := by
    funext cpu
    exact congrArg Context.control (contexts cpu)
  have registers : (view (commit s (actor label) next)).data.registers = next.data.registers := by
    funext cpu
    exact congrArg Context.registers (contexts cpu)
  have types : (view (commit s (actor label) next)).data.types = next.data.types := by
    funext cpu
    exact congrArg Context.types (contexts cpu)
  have code : (view (commit s (actor label) next)).data.code = next.data.code := by
    funext cpu
    change InterleavedCalls.fields ((commit s (actor label) next).threads (s.running cpu)).control.code = next.data.code cpu
    rw [contexts cpu]
    exact (nextTyped.bound cpu).symm
  change InterleavedCalls.State.mk (view (commit s (actor label) next)).data
    (view (commit s (actor label) next)).control = InterleavedCalls.State.mk next.data next.control
  rw [controls]
  congr 1
  change ConcurrentFields.Machine.mk next.data.shared
    (view (commit s (actor label) next)).data.registers
    (view (commit s (actor label) next)).data.types
    (view (commit s (actor label) next)).data.code =
    ConcurrentFields.Machine.mk next.data.shared next.data.registers next.data.types next.data.code
  rw [registers, types, code]

theorem commit_memory (s : State) (cpu : Nat) (shared : ConcurrentFields.Shared) :
    commit s cpu {(view s) with data := {(view s).data with shared := shared}} = {s with shared := shared} := by
  change State.mk shared (put s.threads (s.running cpu) (take (view s) cpu)) s.running = _
  rw [take_view]
  apply congrArg (fun threads => State.mk shared threads s.running)
  funext thread
  by_cases same : thread = s.running cpu <;> simp [put, same]

theorem commit_typed {schema live authority components} (s : State) (cpu : Nat) (next : InterleavedCalls.State)
    (wf : WellFormed schema live authority components s)
    (nextTyped : InterleavedCalls.WellFormed schema live (fun other => authority (s.running other)) components next) :
    WellFormed schema live authority components (commit s cpu next) := by
  refine ⟨nextTyped.data.1, ?_, wf.unique⟩
  intro thread
  by_cases same : thread = s.running cpu
  · subst thread
    simpa only [ContextTyped, commit, put, if_pos rfl, take] using
      And.intro (nextTyped.data.2.1 cpu) (And.intro (nextTyped.code cpu) (nextTyped.frames cpu))
  · simpa [commit, put, same] using wf.threads thread

def switch (s : State) (cpu thread : Nat) : State := {s with running := put s.running cpu thread}

def swap (one two cpu : Nat) : Nat := if cpu = one then two else if cpu = two then one else cpu

theorem swap_twice (one two cpu : Nat) : swap one two (swap one two cpu) = cpu := by
  by_cases same : one = two
  · subst two
    by_cases equal : cpu = one <;> simp [swap, equal]
  · by_cases first : cpu = one
    · simp [swap, first, same, Ne.symm same]
    · by_cases second : cpu = two <;> simp [swap, first, second, same, Ne.symm same]

def migrate (s : State) (one two : Nat) : State := {s with running := fun cpu => s.running (swap one two cpu)}

theorem switch_typed {schema live authority components} (s : State) (cpu thread : Nat)
    (wf : WellFormed schema live authority components s)
    (available : ∀ other, other ≠ cpu → s.running other ≠ thread) :
    WellFormed schema live authority components (switch s cpu thread) := by
  refine ⟨wf.shared, wf.threads, ?_⟩
  intro one two equal
  by_cases first : one = cpu
  · subst one
    by_cases second : two = cpu
    · exact second.symm
    · have bad : thread = s.running two := by simpa [switch, put, second] using equal
      exact False.elim (available two second bad.symm)
  · by_cases second : two = cpu
    · subst two
      have bad : s.running one = thread := by simpa [switch, put, first] using equal
      exact False.elim (available one first bad)
    · exact wf.unique one two (by simpa [switch, put, first, second] using equal)

theorem migrate_typed {schema live authority components} (s : State) (one two : Nat)
    (wf : WellFormed schema live authority components s) :
    WellFormed schema live authority components (migrate s one two) := by
  refine ⟨wf.shared, wf.threads, ?_⟩
  intro first second equal
  have same := wf.unique _ _ equal
  have original := congrArg (swap one two) same
  simpa only [swap_twice] using original

inductive Observation where
  | program (thread : Nat) (event : InterleavedCalls.Observation)
  | switched (cpu previous next : Nat)
  | migrated (one two first second : Nat)

inductive Step (schema : TypedFields.Schema) (live : Nat → Nat → Prop) (components : InterleavedCalls.Components) :
    State → Option Observation → State → Prop where
  | program (s : State) (label : InterleavedCalls.Observation) (next : InterleavedCalls.State)
      (actual : InterleavedCalls.Step schema live components (view s) (some label) next) :
      Step schema live components s (some (.program (s.running (actor label)) label)) (commit s (actor label) next)
  | switch (s : State) (cpu thread : Nat) (available : ∀ other, other ≠ cpu → s.running other ≠ thread) :
      Step schema live components s (some (.switched cpu (s.running cpu) thread)) (switch s cpu thread)
  | migrate (s : State) (one two : Nat) :
      Step schema live components s (some (.migrated one two (s.running one) (s.running two))) (migrate s one two)
  | flush (s : State) (next : ConcurrentFields.Shared) (actual : X86TSO.Step s.shared none next) :
      Step schema live components s none {s with shared := next}

theorem data_position {schema live components s u owner event}
    (actual : Step schema live components s (some (.program owner (.data event))) u) (thread : Nat) :
    (u.threads thread).control.pc + (u.threads thread).control.code.length =
      (s.threads thread).control.pc + (s.threads thread).control.code.length := by
  cases actual with
  | program label next effect =>
    by_cases same : thread = s.running (actor (.data event))
    · subst thread
      simpa [commit, put, take, view] using InterleavedCalls.data_position effect (actor (.data event))
    · simp [commit, put, same]

theorem preservation {schema live authority components s u event}
    (certified : InterleavedCalls.Certified schema authority components)
    (wf : WellFormed schema live authority components s) (actual : Step schema live components s event u) :
    WellFormed schema live authority components u := by
  cases actual with
  | program label next actual =>
    exact commit_typed s _ next wf
      (InterleavedCalls.preservation (view_certified s certified) (view_typed s wf) actual)
  | switch cpu thread available => exact switch_typed s cpu thread wf available
  | migrate one two => exact migrate_typed s one two wf
  | flush next actual =>
    exact ⟨ConcurrentFields.typed_shared_step schema live actual wf.shared True.intro, wf.threads, wf.unique⟩

theorem lift_program {schema live authority components} (s : State) (next : InterleavedCalls.State)
    (label : InterleavedCalls.Observation) (certified : InterleavedCalls.Certified schema authority components)
    (wf : WellFormed schema live authority components s)
    (actual : InterleavedCalls.Step schema live components (view s) (some label) next) :
    Step schema live components s (some (.program (s.running (actor label)) label)) (commit s (actor label) next) ∧
      view (commit s (actor label) next) = next ∧
      WellFormed schema live authority components (commit s (actor label) next) := by
  have action := Step.program s label next actual
  have typed := InterleavedCalls.preservation (view_certified s certified) (view_typed s wf) actual
  exact ⟨action, commit_simulation s next label wf typed actual, preservation certified wf action⟩

theorem program_running {schema live components s u thread label}
    (actual : Step schema live components s (some (.program thread label)) u) : u.running = s.running := by
  cases actual
  rfl

theorem execution_typed {schema live authority components s u trace}
    (certified : InterleavedCalls.Certified schema authority components)
    (wf : WellFormed schema live authority components s) (run : Execution (Step schema live components) s trace u) :
    WellFormed schema live authority components u := by
  induction run with
  | nil => exact wf
  | cons first _ ih => exact ih (preservation certified wf first)

theorem run_typed {schema live authority components} (states : Nat → State) (labels : Nat → Option Observation)
    (certified : InterleavedCalls.Certified schema authority components)
    (initial : WellFormed schema live authority components (states 0))
    (run : Run (Step schema live components) states labels) :
    ∀ turn, WellFormed schema live authority components (states turn) := by
  intro turn
  induction turn with
  | zero => exact initial
  | succ turn ih => exact preservation certified ih (run turn)

theorem switch_storage (s : State) (cpu thread : Nat) :
    (switch s cpu thread).shared = s.shared ∧ (switch s cpu thread).threads = s.threads := ⟨rfl, rfl⟩

theorem migrate_storage (s : State) (one two : Nat) :
    (migrate s one two).shared = s.shared ∧ (migrate s one two).threads = s.threads := ⟨rfl, rfl⟩

theorem migrate_owners (s : State) (one two : Nat) :
    (migrate s one two).running one = s.running two ∧ (migrate s one two).running two = s.running one := by
  by_cases same : one = two
  · subst two; simp [migrate, swap]
  · simp [migrate, swap, same, Ne.symm same]

/-- The old CPU's queued value commits after migration, even though another
logical thread now occupies that CPU. No new context supplies the value. -/
theorem pending_write_after_migration {schema live components} (s : State) (one two address value : Nat)
    (rest : List (Nat × Nat)) (head : s.shared.buffers one = (address, value) :: rest) :
    ∃ final, Step schema live components (migrate s one two) none final ∧
      final.shared.memory address = value ∧ final.shared.buffers one = rest ∧
      final.running two = s.running one ∧ final.threads = s.threads := by
  let next : ConcurrentFields.Shared := ⟨put s.shared.memory address value, put s.shared.buffers one rest⟩
  refine ⟨{migrate s one two with shared := next}, .flush _ next (.flush s.shared one (address, value) rest head),
    ?_, ?_, (migrate_owners s one two).2, rfl⟩
  · simp [next, put]
  · simp [next, put]

theorem program_thread {schema live components s u thread label}
    (actual : Step schema live components s (some (.program thread label)) u) :
    thread = s.running (actor label) ∧ u.running = s.running ∧
      ∀ other, other ≠ thread → u.threads other = s.threads other := by
  cases actual
  refine ⟨rfl, rfl, ?_⟩
  intro other different
  simp [commit, put, different]

def memoryLabel : Option Observation → Option ConcurrentFields.Observation
  | some (.program _ event) => InterleavedCalls.memoryLabel (some event)
  | _ => none

theorem memory_step {schema live components s u event} (actual : Step schema live components s event u) :
    RuleTSO.WithIdle X86TSO.Step s.shared (memoryLabel event) u.shared := by
  cases actual with
  | program label next actual => exact InterleavedCalls.memory_step actual
  | switch => exact Or.inl ⟨rfl, rfl⟩
  | migrate => exact Or.inl ⟨rfl, rfl⟩
  | flush next actual => exact Or.inr actual

def memoryTrace (trace : List Observation) : List ConcurrentFields.Observation :=
  trace.flatMap (fun event => (memoryLabel (some event)).toList)

theorem trace_append (event : Option Observation) (trace : List Observation) :
    memoryTrace (event.toList ++ trace) = (memoryLabel event).toList ++ memoryTrace trace := by
  cases event with
  | none => rfl
  | some event => cases event <;> simp [memoryTrace, memoryLabel]

theorem memory_execution {schema live components s u trace} (run : Execution (Step schema live components) s trace u) :
    Execution (RuleTSO.WithIdle X86TSO.Step) s.shared (memoryTrace trace) u.shared := by
  induction run with
  | nil => exact .nil _
  | cons first _ ih =>
    rw [trace_append]
    exact .cons (memory_step first) ih

theorem memory_execution_exact {schema live components s u trace}
    (run : Execution (Step schema live components) s trace u) :
    Execution X86TSO.Step s.shared (memoryTrace trace) u.shared := TSORegions.erase_idles _ (memory_execution run)

theorem memory_run {schema live components} (states : Nat → State) (labels : Nat → Option Observation)
    (run : Run (Step schema live components) states labels) :
    Run (RuleTSO.WithIdle X86TSO.Step) (fun turn => (states turn).shared)
      (fun turn => memoryLabel (labels turn)) := fun turn => memory_step (run turn)

theorem joint_execution {schema live authority components s u trace}
    (certified : InterleavedCalls.Certified schema authority components)
    (wf : WellFormed schema live authority components s) (run : Execution (Step schema live components) s trace u) :
    WellFormed schema live authority components u ∧
      Execution X86TSO.Step s.shared (memoryTrace trace) u.shared :=
  ⟨execution_typed certified wf run, memory_execution_exact run⟩

def StableStep (schema : TypedFields.Schema) (live : Nat → Nat → Prop) (components : InterleavedCalls.Components)
    (invariant : Heap → Prop) (s : State) (event : Option Observation) (u : State) : Prop :=
  Step schema live components s event u ∧ ConcurrentFields.Written (ConcurrentFields.Preserves invariant) (memoryLabel event)

theorem invariant_step {schema live components invariant s u event}
    (valid : ConcurrentFields.Committed invariant (view s).data)
    (actual : StableStep schema live components invariant s event u) :
    ConcurrentFields.Committed invariant (view u).data := by
  rcases memory_step actual.1 with idle | effect
  · change invariant u.shared.memory ∧ ConcurrentFields.Buffered (ConcurrentFields.Preserves invariant) u.shared
    rw [← idle.2]
    exact valid
  · exact ConcurrentFields.shared_step invariant (ConcurrentFields.Preserves invariant)
      (fun _ _ allowed => allowed) effect valid.1 valid.2 actual.2

theorem invariant_execution {schema live components invariant s u trace}
    (valid : ConcurrentFields.Committed invariant (view s).data)
    (run : Execution (StableStep schema live components invariant) s trace u) :
    ConcurrentFields.Committed invariant (view u).data := by
  induction run with
  | nil => exact valid
  | cons first _ ih => exact ih (invariant_step valid first)

theorem invariant_run {schema live components invariant} (states : Nat → State) (labels : Nat → Option Observation)
    (initial : ConcurrentFields.Committed invariant (view (states 0)).data)
    (run : Run (StableStep schema live components invariant) states labels) :
    ∀ turn, ConcurrentFields.Committed invariant (view (states turn)).data := by
  intro turn
  induction turn with
  | zero => exact initial
  | succ turn ih => exact invariant_step ih (run turn)

def withResource {Context} (s : RuleSelection.State Context State) (resource : State) : RuleSelection.State Context State :=
  {s with resource := resource}

theorem rule_resource_wellformed {Context} (s : RuleSelection.State Context State) (resource : State)
    (wf : RuleSelection.WellFormed s) : RuleSelection.WellFormed (withResource s resource) :=
  ⟨wf.caches, wf.active, wf.queued⟩

/-- The logical operation's original dispatch decision survives its move to a
different CPU. This reuses the existing selector; it does not establish native
body/target binding for arbitrary CALL instructions. -/
theorem migration_captured_choice {Context} (s : RuleSelection.State Context State) (one two thread : Nat)
    (wf : RuleSelection.WellFormed s) (running : s.resource.running one = thread)
    (task : RuleSelection.Task) (active : s.active thread = some task) (entry : Entry) (provider : Provider)
    (selected : RuleSelection.resolve .live s task entry = some provider) :
    let next := withResource s (migrate s.resource one two)
    next.resource.running two = thread ∧ next.active thread = some task ∧
      ∃ origin, next.origins task.origin = some origin ∧ task.choice.scope = origin.choice.scope ∧
        origin.choice.entries entry = some provider ∧ next.resident provider := by
  obtain ⟨origin, found, scope, chosen⟩ := RuleSelection.inner_choice wf active selected
  exact ⟨(migrate_owners s.resource one two).2.trans running, active, origin, found, scope, chosen,
    (wf.active thread task active).2 entry provider selected⟩

theorem preemption_retains_lease {Context} (s : RuleSelection.State Context State) (cpu nextThread thread : Nat)
    (wf : RuleSelection.WellFormed s) (task : RuleSelection.Task) (active : s.active thread = some task)
    (entry : Entry) (provider : Provider) (selected : task.choice.entries entry = some provider) :
    let next := withResource s (switch s.resource cpu nextThread)
    next.resource.threads thread = s.resource.threads thread ∧ next.active thread = some task ∧
      next.resident provider ∧ ¬ RuleSelection.Unreferenced next provider :=
  ⟨rfl, active, (wf.active thread task active).2 entry provider selected,
    RuleSelection.active_blocks_retirement active selected⟩

/-- An actual silent physical-memory execution lifts through the original
scheduler's flush constructor. Saved contexts and running owners stay fixed.
The template supplies only those fixed fields, not a guessed final memory. -/
def environmentObservation (s : State) (event : ConcurrentFields.Observation) : Observation :=
  .program (s.running (eventCPU event)) (.data event)

theorem data_frames {schema live components s u owner event}
    (actual : Step schema live components s (some (.program owner (.data event))) u) (thread : Nat) :
    (u.threads thread).control.frames = (s.threads thread).control.frames := by
  cases actual with
  | program label next effect =>
    by_cases same : thread = s.running (actor (.data event))
    · subst thread
      simpa [commit, put, take, view] using InterleavedCalls.data_frames effect (actor (.data event))
    · simp [commit, put, same]

/-- Lift original physical metadata events through the existing source
environment constructor. All logical contexts and owners remain unchanged. -/
theorem environment_step {schema live components} (s : State) (event : Option ConcurrentFields.Observation)
    (next : ConcurrentFields.Shared) (actual : X86TSO.Step s.shared event next)
    (written : ConcurrentFields.Written (fun point => TypedFields.Accepts live (schema point)) event) :
    Step schema live components s (event.map (environmentObservation s)) {s with shared := next} := by
  cases event with
  | none => exact .flush s next actual
  | some event =>
    have source := InterleavedCalls.Step.environment (schema := schema) (live := live) (components := components)
      (view s) (some event) next actual written
    have lifted := Step.program s (.data event) _ source
    simpa only [environmentObservation, actor, commit_memory] using lifted

theorem environment_execution {schema live components} (template : State) {before after trace}
    (actual : Execution X86TSO.Step before trace after)
    (writers : ∀ event ∈ trace, ConcurrentFields.Written (fun point => TypedFields.Accepts live (schema point)) (some event)) :
    Execution (Step schema live components) {template with shared := before}
      (trace.map (environmentObservation template)) {template with shared := after} := by
  induction actual with
  | nil => exact .nil _
  | @cons before middle after event trace first rest ih =>
    have written : ConcurrentFields.Written (fun point => TypedFields.Accepts live (schema point)) event := by
      cases event with
      | none => trivial
      | some event => exact writers event (by simp)
    have head := environment_step (components := components) {template with shared := before} event middle first written
    have tail := ih (fun item member => writers item (by simp [member]))
    cases event <;> simpa only [List.map_cons, List.map_nil, List.nil_append, List.cons_append] using Execution.cons head tail

theorem flush_execution {schema live components} (template : State)
    {before after : ConcurrentFields.Shared} {trace}
    (actual : Execution X86TSO.Step before trace after) (silent : trace = []) :
    Execution (Step schema live components) {template with shared := before} []
      {template with shared := after} := by
  induction actual with
  | nil => exact .nil _
  | @cons before middle after event trace first rest ih =>
    cases event with
    | none => exact .cons (.flush {template with shared := before} middle first) (ih silent)
    | some event => simp at silent

end Replacement.ThreadScheduling
