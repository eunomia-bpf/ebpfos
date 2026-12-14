import Instances.EBPFOS.Scalar
import Core.FairProgress

/-! Progress of a volatile flag poll after a successful map lookup.
One observation is one read of the flag. The producer may change it
between any two observations. The polling thread need not see a zero
unless a resident contract supplies that guarantee. -/
namespace Replacement.EBPFOS.SafePoll

open Scalar

inductive Poll where
  | plain
  | counted (initial : BitVec 31)
  deriving DecidableEq

/-- The two loop blocks end immediately before the value load. A
nonnegative MOV64 immediate initializes the counted block. Its JNE
tests the low word of the old counter, after R1 has been decremented. -/
def block : Poll → Program
  | .plain => [⟨0x61, 1, 0, 0, 0⟩, ⟨0x55, 1, 0, -2, 0⟩]
  | .counted n =>
    [⟨0xb7, 1, 0, 0, n.toNat⟩, ⟨0x61, 2, 0, 0, 0⟩, ⟨0x15, 2, 0, 7, 0⟩,
     ⟨0xbf, 2, 1, 0, 0⟩, ⟨0x07, 2, 0, 0, 0xffffffff⟩, ⟨0x67, 1, 0, 0, 32⟩,
     ⟨0xbf, 3, 1, 0, 0⟩, ⟨0x77, 3, 0, 0, 32⟩, ⟨0xbf, 1, 2, 0, 0⟩,
     ⟨0x55, 3, 0, -9, 0⟩]

def fetch (memory : Bytes.Memory) (pc size : Nat) : Program :=
  (List.range size).map fun i => instructionAt memory (pc + 8 * i)

theorem fetch_block (memory : Bytes.Memory) (pc : Nat) (poll : Poll)
    (image : Image memory pc (block poll)) :
    fetch memory pc (block poll).length = block poll := by
  have valid : ∀ raw ∈ block poll, Encodable raw := by
    cases poll with
    | plain => simp [block, Encodable]
    | counted n =>
      have bound := n.isLt
      simp [block, Encodable]
      omega
  apply List.ext_getElem
  · simp [fetch]
  intro i _ h
  simp only [fetch, List.getElem_map, List.getElem_range]
  exact image_decoded_index memory pc _ i _ image (List.getElem?_eq_getElem h)
    (valid _ (List.getElem_mem h))

/-- Each trip starts with a volatile read. The counter recurrence
applies only to the busy path. The last subtraction can wrap but its
result never feeds another read when the old low word was zero. -/
def counter (initial : BitVec 31) : Nat → Word
  | 0 => BitVec.ofNat 64 initial.toNat
  | i + 1 => counter initial i - 1

abbrev Samples := Nat → BitVec 32

def back (flag : Samples) (i : Nat) : Poll → Prop
  | .plain => flag i ≠ 0
  | .counted n => flag i ≠ 0 ∧ ((counter n i <<< 32) >>> 32) ≠ 0

/-- The first untaken back edge. The zero-based index is the number
of taken back edges, so the number of volatile reads is one larger. -/
def Stops (poll : Poll) (flag : Samples) (i : Nat) : Prop :=
  (∀ j, j < i → back flag j poll) ∧ ¬ back flag i poll

private theorem counter_value (n : BitVec 31) (i : Nat) (le : i ≤ n.toNat) :
    (counter n i).toNat = n.toNat - i := by
  induction i with
  | zero =>
    have bound := n.isLt
    simp only [counter, BitVec.toNat_ofNat, Nat.sub_zero]
    exact Nat.mod_eq_of_lt (by omega)
  | succ i ih =>
    have old := ih (by omega)
    have one : (1 : Word).toNat = 1 := rfl
    have pos : (1 : Word) ≤ counter n i := by
      rw [BitVec.le_def, one]
      omega
    rw [counter, BitVec.toNat_sub_of_le pos, old, one]
    omega

theorem counted_back (n : BitVec 31) (flag : Samples) (i : Nat) (le : i ≤ n.toNat) :
    back flag i (.counted n) ↔ flag i ≠ 0 ∧ i < n.toNat := by
  have old := counter_value n i le
  have bound := n.isLt
  have low : ((counter n i <<< 32) >>> 32) = counter n i := by
    apply BitVec.eq_of_toNat_eq
    rw [BitVec.toNat_ushiftRight, BitVec.toNat_shiftLeft, Nat.shiftLeft_eq, Nat.shiftRight_eq_div_pow]
    omega
  rw [back, low]
  apply and_congr_right
  intro _
  have zero : counter n i = 0 ↔ (counter n i).toNat = 0 :=
    ⟨fun h => by simp [h], fun h => BitVec.eq_of_toNat_eq h⟩
  rw [Ne, zero]
  omega

private theorem first_stop {poll : Poll} {flag : Samples} {limit : Nat}
    (exit : ¬ back flag limit poll) : ∃ i, i ≤ limit ∧ Stops poll flag i := by
  suffices ∀ k, (∃ j, j ≤ k ∧ ¬ back flag j poll) → ∃ i, i ≤ k ∧ Stops poll flag i from
    this limit ⟨limit, Nat.le_refl _, exit⟩
  intro k
  induction k with
  | zero => simp [Stops]
  | succ k ih =>
    intro witness
    by_cases earlier : ∃ i, i ≤ k ∧ ¬ back flag i poll
    · obtain ⟨i, le, stop⟩ := ih earlier
      exact ⟨i, by omega, stop⟩
    · obtain ⟨i, le, stop⟩ := witness
      refine ⟨i, le, ?_, stop⟩
      intro j lt
      exact Classical.byContradiction fun miss => earlier ⟨j, by omega, miss⟩

theorem counted_stops (n : BitVec 31) (flag : Samples) :
    ∃ i, i ≤ n.toNat ∧ Stops (.counted n) flag i :=
  first_stop (by simp [counted_back n flag n.toNat (Nat.le_refl _)])

theorem busy_exact (n : BitVec 31) (flag : Samples) (busy : ∀ i, flag i ≠ 0) :
    Stops (.counted n) flag n.toNat ∧ ¬ ∃ i, Stops .plain flag i := by
  refine ⟨⟨fun j lt => (counted_back n flag j (by omega)).mpr ⟨busy j, lt⟩,
    by simp [counted_back n flag n.toNat (Nat.le_refl _)]⟩, ?_⟩
  rintro ⟨i, _, exit⟩
  exact exit (busy i)

/-- The entry, block address and observed cell are resolved by the
resident subsystem. A grant for a different cell or callback is irrelevant. -/
structure Site where
  entry : Nat
  pc : Nat
  cell : Nat
  deriving DecidableEq

structure Budget where
  work : Nat
  gap : Nat

/-- The producer has at most this much work and makes a productive
turn within each window of observations while unfinished. A completed
producer must be visible to the reader. -/
def Progress (b : Budget) (flag : Samples) : Prop :=
  ∃ rank : Nat → Nat, ∃ turn : Nat → Prop,
    rank 0 ≤ b.work ∧ (∀ i, rank (i + 1) ≤ rank i) ∧
    (∀ i, turn i → rank (i + 1) < rank i) ∧
    FairProgress.BoundedTurns rank turn b.gap ∧
    ∀ i, rank i = 0 → flag i = 0

abbrev Contracts := Site → Option Budget

/-- Only fetched instructions and the resident table determine the
bound. The empty table models safe admission without protocol grants. -/
def limit (memory : Bytes.Memory) (site : Site) (poll : Poll) (base : Contracts) : Option Nat :=
  if fetch memory site.pc (block poll).length = block poll then
    match poll with
    | .counted n => some n.toNat
    | .plain => (base site).map fun b => b.work * b.gap
  else none

theorem plain_requires_grant {memory site base bound}
    (ok : limit memory site .plain base = some bound) :
    ∃ b, base site = some b ∧ b.work * b.gap = bound := by
  unfold limit at ok
  split at ok
  · cases row : base site with
    | none => simp [row] at ok
    | some b => exact ⟨b, rfl, by simpa [row] using ok⟩
  · contradiction

/-- A matching counted block needs no cooperation, even if every
observation is busy. A plain block requires independent progress evidence. -/
theorem checked_stops {memory site poll base bound} (flag : Samples)
    (ok : limit memory site poll base = some bound)
    (sound : poll = .plain → ∀ b, base site = some b → Progress b flag) :
    fetch memory site.pc (block poll).length = block poll ∧
      ∃ i, i ≤ bound ∧ Stops poll flag i := by
  have accepted := ok
  unfold limit at ok
  split at ok
  · rename_i same
    refine ⟨same, ?_⟩
    cases poll with
    | counted n =>
      have eq : n.toNat = bound := Option.some.inj ok
      rw [← eq]
      exact counted_stops n flag
    | plain =>
      obtain ⟨b, row, eq⟩ := plain_requires_grant accepted
      obtain ⟨rank, turn, initial, mono, productive, bounded, visible⟩ := sound rfl b row
      obtain ⟨t, le, done⟩ := FairProgress.bounded_zero rank turn b.gap mono productive bounded
      have clear : ¬ back flag t .plain := fun h => h (visible t done)
      obtain ⟨i, early, exit⟩ := first_stop clear
      exact ⟨i, eq ▸ Nat.le_trans early (Nat.le_trans le (Nat.mul_le_mul_right b.gap initial)), exit⟩
  · contradiction

/-- Neither the loop shape nor the initial count can be substituted:
the first instruction distinguishes the forms and carries the immediate. -/
theorem shape_unique {memory} {site : Site} {actual claimed base bound}
    (image : Image memory site.pc (block actual))
    (ok : limit memory site claimed base = some bound) : claimed = actual := by
  have first (p : Poll) (matchCode : fetch memory site.pc (block p).length = block p) :
      (block p)[0]? = some (instructionAt memory site.pc) := by
    rw [← matchCode]
    cases p <;> rfl
  unfold limit at ok
  split at ok
  · rename_i code
    have same := (first claimed code).trans (first actual (fetch_block _ _ _ image)).symm
    cases claimed <;> cases actual <;> simp [block] at same ⊢
    exact BitVec.eq_of_toNat_eq same
  · contradiction

theorem safe_counted {memory} {site : Site} (n : BitVec 31)
    (image : Image memory site.pc (block (.counted n))) :
    limit memory site (.counted n) (fun _ => none) = some n.toNat := by
  simp [limit, fetch_block _ _ _ image]

theorem safe_plain {memory} {site : Site} (image : Image memory site.pc (block .plain))
    (claimed : Poll) : limit memory site claimed (fun _ => none) = none := by
  cases ok : limit memory site claimed (fun _ => none) with
  | none => rfl
  | some bound =>
    have same := shape_unique image ok
    simp [same, limit] at ok

end Replacement.EBPFOS.SafePoll
