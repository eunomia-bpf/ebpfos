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

private theorem strict_turn {rank : Nat → Nat} {start gap : Nat}
    (drop : rank (start + gap) < rank start) :
    ∃ i, start ≤ i ∧ i < start + gap ∧ rank (i + 1) < rank i := by
  induction gap with
  | zero => simp at drop
  | succ gap ih =>
    by_cases earlier : rank (start + gap) < rank start
    · obtain ⟨i, lo, hi, turn⟩ := ih earlier
      exact ⟨i, lo, by omega, turn⟩
    · exact ⟨start + gap, by omega, by omega, Nat.lt_of_lt_of_le drop (Nat.le_of_not_lt earlier)⟩

/-- At the level of observed samples, the producer contract requires
exactly a suffix of zeros from the deadline onward. Earlier zeros can
be transient. The converse constructs a possible service schedule,
without identifying it with the actual producer. -/
theorem progress_iff (b : Budget) (flag : Samples) :
    Progress b flag ↔ ∀ i, b.work * b.gap ≤ i → flag i = 0 := by
  constructor
  · rintro ⟨rank, turn, initial, mono, productive, bounded, visible⟩ i late
    obtain ⟨t, le, done⟩ := FairProgress.bounded_zero rank turn b.gap mono productive bounded
    have after := Nat.le_trans le (Nat.le_trans (Nat.mul_le_mul_right b.gap initial) late)
    exact visible i (Nat.eq_zero_of_le_zero (done ▸ FairProgress.rank_le rank mono after))
  · intro clear
    by_cases empty : b.gap = 0
    · refine ⟨fun _ => 0, fun _ => False, Nat.zero_le _, fun _ => Nat.le_refl _,
        fun _ h => False.elim h, fun _ h => False.elim (h rfl), ?_⟩
      exact fun i _ => clear i (by simp [empty])
    have positive := Nat.pos_of_ne_zero empty
    let rank := fun i => b.work - i / b.gap
    refine ⟨rank, fun i => rank (i + 1) < rank i, Nat.sub_le _ _, ?_, fun _ h => h, ?_, ?_⟩
    · intro i
      apply Nat.sub_le_sub_left
      exact (Nat.le_div_iff_mul_le positive).mpr
        (Nat.le_trans (Nat.div_mul_le_self i b.gap) (Nat.le_succ i))
    · intro start pending
      apply strict_turn
      unfold rank at pending ⊢
      rw [Nat.add_div_right _ positive]
      omega
    · intro i done
      exact clear i ((Nat.le_div_iff_mul_le positive).mp (Nat.le_of_sub_eq_zero done))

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
      have clear : flag bound = 0 := (progress_iff b flag).mp (sound rfl b row) bound (Nat.le_of_eq eq)
      exact first_stop (poll := .plain) (fun h => h clear)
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

/-- Instruction indices are relative to the loop block. R0 retains the
resolved flag address throughout. The sample index changes only on LDXW. -/
structure State where
  pc : Nat
  reads : Nat
  r1 : Word
  r2 : Word
  r3 : Word
  deriving DecidableEq

private def jump (pc : Nat) (off : Int) : Nat := ((pc : Int) + 1 + off).toNat

/-- Single-instruction semantics for the forms in the two blocks.
Falling through the end leaves the following value load unexecuted. -/
def tick (code : Program) (flag : Samples) (s : State) : Option State := do
  let op ← code[s.pc]?
  let next := {s with pc := s.pc + 1}
  match op with
  | ⟨0xb7, 1, 0, 0, imm⟩ =>
    if imm < 2^31 then some {next with r1 := BitVec.ofNat 64 imm} else none
  | ⟨0x61, 1, 0, 0, 0⟩ => some {next with r1 := (flag s.reads).setWidth 64, reads := s.reads + 1}
  | ⟨0x61, 2, 0, 0, 0⟩ => some {next with r2 := (flag s.reads).setWidth 64, reads := s.reads + 1}
  | ⟨0x15, 2, 0, off, 0⟩ => some {s with pc := if s.r2 = 0 then jump s.pc off else s.pc + 1}
  | ⟨0x55, 1, 0, off, 0⟩ => some {s with pc := if s.r1 = 0 then s.pc + 1 else jump s.pc off}
  | ⟨0x55, 3, 0, off, 0⟩ => some {s with pc := if s.r3 = 0 then s.pc + 1 else jump s.pc off}
  | ⟨0xbf, 2, 1, 0, 0⟩ => some {next with r2 := s.r1}
  | ⟨0xbf, 3, 1, 0, 0⟩ => some {next with r3 := s.r1}
  | ⟨0xbf, 1, 2, 0, 0⟩ => some {next with r1 := s.r2}
  | ⟨0x07, 2, 0, 0, imm⟩ => some {next with r2 := s.r2 + (BitVec.ofNat 32 imm).signExtend 64}
  | ⟨0x67, 1, 0, 0, 32⟩ => some {next with r1 := s.r1 <<< 32}
  | ⟨0x77, 3, 0, 0, 32⟩ => some {next with r3 := s.r3 >>> 32}
  | _ => none

def run (code : Program) (flag : Samples) : Nat → State → Option State
  | 0, s => some s
  | k + 1, s => (tick code flag s).bind (run code flag k)

private theorem run_suffix {code flag s t a} (first : run code flag a s = some t) (b : Nat) :
    run code flag (a + b) s = run code flag b t := by
  induction a generalizing s with
  | zero =>
    simp [run] at first
    subst s
    simp
  | succ k ih =>
    rw [Nat.succ_add, run]
    rw [run] at first
    cases step : tick code flag s with
    | none => simp [step] at first
    | some v =>
      rw [step] at first
      exact ih first

private theorem append_run {code flag s t u a b}
    (first : run code flag a s = some t) (second : run code flag b t = some u) :
    run code flag (a + b) s = some u :=
  (run_suffix first b).trans second

/-- No longer execution of the same block is possible once its end
has been reached. This concerns the block alone, before the value load. -/
theorem past_exit {code flag s t steps} (done : run code flag steps s = some t)
    (exitPC : t.pc = code.length) {longer : Nat} (lt : steps < longer) :
    run code flag longer s = none := by
  rw [show longer = steps + ((longer - steps - 1) + 1) by omega, run_suffix done, run]
  have endCode : code[t.pc]? = none := List.getElem?_eq_none (Nat.le_of_eq exitPC.symm)
  have stuck : tick code flag t = none := by
    unfold tick
    rw [endCode]
    rfl
  rw [stuck]
  rfl

private theorem wide_zero (x : BitVec 32) : x.setWidth 64 = 0 ↔ x = 0 := by
  constructor
  · intro h
    apply BitVec.eq_of_toNat_eq
    have eq := congrArg BitVec.toNat h
    have bound := x.isLt
    simp [BitVec.toNat_setWidth] at eq ⊢
    omega
  · rintro rfl; rfl

private def AtRead (poll : Poll) (i : Nat) (s : State) : Prop :=
  s.reads = i ∧ match poll with
    | .plain => s.pc = 0
    | .counted n => s.pc = 1 ∧ s.r1 = counter n i

/-- Counting starts at the load. A zero sample skips the decrement. -/
def trip (poll : Poll) (sample : BitVec 32) : Nat :=
  match poll with
  | .plain => 2
  | .counted _ => if sample = 0 then 2 else 9

private theorem plain_steps (flag : Samples) (i : Nat) (a b c : Word) :
    run (block .plain) flag 2 ⟨0, i, a, b, c⟩ =
      some ⟨if (flag i).setWidth 64 = 0 then 2 else 0, i + 1, (flag i).setWidth 64, b, c⟩ := by
  rfl

private theorem test_flag (n : BitVec 31) (flag : Samples) (i : Nat) (a b c : Word) :
    run (block (.counted n)) flag 2 ⟨1, i, a, b, c⟩ =
      some ⟨if (flag i).setWidth 64 = 0 then 10 else 3, i + 1, a, (flag i).setWidth 64, c⟩ := by
  rfl

private theorem test_count (n : BitVec 31) (flag : Samples) (i : Nat) (a b c : Word) :
    run (block (.counted n)) flag 7 ⟨3, i, a, b, c⟩ =
      some ⟨if ((a <<< 32) >>> 32) = 0 then 10 else 1, i, a - 1, a - 1, (a <<< 32) >>> 32⟩ := by
  rw [← BitVec.add_neg_eq_sub]
  rfl

private theorem one_trip (poll : Poll) (flag : Samples) (i : Nat) (s : State)
    (atRead : AtRead poll i s) :
    ∃ t, run (block poll) flag (trip poll (flag i)) s = some t ∧
      (back flag i poll → AtRead poll (i + 1) t) ∧
      (¬ back flag i poll → t.pc = (block poll).length ∧ t.reads = i + 1) := by
  rcases s with ⟨pc, reads, a, b, c⟩
  cases poll with
  | plain =>
    obtain ⟨rfl, rfl⟩ : reads = i ∧ pc = 0 := atRead
    refine ⟨_, plain_steps flag reads a b c, ?_, ?_⟩
    · intro h
      change flag reads ≠ 0 at h
      exact ⟨rfl, if_neg (mt (wide_zero _).mp h)⟩
    · intro h
      have clear : flag reads = 0 := Classical.byContradiction h
      exact ⟨if_pos ((wide_zero _).mpr clear), rfl⟩
  | counted n =>
    obtain ⟨rfl, rfl, rfl⟩ : reads = i ∧ pc = 1 ∧ a = counter n i := atRead
    have first := test_flag n flag reads (counter n reads) b c
    by_cases clear : flag reads = 0
    · rw [if_pos ((wide_zero _).mpr clear)] at first
      rw [trip, if_pos clear]
      exact ⟨_, first, fun h => (h.1 clear).elim, fun _ => ⟨rfl, rfl⟩⟩
    · rw [if_neg (mt (wide_zero _).mp clear)] at first
      rw [trip, if_neg clear]
      have finish := append_run first
        (test_count n flag (reads + 1) (counter n reads) ((flag reads).setWidth 64) c)
      refine ⟨_, finish, ?_, ?_⟩
      · intro h
        exact ⟨rfl, if_neg h.2, rfl⟩
      · intro h
        have zero : ((counter n reads <<< 32) >>> 32) = 0 :=
          Classical.byContradiction (fun nz => h ⟨clear, nz⟩)
        exact ⟨if_pos zero, rfl⟩

/-- Instructions before observation i, including initialization. -/
def beforeRead : Poll → Nat → Nat
  | .plain, i => 2 * i
  | .counted _, i => 1 + 9 * i

private theorem next_read {poll flag i} (again : back flag i poll) :
    beforeRead poll i + trip poll (flag i) = beforeRead poll (i + 1) := by
  cases poll with
  | plain => simp [beforeRead, trip, Nat.mul_add]
  | counted n =>
    rw [trip, if_neg again.1]
    simp only [beforeRead]
    omega

private theorem reach_read (poll : Poll) (flag : Samples) (i : Nat) (a b c : Word)
    (earlier : ∀ j, j < i → back flag j poll) :
    ∃ s, run (block poll) flag (beforeRead poll i) ⟨0, 0, a, b, c⟩ = some s ∧ AtRead poll i s := by
  induction i with
  | zero =>
    cases poll with
    | plain => exact ⟨⟨0, 0, a, b, c⟩, rfl, rfl, rfl⟩
    | counted n =>
      refine ⟨⟨1, 0, counter n 0, b, c⟩, ?_, rfl, rfl, rfl⟩
      change (if n.toNat < 2^31 then some _ else none : Option State).bind _ = _
      rw [if_pos n.isLt]
      rfl
  | succ k ih =>
    have again := earlier k (Nat.lt_succ_self _)
    obtain ⟨s, prefixRun, ready⟩ := ih (fun j lt => earlier j (by omega))
    obtain ⟨t, steps, next, _⟩ := one_trip poll flag k s ready
    rw [← next_read again]
    exact ⟨t, append_run prefixRun steps, next again⟩

/-- The first untaken back edge reaches the instruction immediately
following the block, after exactly i + 1 observations. -/
theorem run_to_exit {poll flag i} (stop : Stops poll flag i) (a b c : Word) :
    ∃ t, run (block poll) flag (beforeRead poll i + trip poll (flag i)) ⟨0, 0, a, b, c⟩ = some t ∧
      t.pc = (block poll).length ∧ t.reads = i + 1 := by
  obtain ⟨s, prefixRun, ready⟩ := reach_read poll flag i a b c stop.1
  obtain ⟨t, steps, _, done⟩ := one_trip poll flag i s ready
  exact ⟨t, append_run prefixRun steps, done stop.2⟩

/-- A counted block executes one initialization and at most nine
instructions per observation. A plain block always uses two per read. -/
theorem checked_run {memory site poll base bound} (flag : Samples) (a b c : Word)
    (ok : limit memory site poll base = some bound)
    (sound : poll = .plain → ∀ budget, base site = some budget → Progress budget flag) :
    let code := fetch memory site.pc (block poll).length
    ∃ steps t, run code flag steps ⟨0, 0, a, b, c⟩ = some t ∧
      t.pc = code.length ∧ t.reads ≤ bound + 1 ∧ steps ≤ beforeRead poll (bound + 1) := by
  obtain ⟨same, i, bounded, stop⟩ := checked_stops flag ok sound
  obtain ⟨t, steps, pc, reads⟩ := run_to_exit stop a b c
  dsimp only
  rw [same]
  refine ⟨_, t, steps, pc, by omega, ?_⟩
  cases poll with
  | plain => simp only [trip, beforeRead]; omega
  | counted n =>
    simp only [trip, beforeRead]
    split <;> omega

/-- Up to and including the last permitted read, the counted block
observes the same first zero as a plain poll on the same samples. -/
theorem clear_run {flag i} (first : Stops .plain flag i) (n : BitVec 31)
    (within : i ≤ n.toNat) (a b c : Word) :
    flag i = 0 ∧ Stops (.counted n) flag i ∧
    ∃ t, run (block (.counted n)) flag (3 + 9 * i) ⟨0, 0, a, b, c⟩ = some t ∧
      t.pc = 10 ∧ t.reads = i + 1 := by
  have clear : flag i = 0 := by simpa [back] using first.2
  have stop : Stops (.counted n) flag i := by
    refine ⟨fun j lt => ?_, fun again => again.1 clear⟩
    exact (counted_back n flag j (by omega)).mpr ⟨first.1 j lt, by omega⟩
  have done := run_to_exit stop a b c
  rw [trip, if_pos clear, beforeRead] at done
  rw [show 3 + 9 * i = 1 + 9 * i + 2 by omega]
  exact ⟨clear, stop, done⟩

/-- For a fetched block with enough reads, the first zero is observed
by the producer deadline, including when the two bounds coincide. -/
theorem deadline_run {memory pc budget flag} {n : BitVec 31}
    (image : Image memory pc (block (.counted n))) (progress : Progress budget flag)
    (enough : budget.work * budget.gap ≤ n.toNat) (a b c : Word) :
    ∃ i, i ≤ budget.work * budget.gap ∧ flag i = 0 ∧ Stops .plain flag i ∧
      ∃ t, run (fetch memory pc (block (.counted n)).length) flag (3 + 9 * i)
        ⟨0, 0, a, b, c⟩ = some t ∧ t.pc = 10 ∧ t.reads = i + 1 := by
  have clear := (progress_iff budget flag).mp progress _ (Nat.le_refl _)
  obtain ⟨i, early, first⟩ := first_stop (flag := flag) (poll := .plain)
    (limit := budget.work * budget.gap) (fun again => again clear)
  obtain ⟨sample, _, done⟩ := clear_run first n (Nat.le_trans early enough) a b c
  rw [fetch_block _ _ _ image]
  exact ⟨i, early, sample, first, done⟩

/-- The full instruction count characterizes exhaustion. A clear final
read uses the same number of observations but seven fewer instructions.
Samples after the last permitted read are unconstrained. -/
theorem timeout_iff (n : BitVec 31) (flag : Samples) (a b c : Word) :
    (∃ t, run (block (.counted n)) flag (1 + 9 * (n.toNat + 1)) ⟨0, 0, a, b, c⟩ = some t ∧
      t.pc = 10 ∧ t.reads = n.toNat + 1) ↔ ∀ i, i ≤ n.toNat → flag i ≠ 0 := by
  constructor
  · rintro ⟨t, full, _⟩ i within clear
    obtain ⟨j, earlier, first⟩ := first_stop (flag := flag) (poll := .plain)
      (limit := i) (fun again => again clear)
    obtain ⟨_, _, s, done, exitPC, _⟩ := clear_run first n (Nat.le_trans earlier within) a b c
    have past := past_exit done exitPC (longer := 1 + 9 * (n.toNat + 1)) (by omega)
    rw [full] at past
    contradiction
  · intro busy
    have stop : Stops (.counted n) flag n.toNat :=
      ⟨fun j lt => (counted_back n flag j (by omega)).mpr ⟨busy j (by omega), lt⟩,
        by simp [counted_back n flag n.toNat (Nat.le_refl _)]⟩
    have done := run_to_exit stop a b c
    rw [trip, if_neg (busy _ (Nat.le_refl _)), beforeRead] at done
    rw [show 1 + 9 * (n.toNat + 1) = 1 + 9 * n.toNat + 9 by omega]
    exact done

/-- The producer can meet its budget and still leave every permitted
read busy exactly when the initial counter falls short of the deadline.
The witness delays the first visible zero until the deadline itself. -/
theorem timeout_possible_iff (budget : Budget) (n : BitVec 31) (a b c : Word) :
    (∃ flag, Progress budget flag ∧
      ∃ t, run (block (.counted n)) flag (1 + 9 * (n.toNat + 1)) ⟨0, 0, a, b, c⟩ = some t ∧
        t.pc = 10 ∧ t.reads = n.toNat + 1) ↔ n.toNat < budget.work * budget.gap := by
  simp only [timeout_iff, progress_iff]
  constructor
  · rintro ⟨flag, visible, busy⟩
    exact Nat.lt_of_not_ge fun late => busy n.toNat (Nat.le_refl _) (visible n.toNat late)
  · intro early
    refine ⟨fun i => if i < budget.work * budget.gap then 1 else 0, ?_, ?_⟩
    · intro i late
      exact if_neg (Nat.not_lt_of_ge late)
    · intro i within
      simp [Nat.lt_of_le_of_lt within early]

private theorem exit_unique {code flag s a b t u}
    (first : run code flag a s = some t) (left : t.pc = code.length)
    (second : run code flag b s = some u) (right : u.pc = code.length) :
    a = b ∧ t = u := by
  have eq : a = b := by
    rcases Nat.lt_trichotomy a b with lt | same | gt
    · rw [past_exit first left lt] at second
      contradiction
    · exact same
    · rw [past_exit second right gt] at first
      contradiction
  subst b
  exact ⟨rfl, Option.some.inj (first.symm.trans second)⟩

/-- Classify every counted exit before the subsequent value load.
On a clear sample R1 still holds the remaining count. On exhaustion
the decrement wraps and both R1 and R2 hold all ones. -/
theorem exit_registers {n : BitVec 31} {flag : Samples} {steps : Nat} {a b c : Word} {t : State}
    (done : run (block (.counted n)) flag steps ⟨0, 0, a, b, c⟩ = some t)
    (exitPC : t.pc = 10) :
    (∃ i, i ≤ n.toNat ∧ Stops .plain flag i ∧ t.reads = i + 1 ∧
      steps = 3 + 9 * i ∧ t.r1.toNat = n.toNat - i ∧ t.r2 = 0) ∨
    ((∀ i, i ≤ n.toNat → flag i ≠ 0) ∧ t.reads = n.toNat + 1 ∧
      steps = 1 + 9 * (n.toNat + 1) ∧ t.r1 = -1 ∧ t.r2 = -1 ∧ t.r3 = 0) := by
  obtain ⟨i, within, stop⟩ := counted_stops n flag
  obtain ⟨⟨pc, reads, r1, r2, r3⟩, pre, ready⟩ := reach_read (.counted n) flag i a b c stop.1
  obtain ⟨rfl, rfl, rfl⟩ : i = reads ∧ 1 = pc ∧ counter n i = r1 :=
    ⟨ready.1.symm, ready.2.1.symm, ready.2.2.symm⟩
  have test := test_flag n flag i (counter n i) r2 r3
  have value := counter_value n i within
  by_cases clear : flag i = 0
  · have zero := (wide_zero _).mpr clear
    rw [if_pos zero] at test
    obtain ⟨cost, rfl⟩ := exit_unique done exitPC (append_run pre test) rfl
    refine Or.inl ⟨i, within, ⟨fun j lt => (stop.1 j lt).1, fun busy => busy clear⟩,
      rfl, ?_, value, zero⟩
    rw [cost, beforeRead]
    omega
  · have last : i = n.toNat := by
      have ended := stop.2
      rw [counted_back n flag i within] at ended
      exact Nat.le_antisymm within (Nat.le_of_not_lt fun lt => ended ⟨clear, lt⟩)
    have zero : counter n i = 0 := BitVec.eq_of_toNat_eq (by rw [value, last, Nat.sub_self]; rfl)
    rw [if_neg (mt (wide_zero _).mp clear)] at test
    have tail := test_count n flag (i + 1) (counter n i) ((flag i).setWidth 64) r3
    have finish := append_run pre (append_run test tail)
    rw [zero] at finish
    obtain ⟨cost, rfl⟩ := exit_unique done exitPC finish rfl
    refine Or.inr ⟨?_, congrArg Nat.succ last, ?_, rfl, rfl, rfl⟩
    · intro j le
      by_cases same : j = i
      · exact same.symm ▸ clear
      · exact (stop.1 j (by omega)).1
    · rw [cost, beforeRead]
      omega

/-- A nonzero R2 on exit means that every permitted read was busy.
This concerns the samples already read, not any subsequent observation. -/
theorem exhausted_iff {n : BitVec 31} {flag : Samples} {steps : Nat} {a b c : Word} {t : State}
    (done : run (block (.counted n)) flag steps ⟨0, 0, a, b, c⟩ = some t)
    (exitPC : t.pc = 10) :
    t.r2 ≠ 0 ↔ ∀ i, i ≤ n.toNat → flag i ≠ 0 := by
  rcases exit_registers done exitPC with clear | busy
  · obtain ⟨i, le, first, _, _, _, zero⟩ := clear
    exact ⟨fun nz => (nz zero).elim, fun all => (first.2 (all i le)).elim⟩
  · obtain ⟨all, _, _, _, wrapped, _⟩ := busy
    rw [wrapped]
    exact ⟨fun _ => all, fun _ => by decide⟩

/-- A clear exit is guaranteed for every compatible producer exactly
when the counter reaches the deadline and the instruction budget
covers a first zero at that index. The zero takes the short exit,
even if it uses the final read. -/
theorem clear_budget_iff {memory pc} (budget : Budget) (n : BitVec 31)
    (image : Image memory pc (block (.counted n))) (a b c : Word) (fuel : Nat) :
    (∀ flag, Progress budget flag →
      ∃ steps t, steps ≤ fuel ∧
        run (fetch memory pc (block (.counted n)).length) flag steps ⟨0, 0, a, b, c⟩ = some t ∧
        t.pc = 10 ∧ t.r2 = 0) ↔
    budget.work * budget.gap ≤ n.toNat ∧ 3 + 9 * (budget.work * budget.gap) ≤ fuel := by
  rw [fetch_block _ _ _ image]
  constructor
  · intro guarantee
    let latest : Samples := fun i => if i < budget.work * budget.gap then 1 else 0
    have progress : Progress budget latest :=
      (progress_iff _ _).mpr fun _ le => if_neg (Nat.not_lt_of_ge le)
    obtain ⟨steps, t, fits, done, exited, zero⟩ := guarantee latest progress
    rcases exit_registers done exited with clear | busy
    · obtain ⟨i, le, first, _, cost, _⟩ := clear
      have late : budget.work * budget.gap ≤ i := by
        apply Nat.le_of_not_lt
        intro early
        exact first.2 (by simp [back, latest, early])
      omega
    · exact ((exhausted_iff done exited).mpr busy.1 zero).elim
  · rintro ⟨enough, fits⟩ flag progress
    obtain ⟨i, early, clear, _, t, done, exited, _⟩ :=
      deadline_run image progress enough a b c
    rw [fetch_block _ _ _ image] at done
    refine ⟨3 + 9 * i, t, by omega, done, exited, ?_⟩
    exact Classical.byContradiction fun nz =>
      (exhausted_iff done exited).mp nz i (Nat.le_trans early enough) clear

namespace Publication

open X86TSO

/-- A single writer publishes a payload followed by one clear marker.
Each address denotes a distinct aligned location. The flag observation
uses its low 32 bits. A sample boundary can span any finite number of
issues, flushes and reads, including none. -/
structure Stream where
  writer : Nat
  reader : Nat
  marker : Nat
  initial : Nat → Word
  payload : List (Write Nat Word)
  separate : reader ≠ writer
  busy : (initial marker).setWidth 32 ≠ 0
  unique : ∀ w ∈ payload, w.1 ≠ marker
  sample : Nat → TSOPublication.State Nat Word
  start : TSOPublication.Invariant writer initial (payload ++ [(marker, 0)]) (sample 0)
  between : ∀ i, ∃ trace,
    Execution (TSOPublication.Step writer) (sample i) trace (sample (i + 1))

namespace Stream

variable (s : Stream)

def flag : Samples := fun i => (read (s.sample i).machine s.reader s.marker).setWidth 32

def unissued (i : Nat) : Nat := (s.sample i).remaining.length

def outstanding (i : Nat) : Nat :=
  s.unissued i + ((s.sample i).machine.buffers s.writer).length

private theorem valid (i : Nat) :
    TSOPublication.Invariant s.writer s.initial (s.payload ++ [(s.marker, 0)]) (s.sample i) := by
  induction i with
  | zero => exact s.start
  | succ i ih =>
    obtain ⟨_, run⟩ := s.between i
    exact TSOPublication.history ih run

private theorem counts {writer : Nat} {a b : TSOPublication.State Nat Word} {trace}
    (run : Execution (TSOPublication.Step writer) a trace b) :
    b.remaining.length ≤ a.remaining.length ∧
    b.remaining.length + (b.machine.buffers writer).length ≤
      a.remaining.length + (a.machine.buffers writer).length := by
  induction run with
  | nil => exact ⟨Nat.le_refl _, Nat.le_refl _⟩
  | cons step _ ih =>
    cases step with
    | issue _ _ todo =>
      simp only [enqueue, put_same, List.length_append, List.length_cons, List.length_nil] at ih
      rw [todo]
      simp only [List.length_cons]
      omega
    | flush _ _ head =>
      simp only [put_same] at ih
      rw [head]
      simp only [List.length_cons]
      omega
    | observe => exact ih

private theorem mono (i : Nat) :
    s.unissued (i + 1) ≤ s.unissued i ∧ s.outstanding (i + 1) ≤ s.outstanding i := by
  obtain ⟨_, run⟩ := s.between i
  exact counts run

private theorem complete {i : Nat} (done : s.outstanding i = 0) :
    (s.sample i).remaining = [] ∧ (s.sample i).machine.buffers s.writer = [] ∧
    (s.sample i).machine.memory = applyWrites (s.payload ++ [(s.marker, 0)]) s.initial := by
  obtain ⟨⟨emitted, split, stored⟩, _⟩ := s.valid i
  simp [outstanding, unissued] at done
  rw [done.2, done.1, List.append_nil, List.append_nil] at split
  exact ⟨done.1, done.2, by rw [split, stored]⟩

/-- Issuing the clear is insufficient. The reader sees zero exactly
when there are neither unissued nor buffered writes. -/
theorem clear_iff (i : Nat) : s.flag i = 0 ↔ s.outstanding i = 0 := by
  have inv := s.valid i
  rw [flag, empty_read _ _ _ (inv.2 _ s.separate)]
  constructor
  · intro seen
    apply Classical.byContradiction
    intro unfinished
    obtain ⟨⟨emitted, split, stored⟩, _⟩ := inv
    have len := congrArg List.length split
    simp only [List.length_append, List.length_cons, List.length_nil] at len
    unfold outstanding unissued at unfinished
    have pre : emitted <+: s.payload := List.prefix_of_prefix_length_le
      (show emitted <+: s.payload ++ [(s.marker, 0)] from
        ⟨_, by rw [split, List.append_assoc]⟩)
      (List.prefix_append _ _) (by omega)
    have away := pending_avoids emitted s.marker (fun w mem => s.unique w (pre.subset mem))
    rw [stored, applyWrites_at, away] at seen
    exact s.busy seen
  · intro done
    rw [(s.complete done).2.2, apply_append, applyWrites, applyWrites, put_same]
    rfl

private def queue (writer : Nat) (a : TSOPublication.State Nat Word) :=
  a.machine.buffers writer ++ a.remaining

/-- Expose one store in publication order. When the buffer is empty,
the writer must issue the next store before it can flush it. -/
private theorem expose {writer : Nat} {a : TSOPublication.State Nat Word} {w rest}
    (next : queue writer a = w :: rest) :
    ∃ u trace, Execution (TSOPublication.Step writer) a trace u ∧
      u.machine.memory w.1 = w.2 ∧ queue writer u = rest := by
  unfold queue at next
  cases head : a.machine.buffers writer with
  | nil =>
    rw [head, List.nil_append] at next
    have issued := TSOPublication.Step.issue (leader := writer) a w rest next
    have buffered : (enqueue a.machine writer w).buffers writer = [w] := by
      simp [enqueue, head, put_same]
    have flushed := TSOPublication.Step.flush (leader := writer) ⟨enqueue a.machine writer w, rest⟩ w [] buffered
    exact ⟨_, _, .cons issued (.cons flushed (.nil _)), put_same _ _ _, by simp [queue, put_same]⟩
  | cons first tail =>
    rw [head, List.cons_append] at next
    obtain ⟨rfl, rfl⟩ := List.cons.inj next
    exact ⟨_, _, .cons (.flush a _ _ head) (.nil _), put_same _ _ _, by simp [queue, put_same]⟩

private theorem expose_member {writer : Nat} {a : TSOPublication.State Nat Word}
    {address : Nat} {value : Word} (hit : (address, value) ∈ queue writer a) :
    ∃ u trace, Execution (TSOPublication.Step writer) a trace u ∧
      u.machine.memory address = value := by
  generalize eq : queue writer a = writes at hit
  induction writes generalizing a with
  | nil => contradiction
  | cons w rest ih =>
    obtain ⟨mid, tr, run, visible, later⟩ := expose eq
    rcases List.mem_cons.mp hit with rfl | tail
    · exact ⟨mid, tr, run, visible⟩
    · obtain ⟨u, _, finish, seen⟩ := ih later tail
      exact ⟨u, _, run.append finish, seen⟩

private theorem origin {writer : Nat} {a u : TSOPublication.State Nat Word} {trace}
    (run : Execution (TSOPublication.Step writer) a trace u) (address : Nat) :
    u.machine.memory address = a.machine.memory address ∨
      (address, u.machine.memory address) ∈ queue writer a := by
  induction run with
  | nil => exact .inl rfl
  | cons first _ ih =>
    cases first with
    | issue _ _ todo =>
      simpa only [queue, enqueue, put_same, List.append_assoc, List.singleton_append, todo] using ih
    | flush w rest head =>
      rw [queue, head, List.cons_append, List.mem_cons]
      rcases ih with now | future
      · by_cases same : address = w.1
        · exact .inr (.inl (Prod.ext same (by simpa [same, put] using now)))
        · exact .inl (by simpa [put, same] using now)
      · exact .inr (.inr (by simpa [queue, put_same] using future))
    | observe => exact ih

/-- A load may occur immediately, or after any finite continuation of
this publication. Repeated stores can expose intermediate values. -/
def Possible (i address : Nat) (value : Word) : Prop :=
  ∃ u trace, Execution (TSOPublication.Step s.writer) (s.sample i) trace u ∧
    read u.machine s.reader address = value

theorem possible_iff (i address : Nat) (value : Word) :
    s.Possible i address value ↔ (s.sample i).machine.memory address = value ∨
      (address, value) ∈ (s.sample i).machine.buffers s.writer ++ (s.sample i).remaining := by
  have localRead {u trace}
      (run : Execution (TSOPublication.Step s.writer) (s.sample i) trace u) :
      read u.machine s.reader address = u.machine.memory address :=
    empty_read _ _ _ ((TSOPublication.history (s.valid i) run).2 _ s.separate)
  constructor
  · rintro ⟨u, tr, run, seen⟩
    rw [localRead run] at seen
    subst value
    exact (origin run address).imp_left Eq.symm
  · rintro (now | future)
    · exact ⟨_, _, .nil _, (localRead (.nil _)).trans now⟩
    · obtain ⟨u, tr, run, seen⟩ := expose_member (a := s.sample i) (writer := s.writer) future
      exact ⟨u, tr, run, (localRead run).trans seen⟩

/-- Compare each pending write to this location with the current value.
Looking only at the last store would miss a temporary change. -/
def settled (i address : Nat) : Bool :=
  (queue s.writer (s.sample i)).all fun w =>
    decide (w.1 = address → w.2 = (s.sample i).machine.memory address)

private theorem unchanged (writes : List (Write Nat Word)) (memory : Nat → Word)
    (address : Nat) (same : ∀ w ∈ writes, w.1 = address → w.2 = memory address) :
    applyWrites writes memory address = memory address := by
  induction writes generalizing memory with
  | nil => rfl
  | cons w rest ih =>
    have kept : put memory w.1 w.2 address = memory address := by
      by_cases hit : w.1 = address
      · simp [put, hit, same w (by simp) hit]
      · simp [put, Ne.symm hit]
    rw [applyWrites, ih _ (fun v mem eq => (same v (List.mem_cons_of_mem _ mem) eq).trans
      kept.symm), kept]

/-- This is a condition on the publication state at a sample, including
unissued writes. The polling thread cannot infer it from a busy flag. -/
theorem settled_iff (i address : Nat) (away : address ≠ s.marker) :
    s.settled i address = true ↔
      ∀ value, s.Possible i address value → value = applyWrites s.payload s.initial address := by
  simp only [settled, List.all_eq_true, decide_eq_true_eq]
  constructor
  · intro same value possible
    obtain ⟨⟨emitted, split, stored⟩, _⟩ := s.valid i
    rw [List.append_assoc] at split
    have final : applyWrites (s.payload ++ [(s.marker, 0)]) s.initial address =
        (s.sample i).machine.memory address := by
      rw [split, apply_append, ← stored]
      exact unchanged _ _ _ same
    rw [apply_append, applyWrites, applyWrites] at final
    simp only [put, if_neg away] at final
    rw [final]
    rcases (s.possible_iff i address value).mp possible with now | future
    · exact now.symm
    · exact same (address, value) future rfl
  · rintro all ⟨loc, value⟩ mem eq
    change loc = address at eq
    subst loc
    exact (all value ((s.possible_iff ..).mpr (.inr mem))).trans
      (all _ ((s.possible_iff ..).mpr (.inl rfl))).symm

private theorem clear_settled {i : Nat} (clear : s.flag i = 0) (address : Nat) :
    s.settled i address = true := by
  obtain ⟨empty, drained, _⟩ := s.complete ((s.clear_iff i).mp clear)
  simp [settled, queue, empty, drained]

/-- After a clear sample the only remaining actions in this publication
are observations. Even a later load sees the last write to its location. -/
theorem read_after {i : Nat} (clear : s.flag i = 0)
    {u : TSOPublication.State Nat Word} {trace}
    (later : Execution (TSOPublication.Step s.writer) (s.sample i) trace u)
    (address : Nat) (away : address ≠ s.marker) :
    read u.machine s.reader address = applyWrites s.payload s.initial address := by
  exact (s.settled_iff i address away).mp (s.clear_settled clear address) _
    ⟨u, trace, later, rfl⟩

/-- R2 reports completion at the last load, even without a service
guarantee. The writer may make further progress after a timeout. -/
theorem exit_iff {n : BitVec 31} {steps : Nat} {a b c : Word} {t : State}
    (done : run (block (.counted n)) s.flag steps ⟨0, 0, a, b, c⟩ = some t)
    (exitPC : t.pc = 10) :
    t.r2 = 0 ↔ s.outstanding (t.reads - 1) = 0 := by
  rw [← s.clear_iff]
  rcases exit_registers done exitPC with clear | busy
  · obtain ⟨i, _, first, reads, _, _, zero⟩ := clear
    have seen : s.flag i = 0 := by simpa [back] using first.2
    simp [reads, zero, seen]
  · obtain ⟨all, reads, _, _, wrapped, _⟩ := busy
    have nz : (-1 : Word) ≠ 0 := by decide
    rw [reads, Nat.add_sub_cancel, wrapped]
    exact iff_of_false nz (all _ (Nat.le_refl _))

/-- The last permitted sample suffices to decide stability at the
actual exit. A clear exit can occur earlier, but its completed
publication stays complete. A timeout uses the entire read budget. -/
theorem exit_read_iff {n : BitVec 31} {steps : Nat} {a b c : Word} {t : State}
    (done : run (block (.counted n)) s.flag steps ⟨0, 0, a, b, c⟩ = some t)
    (exitPC : t.pc = 10) (address : Nat) (away : address ≠ s.marker) :
    (∀ value, s.Possible (t.reads - 1) address value →
      value = applyWrites s.payload s.initial address) ↔
    s.settled n.toNat address = true := by
  rw [← s.settled_iff _ _ away]
  rcases exit_registers done exitPC with clear | timeout
  · obtain ⟨i, within, first, reads, _⟩ := clear
    rw [reads, Nat.add_sub_cancel]
    have seen : s.flag i = 0 := by simpa [back] using first.2
    have last : s.flag n.toNat = 0 := (s.clear_iff _).mpr (Nat.eq_zero_of_le_zero
      (Nat.le_trans (FairProgress.rank_le s.outstanding (fun j => (s.mono j).2) within)
        (Nat.le_of_eq ((s.clear_iff i).mp seen))))
    exact iff_of_true (s.clear_settled seen address) (s.clear_settled last address)
  · rw [timeout.2.1, Nat.add_sub_cancel]

/-- Number of FIFO flushes through the last write that changes this
address. Redundant writes after that point need not become visible. -/
def through (address : Nat) : List (Write Nat Word) → (Nat → Word) → Nat
  | [], _ => 0
  | (loc, v) :: rest, mem =>
    let later := through address rest (put mem loc v)
    if later = 0 ∧ (loc = address → v = mem address) then 0 else later + 1

private theorem through_zero (address : Nat) (writes : List (Write Nat Word))
    (mem : Nat → Word) :
    through address writes mem = 0 ↔
      ∀ w ∈ writes, w.1 = address → w.2 = mem address := by
  induction writes generalizing mem with
  | nil => simp [through]
  | cons w rest ih =>
    obtain ⟨loc, v⟩ := w
    simp only [through, ite_eq_left_iff, Nat.succ_ne_zero, imp_false, Classical.not_not,
      List.forall_mem_cons, ih]
    by_cases hit : loc = address
    · subst loc
      by_cases same : v = mem address <;> simp [put, same]
    · simp [put, hit, Ne.symm hit]

private theorem through_append (address : Nat) (first rest : List (Write Nat Word))
    (mem : Nat → Word) :
    through address rest (applyWrites first mem) =
      through address (first ++ rest) mem - first.length := by
  induction first generalizing mem with
  | nil => simp [applyWrites]
  | cons w tail ih =>
    obtain ⟨loc, v⟩ := w
    rw [applyWrites, ih, List.cons_append, List.length_cons]
    conv => rhs; lhs; rw [through]
    split <;> omega

/-- A threshold fixed by the publication, independent of the issue
schedule. Count flushes from the beginning, including any before sample zero. -/
def cutoff (address : Nat) : Nat :=
  through address (s.payload ++ [(s.marker, 0)]) s.initial

theorem cutoff_le (address : Nat) (away : address ≠ s.marker) :
    s.cutoff address ≤ s.payload.length := by
  have last := through_append address s.payload [(s.marker, 0)] s.initial
  have unchanged : through address [(s.marker, 0)] (applyWrites s.payload s.initial) = 0 := by
    simp [through, Ne.symm away]
  exact Nat.sub_eq_zero_iff_le.mp (last.symm.trans unchanged)

private theorem outstanding_le (i : Nat) : s.outstanding i ≤ s.payload.length + 1 := by
  obtain ⟨⟨_, split, _⟩, _⟩ := s.valid i
  have len := congrArg List.length split
  simp only [List.length_append, List.length_cons, List.length_nil] at len
  unfold outstanding unissued
  omega

def flushed (i : Nat) : Nat := s.payload.length + 1 - s.outstanding i

theorem settled_cutoff (i address : Nat) :
    s.settled i address = true ↔ s.cutoff address ≤ s.flushed i := by
  obtain ⟨⟨emitted, split, stored⟩, _⟩ := s.valid i
  rw [List.append_assoc] at split
  have count : s.flushed i = emitted.length := by
    have length := congrArg List.length split
    simp only [List.length_append, List.length_cons, List.length_nil] at length
    unfold flushed outstanding unissued
    omega
  simp only [settled, List.all_eq_true, decide_eq_true_eq, ← through_zero,
    cutoff, count, stored, split, queue, through_append, Nat.sub_eq_zero_iff_le]

/-- The final payload is guaranteed at either exit exactly when
enough writes have flushed by the last permitted sample. -/
theorem exit_cutoff_iff {n : BitVec 31} {steps : Nat} {a b c : Word} {t : State}
    (done : run (block (.counted n)) s.flag steps ⟨0, 0, a, b, c⟩ = some t)
    (exitPC : t.pc = 10) (address : Nat) (away : address ≠ s.marker) :
    (∀ value, s.Possible (t.reads - 1) address value →
      value = applyWrites s.payload s.initial address) ↔
    s.cutoff address ≤ s.flushed n.toNat :=
  (s.exit_read_iff done exitPC address away).trans (s.settled_cutoff _ _)

/-- While stores remain to issue, each issue window reduces that count.
After the last issue, each drain window makes a pending write visible.
Windows count intervals between samples, with no wall-clock bound. -/
def Service (issueGap drainGap : Nat) : Prop :=
  FairProgress.BoundedTurns s.unissued (fun i => s.unissued (i + 1) < s.unissued i) issueGap ∧
  ∀ start, s.unissued start = 0 → s.outstanding start ≠ 0 →
    ∃ i, start ≤ i ∧ i < start + drainGap ∧ s.outstanding (i + 1) < s.outstanding i

def deadline (issueGap drainGap : Nat) : Nat :=
  s.unissued 0 * issueGap + s.outstanding 0 * drainGap

/-- Every additional drain window accounts for one more flush until
the queue empties. Some writes may already flush during issue. -/
private theorem served {issueGap drainGap : Nat} (service : s.Service issueGap drainGap)
    (k i : Nat) (late : s.unissued 0 * issueGap + k * drainGap ≤ i) :
    s.outstanding i ≤ s.outstanding 0 - k := by
  obtain ⟨start, early, issued⟩ := FairProgress.bounded_zero s.unissued _ issueGap
    (fun j => (s.mono j).1) (fun _ h => h) service.1
  have mono {a b : Nat} (le : a ≤ b) : s.outstanding b ≤ s.outstanding a :=
    FairProgress.rank_le s.outstanding (fun j => (s.mono j).2) le
  induction k generalizing i with
  | zero => exact mono (Nat.zero_le _)
  | succ k ih =>
    rw [Nat.succ_mul] at late
    let j := s.unissued 0 * issueGap + k * drainGap
    have bound := ih j (Nat.le_refl _)
    have empty : s.unissued j = 0 :=
      Nat.eq_zero_of_le_zero (Nat.le_trans (FairProgress.rank_le s.unissued
        (fun t => (s.mono t).1) (show start ≤ j by unfold j; omega)) (Nat.le_of_eq issued))
    have fits : j + drainGap ≤ i := by unfold j; omega
    by_cases done : s.outstanding j = 0
    · have := mono (show j ≤ i by omega)
      omega
    obtain ⟨t, lo, hi, drop⟩ := service.2 j empty done
    have later := mono (show t + 1 ≤ i by omega)
    have before := mono lo
    omega

/-- Allow the entire initial backlog to drain after the last issue.
Earlier flushes can shorten this conservative deadline. -/
theorem visible {issueGap drainGap : Nat} (service : s.Service issueGap drainGap) :
    ∀ i, s.deadline issueGap drainGap ≤ i → s.flag i = 0 := by
  intro i late
  apply (s.clear_iff i).mpr
  simpa using s.served service (s.outstanding 0) i late

/-- A sufficient initial count for a particular address. An already
stable address needs no service. Otherwise budget for all issues and
only the flushes still needed through the last change. -/
def readDeadline (address issueGap drainGap : Nat) : Nat :=
  if s.cutoff address ≤ s.flushed 0 then 0 else
    s.unissued 0 * issueGap + (s.cutoff address - s.flushed 0) * drainGap

/-- The final marker costs at least one extra drain window in the
full budget when the initial sample is busy. -/
theorem readDeadline_lt (address : Nat) (away : address ≠ s.marker)
    (busy : s.flag 0 ≠ 0) (issueGap drainGap : Nat) (positive : 0 < drainGap) :
    s.readDeadline address issueGap drainGap < s.deadline issueGap drainGap := by
  have pending : s.outstanding 0 ≠ 0 := fun h => busy ((s.clear_iff 0).mpr h)
  have last := s.cutoff_le address away
  have less : s.cutoff address - s.flushed 0 < s.outstanding 0 := by
    unfold flushed
    omega
  have strict := Nat.mul_lt_mul_of_pos_right less positive
  unfold readDeadline deadline
  split <;> omega

theorem read_by_deadline {issueGap drainGap : Nat} (service : s.Service issueGap drainGap)
    {n : BitVec 31} {steps : Nat} {a b c : Word} {t : State}
    (done : run (block (.counted n)) s.flag steps ⟨0, 0, a, b, c⟩ = some t)
    (exitPC : t.pc = 10) (address : Nat) (away : address ≠ s.marker)
    (enough : s.readDeadline address issueGap drainGap ≤ n.toNat) :
    ∀ value, s.Possible (t.reads - 1) address value →
      value = applyWrites s.payload s.initial address := by
  apply (s.exit_cutoff_iff done exitPC address away).mpr
  unfold readDeadline at enough
  split at enough
  · have := FairProgress.rank_le s.outstanding (fun j => (s.mono j).2) (Nat.zero_le n.toNat)
    unfold flushed at *
    omega
  · have served := s.served service _ _ enough
    have fits := s.cutoff_le address away
    have backlog := s.outstanding_le 0
    unfold flushed at *
    omega

/-- A fetched counted poll covering both windows reaches a clear exit.
Any subsequent payload read in this publication sees the final value,
including when the writer issued multiple stores to that address. -/
theorem published_run {memory pc issueGap drainGap} {n : BitVec 31}
    (image : Image memory pc (block (.counted n)))
    (service : s.Service issueGap drainGap)
    (enough : s.deadline issueGap drainGap ≤ n.toNat) (a b c : Word) :
    ∃ i t, i ≤ s.deadline issueGap drainGap ∧
      run (fetch memory pc (block (.counted n)).length) s.flag (3 + 9 * i)
        ⟨0, 0, a, b, c⟩ = some t ∧ t.pc = 10 ∧ t.reads = i + 1 ∧ t.r2 = 0 ∧
      ∀ u trace, Execution (TSOPublication.Step s.writer) (s.sample i) trace u →
        ∀ address, address ≠ s.marker →
          read u.machine s.reader address = applyWrites s.payload s.initial address := by
  let budget : Budget := ⟨s.deadline issueGap drainGap, 1⟩
  have progress : Progress budget s.flag := (progress_iff _ _).mpr (by
    simpa [budget] using s.visible service)
  obtain ⟨i, early, clear, _, t, done, exitPC, reads⟩ :=
    deadline_run image progress (by simpa [budget] using enough) a b c
  refine ⟨i, t, by simpa [budget] using early, done, exitPC, reads, ?_,
    fun _ _ later => s.read_after clear later⟩
  rw [fetch_block _ _ _ image] at done
  apply (s.exit_iff done exitPC).mpr
  simpa [reads] using (s.clear_iff i).mp clear

-- Issue everything before the first flush, then drain in FIFO order.
private abbrev Snapshot := TSOPublication.State Nat Word

private def advance (writer : Nat) (x : Snapshot) : Snapshot :=
  match x.remaining with
  | w :: ws => ⟨enqueue x.machine writer w, ws⟩
  | [] =>
    match x.machine.buffers writer with
    | [] => x
    | w :: ws => ⟨⟨put x.machine.memory w.1 w.2, put x.machine.buffers writer ws⟩, x.remaining⟩

private def serial : Nat → Snapshot
  | 0 => s.sample 0
  | i + 1 => advance s.writer (serial i)

private theorem serial_run {i j : Nat} (le : i ≤ j) :
    ∃ trace, Execution (TSOPublication.Step s.writer) (s.serial i) trace (s.serial j) := by
  induction le with
  | refl => exact ⟨[], .nil _⟩
  | @step j _ ih =>
    obtain ⟨_, run⟩ := ih
    rw [serial, advance]
    split
    · next w ws h => exact ⟨_, run.append (.cons (.issue _ w ws h) (.nil _))⟩
    · split
      · exact ⟨_, run⟩
      · next w ws h => exact ⟨_, run.append (.cons (.flush _ w ws h) (.nil _))⟩

private theorem serial_counts (i : Nat) :
    (s.serial i).remaining.length = s.unissued 0 - i ∧
    (s.serial i).remaining.length + ((s.serial i).machine.buffers s.writer).length =
      s.outstanding 0 - (i - s.unissued 0) := by
  have bound : s.unissued 0 ≤ s.outstanding 0 := Nat.le_add_right _ _
  induction i with
  | zero => simp [serial, outstanding, unissued]
  | succ i ih =>
    rw [serial, advance]
    cases todo : (s.serial i).remaining with
    | cons w ws =>
      simp only [todo, List.length_cons, enqueue, put_same, List.length_append,
        List.length_nil] at *
      omega
    | nil =>
      cases head : (s.serial i).machine.buffers s.writer <;>
        simp only [todo, head, put_same, List.length_nil, List.length_cons] at * <;> omega

-- Retain one productive step per full service window.
private def turns (u a b i : Nat) :=
  if i < u * a then i / a else u + (i - u * a) / b

private theorem turns_iff {a b : Nat} (ha : 0 < a) (hb : 0 < b) (u i k : Nat) :
    k ≤ turns u a b i ↔ min k u * a + (k - u) * b ≤ i := by
  unfold turns
  split
  · next early =>
    rw [Nat.le_div_iff_mul_le ha]
    by_cases small : k ≤ u
    · simp [Nat.min_eq_left small, Nat.sub_eq_zero_of_le small]
    · rw [Nat.min_eq_right (by omega : u ≤ k)]
      have := Nat.mul_le_mul_right a (by omega : u ≤ k)
      omega
  · next late =>
    rw [← Nat.sub_le_iff_le_add', Nat.le_div_iff_mul_le hb]
    by_cases small : k ≤ u
    · have := Nat.mul_le_mul_right a small
      simp [Nat.min_eq_left small, Nat.sub_eq_zero_of_le small, show k * a ≤ i by omega]
    · rw [Nat.min_eq_right (by omega : u ≤ k)]
      omega

/-- A schedule from the same initial state that waits the full positive
gap before each issue, then the full drain gap before each flush. -/
def delayed {a b : Nat} (ha : 0 < a) (hb : 0 < b) : Stream where
  writer := s.writer
  reader := s.reader
  marker := s.marker
  initial := s.initial
  payload := s.payload
  separate := s.separate
  busy := s.busy
  unique := s.unique
  sample := fun i => s.serial (turns (s.unissued 0) a b i)
  start := by
    have zero : turns (s.unissued 0) a b 0 = 0 := by
      unfold turns
      split
      · simp
      · next h =>
        have : s.unissued 0 = 0 := by
          apply Classical.byContradiction
          intro nz
          exact h (Nat.mul_pos (by omega) ha)
        simp [this]
    rw [zero, serial]
    exact s.start
  between := fun i => s.serial_run (by
    rw [turns_iff ha hb]
    exact Nat.le.step ((turns_iff ha hb _ i _).mp (Nat.le_refl _)))


private theorem window (rank : Nat → Nat) (i gap : Nat)
    (drop : rank (i + gap) < rank i) :
    ∃ j, i ≤ j ∧ j < i + gap ∧ rank (j + 1) < rank j := by
  induction gap with
  | zero => simp at drop
  | succ gap ih =>
    by_cases early : rank (i + gap) < rank i
    · obtain ⟨j, lo, hi, step⟩ := ih early
      exact ⟨j, lo, by omega, step⟩
    · exact ⟨i + gap, by omega, by omega, Nat.lt_of_lt_of_le drop (Nat.le_of_not_lt early)⟩

variable {a b : Nat} (ha : 0 < a) (hb : 0 < b)

private theorem delayed_counts (i : Nat) :
    (s.delayed ha hb).unissued i = s.unissued 0 - turns (s.unissued 0) a b i ∧
    (s.delayed ha hb).outstanding i =
      s.outstanding 0 - (turns (s.unissued 0) a b i - s.unissued 0) :=
  s.serial_counts _

theorem delayed_service : (s.delayed ha hb).Service a b := by
  constructor
  · intro i pending
    apply window
    rw [(s.delayed_counts ha hb i).1] at pending ⊢
    rw [(s.delayed_counts ha hb (i + a)).1]
    let k := turns (s.unissued 0) a b i
    have small : k + 1 ≤ s.unissued 0 := by unfold k; omega
    have bound := (turns_iff ha hb (s.unissued 0) i k).mp (Nat.le_refl _)
    have step : k + 1 ≤ turns (s.unissued 0) a b (i + a) := by
      rw [turns_iff ha hb, Nat.min_eq_left small,
        Nat.sub_eq_zero_of_le small, Nat.succ_mul, Nat.zero_mul, Nat.add_zero]
      rw [Nat.min_eq_left (by omega : k ≤ s.unissued 0)] at bound
      omega
    unfold k at step
    omega
  · intro i empty pending
    apply window
    rw [(s.delayed_counts ha hb i).1] at empty
    rw [(s.delayed_counts ha hb i).2] at pending ⊢
    rw [(s.delayed_counts ha hb (i + b)).2]
    let k := turns (s.unissued 0) a b i
    have large : s.unissued 0 ≤ k := by unfold k; omega
    have bound := (turns_iff ha hb (s.unissued 0) i k).mp (Nat.le_refl _)
    have step : k + 1 ≤ turns (s.unissued 0) a b (i + b) := by
      rw [turns_iff ha hb, Nat.min_eq_right (by omega : s.unissued 0 ≤ k + 1),
        Nat.succ_sub large, Nat.succ_mul]
      rw [Nat.min_eq_right large] at bound
      omega
    unfold k at step
    omega

/-- Both the clear deadline and every payload deadline are attained by
the same schedule, including with an initial backlog of queued stores. -/
theorem delayed_clear (i : Nat) :
    (s.delayed ha hb).flag i = 0 ↔ s.deadline a b ≤ i := by
  rw [clear_iff, (s.delayed_counts ha hb i).2]
  have bound : s.unissued 0 ≤ s.outstanding 0 := Nat.le_add_right _ _
  have h := turns_iff ha hb (s.unissued 0) i (s.unissued 0 + s.outstanding 0)
  rw [Nat.min_eq_right (by omega), Nat.add_sub_cancel_left] at h
  unfold deadline
  by_cases empty : s.outstanding 0 = 0
  · simp [empty, show s.unissued 0 = 0 by omega]
  · omega

theorem delayed_read (i address : Nat) (away : address ≠ s.marker) :
    (s.delayed ha hb).settled i address = true ↔ s.readDeadline address a b ≤ i := by
  rw [settled_cutoff, flushed, (s.delayed_counts ha hb i).2]
  change s.cutoff address ≤ s.payload.length + 1 - _ ↔ _
  have bound := s.outstanding_le 0
  have last := s.cutoff_le address away
  let k := s.cutoff address - s.flushed 0
  have h := turns_iff ha hb (s.unissued 0) i (s.unissued 0 + k)
  rw [Nat.min_eq_right (by omega), Nat.add_sub_cancel_left] at h
  unfold k flushed at h
  unfold readDeadline flushed
  split <;> omega

/-- Any smaller representable count permits a timeout and a subsequent
load that disagrees with the final value, even under bounded service. -/
theorem short_read (n : BitVec 31) (address : Nat) (away : address ≠ s.marker)
    (short : n.toNat < s.readDeadline address a b) (x y z : Word) :
    ∃ t, run (block (.counted n)) (s.delayed ha hb).flag (1 + 9 * (n.toNat + 1))
      ⟨0, 0, x, y, z⟩ = some t ∧ t.pc = 10 ∧ t.reads = n.toNat + 1 ∧
      ∃ value, (s.delayed ha hb).Possible (t.reads - 1) address value ∧
        value ≠ applyWrites s.payload s.initial address := by
  have unstable := mt (s.delayed_read ha hb n.toNat address away).mp (Nat.not_le.mpr short)
  have busy : ∀ i, i ≤ n.toNat → (s.delayed ha hb).flag i ≠ 0 := by
    intro i within clear
    have last := (s.delayed_clear ha hb n.toNat).mpr
      (Nat.le_trans ((s.delayed_clear ha hb i).mp clear) within)
    exact unstable ((s.delayed ha hb).clear_settled last address)
  obtain ⟨t, done, exitPC, reads⟩ := (timeout_iff n _ x y z).mpr busy
  refine ⟨t, done, exitPC, reads, ?_⟩
  apply Classical.byContradiction
  intro all
  apply unstable
  apply ((s.delayed ha hb).exit_read_iff done exitPC address away).mp
  intro value possible
  exact Classical.byContradiction fun ne => all ⟨value, possible, ne⟩

end Stream

-- Both writes have issued. The writer can already read zero from
-- its buffer while the reader still sees the old flag and value.
private def stalled : Stream where
  writer := 0
  reader := 1
  marker := 0
  initial := fun _ => 1
  payload := [(8, 42)]
  separate := by decide
  busy := by decide
  unique := by simp
  sample := fun _ =>
    ⟨⟨fun _ => 1, fun cpu => if cpu = 0 then [(8, 42), (0, 0)] else []⟩, []⟩
  start := ⟨⟨[], rfl, rfl⟩, fun _ other => if_neg other⟩
  between := fun _ => ⟨[], .nil _⟩

example (n : BitVec 31) :
    stalled.unissued 0 = 0 ∧ read (stalled.sample 0).machine 0 0 = 0 ∧
    (∀ i, read (stalled.sample i).machine 1 8 = 1) ∧
    ∃ t, run (block (.counted n)) stalled.flag (1 + 9 * (n.toNat + 1))
      ⟨0, 0, 0, 0, 0⟩ = some t ∧ t.pc = 10 ∧ t.reads = n.toNat + 1 := by
  refine ⟨rfl, rfl, fun _ => rfl, (timeout_iff ..).mpr ?_⟩
  intro i _
  change (1 : BitVec 32) ≠ 0
  decide

-- The first write changes the value and the second restores it.
-- An unrelated location stays stable throughout the same timeout.
private def restoring : Stream where
  writer := 0
  reader := 1
  marker := 0
  initial := fun _ => 1
  payload := [(8, 42), (8, 1)]
  separate := by decide
  busy := by decide
  unique := by simp
  sample := fun _ =>
    ⟨⟨fun _ => 1, fun cpu => if cpu = 0 then [(8, 42)] else []⟩, [(8, 1), (0, 0)]⟩
  start := ⟨⟨[], rfl, rfl⟩, fun _ other => if_neg other⟩
  between := fun _ => ⟨[], .nil _⟩

example : restoring.flag 0 ≠ 0 ∧ restoring.settled 0 16 = true ∧
    restoring.settled 0 8 = false ∧ restoring.Possible 0 8 42 ∧
    applyWrites restoring.payload restoring.initial 8 = 1 := by
  rw [Stream.possible_iff]
  decide

-- The restore needs two flushes. The unrelated address needs none.
example : restoring.cutoff 8 = 2 ∧ restoring.readDeadline 8 1 1 = 4 ∧
    restoring.deadline 1 1 = 5 ∧ restoring.readDeadline 16 1 1 = 0 := by decide

-- A repeated store after the last change does not extend the wait.
example : Stream.through 8 [(8, 42), (16, 5), (8, 42)] (fun _ => 1) = 1 := by decide

end Publication

/-- A permanently busy cell attains the counted instruction bound. -/
theorem busy_run (n : BitVec 31) (flag : Samples) (busy : ∀ i, flag i ≠ 0) (a b c : Word) :
    ∃ t, run (block (.counted n)) flag (1 + 9 * (n.toNat + 1)) ⟨0, 0, a, b, c⟩ = some t ∧
      t.pc = 10 ∧ t.reads = n.toNat + 1 := by
  exact (timeout_iff n flag a b c).mpr fun i _ => busy i

/- With eight permitted reads, service every four observations for
two units of work may first become visible on the ninth read. -/
example : ∃ flag, Progress ⟨2, 4⟩ flag ∧
    ∃ t, run (block (.counted 7)) flag 73 ⟨0, 0, 0, 0, 0⟩ = some t ∧
      t.pc = 10 ∧ t.reads = 8 :=
  (timeout_possible_iff ⟨2, 4⟩ 7 0 0 0).mpr (by decide)

example (flag : Samples) (progress : Progress ⟨1, 7⟩ flag) :
    ¬ ∃ t, run (block (.counted 7)) flag 73 ⟨0, 0, 0, 0, 0⟩ = some t ∧
      t.pc = 10 ∧ t.reads = 8 := by
  intro full
  have late := (timeout_possible_iff ⟨1, 7⟩ 7 0 0 0).mp ⟨flag, progress, full⟩
  exact (by decide : ¬ (7 : BitVec 31).toNat < 1 * 7) late

end Replacement.EBPFOS.SafePoll
