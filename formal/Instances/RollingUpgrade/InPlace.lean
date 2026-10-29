import Core.InPlaceReturn

namespace Replacement.Rolling.InPlaceBatch

/-- A node may convert a stopped local batch in its existing buffer. This
asserts no global quiescence or atomic replacement of remote state. -/
theorem payload (bytes : Bytes.Memory) (count base : Nat) (added : Bytes.Word)
    (record field : Nat) (live : record < count) (retained : field < 2) :
    WordMemory.view (InPlace.execute (InPlace.grow count base added) bytes)
      (base + 3 * record + (field + 1)) = WordMemory.view bytes (base + 2 * record + field) := by
  have nonzero : field + 1 ≠ 0 := Nat.succ_ne_zero _
  simpa [nonzero] using InPlace.grow_word bytes count base added record (field + 1) live (by omega)

theorem current_return (bytes : Bytes.Memory) (count base record field : Nat)
    (live : record < count) (retained : field < 2) :
    WordMemory.view (InPlace.execute (InPlace.returnAndClear count base) bytes) (base + 2 * record + field) =
      WordMemory.view bytes (base + 3 * record + field + 1) :=
  InPlace.return_retained bytes count base record field live retained

end Replacement.Rolling.InPlaceBatch
