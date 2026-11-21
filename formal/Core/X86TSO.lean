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

theorem read_enqueue_away {Address Value} [DecidableEq Address] (s : Machine Address Value)
    (writer reader : Nat) (write : Write Address Value) (address : Address) (away : write.1 ≠ address) :
    read (enqueue s writer write) reader address = read s reader address := by
  by_cases same : reader = writer
  · subst reader
    simp [read, enqueue, put, pending_append, pending, away, Option.orElse]
  · exact read_enqueue_other s writer reader write address same

/-- Flushing the oldest own write never changes the CPU's own forwarded read,
even when its FIFO contains several different writes to the same address. -/
theorem own_flush_read {Address Value} [DecidableEq Address] (s : Machine Address Value)
    (cpu : Nat) (write : Write Address Value) (rest : List (Write Address Value))
    (head : s.buffers cpu = write :: rest) (address : Address) :
    read ⟨put s.memory write.1 write.2, put s.buffers cpu rest⟩ cpu address = read s cpu address := by
  simp only [read, put, if_pos rfl, head, pending]
  cases later : pending rest address with
  | some value => simp [later]
  | none =>
    by_cases same : write.1 = address
    · simp [later, same, put]
    · simp [later, same, put, Ne.symm same]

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

/-- Any finite FIFO prefix has an execution of ORIGINAL silent flush steps.
This constructs one possible schedule, not fairness or bounded completion of
an arbitrary run, and introduces no new drain instruction. -/
theorem flush_prefix {Address Value} [DecidableEq Address] (s : Machine Address Value)
    (cpu : Nat) (earlier rest : List (Write Address Value)) (queue : s.buffers cpu = earlier ++ rest) :
    Execution Step s [] ⟨applyWrites earlier s.memory, put s.buffers cpu rest⟩ := by
  induction earlier generalizing s with
  | nil =>
    have unchanged := put_current s.buffers cpu rest (by simpa using queue)
    simpa only [applyWrites, unchanged] using (Execution.nil (step := Step) s)
  | cons write earlier ih =>
    let next : Machine Address Value := ⟨put s.memory write.1 write.2, put s.buffers cpu (earlier ++ rest)⟩
    have actual : Step s none next := .flush s cpu write (earlier ++ rest) queue
    have tail := ih next (by simp [next, put])
    have overwrite : put (put s.buffers cpu (earlier ++ rest)) cpu rest = put s.buffers cpu rest := by
      funext other
      by_cases same : other = cpu <;> simp [put, same]
    simpa only [next, applyWrites, overwrite, Option.toList_none, List.nil_append] using Execution.cons actual tail

theorem flush_all {Address Value} [DecidableEq Address] (s : Machine Address Value) (cpu : Nat) :
    Execution Step s [] ⟨applyWrites (s.buffers cpu) s.memory, put s.buffers cpu []⟩ :=
  flush_prefix s cpu (s.buffers cpu) [] (by simp)

/-- A newly enqueued word follows every old pending word, including repeated
addresses. Other CPU queues stay untouched by this chosen flush execution. -/
theorem flush_after_enqueue {Address Value} [DecidableEq Address] (s : Machine Address Value)
    (cpu : Nat) (write : Write Address Value) :
    Execution Step (enqueue s cpu write) []
      ⟨put (applyWrites (s.buffers cpu) s.memory) write.1 write.2, put s.buffers cpu []⟩ := by
  have actual := flush_all (enqueue s cpu write) cpu
  have overwrite : put (put s.buffers cpu (s.buffers cpu ++ [write])) cpu [] = put s.buffers cpu [] := by
    funext other
    by_cases same : other = cpu <;> simp [put, same]
  simpa only [enqueue, put, if_pos rfl, ite_true, apply_append, applyWrites, overwrite] using actual

theorem pending_avoids {Address Value} [DecidableEq Address] (writes : List (Write Address Value))
    (address : Address) (avoid : ∀ write ∈ writes, write.1 ≠ address) : pending writes address = none := by
  induction writes with
  | nil => rfl
  | cons write rest ih =>
    rw [pending, ih (fun item member => avoid item (List.mem_cons_of_mem _ member))]
    simp [avoid write (by simp)]

end Replacement.X86TSO
