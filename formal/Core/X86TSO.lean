import Core.Linearization

namespace Replacement.X86TSO

abbrev Write (Address Value : Type) := Address × Value

structure Machine (Address Value : Type) where
  memory : Address → Value
  buffers : Nat → List (Write Address Value)

def pending {Address Value} [DecidableEq Address] : List (Write Address Value) → Address → Option Value
  | [], _ => none
  | (location, value) :: rest, address =>
      match pending rest address with
      | some newer => some newer
      | none => if location = address then some value else none

def read {Address Value} [DecidableEq Address] (s : Machine Address Value) (cpu : Nat) (address : Address) : Value :=
  (pending (s.buffers cpu) address).getD (s.memory address)

def enqueue {Address Value} (s : Machine Address Value) (cpu : Nat) (write : Write Address Value) : Machine Address Value :=
  {s with buffers := put s.buffers cpu (s.buffers cpu ++ [write])}

def applyWrites {Address Value} [DecidableEq Address] : List (Write Address Value) → (Address → Value) → (Address → Value)
  | [], memory => memory
  | (address, value) :: rest, memory => applyWrites rest (put memory address value)

theorem pending_append {Address Value} [DecidableEq Address] (first second : List (Write Address Value)) (address : Address) :
    pending (first ++ second) address = (pending second address).orElse (fun _ => pending first address) := by
  induction first with
  | nil => cases current : pending second address <;> simp [current, pending, Option.orElse]
  | cons write rest ih =>
    simp only [List.cons_append, pending, ih]
    cases pending second address <;> rfl

theorem read_enqueue_same {Address Value} [DecidableEq Address] (s : Machine Address Value)
    (cpu : Nat) (address : Address) (value : Value) : read (enqueue s cpu (address, value)) cpu address = value := by
  simp [read, enqueue, put, pending_append, pending, Option.orElse]

theorem read_enqueue_other {Address Value} [DecidableEq Address] (s : Machine Address Value)
    (cpu other : Nat) (write : Write Address Value) (address : Address) (different : other ≠ cpu) :
    read (enqueue s cpu write) other address = read s other address := by simp [read, enqueue, put, different]

theorem applyWrites_at {Address Value} [DecidableEq Address] (writes : List (Write Address Value))
    (memory : Address → Value) (address : Address) :
    applyWrites writes memory address = (pending writes address).getD (memory address) := by
  induction writes generalizing memory with
  | nil => rfl
  | cons write rest ih =>
    rw [applyWrites, ih]
    cases later : pending rest address with
    | some value => simp [pending, later]
    | none =>
      by_cases same : write.1 = address
      · simp [pending, later, put, same]
      · simp [pending, later, put, same, Ne.symm same]

theorem apply_append {Address Value} [DecidableEq Address] (first second : List (Write Address Value)) (memory : Address → Value) :
    applyWrites (first ++ second) memory = applyWrites second (applyWrites first memory) := by
  induction first generalizing memory with
  | nil => rfl
  | cons write rest ih => exact ih _

inductive Event (Address Value : Type) where
  | load (cpu : Nat) (address : Address) (value : Value)
  | store (cpu : Nat) (address : Address) (value : Value)
  | fence (cpu : Nat)
  | exchange (cpu : Nat) (address : Address) (before after : Value)

/-- Normal coherent, aligned atomic locations. FIFO buffering permits
Store->Load relaxation; loads forward the newest own pending store. Fences
and locked exchanges wait for the local buffer. MMIO/NT stores are excluded. -/
inductive Step {Address Value} [DecidableEq Address] :
    Machine Address Value → Option (Event Address Value) → Machine Address Value → Prop where
  | load (s : Machine Address Value) (cpu : Nat) (address : Address) :
      Step s (some (.load cpu address (read s cpu address))) s
  | store (s : Machine Address Value) (cpu : Nat) (address : Address) (value : Value) :
      Step s (some (.store cpu address value)) (enqueue s cpu (address, value))
  | flush (s : Machine Address Value) (cpu : Nat) (write : Write Address Value) (rest : List (Write Address Value))
      (head : s.buffers cpu = write :: rest) :
      Step s none ⟨put s.memory write.1 write.2, put s.buffers cpu rest⟩
  | fence (s : Machine Address Value) (cpu : Nat) (empty : s.buffers cpu = []) : Step s (some (.fence cpu)) s
  | exchange (s : Machine Address Value) (cpu : Nat) (address : Address) (value : Value)
      (empty : s.buffers cpu = []) :
      Step s (some (.exchange cpu address (s.memory address) value)) {s with memory := put s.memory address value}

theorem empty_read {Address Value} [DecidableEq Address] (s : Machine Address Value) (cpu : Nat) (address : Address)
    (empty : s.buffers cpu = []) : read s cpu address = s.memory address := by simp [read, empty, pending]

/-- The relaxed behavior is present, rather than silently assuming SC. -/
theorem store_buffering :
    let initial : Machine Nat Nat := ⟨fun _ => 0, fun _ => []⟩
    let first := enqueue initial 0 (0, 1)
    let second := enqueue first 1 (1, 1)
    read second 0 1 = 0 ∧ read second 1 0 = 0 ∧ read second 0 0 = 1 ∧ read second 1 1 = 1 := by decide

/-- A parked processor cannot acknowledge its fence while stores remain. -/
theorem fence_drained {Address Value} [DecidableEq Address] {s u : Machine Address Value} {cpu}
    (actual : Step s (some (.fence cpu)) u) : s.buffers cpu = [] ∧ u = s := by cases actual; exact ⟨by assumption, rfl⟩

end Replacement.X86TSO
