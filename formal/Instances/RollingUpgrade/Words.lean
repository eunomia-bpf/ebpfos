import Core.WordMemory
import Instances.RollingUpgrade.Queued

namespace Replacement.Rolling.Words

/-- The payload's two fields are exactly two logical words. This interprets
local message bytes, not a shared-memory implementation of remote storage. -/
theorem record_words (key privateWord : Bytes.Word) :
    WordMemory.view (Bytes.record key privateWord) = put (put (fun _ => 0) 0 key.toNat) 1 privateWord.toNat := by
  have zero : WordMemory.view (fun _ => 0) = fun _ => 0 := by
    funext cell
    simp [WordMemory.view, Bytes.readNat]
  change WordMemory.view (Bytes.write (Bytes.write (fun _ => 0) (WordMemory.address 0) key)
    (WordMemory.address 1) privateWord) = _
  rw [WordMemory.view_write, WordMemory.view_write, zero]

/-- After arbitrary admitted format histories, a retained decoder's physical
word read is the exact queued key and the full logical trace is preserved. -/
theorem queued_word_after_history (privateWord : Provider → Bytes.Word → Bytes.Word) {s u trace}
    (wf : Channels.WellFormed (Bytes.recordFormat privateWord) s)
    (run : Execution (Channels.Step .live (Bytes.recordFormat privateWord)) s trace u)
    (reader : Provider) (available : u.readers reader) (slot : Nat)
    (message : Channels.Message Bytes.Word Bytes.Memory) (found : u.pending slot = some message) :
    Execution (Channels.Step .fixed (Bytes.recordFormat privateWord)) s trace u ∧
    WordMemory.view message.wire 0 = message.value.toNat := by
  obtain ⟨formed, reference⟩ := Channels.composition wf run
  have decoded := Channels.queued_value formed slot message found reader available
  have same := congrArg BitVec.toNat decoded
  exact ⟨reference, by simpa [Bytes.recordFormat, WordMemory.view, WordMemory.address, Bytes.read_toNat] using same⟩

end Replacement.Rolling.Words
