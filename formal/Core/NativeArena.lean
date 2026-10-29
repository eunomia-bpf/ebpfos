import Core.Calculus
import Std

namespace Replacement.NativeArena

abbrev Word := BitVec 64
abbrev Memory := Nat → Word

/-- Native word-addressed arena; machine pointers are eight times these
indices. The reserved range is owned by the caller, not a shadow heap. -/
structure Arena where
  next : Nat
  limit : Nat

def Valid (arena : Arena) : Prop := 0 < arena.next ∧ arena.next ≤ arena.limit ∧ 8 * arena.limit < 2^64

/-- The ordinary native bump-allocation algorithm, including failure. No
source field or call-path permission check is inserted by this operation. -/
def allocate (arena : Arena) (words : Nat) : Option (Nat × Arena) :=
  if arena.next + words ≤ arena.limit then some (arena.next, ⟨arena.next + words, arena.limit⟩) else none

theorem allocated {arena words base next} (actual : allocate arena words = some (base, next)) :
    base = arena.next ∧ next.next = base + words ∧ next.limit = arena.limit ∧ base + words ≤ arena.limit := by
  unfold allocate at actual
  split at actual
  · cases actual
    exact ⟨rfl, rfl, rfl, by assumption⟩
  · cases actual

theorem allocation_valid {arena words base next} (valid : Valid arena)
    (actual : allocate arena words = some (base, next)) : Valid next := by
  obtain ⟨rfl, cursor, limit, fits⟩ := allocated actual
  simp only [Valid, cursor, limit]
  exact ⟨by have := valid.1; omega, fits, valid.2.2⟩

theorem allocation_extent {arena words base next} (valid : Valid arena)
    (actual : allocate arena words = some (base, next)) (offset : Nat) (inside : offset < words) :
    0 < 8 * base + 8 * offset ∧ 8 * base + 8 * offset + 8 ≤ 8 * arena.limit ∧
      8 * base + 8 * offset < 2^64 := by
  obtain ⟨rfl, _, _, fits⟩ := allocated actual
  obtain ⟨positive, ordered, bounded⟩ := valid
  omega

theorem failure_exact (arena : Arena) (words : Nat) :
    allocate arena words = none ↔ arena.limit < arena.next + words := by simp [allocate]

def fill : Nat → Nat → Word → Memory → Memory
  | _, 0, _, memory => memory
  | base, count + 1, value, memory =>
      fill base count value (put memory (base + count) value)

theorem fill_at (memory : Memory) (base count : Nat) (value : Word) (point : Nat) :
    fill base count value memory point = if base ≤ point ∧ point < base + count then value else memory point := by
  induction count generalizing memory with
  | zero => simp [fill, show ¬ (base ≤ point ∧ point < base) by omega]
  | succ count ih =>
    rw [fill, ih]
    by_cases last : point = base + count
    · subst point; simp [put]
    · by_cases earlier : base ≤ point ∧ point < base + count
      · simp [earlier, show base ≤ point ∧ point < base + (count + 1) by omega]
      · simp [earlier, put, last, show ¬ (base ≤ point ∧ point < base + (count + 1)) by omega]

theorem initialized (memory : Memory) {arena words base next} (valid : Valid arena)
    (actual : allocate arena words = some (base, next)) :
    Valid next ∧ (∀ point, base ≤ point → point < base + words → fill base words 0 memory point = 0) ∧
    (∀ point, point < arena.next → fill base words 0 memory point = memory point) := by
  refine ⟨allocation_valid valid actual, ?_, ?_⟩
  · intro point lower upper; simp [fill_at, lower, upper]
  · intro point old
    have start := (allocated actual).1
    simp [fill_at, show ¬ (base ≤ point ∧ point < base + words) by omega]

/-- Abort reclaims only fresh unpublished space. Old live memory and the
original allocation cursor are restored; no old object is reallocated. -/
def abort (before : Arena) (_prepared : Arena) : Arena := before

theorem abort_available (before prepared : Arena) : abort before prepared = before := rfl

/-- Consecutive allocations cannot overlap, including after failed requests. -/
theorem allocations_disjoint {before mid after first second sizeA sizeB}
    (one : allocate before sizeA = some (first, mid))
    (two : allocate mid sizeB = some (second, after)) : first + sizeA ≤ second := by
  have a := allocated one
  have b := allocated two
  omega

end Replacement.NativeArena
