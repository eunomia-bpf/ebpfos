import Core.NativeArena

namespace Replacement.NativePointer
open NativeArena

/-- Logical byte positions include the one-past value; only strictly interior
positions may be dereferenced. Roots and fields carry ordinary 64-bit bits. -/
abbrev Point (objects fields : Nat) := Fin objects × Fin (fields * 8 + 1)
abbrev Reference (objects fields : Nat) := Option (Point objects fields)

structure Layout (fields : Nat) where
  capacity : Nat
  slot : Fin fields → Nat
  bounded : ∀ field, slot field < capacity
  injective : ∀ a b, slot a = slot b → a = b
  positive : 0 < fields
  first : slot ⟨0, positive⟩ = 0

def offset {fields} (layout : Layout fields) (point : Fin (fields * 8 + 1)) : Nat :=
  if inside : point.val < fields * 8 then
    8 * layout.slot ⟨point.val / 8, by omega⟩ + point.val % 8
  else 8 * layout.capacity

theorem offset_bound {fields} (layout : Layout fields) (point : Fin (fields * 8 + 1)) :
    offset layout point ≤ 8 * layout.capacity := by
  unfold offset
  split
  · have bound := layout.bounded ⟨point.val / 8, by omega⟩
    have remainder := Nat.mod_lt point.val (by decide : 0 < 8)
    omega
  · exact Nat.le_refl _

theorem offset_injective {fields} (layout : Layout fields) (one two : Fin (fields * 8 + 1))
    (same : offset layout one = offset layout two) : one = two := by
  by_cases first : one.val < fields * 8
  · by_cases second : two.val < fields * 8
    · have a := layout.bounded ⟨one.val / 8, by omega⟩
      have b := layout.bounded ⟨two.val / 8, by omega⟩
      have ar := Nat.mod_lt one.val (by decide : 0 < 8)
      have br := Nat.mod_lt two.val (by decide : 0 < 8)
      simp only [offset, dif_pos first, dif_pos second] at same
      have slots : layout.slot ⟨one.val / 8, by omega⟩ = layout.slot ⟨two.val / 8, by omega⟩ := by omega
      have fieldsSame := congrArg Fin.val (layout.injective _ _ slots)
      change one.val / 8 = two.val / 8 at fieldsSame
      apply Fin.ext
      omega
    · have a := layout.bounded ⟨one.val / 8, by omega⟩
      have ar := Nat.mod_lt one.val (by decide : 0 < 8)
      simp only [offset, dif_pos first, dif_neg second] at same
      omega
  · by_cases second : two.val < fields * 8
    · have b := layout.bounded ⟨two.val / 8, by omega⟩
      have br := Nat.mod_lt two.val (by decide : 0 < 8)
      simp only [offset, dif_neg first, dif_pos second] at same
      omega
    · apply Fin.ext
      have a := one.isLt
      have b := two.isLt
      omega

structure Placement (objects fields : Nat) where
  layout : Layout fields
  base : Nat
  positive : 0 < base
  machineBound : 8 * (base + (layout.capacity + 1) * objects) < 2^64

def address {objects fields} (placement : Placement objects fields) (point : Point objects fields) : Nat :=
  8 * (placement.base + (placement.layout.capacity + 1) * point.1.val) + offset placement.layout point.2

theorem address_positive {objects fields} (placement : Placement objects fields) (point : Point objects fields) :
    0 < address placement point := by
  have := placement.positive
  unfold address
  omega

theorem block_before (base stride first second offA offB : Nat) (_positive : 0 < stride)
    (ordered : first < second) (a : offA < 8 * stride) (_b : offB < 8 * stride) :
    8 * (base + stride * first) + offA < 8 * (base + stride * second) + offB := by
  have beyond := Nat.mul_le_mul_left stride (Nat.succ_le_of_lt ordered)
  simp only [Nat.mul_succ] at beyond
  omega

theorem address_bounded {objects fields} (placement : Placement objects fields) (point : Point objects fields) :
    address placement point < 2^64 := by
  have before := block_before placement.base (placement.layout.capacity + 1) point.1.val objects
    (offset placement.layout point.2) 0 (by omega) point.1.isLt
    (by have := offset_bound placement.layout point.2; omega) (by omega)
  exact Nat.lt_trans before placement.machineBound

theorem address_injective {objects fields} (placement : Placement objects fields) (one two : Point objects fields)
    (same : address placement one = address placement two) : one = two := by
  by_cases equal : one.1 = two.1
  · have offsets : offset placement.layout one.2 = offset placement.layout two.2 := by
      unfold address at same
      rw [equal] at same
      omega
    exact Prod.ext equal (offset_injective placement.layout _ _ offsets)
  · have different : one.1.val ≠ two.1.val := by intro h; exact equal (Fin.ext h)
    rcases Nat.lt_or_gt_of_ne different with before | after
    · have bad := block_before placement.base (placement.layout.capacity + 1) one.1.val two.1.val
        (offset placement.layout one.2) (offset placement.layout two.2) (by omega) before
        (by have := offset_bound placement.layout one.2; omega) (by have := offset_bound placement.layout two.2; omega)
      exact False.elim ((Nat.ne_of_lt bad) same)
    · have bad := block_before placement.base (placement.layout.capacity + 1) two.1.val one.1.val
        (offset placement.layout two.2) (offset placement.layout one.2) (by omega) after
        (by have := offset_bound placement.layout two.2; omega) (by have := offset_bound placement.layout one.2; omega)
      exact False.elim ((Nat.ne_of_lt bad) same.symm)

def encode {objects fields} (placement : Placement objects fields) : Reference objects fields → Word
  | none => 0
  | some point => BitVec.ofNat 64 (address placement point)

theorem encode_injective {objects fields} (placement : Placement objects fields) (one two : Reference objects fields)
    (same : encode placement one = encode placement two) : one = two := by
  cases one with
  | none =>
    cases two with
    | none => rfl
    | some point =>
      have bad := congrArg BitVec.toNat same
      change (0 : Nat) = address placement point % 2^64 at bad
      rw [Nat.mod_eq_of_lt (address_bounded placement point)] at bad
      exact False.elim (by have := address_positive placement point; omega)
  | some first =>
    cases two with
    | none =>
      have bad := congrArg BitVec.toNat same
      change address placement first % 2^64 = (0 : Nat) at bad
      rw [Nat.mod_eq_of_lt (address_bounded placement first)] at bad
      exact False.elim (by have := address_positive placement first; omega)
    | some second =>
      have equal := congrArg BitVec.toNat same
      simp only [encode, BitVec.toNat_ofNat, Nat.mod_eq_of_lt (address_bounded placement first),
        Nat.mod_eq_of_lt (address_bounded placement second)] at equal
      exact congrArg some (address_injective placement first second equal)

/-- Raw native pointer equality is preserved, including aliases, NULL,
interior bytes and one-past values. Integer-address output is not renamed. -/
theorem aliases {objects fields} (old next : Placement objects fields) (one two : Reference objects fields) :
    encode old one = encode old two ↔ encode next one = encode next two := by
  constructor
  · intro same; rw [encode_injective old one two same]
  · intro same; rw [encode_injective next one two same]

def references (objects fields : Nat) : List (Reference objects fields) :=
  none :: (List.finRange objects).flatMap (fun object =>
    (List.finRange (fields * 8 + 1)).map (fun point => some (object, point)))

theorem reference_included {objects fields} (reference : Reference objects fields) :
    reference ∈ references objects fields := by
  cases reference with
  | none => simp [references]
  | some point =>
    rcases point with ⟨object, position⟩
    simp only [references, List.mem_cons, List.mem_flatMap, List.mem_map]
    exact Or.inr ⟨object, List.mem_ofFn.mpr ⟨object, rfl⟩, position, List.mem_ofFn.mpr ⟨position, rfl⟩, rfl⟩

def table {objects fields} (old next : Placement objects fields) : List (Word × Word) :=
  (references objects fields).map (fun point => (encode old point, encode next point))

def rewrite : List (Word × Word) → Word → Word
  | [], value => value
  | (before, after) :: rest, value => if before = value then after else rewrite rest value

theorem rewrite_member (entries : List (Word × Word)) (before after : Word) (member : (before, after) ∈ entries)
    (consistent : ∀ item ∈ entries, item.1 = before → item.2 = after) : rewrite entries before = after := by
  induction entries with
  | nil => cases member
  | cons head rest ih =>
    by_cases same : head.1 = before
    · simpa only [rewrite, if_pos same] using consistent head (by simp) same
    · have included : (before, after) ∈ rest := by
        rcases List.mem_cons.mp member with equal | tail
        · exact False.elim (same (congrArg Prod.fst equal.symm))
        · exact tail
      simpa only [rewrite, if_neg same] using ih included (fun item found => consistent item (List.mem_cons_of_mem head found))

theorem rewrite_pointer {objects fields} (old next : Placement objects fields) (reference : Reference objects fields) :
    rewrite (table old next) (encode old reference) = encode next reference := by
  apply rewrite_member
  · exact List.mem_map.mpr ⟨reference, reference_included reference, rfl⟩
  · intro item included same
    obtain ⟨point, member, equal⟩ := List.mem_map.mp included
    subst item
    exact congrArg (encode next) (encode_injective old point reference same)

end Replacement.NativePointer
