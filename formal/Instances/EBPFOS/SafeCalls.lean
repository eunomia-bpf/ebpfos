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

/-- Both maps use resolved function indices. The call form is indexed by
the calling instruction. Only base-kernel contracts populate `resident`. -/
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
  rwa [same.1]

variable {p : Program} {b : Boundary} {m u : Machine}
  {native : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop}

/-- The tier invariant is independent of the effects of native calls.
They resume at the original caller's continuation. -/
theorem step_in_scope (checked : check p = true) (safe : Admitted p b)
    (scope : InScope p b m) (step : ContextTyping.Step p native m u) :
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

theorem execution_in_scope (checked : check p = true) (safe : Admitted p b)
    (scope : InScope p b m)
    (run : ContextTyping.Execution (ContextTyping.Step p native) m u) : InScope p b u := by
  induction run with
  | nil => exact scope
  | cons step _ ih => exact ih (step_in_scope checked safe scope step)

private theorem Target.not_trusted {pc target f} (ok : Target p b pc target f) :
    b.member target ≠ some .trusted := by
  unfold Target at ok
  split at ok <;> simp [ok.1]

/-- Excluding trusted targets does not depend on native effect summaries. -/
theorem no_trusted_target (checked : check p = true) (safe : Admitted p b)
    (scope : InScope p b m) (run : ContextTyping.Execution (ContextTyping.Step p native) m u)
    {n : Node} {target resume : Nat} {f : ContextTyping.Function}
    (lookup : p.nodes[u.pc]? = some n) (action : n.action = .call target resume)
    (callee : p.functions[target]? = some f) :
    b.member target ≠ some .trusted := by
  exact (safe lookup ((execution_in_scope checked safe scope run).1 n lookup) action callee).not_trusted

/-- Each suspended caller has a verified continuation. Its owner must
match the next saved callee, all the way to the bottom of the stack. -/
def Matched (p : Program) (b : Boundary) : Nat → List Frame → Prop
  | _, [] => True
  | owner, frame :: tail => owner = frame.callee ∧
      ∃ n, p.nodes[frame.resume]? = some n ∧ b.member n.owner = some .verified ∧
        Matched p b n.owner tail

/-- The PC names a verified node and the saved frames match its owner. -/
def Located (p : Program) (b : Boundary) (pc : Nat) (stack : List Frame) : Prop :=
  ∃ n, p.nodes[pc]? = some n ∧ b.member n.owner = some .verified ∧ Matched p b n.owner stack

private theorem Located.at_node {pc stack n}
    (here : Located p b pc stack) (found : p.nodes[pc]? = some n) :
    b.member n.owner = some .verified ∧ Matched p b n.owner stack := by
  obtain ⟨node, lookup, facts⟩ := here
  exact Option.some.inj (lookup.symm.trans found) ▸ facts

private theorem resume_at {owner pc s stack}
    (member : b.member owner = some .verified) (chain : Matched p b owner stack)
    (valid : continues p owner pc s = true) : Located p b pc stack := by
  obtain ⟨n, found, _⟩ := continues_sound valid
  have eq : n.owner = owner ∧ n.before = s := by simpa [continues, found] using valid
  exact ⟨n, found, eq.1.symm ▸ member, eq.1.symm ▸ chain⟩

/-- Native steps can change state, but resume at the checked continuation. -/
theorem step_located (checked : check p = true) (safe : Admitted p b)
    (here : Located p b m.pc m.stack) (step : ContextTyping.Step p native m u) :
    Located p b u.pc u.stack := by
  cases step with
  | primitive found action =>
    obtain ⟨member, chain⟩ := here.at_node found
    obtain ⟨_, _, ok⟩ := node_action (checked_node checked found)
    exact resume_at member chain (Bool.and_eq_true_iff.mp (by simpa only [action] using ok)).2
  | branch found action edge =>
    obtain ⟨member, chain⟩ := here.at_node found
    obtain ⟨_, _, ok⟩ := node_action (checked_node checked found)
    have all := (Bool.and_eq_true_iff.mp (by simpa only [action] using ok)).2
    exact resume_at member chain (List.all_eq_true.mp all _ edge)
  | call found action callee localCall =>
    obtain ⟨member, chain⟩ := here.at_node found
    have ok := safe found member action callee
    simp only [Target, localCall, Bool.false_eq_true, ↓reduceIte] at ok
    obtain ⟨tier, entry, present, correct⟩ := ok
    have saved := resume_at member chain (call_facts (checked_node checked found) action callee).2
    refine ⟨entry, present, ?_, ?_⟩
    · rwa [correct]
    · exact ⟨correct, saved⟩
  | nativeCall found action callee _ _ =>
    obtain ⟨member, chain⟩ := here.at_node found
    exact resume_at member chain (call_facts (checked_node checked found) action callee).2
  | ret found _ _ => exact (here.at_node found).2.2

theorem execution_located (checked : check p = true) (safe : Admitted p b)
    (here : Located p b m.pc m.stack) (run : ContextTyping.Execution (ContextTyping.Step p native) m u) :
    Located p b u.pc u.stack := by
  induction run with
  | nil => exact here
  | cons step _ ih => exact ih (step_located checked safe here step)

/-- A verified entry with an empty stack establishes the invariant. -/
theorem from_entry {entry : Node} {pc st}
    (checked : check p = true) (safe : Admitted p b)
    (found : p.nodes[pc]? = some entry) (tier : b.member entry.owner = some .verified)
    (run : ContextTyping.Execution (ContextTyping.Step p native) ⟨pc, st, []⟩ u) :
    Located p b u.pc u.stack :=
  execution_located (m := ⟨pc, st, []⟩) checked safe ⟨entry, found, tier, trivial⟩ run

/-- The function table lookup is a conclusion, even for external calls. -/
theorem calls_resolve (checked : check p = true) (safe : Admitted p b)
    (here : Located p b m.pc m.stack) (run : ContextTyping.Execution (ContextTyping.Step p native) m u)
    {n : Node} {target resume : Nat} (atPC : p.nodes[u.pc]? = some n)
    (call : n.action = .call target resume) :
    ∃ f, p.functions[target]? = some f ∧ Target p b u.pc target f ∧
      b.member target ≠ some .trusted := by
  have member := ((execution_located checked safe here run).at_node atPC).1
  cases h : p.functions[target]? with
  | none =>
    obtain ⟨_, _, ok⟩ := node_action (checked_node checked atPC)
    simp [call, h] at ok
  | some f =>
    have ok := safe atPC member call h
    exact ⟨f, rfl, ok, ok.not_trusted⟩

/-- A nonempty return can take the matching step and restore the caller. -/
theorem returns_match (checked : check p = true) (safe : Admitted p b)
    (here : Located p b m.pc m.stack) {pc state frame rest}
    (run : ContextTyping.Execution (ContextTyping.Step p native) m ⟨pc, state, frame :: rest⟩)
    {n : Node} (found : p.nodes[pc]? = some n) (ret : n.action = .ret) :
    ContextTyping.Step p native ⟨pc, state, frame :: rest⟩ ⟨frame.resume, state, rest⟩ ∧
    Located p b frame.resume rest := by
  have chain := ((execution_located checked safe here run).at_node found).2
  exact ⟨.ret found ret chain.1, chain.2⟩

/-- At any depth, call permission and caller obligations hold together.
The native effect premise concerns the callee's postcondition only. -/
theorem reached_call (checked : check p = true) (safe : Admitted p b)
    (effects : NativeSound native) (scope : InScope p b m) (typed : Typed p m)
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

/- A context-correct call can still cross into a trusted body. Changing only
the callee tier leaves the source program and its context checks unchanged. -/
private def task : ContextTyping.State := ⟨.task, true, false, [], []⟩

private def pair : Program :=
  ⟨[], [⟨task, task, 0, false, false⟩, ⟨task, task, 2, false, false⟩],
    [⟨0, task, .call 1 1⟩, ⟨0, task, .ret⟩, ⟨1, task, .ret⟩]⟩

private def members (callee : TrustTier) : Boundary :=
  ⟨fun i => if i = 0 then some .verified else some callee, fun _ => none, fun _ => false⟩

example : check pair = true := by decide

example (tier : TrustTier) : Admitted pair (members tier) ↔ tier = .verified := by
  constructor
  · intro safe
    have target := safe (pc := 0) (n := ⟨0, task, .call 1 1⟩)
      (f := ⟨task, task, 2, false, false⟩) rfl rfl rfl rfl
    exact Option.some.inj target.1
  · rintro rfl pc n target resume f lookup _ action called
    have node := lookup_member lookup
    simp only [pair, List.mem_cons, List.not_mem_nil, or_false] at node
    rcases node with rfl | rfl | rfl <;> cases action
    simp [pair] at called
    subst f
    exact ⟨rfl, ⟨⟨1, task, .ret⟩, rfl, rfl⟩⟩

-- A declaration cannot hide a resident primitive's blocking behavior.
example : ¬ Target pair
    ⟨fun _ => none, fun _ => some ⟨false, false, false, true, true⟩, fun _ => false⟩
    0 1 ⟨task, task, 0, true, false⟩ := by simp [Target, Contract.allowed]

-- A primitive name cannot override registration. Register calls also need the native ABI.
example : Contract.allowed ⟨true, false, true, true, false⟩ false = false := by decide
example : Contract.allowed ⟨true, true, false, false, false⟩ false = true := by decide
example : Contract.allowed ⟨true, true, false, false, false⟩ true = false := by decide

/- A local call, an external call and a return preserve control even when
the external step changes the interrupt flag against its declaration. -/
namespace NativeEffects

private def inner : ContextTyping.Function := ⟨task, task, 2, false, false⟩
private def external : ContextTyping.Function := ⟨task, task, 0, true, true⟩
private def first : Node := ⟨0, task, .call 1 1⟩
private def nested : Node := ⟨1, task, .call 2 3⟩
private def last : Node := ⟨1, task, .ret⟩
private def prog : Program :=
  ⟨[], [⟨task, task, 0, false, false⟩, inner, external],
    [first, ⟨0, task, .ret⟩, nested, last]⟩
private def contract : Contract := ⟨true, true, true, false, true⟩
private def boundary : Boundary :=
  ⟨fun i => if i < 2 then some .verified else none,
   fun i => if i = 2 then some contract else none, fun pc => pc == 2⟩
private def start : Machine := ⟨0, task, []⟩

private theorem checked : check prog = true := by decide
private theorem admitted : Admitted prog boundary := by
  intro pc n target resume f lookup _ action called
  have node := lookup_member lookup
  simp only [prog, List.mem_cons, List.not_mem_nil, or_false] at node
  rcases node with rfl | rfl | rfl | rfl <;> cases action
  · have eq : f = inner := Option.some.inj (called.symm.trans rfl)
    subst f
    exact ⟨rfl, nested, rfl, rfl⟩
  · have eq : f = external := Option.some.inj (called.symm.trans rfl)
    subst f
    refine ⟨rfl, contract, rfl, ?_, fun _ => rfl⟩
    simp [Contract.allowed, contract]

private def arbitrary (_ : ContextTyping.Function)
    (_ _ : ContextTyping.State) : Prop := True

private def altered := {task with irqOff := true}
private def resumed : Machine := ⟨3, altered, [⟨1, 1⟩]⟩
private def finalState : Machine := ⟨1, altered, []⟩

private def pushed : Machine := ⟨2, task, [⟨1, 1⟩]⟩
private theorem push : ContextTyping.Step prog arbitrary start pushed :=
  .call (n := first) (f := inner) (target := 1) (resume := 1) rfl rfl rfl rfl
private theorem invoke : ContextTyping.Step prog arbitrary pushed resumed :=
  .nativeCall (n := nested) (f := external) (target := 2) (resume := 3)
    rfl rfl rfl rfl trivial

theorem control_without_typing :
    ∃ (p : Program) (b : Boundary) (m u : Machine)
      (native : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop),
      check p = true ∧ Admitted p b ∧ Typed p m ∧ m.stack = [] ∧
      Located p b m.pc m.stack ∧ ¬ NativeSound native ∧
      ContextTyping.Execution (ContextTyping.Step p native) m u ∧
      Located p b u.pc u.stack ∧ ¬ Typed p u := by
  have entered : Located prog boundary start.pc start.stack := ⟨first, rfl, rfl, trivial⟩
  have prefixRun : ContextTyping.Execution (ContextTyping.Step prog arbitrary) start resumed :=
    .cons push (.cons invoke (.nil _))
  obtain ⟨ret, location⟩ := returns_match checked admitted entered prefixRun (n := last) rfl rfl
  have run : ContextTyping.Execution (ContextTyping.Step prog arbitrary) start finalState :=
    .cons push (.cons invoke (.cons ret (.nil _)))
  refine ⟨prog, boundary, start, finalState, arbitrary, checked, admitted,
    ⟨⟨first, rfl, rfl⟩, by simp [start]⟩, rfl, entered, ?_, run, location, ?_⟩
  · intro sound
    have bad := sound external task altered rfl rfl trivial
    cases bad
  · rintro ⟨⟨n, found, state⟩, _⟩
    have eq : n = ⟨0, task, .ret⟩ := Option.some.inj (found.symm.trans rfl)
    subst n
    cases state

end NativeEffects

end Replacement.EBPFOS.SafeCalls
