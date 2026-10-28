import Core

namespace Replacement.EBPFOS.Queued

/-- A retained typed-field resource interpretation, not an exported kernel
serializer certificate. Producer-private metadata cannot alter the field read
by any retained callback. Actual ownership/compiler bridges stay explicit. -/
def format (privateWord : Provider → Nat → Nat) : Channels.Format Nat (Nat × Nat) where
  encode := fun p value => (value, privateWord p value)
  decode := fun _ record => record.1

theorem retained_field_contract (privateWord : Provider → Nat → Nat) (writer reader : Provider) :
    Channels.Compatible (format privateWord) writer reader := fun _ => rfl

theorem queued_history (privateWord : Provider → Nat → Nat) {s u trace}
    (wf : Channels.WellFormed (format privateWord) s)
    (run : Execution (Channels.Step .live (format privateWord)) s trace u) :
    Channels.WellFormed (format privateWord) u ∧ Execution (Channels.Step .fixed (format privateWord)) s trace u :=
  Channels.composition wf run

end Replacement.EBPFOS.Queued
