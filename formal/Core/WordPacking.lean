import Core.WordMemory

namespace Replacement.WordMemory

/-- Complete word-to-byte representation, used by stopped transfer epochs.
It is a mathematical heap transformer, not an allocator or native migrator. -/
def encode (heap : Heap) : Bytes.Memory := fun point =>
  Bytes.byte (BitVec.ofNat 32 (heap (point / 4))) (point % 4)

def Bounded (heap : Heap) : Prop := ∀ cell, heap cell < 2^32

theorem view_bounded (bytes : Bytes.Memory) : Bounded (view bytes) :=
  fun cell => Bytes.read_bound bytes (address cell)

theorem encode_byte (heap : Heap) (cell index : Nat) (small : index < 4) :
    encode heap (address cell + index) = Bytes.byte (BitVec.ofNat 32 (heap cell)) index := by
  have quotient : (address cell + index) / 4 = cell := by unfold address; omega
  have remainder : (address cell + index) % 4 = index := by unfold address; omega
  simp only [encode, quotient, remainder]

theorem view_encode_word (heap : Heap) (cell : Nat) :
    view (encode heap) cell = (BitVec.ofNat 32 (heap cell)).toNat := by
  have b0 := encode_byte heap cell 0 (by omega)
  have b1 := encode_byte heap cell 1 (by omega)
  have b2 := encode_byte heap cell 2 (by omega)
  have b3 := encode_byte heap cell 3 (by omega)
  simp only [Nat.add_zero] at b0
  simpa only [view, Bytes.readNat, b0, b1, b2, b3] using Bytes.word_bytes (BitVec.ofNat 32 (heap cell))

theorem view_encode (heap : Heap) (bounded : Bounded heap) : view (encode heap) = heap := by
  funext cell
  exact (view_encode_word heap cell).trans (Nat.mod_eq_of_lt (bounded cell))

/-- Repacking an existing byte heap also preserves every individual byte,
not only its decoded word. -/
theorem encode_view (bytes : Bytes.Memory) : encode (view bytes) = bytes := by
  funext point
  have remainder : point % 4 < 4 := Nat.mod_lt point (by omega)
  have decomposition : address (point / 4) + point % 4 = point := by
    unfold address
    omega
  have bounded := Bytes.read_bound bytes (address (point / 4))
  have b0 := (bytes (address (point / 4))).isLt
  have b1 := (bytes (address (point / 4) + 1)).isLt
  have b2 := (bytes (address (point / 4) + 2)).isLt
  have b3 := (bytes (address (point / 4) + 3)).isLt
  apply BitVec.eq_of_toNat_eq
  simp only [encode, view, Bytes.byte, BitVec.toNat_ofNat, Nat.mod_eq_of_lt bounded]
  have byteIndex := congrArg bytes decomposition.symm
  have cases : point % 4 = 0 ∨ point % 4 = 1 ∨ point % 4 = 2 ∨ point % 4 = 3 := by omega
  rcases cases with h | h | h | h
  all_goals simp only [h, Bytes.readNat]
  all_goals simp only [h, Nat.add_zero] at byteIndex
  all_goals have same := congrArg BitVec.toNat byteIndex
  all_goals omega

end Replacement.WordMemory
