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

structure Promotion where
  target : Nat
  offset : Nat

structure Resident where
  prototype : Entry → Option Nat
  promote : Entry → Nat → Option Promotion
  size : Nat → Option Nat

/-- The callback argument points into the object at this byte offset. -/
structure View where
  offset : Nat
  size : Nat

/-- The full prototype object must fit at the authorized position.
An incomplete or inconsistent promotion cannot supply a view. -/
def Resident.resolve (r : Resident) (e : Entry) : Option View := do
  let source ← r.prototype e
  let original ← r.size source
  if original = 0 then none
  else
    match r.promote e source with
    | none => return ⟨0, original⟩
    | some grant =>
      let bytes ← r.size grant.target
      if grant.offset + original ≤ bytes then return ⟨grant.offset, bytes⟩
      else none

/-- Signed bounds on the source register relative to the argument,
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

def Range.rebase (r : Range) (offset : Nat) : Range :=
  ⟨offset + r.lo, offset + r.hi⟩

def check (kernel : Resident) (entry : Entry) (r : Range) (insn : Instruction) : Bool :=
  (kernel.resolve entry).any fun view =>
    (loadWidth insn.opcode).any fun width =>
      fits (r.rebase view.offset) insn.offset width view.size

variable {kernel : Resident} {entry : Entry} {r : Range} {insn : Instruction}
  {bias size width : Nat} {delta : Int} {base : Word}

/-- A view includes the entire member. Only the resident entry can
authorize any bytes beyond it, including bytes before the argument. -/
theorem member_layout (view : kernel.resolve entry = some ⟨bias, size⟩) :
    ∃ source original, kernel.prototype entry = some source ∧
      kernel.size source = some original ∧ 0 < original ∧ bias + original ≤ size ∧
      (original < size → ∃ target, kernel.promote entry source = some ⟨target, bias⟩ ∧
        kernel.size target = some size) := by
  cases arg : kernel.prototype entry with
  | none => simp [Resident.resolve, arg] at view
  | some source =>
    cases layout : kernel.size source with
    | none => simp [Resident.resolve, arg, layout] at view
    | some original =>
      by_cases zero : original = 0
      · simp [Resident.resolve, arg, layout, zero] at view
      refine ⟨source, original, rfl, layout, by omega, ?_⟩
      cases grant : kernel.promote entry source with
      | none =>
        simp [Resident.resolve, arg, layout, zero, grant] at view
        exact ⟨by omega, by intro h; omega⟩
      | some g =>
        cases ty : kernel.size g.target with
        | none => simp [Resident.resolve, arg, layout, zero, grant, ty] at view
        | some bytes =>
          by_cases contained : g.offset + original ≤ bytes
          · simp [Resident.resolve, arg, layout, zero, grant, ty, contained] at view
            obtain ⟨rfl, rfl⟩ := view
            exact ⟨contained, fun _ => ⟨g.target, rfl, ty⟩⟩
          · simp [Resident.resolve, arg, layout, zero, grant, ty, contained] at view

/-- Any accepted access outside the prototype extent requires a distinct
larger type authorized at this very callback argument. -/
theorem larger_view (ok : check kernel entry r insn = true)
    {source original : Nat} (arg : kernel.prototype entry = some source)
    (layout : kernel.size source = some original) (load : loadWidth insn.opcode = some width)
    (outside : fits r insn.offset width original = false) :
    ∃ grant bytes, kernel.promote entry source = some grant ∧ grant.target ≠ source ∧
      kernel.size grant.target = some bytes ∧ grant.offset + original ≤ bytes ∧
      original < bytes := by
  cases view : kernel.resolve entry with
  | none => simp [check, view] at ok
  | some v =>
    obtain ⟨offset, bytes⟩ := v
    obtain ⟨src, n, found, ty, _, contained, grant⟩ := member_layout view
    have same := Option.some.inj (found.symm.trans arg)
    subst src
    have same := Option.some.inj (ty.symm.trans layout)
    subst n
    have fit : fits (r.rebase offset) insn.offset width bytes = true := by
      simpa [check, view, load] using ok
    have larger : original < bytes := by
      simp only [fits, Range.rebase, decide_eq_true_eq, decide_eq_false_iff_not] at fit outside
      omega
    obtain ⟨target, permitted, resolved⟩ := grant larger
    refine ⟨⟨target, offset⟩, bytes, permitted, ?_, resolved, contained, larger⟩
    change target ≠ source
    rintro rfl
    have := Option.some.inj (resolved.symm.trans layout)
    omega

/-- The member address itself cannot wrap. Subtracting its resident
offset recovers the enclosing base, including for a one-byte member. -/
theorem recover_base {arg : Word}
    (view : kernel.resolve entry = some ⟨bias, size⟩)
    (live : base.toNat + size ≤ 2^64)
    (binding : arg = base + BitVec.ofNat 64 bias) :
    arg.toNat = base.toNat + bias ∧ arg.toNat < base.toNat + size ∧
      arg - BitVec.ofNat 64 bias = base := by
  obtain ⟨_, _, _, _, positive, inside, _⟩ := member_layout view
  have small : bias < 2^64 := by omega
  have bound : base.toNat + bias < 2^64 := by omega
  have exactArg : arg.toNat = base.toNat + bias := by
    rw [binding, BitVec.toNat_add, BitVec.toNat_ofNat, Nat.mod_eq_of_lt small, Nat.mod_eq_of_lt bound]
  exact ⟨exactArg, by omega, by rw [binding, BitVec.add_sub_cancel]⟩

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
    (extent : kernel.resolve entry = some ⟨bias, size⟩) (load : loadWidth insn.opcode = some width)
    (left : r.lo ≤ delta) (right : delta ≤ r.hi) :
    0 ≤ bias + delta + insn.offset ∧ bias + delta + insn.offset + width ≤ (size : Int) := by
  have fit : fits (r.rebase bias) insn.offset width size = true := by
    simpa [check, extent, load] using ok
  exact ((fits_iff _ _ _ _).mp fit).2 (bias + delta)
    (by simp [Range.rebase, left]) (by simp [Range.rebase, right])

/-- Every byte addressed by a checked instruction belongs to the
resident object, even when the displacement is negative. -/
theorem access_bytes (ok : check kernel entry r insn = true)
    (extent : kernel.resolve entry = some ⟨bias, size⟩) (load : loadWidth insn.opcode = some width)
    (live : base.toNat + size ≤ 2^64) (left : r.lo ≤ delta) (right : delta ≤ r.hi)
    (i : Nat) (small : i < width) :
    let point := (address base (bias + delta) insn.offset).toNat + i
    base.toNat ≤ point ∧ point < base.toNat + size ∧ point < 2^64 := by
  obtain ⟨low, high⟩ := relative_bounds ok extent load left right
  dsimp only
  rw [address_exact low (by omega)]
  omega

/-- The offset comes from the fetched instruction. The verifier must
supply the actual source register's origin and a sound interval. -/
theorem fetched_read {memory : Bytes.Memory} {pc : Nat} {reg : Word} {readable : Nat → Prop}
    (ok : check kernel entry r (instructionAt memory pc) = true)
    (extent : kernel.resolve entry = some ⟨bias, size⟩)
    (load : loadWidth (instructionAt memory pc).opcode = some width)
    (live : base.toNat + size ≤ 2^64)
    (owned : ∀ j, j < size → readable (base.toNat + j))
    (origin : reg = base + BitVec.ofInt 64 (bias + delta))
    (left : r.lo ≤ delta) (right : delta ≤ r.hi) :
    ∀ i, i < width → readable ((reg + BitVec.ofInt 64 (instructionAt memory pc).offset).toNat + i) := by
  intro i small
  have bounds := access_bytes ok extent load live left right i small
  let point := (address base (bias + delta) (instructionAt memory pc).offset).toNat + i
  change base.toNat ≤ point ∧ point < base.toNat + size ∧ point < 2^64 at bounds
  rw [origin]
  change readable point
  have byte := owned (point - base.toNat) (by omega)
  rwa [Nat.add_sub_of_le bounds.1] at byte

/-- A signed word access from an interior pointer reads exactly the
word at the normalized nonnegative offset in the original object. -/
theorem word_borrow {readable : Nat → Prop} (ok : check kernel entry r insn = true)
    (extent : kernel.resolve entry = some ⟨bias, size⟩) (word : insn.opcode = 0x61)
    (live : base.toNat + size ≤ 2^64)
    (owned : ∀ j, j < size → readable (base.toNat + j))
    (left : r.lo ≤ delta) (right : delta ≤ r.hi)
    (aligned : (address base (bias + delta) insn.offset).toNat % 4 = 0) :
    let index := (bias + delta + insn.offset).toNat
    FieldReader.Borrow readable base size index ∧
      ∀ bytes, Bytes.readNat bytes (address base (bias + delta) insn.offset).toNat =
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

/-- A straight-line callback prefix loads one pointer from R1's context
and adjusts it in place with signed 32-bit immediates. -/
def displacement : Program → Int
  | [] => 0
  | op :: rest => (BitVec.ofNat 32 op.immediate).toInt + displacement rest

local instance (op : Instruction) : Decidable (Encodable op) := by
  unfold Encodable
  infer_instance

/-- Reject unencodable fields, including immediates that would truncate
when written to the eight-byte instruction image. -/
def checkPath (kernel : Resident) (entry : Entry)
    (arg : Instruction) (adds : Program) (read : Instruction) : Bool :=
  let reg := arg.destination
  let d := displacement adds
  (arg :: (adds ++ [read])).all (fun op => decide (Encodable op)) &&
  decide (arg = ⟨0x79, reg, 1, 8 * (entry.argument : Int), 0⟩ ∧ reg < 10) &&
  adds.all (fun op => decide (op = ⟨0x07, reg, 0, 0, op.immediate⟩)) &&
  decide (read.source = reg ∧ read.destination < 10 ∧ read.immediate = 0) &&
  check kernel entry ⟨d, d⟩ read

/-- Register provenance from actual instruction fetches. The context
contract supplies the words indexed by argument number. -/
inductive Carries (code : Bytes.Memory) (args : Nat → Word) (start : Nat) :
    Nat → Nat → Word → Prop where
  | context {reg slot : Nat}
      (fetch : instructionAt code start = ⟨0x79, reg, 1, 8 * (slot : Int), 0⟩) :
      Carries code args start (start + 8) reg (args slot)
  | add {pc reg value imm}
      (before : Carries code args start pc reg value)
      (fetch : instructionAt code pc = ⟨0x07, reg, 0, 0, imm⟩) :
      Carries code args start (pc + 8) reg (value + (BitVec.ofNat 32 imm).signExtend 64)

private theorem Carries.later {code args start pc reg value}
    (path : Carries code args start pc reg value) : start < pc := by
  induction path <;> omega

/-- With the same context, entry PC and load PC, two derivations must
agree on both the callback register and its value. -/
theorem Carries.unique {code args start pc reg value other alternative}
    (path : Carries code args start pc reg value)
    (second : Carries code args start pc other alternative) :
    reg = other ∧ value = alternative := by
  induction path generalizing other alternative with
  | context first =>
    cases second with
    | context next =>
      have same := first.symm.trans next
      simp only [Instruction.mk.injEq] at same
      obtain ⟨_, rfl, _, slots, _⟩ := same
      exact ⟨rfl, congrArg args (by omega)⟩
    | add before _ => have := before.later; omega
  | add before first ih =>
    cases second with
    | context _ => have := before.later; omega
    | add old next =>
      obtain ⟨rfl, rfl⟩ := ih old
      have same := first.symm.trans next
      simp only [Instruction.mk.injEq] at same
      rw [same.2.2.2.2]
      exact ⟨rfl, rfl⟩

private theorem carry_adds {code args start pc reg value} {adds : Program} {read : Instruction}
    (before : Carries code args start pc reg value)
    (image : Image code pc (adds ++ [read]))
    (valid : ∀ op ∈ adds ++ [read], Encodable op)
    (shape : adds.all (fun op => decide (op = ⟨0x07, reg, 0, 0, op.immediate⟩)) = true) :
    Carries code args start (pc + 8 * adds.length) reg
      (value + BitVec.ofInt 64 (displacement adds)) ∧
    instructionAt code (pc + 8 * adds.length) = read := by
  induction adds generalizing pc value with
  | nil =>
    have last := fetched_instruction code pc read (valid read (by simp))
      (image_head code pc read [] image)
    simpa [displacement] using And.intro before last
  | cons op rest ih =>
    have head := fetched_instruction code pc op (valid op (by simp))
      (image_head code pc op (rest ++ [read]) image)
    rw [List.all_cons] at shape
    obtain ⟨step, tail⟩ := Bool.and_eq_true_iff.mp shape
    have next := Carries.add before (head.trans (of_decide_eq_true step))
    have result := ih next (image_tail code pc op (rest ++ [read]) image)
      (fun x member => valid x (List.mem_cons_of_mem _ member)) tail
    rw [List.length_cons, Nat.mul_succ, Nat.add_comm (8 * rest.length), ← Nat.add_assoc,
      displacement, BitVec.ofInt_add, ← BitVec.add_assoc]
    exact result

/-- For this prefix the register origin and its singleton interval are
conclusions. No caller-supplied delta or final register fact is needed. -/
theorem path_read {code : Bytes.Memory} {args : Nat → Word} {pc : Nat}
    {arg read : Instruction} {adds : Program} {readable : Nat → Prop}
    (image : Image code pc (arg :: (adds ++ [read])))
    (ok : checkPath kernel entry arg adds read = true)
    (extent : kernel.resolve entry = some ⟨bias, size⟩)
    (binding : args entry.argument = base + BitVec.ofNat 64 bias)
    (live : base.toNat + size ≤ 2^64)
    (owned : ∀ j, j < size → readable (base.toNat + j)) :
    let atLoad := pc + 8 + 8 * adds.length
    let op := instructionAt code atLoad
    let value := args entry.argument + BitVec.ofInt 64 (displacement adds)
    op = read ∧ Carries code args pc atLoad op.source value ∧
    ∃ bytes, loadWidth op.opcode = some bytes ∧
      ∀ i, i < bytes → readable ((value + BitVec.ofInt 64 op.offset).toNat + i) := by
  simp only [checkPath, Bool.and_eq_true, decide_eq_true_eq] at ok
  obtain ⟨⟨⟨⟨all, first, _⟩, shape⟩, source, _, _⟩, bounds⟩ := ok
  have valid : ∀ op ∈ arg :: (adds ++ [read]), Encodable op := by
    simpa only [List.all_eq_true, decide_eq_true_eq] using all
  have head := fetched_instruction code pc arg (valid arg (by simp))
    (image_head code pc arg (adds ++ [read]) image)
  have initial := Carries.context (args := args) (slot := entry.argument) (head.trans first)
  obtain ⟨carried, fetched⟩ := carry_adds initial (image_tail code pc arg (adds ++ [read]) image)
    (fun x member => valid x (List.mem_cons_of_mem _ member)) shape
  dsimp only
  refine ⟨fetched, ?_, ?_⟩
  · rw [fetched, source]
    exact carried
  cases widthEq : loadWidth read.opcode with
  | none => simp [check, extent, widthEq] at bounds
  | some bytes =>
    refine ⟨bytes, by rw [fetched, widthEq], ?_⟩
    exact fetched_read (r := ⟨displacement adds, displacement adds⟩)
      (pc := pc + 8 + 8 * adds.length) (memory := code) (delta := displacement adds)
      (by rw [fetched]; exact bounds) extent (by rw [fetched, widthEq]) live owned
      (by rw [binding, BitVec.add_assoc, BitVec.ofInt_add, BitVec.ofInt_natCast])
      (Int.le_refl _) (Int.le_refl _)

section

private def callback : Entry := ⟨1, 2, 1⟩
private def layout : Resident :=
  ⟨fun e => if e = callback then some 0 else none, fun _ _ => none, fun _ => some 12⟩
private def sample : Instruction := ⟨0x79, 2, 1, 8, 0⟩
private def previous : Instruction := ⟨0x61, 0, 2, -4, 0⟩
private def advance : Instruction := ⟨0x07, 2, 0, 0, 8⟩

-- Advance eight bytes, then subtract four using a signed immediate.
example : checkPath layout callback sample [advance, {advance with immediate := 0xfffffffc}]
    previous = true := by decide
example : checkPath layout callback sample [] previous = false := by decide
example : checkPath layout callback {sample with offset := 0} [advance] previous = false := by decide
example : checkPath layout callback sample [{advance with destination := 1}] previous = false := by decide
example : checkPath layout callback sample [advance] {previous with source := 1} = false := by decide
example : checkPath layout callback sample [{advance with immediate := 2^32 + 8}]
    previous = false := by decide

/- Two callbacks share the same prototype. Only one receives a member
eight bytes into a twenty-byte enclosing object. -/
private def embedded (offset : Nat) : Resident :=
  ⟨fun _ => some 0,
   fun e src => if e = callback ∧ src = 0 then some ⟨1, offset⟩ else none,
   fun t => if t = 0 then some 12 else if t = 1 then some 20 else none⟩

private def back : Instruction := {advance with immediate := 0xfffffff8}
private def first : Instruction := {previous with offset := 0}

example : checkPath (embedded 8) callback sample [back] first = true ∧
    checkPath (embedded 8) {callback with member := 3} sample [back] first = false ∧
    checkPath (embedded 8) callback sample [back] previous = false := by decide

-- The last word fits at +8 from the member. At +12 the load would
-- extend the object by the member offset a second time.
example : checkPath (embedded 8) callback sample [advance] first = true ∧
    checkPath (embedded 8) callback sample [] {first with offset := 12} = false ∧
    checkPath (embedded 9) callback sample [] first = false := by decide

end

end Replacement.EBPFOS.SafeEntry
