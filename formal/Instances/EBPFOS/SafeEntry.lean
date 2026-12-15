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

/-- A half-open interval of byte offsets from a callback argument.
The enclosing base can differ between registrations of one function. -/
structure Window where
  lo : Int
  hi : Int

def View.window (v : View) : Window :=
  ⟨-(v.offset : Int), (v.size : Int) - v.offset⟩

def Window.intersect (a b : Window) : Window :=
  ⟨max a.lo b.lo, min a.hi b.hi⟩

def Window.accepts (w : Window) (r : Range) (op : Instruction) : Bool :=
  (loadWidth op.opcode).any fun (bytes : Nat) =>
    decide (r.lo ≤ r.hi ∧ w.lo ≤ r.lo + op.offset ∧ r.hi + op.offset + bytes ≤ w.hi)

private theorem one_window {v : View} (found : kernel.resolve entry = some v) :
    v.window.accepts r insn = check kernel entry r insn := by
  cases h : loadWidth insn.opcode with
  | none => simp [Window.accepts, check, found, h]
  | some n =>
    rw [Bool.eq_iff_iff]
    simp only [Window.accepts, View.window, check, found, h, fits, Range.rebase,
      Option.any_some, decide_eq_true_eq]
    omega

theorem Window.intersect_accepts (a b : Window) :
    (a.intersect b).accepts r insn = (a.accepts r insn && b.accepts r insn) := by
  cases h : loadWidth insn.opcode with
  | none => simp [accepts, h]
  | some n =>
    rw [Bool.eq_iff_iff]
    simp only [accepts, h, Option.any_some, intersect, Bool.and_eq_true, decide_eq_true_eq]
    omega

/-- The resident registration set must be complete. Both an empty set
and an unresolved registration fail closed. -/
def sharedWindow (kernel : Resident) : List Entry → Option Window
  | [] => none
  | e :: rest => do
    let view ← kernel.resolve e
    if rest.isEmpty then return view.window
    return view.window.intersect (← sharedWindow kernel rest)

variable {entries : List Entry}

theorem shared_iff :
    (sharedWindow kernel entries).any (fun w => w.accepts r insn) = true ↔
      entries ≠ [] ∧ ∀ e ∈ entries, check kernel e r insn = true := by
  induction entries with
  | nil => simp [sharedWindow]
  | cons e rest ih =>
    cases h : kernel.resolve e with
    | none => simp [sharedWindow, h, check]
    | some v =>
      cases rest with
      | nil => simp [sharedWindow, h, one_window h]
      | cons a tail =>
        have sub : (sharedWindow kernel (a :: tail)).any (fun w => w.accepts r insn) = true ↔
            ∀ x ∈ a :: tail, check kernel x r insn = true := by simpa using ih
        rw [List.forall_mem_cons, ← sub, sharedWindow]
        cases rest : sharedWindow kernel (a :: tail) <;>
          simp [h, rest, Window.intersect_accepts, one_window h]

private def byteLoad : Instruction := ⟨0x71, 0, 1, 0, 0⟩

private theorem byte_at (w : Window) (i : Int) :
    w.accepts ⟨i, i⟩ byteLoad = true ↔ w.lo ≤ i ∧ i < w.hi := by
  simp [Window.accepts, byteLoad, loadWidth]
  omega

/-- Even an intersection of different enclosing objects contains
the first byte of the argument. -/
theorem argument_byte {w : Window} (ok : sharedWindow kernel entries = some w) :
    w.lo ≤ 0 ∧ 0 < w.hi := by
  rw [← byte_at]
  have resolved : entries ≠ [] ∧ ∀ e ∈ entries, ∃ v, kernel.resolve e = some v := by
    induction entries generalizing w with
    | nil => simp [sharedWindow] at ok
    | cons e rest ih =>
      rw [sharedWindow] at ok
      cases h : kernel.resolve e with
      | none => simp [h] at ok
      | some v =>
        refine ⟨List.cons_ne_nil _ _, ?_⟩
        rw [List.forall_mem_cons]
        refine ⟨⟨v, h⟩, ?_⟩
        cases rest with
        | nil => simp
        | cons a tail =>
          cases sub : sharedWindow kernel (a :: tail) with
          | none => simp [h, sub] at ok
          | some t => exact (ih sub).2
  have all : (sharedWindow kernel entries).any
      (fun t => t.accepts ⟨0, 0⟩ byteLoad) = true := by
    refine shared_iff.mpr ⟨resolved.1, ?_⟩
    intro e mem
    obtain ⟨⟨bias, size⟩, found⟩ := resolved.2 e mem
    obtain ⟨_, _, _, _, positive, contained, _⟩ := member_layout found
    rw [← one_window found, byte_at]
    simp only [View.window]
    omega
  simpa [ok] using all

private theorem covers_iff {old new : Window} (valid : old.lo ≤ 0 ∧ 0 < old.hi) :
    (∀ (range : Range) (op : Instruction), old.accepts range op = true →
      new.accepts range op = true) ↔ new.lo ≤ old.lo ∧ old.hi ≤ new.hi := by
  constructor
  · intro preserve
    obtain ⟨low, high⟩ := valid
    have first := (byte_at new old.lo).mp
      (preserve _ _ ((byte_at old old.lo).mpr (by omega)))
    have last := (byte_at new (old.hi - 1)).mp
      (preserve _ _ ((byte_at old (old.hi - 1)).mpr (by omega)))
    omega
  · intro covers range op valid
    cases h : loadWidth op.opcode with
    | none => simp [Window.accepts, h] at valid
    | some n =>
      simp only [Window.accepts, h, Option.any_some, decide_eq_true_eq] at valid ⊢
      omega

/-- A new registration set preserves all previous byte bounds exactly
when it still admits the first and last bytes of the old window.
Context slot agreement is checked separately by checkSharedPath. -/
theorem reuse_iff {old new : Window} (ok : sharedWindow kernel entries = some old) :
    (∀ (range : Range) (op : Instruction), old.accepts range op = true →
      new.accepts range op = true) ↔ new.lo ≤ old.lo ∧ old.hi ≤ new.hi := by
  exact covers_iff (argument_byte ok)

/-- Intersect new registrations with an already resolved window.
A removed registration may still restrict this candidate. -/
private def extend (kernel : Resident) (old : Window) : List Entry → Option Window
  | [] => some old
  | e :: rest => do
    let v ← kernel.resolve e
    return v.window.intersect (← extend kernel old rest)

private theorem extend_bounds {old w : Window} (valid : old.lo ≤ 0 ∧ 0 < old.hi)
    {added : List Entry} (found : extend kernel old added = some w) :
    (w.lo ≤ 0 ∧ 0 < w.hi) ∧ ∀ range op, w.accepts range op = true →
      old.accepts range op = true ∧ ∀ e ∈ added, check kernel e range op = true := by
  induction added generalizing w with
  | nil =>
    simp only [extend, Option.some.injEq] at found
    subst w
    exact ⟨valid, fun _ _ h => ⟨h, by simp⟩⟩
  | cons e rest ih =>
    cases head : kernel.resolve e with
    | none => simp [extend, head] at found
    | some v =>
      cases tail : extend kernel old rest with
      | none => simp [extend, head, tail] at found
      | some t =>
        have eq : v.window.intersect t = w := by simpa [extend, head, tail] using found
        subst w
        obtain ⟨ht, keep⟩ := ih tail
        have hv := argument_byte (kernel := kernel) (entries := [e]) (w := v.window)
          (by simp [sharedWindow, head])
        constructor
        · simp only [Window.intersect]
          omega
        · intro range op ok
          rw [Window.intersect_accepts, Bool.and_eq_true, one_window head] at ok
          obtain ⟨prior, restOk⟩ := keep range op ok.2
          exact ⟨prior, List.forall_mem_cons.mpr ⟨ok.1, restOk⟩⟩

/-- Check both endpoint witnesses against the current registrations.
The two entries may coincide. -/
def checkEnds (kernel : Resident) (next : List Entry) (w : Window) (left right : Entry) : Bool :=
  decide (left ∈ next ∧ right ∈ next) &&
    (kernel.resolve left).any (fun v => v.window.lo == w.lo) &&
    (kernel.resolve right).any (fun v => v.window.hi == w.hi)

private theorem member_bounds {w : Window} (known : sharedWindow kernel entries = some w)
    {e : Entry} {v : View} (mem : e ∈ entries) (found : kernel.resolve e = some v) :
    v.window.lo ≤ w.lo ∧ w.hi ≤ v.window.hi := by
  apply (reuse_iff known).mp
  intro range op ok
  rw [one_window found]
  exact (shared_iff.mp (by simpa [known] using ok :
    (sharedWindow kernel entries).any (fun a => a.accepts range op) = true)).2 e mem

private theorem exact_of_bounds {next : List Entry} {w : Window} {left right : Entry}
    (valid : w.lo ≤ 0 ∧ 0 < w.hi)
    (bounds : ∀ range op, w.accepts range op = true → ∀ e ∈ next, check kernel e range op = true)
    (ok : checkEnds kernel next w left right = true) :
    sharedWindow kernel next = some w := by
  obtain ⟨l, fl⟩ : ∃ v, kernel.resolve left = some v := by
    cases h : kernel.resolve left <;> simp [checkEnds, h] at ok ⊢
  obtain ⟨r, fr⟩ : ∃ v, kernel.resolve right = some v := by
    cases h : kernel.resolve right <;> simp [checkEnds, h] at ok ⊢
  simp only [checkEnds, fl, fr, Bool.and_eq_true, decide_eq_true_eq, Option.any_some,
    beq_iff_eq] at ok
  obtain ⟨⟨⟨hl, hr⟩, low⟩, high⟩ := ok
  have keep {range : Range} {op : Instruction} (accepted : w.accepts range op = true) :
      (sharedWindow kernel next).any (fun t => t.accepts range op) = true := by
    exact shared_iff.mpr ⟨List.ne_nil_of_mem hl, bounds range op accepted⟩
  cases result : sharedWindow kernel next with
  | none =>
    have hit := keep ((byte_at w 0).mpr valid)
    simp [result] at hit
  | some t =>
    have outer := (covers_iff (new := t) valid).mp (fun _ _ h => by simpa [result] using keep h)
    have x := member_bounds result hl fl
    have y := member_bounds result hr fr
    have lo : t.lo = w.lo := by omega
    have hi : t.hi = w.hi := by omega
    apply congrArg some
    cases t
    cases w
    simp only [Window.mk.injEq]
    exact ⟨lo, hi⟩

/-- For a candidate computed over a superset, both endpoint checks
force the exact window, including any newly available bytes. -/
theorem checked_ends_exact {next : List Entry} {w : Window} {left right : Entry}
    (known : sharedWindow kernel entries = some w) (sub : ∀ e ∈ next, e ∈ entries)
    (ok : checkEnds kernel next w left right = true) :
    sharedWindow kernel next = some w := by
  refine exact_of_bounds (argument_byte known) ?_ ok
  intro range op accepted e mem
  exact (shared_iff.mp (by simpa [known] using accepted :
    (sharedWindow kernel entries).any (fun t => t.accepts range op) = true)).2 e (sub e mem)

private theorem end_found {w : Window} (known : sharedWindow kernel entries = some w)
    (bound : Window → Int)
    (pick : ∀ a b, bound (a.intersect b) = bound a ∨ bound (a.intersect b) = bound b) :
    ∃ e ∈ entries, ∃ v, kernel.resolve e = some v ∧ bound v.window = bound w := by
  induction entries generalizing w with
  | nil => simp [sharedWindow] at known
  | cons e rest ih =>
    cases found : kernel.resolve e with
    | none => simp [sharedWindow, found] at known
    | some v =>
      cases rest with
      | nil =>
        simp [sharedWindow, found] at known
        exact ⟨e, by simp, v, found, congrArg bound known⟩
      | cons a tail =>
        rw [sharedWindow] at known
        cases sub : sharedWindow kernel (a :: tail) with
        | none => simp [found, sub] at known
        | some t =>
          simp [found, sub] at known
          subst w
          rcases pick v.window t with first | later
          · exact ⟨e, by simp, v, found, first.symm⟩
          · obtain ⟨other, mem, u, hu, same⟩ := ih sub
            exact ⟨other, List.mem_cons_of_mem _ mem, u, hu, same.trans later.symm⟩

/-- Two current registrations suffice exactly when removing entries
has left both candidate endpoints unchanged. -/
theorem ends_iff {next : List Entry} {w : Window}
    (known : sharedWindow kernel entries = some w) (sub : ∀ e ∈ next, e ∈ entries) :
    (∃ left right, checkEnds kernel next w left right = true) ↔
      sharedWindow kernel next = some w := by
  constructor
  · rintro ⟨left, right, ok⟩
    exact checked_ends_exact known sub ok
  · intro exactWindow
    obtain ⟨left, hl, l, fl, lo⟩ := end_found exactWindow Window.lo
      (fun a b => by simp only [Window.intersect]; omega)
    obtain ⟨right, hr, r, fr, hi⟩ := end_found exactWindow Window.hi
      (fun a b => by simp only [Window.intersect]; omega)
    exact ⟨left, right, by simp [checkEnds, hl, hr, fl, fr, lo, hi]⟩

/-- A hint can select two registrations to recheck. If either fails,
a full scan recovers the exact new window even after removals. -/
def refresh (kernel : Resident) (prior next : List Entry) (old : Window)
    (left right : Entry) : Option Window :=
  let added := next.filter fun e => decide (e ∉ prior)
  match extend kernel old added with
  | none => sharedWindow kernel next
  | some w =>
    if checkEnds kernel next w left right then some w else sharedWindow kernel next

/-- Only retained entries that are still live need a stable view.
Removed entries can leave either endpoint too narrow, even when
their old view no longer resolves in the new layout. -/
theorem refresh_across {target : Resident} {old : Window} {retained next : List Entry}
    (known : sharedWindow kernel entries = some old)
    (stable : ∀ e ∈ next, e ∈ retained → e ∈ entries ∧ target.resolve e = kernel.resolve e)
    (left right : Entry) :
    refresh target retained next old left right = sharedWindow target next := by
  simp only [refresh]
  cases candidate : extend target old (next.filter fun e => decide (e ∉ retained)) with
  | none => rfl
  | some w =>
    change (if checkEnds target next w left right then some w else sharedWindow target next) = _
    split
    · rename_i hints
      obtain ⟨valid, keep⟩ := extend_bounds (argument_byte known) candidate
      refine (exact_of_bounds valid ?_ hints).symm
      intro range op accepted e mem
      obtain ⟨prior, added⟩ := keep range op accepted
      by_cases seen : e ∈ retained
      · obtain ⟨oldMem, same⟩ := stable e mem seen
        have h := (shared_iff.mp (by simpa [known] using prior :
          (sharedWindow kernel entries).any (fun a => a.accepts range op) = true)).2 e oldMem
        simpa only [check, same] using h
      · exact added e (by simp [mem, seen])
    · rfl

theorem refresh_eq {old : Window} (known : sharedWindow kernel entries = some old)
    (next : List Entry) (left right : Entry) :
    refresh kernel entries next old left right = sharedWindow kernel next :=
  refresh_across known (fun _ _ h => ⟨h, rfl⟩) left right

/-- The prototype and the optional enclosing type are the only size
dependencies of a registration. The resident change set can include
extra types, for example when a layout is rebuilt without resizing. -/
private def unaffected (kernel : Resident) (changed : Nat → Bool) (e : Entry) : Bool :=
  match kernel.prototype e with
  | none => true
  | some src => !changed src && !(kernel.promote e src).any (fun g => changed g.target)

/-- For a size table update with fixed bindings, revisit new entries
and those depending on a changed size. The hints refer to the new
layout, even when the registration list itself did not change. -/
def refreshSizes (kernel : Resident) (sizes : Nat → Option Nat) (changed : Nat → Bool)
    (prior next : List Entry) (old : Window) (left right : Entry) : Option Window :=
  refresh {kernel with size := sizes} (prior.filter (unaffected kernel changed))
    next old left right

private theorem unaffected_view {sizes : Nat → Option Nat} {changed : Nat → Bool}
    (complete : ∀ t, changed t = false → sizes t = kernel.size t)
    (e : Entry) (kept : e ∈ entries.filter (unaffected kernel changed)) :
    e ∈ entries ∧ Resident.resolve {kernel with size := sizes} e = kernel.resolve e := by
  obtain ⟨mem, clean⟩ := List.mem_filter.mp kept
  refine ⟨mem, ?_⟩
  cases src : kernel.prototype e with
  | none => simp [Resident.resolve, src]
  | some t =>
    cases binding : kernel.promote e t with
    | none =>
      simp [unaffected, src, binding] at clean
      simp [Resident.resolve, src, binding, complete t clean]
    | some g =>
      simp [unaffected, src, binding] at clean
      simp [Resident.resolve, src, binding, complete t clean.1, complete g.target clean.2]

theorem refreshSizes_eq {old : Window} {sizes : Nat → Option Nat} {changed : Nat → Bool}
    (known : sharedWindow kernel entries = some old)
    (complete : ∀ t, changed t = false → sizes t = kernel.size t)
    (next : List Entry) (left right : Entry) :
    refreshSizes kernel sizes changed entries next old left right =
      sharedWindow {kernel with size := sizes} next := by
  unfold refreshSizes
  refine refresh_across known ?_ left right
  exact fun e _ => unaffected_view complete e

/-- Reject unencodable fields, including immediates that would truncate
when written to the eight-byte instruction image. -/
private def pathShape
    (arg : Instruction) (adds : Program) (read : Instruction) : Bool :=
  let reg := arg.destination
  (arg :: (adds ++ [read])).all (fun op => decide (Encodable op)) &&
  decide (arg = ⟨0x79, reg, 1, arg.offset, 0⟩ ∧ reg < 10) &&
  adds.all (fun op => decide (op = ⟨0x07, reg, 0, 0, op.immediate⟩)) &&
  decide (read.source = reg ∧ read.destination < 10 ∧ read.immediate = 0)

def checkPath (kernel : Resident) (entry : Entry)
    (arg : Instruction) (adds : Program) (read : Instruction) : Bool :=
  pathShape arg adds read && decide (arg.offset = 8 * (entry.argument : Int)) &&
  check kernel entry ⟨displacement adds, displacement adds⟩ read

/-- Check the instruction sequence once. Every registration must
identify the same argument slot in the context load. -/
def checkSharedPath (kernel : Resident) (entries : List Entry)
    (arg : Instruction) (adds : Program) (read : Instruction) : Bool :=
  pathShape arg adds read &&
  entries.all (fun e => decide (arg.offset = 8 * (e.argument : Int))) &&
  (sharedWindow kernel entries).any fun w =>
    w.accepts ⟨displacement adds, displacement adds⟩ read

theorem shared_path_iff {arg read : Instruction} {adds : Program} :
    checkSharedPath kernel entries arg adds read = true ↔
      entries ≠ [] ∧ ∀ e ∈ entries, checkPath kernel e arg adds read = true := by
  simp only [checkSharedPath, Bool.and_eq_true, shared_iff, List.all_eq_true, checkPath]
  constructor
  · rintro ⟨⟨shape, slots⟩, nonempty, bounds⟩
    exact ⟨nonempty, fun e mem => ⟨⟨shape, slots e mem⟩, bounds e mem⟩⟩
  · rintro ⟨nonempty, all⟩
    obtain ⟨e, mem⟩ := List.exists_mem_of_ne_nil entries nonempty
    exact ⟨⟨(all e mem).1.1, fun x hx => (all x hx).1.2⟩, nonempty, fun x hx => (all x hx).2⟩

/-- Signed offsets reachable with at most the given number of 32-bit
additions and the final signed 16-bit displacement. -/
private def reachable (limit : Nat) (x : Int) : Prop :=
  -32768 - 2147483648 * (limit : Int) ≤ x ∧ x ≤ 32767 + 2147483647 * (limit : Int)

private theorem path_offset {arg read : Instruction} {adds : Program} {limit : Nat}
    (shape : pathShape arg adds read = true) (short : adds.length ≤ limit) :
    reachable limit (displacement adds + read.offset) := by
  have all := (Bool.and_eq_true_iff.mp
    (Bool.and_eq_true_iff.mp (Bool.and_eq_true_iff.mp shape).1).1).1
  have enc := of_decide_eq_true (List.all_eq_true.mp all read (by simp))
  have bounds : -2147483648 * (adds.length : Int) ≤ displacement adds ∧
      displacement adds ≤ 2147483647 * (adds.length : Int) := by
    clear shape all short
    induction adds with
    | nil => simp [displacement]
    | cons op rest ih =>
      have low := BitVec.le_toInt (BitVec.ofNat 32 op.immediate)
      have high := BitVec.toInt_lt (x := BitVec.ofNat 32 op.immediate)
      simp only [List.length_cons, displacement]
      omega
  unfold Encodable at enc
  unfold reachable
  omega

/-- Split off one signed immediate, leaving the remaining offset
reachable with one fewer addition. Every intermediate sum is exact
in the signed displacement calculation used by checkPath. -/
private theorem realize (reg : Nat) (valid : reg < 10) (limit : Nat) (x : Int)
    (within : reachable limit x) :
    ∃ (adds : Program) (off : Int), adds.length = limit ∧ -32768 ≤ off ∧ off < 32768 ∧
      displacement adds + off = x ∧
      ∀ op ∈ adds, Encodable op ∧ op = ⟨0x07, reg, 0, 0, op.immediate⟩ := by
  induction limit generalizing x with
  | zero =>
    unfold reachable at within
    exact ⟨[], x, rfl, by omega, by omega, by simp [displacement], by simp⟩
  | succ n ih =>
    let d := max (-2147483648 : Int) (min x 2147483647)
    have tail : reachable n (x - d) := by
      unfold reachable at within ⊢
      unfold d
      omega
    obtain ⟨rest, off, len, lo, hi, eq, ops⟩ := ih _ tail
    let imm := BitVec.ofInt 32 d
    let op : Instruction := ⟨0x07, reg, 0, 0, imm.toNat⟩
    have decoded : (BitVec.ofNat 32 op.immediate).toInt = d := by
      change (BitVec.ofNat 32 imm.toNat).toInt = d
      rw [BitVec.ofNat_toNat, BitVec.setWidth_eq]
      exact BitVec.toInt_ofInt_eq_self (by decide) (by unfold d; omega) (by unfold d; omega)
    refine ⟨op :: rest, off, by simp [len], lo, hi, ?_, ?_⟩
    · rw [displacement, decoded]
      omega
    · rw [List.forall_mem_cons]
      refine ⟨⟨?_, rfl⟩, ops⟩
      simp [Encodable, op, imm.isLt, show reg < 16 by omega]

private def loads : List Nat := [0x71, 0x69, 0x61, 0x79]

private theorem supported {code : Nat} (ok : loadWidth code = some width) : code ∈ loads := by
  unfold loadWidth at ok
  split at ok <;> simp_all [loads]

/-- The first addition count at which either edge loses a readable
byte. Only a shrinking edge can fail. The positive endpoint includes
all eight bytes of a load starting at the largest displacement. -/
def Window.firstLoss (old next : Window) : Option Nat :=
  let left := (2147483648 - 32768 - next.lo).toNat / 2147483648
  let right := (next.hi + 2147483647 - 32775).toNat / 2147483647
  if old.lo < next.lo then
    some (if next.hi < old.hi then min left right else left)
  else if next.hi < old.hi then some right else none

/-- A path with at most this many additions cannot reach the first loss. -/
def preserves (limit : Nat) : Option Nat → Bool
  | none => true
  | some n => decide (limit < n)

private theorem endpoints {old next : Window} {limit : Nat} :
    preserves limit (old.firstLoss next) = true ↔
      (next.lo ≤ old.lo ∨ next.lo ≤ -32768 - 2147483648 * (limit : Int)) ∧
        (old.hi ≤ next.hi ∨ 32775 + 2147483647 * (limit : Int) ≤ next.hi) := by
  unfold Window.firstLoss
  by_cases left : old.lo < next.lo <;> by_cases right : next.hi < old.hi <;>
    simp only [left, right, if_true, if_false, preserves, decide_eq_true_eq, eq_self, true_iff] <;> omega

/-- All resolved windows contain the argument byte. A byte load reaches
the low endpoint. At the high endpoint use a byte load for a short
window, or an eight-byte load ending exactly at the clipped bound. -/
private theorem reusable_iff {old next : Window} {limit : Nat}
    (valid : old.lo ≤ 0 ∧ 0 < old.hi) :
    preserves limit (old.firstLoss next) = true ↔
    ∀ code bytes, loadWidth code = some bytes → ∀ x, reachable limit x →
      old.lo ≤ x → x + bytes ≤ old.hi → next.lo ≤ x ∧ x + bytes ≤ next.hi := by
  rw [endpoints]
  constructor
  · intro bounds code bytes load x reach lo hi
    have small : bytes ≤ 8 := by
      unfold loadWidth at load
      split at load <;> first | contradiction | (injection load; omega)
    unfold reachable at reach
    omega
  · intro all
    have left := all 0x71 1 rfl (max old.lo (-32768 - 2147483648 * (limit : Int)))
      (by unfold reachable; omega) (by omega) (by omega)
    refine ⟨by omega, ?_⟩
    by_cases short : old.hi < 8
    · have right := all 0x71 1 rfl (old.hi - 1)
        (by unfold reachable; omega) (by omega) (by omega)
      omega
    · have right := all 0x79 8 rfl (min old.hi (32775 + 2147483647 * (limit : Int)) - 8)
        (by unfold reachable; omega) (by omega) (by omega)
      omega

private theorem realize_path {arg seed : Instruction} {limit code : Nat} {x : Int}
    (ready : pathShape arg [] seed = true) (load : loadWidth code = some width)
    (within : reachable limit x) :
    ∃ (adds : Program) (read : Instruction), adds.length = limit ∧
      pathShape arg adds read = true ∧ loadWidth read.opcode = some width ∧
      displacement adds + read.offset = x := by
  simp only [pathShape, Bool.and_eq_true, decide_eq_true_eq, List.all_eq_true] at ready
  obtain ⟨⟨⟨valid, first⟩, _⟩, _⟩ := ready
  have small : code < 256 := by
    have h := supported load
    simp [loads] at h
    omega
  obtain ⟨adds, off, len, lo, hi, pos, ops⟩ := realize arg.destination first.2 limit x within
  let read : Instruction := ⟨code, 0, arg.destination, off, 0⟩
  have enc : Encodable read := by
    simp only [Encodable, read]
    omega
  refine ⟨adds, read, len, ?_, load, pos⟩
  simp only [pathShape, Bool.and_eq_true, decide_eq_true_eq, List.all_eq_true]
  refine ⟨⟨⟨?_, first⟩, fun op mem => (ops op mem).2⟩, rfl, by simp [read], rfl⟩
  intro op mem
  simp at mem
  rcases mem with rfl | member | rfl
  · exact valid _ (by simp)
  · exact (ops _ member).1
  · exact enc

private def lossFrom (kernel : Resident) (prior : Option Window) (next : List Entry)
    (arg : Instruction) : Option Nat :=
  match prior, sharedWindow kernel next with
  | some old, some w =>
    if next.all (fun e => decide (arg.offset = 8 * (e.argument : Int))) then old.firstLoss w
    else some 0
  | _, _ => some 0

/-- For an already usable context load, return the minimum number of
additions needed to lose an accepted read, or none for unrestricted
reuse. An unresolved registration or a slot change fails immediately. -/
def firstLoss (kernel : Resident) (prior next : List Entry) (arg : Instruction) : Option Nat :=
  lossFrom kernel (sharedWindow kernel prior) next arg

def checkReuse (kernel : Resident) (prior next : List Entry) (arg : Instruction)
    (limit : Nat) : Bool :=
  preserves limit (firstLoss kernel prior next arg)

private theorem lossFrom_iff {target : Resident} {next : List Entry} {arg seed : Instruction} {limit : Nat}
    (ready : checkSharedPath kernel entries arg [] seed = true) :
    preserves limit (lossFrom target (sharedWindow kernel entries) next arg) = true ↔
      ∀ (adds : Program) (read : Instruction), adds.length ≤ limit →
        checkSharedPath kernel entries arg adds read = true →
        checkSharedPath target next arg adds read = true := by
  cases before : sharedWindow kernel entries with
  | none => simp [checkSharedPath, before] at ready
  | some old =>
    cases after : sharedWindow target next with
    | none =>
      constructor
      · simp [lossFrom, before, after, preserves]
      · intro preserve
        have invalid := preserve [] seed (by simp) ready
        simp [checkSharedPath, after] at invalid
    | some w =>
      have test : preserves limit (lossFrom target (some old) next arg) = true ↔
          (next.all fun e => decide (arg.offset = 8 * (e.argument : Int))) = true ∧
          preserves limit (old.firstLoss w) = true := by
        simp only [lossFrom, after]
        split
        · rename_i slots
          rw [slots]
          simp
        · rename_i bad
          exact iff_of_false (by simp [preserves]) (fun h => bad h.1)
      rw [test, reusable_iff (argument_byte before)]
      constructor
      · rintro ⟨slots, bounds⟩ adds read short ok
        simp only [checkSharedPath, before, after, Option.any_some, Bool.and_eq_true] at ok ⊢
        obtain ⟨⟨shape, _⟩, fit⟩ := ok
        refine ⟨⟨shape, slots⟩, ?_⟩
        cases load : loadWidth read.opcode with
        | none => simp [Window.accepts, load] at fit
        | some bytes =>
          simp only [Window.accepts, load, Option.any_some, decide_eq_true_eq] at fit ⊢
          exact ⟨fit.1, bounds _ _ load _ (path_offset shape short) fit.2.1 fit.2.2⟩
      · intro preserve
        have base := preserve [] seed (by simp) ready
        simp only [checkSharedPath, before, after, Option.any_some, Bool.and_eq_true] at ready base
        refine ⟨base.1.2, ?_⟩
        intro code bytes load x reach lo hi
        obtain ⟨adds, read, len, shape, fetched, pos⟩ := realize_path ready.1.1 load reach
        have ok := preserve adds read (by omega)
        simp only [checkSharedPath, before, after, Option.any_some, Bool.and_eq_true,
          Window.accepts, fetched, decide_eq_true_eq, pos] at ok
        exact (ok ⟨⟨shape, ready.1.2⟩, Int.le_refl _, lo, hi⟩).2.2

/-- One accepted direct load establishes a usable original context.
The first loss characterizes preservation of every accepted path up
to the addition limit, including the empty prefix. -/
theorem checkReuse_iff {next : List Entry} {arg seed : Instruction} {limit : Nat}
    (ready : checkSharedPath kernel entries arg [] seed = true) :
    checkReuse kernel entries next arg limit = true ↔
      ∀ (adds : Program) (read : Instruction), adds.length ≤ limit →
        checkSharedPath kernel entries arg adds read = true →
        checkSharedPath kernel next arg adds read = true := by
  exact lossFrom_iff ready

/-- No finite sequence of additions can invalidate a previously
accepted load exactly when there is no first loss. -/
theorem firstLoss_none_iff {next : List Entry} {arg seed : Instruction}
    (ready : checkSharedPath kernel entries arg [] seed = true) :
    firstLoss kernel entries next arg = none ↔
      ∀ (adds : Program) (read : Instruction),
        checkSharedPath kernel entries arg adds read = true →
        checkSharedPath kernel next arg adds read = true := by
  constructor
  · intro unchanged adds read ok
    exact (checkReuse_iff (next := next) (limit := adds.length) ready).mp
      (by simp [checkReuse, unchanged, preserves]) adds read (Nat.le_refl _) ok
  · intro all
    cases h : firstLoss kernel entries next arg with
    | none => rfl
    | some n =>
      have valid := (checkReuse_iff (next := next) (limit := n) ready).mpr
        (fun adds read _ => all adds read)
      simp [checkReuse, h, preserves] at valid

/-- A reported loss is attained by an encodable path with exactly
that many additions. Every shorter path remains valid. -/
theorem firstLoss_minimal {next : List Entry} {arg seed : Instruction} {n : Nat}
    (ready : checkSharedPath kernel entries arg [] seed = true)
    (loss : firstLoss kernel entries next arg = some n) :
    (∃ adds read, List.length adds = n ∧
      checkSharedPath kernel entries arg adds read = true ∧
      checkSharedPath kernel next arg adds read = false) ∧
    (∀ (adds : Program) (read : Instruction), adds.length < n →
      checkSharedPath kernel entries arg adds read = true →
      checkSharedPath kernel next arg adds read = true) := by
  have earlier (adds : Program) (read : Instruction) (lt : adds.length < n) :=
    (checkReuse_iff (next := next) (limit := adds.length) ready).mp
      (by simp [checkReuse, loss, preserves, lt]) adds read (Nat.le_refl _)
  refine ⟨?_, earlier⟩
  apply Classical.byContradiction
  intro missing
  have valid := (checkReuse_iff (next := next) (limit := n) ready).mpr (by
    intro adds read le ok
    rcases Nat.eq_or_lt_of_le le with eq | lt
    · cases result : checkSharedPath kernel next arg adds read with
      | true => rfl
      | false => exact (missing ⟨adds, read, eq, ok, result⟩).elim
    · exact earlier adds read lt ok)
  simp [checkReuse, loss, preserves] at valid

/-- Skip only prior registrations with unchanged resident views.
Removed registrations impose no obligations, but a callback with
no remaining registration must still fail closed. -/
def recheckLoss (kernel : Resident) (prior next : List Entry) (old : Window)
    (arg : Instruction) : Option Nat :=
  if next.isEmpty then some 0 else
    let added := next.filter fun e => decide (e ∉ prior)
    if added.isEmpty then none else lossFrom kernel (some old) added arg

private theorem same_loss {x y : Option Nat}
    (agree : ∀ limit, preserves limit x = true ↔ preserves limit y = true) : x = y := by
  cases x with
  | none =>
    cases y with
    | none => rfl
    | some b => simpa [preserves] using agree b
  | some a =>
    cases y with
    | none => simpa [preserves] using agree a
    | some b =>
      have ha := agree a
      have hb := agree b
      simp [preserves] at ha hb
      exact congrArg some (by omega)

private theorem recheck_across {target : Resident} {retained next : List Entry}
    {arg seed : Instruction} {old : Window}
    (ready : checkSharedPath kernel entries arg [] seed = true)
    (known : sharedWindow kernel entries = some old)
    (stable : ∀ e ∈ next, e ∈ retained → e ∈ entries ∧ target.resolve e = kernel.resolve e) :
    recheckLoss target retained next old arg =
      lossFrom target (sharedWindow kernel entries) next arg := by
  by_cases empty : next = []
  · simp [recheckLoss, empty, lossFrom, sharedWindow, known]
  let added := next.filter fun e => decide (e ∉ retained)
  have fresh (e : Entry) : e ∈ added ↔ e ∈ next ∧ e ∉ retained := by simp [added]
  have nonempty : next.isEmpty = false := by simpa using empty
  apply same_loss
  intro limit
  rw [lossFrom_iff ready, recheckLoss, nonempty, if_neg (by decide)]
  change preserves limit (if added.isEmpty then none else lossFrom target (some old) added arg) =
    true ↔ _
  rw [← known]
  constructor
  · intro keep adds read short accepted
    refine shared_path_iff.mpr ⟨empty, ?_⟩
    intro e he
    by_cases seen : e ∈ retained
    · obtain ⟨mem, same⟩ := stable e he seen
      simpa only [checkPath, check, same] using (shared_path_iff.mp accepted).2 e mem
    have mem := (fresh e).mpr ⟨he, seen⟩
    rw [if_neg (by simpa using List.ne_nil_of_mem mem), lossFrom_iff ready] at keep
    exact (shared_path_iff.mp (keep adds read short accepted)).2 e mem
  · intro keep
    split
    · rfl
    · rename_i live
      rw [lossFrom_iff ready]
      intro adds read short accepted
      refine shared_path_iff.mpr ⟨by simpa using live, ?_⟩
      intro e mem
      exact (shared_path_iff.mp (keep adds read short accepted)).2 e ((fresh e).mp mem).1

/-- Filtering retained registrations preserves the exact first failing
addition count, even when the update removes the old limiting entry. -/
theorem recheckLoss_eq {next : List Entry} {arg seed : Instruction} {old : Window}
    (ready : checkSharedPath kernel entries arg [] seed = true)
    (known : sharedWindow kernel entries = some old) :
    recheckLoss kernel entries next old arg = firstLoss kernel entries next arg := by
  exact recheck_across ready known (fun _ _ h => ⟨h, rfl⟩)

/-- Check reuse without rebuilding the new window. An old registration
can restrict reads when its prototype or enclosing size changes. -/
def recheckSizes (kernel : Resident) (sizes : Nat → Option Nat) (changed : Nat → Bool)
    (prior next : List Entry) (old : Window) (arg : Instruction) : Option Nat :=
  recheckLoss {kernel with size := sizes} (prior.filter (unaffected kernel changed))
    next old arg

theorem recheckSizes_iff {sizes : Nat → Option Nat} {changed : Nat → Bool}
    {next : List Entry} {arg seed : Instruction} {old : Window} {limit : Nat}
    (ready : checkSharedPath kernel entries arg [] seed = true)
    (known : sharedWindow kernel entries = some old)
    (complete : ∀ t, changed t = false → sizes t = kernel.size t) :
    preserves limit (recheckSizes kernel sizes changed entries next old arg) = true ↔
      ∀ (adds : Program) (read : Instruction), adds.length ≤ limit →
        checkSharedPath kernel entries arg adds read = true →
        checkSharedPath {kernel with size := sizes} next arg adds read = true := by
  unfold recheckSizes
  rw [recheck_across ready known (fun e _ => unaffected_view complete e), lossFrom_iff ready]

/-- In a nonempty replacement a single new registration witnesses the
same shortest loss. No combination of individually safe entries can
exclude an earlier read. -/
theorem loss_registration {next : List Entry} {arg seed : Instruction} {n : Nat}
    (ready : checkSharedPath kernel entries arg [] seed = true)
    (nonempty : next ≠ []) (loss : firstLoss kernel entries next arg = some n) :
    ∃ e ∈ next, e ∉ entries ∧ firstLoss kernel entries [e] arg = some n := by
  obtain ⟨⟨adds, read, len, accepted, rejected⟩, earlier⟩ := firstLoss_minimal ready loss
  have witness : ∃ e ∈ next, checkPath kernel e arg adds read ≠ true := by
    apply Classical.byContradiction
    intro absent
    have ok : checkSharedPath kernel next arg adds read = true :=
      shared_path_iff.mpr ⟨nonempty, fun e he =>
        Classical.byContradiction fun fail => absent ⟨e, he, fail⟩⟩
    simp [ok] at rejected
  obtain ⟨e, he, fail⟩ := witness
  refine ⟨e, he, fun seen => fail ((shared_path_iff.mp accepted).2 e seen), ?_⟩
  apply same_loss
  intro limit
  change checkReuse kernel entries [e] arg limit = true ↔ _
  rw [checkReuse_iff ready, preserves, decide_eq_true_eq]
  constructor
  · intro keep
    apply Classical.byContradiction
    intro late
    exact fail ((shared_path_iff.mp (keep adds read (by omega) accepted)).2 e (by simp))
  · intro short path op fits valid
    have all := (shared_path_iff.mp (earlier path op (by omega) valid)).2
    exact shared_path_iff.mpr ⟨by simp, by simpa using all e he⟩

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
  simp only [checkPath, pathShape, Bool.and_eq_true, decide_eq_true_eq] at ok
  obtain ⟨⟨⟨⟨⟨all, first, _⟩, shape⟩, source, _, _⟩, slot⟩, bounds⟩ := ok
  rw [slot] at first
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

/-- A fetched path can be used at any listed registration. The value
in its source register is fixed by the actual context and code image. -/
theorem shared_read {code : Bytes.Memory} {args : Nat → Word} {pc : Nat}
    {arg read : Instruction} {adds : Program} {readable : Nat → Prop} {value : Word}
    (image : Image code pc (arg :: (adds ++ [read])))
    (ok : checkSharedPath kernel entries arg adds read = true) (mem : entry ∈ entries)
    (extent : kernel.resolve entry = some ⟨bias, size⟩)
    (binding : args entry.argument = base + BitVec.ofNat 64 bias)
    (live : base.toNat + size ≤ 2^64)
    (owned : ∀ j, j < size → readable (base.toNat + j))
    (carried : Carries code args pc (pc + 8 + 8 * adds.length) read.source value) :
    ∃ bytes, loadWidth read.opcode = some bytes ∧
      ∀ i, i < bytes → readable ((value + BitVec.ofInt 64 read.offset).toNat + i) := by
  have single := (shared_path_iff.mp ok).2 entry mem
  obtain ⟨fetched, actual, bytes⟩ := path_read image single extent binding live owned
  rw [fetched] at actual bytes
  rw [(carried.unique actual).2]
  exact bytes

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

-- The first slot admits [-8, 12), the second [-4, 16).
-- Each slot rules out a different end of the combined span.
private def other : Entry := {callback with member := 3}
private def paired : Resident :=
  {embedded 8 with promote := fun e _ => some ⟨1, if e = callback then 8 else 4⟩}

example : checkSharedPath paired [callback, other] sample [] previous = true ∧
    checkSharedPath paired [other, callback] sample [advance] first = true ∧
    checkPath paired callback sample [back] first = true ∧
    checkSharedPath paired [callback, other] sample [back] first = false ∧
    checkPath paired other sample [] {first with offset := 12} = true ∧
    checkSharedPath paired [callback, other] sample [] {first with offset := 12} = false ∧
    checkSharedPath paired [callback, {other with argument := 0}] sample [] first = false ∧
    checkSharedPath paired [] sample [] first = false := by decide

-- The old lower bound comes from the second slot. After removing
-- that slot, even the old pair of witnesses must allow the wider read.
example :
    let both := [callback, other]
    let old : Window := ⟨-4, 12⟩
    checkEnds paired both old other callback = true ∧
    checkEnds paired [callback] old other callback = false ∧
    (refresh paired both [callback] old other callback).any
      (fun w => w.accepts ⟨-8, -8⟩ first) = true ∧
    (refresh paired both [] old other callback).isNone = true := by decide

-- At the largest signed load displacement, an eight-byte read ends
-- at 32775 (exclusive). One addition can reach the next byte.
private def large : Resident :=
  ⟨fun _ => some 0, fun e _ => some ⟨e.member, 0⟩,
    fun t => some (if t = 0 then 12 else 32778 - t)⟩

-- Both hints can still describe the old endpoints when a different
-- registration shrinks. A larger prototype can also stop fitting.
example :
    let both := [callback, other]
    let old : Window := ⟨0, 32775⟩
    let smaller := fun t => if t = 2 then some 12 else large.size t
    let larger := fun t => if t = 0 then some 32776 else large.size t
    (sharedWindow large both).any (fun w => w.lo == old.lo && w.hi == old.hi) = true ∧
    checkEnds {large with size := smaller} both old other other = true ∧
    (refreshSizes large smaller (· == 2) both both old other other).any
      (fun w => w.lo == 0 && w.hi == 12) = true ∧
    (refreshSizes large larger (· == 0) both both old other other).isNone = true := by decide

-- Shrinking the same registered object by one byte preserves direct
-- reads but loses a read after one addition. Widening the prototype
-- beyond the enclosing size instead invalidates the direct read.
example :
    let prior := [callback]
    let old : Window := ⟨0, 32776⟩
    let shrink := fun t => if t = 2 then some 32775 else large.size t
    let grow := fun t => if t = 0 then some 32777 else large.size t
    recheckSizes large shrink (· == 2) prior prior old sample = some 1 ∧
    recheckSizes large shrink (fun _ => true) prior prior old sample = some 1 ∧
    recheckSizes large grow (· == 0) prior prior old sample = some 0 := by decide

example : firstLoss large [callback] [other] sample = some 1 ∧
    firstLoss large [other] [callback] sample = none ∧
    firstLoss large [callback] [{other with member := 4}] sample = some 0 := by decide

example : checkReuse large [callback] [other] sample 0 = true ∧
    checkReuse large [callback] [other] sample 1 = false ∧
    checkReuse large [callback] [{other with member := 4}] sample 0 = false ∧
    checkReuse large [callback] [{other with argument := 0}] sample 0 = false ∧
    checkReuse large [callback] [] sample 0 = false := by decide

-- Dropping the limiting entry can widen the window for future reads.
-- Reuse here concerns only reads admitted by the previous registrations.
example : recheckLoss large [callback] [other, callback, other] ⟨0, 32776⟩ sample = some 1 ∧
    recheckLoss large [callback, other] [callback] ⟨0, 32775⟩ sample = none ∧
    recheckLoss large [callback] [] ⟨0, 32776⟩ sample = some 0 := by decide

end

end Replacement.EBPFOS.SafeEntry
