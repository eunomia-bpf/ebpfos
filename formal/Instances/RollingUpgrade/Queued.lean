import Core.ByteEffects
import Instances.RollingUpgrade.Consistency

namespace Replacement.Rolling.Queued

/-- An unchanged retained wire word and a version-private word. Each receiver
executes its original direct field read, without a version discriminator. -/
def format : Channels.Format Nat (Nat × Nat) where
  encode := fun p key => (key, if p.version = 1 then 1 else 0)
  decode := fun _ wire => wire.1

theorem compatible (writer reader : Provider) : Channels.Compatible format writer reader := fun _ => rfl

structure State where
  code : Cluster
  traffic : Channels.State Nat (Nat × Nat)

structure WellFormed (s : State) : Prop where
  fixed : FixedRequests s.code
  durable : Accepts s.code.data
  queued : Channels.WellFormed format s.traffic
  selected : ∀ node, s.traffic.readers ⟨9, s.code.selection node⟩

inductive Event where
  | traffic (node version : Nat) (observation : Channels.Observation Nat)
  | acknowledged (node version key : Nat)

inductive Step (mode : Mode) : State → Option Event → State → Prop where
  | begin (s : State) (node : Nat) (idle : s.code.active node = none) :
      Step mode s none { s with code := { s.code with active := put s.code.active node (some (s.code.selection node)) } }
  | finish (s : State) (node : Nat) :
      Step mode s none { s with code := { s.code with active := put s.code.active node none } }
  | replace (s : State) (node version : Nat) (idle : s.code.active node = none)
      (supported : version = 1 ∨ version = 2) (available : s.traffic.readers ⟨9, version⟩) :
      Step mode s none { s with code := { s.code with selection := put s.code.selection node version } }
  | send (s : State) (node version slot key : Nat) (busy : s.code.active node ≠ none)
      (bound : Versioned.resolve mode s.code node = some version)
      (active : s.traffic.active ⟨9, version⟩) (fresh : s.traffic.pending slot = none) :
      Step mode s (some (.traffic node version (.sent slot ⟨9, version⟩ key)))
        { s with traffic := { s.traffic with pending := put s.traffic.pending slot (some ⟨⟨9, version⟩, key, format.encode ⟨9, version⟩ key⟩) } }
  | receive (s : State) (node version slot : Nat) (message : Channels.Message Nat (Nat × Nat))
      (busy : s.code.active node ≠ none) (bound : Versioned.resolve mode s.code node = some version)
      (available : s.traffic.readers ⟨9, version⟩) (found : s.traffic.pending slot = some message) :
      Step mode s (some (.traffic node version (.received slot ⟨9, version⟩ (Channels.read mode format ⟨9, version⟩ message))))
        { code := { s.code with data := { s.code.data with stored := put s.code.data.stored (Channels.read mode format ⟨9, version⟩ message) true } }
          traffic := { s.traffic with pending := put s.traffic.pending slot none } }
  | acknowledge (s : State) (node version key : Nat) (busy : s.code.active node ≠ none)
      (bound : Versioned.resolve mode s.code node = some version) (stored : s.code.data.stored key = true) :
      Step mode s (some (.acknowledged node version key))
        { s with code := { s.code with data := { s.code.data with replies := put s.code.data.replies key true } } }
  | cold (s : State) (next : Channels.State Nat (Nat × Nat)) (actual : Channels.Step mode format s.traffic none next) :
      Step mode s none { s with traffic := next }

theorem preservation {mode s u event} (wf : WellFormed s) (step : Step mode s event u) : WellFormed u := by
  cases step with
  | begin node idle => exact ⟨(rolling_preservation wf.fixed wf.durable (.begin s.code node idle)).1, wf.durable, wf.queued, wf.selected⟩
  | finish node => exact ⟨(rolling_preservation wf.fixed wf.durable (.finish s.code node)).1, wf.durable, wf.queued, wf.selected⟩
  | replace node version idle supported available =>
    refine ⟨(rolling_preservation wf.fixed wf.durable (.replace s.code node version idle supported)).1, wf.durable, wf.queued, ?_⟩
    intro other
    by_cases same : other = node
    · subst other; simpa [put] using available
    · simpa [put, same] using wf.selected other
  | send node version slot key busy bound active fresh =>
    exact ⟨wf.fixed, wf.durable, Channels.preservation wf.queued (Channels.Step.send (mode := mode) s.traffic slot ⟨9, version⟩ key active fresh), wf.selected⟩
  | receive node version slot message busy bound available found =>
    exact ⟨wf.fixed, protocol_preserves wf.durable (.store s.code.data _),
      Channels.preservation wf.queued (Channels.Step.receive (mode := mode) s.traffic slot ⟨9, version⟩ message available found), wf.selected⟩
  | acknowledge node version key busy bound stored => exact ⟨wf.fixed, protocol_preserves wf.durable (.reply s.code.data key stored), wf.queued, wf.selected⟩
  | cold next actual => exact ⟨wf.fixed, wf.durable, Channels.preservation wf.queued actual,
      fun node => Channels.reader_retained actual _ (wf.selected node)⟩

theorem reference_step {s u event} (wf : WellFormed s) (step : Step .live s event u) : Step .fixed s event u := by
  cases step with
  | begin node idle => exact .begin s node idle
  | finish node => exact .finish s node
  | replace node version idle supported available => exact .replace s node version idle supported available
  | send node version slot key busy bound active fresh =>
    exact .send s node version slot key busy (Versioned.captured_is_current s.code wf.fixed node version busy bound) active fresh
  | receive node version slot message busy bound available found =>
    have decoded := Channels.queued_value wf.queued slot message found ⟨9, version⟩ available
    simpa [Channels.read, decoded] using Step.receive (mode := .fixed) s node version slot message busy
      (Versioned.captured_is_current s.code wf.fixed node version busy bound) available found
  | acknowledge node version key busy bound stored =>
    exact .acknowledge s node version key busy (Versioned.captured_is_current s.code wf.fixed node version busy bound) stored
  | cold next actual => exact .cold s next (Channels.reference_step wf.queued actual)

/-- One history joins fixed node/request versions, exact queued logical keys,
local format admission and preservation of every acknowledged stored key. -/
theorem composition {s u trace} (wf : WellFormed s) (run : Execution (Step .live) s trace u) :
    WellFormed u ∧ Execution (Step .fixed) s trace u := by
  induction run with
  | nil => exact ⟨wf, .nil _⟩
  | cons first rest ih =>
    obtain ⟨formed, tail⟩ := ih (preservation wf first)
    exact ⟨formed, .cons (reference_step wf first) tail⟩

theorem infinite_composition (states : Nat → State) (labels : Nat → Option Event)
    (wf : WellFormed (states 0)) (run : Run (Step .live) states labels) :
    (∀ n, WellFormed (states n)) ∧ Run (Step .fixed) states labels := by
  have formed : ∀ n, WellFormed (states n) := by
    intro n
    induction n with
    | zero => exact wf
    | succ n ih => exact preservation ih (run n)
  exact ⟨formed, fun n => reference_step (formed n) (run n)⟩

theorem reader_retained {mode s u event} (step : Step mode s event u) (reader : Provider)
    (held : s.traffic.readers reader) : u.traffic.readers reader := by
  cases step with
  | cold next actual => exact Channels.reader_retained actual reader held
  | begin | finish | replace | send | receive | acknowledge => exact held

/-- At a drained node, return changes only code selection. Queued messages
and durable/reply state survive, and the old retained decoder accepts them. -/
theorem rollback_after_history {s current trace} (wf : WellFormed s)
    (run : Execution (Step .live) s trace current) (held : s.traffic.readers ⟨9, 1⟩)
    (node : Nat) (idle : current.code.active node = none) :
    ∃ u, Step .live current none u ∧ u.code.selection node = 1 ∧
      u.traffic = current.traffic ∧ u.code.data = current.code.data ∧
      ∀ slot message, u.traffic.pending slot = some message → format.decode ⟨9, 1⟩ message.wire = message.value := by
  have available : current.traffic.readers ⟨9, 1⟩ := by
    induction run with
    | nil => exact held
    | cons first rest ih => exact ih (preservation wf first) (reader_retained first _ held) idle
  let u : State := { current with code := { current.code with selection := put current.code.selection node 1 } }
  exact ⟨u, .replace current node 1 idle (Or.inl rfl) available, by simp [u, put], rfl, rfl,
    fun slot message found => Channels.queued_value (composition wf run).1.queued slot message found _ available⟩

/-- Finite-width serialized payloads satisfy the same local compatibility law.
This is the byte resource interpretation, not a TCP/serializer extraction. -/
theorem byte_formats (privateWord : Provider → Bytes.Word → Bytes.Word) (writer reader : Provider) :
    Channels.Compatible (Bytes.recordFormat privateWord) writer reader := Bytes.record_compatible privateWord writer reader

/-- Retained wire/shared-record interpretation survives any statically
separated private stores. This does not extract a native queue/serializer. -/
theorem byte_private_stores {before after : Bytes.Memory} {trace}
    (run : Execution (ByteEffects.Step 0) before trace after) :
    Bytes.read after 0 = Bytes.read before 0 := ByteEffects.protected_history run

end Replacement.Rolling.Queued
