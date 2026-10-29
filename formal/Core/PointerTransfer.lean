import Core.NativePointer

namespace Replacement.PointerTransfer
open NativeArena NativePointer

inductive Kind where | scalar | pointer
inductive Value (objects fields : Nat) where
  | scalar (word : Word)
  | pointer (reference : Reference objects fields)

def Value.kind {objects fields} : Value objects fields → Kind
  | .scalar _ => .scalar | .pointer _ => .pointer

def encoded {objects fields} (placement : Placement objects fields) : Value objects fields → Word
  | .scalar value => value | .pointer reference => encode placement reference

def convert (entries : List (Word × Word)) : Kind → Word → Word
  | .scalar, word => word | .pointer, word => rewrite entries word

theorem converted {objects fields} (old next : Placement objects fields) (value : Value objects fields) :
    convert (table old next) value.kind (encoded old value) = encoded next value := by
  cases value with
  | scalar => rfl
  | pointer reference => exact rewrite_pointer old next reference

abbrev Index (objects fields : Nat) := Fin objects × Fin fields

def cell {objects fields} (placement : Placement objects fields) (index : Index objects fields) : Nat :=
  placement.base + (placement.layout.capacity + 1) * index.1.val + placement.layout.slot index.2

def fieldPoint {objects fields} (index : Index objects fields) : Point objects fields :=
  (index.1, ⟨8 * index.2.val, by have := index.2.isLt; omega⟩)

theorem field_address {objects fields} (placement : Placement objects fields) (index : Index objects fields) :
    address placement (fieldPoint index) = 8 * cell placement index := by
  have inside : 8 * index.2.val < fields * 8 := by have := index.2.isLt; omega
  have quotient : (8 * index.2.val) / 8 = index.2.val := by omega
  have remainder : (8 * index.2.val) % 8 = 0 := by omega
  simp only [address, fieldPoint, offset, dif_pos inside, quotient, remainder, Nat.add_zero, cell]
  change 8 * (placement.base + (placement.layout.capacity + 1) * index.1.val) + 8 * placement.layout.slot index.2 = _
  omega

theorem cell_injective {objects fields} (placement : Placement objects fields) (one two : Index objects fields)
    (same : cell placement one = cell placement two) : one = two := by
  have points : fieldPoint one = fieldPoint two := address_injective placement _ _
    (by rw [field_address, field_address, same])
  have object : one.1 = two.1 := congrArg (fun p : Point objects fields => p.1) points
  have field := congrArg (fun point => point.2.val) points
  apply Prod.ext object
  apply Fin.ext
  change 8 * one.2.val = 8 * two.2.val at field
  omega

theorem cell_bounds {objects fields} (placement : Placement objects fields) (index : Index objects fields) :
    placement.base ≤ cell placement index ∧ cell placement index < placement.base + (placement.layout.capacity + 1) * objects := by
  have slot := placement.layout.bounded index.2
  have objects := Nat.mul_le_mul_left (placement.layout.capacity + 1) (Nat.succ_le_of_lt index.1.isLt)
  simp only [Nat.mul_succ] at objects
  unfold cell
  omega

def indices (objects fields : Nat) : List (Index objects fields) :=
  (List.finRange objects).flatMap fun object => (List.finRange fields).map fun field => (object, field)

theorem index_included {objects fields} (index : Index objects fields) : index ∈ indices objects fields := by
  exact List.mem_flatMap.mpr ⟨index.1, List.mem_ofFn.mpr ⟨index.1, rfl⟩,
    List.mem_map.mpr ⟨index.2, List.mem_ofFn.mpr ⟨index.2, rfl⟩, rfl⟩⟩

/-- Every source load reads the current native heap; no logical graph or
source snapshot is consulted by this concrete copying loop. -/
def copy {objects fields} (old next : Placement objects fields) (kind : Index objects fields → Kind) :
    List (Index objects fields) → Memory → Memory
  | [], memory => memory
  | index :: rest, memory => copy old next kind rest
      (put memory (cell next index) (convert (table old next) (kind index) (memory (cell old index))))

def Separated {objects fields} (old next : Placement objects fields) : Prop :=
  old.base + (old.layout.capacity + 1) * objects ≤ next.base ∨
    next.base + (next.layout.capacity + 1) * objects ≤ old.base

theorem cells_separate {objects fields} (old next : Placement objects fields) (separate : Separated old next)
    (source target : Index objects fields) : cell old source ≠ cell next target := by
  obtain ⟨a, b⟩ := cell_bounds old source
  obtain ⟨c, d⟩ := cell_bounds next target
  rcases separate with before | after <;> omega

theorem source_frame {objects fields} (old next : Placement objects fields) (kind : Index objects fields → Kind)
    (separate : Separated old next) (plan : List (Index objects fields)) (memory : Memory) (index : Index objects fields) :
    copy old next kind plan memory (cell old index) = memory (cell old index) := by
  induction plan generalizing memory with
  | nil => rfl
  | cons first rest ih =>
    rw [copy, ih]
    simp [put, cells_separate old next separate index first]

theorem copy_frame {objects fields} (old next : Placement objects fields) (kind : Index objects fields → Kind)
    (plan : List (Index objects fields)) (memory : Memory) (point : Nat)
    (absent : ∀ index ∈ plan, point ≠ cell next index) : copy old next kind plan memory point = memory point := by
  induction plan generalizing memory with
  | nil => rfl
  | cons first rest ih =>
    rw [copy, ih _ (fun index included => absent index (List.mem_cons_of_mem first included))]
    simp [put, absent first (by simp)]

theorem current_inputs {objects fields} (old next : Placement objects fields) (kind : Index objects fields → Kind)
    (separate : Separated old next) (plan : List (Index objects fields)) (memory : Memory)
    (index : Index objects fields) (included : index ∈ plan) :
    copy old next kind plan memory (cell next index) =
      convert (table old next) (kind index) (memory (cell old index)) := by
  induction plan generalizing memory with
  | nil => cases included
  | cons first rest ih =>
    by_cases later : index ∈ rest
    · rw [copy, ih _ later]
      simp [put, cells_separate old next separate index first]
    · have equal : index = first := (List.mem_cons.mp included).resolve_right later
      subst first
      have untouched : ∀ current, copy old next kind rest current (cell next index) = current (cell next index) := by
        intro current
        apply copy_frame
        intro other included same
        have equal := cell_injective next index other same
        exact later (equal.symm ▸ included)
      rw [copy, untouched]
      simp [put]

theorem old_frame {objects fields} (old next : Placement objects fields) (kind : Index objects fields → Kind)
    (plan : List (Index objects fields)) (memory : Memory) (point : Nat) (older : point < next.base) :
    copy old next kind plan memory point = memory point := by
  induction plan generalizing memory with
  | nil => rfl
  | cons index rest ih =>
    rw [copy, ih]
    have bound := (cell_bounds next index).1
    simp [put, show point ≠ cell next index by omega]

def Represents {objects fields} (placement : Placement objects fields) (graph : Index objects fields → Value objects fields)
    (memory : Memory) : Prop := ∀ index, memory (cell placement index) = encoded placement (graph index)

/-- Any finite typed graph is preserved. No acyclicity or single-owner edge
condition is imposed: cycles, repeated references and interior targets work. -/
theorem graph_transfer {objects fields} (old next : Placement objects fields) (kind : Index objects fields → Kind)
    (graph : Index objects fields → Value objects fields) (memory : Memory)
    (separate : Separated old next) (types : ∀ index, (graph index).kind = kind index)
    (represented : Represents old graph memory) :
    Represents next graph (copy old next kind (indices objects fields) memory) := by
  intro index
  rw [current_inputs old next kind separate _ memory index (index_included index), represented index, ← types index]
  exact converted old next (graph index)

theorem roots_transfer {objects fields} (old next : Placement objects fields) (roots : List (Reference objects fields)) :
    (roots.map (encode old)).map (rewrite (table old next)) = roots.map (encode next) := by
  induction roots with
  | nil => rfl
  | cons root rest ih => simp only [List.map_cons, rewrite_pointer, ih]

/-- A real failed native allocation has no migration publication or data
write. A successful allocation supplies the fresh destination by arithmetic. -/
def reserve {objects fields} (arena : Arena) (valid : Valid arena) (layout : Layout fields) : Option (Placement objects fields × Arena) :=
  match actual : allocate arena ((layout.capacity + 1) * objects) with
  | none => none
  | some (base, next) => some (⟨layout, base, by have := (allocated actual).1; have := valid.1; omega,
      by have := (allocated actual).2.2.2; have := (allocated actual).1; have := valid.2.2; omega⟩, next)

theorem reserve_facts {objects fields} (arena : Arena) (valid : Valid arena) (layout : Layout fields)
    {next after} (success : @reserve objects fields arena valid layout = some (next, after)) :
    next.layout = layout ∧ allocate arena ((layout.capacity + 1) * objects) = some (next.base, after) := by
  unfold reserve at success
  split at success
  · cases success
  · cases success
    exact ⟨rfl, by assumption⟩

theorem native_transfer {objects fields} (old : Placement objects fields) (arena : Arena) (valid : Valid arena)
    (layout : Layout fields) {next after} (success : @reserve objects fields arena valid layout = some (next, after))
    (older : old.base + (old.layout.capacity + 1) * objects ≤ arena.next)
    (kind : Index objects fields → Kind) (graph : Index objects fields → Value objects fields)
    (memory : Memory) (types : ∀ index, (graph index).kind = kind index) (represented : Represents old graph memory) :
    Valid after ∧
    let initialized := fill next.base ((layout.capacity + 1) * objects) 0 memory
    let final := copy old next kind (indices objects fields) initialized
    Represents next graph final ∧
    (∀ point, point < arena.next → final point = memory point) ∧
    (∀ point, next.base ≤ point → point < next.base + (layout.capacity + 1) * objects →
      (∀ index, point ≠ cell next index) → final point = 0) := by
  obtain ⟨shape, actual⟩ := reserve_facts arena valid layout success
  have start := (allocated actual).1
  have separation : Separated old next := Or.inl (by omega)
  refine ⟨allocation_valid valid actual, ?_, ?_, ?_⟩
  · apply graph_transfer old next kind graph _ separation types
    intro index
    have bound := (cell_bounds old index).2
    rw [fill_at, if_neg (by omega)]
    exact represented index
  · intro point bound
    rw [old_frame old next kind _ _ point (by omega), fill_at, if_neg (by omega)]
  · intro point lower upper notField
    rw [copy_frame old next kind _ _ point (fun index _ => notField index), fill_at, if_pos ⟨lower, upper⟩]

theorem retained_return {objects fields} (original current : Placement objects fields) (kind : Index objects fields → Kind)
    (graph : Index objects fields → Value objects fields) (memory : Memory)
    (separate : Separated original current) (types : ∀ index, (graph index).kind = kind index)
    (represented : Represents current graph memory) :
    Represents original graph (copy current original kind (indices objects fields) memory) :=
  graph_transfer current original kind graph memory (Or.symm separate) types represented

/-- The physical primitive is a native pointer dereference, not a lookup in
an object registry or forward table on the ordinary path. -/
theorem dereference {objects fields} (placement : Placement objects fields) (graph : Index objects fields → Value objects fields)
    (memory : Memory) (represented : Represents placement graph memory) (index : Index objects fields) :
    memory ((encode placement (some (fieldPoint index))).toNat / 8) = encoded placement (graph index) := by
  have bounded := address_bounded placement (fieldPoint index)
  change memory (address placement (fieldPoint index) % 2^64 / 8) = _
  rw [Nat.mod_eq_of_lt bounded, field_address]
  have quotient : 8 * cell placement index / 8 = cell placement index := by omega
  rw [quotient]
  exact represented index

theorem direct_store {objects fields} (placement : Placement objects fields) (graph : Index objects fields → Value objects fields)
    (memory : Memory) (represented : Represents placement graph memory) (index : Index objects fields)
    (value : Value objects fields) :
    Represents placement (put graph index value) (put memory (cell placement index) (encoded placement value)) := by
  intro other
  by_cases same : other = index
  · subst other; simp [put]
  · have different : cell placement other ≠ cell placement index := by intro equal; exact same (cell_injective placement _ _ equal)
    simp [put, same, different, represented other]

/-- Two ordinary loads follow a migrated graph edge. The second load uses
bits read from the heap, including for cyclic and aliased edges. -/
theorem follow {objects fields} (placement : Placement objects fields)
    (graph : Index objects fields → Value objects fields) (memory : Memory)
    (represented : Represents placement graph memory) (source target : Index objects fields)
    (edge : graph source = .pointer (some (fieldPoint target))) :
    memory ((memory (cell placement source)).toNat / 8) = encoded placement (graph target) := by
  rw [represented source, edge]
  exact dereference placement graph memory represented target

end Replacement.PointerTransfer
