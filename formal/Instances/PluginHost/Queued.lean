import Core.ByteEffects
import Core

namespace Replacement.Plugin.Queued

/-- A shared record with an unchanged retained field and private producer
state. Decoding is a direct field read in every consumer body. -/
def format : Channels.Format Nat (Nat × Nat) where
  encode := fun p value => (value, if p.version = 1 then 1 else 0)
  decode := fun _ record => record.1

theorem compatible (writer reader : Provider) : Channels.Compatible format writer reader := fun _ => rfl

theorem histories {s u trace} (wf : Channels.WellFormed format s)
    (run : Execution (Channels.Step .live format) s trace u) :
    Channels.WellFormed format u ∧ Execution (Channels.Step .fixed format) s trace u :=
  Channels.composition wf run

theorem retained_reader {s current trace} (wf : Channels.WellFormed format s)
    (run : Execution (Channels.Step .live format) s trace current) (reader : Provider) (held : s.readers reader)
    (slot : Nat) (record : Channels.Message Nat (Nat × Nat)) (pending : current.pending slot = some record) :
    ∃ u, Channels.Step .live format current (some (.received slot reader record.value)) u ∧
      Channels.WellFormed format u ∧ u.pending slot = none ∧
      (∀ other, other ≠ slot → u.pending other = current.pending other) ∧
      u.active = current.active ∧ u.formats = current.formats ∧ u.readers = current.readers :=
  Channels.delivery_after_history wf run reader held slot record pending

/-- The retained record contract also holds on explicit finite-width bytes. -/
theorem byte_histories (privateWord : Provider → Bytes.Word → Bytes.Word) {s u trace}
    (wf : Channels.WellFormed (Bytes.recordFormat privateWord) s)
    (run : Execution (Channels.Step .live (Bytes.recordFormat privateWord)) s trace u) :
    Channels.WellFormed (Bytes.recordFormat privateWord) u ∧
      Execution (Channels.Step .fixed (Bytes.recordFormat privateWord)) s trace u := Channels.composition wf run

/-- Retained wire/shared-record interpretation survives any statically
separated private stores. This does not extract a native queue/serializer. -/
theorem byte_private_stores {before after : Bytes.Memory} {trace}
    (run : Execution (ByteEffects.Step 0) before trace after) :
    Bytes.read after 0 = Bytes.read before 0 := ByteEffects.protected_history run

end Replacement.Plugin.Queued
