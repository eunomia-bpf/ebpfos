import Core.RuleSelection
import Core.PointerTransfer

namespace Replacement.RuleTransfer
open RuleSelection NativeArena NativePointer PointerTransfer

/-- Layout transfer stops whole logical operations, including their queued
continuations. An idle outer cache alone is insufficient. This is a cold
boundary contract, not a check inserted in an ordinary method. -/
def Drained {Context Resource} (s : RuleSelection.State Context Resource) : Prop :=
  (∀ thread, s.active thread = none) ∧ (∀ slot, s.queued slot = none)

structure Resource where
  arena : Arena
  memory : Memory
  roots : List Word

def publish {Context R} (s : RuleSelection.State Context R) (rule : Context → Choice) (resource : R) :=
  {s with epoch := s.epoch + 1, rule := rule, resource := resource}

theorem publish_preserves {Context R} {s : RuleSelection.State Context R}
    (wf : RuleSelection.WellFormed s) (drained : Drained s) (rule : Context → Choice) (resource : R) :
    RuleSelection.WellFormed (publish s rule resource) := by
  refine ⟨?_, ?_, ?_⟩
  · intro point cache found
    obtain ⟨before, _, held⟩ := wf.caches point cache found
    change cache.epoch ≤ s.epoch + 1 ∧ (cache.epoch = s.epoch + 1 → cache.choice = rule cache.context) ∧ _
    exact ⟨by omega, fun same => by omega, held⟩
  · intro thread task active
    change s.active thread = some task at active
    rw [drained.1 thread] at active
    cases active
  · intro slot task pending
    change s.queued slot = some task at pending
    rw [drained.2 slot] at pending
    cases pending

theorem caches_stale {Context R} {s : RuleSelection.State Context R}
    (wf : RuleSelection.WellFormed s) (rule : Context → Choice) (resource : R)
    {point cache} (found : s.caches point = some cache) :
    cache.epoch ≠ (publish s rule resource).epoch := by
  have before := (wf.caches point cache found).1
  change cache.epoch ≠ s.epoch + 1
  omega

theorem queued_blocks_transfer {Context R} {s : RuleSelection.State Context R} {slot task}
    (pending : s.queued slot = some task) : ¬ Drained s := by
  intro drained
  rw [drained.2 slot] at pending
  cases pending

def prepared {objects fields} (old next : Placement objects fields) (layout : Layout fields)
    (after : Arena) (kind : Index objects fields → Kind) (resource : Resource) : Resource :=
  ⟨after, copy old next kind (indices objects fields)
    (fill next.base ((layout.capacity + 1) * objects) 0 resource.memory),
    resource.roots.map (rewrite (table old next))⟩

def returned {objects fields} (current original : Placement objects fields)
    (kind : Index objects fields → Kind) (resource : Resource) : Resource :=
  ⟨resource.arena, copy current original kind (indices objects fields) resource.memory,
    resource.roots.map (rewrite (table current original))⟩

/-- The executors use current words and raw root bits, not a logical graph.
Their correctness is derived below from a typed source representation. -/
inductive Step {Context Observation} (body : Behavior Resource Observation) (mode : Mode) :
    RuleSelection.State Context Resource → Option (RuleSelection.Event Observation) → RuleSelection.State Context Resource → Prop where
  | ordinary {s u event} (actual : RuleSelection.Step body mode s event u) : Step body mode s event u
  | upgrade (s : RuleSelection.State Context Resource) (rule : Context → Choice)
      (objects fields : Nat) (old : Placement objects fields) (layout : Layout fields)
      (next : Placement objects fields) (after : Arena) (kind : Index objects fields → Kind)
      (drained : Drained s) (valid : Valid s.resource.arena)
      (allocated : reserve s.resource.arena valid layout = some (next, after))
      (owned : old.base + (old.layout.capacity + 1) * objects ≤ s.resource.arena.next) :
      Step body mode s none (publish s rule (prepared old next layout after kind s.resource))
  | returnTo (s : RuleSelection.State Context Resource) (rule : Context → Choice)
      (objects fields : Nat) (current original : Placement objects fields) (kind : Index objects fields → Kind)
      (drained : Drained s) (separate : Separated original current)
      (oldOwned : original.base + (original.layout.capacity + 1) * objects ≤ s.resource.arena.next)
      (currentOwned : current.base + (current.layout.capacity + 1) * objects ≤ s.resource.arena.next) :
      Step body mode s none (publish s rule (returned current original kind s.resource))
  | failed (s : RuleSelection.State Context Resource) (objects fields : Nat) (layout : Layout fields)
      (valid : Valid s.resource.arena) (failure : @reserve objects fields s.resource.arena valid layout = none) :
      Step body mode s none s

theorem preservation {Context Observation} {body : Behavior Resource Observation} {mode s u event}
    (wf : @RuleSelection.WellFormed Context Resource s) (step : Step body mode s event u) :
    RuleSelection.WellFormed u := by
  cases step with
  | ordinary actual => exact RuleSelection.preservation wf actual
  | upgrade rule objects fields old layout next after kind drained valid allocated owned =>
    exact publish_preserves wf drained _ _
  | returnTo rule objects fields current original kind drained separate oldOwned currentOwned =>
    exact publish_preserves wf drained _ _
  | failed => exact wf

theorem reference_step {Context Observation} {body : Behavior Resource Observation} {s u event}
    (wf : @RuleSelection.WellFormed Context Resource s) (step : Step body .live s event u) : Step body .fixed s event u := by
  cases step with
  | ordinary actual => exact .ordinary (RuleSelection.reference_step wf actual)
  | upgrade rule objects fields old layout next after kind drained valid allocated owned =>
    exact .upgrade s rule objects fields old layout next after kind drained valid allocated owned
  | returnTo rule objects fields current original kind drained separate oldOwned currentOwned =>
    exact .returnTo s rule objects fields current original kind drained separate oldOwned currentOwned
  | failed objects fields layout valid failure => exact .failed s objects fields layout valid failure

/-- One history includes rule changes, inherited continuations, concrete
allocated graph epochs and allocation-free return. All observations agree
with the fixed-root reference, without changing ordinary access semantics. -/
theorem consistency {Context Observation} {body : Behavior Resource Observation} {s u trace}
    (wf : @RuleSelection.WellFormed Context Resource s) (run : Execution (Step body .live) s trace u) :
    RuleSelection.WellFormed u ∧ Execution (Step body .fixed) s trace u := by
  induction run with
  | nil => exact ⟨wf, .nil _⟩
  | cons first rest ih =>
    obtain ⟨formed, tail⟩ := ih (preservation wf first)
    exact ⟨formed, .cons (reference_step wf first) tail⟩

/-- The same state/label stream refines the fixed-root machine, including
arbitrarily many completed, failed or returned native epochs. -/
theorem infinite_consistency {Context Observation} {body : Behavior Resource Observation}
    (states : Nat → RuleSelection.State Context Resource)
    (labels : Nat → Option (RuleSelection.Event Observation))
    (wf : RuleSelection.WellFormed (states 0)) (run : Run (Step body .live) states labels) :
    (∀ n, RuleSelection.WellFormed (states n)) ∧ Run (Step body .fixed) states labels := by
  have formed : ∀ n, RuleSelection.WellFormed (states n) := by
    intro n
    induction n with
    | zero => exact wf
    | succ n ih => exact preservation ih (run n)
  exact ⟨formed, fun n => reference_step (formed n) (run n)⟩

theorem allocated_graph {Context objects fields} (s : RuleSelection.State Context Resource)
    (rule : Context → Choice) (old : Placement objects fields) (layout : Layout fields)
    (next : Placement objects fields) (after : Arena) (kind : Index objects fields → Kind)
    (valid : Valid s.resource.arena) (allocated : reserve s.resource.arena valid layout = some (next, after))
    (owned : old.base + (old.layout.capacity + 1) * objects ≤ s.resource.arena.next)
    (graph : Index objects fields → Value objects fields) (roots : List (Reference objects fields))
    (types : ∀ index, (graph index).kind = kind index)
    (represented : Represents old graph s.resource.memory) (rooted : s.resource.roots = roots.map (encode old)) :
    let result := publish s rule (prepared old next layout after kind s.resource)
    Valid result.resource.arena ∧ Represents next graph result.resource.memory ∧
      result.resource.roots = roots.map (encode next) ∧
      (∀ point, point < s.resource.arena.next → result.resource.memory point = s.resource.memory point) ∧
      (∀ point, next.base ≤ point → point < next.base + (layout.capacity + 1) * objects →
        (∀ index, point ≠ cell next index) → result.resource.memory point = 0) := by
  have correct := native_transfer old s.resource.arena valid layout allocated owned kind graph
    s.resource.memory types represented
  exact ⟨correct.1, correct.2.1, by simpa [publish, prepared, rooted] using roots_transfer old next roots,
    correct.2.2.1, correct.2.2.2⟩

theorem retained_graph {Context objects fields} (s : RuleSelection.State Context Resource)
    (rule : Context → Choice) (current original : Placement objects fields) (kind : Index objects fields → Kind)
    (separate : Separated original current) (graph : Index objects fields → Value objects fields)
    (roots : List (Reference objects fields)) (types : ∀ index, (graph index).kind = kind index)
    (represented : Represents current graph s.resource.memory) (rooted : s.resource.roots = roots.map (encode current)) :
    let result := publish s rule (returned current original kind s.resource)
    Represents original graph result.resource.memory ∧ result.resource.roots = roots.map (encode original) ∧
      result.resource.arena = s.resource.arena := by
  exact ⟨retained_return original current kind graph s.resource.memory separate types represented,
    by simpa [publish, returned, rooted] using roots_transfer current original roots, rfl⟩

/-- Failure performs no root, cursor, memory or epoch publication. -/
theorem failure_available {Context Observation} (body : Behavior Resource Observation) (mode : Mode)
    (s : RuleSelection.State Context Resource) (objects fields : Nat) (layout : Layout fields)
    (valid : Valid s.resource.arena) (failure : @reserve objects fields s.resource.arena valid layout = none) :
    Step body mode s none s := .failed s objects fields layout valid failure

end Replacement.RuleTransfer
