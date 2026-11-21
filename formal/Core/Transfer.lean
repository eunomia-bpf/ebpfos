import Core.Layout

namespace Replacement

/-- A representation may contain new private fields. Only decode/encode
is required to be a left inverse, so field addition is not forced to be a
bijection on all physical state. -/
structure Representation (Concrete : Type) (Abstract : Type) where
  decode : Concrete → Abstract
  encode : Abstract → Concrete
  preserves : ∀ a, decode (encode a) = a

def transfer {A Old New : Type} (old : Representation Old A) (new : Representation New A)
    (state : Old) : New := new.encode (old.decode state)

theorem transfer_preserves_state {A Old New : Type}
    (old : Representation Old A) (new : Representation New A) (state : Old) :
    new.decode (transfer old new state) = old.decode state := new.preserves _

/-- One-step behavioral refinement, to be discharged for actual compiled
commands. Merely proving equal retained fields does not supply this witness. -/
structure ForwardSimulation {A B E : Type} (source : A → Option E → A → Prop)
    (target : B → Option E → B → Prop) where
  relates : A → B → Prop
  step : ∀ a b e a', relates a b → source a e a' →
    ∃ b', target b e b' ∧ relates a' b'

theorem transfer_trace {A B E : Type} {source : A → Option E → A → Prop}
    {target : B → Option E → B → Prop} (simulation : ForwardSimulation source target)
    {a a' b trace} (initial : simulation.relates a b)
    (run : Execution source a trace a') :
    ∃ b', Execution target b trace b' ∧ simulation.relates a' b' := by
  induction run generalizing b with
  | nil => exact ⟨b, .nil _, initial⟩
  | cons first rest ih =>
    obtain ⟨mid, hstep, related⟩ := simulation.step _ _ _ _ initial first
    obtain ⟨final, hrest, hfinal⟩ := ih related
    exact ⟨final, .cons hstep hrest, hfinal⟩

/-- Adding one field with a declared default; retained memory is unchanged. -/
def oldRepresentation : Representation Heap Heap := ⟨id, id, fun _ => rfl⟩
def addedField (default : Nat) : Representation (Heap × Nat) Heap :=
  ⟨Prod.fst, fun h => (h, default), fun _ => rfl⟩

theorem added_field_default (default : Nat) (h : Heap) :
    transfer oldRepresentation (addedField default) h = (h, default) := rfl

inductive MemoryStep : Heap → Option (Command × Nat) → Heap → Prop where
  | command (h : Heap) (c : Command) : MemoryStep h (some (c, (execute c h).2)) (execute c h).1

/-- The new representation runs the same direct commands on retained memory;
its extra field remains private to its new implementation. -/
inductive ExtendedMemoryStep : (Heap × Nat) → Option (Command × Nat) → (Heap × Nat) → Prop where
  | command (h : Heap) (extra : Nat) (c : Command) :
      ExtendedMemoryStep (h, extra) (some (c, (execute c h).2)) ((execute c h).1, extra)

def added_field_simulation : ForwardSimulation MemoryStep ExtendedMemoryStep where
  relates := fun old new => old = new.1
  step := by
    intro old new event next related step
    cases new with
    | mk h extra =>
      dsimp at related
      subst old
      cases step with
      | command c => exact ⟨((execute c h).1, extra), .command h extra c, rfl⟩

/-- State transfer and future execution, not only initial byte agreement. -/
theorem added_field_history (default : Nat) {h h' : Heap} {trace : List (Command × Nat)}
    (run : Execution MemoryStep h trace h') :
    ∃ new, Execution ExtendedMemoryStep (transfer oldRepresentation (addedField default) h) trace new ∧
      new.1 = h' := by
  obtain ⟨new, execution, related⟩ := transfer_trace added_field_simulation (b := (h, default)) rfl run
  exact ⟨new, execution, related.symm⟩

/-- Interface for the code that actually executes. This record does not assert
that a particular verifier/JIT/translation validator is sound: an eBPFOS
instance must supply those certificates rather than treating load success as
an arbitrary refinement proof. -/
structure ExecutionBridge {Machine Model Event : Type}
    (machineStep : Machine → Option Event → Machine → Prop)
    (modelStep : Model → Option Event → Model → Prop) where
  decode : Machine → Model
  simulation : ∀ s event u, machineStep s event u → modelStep (decode s) event (decode u)
  memorySafe : Machine → Prop
  safeStep : ∀ s event u, memorySafe s → machineStep s event u → memorySafe u

/-- End-to-end trace transport from real machine steps under an explicit
compiler/verifier certificate. The certificate's discharge is instance work. -/
theorem bridge_execution {Machine Model Event : Type}
    {machineStep : Machine → Option Event → Machine → Prop}
    {modelStep : Model → Option Event → Model → Prop}
    (bridge : ExecutionBridge machineStep modelStep) {s u trace}
    (initial : bridge.memorySafe s) (run : Execution machineStep s trace u) :
    Execution modelStep (bridge.decode s) trace (bridge.decode u) ∧ bridge.memorySafe u := by
  induction run with
  | nil => exact ⟨.nil _, initial⟩
  | cons first rest ih =>
    have tail := ih (bridge.safeStep _ _ _ initial first)
    exact ⟨.cons (bridge.simulation _ _ _ first) tail.1, tail.2⟩

/-- JIT instructions need not retire one model instruction each. A silent
microstep may decode to an unchanged model state, while a retirement may take
several silent model steps. The observable event and its value stay exact.
This is an interface for supplied proofs, not a claim about any compiler. -/
structure RetirementBridge {Machine Model Event : Type}
    (machineStep : Machine → Option Event → Machine → Prop)
    (modelStep : Model → Option Event → Model → Prop) where
  decode : Machine → Model
  simulation : ∀ s event u, machineStep s event u →
    Execution modelStep (decode s) event.toList (decode u)
  memorySafe : Machine → Prop
  safeStep : ∀ s event u, memorySafe s → machineStep s event u → memorySafe u

def ExecutionBridge.retirement {Machine Model Event : Type}
    {machineStep : Machine → Option Event → Machine → Prop}
    {modelStep : Model → Option Event → Model → Prop} (bridge : ExecutionBridge machineStep modelStep) :
    RetirementBridge machineStep modelStep where
  decode := bridge.decode
  simulation := by
    intro s event u actual
    simpa using Execution.cons (bridge.simulation s event u actual) (Execution.nil _)
  memorySafe := bridge.memorySafe
  safeStep := bridge.safeStep

theorem retirement_trace {Machine Model Event : Type}
    {machineStep : Machine → Option Event → Machine → Prop}
    {modelStep : Model → Option Event → Model → Prop}
    (bridge : RetirementBridge machineStep modelStep) {s u trace}
    (run : Execution machineStep s trace u) : Execution modelStep (bridge.decode s) trace (bridge.decode u) := by
  induction run with
  | nil => exact .nil _
  | cons first _ ih => exact (bridge.simulation _ _ _ first).append ih

theorem retirement_execution {Machine Model Event : Type}
    {machineStep : Machine → Option Event → Machine → Prop}
    {modelStep : Model → Option Event → Model → Prop}
    (bridge : RetirementBridge machineStep modelStep) {s u trace}
    (initial : bridge.memorySafe s) (run : Execution machineStep s trace u) :
    Execution modelStep (bridge.decode s) trace (bridge.decode u) ∧ bridge.memorySafe u := by
  refine ⟨retirement_trace bridge run, ?_⟩
  induction run with
  | nil => exact initial
  | cons first _ ih => exact ih (bridge.safeStep _ _ _ initial first)

/-- Reuse the same finite retirement witnesses across native -> eBPF -> model.
Both safety contracts remain in the resulting initial/final condition. -/
def RetirementBridge.compose {Native Compiled Model Event : Type}
    {nativeStep : Native → Option Event → Native → Prop}
    {compiledStep : Compiled → Option Event → Compiled → Prop}
    {modelStep : Model → Option Event → Model → Prop}
    (jit : RetirementBridge nativeStep compiledStep) (compiler : RetirementBridge compiledStep modelStep) :
    RetirementBridge nativeStep modelStep where
  decode := fun s => compiler.decode (jit.decode s)
  simulation := fun _ _ _ actual => retirement_trace compiler (jit.simulation _ _ _ actual)
  memorySafe := fun s => jit.memorySafe s ∧ compiler.memorySafe (jit.decode s)
  safeStep := by
    intro s event u safe actual
    exact ⟨jit.safeStep _ _ _ safe.1 actual,
      (retirement_execution compiler safe.2 (jit.simulation _ _ _ actual)).2⟩

end Replacement

namespace Replacement

/-- New private fields may change internally while the retained interface
continues to have exactly the old abstract history. -/
inductive PrivateFieldStep : (Heap × Nat) → Option (Command × Nat) → (Heap × Nat) → Prop where
  | command (h : Heap) (extra : Nat) (c : Command) :
      PrivateFieldStep (h, extra) (some (c, (execute c h).2)) ((execute c h).1, extra)
  | privateUpdate (h : Heap) (old new : Nat) : PrivateFieldStep (h, old) none (h, new)

inductive AbstractMemoryStep : Heap → Option (Command × Nat) → Heap → Prop where
  | command (h : Heap) (c : Command) : AbstractMemoryStep h (some (c, (execute c h).2)) (execute c h).1
  | idle (h : Heap) : AbstractMemoryStep h none h

def private_field_projection : ForwardSimulation PrivateFieldStep AbstractMemoryStep where
  relates := fun concrete abstractState => concrete.1 = abstractState
  step := by
    intro concrete abstractState event next related step
    cases concrete with
    | mk h extra =>
      dsimp at related
      subst abstractState
      cases step with
      | command => exact ⟨_, .command _ _, rfl⟩
      | privateUpdate => exact ⟨h, .idle h, rfl⟩

/-- This direction permits arbitrary private-field updates in the new code;
it is behavioral refinement, rather than just equal bytes after migration. -/
theorem private_field_history {default : Nat} {h : Heap} {final : Heap × Nat} {trace : List (Command × Nat)}
    (run : Execution PrivateFieldStep (transfer oldRepresentation (addedField default) h) trace final) :
    Execution AbstractMemoryStep h trace final.1 := by
  obtain ⟨abstractState, history, related⟩ := transfer_trace private_field_projection
    (a := transfer oldRepresentation (addedField default) h) (a' := final) (b := h) rfl run
  change final.1 = abstractState at related
  simpa only [← related] using history

end Replacement
