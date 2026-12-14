import Core.Composition
import Core.ContextTyping

/-! Call targets at load time for one component and one fixed kernel.
The context machine represents each resolved target by a separate call.
Completeness of this resolution, including callbacks, is a premise. -/
namespace Replacement.EBPFOS.SafeCalls

open ContextTyping

/-- Facts from the resident kernel for this program, independent of the
submitted function declaration. A registered target cannot fall back to
a primitive name when its program permission is missing. -/
structure Contract where
  registered : Bool
  permitted : Bool
  nativeABI : Bool
  primitive : Bool
  blocking : Bool

def Contract.allowed (c : Contract) (indirect : Bool) : Bool :=
  if c.registered then c.permitted && (!indirect || c.nativeABI) else c.primitive

structure Boundary where
  member : Nat → Option TrustTier
  resident : Nat → Option Contract
  indirect : Nat → Bool

/-- A local call must enter the exact verified member. An external call
must resolve to a kernel contract and preserve its blocking classification. -/
def Target (p : Program) (b : Boundary) (pc target : Nat) (f : ContextTyping.Function) : Prop :=
  if f.external then
    b.member target = none ∧ ∃ c, b.resident target = some c ∧
      c.allowed (b.indirect pc) = true ∧ (c.blocking = true → f.maySleep = true)
  else
    b.member target = some .verified ∧
      ∃ entry, p.nodes[f.entry]? = some entry ∧ entry.owner = target

def Admitted (p : Program) (b : Boundary) : Prop :=
  ∀ {pc n target resume f}, p.nodes[pc]? = some n → b.member n.owner = some .verified →
    n.action = .call target resume → p.functions[target]? = some f → Target p b pc target f

def VerifiedAt (p : Program) (b : Boundary) (pc : Nat) : Prop :=
  ∀ n, p.nodes[pc]? = some n → b.member n.owner = some .verified

/-- Return continuations are part of the scope, even while a nested body runs. -/
def InScope (p : Program) (b : Boundary) (m : Machine) : Prop :=
  VerifiedAt p b m.pc ∧ ∀ frame ∈ m.stack, VerifiedAt p b frame.resume

private theorem continuation {p : Program} {b : Boundary} {owner pc s}
    (verified : b.member owner = some .verified) (next : continues p owner pc s = true) :
    VerifiedAt p b pc := by
  intro n lookup
  have same : n.owner = owner ∧ n.before = s := by simpa [continues, lookup] using next
  exact same.1.symm ▸ verified

/-- The tier invariant is independent of the effects of native calls.
They resume at the original caller's continuation. -/
theorem step_in_scope {p : Program} {b : Boundary} (checked : check p = true)
    (safe : Admitted p b) {native : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop}
    {m u : Machine} (scope : InScope p b m) (step : ContextTyping.Step p native m u) :
    InScope p b u := by
  obtain ⟨current, stack⟩ := scope
  cases step with
  | primitive found action =>
    obtain ⟨_, _, ok⟩ := node_action (checked_node checked found)
    exact ⟨continuation (current _ found)
      (Bool.and_eq_true_iff.mp (by simpa only [action] using ok)).2, stack⟩
  | branch found action member =>
    obtain ⟨_, _, ok⟩ := node_action (checked_node checked found)
    have all := (Bool.and_eq_true_iff.mp (by simpa only [action] using ok)).2
    exact ⟨continuation (current _ found) (List.all_eq_true.mp all _ member), stack⟩
  | call found action callee localCall =>
    have verified := current _ found
    have target := safe found verified action callee
    simp only [Target, localCall, Bool.false_eq_true, ↓reduceIte] at target
    obtain ⟨tier, entry, lookup, owner⟩ := target
    refine ⟨?_, ?_⟩
    · intro n atEntry
      have same := Option.some.inj (atEntry.symm.trans lookup)
      simpa [same, owner] using tier
    · intro frame member
      rcases List.mem_cons.mp member with rfl | old
      · exact continuation verified (call_facts (checked_node checked found) action callee).2
      · exact stack frame old
  | nativeCall found action callee _ _ =>
    exact ⟨continuation (current _ found) (call_facts (checked_node checked found) action callee).2,
      stack⟩
  | ret _ _ _ =>
    exact ⟨stack _ (by simp), fun frame member => stack frame (List.mem_cons_of_mem _ member)⟩

theorem execution_in_scope {p : Program} {b : Boundary} (checked : check p = true)
    (safe : Admitted p b) {native : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop}
    {m u : Machine} (scope : InScope p b m)
    (run : ContextTyping.Execution (ContextTyping.Step p native) m u) : InScope p b u := by
  induction run with
  | nil => exact scope
  | cons step _ ih => exact ih (step_in_scope checked safe scope step)

/-- At any depth, call permission and caller obligations hold together.
The native effect premise concerns the callee's postcondition only. -/
theorem reached_call {p : Program} {b : Boundary} (checked : check p = true)
    (safe : Admitted p b) {native : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop}
    (effects : NativeSound native) {m u : Machine} (scope : InScope p b m) (typed : Typed p m)
    (run : ContextTyping.Execution (ContextTyping.Step p native) m u)
    {n : Node} {target resume : Nat} {f : ContextTyping.Function}
    (lookup : p.nodes[u.pc]? = some n) (action : n.action = .call target resume)
    (callee : p.functions[target]? = some f) :
    u.state = f.before ∧
    (if f.external then
      b.member target = none ∧ ∃ c, b.resident target = some c ∧
        c.allowed (b.indirect u.pc) = true ∧
        (c.blocking = true → sleepAllowed p.resources u.state = true)
     else b.member target = some .verified) := by
  have caller := (execution_in_scope checked safe scope run).1 n lookup
  have targetOK := safe lookup caller action callee
  refine ⟨checked_calls_respect_context checked effects typed run lookup action callee, ?_⟩
  unfold Target at targetOK
  split at targetOK
  · rename_i external
    obtain ⟨outside, c, resident, allowed, blocking⟩ := targetOK
    rw [if_pos external]
    exact ⟨outside, c, resident, allowed, fun h =>
      checked_native_sleep_entry checked effects typed run lookup action callee external (blocking h)⟩
  · rename_i localCall
    rw [if_neg localCall]
    exact targetOK.1

/-- A context-correct call can still cross into a trusted body. Changing only
the callee tier leaves the source program and its context checks unchanged. -/
private def task : ContextTyping.State := ⟨.task, true, false, [], []⟩

private def pair : Program :=
  ⟨[], [⟨task, task, 0, false, false⟩, ⟨task, task, 2, false, false⟩],
    [⟨0, task, .call 1 1⟩, ⟨0, task, .ret⟩, ⟨1, task, .ret⟩]⟩

private def members (callee : TrustTier) : Boundary :=
  ⟨fun i => if i = 0 then some .verified else some callee, fun _ => none, fun _ => false⟩

example : check pair = true := by decide

example : ¬ Admitted pair (members .trusted) := by
  intro safe
  have target := safe (pc := 0) (n := ⟨0, task, .call 1 1⟩)
    (f := ⟨task, task, 2, false, false⟩) rfl rfl rfl rfl
  simp [Target, members] at target

-- A primitive name cannot override registration. Register calls also need the native ABI.
example : Contract.allowed ⟨true, false, true, true, false⟩ false = false := by decide
example : Contract.allowed ⟨true, true, false, false, false⟩ false = true := by decide
example : Contract.allowed ⟨true, true, false, false, false⟩ true = false := by decide

end Replacement.EBPFOS.SafeCalls
