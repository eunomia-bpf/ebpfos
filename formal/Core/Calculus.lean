import Std

/-! A shared-memory calculus of scoped live replacement. All bookkeeping below
is mathematical state, not a proposal for instrumentation of ordinary calls. -/
namespace Replacement

abbrev ComponentId := Nat
abbrev VersionId := Nat
abbrev Entry := Nat
abbrev Address := Nat
abbrev ThreadId := Nat
abbrev Heap := Address → Nat

/-- Observation/ownership domains, not intrinsic attachments of versions.
`policy` covers domains chosen by arbitrary operation-context rules. -/
inductive Scope where
  | global
  | process (id : Nat)
  | object (id : Nat)
  | policy (id : Nat)
  deriving DecidableEq, Repr

structure Key where
  scope : Scope
  entry : Entry
  deriving DecidableEq, Repr

/-- Unbound code identity: no task, object or scope is part of a version. -/
structure Provider where
  component : ComponentId
  version : VersionId
  deriving DecidableEq, Repr

abbrev Bindings := Key → Option Provider

structure Component where
  id : ComponentId
  dependencies : List Entry
  provides : List Entry
  owned : Address → Prop

structure Version where
  provider : Provider
  component : Component
  layout : Nat

/-- One finite link transaction. An inverse is the old value at each write. -/
structure Edit where
  key : Key
  value : Option Provider

abbrev Patch := List Edit

def put {α β : Type} [DecidableEq α] (f : α → β) (k : α) (v : β) : α → β :=
  fun a => if a = k then v else f a

def applyPatch : Patch → Bindings → Bindings
  | [], b => b
  | e :: es, b => applyPatch es (put b e.key e.value)

def undoPatch : Patch → Bindings → Bindings → Bindings
  | [], _, current => current
  | e :: es, before, current =>
    put (undoPatch es (put before e.key e.value) current) e.key (before e.key)

def touches (p : Patch) (k : Key) : Prop := ∃ e ∈ p, e.key = k

structure Transaction where
  scope : Scope
  dependencies : List Entry
  captured : Bindings
  writes : Patch

inductive Boundary where
  | syscall | objectCall | interrupt
  deriving DecidableEq, Repr

structure Operation where
  scope : Scope
  boundary : Boundary
  entries : List Entry
  snapshot : Bindings
  localState : Nat

inductive Command where
  | read (address : Address)
  | write (address : Address) (value : Nat)
  | emit (value : Nat)
  | pure
  deriving DecidableEq, Repr

/-- Raw memory access; no context, lookup, permission test or mediation. -/
def execute (c : Command) (h : Heap) : Heap × Nat :=
  match c with
  | .read a => (h, h a)
  | .write a v => (put h a v, v)
  | .emit v => (h, v)
  | .pure => (h, 0)

/-- Arbitrary component control flow, including choice based on a read result.
Arguments are provider, source function/entry, old local state, command, result, new local state. -/
abbrev Body := Provider → Entry → Nat → Command → Nat → Nat → Prop

structure State where
  bindings : Bindings
  heap : Heap
  threads : ThreadId → Option Operation
  resident : Provider → Prop

inductive Event where
  | begin (thread : ThreadId) (scope : Scope) (boundary : Boundary)
  | action (thread : ThreadId) (scope : Scope) (entry : Entry)
      (provider : Provider) (command : Command) (result : Nat)
  | finish (thread : ThreadId) (scope : Scope)
  deriving DecidableEq, Repr

/-- The two machines differ only in how an action resolves its provider. -/
inductive Mode where
  | live | fixed

def resolve (m : Mode) (s : State) (o : Operation) (e : Entry) : Option Provider :=
  match m with
  | .live => s.bindings ⟨o.scope, e⟩
  | .fixed => o.snapshot ⟨o.scope, e⟩

/-- Unrestricted dynamics. Static admissibility is stated separately. A
publish represents the atomic publication of a prepared multi-entry journal. -/
inductive Step (body : Body) (mode : Mode) : State → Option Event → State → Prop where
  | begin (s : State) (t : ThreadId) (sc : Scope) (kind : Boundary)
      (entries : List Entry) (idle : s.threads t = none) :
      Step body mode s (some (.begin t sc kind))
        { s with threads := put s.threads t (some ⟨sc, kind, entries, s.bindings, 0⟩) }
  | action (s : State) (t : ThreadId) (o : Operation) (e : Entry)
      (p : Provider) (c : Command) (next : Nat)
      (active : s.threads t = some o) (declared : e ∈ o.entries)
      (bound : resolve mode s o e = some p)
      (run : body p e o.localState c (execute c s.heap).2 next) :
      Step body mode s
        (some (.action t o.scope e p c (execute c s.heap).2))
        { s with heap := (execute c s.heap).1, threads := put s.threads t (some { o with localState := next }) }
  | finish (s : State) (t : ThreadId) (o : Operation)
      (active : s.threads t = some o) :
      Step body mode s (some (.finish t o.scope))
        { s with threads := put s.threads t none }
  | publish (s : State) (tx : Transaction) :
      Step body mode s none { s with bindings := applyPatch tx.writes s.bindings }
  | load (s : State) (p : Provider) :
      Step body mode s none { s with resident := fun q => s.resident q ∨ q = p }
  | retire (s : State) (p : Provider) :
      Step body mode s none { s with resident := fun q => s.resident q ∧ q ≠ p }

/-- Finite prefixes of arbitrary thread interleavings, with silent link steps. -/
inductive Execution {S E : Type} (step : S → Option E → S → Prop) :
    S → List E → S → Prop where
  | nil (s) : Execution step s [] s
  | cons {s u v a tr} : step s a u → Execution step u tr v →
      Execution step s (a.toList ++ tr) v

theorem Execution.append {S E : Type} {step : S → Option E → S → Prop} {s mid u first second}
    (left : Execution step s first mid) (right : Execution step mid second u) :
    Execution step s (first ++ second) u := by
  induction left with
  | nil => simpa using right
  | cons head tail ih => simpa [List.append_assoc] using Execution.cons head (ih right)

end Replacement
