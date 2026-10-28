import Core.Channels

namespace Replacement.Channels

theorem reader_retained {Value Wire : Type} {format : Format Value Wire} {mode s u event}
    (step : Step mode format s event u) (reader : Provider) (held : s.readers reader) : u.readers reader := by
  cases step with
  | admit => exact Or.inl held
  | send | receive | stop | forget => exact held

theorem history_reader_retained {Value Wire : Type} {format : Format Value Wire} {mode s u trace}
    (run : Execution (Step mode format) s trace u) (reader : Provider) (held : s.readers reader) : u.readers reader := by
  induction run with
  | nil => exact held
  | cons first rest ih => exact ih (reader_retained first reader held)

/-- A retained old reader can consume any current queued value, including one
created after capture. Only that delivery slot is removed: no old queue, state
or completed I/O is restored. Availability is one model step, not delivery time. -/
theorem delivery_after_history {Value Wire : Type} {format : Format Value Wire} {s current trace}
    (wf : WellFormed format s) (run : Execution (Step .live format) s trace current)
    (reader : Provider) (held : s.readers reader) (slot : Nat) (message : Message Value Wire)
    (pending : current.pending slot = some message) :
    ∃ u, Step .live format current (some (.received slot reader message.value)) u ∧
      WellFormed format u ∧ u.pending slot = none ∧
      (∀ other, other ≠ slot → u.pending other = current.pending other) ∧
      u.active = current.active ∧ u.formats = current.formats ∧ u.readers = current.readers := by
  have formed := (composition wf run).1
  have available := history_reader_retained run reader held
  have decoded := queued_value formed slot message pending reader available
  let u : State Value Wire := { current with pending := put current.pending slot none }
  have actual : Step .live format current (some (.received slot reader message.value)) u := by
    simpa [read, decoded, u] using Step.receive (mode := .live) (format := format) current slot reader message available pending
  exact ⟨u, actual, preservation formed actual, by simp [u, put],
    fun other different => by simp [u, put, different], rfl, rfl, rfl⟩

namespace NeighborCounterexample

def first : Provider := ⟨9, 1⟩
def second : Provider := ⟨9, 2⟩
def third : Provider := ⟨9, 3⟩

/-- Each version has its own original body: v3 uses a formerly private field.
The provider case distinction describes static code selection, not a new
per-message version discriminator in any implementation. -/
def format : Format Nat (Nat × Nat) where
  encode := fun p value => (value, if p.version = 1 then 1 else 0)
  decode := fun p wire => if p.version = 3 then wire.1 + wire.2 else wire.1

def oldMessage : Message Nat (Nat × Nat) := ⟨first, 11, (11, 1)⟩
def stopped : State Nat (Nat × Nat) where
  pending := fun slot => if slot = 0 then some oldMessage else none
  active := fun p => p = second
  formats := fun p => p = first ∨ p = second
  readers := fun p => p = first ∨ p = second

theorem stopped_wellFormed : WellFormed format stopped := by
  refine ⟨(fun _ active => Or.inr active), ?_, ?_⟩
  · intro slot message found
    by_cases same : slot = 0
    · subst slot
      have equal : oldMessage = message := Option.some.inj (by simpa [stopped] using found)
      subst message
      exact ⟨Or.inl rfl, rfl⟩
    · simp [stopped, same] at found
  · rintro writer reader (rfl | rfl) (rfl | rfl) <;>
      intro value <;> simp [format, first, second]

/-- Neighboring versions pass in both directions. The inactive oldest writer
still has a pending message that the new reader would misinterpret. -/
theorem neighbor_only_is_insufficient :
    Compatible format first second ∧ Compatible format second first ∧
    Compatible format second third ∧ Compatible format third second ∧ Compatible format third third ∧
    (¬ stopped.active first) ∧
    (∀ writer, stopped.active writer → Compatible format writer third) ∧
    (∀ reader, stopped.readers reader → Compatible format third reader) ∧
    (¬ ∀ writer, stopped.formats writer → Compatible format writer third) ∧
    format.decode third oldMessage.wire = 12 := by
  have incompatible : ¬ Compatible format first third := by
    intro compatible
    have impossible := compatible 0
    simp [format, first, third] at impossible
  refine ⟨?_, ?_, ?_, ?_, ?_, by simp [stopped, first, second], ?_, ?_, ?_, rfl⟩
  · intro value; rfl
  · intro value; rfl
  · intro value; simp [format, second, third]
  · intro value; rfl
  · intro value; simp [format, third]
  · intro writer active
    have equal : writer = second := active
    subst writer
    intro value; simp [format, second, third]
  · rintro reader (rfl | rfl) <;> intro value <;> rfl
  · intro allFormats
    exact incompatible (allFormats first (Or.inl rfl))

end NeighborCounterexample
end Replacement.Channels
