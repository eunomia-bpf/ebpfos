import Core.X86Control
import Core.TSORegions
import Core.WordPacking

namespace Replacement.NativeCells
open X86Immediate

/-- All mathematical aligned eight-byte addresses in a64-bit address space.
This finite domain says nothing about actual RAM mappings or permissions. -/
abbrev Cell := Fin (2^61)
abbrev Memory := Cell → Word
abbrev Machine := X86TSO.Machine Cell Word

def address (cell : Cell) : Word := BitVec.ofNat 64 (8 * cell.val)

/-- Reuse the existing byte extractor, generalized over word width, and the
existing native eight-byte reader. Bytes outside the finite space are padding. -/
def pack (memory : Memory) : Bytes.Memory := fun point =>
  if inside : point < 2^64 then Bytes.byte (memory ⟨point / 8, by omega⟩) (point % 8) else 0

theorem address_bits (cell : Cell) : (address cell).toNat = 8 * cell.val := by
  have bound := cell.isLt
  simp [address, BitVec.toNat_ofNat, Nat.mod_eq_of_lt (by omega : 8 * cell.val < 2^64)]

theorem address_aligned (cell : Cell) : (address cell).toNat % 8 = 0 ∧ (address cell).toNat + 8 ≤ 2^64 := by
  rw [address_bits]
  have bound := cell.isLt
  omega

theorem address_injective {one two : Cell} (same : address one = address two) : one = two := by
  have bits := congrArg BitVec.toNat same
  rw [address_bits, address_bits] at bits
  apply Fin.ext
  omega

theorem address_complete (pointer : Word) (aligned : pointer.toNat % 8 = 0) :
    ∃ cell, address cell = pointer := by
  have bounded := pointer.isLt
  refine ⟨⟨pointer.toNat / 8, by omega⟩, ?_⟩
  apply BitVec.eq_of_toNat_eq
  rw [address_bits]
  dsimp only
  omega

theorem address_offset (cell : Cell) (index : Nat) (small : index < 8) :
    (address cell + BitVec.ofNat 64 index).toNat = 8 * cell.val + index := by
  have bounded := cell.isLt
  have inside : 8 * cell.val + index < 2^64 := by omega
  simp [BitVec.toNat_add, address_bits, BitVec.toNat_ofNat,
    Nat.mod_eq_of_lt (by omega : index < 2^64), Nat.mod_eq_of_lt inside]

theorem pack_byte (memory : Memory) (cell : Cell) (index : Nat) (small : index < 8) :
    pack memory (8 * cell.val + index) = Bytes.byte (memory cell) index := by
  have bound := cell.isLt
  have inside : 8 * cell.val + index < 2^64 := by omega
  have quotient : (8 * cell.val + index) / 8 = cell.val := by omega
  have remainder : (8 * cell.val + index) % 8 = index := by omega
  simp only [pack, dif_pos inside, quotient, remainder]

theorem low_high (word : Word) :
    (word.setWidth 32).zeroExtend 64 ||| (((word >>> 32).setWidth 32).zeroExtend 64 <<< 32) = word := by
  apply BitVec.eq_of_getLsbD_eq
  intro index small
  by_cases lower : index < 32
  · simp [BitVec.getLsbD_or, BitVec.getLsbD_setWidth, BitVec.getLsbD_shiftLeft,
      lower, small, show ¬32 ≤ index by omega]
  · have upper : index - 32 < 32 := by omega
    have restore : index - 32 + 32 = index := by omega
    simp [BitVec.getLsbD_or, BitVec.getLsbD_setWidth, BitVec.getLsbD_shiftLeft,
      BitVec.getLsbD_ushiftRight, lower, upper, small, restore, show 32 ≤ index by omega]

theorem byte_read_low (word : Word) :
    Bytes.read (fun index => Bytes.byte word index) 0 = word.setWidth 32 := by
  apply BitVec.eq_of_toNat_eq
  rw [Bytes.read_toNat]
  simp [Bytes.readNat, Bytes.byte, BitVec.toNat_ofNat, BitVec.toNat_setWidth]
  omega

theorem byte_read_high (word : Word) :
    Bytes.read (fun index => Bytes.byte word index) 4 = (word >>> 32).setWidth 32 := by
  apply BitVec.eq_of_toNat_eq
  rw [Bytes.read_toNat]
  simp [Bytes.readNat, Bytes.byte, BitVec.toNat_ofNat, BitVec.toNat_setWidth, BitVec.toNat_ushiftRight]
  omega

theorem read_pack (memory : Memory) (cell : Cell) : X86Control.readWord (pack memory) (address cell) = memory cell := by
  have point : ∀ index, index < 8 →
      pack memory (address cell + BitVec.ofNat 64 index).toNat = Bytes.byte (memory cell) index := by
    intro index small
    rw [address_offset cell index small]
    exact pack_byte memory cell index small
  have first : Bytes.read (fun index => pack memory (address cell + BitVec.ofNat 64 index).toNat) 0 =
      (memory cell).setWidth 32 := by
    rw [← byte_read_low]
    apply Bytes.read_frame
    intro index small
    simpa only [Nat.zero_add] using point index (by omega)
  have second : Bytes.read (fun index => pack memory (address cell + BitVec.ofNat 64 index).toNat) 4 =
      ((memory cell >>> 32).setWidth 32) := by
    rw [← byte_read_high]
    apply Bytes.read_frame
    intro index small
    exact point (4 + index) (by omega)
  unfold X86Control.readWord
  dsimp only
  rw [first, second]
  exact low_high (memory cell)

theorem byte_as_shift (word : BitVec width) (index : Nat) :
    Bytes.byte word index = (word >>> (8 * index)).setWidth 8 := by
  apply BitVec.eq_of_toNat_eq
  simp [Bytes.byte, BitVec.toNat_ofNat, BitVec.toNat_setWidth,
    BitVec.toNat_ushiftRight, Nat.shiftRight_eq_div_pow, Nat.pow_mul]

theorem joined_byte (low high : BitVec 32) (index : Nat) (small : index < 8) :
    Bytes.byte (low.zeroExtend 64 ||| (high.zeroExtend 64 <<< 32)) index =
      if index < 4 then Bytes.byte low index else Bytes.byte high (index - 4) := by
  by_cases lower : index < 4
  · rw [if_pos lower, byte_as_shift, byte_as_shift]
    apply BitVec.eq_of_getLsbD_eq
    intro bit bounded
    have below : 8 * index + bit < 32 := by omega
    have extent : 8 * index + bit < 64 := by omega
    simp [BitVec.getLsbD_setWidth, BitVec.getLsbD_ushiftRight, BitVec.getLsbD_or,
      BitVec.getLsbD_shiftLeft, bounded, below, extent]
  · rw [if_neg lower, byte_as_shift, byte_as_shift]
    apply BitVec.eq_of_getLsbD_eq
    intro bit bounded
    have below : ¬8 * index + bit < 32 := by omega
    have extent : 8 * index + bit < 64 := by omega
    have remainder : 8 * index + bit - 32 = 8 * (index - 4) + bit := by omega
    have highBound : 8 * (index - 4) + bit < 32 := by omega
    have lowOutside : low.getLsbD (8 * index + bit) = false := by
      apply BitVec.getLsbD_ge
      omega
    simp [BitVec.getLsbD_setWidth, BitVec.getLsbD_ushiftRight, BitVec.getLsbD_or,
      BitVec.getLsbD_shiftLeft, bounded, below, extent, remainder, highBound, lowOutside]

/-- Reuse the existing complete32-bit packing inverse for arbitrary four-byte
windows, rather than installing a second byte-reader implementation. -/
theorem read32_byte (bytes : Bytes.Memory) (start index : Nat) (small : index < 4) :
    Bytes.byte (Bytes.read bytes start) index = bytes (start + index) := by
  have inverse := congrArg (fun memory : Bytes.Memory => memory index)
    (WordMemory.encode_view (fun point => bytes (start + point)))
  have quotient : index / 4 = 0 := by omega
  have remainder : index % 4 = index := by omega
  simpa [WordMemory.encode, WordMemory.view, WordMemory.address, quotient, remainder,
    Bytes.read, Bytes.readNat, Nat.add_assoc] using inverse

theorem read_word_byte (bytes : Bytes.Memory) (pointer : Word) (index : Nat) (small : index < 8) :
    Bytes.byte (X86Control.readWord bytes pointer) index = bytes (pointer + BitVec.ofNat 64 index).toNat := by
  unfold X86Control.readWord
  dsimp only
  rw [joined_byte _ _ index small]
  by_cases lower : index < 4
  · rw [if_pos lower, read32_byte _ 0 index lower]
    simp
  · rw [if_neg lower, read32_byte _ 4 (index - 4) (by omega)]
    have same : 4 + (index - 4) = index := by omega
    rw [same]

def unpack (bytes : Bytes.Memory) : Memory := fun cell => X86Control.readWord bytes (address cell)

theorem unpack_pack (memory : Memory) : unpack (pack memory) = memory := by
  funext cell
  exact read_pack memory cell

/-- The reverse direction preserves EVERY native byte in the finite physical
space, not merely selected reader outputs. Infinite Nat padding is excluded. -/
theorem pack_unpack (bytes : Bytes.Memory) (point : Nat) (inside : point < 2^64) :
    pack (unpack bytes) point = bytes point := by
  let cell : Cell := ⟨point / 8, by omega⟩
  have small : point % 8 < 8 := Nat.mod_lt point (by decide)
  have actual : (address cell + BitVec.ofNat 64 (point % 8)).toNat = point := by
    rw [address_offset cell _ small]
    dsimp only [cell]
    omega
  change (if h : point < 2^64 then Bytes.byte (unpack bytes ⟨point / 8, by omega⟩) (point % 8) else 0) = _
  rw [dif_pos inside]
  exact (read_word_byte bytes (address cell) _ small).trans (congrArg bytes actual)

theorem pack_injective {one two : Memory} (same : pack one = pack two) : one = two := by
  funext cell
  have equal := congrArg (fun bytes => X86Control.readWord bytes (address cell)) same
  simpa only [read_pack] using equal

/-- A committed word update changes precisely its eight-byte interval.
This is not a claim that an issued buffered STORE has already committed. -/
theorem pack_update (memory : Memory) (cell : Cell) (value : Word) (point : Nat) :
    pack (put memory cell value) point =
      if 8 * cell.val ≤ point ∧ point < 8 * cell.val + 8
      then Bytes.byte value (point - 8 * cell.val) else pack memory point := by
  have bounded := cell.isLt
  by_cases inside : point < 2^64
  · by_cases covered : 8 * cell.val ≤ point ∧ point < 8 * cell.val + 8
    · have quotient : point / 8 = cell.val := by omega
      have remainder : point % 8 = point - 8 * cell.val := by omega
      simp [pack, inside, quotient, remainder, put, covered]
    · have different : (⟨point / 8, by omega⟩ : Cell) ≠ cell := by
        intro same
        have equal := congrArg Fin.val same
        dsimp only at equal
        omega
      simp [pack, inside, put, different, covered]
  · have outside : ¬(8 * cell.val ≤ point ∧ point < 8 * cell.val + 8) := by omega
    simp [pack, inside, outside]

theorem read_pack_update (memory : Memory) (cell other : Cell) (value : Word) :
    X86Control.readWord (pack (put memory cell value)) (address other) =
      if other = cell then value else memory other := by
  rw [read_pack]
  rfl

structure Window where
  base : Nat
  size : Nat
  fits : base + size ≤ 2^61

def embed (window : Window) (cell : Fin window.size) : Cell := ⟨window.base + cell.val, by
  have bounded := cell.isLt
  have fits := window.fits
  omega⟩

def select (window : Window) (cell : Cell) : Option (Fin window.size) :=
  if inside : window.base ≤ cell.val ∧ cell.val < window.base + window.size
  then some ⟨cell.val - window.base, by omega⟩ else none

def region (window : Window) : TSORegions.Region Cell (Fin window.size) where
  embed := embed window
  select := select window
  selected := by
    intro cell localCell
    unfold select
    split
    · rename_i inside
      constructor
      · intro same
        have equal := congrArg Fin.val (Option.some.inj same)
        apply Fin.ext
        simp only [embed]
        dsimp only at equal
        omega
      · intro same
        cases same
        apply congrArg some
        apply Fin.ext
        simp only [embed]
        omega
    · rename_i outside
      constructor
      · intro same; cases same
      · intro same
        cases same
        have bounded := localCell.isLt
        simp only [embed] at outside
        omega

def project (window : Window) (s : Machine) : X86TSO.Machine (Fin window.size) Nat :=
  TSORegions.project (region window) BitVec.toNat s

theorem project_read (window : Window) (s : Machine) (cpu : Nat) (cell : Fin window.size) :
    X86TSO.read (project window s) cpu cell =
      (X86TSO.read s cpu (embed window cell)).toNat :=
  TSORegions.read_project (region window) BitVec.toNat s cpu cell

theorem project_execution (window : Window) {s u : Machine} {trace}
    (actual : Execution X86TSO.Step s trace u) :
    Execution X86TSO.Step (project window s)
      (TSORegions.projectTrace (region window) BitVec.toNat trace) (project window u) :=
  TSORegions.project_execution_exact (region window) BitVec.toNat actual

theorem project_run (window : Window) (states : Nat → Machine)
    (labels : Nat → Option (X86TSO.Event Cell Word)) (actual : Run X86TSO.Step states labels) :
    Run (RuleTSO.WithIdle X86TSO.Step) (fun turn => project window (states turn))
      (fun turn => TSORegions.projectLabel (region window) BitVec.toNat (labels turn)) :=
  TSORegions.project_run (region window) BitVec.toNat states labels actual

theorem store_pending (s : Machine) (cpu : Nat) (cell : Cell) (value : Word) :
    X86TSO.Step s (some (.store cpu cell value)) (X86TSO.enqueue s cpu (cell, value)) ∧
      pack (X86TSO.enqueue s cpu (cell, value)).memory = pack s.memory := ⟨.store s cpu cell value, rfl⟩

theorem flush_commits (s : Machine) (cpu : Nat) (cell : Cell) (value : Word) (rest : List (Cell × Word))
    (head : s.buffers cpu = (cell, value) :: rest) :
    let next : Machine := ⟨put s.memory cell value, put s.buffers cpu rest⟩
    X86TSO.Step s none next ∧
      X86Control.readWord (pack next.memory) (address cell) = value ∧
      ∀ point, point < 8 * cell.val ∨ 8 * cell.val + 8 ≤ point → pack next.memory point = pack s.memory point := by
  refine ⟨.flush s cpu (cell, value) rest head, ?_, ?_⟩
  · simp [read_pack, put]
  · intro point outside
    rw [pack_update]
    have separate : ¬(8 * cell.val ≤ point ∧ point < 8 * cell.val + 8) := by omega
    simp [separate]

theorem forwarded_load (s : Machine) (cpu : Nat) (cell : Cell) (value : Word)
    (pending : X86TSO.pending (s.buffers cpu) cell = some value) :
    X86TSO.read s cpu cell = value := by simp [X86TSO.read, pending]

def cpuBytes (s : Machine) (cpu : Nat) : Bytes.Memory :=
  pack (X86TSO.applyWrites (s.buffers cpu) s.memory)

/-- A derived per-CPU data view, not a second physical memory or renamed
buffer. Applying the ORIGINAL FIFO writes yields exact newest-store forwarding. -/
theorem forwarded_bytes (s : Machine) (cpu : Nat) (cell : Cell) :
    X86Control.readWord (cpuBytes s cpu) (address cell) = X86TSO.read s cpu cell := by
  rw [cpuBytes, read_pack, X86TSO.applyWrites_at]
  rfl

theorem store_forwarding (s : Machine) (cpu other : Nat) (cell : Cell) (value : Word) (different : other ≠ cpu) :
    let next := X86TSO.enqueue s cpu (cell, value)
    X86Control.readWord (cpuBytes next cpu) (address cell) = value ∧
      X86Control.readWord (cpuBytes next other) (address cell) = X86TSO.read s other cell ∧
      pack next.memory = pack s.memory := by
  exact ⟨(forwarded_bytes _ cpu cell).trans (X86TSO.read_enqueue_same s cpu cell value),
    (forwarded_bytes _ other cell).trans (X86TSO.read_enqueue_other s cpu other (cell, value) cell different), rfl⟩

theorem locked_exchange (s : Machine) (cpu : Nat) (cell : Cell) (value : Word)
    (empty : s.buffers cpu = []) :
    X86TSO.Step s (some (.exchange cpu cell (s.memory cell) value)) {s with memory := put s.memory cell value} ∧
      X86Control.readWord (pack (put s.memory cell value)) (address cell) = value ∧
      X86Control.readWord (pack s.memory) (address cell) = s.memory cell := by
  exact ⟨.exchange s cpu cell value empty, by simp [read_pack, put], read_pack s.memory cell⟩

end Replacement.NativeCells
