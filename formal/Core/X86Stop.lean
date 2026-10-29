import Core.X86TSO

namespace Replacement.X86Stop
open X86TSO

structure State (Address Value : Type) where
  machine : Machine Address Value
  acknowledged : Nat → Bool

/-- Processors are stopped: only natural flushes and the existing locked
acknowledgment execute. This adds no guard to an ordinary function. -/
inductive Step {Address Value} [DecidableEq Address] : State Address Value → Option Unit → State Address Value → Prop where
  | flush (s : State Address Value) (cpu : Nat) (write : Write Address Value) (rest : List (Write Address Value))
      (head : s.machine.buffers cpu = write :: rest) :
      Step s none ⟨⟨put s.machine.memory write.1 write.2, put s.machine.buffers cpu rest⟩, s.acknowledged⟩
  | acknowledge (s : State Address Value) (cpu : Nat) (counter : Address) (value : Value)
      (drained : s.machine.buffers cpu = []) :
      Step s none ⟨{s.machine with memory := put s.machine.memory counter value}, put s.acknowledged cpu true⟩

/-- Each cold acknowledgment is a genuine locked TSO update; only the
controller's ghost acknowledgment bookkeeping is erased. -/
theorem machine_step {Address Value} [DecidableEq Address] {s u event}
    (actual : @Step Address Value _ s event u) :
    ∃ label, X86TSO.Step s.machine label u.machine := by
  cases actual with
  | flush cpu write rest head => exact ⟨none, .flush _ _ _ _ head⟩
  | acknowledge cpu counter value drained => exact ⟨_, .exchange _ _ _ _ drained⟩

def Invariant {Address Value} (s : State Address Value) : Prop :=
  ∀ cpu, s.acknowledged cpu = true → s.machine.buffers cpu = []

theorem preservation {Address Value} [DecidableEq Address] {s u event}
    (inv : @Invariant Address Value s) (actual : Step s event u) : Invariant u := by
  cases actual with
  | flush cpu write rest head =>
    intro other ack
    by_cases same : other = cpu
    · subst other
      rw [inv cpu ack] at head
      cases head
    · simpa [put, same] using inv other ack
  | acknowledge cpu counter value drained =>
    intro other ack
    by_cases same : other = cpu
    · subst other; exact drained
    · exact inv other (by simpa [put, same] using ack)

theorem history {Address Value} [DecidableEq Address] {s u trace}
    (inv : @Invariant Address Value s) (run : Execution Step s trace u) : Invariant u := by
  induction run with
  | nil => exact inv
  | cons first rest ih => exact ih (preservation inv first)

theorem all_drained {Address Value} (s : State Address Value) (participants : List Nat)
    (inv : Invariant s) (all : ∀ cpu ∈ participants, s.acknowledged cpu = true)
    (outside : ∀ cpu, cpu ∉ participants → s.machine.buffers cpu = []) :
    ∀ cpu, s.machine.buffers cpu = [] := by
  intro cpu
  by_cases present : cpu ∈ participants
  · exact inv cpu (all cpu present)
  · exact outside cpu present

end Replacement.X86Stop
