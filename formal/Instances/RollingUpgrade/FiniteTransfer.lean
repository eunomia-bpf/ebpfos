import Core.FiniteReturn
import Instances.RollingUpgrade.ByteEpoch

namespace Replacement.Rolling.FiniteCopy

/-- Local conversion of a finite captured payload batch. Network ownership,
remote storage, acknowledgments and delivery stay in the channel model. -/
theorem payload (source target : Bytes.Memory) (count oldBase newBase : Nat)
    (added : Bytes.Word) (record field : Nat) (live : record < count) (retained : field < 2) :
    WordMemory.view (FiniteTransfer.copy source (FiniteTransfer.population count oldBase newBase added) target)
      (newBase + 3 * record + (field + 1)) = WordMemory.view source (oldBase + 2 * record + field) := by
  have nonzero : field + 1 ≠ 0 := Nat.succ_ne_zero _
  simpa [nonzero] using FiniteTransfer.population_word source target count oldBase newBase added record (field + 1) live (by omega)

theorem current_batch_return (current target : Bytes.Memory) (count newBase oldBase record field : Nat)
    (live : record < count) (retained : field < 2) :
    WordMemory.view (FiniteTransfer.copy current (FiniteTransfer.returnPopulation count newBase oldBase) target)
      (oldBase + 2 * record + field) = WordMemory.view current (newBase + 3 * record + field + 1) :=
  FiniteTransfer.return_word current target count newBase oldBase record field live retained

end Replacement.Rolling.FiniteCopy
