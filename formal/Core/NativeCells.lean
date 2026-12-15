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

/-- Reading eight little-endian bytes recovers their word, independently
of how the surrounding memory was populated. -/
theorem read_word_of_bytes {bytes : Bytes.Memory} {pointer word : Word}
    (point : ∀ index, index < 8 →
      bytes (pointer + BitVec.ofNat 64 index).toNat = Bytes.byte word index) :
    X86Control.readWord bytes pointer = word := by
  have first : Bytes.read (fun index => bytes (pointer + BitVec.ofNat 64 index).toNat) 0 =
      word.setWidth 32 := by
    rw [← byte_read_low]
    apply Bytes.read_frame
    intro index small
    simpa only [Nat.zero_add] using point index (by omega)
  have second : Bytes.read (fun index => bytes (pointer + BitVec.ofNat 64 index).toNat) 4 =
      ((word >>> 32).setWidth 32) := by
    rw [← byte_read_high]
    apply Bytes.read_frame
    intro index small
    exact point (4 + index) (by omega)
  unfold X86Control.readWord
  dsimp only
  rw [first, second]
  exact low_high word

theorem read_pack (memory : Memory) (cell : Cell) : X86Control.readWord (pack memory) (address cell) = memory cell := by
  apply read_word_of_bytes
  intro index small
  rw [address_offset cell index small]
  exact pack_byte memory cell index small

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

/-! Nat-indexed logical cells for the EXISTING typed TSO model. A logical
address is a word index, not a native byte pointer. Indices outside the finite
space are explicitly scalar padding; no all-Nat native pointer lens is claimed. -/

def indexRegion : TSORegions.Region Nat Cell where
  embed := Fin.val
  select := fun point => if inside : point < 2^61 then some ⟨point, inside⟩ else none
  selected := by
    intro point cell
    split
    · rename_i inside
      constructor
      · intro same
        exact congrArg Fin.val (Option.some.inj same)
      · intro same
        subst point
        rfl
    · rename_i outside
      constructor
      · intro same; cases same
      · intro same
        subst point
        exact False.elim (outside cell.isLt)

def logical (s : Machine) : ConcurrentFields.Shared :=
  TSORegions.extend indexRegion BitVec.toNat (fun _ => 0) s

abbrev logicalEvent := TSORegions.extendEvent indexRegion (BitVec.toNat : Word → Nat)

theorem logical_memory (s : Machine) (cell : Cell) :
    (logical s).memory cell.val = (s.memory cell).toNat :=
  TSORegions.extend_memory_at indexRegion BitVec.toNat (fun _ => 0) s.memory cell

theorem logical_padding (s : Machine) (point : Nat) (outside : ¬point < 2^61) :
    (logical s).memory point = 0 := by
  simp [logical, TSORegions.extend, TSORegions.extendMemory, indexRegion, outside]

theorem logical_read (s : Machine) (cpu : Nat) (cell : Cell) :
    X86TSO.read (logical s) cpu cell.val = (X86TSO.read s cpu cell).toNat :=
  TSORegions.extend_read indexRegion BitVec.toNat (fun _ => 0) s cpu cell

theorem logical_enqueue (s : Machine) (cpu : Nat) (cell : Cell) (value : Word) :
    logical (X86TSO.enqueue s cpu (cell, value)) =
      X86TSO.enqueue (logical s) cpu (cell.val, value.toNat) :=
  TSORegions.extend_enqueue indexRegion BitVec.toNat (fun _ => 0) s cpu (cell, value)

theorem logical_step {s u : Machine} {event} (actual : X86TSO.Step s event u) :
    X86TSO.Step (logical s) (event.map logicalEvent) (logical u) :=
  TSORegions.extend_step indexRegion BitVec.toNat (fun _ => 0) actual

theorem logical_execution {s u : Machine} {trace} (actual : Execution X86TSO.Step s trace u) :
    Execution X86TSO.Step (logical s) (trace.map logicalEvent) (logical u) :=
  TSORegions.extend_execution indexRegion BitVec.toNat (fun _ => 0) actual

theorem logical_run (states : Nat → Machine) (labels : Nat → Option (X86TSO.Event Cell Word))
    (actual : Run X86TSO.Step states labels) :
    Run X86TSO.Step (fun turn => logical (states turn)) (fun turn => (labels turn).map logicalEvent) :=
  TSORegions.extend_run indexRegion BitVec.toNat (fun _ => 0) states labels actual

def indexedSchema (schema : TypedFields.Schema) : TypedFields.Schema := fun point =>
  if point < 2^61 then schema (8 * point) else .scalar

theorem indexed_schema_at (schema : TypedFields.Schema) (cell : Cell) :
    indexedSchema schema cell.val = schema (address cell).toNat := by
  simp [indexedSchema, cell.isLt, address_bits]

/-- Initial committed cells AND every pending write have the fixed schema.
The live relation is fixed throughout the theorem; reclamation needs a separate
lifetime argument. This predicate executes no native validation. -/
def Typed (schema : TypedFields.Schema) (live : Nat → Nat → Prop) (s : Machine) : Prop :=
  (∀ cell, TypedFields.Accepts live (schema (address cell).toNat) (s.memory cell).toNat) ∧
    ∀ cpu write, write ∈ s.buffers cpu →
      TypedFields.Accepts live (schema (address write.1).toNat) write.2.toNat

theorem logical_typed (schema : TypedFields.Schema) (live : Nat → Nat → Prop) (s : Machine)
    (typed : Typed schema live s) :
    ConcurrentFields.SharedTyped (indexedSchema schema) live (logical s) := by
  constructor
  · intro point
    by_cases inside : point < 2^61
    · let cell : Cell := ⟨point, inside⟩
      change TypedFields.Accepts live (indexedSchema schema cell.val) ((logical s).memory cell.val)
      rw [indexed_schema_at, logical_memory]
      exact typed.1 cell
    · simp [indexedSchema, inside, TypedFields.Accepts]
  · intro cpu write member
    obtain ⟨original, present, same⟩ := List.mem_map.mp member
    subst write
    change TypedFields.Accepts live (indexedSchema schema original.1.val) original.2.toNat
    rw [indexed_schema_at]
    exact typed.2 cpu original present

theorem typed_of_logical (schema : TypedFields.Schema) (live : Nat → Nat → Prop) (s : Machine)
    (typed : ConcurrentFields.SharedTyped (indexedSchema schema) live (logical s)) : Typed schema live s := by
  constructor
  · intro cell
    have current := typed.1 cell.val
    simpa only [indexed_schema_at, logical_memory] using current
  · intro cpu write member
    have present : TSORegions.extendWrite indexRegion (BitVec.toNat : Word → Nat) write ∈ (logical s).buffers cpu :=
      List.mem_map.mpr ⟨write, member, rfl⟩
    have current := typed.2 cpu _ present
    change TypedFields.Accepts live (indexedSchema schema write.1.val) write.2.toNat at current
    simpa only [indexed_schema_at] using current

theorem typed_step {schema live s u event} (typed : Typed schema live s)
    (actual : X86TSO.Step s event u)
    (written : ConcurrentFields.Written (fun point => TypedFields.Accepts live (indexedSchema schema point))
      (event.map logicalEvent)) : Typed schema live u :=
  typed_of_logical schema live u (ConcurrentFields.typed_shared_step (indexedSchema schema) live
    (logical_step actual) (logical_typed schema live s typed) written)

theorem typed_run {schema live} (states : Nat → Machine) (labels : Nat → Option (X86TSO.Event Cell Word))
    (initial : Typed schema live (states 0)) (actual : Run X86TSO.Step states labels)
    (writers : ∀ turn, ConcurrentFields.Written (fun point => TypedFields.Accepts live (indexedSchema schema point))
      ((labels turn).map logicalEvent)) : ∀ turn, Typed schema live (states turn) := by
  intro turn
  induction turn with
  | zero => exact initial
  | succ turn ih => exact typed_step ih (actual turn) (writers turn)

theorem typed_execution {schema live s u trace} (initial : Typed schema live s)
    (actual : Execution X86TSO.Step s trace u)
    (writers : ∀ event ∈ trace,
      ConcurrentFields.Written (fun point => TypedFields.Accepts live (indexedSchema schema point))
        (some (logicalEvent event))) : Typed schema live u := by
  induction actual with
  | nil => exact initial
  | @cons before middle after event trace first rest ih =>
    have written : ConcurrentFields.Written
        (fun point => TypedFields.Accepts live (indexedSchema schema point)) (event.map logicalEvent) := by
      cases event with
      | none => trivial
      | some event => exact writers event (by simp)
    exact ih (typed_step initial first written)
      (fun event member => writers event (by simp [member]))

theorem typed_read (schema : TypedFields.Schema) (live : Nat → Nat → Prop) (s : Machine)
    (cpu : Nat) (cell : Cell) (typed : Typed schema live s) :
    TypedFields.Accepts live (schema (address cell).toNat) (X86TSO.read s cpu cell).toNat := by
  have current := ConcurrentFields.read_typed (indexedSchema schema) live (logical s) cpu cell.val
    (logical_typed schema live s typed)
  simpa only [indexed_schema_at, logical_read] using current

theorem typed_bytes (schema : TypedFields.Schema) (live : Nat → Nat → Prop) (s : Machine)
    (cpu : Nat) (cell : Cell) (typed : Typed schema live s) :
    TypedFields.Accepts live (schema (address cell).toNat)
      (X86Control.readWord (cpuBytes s cpu) (address cell)).toNat := by
  rw [forwarded_bytes]
  exact typed_read schema live s cpu cell typed

/-- One possible original FIFO flush execution commits a newly issued word
after ALL old pending words, without an empty-buffer premise. This is existence
of a schedule, not eventual completion of every run. -/
theorem flush_enqueued_word (s : Machine) (cpu : Nat) (cell : Cell) (value : Word) :
    let final : Machine :=
      ⟨put (X86TSO.applyWrites (s.buffers cpu) s.memory) cell value, put s.buffers cpu []⟩
    Execution X86TSO.Step (X86TSO.enqueue s cpu (cell, value)) [] final ∧
      X86Control.readWord (pack final.memory) (address cell) = value ∧
      final.buffers cpu = [] ∧ ∀ other, other ≠ cpu → final.buffers other = s.buffers other := by
  refine ⟨X86TSO.flush_after_enqueue s cpu (cell, value), ?_, ?_, ?_⟩
  · simp [read_pack, put]
  · simp [put]
  · intro other different; simp [put, different]

/-- Own-CPU enqueue changes the derived byte view only in the addressed word.
The committed memory remains unchanged; this is the original FIFO forwarding. -/
theorem enqueue_bytes (s : Machine) (cpu : Nat) (cell : Cell) (value : Word) (point : Nat) :
    cpuBytes (X86TSO.enqueue s cpu (cell, value)) cpu point =
      if 8 * cell.val ≤ point ∧ point < 8 * cell.val + 8
      then Bytes.byte value (point - 8 * cell.val) else cpuBytes s cpu point := by
  have memory : X86TSO.applyWrites ((X86TSO.enqueue s cpu (cell, value)).buffers cpu) s.memory =
      put (X86TSO.applyWrites (s.buffers cpu) s.memory) cell value := by
    simp [X86TSO.enqueue, put, X86TSO.apply_append, X86TSO.applyWrites]
  change pack (X86TSO.applyWrites ((X86TSO.enqueue s cpu (cell, value)).buffers cpu) s.memory) point = _
  rw [memory, pack_update]
  rfl

/-- Proof-only reuse of the original buffered/written predicates for a finite
set of cells that every pending and newly issued write must avoid. -/
def Away (regionCells : Cell → Prop) : Nat → Nat → Prop :=
  fun point _ => ∀ cell, regionCells cell → point ≠ cell.val

def Protected (regionCells : Cell → Prop) (s : Machine) : Prop :=
  ConcurrentFields.Buffered (Away regionCells) (logical s)

theorem protected_of_buffers (regionCells : Cell → Prop) (s : Machine)
    (avoid : ∀ cpu write, write ∈ s.buffers cpu → ¬regionCells write.1) : Protected regionCells s := by
  intro cpu write member
  obtain ⟨original, present, same⟩ := List.mem_map.mp member
  subst write
  intro cell inside equal
  have same : original.1 = cell := Fin.ext equal
  exact avoid cpu original present (same ▸ inside)

theorem protected_mono (first second : Cell → Prop) (s : Machine)
    (subset : ∀ cell, second cell → first cell) (safe : Protected first s) : Protected second s :=
  ConcurrentFields.buffered_mono _ _ _ (fun _ _ prior cell inside => prior cell (subset cell inside)) safe

theorem protected_pending (regionCells : Cell → Prop) (s : Machine) (cpu : Nat) (cell : Cell)
    (safe : Protected regionCells s) (inside : regionCells cell) : X86TSO.pending (s.buffers cpu) cell = none := by
  apply X86TSO.pending_avoids
  intro write member same
  have present : TSORegions.extendWrite indexRegion (BitVec.toNat : Word → Nat) write ∈ (logical s).buffers cpu :=
    List.mem_map.mpr ⟨write, member, rfl⟩
  have different := safe cpu _ present cell inside
  exact different (congrArg Fin.val same)

theorem protected_read (regionCells : Cell → Prop) (s : Machine) (cpu : Nat) (cell : Cell)
    (safe : Protected regionCells s) (inside : regionCells cell) : X86TSO.read s cpu cell = s.memory cell := by
  simp [X86TSO.read, protected_pending regionCells s cpu cell safe inside]

theorem protected_step (regionCells : Cell → Prop) {s u : Machine} {event}
    (safe : Protected regionCells s) (actual : X86TSO.Step s event u)
    (written : ConcurrentFields.Written (Away regionCells) (event.map logicalEvent)) :
    Protected regionCells u ∧ ∀ cell, regionCells cell → u.memory cell = s.memory cell := by
  have memoryStep := logical_step actual
  refine ⟨(ConcurrentFields.shared_step (fun _ => True) (Away regionCells)
    (fun _ _ _ _ _ => True.intro) memoryStep True.intro safe written).2, ?_⟩
  intro cell inside
  apply BitVec.eq_of_toNat_eq
  have frame := ConcurrentFields.protected_cell_step cell.val memoryStep
    (ConcurrentFields.buffered_mono _ _ _ (fun _ _ prior => prior cell inside) safe)
    (ConcurrentFields.written_mono _ _ _ (fun _ _ prior => prior cell inside) written)
  simpa only [logical_memory] using frame

theorem protected_bytes (regionCells : Cell → Prop) (s : Machine) (cpu point : Nat)
    (inside : point < 2^64) (safe : Protected regionCells s)
    (covered : regionCells ⟨point / 8, by omega⟩) : cpuBytes s cpu point = pack s.memory point := by
  simp only [cpuBytes, pack, dif_pos inside, X86TSO.applyWrites_at]
  change Bytes.byte (X86TSO.read s cpu ⟨point / 8, by omega⟩) (point % 8) = _
  rw [protected_read regionCells s cpu _ safe covered]

theorem protected_byte_step (regionCells : Cell → Prop) {s u : Machine} {event}
    (safe : Protected regionCells s) (actual : X86TSO.Step s event u)
    (written : ConcurrentFields.Written (Away regionCells) (event.map logicalEvent))
    (cpu point : Nat) (inside : point < 2^64) (covered : regionCells ⟨point / 8, by omega⟩) :
    cpuBytes u cpu point = cpuBytes s cpu point := by
  have next := protected_step regionCells safe actual written
  rw [protected_bytes regionCells u cpu point inside next.1 covered,
    protected_bytes regionCells s cpu point inside safe covered]
  simp only [pack, dif_pos inside, next.2 _ covered]

theorem protected_bytes_cpu (regionCells : Cell → Prop) (s : Machine) (one two point : Nat)
    (inside : point < 2^64) (safe : Protected regionCells s)
    (covered : regionCells ⟨point / 8, by omega⟩) : cpuBytes s one point = cpuBytes s two point :=
  (protected_bytes regionCells s one point inside safe covered).trans
    (protected_bytes regionCells s two point inside safe covered).symm

/-- Proof-only ownership rely: other physical CPUs have no pending writer
into the region. The owner's FIFO may contain ANY old values there. -/
def OtherProtected (regionCells : Cell → Prop) (owner : Nat) (s : Machine) : Prop :=
  ∀ other, other ≠ owner → ∀ write, write ∈ s.buffers other → ¬regionCells write.1

theorem protected_execution (regionCells : Cell → Prop) {s u : Machine} {trace}
    (actual : Execution X86TSO.Step s trace u) (safe : Protected regionCells s)
    (writers : ∀ event ∈ trace, ConcurrentFields.Written (Away regionCells) (some (logicalEvent event))) :
    Protected regionCells u ∧ ∀ cell, regionCells cell → u.memory cell = s.memory cell := by
  induction actual with
  | nil => exact ⟨safe, fun _ _ => rfl⟩
  | @cons s middle u event trace first rest ih =>
    have written : ConcurrentFields.Written (Away regionCells) (event.map logicalEvent) := by
      cases event with
      | none => trivial
      | some event => exact writers event (by simp)
    have next := protected_step regionCells safe first written
    have tail := ih next.1 (fun observed member => writers observed (by simp [member]))
    exact ⟨tail.1, fun cell inside => (tail.2 cell inside).trans (next.2 cell inside)⟩

theorem other_protected_enqueue (regionCells : Cell → Prop) (owner actor : Nat) (s : Machine)
    (write : Cell × Word) (safe : OtherProtected regionCells owner s)
    (allowed : actor = owner ∨ ¬regionCells write.1) :
    OtherProtected regionCells owner (X86TSO.enqueue s actor write) := by
  intro other different item member
  by_cases same : other = actor
  · subst other
    have present : item ∈ s.buffers actor ++ [write] := by simpa [X86TSO.enqueue, put] using member
    rcases List.mem_append.mp present with old | added
    · exact safe actor different item old
    · have equal := List.mem_singleton.mp added
      subst item
      rcases allowed with equal | outside
      · exact False.elim (different equal)
      · exact outside
  · exact safe other different item (by simpa [X86TSO.enqueue, put, same] using member)

theorem other_protected_flush (regionCells : Cell → Prop) (owner actor : Nat) (s : Machine)
    (write : Cell × Word) (rest : List (Cell × Word)) (head : s.buffers actor = write :: rest)
    (safe : OtherProtected regionCells owner s) :
    OtherProtected regionCells owner ⟨put s.memory write.1 write.2, put s.buffers actor rest⟩ := by
  intro other different item member
  by_cases same : other = actor
  · subst other
    apply safe actor different item
    rw [head]
    exact List.mem_cons_of_mem _ (by simpa [put] using member)
  · exact safe other different item (by simpa [put, same] using member)

/-- The existing writer rely protects the OWNER'S forwarded read while its
own old writes may still commit. Other CPUs and all original TSO events remain
quantified; there is no added runtime ownership test or flush operation. -/
theorem other_protected_step (regionCells : Cell → Prop) (owner : Nat) {s u : Machine} {event}
    (actual : X86TSO.Step s event u) (safe : OtherProtected regionCells owner s)
    (written : ConcurrentFields.Written (Away regionCells) (event.map logicalEvent)) :
    OtherProtected regionCells owner u ∧
      ∀ cell, regionCells cell → X86TSO.read u owner cell = X86TSO.read s owner cell := by
  cases actual with
  | load actor cell => exact ⟨safe, fun _ _ => rfl⟩
  | store actor cell value =>
    have outside : ¬regionCells cell := fun inside => written cell inside rfl
    refine ⟨other_protected_enqueue regionCells owner actor s (cell, value) safe (Or.inr outside), ?_⟩
    intro target inside
    apply X86TSO.read_enqueue_away s actor owner (cell, value) target
    intro equal
    have same : cell = target := equal
    exact outside (same.symm ▸ inside)
  | flush actor write rest head =>
    refine ⟨other_protected_flush regionCells owner actor s write rest head safe, ?_⟩
    intro target inside
    by_cases same : actor = owner
    · subst actor
      exact X86TSO.own_flush_read s owner write rest head target
    · have away : write.1 ≠ target := by
        intro equal
        exact safe actor same write (by rw [head]; simp) (equal ▸ inside)
      simp [X86TSO.read, put, Ne.symm same, Ne.symm away]
  | fence actor empty => exact ⟨safe, fun _ _ => rfl⟩
  | exchange actor cell value empty =>
    have outside : ¬regionCells cell := fun inside => written cell inside rfl
    refine ⟨safe, ?_⟩
    intro target inside
    have away : target ≠ cell := fun equal => outside (equal ▸ inside)
    simp [X86TSO.read, put, away]

theorem other_protected_execution (regionCells : Cell → Prop) (owner : Nat) {s u : Machine} {trace}
    (actual : Execution X86TSO.Step s trace u) (safe : OtherProtected regionCells owner s)
    (writers : ∀ event ∈ trace, ConcurrentFields.Written (Away regionCells) (some (logicalEvent event))) :
    OtherProtected regionCells owner u ∧
      ∀ cell, regionCells cell → X86TSO.read u owner cell = X86TSO.read s owner cell := by
  induction actual with
  | nil => exact ⟨safe, fun _ _ => rfl⟩
  | @cons s middle u event trace first rest ih =>
    have written : ConcurrentFields.Written (Away regionCells) (event.map logicalEvent) := by
      cases event with
      | none => trivial
      | some event => exact writers event (by simp)
    have next := other_protected_step regionCells owner first safe written
    have tail := ih next.1 (fun observed member => writers observed (by simp [member]))
    exact ⟨tail.1, fun cell inside => (tail.2 cell inside).trans (next.2 cell inside)⟩

theorem other_protected_run (regionCells : Cell → Prop) (owner : Nat) (states : Nat → Machine)
    (labels : Nat → Option (X86TSO.Event Cell Word)) (actual : Run X86TSO.Step states labels)
    (initial : OtherProtected regionCells owner (states 0))
    (writers : ∀ turn, ConcurrentFields.Written (Away regionCells) ((labels turn).map logicalEvent)) :
    ∀ turn, OtherProtected regionCells owner (states turn) ∧
      ∀ cell, regionCells cell → X86TSO.read (states turn) owner cell = X86TSO.read (states 0) owner cell := by
  intro turn
  induction turn with
  | zero => exact ⟨initial, fun _ _ => rfl⟩
  | succ turn ih =>
    have next := other_protected_step regionCells owner (actual turn) ih.1 (writers turn)
    exact ⟨next.1, fun cell inside => (next.2 cell inside).trans (ih.2 cell inside)⟩

theorem other_protected_drained (regionCells : Cell → Prop) (owner : Nat) (s : Machine)
    (safe : OtherProtected regionCells owner s) (empty : s.buffers owner = []) : Protected regionCells s := by
  apply protected_of_buffers
  intro cpu write member
  by_cases same : cpu = owner
  · subst cpu
    rw [empty] at member
    cases member
  · exact safe cpu same write member

/-- A completed ORIGINAL fence publishes the owner's protected read to every
CPU, including a future migration destination. No new fence is requested. -/
theorem other_protected_fence (regionCells : Cell → Prop) (owner : Nat) {s u : Machine}
    (safe : OtherProtected regionCells owner s) (actual : X86TSO.Step s (some (.fence owner)) u) :
    Protected regionCells u ∧ ∀ cell, regionCells cell → ∀ reader,
      X86TSO.read u reader cell = X86TSO.read s owner cell := by
  obtain ⟨empty, same⟩ := X86TSO.fence_drained actual
  subst u
  have all := other_protected_drained regionCells owner s safe empty
  exact ⟨all, fun cell inside reader =>
    (protected_read regionCells s reader cell all inside).trans (X86TSO.empty_read s owner cell empty).symm⟩

/-- The existing locked exchange also requires an empty owner FIFO. When its
actual write avoids the region, it publishes the same old protected read.
Fetched LOCK opcode/register/flag correctness is a separate ISA obligation. -/
theorem other_protected_exchange (regionCells : Cell → Prop) (owner : Nat) {s u : Machine}
    (safe : OtherProtected regionCells owner s) (cell : Cell) (before value : Word)
    (actual : X86TSO.Step s (some (.exchange owner cell before value)) u)
    (written : ConcurrentFields.Written (Away regionCells) (some (logicalEvent (.exchange owner cell before value)))) :
    Protected regionCells u ∧ ∀ target, regionCells target → ∀ reader,
      X86TSO.read u reader target = X86TSO.read s owner target := by
  have empty : s.buffers owner = [] := by cases actual; assumption
  have all := other_protected_drained regionCells owner s safe empty
  have next := protected_step regionCells all actual written
  refine ⟨next.1, ?_⟩
  intro target inside reader
  rw [protected_read regionCells u reader target next.1 inside, next.2 target inside,
    X86TSO.empty_read s owner target empty]

theorem other_protected_idle_step (regionCells : Cell → Prop) (owner : Nat) {s u : Machine} {event}
    (actual : RuleTSO.WithIdle X86TSO.Step s event u) (safe : OtherProtected regionCells owner s)
    (written : ConcurrentFields.Written (Away regionCells) (event.map logicalEvent)) :
    OtherProtected regionCells owner u ∧
      ∀ cell, regionCells cell → X86TSO.read u owner cell = X86TSO.read s owner cell := by
  rcases actual with ⟨_, rfl⟩ | actual
  · exact ⟨safe, fun _ _ => rfl⟩
  · exact other_protected_step regionCells owner actual safe written

theorem other_protected_idle_run (regionCells : Cell → Prop) (owner : Nat) (states : Nat → Machine)
    (labels : Nat → Option (X86TSO.Event Cell Word)) (actual : Run (RuleTSO.WithIdle X86TSO.Step) states labels)
    (initial : OtherProtected regionCells owner (states 0))
    (writers : ∀ turn, ConcurrentFields.Written (Away regionCells) ((labels turn).map logicalEvent)) :
    ∀ turn, OtherProtected regionCells owner (states turn) ∧
      ∀ cell, regionCells cell → X86TSO.read (states turn) owner cell = X86TSO.read (states 0) owner cell := by
  intro turn
  induction turn with
  | zero => exact ⟨initial, fun _ _ => rfl⟩
  | succ turn ih =>
    have next := other_protected_idle_step regionCells owner (actual turn) ih.1 (writers turn)
    exact ⟨next.1, fun cell inside => (next.2 cell inside).trans (ih.2 cell inside)⟩

theorem protected_idle_step (regionCells : Cell → Prop) {s u : Machine} {event}
    (safe : Protected regionCells s) (actual : RuleTSO.WithIdle X86TSO.Step s event u)
    (written : ConcurrentFields.Written (Away regionCells) (event.map logicalEvent)) :
    Protected regionCells u ∧ ∀ cell, regionCells cell → u.memory cell = s.memory cell := by
  rcases actual with ⟨_, rfl⟩ | actual
  · exact ⟨safe, fun _ _ => rfl⟩
  · exact protected_step regionCells safe actual written

/-- A fixed code region also covers dormant caller/return images. This frame
identity depends on BOTH actual buffer protections and committed-word equality,
not on the region being present in any CPU's current instruction list. -/
theorem protected_byte_frame (regionCells : Cell → Prop) (before after : Machine)
    (one two point : Nat) (inside : point < 2^64)
    (covered : regionCells ⟨point / 8, by omega⟩)
    (first : Protected regionCells before) (second : Protected regionCells after)
    (same : ∀ cell, regionCells cell → after.memory cell = before.memory cell) :
    cpuBytes after two point = cpuBytes before one point := by
  rw [protected_bytes regionCells after two point inside second covered,
    protected_bytes regionCells before one point inside first covered]
  simp only [pack, dif_pos inside, same _ covered]

end Replacement.NativeCells
