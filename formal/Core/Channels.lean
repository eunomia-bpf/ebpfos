import Core.Consistency

namespace Replacement.Channels

/-- Versions select their original encoder/decoder statically. Compatibility
is a semantic obligation, never a discriminator inserted into message code. -/
structure Format (Value Wire : Type) where
  encode : Provider → Value → Wire
  decode : Provider → Wire → Value

def Compatible {Value Wire : Type} (format : Format Value Wire) (writer reader : Provider) : Prop :=
  ∀ value, format.decode reader (format.encode writer value) = value

/-- Provenance and logical value are ghost history. Implementations need carry
only the wire data, with ordinary queue ownership. -/
structure Message (Value Wire : Type) where
  writer : Provider
  value : Value
  wire : Wire

structure State (Value Wire : Type) where
  pending : Nat → Option (Message Value Wire)
  active : Provider → Prop
  formats : Provider → Prop
  readers : Provider → Prop

structure WellFormed {Value Wire : Type} (format : Format Value Wire) (s : State Value Wire) : Prop where
  activeFormats : ∀ p, s.active p → s.formats p
  queued : ∀ slot message, s.pending slot = some message →
    s.formats message.writer ∧ message.wire = format.encode message.writer message.value
  pairs : ∀ writer reader, s.formats writer → s.readers reader → Compatible format writer reader

inductive Observation (Value : Type) where
  | sent (slot : Nat) (writer : Provider) (value : Value)
  | received (slot : Nat) (reader : Provider) (value : Value)

def read {Value Wire : Type} (mode : Mode) (format : Format Value Wire) (reader : Provider) (message : Message Value Wire) : Value :=
  match mode with
  | .live => format.decode reader message.wire
  | .fixed => message.value

def admit {Value Wire : Type} (s : State Value Wire) (p : Provider) : State Value Wire :=
  { s with active := fun q => s.active q ∨ q = p
           formats := fun q => s.formats q ∨ q = p
           readers := fun q => s.readers q ∨ q = p }

inductive Step {Value Wire : Type} (mode : Mode) (format : Format Value Wire) :
    State Value Wire → Option (Observation Value) → State Value Wire → Prop where
  | send (s : State Value Wire) (slot : Nat) (writer : Provider) (value : Value)
      (active : s.active writer) (fresh : s.pending slot = none) :
      Step mode format s (some (.sent slot writer value))
        { s with pending := put s.pending slot (some ⟨writer, value, format.encode writer value⟩) }
  | receive (s : State Value Wire) (slot : Nat) (reader : Provider) (message : Message Value Wire)
      (available : s.readers reader) (found : s.pending slot = some message) :
      Step mode format s (some (.received slot reader (read mode format reader message)))
        { s with pending := put s.pending slot none }
  | admit (s : State Value Wire) (p : Provider)
      (self : Compatible format p p)
      (oldToNew : ∀ writer, s.formats writer → Compatible format writer p)
      (newToOld : ∀ reader, s.readers reader → Compatible format p reader) :
      Step mode format s none (admit s p)
  | stop (s : State Value Wire) (p : Provider) :
      Step mode format s none { s with active := fun q => s.active q ∧ q ≠ p }
  | forget (s : State Value Wire) (p : Provider) (inactive : ¬ s.active p)
      (drained : ∀ slot message, s.pending slot = some message → message.writer ≠ p) :
      Step mode format s none { s with formats := fun q => s.formats q ∧ q ≠ p }

theorem preservation {Value Wire : Type} {format : Format Value Wire} {mode s u event}
    (wf : WellFormed format s) (step : Step mode format s event u) : WellFormed format u := by
  cases step with
  | send slot writer value active fresh =>
    refine ⟨wf.activeFormats, ?_, wf.pairs⟩
    intro index message found
    by_cases same : index = slot
    · subst index
      have equal : (⟨writer, value, format.encode writer value⟩ : Message Value Wire) = message :=
        Option.some.inj (by simpa [put] using found)
      subst message
      exact ⟨wf.activeFormats writer active, rfl⟩
    · exact wf.queued index message (by simpa [put, same] using found)
  | receive slot reader message available found =>
    refine ⟨wf.activeFormats, ?_, wf.pairs⟩
    intro index queued present
    by_cases same : index = slot
    · subst index; simp [put] at present
    · exact wf.queued index queued (by simpa [put, same] using present)
  | admit p self oldToNew newToOld =>
    refine ⟨?_, ?_, ?_⟩
    · intro q member
      rcases member with old | same
      · exact Or.inl (wf.activeFormats q old)
      · exact Or.inr same
    · intro slot message present
      have old := wf.queued slot message present
      exact ⟨Or.inl old.1, old.2⟩
    · intro writer reader producer consumer
      rcases producer with oldWriter | sameWriter
      · rcases consumer with oldReader | sameReader
        · exact wf.pairs writer reader oldWriter oldReader
        · subst reader; exact oldToNew writer oldWriter
      · subst writer
        rcases consumer with oldReader | sameReader
        · exact newToOld reader oldReader
        · subst reader; exact self
  | stop p => exact ⟨fun q active => wf.activeFormats q active.1, wf.queued, wf.pairs⟩
  | forget p inactive drained =>
    refine ⟨?_, ?_, ?_⟩
    · intro q active
      refine ⟨wf.activeFormats q active, ?_⟩
      intro same; subst q; exact inactive active
    · intro slot message present
      exact ⟨⟨(wf.queued slot message present).1, drained slot message present⟩, (wf.queued slot message present).2⟩
    · intro writer reader producer consumer
      exact wf.pairs writer reader producer.1 consumer

/-- Every retained reader, including an old rollback target, decodes every
queued value correctly. No decoder equality is a receive-step premise. -/
theorem queued_value {Value Wire : Type} {format : Format Value Wire} {s : State Value Wire}
    (wf : WellFormed format s) (slot : Nat) (message : Message Value Wire)
    (found : s.pending slot = some message) (reader : Provider) (available : s.readers reader) :
    format.decode reader message.wire = message.value := by
  obtain ⟨known, encoded⟩ := wf.queued slot message found
  rw [encoded]
  exact wf.pairs message.writer reader known available message.value

theorem reference_step {Value Wire : Type} {format : Format Value Wire} {s u event}
    (wf : WellFormed format s) (step : Step .live format s event u) : Step .fixed format s event u := by
  cases step with
  | send slot writer value active fresh => exact .send s slot writer value active fresh
  | receive slot reader message available found =>
    have same := queued_value wf slot message found reader available
    simpa [read, same] using Step.receive (mode := .fixed) (format := format) s slot reader message available found
  | admit p self oldToNew newToOld => exact .admit s p self oldToNew newToOld
  | stop p => exact .stop s p
  | forget p inactive drained => exact .forget s p inactive drained

theorem live_step {Value Wire : Type} {format : Format Value Wire} {s u event}
    (wf : WellFormed format s) (step : Step .fixed format s event u) : Step .live format s event u := by
  cases step with
  | send slot writer value active fresh => exact .send s slot writer value active fresh
  | receive slot reader message available found =>
    have same := queued_value wf slot message found reader available
    simpa [read, same] using Step.receive (mode := .live) (format := format) s slot reader message available found
  | admit p self oldToNew newToOld => exact .admit s p self oldToNew newToOld
  | stop p => exact .stop s p
  | forget p inactive drained => exact .forget s p inactive drained

/-- Exact values in the send/receive trace survive arbitrary live admissions,
producer shutdowns, out-of-order delivery and drained format retirement. -/
theorem composition {Value Wire : Type} {format : Format Value Wire} {s u trace}
    (wf : WellFormed format s) (run : Execution (Step .live format) s trace u) :
    WellFormed format u ∧ Execution (Step .fixed format) s trace u := by
  induction run with
  | nil => exact ⟨wf, .nil _⟩
  | cons first rest ih =>
    obtain ⟨final, tail⟩ := ih (preservation wf first)
    exact ⟨final, .cons (reference_step wf first) tail⟩

theorem infinite_composition {Value Wire : Type} (format : Format Value Wire)
    (states : Nat → State Value Wire) (labels : Nat → Option (Observation Value))
    (wf : WellFormed format (states 0)) (run : Run (Step .live format) states labels) :
    (∀ n, WellFormed format (states n)) ∧ Run (Step .fixed format) states labels := by
  have formed : ∀ n, WellFormed format (states n) := by
    intro n
    induction n with
    | zero => exact wf
    | succ n ih => exact preservation ih (run n)
  exact ⟨formed, fun n => reference_step (formed n) (run n)⟩

/-- The reference permits exactly the same finite histories from a well-formed
state; it cannot invent deliveries unavailable to the actual wire decoder. -/
theorem trace_equivalence {Value Wire : Type} {format : Format Value Wire} {s u trace}
    (wf : WellFormed format s) :
    Execution (Step .live format) s trace u ↔ Execution (Step .fixed format) s trace u := by
  constructor
  · intro run; exact (composition wf run).2
  · intro run
    induction run with
    | nil => exact .nil _
    | cons first rest ih => exact .cons (live_step wf first) (ih (preservation wf first))

end Replacement.Channels
