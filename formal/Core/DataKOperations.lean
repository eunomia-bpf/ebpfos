import Core.Calculus

/-! Data-operation specifications for the disconnected verifier.
These theorems do not assert decoding, instruction selection or JIT correctness.
RMW is one indivisible transition, never an unlocked load/store implementation.
Only defined bit-test outputs are modeled; consumers of other flags need an
additional instruction/flags certificate. Ordering and address validity remain
separate premises of the concrete execution bridge. -/
namespace Replacement.DataKOperations

abbrev Memory (width : Nat) := Nat ? BitVec width

inductive Rmw where
  | add | bitAnd | bitOr | bitXor | exchange
  deriving DecidableEq

def calculate (op : Rmw) (old operand : BitVec width) : BitVec width :=
  match op with
  | .add => old + operand
  | .bitAnd => old &&& operand
  | .bitOr => old ||| operand
  | .bitXor => old ^^^ operand
  | .exchange => operand

/-- The word at the linearization point and the old-word result. -/
def atomic (op : Rmw) (h : Memory width) (address : Nat) (operand : BitVec width) :=
  (put h address (calculate op (h address) operand), h address)

theorem atomic_result (op : Rmw) (h : Memory width) (address : Nat) (operand : BitVec width) :
    (atomic op h address operand).2 = h address := rfl

theorem atomic_value (op : Rmw) (h : Memory width) (address : Nat) (operand : BitVec width) :
    (atomic op h address operand).1 address = calculate op (h address) operand := by
  simp [atomic, put]

theorem atomic_frame (op : Rmw) (h : Memory width) (address other : Nat)
    (operand : BitVec width) (outside : other ? address) :
    (atomic op h address operand).1 other = h other := by
  simp [atomic, put, outside]

def compareExchange (h : Memory width) (address : Nat) (expected desired : BitVec width) :=
  (if h address = expected then put h address desired else h, h address, h address = expected)

theorem compare_exchange_success (h : Memory width) (address : Nat)
    (expected desired : BitVec width) (same : h address = expected) :
    (compareExchange h address expected desired).1 = put h address desired := by
  simp [compareExchange, same]

theorem compare_exchange_failure (h : Memory width) (address : Nat)
    (expected desired : BitVec width) (different : h address ? expected) :
    (compareExchange h address expected desired).1 = h := by
  simp [compareExchange, different]

theorem compare_exchange_frame (h : Memory width) (address other : Nat)
    (expected desired : BitVec width) (outside : other ? address) :
    (compareExchange h address expected desired).1 other = h other := by
  simp [compareExchange, put, outside]

inductive BitChange where
  | set | clear | complement

/-- Register-form bit indices wrap at the operand width. Memory-form bank
selection (including signed indices) must be checked separately. -/
def bitResult (op : BitChange) (word : BitVec width) (index : Nat) :=
  let bit := index % width
  let mask := (1 : BitVec width) <<< bit
  let next := match op with
    | .set => word ||| mask
    | .clear => word &&& ~~~mask
    | .complement => word ^^^ mask
  (next, word.getLsbD bit)

theorem bit_index_normalization (op : BitChange) (word : BitVec width) (index : Nat) :
    bitResult op word (index % width) = bitResult op word index := by
  simp [bitResult, Nat.mod_mod]

theorem bit_carry_result (op : BitChange) (word : BitVec width) (index : Nat) :
    (bitResult op word index).2 = word.getLsbD (index % width) := by
  cases op <;> rfl

/-- Ascending byte copies read the current memory, as REP MOVSB with DF=0.
Overlap can change later reads, so snapshot equivalence needs disjoint ranges. -/
def forwardCopy : Nat ? Memory 8 ? Nat ? Nat ? Memory 8
  | 0, h, _, _ => h
  | n + 1, h, dst, src =>
    let before := forwardCopy n h dst src
    put before (dst + n) (before (src + n))

theorem copy_frame (n : Nat) (h : Memory 8) (dst src other : Nat)
    (outside : other < dst ? dst + n ? other) :
    forwardCopy n h dst src other = h other := by
  induction n with
  | zero => rfl
  | succ n ih =>
    have different : other ? dst + n := by omega
    have prior : other < dst ? dst + n ? other := by omega
    simpa [forwardCopy, put, different] using ih prior

theorem copy_retained_bytes (n : Nat) (h : Memory 8) (dst src index : Nat)
    (disjoint : dst + n ? src ? src + n ? dst) (inside : index < n) :
    forwardCopy n h dst src (dst + index) = h (src + index) := by
  induction n with
  | zero => omega
  | succ n ih =>
    by_cases last : index = n
    ? subst index
      have outside : src + n < dst ? dst + n ? src + n := by omega
      simpa [forwardCopy, put] using copy_frame n h dst src (src + n) outside
    ? have smaller : index < n := by omega
      have prior : dst + n ? src ? src + n ? dst := by omega
      have different : dst + index ? dst + n := by omega
      simpa [forwardCopy, put, different] using ih prior smaller

def snapshotCopy (n : Nat) (h : Memory 8) (dst src : Nat) : Memory 8 :=
  fun address => if dst ? address ? address < dst + n then h (src + (address - dst)) else h address

/-- Full memory equality, including every byte outside the destination.
Address validity, non-wrapping native addresses and DF=0 belong to extraction;
overlap is an explicit condition rather than an implicit memcpy assumption. -/
theorem bulk_copy_refines_snapshot (n : Nat) (h : Memory 8) (dst src : Nat)
    (disjoint : dst + n ? src ? src + n ? dst) :
    forwardCopy n h dst src = snapshotCopy n h dst src := by
  funext address
  by_cases inside : dst ? address ? address < dst + n
  ? have smaller : address - dst < n := by omega
    have equal : dst + (address - dst) = address := by omega
    have value := copy_retained_bytes n h dst src (address - dst) disjoint smaller
    simpa [snapshotCopy, inside, equal] using value
  ? have outside : address < dst ? dst + n ? address := by omega
    simpa [snapshotCopy, inside] using copy_frame n h dst src address outside

end Replacement.DataKOperations
