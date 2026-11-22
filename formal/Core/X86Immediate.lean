import Core.Bytes

namespace Replacement.X86Immediate

abbrev Register := Fin 16
abbrev Word := BitVec 64

/-- Arithmetic flags are explicit. The auxiliary flag of XOR is undefined;
the fragment admits either bit and never assumes it is preserved or zero. -/
structure Flags where
  carry : Bool
  parity : Bool
  auxiliary : Bool
  zero : Bool
  sign : Bool
  overflow : Bool
  other : Word
  deriving DecidableEq

structure Machine where
  pc : Word
  registers : Register → Word
  flags : Flags
  memory : Bytes.Memory

inductive Instruction where
  | mov32 (destination : Register) (immediate : BitVec 32)
  | movSign32 (destination : Register) (immediate : BitVec 32)
  | xorSelf32 (destination : Register)
  deriving DecidableEq

def low (register : Register) : Nat := register.val % 8
def high (register : Register) : Bool := decide (8 ≤ register.val)

def immediate (word : BitVec 32) : List Bytes.Byte :=
  [Bytes.byte word 0, Bytes.byte word 1, Bytes.byte word 2, Bytes.byte word 3]

/-- Standard x86-64 encodings, including the high-register REX bits.
This encoder is a proof object; it is not connected to the product JIT. -/
def encode : Instruction → List Bytes.Byte
  | .mov32 destination value =>
      (if high destination then [0x41] else []) ++
        [BitVec.ofNat 8 (0xb8 + low destination)] ++ immediate value
  | .movSign32 destination value =>
      [if high destination then 0x49 else 0x48, 0xc7,
        BitVec.ofNat 8 (0xc0 + low destination)] ++ immediate value
  | .xorSelf32 destination =>
      (if high destination then [0x45] else []) ++
        [0x31, BitVec.ofNat 8 (0xc0 + 9 * low destination)]

def register (extension lowBits : Nat) (small : lowBits < 8) (extended : extension ≤ 1) : Register :=
  ⟨lowBits + 8 * extension, by omega⟩

def decodeMov (bytes : Nat → Bytes.Byte) (start extension : Nat) (extended : extension ≤ 1) :
    Option (Instruction × Nat) :=
  if opcode : 0xb8 ≤ (bytes start).toNat ∧ (bytes start).toNat < 0xc0 then
    some (.mov32 (register extension ((bytes start).toNat - 0xb8) (by omega) extended)
      (Bytes.read bytes (start + 1)), start + 5)
  else none

def decodeSign (bytes : Nat → Bytes.Byte) (extension : Nat) (extended : extension ≤ 1) :
    Option (Instruction × Nat) :=
  if opcode : (bytes 1).toNat = 0xc7 ∧ 0xc0 ≤ (bytes 2).toNat ∧ (bytes 2).toNat < 0xc8 then
    some (.movSign32 (register extension ((bytes 2).toNat - 0xc0) (by omega) extended)
      (Bytes.read bytes 3), 7)
  else none

def deassistantor (bytes : Nat → Bytes.Byte) (start extension : Nat) (extended : extension ≤ 1) :
    Option (Instruction × Nat) :=
  if opcode : (bytes start).toNat = 0x31 ∧ 0xc0 ≤ (bytes (start + 1)).toNat ∧
      (bytes (start + 1)).toNat < 256 ∧ ((bytes (start + 1)).toNat - 0xc0) % 9 = 0 then
    some (.xorSelf32 (register extension (((bytes (start + 1)).toNat - 0xc0) / 9) (by omega) extended), start + 2)
  else none

/-- The decoder reads only bytes belonging to the selected instruction form;
it does not prefetch a fixed seven-byte window across a page boundary. -/
def decode (bytes : Nat → Bytes.Byte) : Option (Instruction × Nat) :=
  if (bytes 0).toNat = 0x41 then decodeMov bytes 1 1 (by decide)
  else if (bytes 0).toNat = 0x45 then deassistantor bytes 1 1 (by decide)
  else if (bytes 0).toNat = 0x48 then decodeSign bytes 0 (by decide)
  else if (bytes 0).toNat = 0x49 then decodeSign bytes 1 (by decide)
  else if (bytes 0).toNat = 0x31 then deassistantor bytes 0 0 (by decide)
  else decodeMov bytes 0 0 (by decide)

def xorFlags (flags : Flags) (auxiliary : Bool) : Flags :=
  {flags with
    carry := false
    parity := true
    auxiliary := auxiliary
    zero := true
    sign := false
    overflow := false}

def destination : Instruction → Register
  | .mov32 target _ | .movSign32 target _ | .xorSelf32 target => target

def value : Instruction → Word
  | .mov32 _ word => word.zeroExtend 64
  | .movSign32 _ word => word.signExtend 64
  | .xorSelf32 _ => 0

/-- Direct register instruction semantics. Memory and every other register
are retained; PC addition is genuinely 64-bit, including wraparound. -/
def execute (instruction : Instruction) (length : Nat) (auxiliary : Bool) (s : Machine) : Machine :=
  {s with
    pc := s.pc + BitVec.ofNat 64 length
    registers := put s.registers (destination instruction) (value instruction)
    flags := match instruction with
      | .xorSelf32 _ => xorFlags s.flags auxiliary
      | _ => s.flags}

def code (s : Machine) (offset : Nat) : Bytes.Byte :=
  s.memory (s.pc + BitVec.ofNat 64 offset).toNat

/-- Finite artifact layout and its ordinary no-wrap extent derive fetched
bytes at the actual native PC, using the existing byte-addressed machine. -/
theorem artifact_fetched (s : Machine) (base : Nat) (artifact fragment : List Bytes.Byte)
    (image : Bytes.Image s.memory base artifact) (fits : base + artifact.length < 2^64)
    (window : Bytes.Window base artifact s.pc.toNat fragment) :
    ∀ index, index < fragment.length → code s index = fragment[index]! := by
  have initial := Bytes.image_window image window
  have extent := Bytes.window_end window
  intro index small
  have inside : s.pc.toNat + index < 2^64 := by omega
  have indexBound : index < 2^64 := by omega
  unfold code
  rw [BitVec.toNat_add, BitVec.toNat_ofNat, Nat.mod_eq_of_lt indexBound, Nat.mod_eq_of_lt inside]
  exact initial index small

/-- Splitting one finite layout also determines the next modular native PC.
Empty fragments use the same endpoint arithmetic and need no special fetch. -/
theorem window_split (base : Nat) (artifact earlier later : List Bytes.Byte) (pc : Word)
    (fits : base + artifact.length < 2^64)
    (window : Bytes.Window base artifact pc.toNat (earlier ++ later)) :
    Bytes.Window base artifact pc.toNat earlier ∧
      Bytes.Window base artifact (pc + BitVec.ofNat 64 earlier.length).toNat later := by
  have extent := Bytes.window_end window
  simp only [List.length_append] at extent
  have inside : pc.toNat + earlier.length < 2^64 := by omega
  have lengthBound : earlier.length < 2^64 := by omega
  refine ⟨Bytes.window_append_left window, ?_⟩
  rw [BitVec.toNat_add, BitVec.toNat_ofNat, Nat.mod_eq_of_lt lengthBound, Nat.mod_eq_of_lt inside]
  exact Bytes.window_append_right window

/-- This is a small fetched-byte ISA semantics, not a hardware implementation
or a production interpreter. The auxiliary choice represents undefined AF. -/
def tick (auxiliary : Bool) (s : Machine) : Option Machine := do
  let (instruction, length) ← decode (code s)
  some (execute instruction length auxiliary s)

def Fetched (s : Machine) (instruction : Instruction) : Prop :=
  ∀ index, index < (encode instruction).length →
    code s index = (encode instruction)[index]!

theorem register_parts (target : Register) :
    low target < 8 ∧ low target + 8 * (if high target then 1 else 0) = target.val := by
  have bounded := target.isLt
  have remainder := Nat.mod_lt target.val (by decide : 0 < 8)
  by_cases upper : 8 ≤ target.val <;> simp [low, high, upper] <;> omega

theorem immediate_read (word : BitVec 32) :
    BitVec.ofNat 32 ((Bytes.byte word 0).toNat + 256 * ((Bytes.byte word 1).toNat +
      256 * ((Bytes.byte word 2).toNat + 256 * (Bytes.byte word 3).toNat))) = word := by
  rw [Bytes.word_bytes]
  simp

theorem encoding_length (instruction : Instruction) :
    2 ≤ (encode instruction).length ∧ (encode instruction).length ≤ 7 := by
  cases instruction with
  | mov32 target word => cases upper : high target <;> simp [encode, upper, immediate]
  | movSign32 target word => simp [encode, immediate]
  | xorSelf32 target => cases upper : high target <;> simp [encode, upper]

theorem decode_encoded (instruction : Instruction) (bytes : Nat → Bytes.Byte)
    (fetched : ∀ index, index < (encode instruction).length →
      bytes index = (encode instruction)[index]!) :
    decode bytes = some (instruction, (encode instruction).length) := by
  cases instruction with
  | mov32 target word =>
    have parts := register_parts target
    have byteBound : 0xb8 + low target < 256 := by omega
    have byteVal : (BitVec.ofNat 8 (0xb8 + low target)).toNat = 0xb8 + low target := by
      simp [BitVec.toNat_ofNat, Nat.mod_eq_of_lt byteBound]
    have subtract : 0xb8 + low target - 0xb8 = low target := by omega
    by_cases upper : 8 ≤ target.val
    · have f0 := fetched 0 (by simp [encode, high, upper, immediate])
      have f1 := fetched 1 (by simp [encode, high, upper, immediate])
      have f2 := fetched 2 (by simp [encode, high, upper, immediate])
      have f3 := fetched 3 (by simp [encode, high, upper, immediate])
      have f4 := fetched 4 (by simp [encode, high, upper, immediate])
      have f5 := fetched 5 (by simp [encode, high, upper, immediate])
      simp only [encode, high, upper, decide_true, ite_true, List.cons_append, List.nil_append,
        immediate, List.getElem!_cons_zero, List.getElem!_cons_succ] at f0 f1 f2 f3 f4 f5
      have same : register 1 (low target) parts.1 (by decide) = target := by
        apply Fin.ext
        simpa [register, high, upper] using parts.2
      simp [decode, decodeMov, f0, f1, f2, f3, f4, f5, byteVal, subtract,
        show 0xb8 ≤ 0xb8 + low target ∧ 0xb8 + low target < 0xc0 by omega,
        Bytes.read, Bytes.readNat, immediate_read, same, encode, high, upper, immediate]
    · have f0 := fetched 0 (by simp [encode, high, upper, immediate])
      have f1 := fetched 1 (by simp [encode, high, upper, immediate])
      have f2 := fetched 2 (by simp [encode, high, upper, immediate])
      have f3 := fetched 3 (by simp [encode, high, upper, immediate])
      have f4 := fetched 4 (by simp [encode, high, upper, immediate])
      simp only [encode, high, upper, decide_false, ite_false, List.nil_append,
        List.cons_append, immediate, List.getElem!_cons_zero, List.getElem!_cons_succ] at f0 f1 f2 f3 f4
      have same : register 0 (low target) parts.1 (by decide) = target := by
        apply Fin.ext
        simpa [register, high, upper] using parts.2
      have notPrefix : 0xb8 + low target ≠ 0x41 ∧ 0xb8 + low target ≠ 0x45 ∧
          0xb8 + low target ≠ 0x48 ∧ 0xb8 + low target ≠ 0x49 ∧ 0xb8 + low target ≠ 0x31 := by omega
      simp [decode, decodeMov, f0, f1, f2, f3, f4, byteVal, subtract, notPrefix,
        show 0xb8 ≤ 0xb8 + low target ∧ 0xb8 + low target < 0xc0 by omega,
        Bytes.read, Bytes.readNat, immediate_read, same, encode, high, upper, immediate]
  | movSign32 target word =>
    have parts := register_parts target
    have byteBound : 0xc0 + low target < 256 := by omega
    have byteVal : (BitVec.ofNat 8 (0xc0 + low target)).toNat = 0xc0 + low target := by
      simp [BitVec.toNat_ofNat, Nat.mod_eq_of_lt byteBound]
    have subtract : 0xc0 + low target - 0xc0 = low target := by omega
    have f0 := fetched 0 (by simp [encode, immediate])
    have f1 := fetched 1 (by simp [encode, immediate])
    have f2 := fetched 2 (by simp [encode, immediate])
    have f3 := fetched 3 (by simp [encode, immediate])
    have f4 := fetched 4 (by simp [encode, immediate])
    have f5 := fetched 5 (by simp [encode, immediate])
    have f6 := fetched 6 (by simp [encode, immediate])
    simp only [encode, List.cons_append, List.nil_append, immediate,
      List.getElem!_cons_zero, List.getElem!_cons_succ] at f0 f1 f2 f3 f4 f5 f6
    by_cases upper : 8 ≤ target.val
    all_goals
      have same : register (if high target then 1 else 0) (low target) parts.1
          (by split <;> decide) = target := by
        apply Fin.ext
        exact parts.2
      simp only [high, upper, decide_true, decide_false, Bool.true_eq, Bool.false_eq_true,
        ite_true, ite_false] at same
      simp [decode, decodeSign, f0, f1, f2, f3, f4, f5, f6, byteVal, subtract, same,
        show 0xc0 ≤ 0xc0 + low target ∧ 0xc0 + low target < 0xc8 by omega,
        Bytes.read, Bytes.readNat, immediate_read, high, upper, encode, immediate]
  | xorSelf32 target =>
    have parts := register_parts target
    have byteBound : 0xc0 + 9 * low target < 256 := by omega
    have byteVal : (BitVec.ofNat 8 (0xc0 + 9 * low target)).toNat = 0xc0 + 9 * low target := by
      simp [BitVec.toNat_ofNat, Nat.mod_eq_of_lt byteBound]
    have quotient : (0xc0 + 9 * low target - 0xc0) / 9 = low target := by omega
    have remainder : (0xc0 + 9 * low target - 0xc0) % 9 = 0 := by omega
    by_cases upper : 8 ≤ target.val
    · have f0 := fetched 0 (by simp [encode, high, upper])
      have f1 := fetched 1 (by simp [encode, high, upper])
      have f2 := fetched 2 (by simp [encode, high, upper])
      simp only [encode, high, upper, decide_true, ite_true, List.cons_append, List.nil_append,
        List.getElem!_cons_zero, List.getElem!_cons_succ] at f0 f1 f2
      have same : register 1 (low target) parts.1 (by decide) = target := by
        apply Fin.ext
        simpa [register, high, upper] using parts.2
      simp [decode, deassistantor, f0, f1, f2, byteVal, byteBound, same, quotient, remainder,
        show 0xc0 ≤ 0xc0 + 9 * low target by omega, encode, high, upper]
    · have f0 := fetched 0 (by simp [encode, high, upper])
      have f1 := fetched 1 (by simp [encode, high, upper])
      simp only [encode, high, upper, decide_false, ite_false, List.cons_append, List.nil_append,
        List.getElem!_cons_zero, List.getElem!_cons_succ] at f0 f1
      have same : register 0 (low target) parts.1 (by decide) = target := by
        apply Fin.ext
        simpa [register, high, upper] using parts.2
      simp [decode, deassistantor, f0, f1, byteVal, byteBound, same, quotient, remainder,
        show 0xc0 ≤ 0xc0 + 9 * low target by omega, encode, high, upper]

theorem fetched_tick (s : Machine) (instruction : Instruction) (auxiliary : Bool)
    (fetched : Fetched s instruction) :
    tick auxiliary s = some (execute instruction (encode instruction).length auxiliary s) := by
  simp [tick, decode_encoded instruction (code s) fetched]

theorem fetched_result {s u : Machine} {instruction : Instruction} {auxiliary : Bool}
    (fetched : Fetched s instruction) (actual : tick auxiliary s = some u) :
    u = execute instruction (encode instruction).length auxiliary s :=
  Option.some.inj (actual.symm.trans (fetched_tick s instruction auxiliary fetched))

/-- The fetched-code premise has a concrete model inhabitant for every
instruction and initial register/flag state; execution is not vacuous. -/
theorem encoded_execution (instruction : Instruction) (registers : Register → Word) (flags : Flags)
    (auxiliary : Bool) :
    let s : Machine := ⟨0, registers, flags, fun address => (encode instruction)[address]!⟩
    tick auxiliary s = some (execute instruction (encode instruction).length auxiliary s) := by
  apply fetched_tick
  intro index inside
  have small : index < 2^64 := by have := (encoding_length instruction).2; omega
  simp [code, BitVec.toNat_ofNat, Nat.mod_eq_of_lt small]

theorem execute_effects (s : Machine) (instruction : Instruction) (length : Nat) (auxiliary : Bool) :
    let next := execute instruction length auxiliary s
    next.pc = s.pc + BitVec.ofNat 64 length ∧ next.memory = s.memory ∧
      next.registers (destination instruction) = value instruction ∧
      ∀ other, other ≠ destination instruction → next.registers other = s.registers other := by
  refine ⟨rfl, rfl, ?_, ?_⟩
  · simp [execute, put]
  · intro other different
    simp [execute, put, different]

theorem execute_flags (s : Machine) (instruction : Instruction) (length : Nat) (auxiliary : Bool) :
    (execute instruction length auxiliary s).flags =
      match instruction with
      | .xorSelf32 _ => ⟨false, true, auxiliary, true, false, false, s.flags.other⟩
      | _ => s.flags := by cases instruction <;> rfl

theorem pc_no_wrap (s : Machine) (instruction : Instruction) (length : Nat) (auxiliary : Bool)
    (bounded : s.pc.toNat + length < 2^64) :
    (execute instruction length auxiliary s).pc.toNat = s.pc.toNat + length := by
  have small : length < 2^64 := by omega
  simp [execute, BitVec.toNat_add, BitVec.toNat_ofNat, Nat.mod_eq_of_lt small, Nat.mod_eq_of_lt bounded]

theorem encoded_pc_forward (s : Machine) (instruction : Instruction) (auxiliary : Bool)
    (bounded : s.pc.toNat + (encode instruction).length < 2^64) :
    s.pc.toNat < (execute instruction (encode instruction).length auxiliary s).pc.toNat := by
  rw [pc_no_wrap s instruction _ auxiliary bounded]
  have positive := (encoding_length instruction).1
  omega

end Replacement.X86Immediate
