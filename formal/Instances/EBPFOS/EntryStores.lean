import Instances.EBPFOS.SafeEntry
import Instances.EBPFOS.SafeFields

/-! Word stores through a typed entry argument. The prototype, optional
enclosing type and field layout come from the same resident snapshot.
A direct entry without a promotion keeps its prototype extent. -/
namespace Replacement.EBPFOS.EntryStores

open SafeCalls

/-- The entry key distinguishes direct entries and callback slots.
Type identities and all byte sizes come from the resident records. -/
structure Context where
  prototype : SafeEntry.Entry → Option Nat
  promote : SafeEntry.Entry → Nat → Option SafeEntry.Promotion
  layout : Nat → Option B3.Resident.Record

def Context.bounds (c : Context) : SafeEntry.Resident :=
  ⟨c.prototype, c.promote, fun id => (c.layout id).map (·.bytes)⟩

def Context.objectType (c : Context) (e : SafeEntry.Entry) : Option Nat := do
  let src ← c.prototype e
  return ((c.promote e src).map (·.target)).getD src

/-- The instruction displacement is relative to the argument. Both
the owner request and the operator grant use the enclosing object.
Spare capacity in the backing buffer does not enlarge the entry view. -/
def check (c : Context) (e : SafeEntry.Entry) (a : B3.Buffer)
    (policy : List (String × String)) (requests : List (Nat × B3.Field))
    (owner off : Nat) : Bool :=
  (c.bounds.resolve e).any fun v =>
    let index := v.offset + off
    let demand : B3.Demand := ⟨index + 4, true, 2^64 - 1⟩
    decide (a.writeType = c.objectType e) &&
    decide (B3.Meets a v.size demand) &&
    decide ((a.base.toNat + index) % 4 = 0) &&
    B3.Resident.allows c.layout policy requests owner a demand index

variable {c : Context} {e : SafeEntry.Entry} {a : B3.Buffer}
  {policy : List (String × String)} {requests : List (Nat × B3.Field)}
  {owner off : Nat}

/-- The exact acceptance conditions include a type match even when two
records have identical byte sizes and identically positioned members. -/
theorem check_iff :
    check c e a policy requests owner off = true ↔
    ∃ v id, c.bounds.resolve e = some v ∧ c.objectType e = some id ∧
      a.writeType = some id ∧ a.writable = true ∧ a.base.toNat ≠ 0 ∧
      a.base.toNat + a.capacity ≤ 2^64 ∧ v.size ≤ a.capacity ∧
      v.offset + off + 4 ≤ v.size ∧ (a.base.toNat + (v.offset + off)) % 4 = 0 ∧
      B3.Resident.Selected c.layout policy id (v.offset + off) ∧
      (owner, ⟨id, v.offset + off, 4⟩) ∈ requests := by
  cases view : c.bounds.resolve e with
  | none => simp [check, view]
  | some v =>
    simp only [check, view, Option.any_some, Bool.and_eq_true, decide_eq_true_eq,
      B3.Resident.allows_iff, Option.some.injEq]
    constructor
    · rintro ⟨⟨⟨same, nonnull, extent, inside, capacity, _, rights⟩, aligned⟩,
        _, id, ty, grant, row⟩
      exact ⟨v, id, rfl, same.symm.trans ty, ty, rights rfl, nonnull, extent, capacity,
        inside, aligned, grant, row⟩
    · rintro ⟨_, id, rfl, resolved, ty, rights, nonnull, extent, capacity, inside, aligned, grant, row⟩
      exact ⟨⟨⟨ty.trans resolved.symm, nonnull, extent, inside, capacity, by
        change _ ≤ 2^64 - 1
        omega, fun _ => rights⟩, aligned⟩, trivial, id, ty, grant, row⟩

/-- A write cannot skip the bounds needed for a load at the same
displacement, whatever grants and requests accompany the submission. -/
theorem read_bounds (ok : check c e a policy requests owner off = true) :
    SafeEntry.check c.bounds e ⟨0, 0⟩ (FieldReader.load off) = true := by
  obtain ⟨v, _, view, _, _, _, _, _, _, inside, _⟩ := check_iff.mp ok
  simp [SafeEntry.check, view, FieldReader.load, SafeEntry.loadWidth, SafeEntry.fits,
    SafeEntry.Range.rebase]
  omega

/-- Crossing the prototype end requires a larger resident type granted
at this entry. The selected field must belong to that very type. -/
theorem requires_promotion {src : Nat} {record : B3.Resident.Record}
    (ok : check c e a policy requests owner off = true)
    (proto : c.prototype e = some src) (found : c.layout src = some record)
    (outside : record.bytes < off + 4) :
    ∃ g, c.promote e src = some g ∧ g.target ≠ src ∧ a.writeType = some g.target ∧
      B3.Resident.Selected c.layout policy g.target (g.offset + off) ∧
      (owner, ⟨g.target, g.offset + off, 4⟩) ∈ requests := by
  have shape : c.bounds.size src = some record.bytes := by simp [Context.bounds, found]
  obtain ⟨g, bytes, promoted, other, size, fits, _⟩ :=
    SafeEntry.larger_view (width := 4) (read_bounds ok) proto shape rfl (by
      simp [SafeEntry.fits, FieldReader.load]; omega)
  obtain ⟨v, id, view, resolved, ty, _, _, _, _, _, _, grant, row⟩ := check_iff.mp ok
  change c.promote e src = some g at promoted
  have same : g.target = id := by simpa [Context.objectType, proto, promoted] using resolved
  subst id
  have equal : v.offset = g.offset := by
    have source : c.bounds.prototype e = some src := proto
    have parent : c.bounds.promote e src = some g := promoted
    by_cases zero : record.bytes = 0
    · simp [SafeEntry.Resident.resolve, source, shape, zero] at view
    simp [SafeEntry.Resident.resolve, source, shape, zero, parent, size, fits] at view
    rw [← view]
  rw [equal] at grant row
  exact ⟨g, promoted, other, ty, grant, row⟩

/-- A certified STXW either leaves memory unchanged on exit or writes
the selected word at the exact rebased address. The conclusion records
the store even when its value equals the previous contents. -/
theorem instruction {program : FieldWriter.Program} {s u : FieldWriter.Machine}
    {event : Option FieldWriter.Event} {v : SafeEntry.View}
    (ok : check c e a policy requests owner off = true)
    (view : c.bounds.resolve e = some v)
    (bound : s.argument = a.base + BitVec.ofNat 64 v.offset)
    (cert : FieldWriter.Certificate program off) (valid : FieldWriter.Invariant s)
    (step : FieldWriter.tick program s = some (event, u)) :
    let start := a.base.toNat + (v.offset + off)
    (event = none ∧ u.bytes = s.bytes) ∨
    (∃ id, c.objectType e = some id ∧ a.writeType = some id ∧ a.writable = true ∧
      B3.Resident.Selected c.layout policy id (v.offset + off) ∧
      (owner, ⟨id, v.offset + off, 4⟩) ∈ requests ∧
      start + 4 ≤ a.base.toNat + v.size ∧ start + 4 ≤ 2^64 ∧
      event = some (start, FieldWriter.data s.value) ∧
      Bytes.read u.bytes start = FieldWriter.data s.value ∧
      ∀ point, point < start ∨ start + 4 ≤ point → u.bytes point = s.bytes point) := by
  obtain ⟨w, id, other, resolved, ty, rights, _, extent, capacity, inside, _, grant, row⟩ :=
    check_iff.mp ok
  have eq := Option.some.inj (other.symm.trans view)
  subst w
  have arg := (SafeEntry.recover_base view (by omega) bound).1
  rcases FieldWriter.instruction_effect cert valid (v.size - v.offset)
    (by omega) (by omega) step with exit | ⟨issued, written⟩
  · exact Or.inl exit
  rw [arg, Nat.add_assoc] at issued written
  exact Or.inr ⟨id, resolved, ty, rights, grant, row, by omega, by omega, issued,
    by rw [written, Bytes.write_read], fun point outside => by
      rw [written]; exact Bytes.write_frame _ _ _ _ outside⟩

end Replacement.EBPFOS.EntryStores
