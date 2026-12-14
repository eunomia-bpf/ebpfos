import Instances.EBPFOS.FieldReader

/-! Object bounds for operation-table entry loads. The resident subsystem
resolves the callback argument and any permitted enclosing type. The
component supplies the access, never the size of the object it names. -/
namespace Replacement.EBPFOS.SafeEntry

open Scalar

/-- The member identifies the callback slot, not just its prototype. -/
structure Entry where
  table : Nat
  member : Nat
  argument : Nat
  deriving DecidableEq

structure Resident where
  prototype : Entry → Option Nat
  promote : Entry → Nat → Option Nat
  size : Nat → Option Nat

/-- A missing promotion keeps the prototype type. A missing layout
cannot be replaced by a component declaration. -/
def Resident.extent (r : Resident) (e : Entry) : Option Nat := do
  let source ← r.prototype e
  r.size ((r.promote e source).getD source)

/-- Signed bounds on the source register relative to the entry base,
before applying the signed displacement in the load. -/
structure Range where
  lo : Int
  hi : Int

def fits (r : Range) (off : Int) (width size : Nat) : Bool :=
  decide (r.lo ≤ r.hi ∧ -off ≤ r.lo ∧ r.hi ≤ (size : Int) - width - off)

theorem fits_iff (r : Range) (off : Int) (width size : Nat) :
    fits r off width size = true ↔ r.lo ≤ r.hi ∧
      ∀ delta, r.lo ≤ delta → delta ≤ r.hi →
        0 ≤ delta + off ∧ delta + off + width ≤ (size : Int) := by
  rw [fits, decide_eq_true_eq]
  constructor
  · rintro ⟨ordered, low, high⟩
    exact ⟨ordered, fun delta left right => by omega⟩
  · rintro ⟨ordered, all⟩
    have low := (all r.lo (Int.le_refl _) ordered).1
    have high := (all r.hi ordered (Int.le_refl _)).2
    omega

/-- Ordinary unsigned LDX memory widths, in bytes. -/
def loadWidth : Nat → Option Nat
  | 0x71 => some 1
  | 0x69 => some 2
  | 0x61 => some 4
  | 0x79 => some 8
  | _ => none

def check (kernel : Resident) (entry : Entry) (r : Range) (insn : Instruction) : Bool :=
  (kernel.extent entry).any fun size =>
    (loadWidth insn.opcode).any fun width => fits r insn.offset width size

variable {kernel : Resident} {entry : Entry} {r : Range} {insn : Instruction}
  {size width : Nat} {delta : Int} {base : Word}

/-- Any accepted access that would exceed the declared source extent
requires a distinct resident promotion at this very callback argument. -/
theorem larger_view (ok : check kernel entry r insn = true)
    {source original : Nat} (arg : kernel.prototype entry = some source)
    (layout : kernel.size source = some original) (load : loadWidth insn.opcode = some width)
    (outside : fits r insn.offset width original = false) :
    ∃ target bytes, kernel.promote entry source = some target ∧ target ≠ source ∧
      kernel.size target = some bytes ∧ original < bytes := by
  cases promote : kernel.promote entry source with
  | none => simp [check, Resident.extent, arg, promote, layout, load, outside] at ok
  | some target =>
    cases ty : kernel.size target with
    | none => simp [check, Resident.extent, arg, promote, ty] at ok
    | some bytes =>
      have fit : fits r insn.offset width bytes = true := by
        simpa [check, Resident.extent, arg, promote, ty, load] using ok
      have larger : original < bytes := by
        simp only [fits, decide_eq_true_eq, decide_eq_false_iff_not] at fit outside
        omega
      refine ⟨target, bytes, rfl, ?_, ty, larger⟩
      rintro rfl
      have eq := Option.some.inj (ty.symm.trans layout)
      omega

/-- The register addition and the instruction displacement use 64-bit
arithmetic. Only the final effective address is used for the load. -/
def address (base : Word) (delta off : Int) : Word :=
  base + BitVec.ofInt 64 delta + BitVec.ofInt 64 off

private theorem address_exact {off : Int}
    (low : 0 ≤ delta + off) (high : (base.toNat : Int) + (delta + off) < 2^64) :
    (address base delta off).toNat = base.toNat + (delta + off).toNat := by
  have eq : BitVec.ofInt 64 (delta + off) = BitVec.ofNat 64 (delta + off).toNat := by
    rw [← BitVec.ofInt_natCast, Int.toNat_of_nonneg low]
  rw [address, BitVec.add_assoc, ← BitVec.ofInt_add, eq, BitVec.toNat_add, BitVec.toNat_ofNat]
  omega

private theorem relative_bounds (ok : check kernel entry r insn = true)
    (extent : kernel.extent entry = some size) (load : loadWidth insn.opcode = some width)
    (left : r.lo ≤ delta) (right : delta ≤ r.hi) :
    0 ≤ delta + insn.offset ∧ delta + insn.offset + width ≤ (size : Int) := by
  have fit : fits r insn.offset width size = true := by simpa [check, extent, load] using ok
  exact ((fits_iff _ _ _ _).mp fit).2 delta left right

/-- Every byte addressed by a checked instruction belongs to the
resident object, even when the displacement is negative. -/
theorem access_bytes (ok : check kernel entry r insn = true)
    (extent : kernel.extent entry = some size) (load : loadWidth insn.opcode = some width)
    (live : base.toNat + size ≤ 2^64) (left : r.lo ≤ delta) (right : delta ≤ r.hi)
    (i : Nat) (small : i < width) :
    let point := (address base delta insn.offset).toNat + i
    base.toNat ≤ point ∧ point < base.toNat + size ∧ point < 2^64 := by
  obtain ⟨low, high⟩ := relative_bounds ok extent load left right
  dsimp only
  rw [address_exact low (by omega)]
  omega

/-- The offset comes from the fetched instruction. The verifier must
supply the actual source register's origin and a sound interval. -/
theorem fetched_read {memory : Bytes.Memory} {pc : Nat} {reg : Word} {readable : Nat → Prop}
    (ok : check kernel entry r (instructionAt memory pc) = true)
    (extent : kernel.extent entry = some size)
    (load : loadWidth (instructionAt memory pc).opcode = some width)
    (live : base.toNat + size ≤ 2^64)
    (owned : ∀ j, j < size → readable (base.toNat + j))
    (origin : reg = base + BitVec.ofInt 64 delta)
    (left : r.lo ≤ delta) (right : delta ≤ r.hi) :
    ∀ i, i < width → readable ((reg + BitVec.ofInt 64 (instructionAt memory pc).offset).toNat + i) := by
  intro i small
  have bounds := access_bytes ok extent load live left right i small
  let point := (address base delta (instructionAt memory pc).offset).toNat + i
  change base.toNat ≤ point ∧ point < base.toNat + size ∧ point < 2^64 at bounds
  rw [origin]
  change readable point
  have byte := owned (point - base.toNat) (by omega)
  rwa [Nat.add_sub_of_le bounds.1] at byte

/-- A signed word access from an interior pointer reads exactly the
word at the normalized nonnegative offset in the original object. -/
theorem word_borrow {readable : Nat → Prop} (ok : check kernel entry r insn = true)
    (extent : kernel.extent entry = some size) (word : insn.opcode = 0x61)
    (live : base.toNat + size ≤ 2^64)
    (owned : ∀ j, j < size → readable (base.toNat + j))
    (left : r.lo ≤ delta) (right : delta ≤ r.hi)
    (aligned : (address base delta insn.offset).toNat % 4 = 0) :
    let index := (delta + insn.offset).toNat
    FieldReader.Borrow readable base size index ∧
      ∀ bytes, Bytes.readNat bytes (address base delta insn.offset).toNat =
        Bytes.readNat bytes (base.toNat + index) := by
  have load : loadWidth insn.opcode = some 4 := by
    rw [word]
    rfl
  obtain ⟨low, high⟩ := relative_bounds ok extent load left right
  have exactAddr := address_exact (base := base) low (by omega)
  rw [exactAddr] at aligned
  exact ⟨⟨live, by omega, aligned, owned⟩, fun _ => by rw [exactAddr]⟩

/- The same displacement can recover an earlier field of a record
or precede its start. Checking just one possible register value misses
the bad endpoint in each of the last two ranges. -/
example : fits ⟨8, 8⟩ (-4) 4 12 = true ∧ fits ⟨0, 0⟩ (-4) 4 12 = false := by decide
example : fits ⟨4, 12⟩ (-4) 4 12 = true ∧ fits ⟨8, 8⟩ 0 8 12 = false := by decide
example : fits ⟨3, 12⟩ (-4) 4 12 = false ∧ fits ⟨4, 13⟩ (-4) 4 12 = false := by decide

end Replacement.EBPFOS.SafeEntry
