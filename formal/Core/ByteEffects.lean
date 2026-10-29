import Core.Bytes
import Core.Resources

namespace Replacement.ByteEffects
open Bytes

/-- Separation of complete four-byte fields, established before execution. -/
def Disjoint (first second : Nat) : Prop := first + 4 ≤ second ∨ second + 4 ≤ first

theorem disjoint_symm {first second : Nat} (separate : Disjoint first second) : Disjoint second first :=
  separate.symm

theorem write_congr_at (before after : Memory) (address point : Nat) (value : Word)
    (same : before point = after point) : write before address value point = write after address value point := by
  simp only [write, put, same]

theorem disjoint_read (memory : Memory) (written observed : Nat) (value : Word)
    (separate : Disjoint written observed) : read (write memory written value) observed = read memory observed := by
  apply read_frame
  intro index small
  apply write_frame
  rcases separate with left | right
  · exact Or.inr (by omega)
  · exact Or.inl (by omega)

/-- The actual byte heaps commute, not merely the final retained value. -/
theorem writes_commute (memory : Memory) (first second : Nat) (one two : Word)
    (separate : Disjoint first second) :
    write (write memory first one) second two = write (write memory second two) first one := by
  funext point
  by_cases outside : point < second ∨ second + 4 ≤ point
  · rw [write_frame _ second point two outside]
    exact (write_congr_at (write memory second two) memory first point one
      (write_frame memory second point two outside)).symm
  · have framed : point < first ∨ first + 4 ≤ point := by
      rcases separate with left | right
      · exact Or.inr (by omega)
      · exact Or.inl (by omega)
    rw [write_frame _ first point one framed]
    exact write_congr_at (write memory first one) memory second point two
      (write_frame memory first point one framed)

/-- Byte-level commands have direct memory effects and ordinary word results. -/
inductive Command where
  | read (address : Nat)
  | write (address : Nat) (value : Word)

def execute : Command → Memory → Memory × Word
  | .read address, memory => (memory, read memory address)
  | .write address value, memory => (write memory address value, value)

/-- Equal final bytes alone are insufficient: both original observations must
also be preserved by the swapped order. -/
def Independent (first second : Command) : Prop := ∀ memory,
  (execute second (execute first memory).1).1 = (execute first (execute second memory).1).1 ∧
  (execute first memory).2 = (execute first (execute second memory).1).2 ∧
  (execute second (execute first memory).1).2 = (execute second memory).2

theorem independent_symm {first second : Command} (independent : Independent first second) :
    Independent second first := by
  intro memory
  obtain ⟨heaps, firstResult, secondResult⟩ := independent memory
  exact ⟨heaps.symm, secondResult.symm, firstResult.symm⟩

theorem reads_independent (first second : Nat) : Independent (.read first) (.read second) := by
  intro memory
  exact ⟨rfl, rfl, rfl⟩

theorem read_write_independent (observed written : Nat) (value : Word)
    (separate : Disjoint written observed) : Independent (.read observed) (.write written value) := by
  intro memory
  exact ⟨rfl, (disjoint_read memory written observed value separate).symm, rfl⟩

theorem writes_independent (first second : Nat) (one two : Word)
    (separate : Disjoint first second) : Independent (.write first one) (.write second two) := by
  intro memory
  exact ⟨writes_commute memory first second one two separate, rfl, rfl⟩

theorem different_same_field_writes_conflict (address : Nat) :
    ¬ Independent (.write address 1) (.write address 2) := by
  intro independent
  have heaps := (independent (fun _ => 0)).1
  have reads := congrArg (fun memory => read memory address) heaps
  simp only [execute, write_read] at reads
  exact (by decide : (2 : Word) ≠ 1) reads

/-- Original write authority must cover every byte; permission on the first
address alone is insufficient. This is proof data, never a runtime guard. -/
theorem write_visible_frame (visible : Nat → Prop) (memory : Memory) (address : Nat) (value : Word)
    (authority : ∀ index, index < 4 → ¬ visible (address + index)) :
    ∀ point, visible point → write memory address value point = memory point := by
  intro point seen
  apply write_frame
  by_cases outside : point < address ∨ address + 4 ≤ point
  · exact outside
  · apply False.elim
    have inside := outside
    have lower : address ≤ point := by omega
    have index : point - address < 4 := by omega
    exact authority (point - address) index (by simpa [Nat.add_sub_of_le lower] using seen)

/-- A byte-level resource instance keeps the actual commands and results in
its trace. Providers may choose any admitted command at each interleaving. -/
def resource (members : Provider → Prop) (allowed : Provider → Command → Prop)
    (retained : Provider → Nat) (expected : Provider → Word) : ResourceSystem Memory (Command × Word) where
  live := members
  invariant := fun p memory => read memory (retained p) = expected p
  behavior := fun p before event after => ∃ command, allowed p command ∧
    event = some (command, (execute command before).2) ∧ after = (execute command before).1

/-- The writer proves separation from each admitted peer's retained field.
This is a finite or semantic static family contract, not a call-path test. -/
def Separated (members : Provider → Prop) (allowed : Provider → Command → Prop)
    (retained : Provider → Nat) : Prop := ∀ p, members p → ∀ command, allowed p command →
    ∀ q, members q → match command with
      | .read _ => True
      | .write address _ => Disjoint address (retained q)

theorem resource_read_preserved {members allowed retained expected p before event after}
    (separate : Separated members allowed retained) (live : members p)
    (action : (resource members allowed retained expected).behavior p before event after)
    (q : Provider) (peer : members q) : read after (retained q) = read before (retained q) := by
  obtain ⟨command, admitted, _, rfl⟩ := action
  cases command with
  | read address => rfl
  | write address value => exact disjoint_read before address (retained q) value (separate p live _ admitted q peer)

theorem resource_certificates {members allowed retained expected}
    (separate : Separated members allowed retained) :
    ResourceLocalCertificates (resource members allowed retained expected) := by
  constructor
  · intro p live before event after accepted action
    exact (resource_read_preserved separate live action p live).trans accepted
  · intro p q live peer different before event after own accepted action
    exact (resource_read_preserved separate live action q peer).trans accepted

theorem version_composition {members allowed retained expected before after trace}
    (separate : Separated members allowed retained)
    (initial : ResourceAccepted (resource members allowed retained expected) before)
    (run : Execution (ResourceStep (resource members allowed retained expected)) before trace after) :
    ∀ p, members p → read after (retained p) = expected p :=
  resource_composition _ (resource_certificates separate) initial run

/-- Each stored field is statically separate from the retained field. Stores
remain direct; the relation records their discharged effect contract. -/
inductive Step (retained : Nat) : Memory → Option (Nat × Word) → Memory → Prop where
  | store (memory : Memory) (address : Nat) (value : Word)
      (separate : Disjoint address retained) : Step retained memory (some (address, value)) (write memory address value)

theorem protected_step {retained : Nat} {before after : Memory} {event}
    (step : Step retained before event after) : read after retained = read before retained := by
  cases step with
  | store address value separate => exact disjoint_read _ address retained value separate

theorem protected_history {retained : Nat} {before after : Memory} {trace}
    (run : Execution (Step retained) before trace after) : read after retained = read before retained := by
  induction run with
  | nil => rfl
  | cons first rest ih => exact ih.trans (protected_step first)

theorem protected_infinite (retained : Nat) (states : Nat → Memory) (events : Nat → Option (Nat × Word))
    (run : ∀ n, Step retained (states n) (events n) (states (n + 1))) :
    ∀ n, read (states n) retained = read (states 0) retained := by
  intro n
  induction n with
  | zero => rfl
  | succ n ih => exact (protected_step (run n)).trans ih

/-- A partial overlap is not separation, even if the starting addresses differ. -/
theorem unequal_starts_are_insufficient : ¬ Disjoint 0 1 := by
  simp [Disjoint]

theorem overlapping_write_changes_read :
    read (write (fun _ => 0) 1 1) 0 ≠ read (fun _ => 0) 0 := by decide

end Replacement.ByteEffects
