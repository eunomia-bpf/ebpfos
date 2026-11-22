import Core.Channels

namespace Replacement.Bytes

abbrev Byte := BitVec 8
abbrev Word := BitVec 32
abbrev Memory := Nat → Byte

/-- A finite byte artifact in an existing memory, with no loader or identity
check. Source and native codecs specialize this same image predicate. -/
def Image (memory : Memory) (base : Nat) (artifact : List Byte) : Prop :=
  ∀ index, index < artifact.length → memory (base + index) = artifact[index]!

/-- Static layout evidence for one contiguous fragment of that artifact. -/
def Window (base : Nat) (artifact : List Byte) (address : Nat) (fragment : List Byte) : Prop :=
  ∃ earlier later, artifact = earlier ++ fragment ++ later ∧ address = base + earlier.length

theorem window_end {base address : Nat} {artifact fragment : List Byte}
    (window : Window base artifact address fragment) : address + fragment.length ≤ base + artifact.length := by
  obtain ⟨earlier, later, rfl, rfl⟩ := window
  simp only [List.length_append]
  omega

theorem image_window {memory : Memory} {base address : Nat} {artifact fragment : List Byte}
    (image : Image memory base artifact) (window : Window base artifact address fragment) : Image memory address fragment := by
  obtain ⟨earlier, later, rfl, rfl⟩ := window
  intro index small
  have fetched := image (earlier.length + index) (by simp only [List.length_append]; omega)
  simpa only [List.append_assoc, List.getElem!_eq_getElem?_getD,
    List.getElem?_append_right (l₁ := earlier) (l₂ := fragment ++ later) (Nat.le_add_right earlier.length index),
    Nat.add_sub_cancel_left, List.getElem?_append_left (l₂ := later) small, Nat.add_assoc] using fetched

theorem window_append_left {base address : Nat} {artifact earlier later : List Byte}
    (window : Window base artifact address (earlier ++ later)) : Window base artifact address earlier := by
  obtain ⟨before, after, rfl, rfl⟩ := window
  exact ⟨before, later ++ after, by simp only [List.append_assoc], rfl⟩

theorem window_append_right {base address : Nat} {artifact earlier later : List Byte}
    (window : Window base artifact address (earlier ++ later)) : Window base artifact (address + earlier.length) later := by
  obtain ⟨before, after, rfl, rfl⟩ := window
  refine ⟨before ++ earlier, after, by simp only [List.append_assoc], ?_⟩
  simp only [List.length_append, Nat.add_assoc]

/-- Little-endian byte extraction and direct four-byte load. These are
semantics of ordinary memory instructions, not runtime access wrappers. -/
def byte (value : BitVec width) (index : Nat) : Byte := BitVec.ofNat 8 (value.toNat / 256 ^ index)
def readNat (memory : Memory) (address : Nat) : Nat :=
  (memory address).toNat + 256 * ((memory (address + 1)).toNat +
    256 * ((memory (address + 2)).toNat + 256 * (memory (address + 3)).toNat))
def read (memory : Memory) (address : Nat) : Word := BitVec.ofNat 32 (readNat memory address)

theorem read_bound (memory : Memory) (address : Nat) : readNat memory address < 2^32 := by
  have b0 := (memory address).isLt
  have b1 := (memory (address + 1)).isLt
  have b2 := (memory (address + 2)).isLt
  have b3 := (memory (address + 3)).isLt
  simp only [readNat]
  omega

theorem read_toNat (memory : Memory) (address : Nat) : (read memory address).toNat = readNat memory address := by
  simp [read, BitVec.toNat_ofNat, Nat.mod_eq_of_lt (read_bound memory address)]

/-- An ordinary four-byte store, with all other memory retained. -/
def write (memory : Memory) (address : Nat) (value : Word) : Memory :=
  put (put (put (put memory address (byte value 0)) (address + 1) (byte value 1))
    (address + 2) (byte value 2)) (address + 3) (byte value 3)

theorem word_bytes (value : Word) :
    (byte value 0).toNat + 256 * ((byte value 1).toNat +
      256 * ((byte value 2).toNat + 256 * (byte value 3).toNat)) = value.toNat := by
  have bound := value.isLt
  simp [byte, BitVec.toNat_ofNat]
  omega

theorem write_read (memory : Memory) (address : Nat) (value : Word) : read (write memory address value) address = value := by
  apply BitVec.eq_of_toNat_eq
  rw [read_toNat]
  have b1 : address + 1 ≠ address := by omega
  have b2 : address + 2 ≠ address := by omega
  have b3 : address + 3 ≠ address := by omega
  have b12 : address + 1 ≠ address + 2 := by omega
  have b13 : address + 1 ≠ address + 3 := by omega
  have b23 : address + 2 ≠ address + 3 := by omega
  simpa [write, readNat, put, b1, b2, b3, b12, b13, b23, Ne.symm b12, Ne.symm b13, Ne.symm b23] using word_bytes value

theorem write_frame (memory : Memory) (address other : Nat) (value : Word)
    (outside : other < address ∨ address + 4 ≤ other) : write memory address value other = memory other := by
  have h0 : other ≠ address := by omega
  have h1 : other ≠ address + 1 := by omega
  have h2 : other ≠ address + 2 := by omega
  have h3 : other ≠ address + 3 := by omega
  simp [write, put, h0, h1, h2, h3]

theorem read_frame (before after : Memory) (address : Nat)
    (same : ∀ index, index < 4 → after (address + index) = before (address + index)) :
    read after address = read before address := by
  have h0 := same 0 (by omega)
  have h1 := same 1 (by omega)
  have h2 := same 2 (by omega)
  have h3 := same 3 (by omega)
  simp only [Nat.add_zero] at h0
  simp [read, readNat, h0, h1, h2, h3]

/-- A byte-level record encoding: retained field followed by a producer-private
field. The private value may differ between every version. -/
def record (value privateWord : Word) : Memory := write (write (fun _ => 0) 0 value) 4 privateWord

theorem record_value (value privateWord : Word) : read (record value privateWord) 0 = value := by
  have same : ∀ index, index < 4 → record value privateWord index = write (fun _ => 0) 0 value index := by
    intro index inside
    exact write_frame _ 4 index privateWord (Or.inl inside)
  exact (read_frame _ _ 0 (by simpa using same)).trans (write_read _ 0 value)

theorem field_extent (base size offset : Nat) (inside : offset + 4 ≤ size) :
    ∀ index, index < 4 → base ≤ base + offset + index ∧ base + offset + index < base + size := by
  intro index small
  omega

/-- Pointer arithmetic is proved nonwrapping from the original readable-object
contract. No executable bounds test is added to the load. -/
theorem address_no_wrap (base : BitVec 64) (offset size : Nat)
    (objectBound : base.toNat + size ≤ 2^64) (inside : offset + 4 ≤ size) :
    (base + BitVec.ofNat 64 offset).toNat = base.toNat + offset := by
  have offsetBound : offset < 2^64 := by omega
  have addressBound : base.toNat + offset < 2^64 := by omega
  simp [BitVec.toNat_add, BitVec.toNat_ofNat, Nat.mod_eq_of_lt offsetBound, Nat.mod_eq_of_lt addressBound]

def recordFormat (privateWord : Provider → Word → Word) : Channels.Format Word Memory where
  encode := fun p value => record value (privateWord p value)
  decode := fun _ memory => read memory 0

theorem record_compatible (privateWord : Provider → Word → Word) (writer reader : Provider) :
    Channels.Compatible (recordFormat privateWord) writer reader := fun value => record_value value _

end Replacement.Bytes
