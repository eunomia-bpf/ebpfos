import Core.X86TSO

namespace Replacement.TSOPublication
open X86TSO

/-- Cold preparation and natural buffer flushes may interleave in any order.
Other CPUs are parked; their locked acknowledgments drain their stores first. -/
structure State (Address Value : Type) where
  machine : Machine Address Value
  remaining : List (Write Address Value)

inductive Step {Address Value} [DecidableEq Address] (leader : Nat) : State Address Value → Option (X86TSO.Event Address Value) → State Address Value → Prop where
  | issue (s : State Address Value) (write : Write Address Value) (rest : List (Write Address Value))
      (pending : s.remaining = write :: rest) :
      Step leader s (some (.store leader write.1 write.2)) ⟨enqueue s.machine leader write, rest⟩
  | flush (s : State Address Value) (write : Write Address Value) (rest : List (Write Address Value))
      (head : s.machine.buffers leader = write :: rest) :
      Step leader s none ⟨⟨put s.machine.memory write.1 write.2, put s.machine.buffers leader rest⟩, s.remaining⟩
  | observe (s : State Address Value) (cpu : Nat) (address : Address) :
      Step leader s (some (.load cpu address (read s.machine cpu address))) s

theorem machine_step {Address Value} [DecidableEq Address] {leader s u event}
    (actual : @Step Address Value _ leader s event u) : X86TSO.Step s.machine event u.machine := by
  cases actual with
  | issue write rest remaining => exact .store _ _ _ _
  | flush write rest head => exact .flush _ _ _ _ head
  | observe cpu address => exact .load _ _ _

theorem machine_history {Address Value} [DecidableEq Address] {leader s u trace}
    (run : Execution (@Step Address Value _ leader) s trace u) :
    Execution X86TSO.Step s.machine trace u.machine := by
  induction run with
  | nil => exact .nil _
  | cons first rest ih => exact .cons (machine_step first) ih

def Invariant {Address Value} [DecidableEq Address] (leader : Nat) (initial : Address → Value)
    (full : List (Write Address Value)) (s : State Address Value) : Prop :=
  (∃ emitted, full = emitted ++ s.machine.buffers leader ++ s.remaining ∧ s.machine.memory = applyWrites emitted initial) ∧
  ∀ cpu, cpu ≠ leader → s.machine.buffers cpu = []

theorem initial {Address Value} [DecidableEq Address] (leader : Nat) (memory : Address → Value) (full : List (Write Address Value)) :
    Invariant leader memory full ⟨⟨memory, fun _ => []⟩, full⟩ := by
  exact ⟨⟨[], rfl, rfl⟩, fun _ _ => rfl⟩

theorem initial_drained {Address Value} [DecidableEq Address] (leader : Nat)
    (machine : Machine Address Value) (full : List (Write Address Value))
    (drained : ∀ cpu, machine.buffers cpu = []) :
    Invariant leader machine.memory full ⟨machine, full⟩ := by
  refine ⟨⟨[], ?_, rfl⟩, fun cpu _ => drained cpu⟩
  simp [drained]

theorem preservation {Address Value} [DecidableEq Address] {leader initial full s u event}
    (inv : @Invariant Address Value _ leader initial full s) (step : Step leader s event u) : Invariant leader initial full u := by
  obtain ⟨⟨emitted, split, memory⟩, parked⟩ := inv
  cases step with
  | issue write rest todo =>
    refine ⟨⟨emitted, ?_, memory⟩, ?_⟩
    · simpa only [enqueue, put_same, todo, List.append_assoc, List.cons_append, List.nil_append] using split
    · intro cpu different; simpa [enqueue, put, different] using parked cpu different
  | flush write rest head =>
    refine ⟨⟨emitted ++ [write], ?_, ?_⟩, ?_⟩
    · simpa only [put_same, head, List.append_assoc, List.cons_append, List.nil_append] using split
    · rw [memory, apply_append]; rfl
    · intro cpu different; simpa [put, different] using parked cpu different
  | observe => exact ⟨⟨emitted, split, memory⟩, parked⟩

theorem history {Address Value} [DecidableEq Address] {leader initial full s u trace}
    (inv : @Invariant Address Value _ leader initial full s) (run : Execution (Step leader) s trace u) :
    Invariant leader initial full u := by
  induction run with
  | nil => exact inv
  | cons first rest ih => exact ih (preservation inv first)

/-- A unique final completion marker cannot be observed until all preceding
stores reach global memory. Its initial value differs from the done value. -/
theorem marker_last {Address Value} [DecidableEq Address] (payload : List (Write Address Value))
    (flag : Address) (done : Value) (memory : Address → Value)
    (initial : memory flag ≠ done) (privateFlag : ∀ write ∈ payload, write.1 ≠ flag)
    (emitted suffix : List (Write Address Value))
    (split : payload ++ [(flag, done)] = emitted ++ suffix)
    (seen : applyWrites emitted memory flag = done) : suffix = [] := by
  induction payload generalizing memory emitted with
  | nil =>
    cases emitted with
    | nil => exact False.elim (initial seen)
    | cons first rest =>
      have empty : rest ++ suffix = [] := (List.cons.inj split).2.symm
      exact (List.append_eq_nil_iff.mp empty).2
  | cons first rest ih =>
    cases emitted with
    | nil => exact False.elim (initial seen)
    | cons head tail =>
      have same : first = head := (List.cons.inj split).1
      subst head
      apply ih (put memory first.1 first.2) (by simpa [put, Ne.symm (privateFlag first (by simp))] using initial)
        (fun write included => privateFlag write (List.mem_cons_of_mem first included)) tail
        (List.cons.inj split).2 seen

theorem completion {Address Value} [DecidableEq Address] {leader cpu flag done initial payload s}
    (inv : @Invariant Address Value _ leader initial (payload ++ [(flag, done)]) s)
    (initialFlag : initial flag ≠ done) (privateFlag : ∀ write ∈ payload, write.1 ≠ flag)
    (drained : s.machine.buffers cpu = []) (observed : read s.machine cpu flag = done) :
    s.remaining = [] ∧ s.machine.buffers leader = [] ∧
      s.machine.memory = applyWrites (payload ++ [(flag, done)]) initial := by
  obtain ⟨⟨emitted, split, memory⟩, _parked⟩ := inv
  have visible : applyWrites emitted initial flag = done := by
    rw [empty_read s.machine cpu flag drained, memory] at observed
    exact observed
  have suffix := marker_last payload flag done initial initialFlag privateFlag emitted
    (s.machine.buffers leader ++ s.remaining) (by simpa [List.append_assoc] using split) visible
  obtain ⟨empty, finished⟩ := List.append_eq_nil_iff.mp suffix
  refine ⟨finished, empty, ?_⟩
  have emittedFull : emitted = payload ++ [(flag, done)] := by simpa only [empty, finished, List.append_nil] using split.symm
  rw [emittedFull] at memory
  exact memory

end Replacement.TSOPublication
