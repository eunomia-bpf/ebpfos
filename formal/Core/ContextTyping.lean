import Std

namespace Replacement.ContextTyping

inductive Kind where
  | task | softirq | hardirq | nmi | boot
  deriving DecidableEq, Repr

inductive ResourceKind where
  | spin | spinIRQ | mutex | rcu | reference | irqSave
  deriving DecidableEq, Repr

structure Resource where
  object : String
  kind : ResourceKind
  deriving DecidableEq

structure State where
  kind : Kind
  sleepable : Bool
  irqOff : Bool
  held : List Bool
  saved : List (Nat × Bool) -- innermost save first
  deriving DecidableEq

def owns (s : State) (token : Nat) : Bool := s.held[token]?.getD false

def resourceIs (rs : List Resource) (token : Nat) (kind : ResourceKind) : Bool :=
  (rs[token]?).any fun r => r.kind == kind

def sameObject (rs : List Resource) (a b : Nat) : Bool :=
  match rs[a]?, rs[b]? with
  | some x, some y => x.object == y.object
  | _, _ => false

def sleepAllowed (rs : List Resource) (s : State) : Bool :=
  (s.kind == .task || s.kind == .boot) && s.sleepable && !s.irqOff &&
  !((rs.zip s.held).any fun (r, held) => held && (r.kind == .spin || r.kind == .spinIRQ || r.kind == .rcu))

def irqProtected (rs : List Resource) (s : State) : Bool :=
  s.irqOff || !((rs.zip s.held).any fun (r, held) => held && r.kind == .spinIRQ)

def validState (rs : List Resource) (s : State) : Bool :=
  s.held.length == rs.length && irqProtected rs s &&
  s.saved.all (fun (token, _) => resourceIs rs token .irqSave && owns s token)

inductive Primitive where
  | acquire (token : Nat) | release (token : Nat) | use (token : Nat)
  | getRef (token parent : Nat)
  | saveIRQ (token : Nat) | restoreIRQ (token : Nat)
  | disableIRQ | enableIRQ | sleep
  | requireIRQ (off : Bool)
  deriving DecidableEq

def basicPermitted (rs : List Resource) (s : State) : Primitive → Bool
  | .acquire t => !owns s t &&
      (resourceIs rs t .spin || resourceIs rs t .spinIRQ || resourceIs rs t .rcu ||
       (resourceIs rs t .mutex && sleepAllowed rs s))
  | .release t => owns s t && !resourceIs rs t .irqSave
  | .use t => owns s t
  | .getRef t parent => resourceIs rs t .reference && resourceIs rs parent .reference &&
      sameObject rs t parent && owns s parent && !owns s t
  | .saveIRQ t => resourceIs rs t .irqSave && !owns s t
  | .restoreIRQ t => resourceIs rs t .irqSave && owns s t &&
      match s.saved with | (top, _) :: _ => top == t | [] => false
  | .disableIRQ | .enableIRQ => true
  | .sleep => sleepAllowed rs s
  | .requireIRQ off => s.irqOff == off

/-- Original actions, with no permission test or contract lookup on their
execution path. The finite certificate proves permitted before each action. -/
def execute (s : State) : Primitive → State
  | .acquire t | .getRef t _ => {s with held := s.held.set t true}
  | .release t => {s with held := s.held.set t false}
  | .use _ | .sleep | .requireIRQ _ => s
  | .saveIRQ t => {s with held := s.held.set t true, irqOff := true,
                          saved := (t, s.irqOff) :: s.saved}
  | .restoreIRQ t => {s with held := s.held.set t false, irqOff := (s.saved.head?.map Prod.snd).getD false, saved := s.saved.drop 1}
  | .disableIRQ => {s with irqOff := true}
  | .enableIRQ => {s with irqOff := false}

/-- Check the state after each original action, so temporarily enabling IRQs
under an IRQ-shared lock cannot hide inside an otherwise balanced block. -/
def permitted (rs : List Resource) (s : State) (op : Primitive) : Bool :=
  basicPermitted rs s op && validState rs (execute s op)

/-- An erased source assertion requires the actual IRQ state and supplies
no new permission or state transfer. Source capture is a separate premise. -/
theorem irq_requirement_preserves_state (s : State) (off : Bool) :
    execute s (.requireIRQ off) = s := rfl

theorem permitted_irq_requirement {rs : List Resource} {s : State} {off : Bool}
    (allowed : permitted rs s (.requireIRQ off) = true) : s.irqOff = off := by
  simpa [basicPermitted] using (Bool.and_eq_true_iff.mp allowed).1

structure Function where
  before : State
  after : State
  entry : Nat
  external : Bool
  maySleep : Bool

/-- A capability present at both boundaries names the same protected scope.
Releasing it and creating another one does not preserve an inherited token. -/
def inherited (f : Function) (s : State) : Bool :=
  ((f.before.held.zip f.after.held).zip s.held).all fun ((before, after), now) =>
    !(before && after) || now

inductive Action where
  | primitive (operation : Primitive) (next : Nat)
  | branch (next : List Nat)
  | call (callee resume : Nat)
  | ret

structure Node where
  owner : Nat
  before : State
  action : Action

structure Program where
  resources : List Resource
  functions : List Function
  nodes : List Node

def continues (p : Program) (owner next : Nat) (state : State) : Bool :=
  (p.nodes[next]?).any fun n => n.owner == owner && n.before == state

def functionOK (p : Program) (f : Function) : Bool :=
  validState p.resources f.before && validState p.resources f.after &&
  f.before.kind == f.after.kind && f.before.sleepable == f.after.sleepable &&
  (if f.external then (!f.maySleep || sleepAllowed p.resources f.before)
   else (p.nodes[f.entry]?).any fun n => n.before == f.before)

def nodeOK (p : Program) (n : Node) : Bool :=
  validState p.resources n.before &&
  match p.functions[n.owner]? with
  | none => false
  | some owner =>
    n.before.kind == owner.before.kind && n.before.sleepable == owner.before.sleepable &&
    inherited owner n.before &&
    match n.action with
    | .primitive op next => permitted p.resources n.before op &&
        continues p n.owner next (execute n.before op)
    | .branch next => !next.isEmpty && next.all (fun pc => continues p n.owner pc n.before)
    | .call callee resume =>
      (p.functions[callee]?).any fun f =>
        n.before == f.before && continues p n.owner resume f.after
    | .ret => n.before == owner.after

/-- A flattened form of the C block certificate: every source instruction
point has the state computed from its block's annotation and preceding ops.
All source CFG edges and call variants must be covered. -/
def check (p : Program) : Bool :=
  p.functions.all (functionOK p) && p.nodes.all (nodeOK p)

theorem lookup_member {α : Type} {xs : List α} {index : Nat} {x : α}
    (h : xs[index]? = some x) : x ∈ xs := by
  induction xs generalizing index with
  | nil => simp at h
  | cons a rest ih =>
    cases index with
    | zero => simp at h; subst x; simp
    | succ i => exact List.mem_cons_of_mem a (ih (by simpa using h))

theorem checked_node {p : Program} (checked : check p = true)
    {pc : Nat} {n : Node} (lookup : p.nodes[pc]? = some n) : nodeOK p n = true :=
  List.all_eq_true.mp (Bool.and_eq_true_iff.mp checked).2 n (lookup_member lookup)

theorem checked_function {p : Program} (checked : check p = true)
    {id : Nat} {f : Function} (lookup : p.functions[id]? = some f) : functionOK p f = true :=
  List.all_eq_true.mp (Bool.and_eq_true_iff.mp checked).1 f (lookup_member lookup)

structure Frame where
  callee : Nat
  resume : Nat

structure Machine where
  pc : Nat
  state : State
  stack : List Frame

def FrameTyped (p : Program) (frame : Frame) : Prop :=
  ∃ f n, p.functions[frame.callee]? = some f ∧ p.nodes[frame.resume]? = some n ∧ n.before = f.after

def Typed (p : Program) (m : Machine) : Prop :=
  (∃ n, p.nodes[m.pc]? = some n ∧ m.state = n.before) ∧
  ∀ frame ∈ m.stack, FrameTyped p frame

/-- Native effects are supplied by the original owner, or a separately
checked source body. This is a trust premise, not a verifier promotion. -/
def NativeSound (native : Function → State → State → Prop) : Prop :=
  ∀ f s u, f.external = true → s = f.before → native f s u → u = f.after

inductive Step (p : Program) (native : Function → State → State → Prop) : Machine → Machine → Prop where
  | primitive {m n op next} : p.nodes[m.pc]? = some n → n.action = .primitive op next →
      Step p native m ⟨next, execute m.state op, m.stack⟩
  | branch {m n next pc} : p.nodes[m.pc]? = some n → n.action = .branch next → pc ∈ next →
      Step p native m ⟨pc, m.state, m.stack⟩
  | call {m n target resume f} : p.nodes[m.pc]? = some n → n.action = .call target resume →
      p.functions[target]? = some f → f.external = false →
      Step p native m ⟨f.entry, m.state, ⟨target, resume⟩ :: m.stack⟩
  | nativeCall {m n target resume f u} : p.nodes[m.pc]? = some n → n.action = .call target resume →
      p.functions[target]? = some f → f.external = true → native f m.state u →
      Step p native m ⟨resume, u, m.stack⟩
  | ret {pc s frame rest n} : p.nodes[pc]? = some n → n.action = .ret → n.owner = frame.callee →
      Step p native ⟨pc, s, frame :: rest⟩ ⟨frame.resume, s, rest⟩

theorem continues_sound {p : Program} {owner pc : Nat} {s : State}
    (h : continues p owner pc s = true) : ∃ n, p.nodes[pc]? = some n ∧ n.before = s := by
  unfold continues at h
  cases lookup : p.nodes[pc]? with
  | none => simp [lookup] at h
  | some n =>
    have parts : n.owner = owner ∧ n.before = s := by simpa [lookup] using h
    exact ⟨n, rfl, parts.2⟩

theorem node_action {p : Program} {n : Node} (h : nodeOK p n = true) :
    ∃ owner, p.functions[n.owner]? = some owner ∧
      (match n.action with
       | .primitive op next => permitted p.resources n.before op && continues p n.owner next (execute n.before op)
       | .branch next => !next.isEmpty && next.all (fun pc => continues p n.owner pc n.before)
       | .call target resume => (p.functions[target]?).any fun f => n.before == f.before && continues p n.owner resume f.after
       | .ret => n.before == owner.after) = true := by
  unfold nodeOK at h
  cases lookup : p.functions[n.owner]? with
  | none => simp [lookup] at h
  | some owner =>
    simp only [lookup, Bool.and_eq_true] at h
    exact ⟨owner, rfl, h.2.2⟩

theorem call_facts {p : Program} {n : Node} {target resume : Nat} {f : Function}
    (ok : nodeOK p n = true) (action : n.action = .call target resume)
    (callee : p.functions[target]? = some f) :
    n.before = f.before ∧ continues p n.owner resume f.after = true := by
  obtain ⟨owner, _, allowed⟩ := node_action ok
  simpa [action, callee] using allowed

theorem checked_step {p : Program} (checked : check p = true)
    {native : Function → State → State → Prop} (trusted : NativeSound native)
    {m u : Machine} (typed : Typed p m) (step : Step p native m u) : Typed p u := by
  rcases typed with ⟨⟨n, nodeLookup, state⟩, stack⟩
  cases step with
  | primitive found action =>
    have same : _ := Option.some.inj (nodeLookup.symm.trans found); subst n
    obtain ⟨owner, _, allowed⟩ := node_action (checked_node checked found)
    obtain ⟨nextNode, lookup, before⟩ := continues_sound (Bool.and_eq_true_iff.mp (by simpa only [action] using allowed)).2
    exact ⟨⟨nextNode, lookup, by simpa [state] using before.symm⟩, stack⟩
  | branch found action member =>
    have same : _ := Option.some.inj (nodeLookup.symm.trans found); subst n
    obtain ⟨owner, _, allowed⟩ := node_action (checked_node checked found)
    have all := (Bool.and_eq_true_iff.mp (by simpa only [action] using allowed)).2
    obtain ⟨nextNode, lookup, before⟩ := continues_sound (List.all_eq_true.mp all _ member)
    exact ⟨⟨nextNode, lookup, state.trans before.symm⟩, stack⟩
  | @call m current target resume f found action callee external =>
    have same : _ := Option.some.inj (nodeLookup.symm.trans found); subst n
    obtain ⟨entry, continuation⟩ := call_facts (checked_node checked found) action callee
    have valid := checked_function checked callee
    have start : (p.nodes[f.entry]?).any (fun n => n.before == f.before) = true := by
      simpa [functionOK, external] using (Bool.and_eq_true_iff.mp valid).2
    cases lookup : p.nodes[f.entry]? with
    | none => simp [lookup] at start
    | some first =>
      have before : first.before = f.before := by simpa [lookup] using start
      obtain ⟨returnNode, returned, agreement⟩ := continues_sound continuation
      refine ⟨⟨first, lookup, state.trans (entry.trans before.symm)⟩, ?_⟩
      intro frame member
      rcases List.mem_cons.mp member with rfl | tail
      · exact ⟨f, returnNode, callee, returned, agreement⟩
      · exact stack frame tail
  | nativeCall found action callee external executed =>
    have same : _ := Option.some.inj (nodeLookup.symm.trans found); subst n
    obtain ⟨entry, continuation⟩ := call_facts (checked_node checked found) action callee
    obtain ⟨returnNode, lookup, agreement⟩ := continues_sound continuation
    exact ⟨⟨returnNode, lookup, (trusted _ _ _ external (state.trans entry) executed).trans agreement.symm⟩, stack⟩
  | @ret pc s frame rest current found action owner =>
    have same : _ := Option.some.inj (nodeLookup.symm.trans found); subst n
    obtain ⟨f, lookup, allowed⟩ := node_action (checked_node checked found)
    have exit : current.before = f.after :=
      of_decide_eq_true (by simpa only [action] using allowed)
    obtain ⟨g, returnNode, called, returned, agreement⟩ := stack frame (by simp)
    have sameTarget : p.functions[frame.callee]? = some f := by simpa [owner] using lookup
    have functions : f = g := Option.some.inj (sameTarget.symm.trans called)
    subst g
    exact ⟨⟨returnNode, returned, state.trans (exit.trans agreement.symm)⟩,
      fun next member => stack next (List.mem_cons_of_mem frame member)⟩

inductive Execution (step : Machine → Machine → Prop) : Machine → Machine → Prop where
  | nil (s) : Execution step s s
  | cons {s t u} : step s t → Execution step t u → Execution step s u

theorem checked_execution {p : Program} (checked : check p = true)
    {native : Function → State → State → Prop} (trusted : NativeSound native)
    {m u : Machine} (initial : Typed p m) (run : Execution (Step p native) m u) : Typed p u := by
  induction run with
  | nil => exact initial
  | cons step rest ih => exact ih (checked_step checked trusted initial step)

/-- Every reached original primitive satisfies its lock, IRQ, RCU, reference
and sleeping preconditions. Neither Step nor execute checks these at run time. -/
theorem checked_primitive_obligations {p : Program} (checked : check p = true)
    {m : Machine} (typed : Typed p m) {n : Node} (lookup : p.nodes[m.pc]? = some n)
    {op next} (action : n.action = .primitive op next) : permitted p.resources m.state op = true := by
  obtain ⟨⟨current, found, state⟩, _⟩ := typed
  have same : current = n := Option.some.inj (found.symm.trans lookup); subst current
  obtain ⟨owner, _, allowed⟩ := node_action (checked_node checked lookup)
  simpa [action, state] using (Bool.and_eq_true_iff.mp (by simpa only [action] using allowed)).1

theorem checked_irq_requirement {p : Program} (checked : check p = true)
    {m : Machine} (typed : Typed p m) {n : Node} (lookup : p.nodes[m.pc]? = some n)
    {off next} (action : n.action = .primitive (.requireIRQ off) next) :
    m.state.irqOff = off :=
  permitted_irq_requirement (checked_primitive_obligations checked typed lookup action)

/-- Typed eBPF and Native calls enter with exactly the callee's declared
context and resources, at every nesting depth and along arbitrary CFG paths. -/
theorem checked_calls_respect_context {p : Program} (checked : check p = true)
    {native : Function → State → State → Prop} (trusted : NativeSound native)
    {m u : Machine} (initial : Typed p m) (run : Execution (Step p native) m u)
    {n : Node} {target resume : Nat} {f : Function}
    (lookup : p.nodes[u.pc]? = some n) (action : n.action = .call target resume)
    (callee : p.functions[target]? = some f) : u.state = f.before := by
  obtain ⟨⟨current, found, state⟩, _⟩ := checked_execution checked trusted initial run
  have same : current = n := Option.some.inj (found.symm.trans lookup); subst current
  exact state.trans (call_facts (checked_node checked lookup) action callee).1

theorem sleeping_requires_task_or_ready_boot {rs : List Resource} {s : State}
    (allowed : permitted rs s .sleep = true) :
    (s.kind = .task ∨ s.kind = .boot) ∧ s.sleepable = true ∧ s.irqOff = false := by
  have basic := (Bool.and_eq_true_iff.mp allowed).1
  simp only [basicPermitted, sleepAllowed, Bool.and_eq_true, Bool.or_eq_true, beq_iff_eq,
    Bool.not_eq_true] at basic
  have irq : s.irqOff = false := by
    cases h : s.irqOff <;> simp_all
  exact ⟨basic.1.1.1, basic.1.1.2, irq⟩

theorem checked_native_sleep_entry {p : Program} (checked : check p = true)
    {native : Function → State → State → Prop} (trusted : NativeSound native)
    {m u : Machine} (initial : Typed p m) (run : Execution (Step p native) m u)
    {n : Node} {target resume : Nat} {f : Function}
    (lookup : p.nodes[u.pc]? = some n) (action : n.action = .call target resume)
    (callee : p.functions[target]? = some f) (isNative : f.external = true)
    (sleeping : f.maySleep = true) : sleepAllowed p.resources u.state = true := by
  have entry := checked_calls_respect_context checked trusted initial run lookup action callee
  have ok := checked_function checked callee
  have allowed := (Bool.and_eq_true_iff.mp ok).2
  simpa [functionOK, isNative, sleeping, entry] using allowed

theorem checked_returns_preserve_obligations {p : Program} (checked : check p = true)
    {native : Function → State → State → Prop} (trusted : NativeSound native)
    {m u : Machine} (initial : Typed p m) (run : Execution (Step p native) m u)
    {n : Node} {f : Function} (lookup : p.nodes[u.pc]? = some n)
    (action : n.action = .ret) (function : p.functions[n.owner]? = some f) :
    u.state = f.after := by
  obtain ⟨⟨current, found, state⟩, _⟩ := checked_execution checked trusted initial run
  have same : current = n := Option.some.inj (found.symm.trans lookup)
  subst current
  obtain ⟨owner, declared, allowed⟩ := node_action (checked_node checked lookup)
  have owners : owner = f := Option.some.inj (declared.symm.trans function)
  subst owner
  have post : n.before = f.after := of_decide_eq_true (by simpa only [action] using allowed)
  exact state.trans post

example : sleepAllowed [] ⟨.softirq, true, false, [], []⟩ = false := by decide
example : sleepAllowed [] ⟨.hardirq, true, false, [], []⟩ = false := by decide
example : sleepAllowed [] ⟨.nmi, true, false, [], []⟩ = false := by decide
example : sleepAllowed [] ⟨.boot, false, false, [], []⟩ = false := by decide
example : sleepAllowed [] ⟨.boot, true, false, [], []⟩ = true := by decide
example : sleepAllowed [⟨"lock", .spin⟩] ⟨.task, true, false, [true], []⟩ = false := by decide
example : sleepAllowed [⟨"rcu", .rcu⟩] ⟨.task, true, false, [true], []⟩ = false := by decide
example : sleepAllowed [⟨"file", .reference⟩] ⟨.task, true, false, [true], []⟩ = true := by decide

theorem checked_irq_shared_exclusion {p : Program} (checked : check p = true)
    {m : Machine} (typed : Typed p m) : irqProtected p.resources m.state = true := by
  obtain ⟨⟨n, lookup, state⟩, _⟩ := typed
  have ok := (Bool.and_eq_true_iff.mp (checked_node checked lookup)).1
  have valid := (Bool.and_eq_true_iff.mp ok).1
  exact state ▸ (Bool.and_eq_true_iff.mp valid).2

theorem checked_inherited_token_continuity {p : Program} (checked : check p = true)
    {m : Machine} (typed : Typed p m) {n : Node} {f : Function}
    (lookup : p.nodes[m.pc]? = some n) (owner : p.functions[n.owner]? = some f) :
    inherited f m.state = true := by
  obtain ⟨⟨current, found, state⟩, _⟩ := typed
  have same : current = n := Option.some.inj (found.symm.trans lookup)
  subst current
  have ok := checked_node checked lookup
  unfold nodeOK at ok
  simp only [owner, Bool.and_eq_true] at ok
  simpa [state] using ok.2.1.2

example : permitted [⟨"guard", .spinIRQ⟩] ⟨.task, true, true, [true], []⟩ .enableIRQ = false := by decide
example : permitted [⟨"guard", .spinIRQ⟩] ⟨.task, true, false, [false], []⟩ (.acquire 0) = false := by decide

end Replacement.ContextTyping
