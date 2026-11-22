import Core

namespace Replacement.EBPFOS.Scalar

/-- Linux bpf_insn fields. This is a proof model of the ISA, not an executor
added to the kernel. Values emitted by the LLVM tool are the ELF fields. -/
structure Instruction where
  opcode : Nat
  destination : Nat
  source : Nat
  offset : Int
  immediate : Nat
  deriving DecidableEq, Repr

abbrev Program := List Instruction
abbrev Word := BitVec 64

/-- The bpfel eight-byte struct bpf_insn layout. Immediate is the unsigned
32-bit bit pattern used by the existing instruction model; offset is signed.
These are proof definitions, not a parser installed in the toolchain. -/
def instructionBytes (raw : Instruction) : List Bytes.Byte :=
  [BitVec.ofNat 8 raw.opcode, BitVec.ofNat 8 (raw.destination + 16 * raw.source),
    Bytes.byte (BitVec.ofInt 16 raw.offset) 0, Bytes.byte (BitVec.ofInt 16 raw.offset) 1,
    Bytes.byte (BitVec.ofNat 32 raw.immediate) 0, Bytes.byte (BitVec.ofNat 32 raw.immediate) 1,
    Bytes.byte (BitVec.ofNat 32 raw.immediate) 2, Bytes.byte (BitVec.ofNat 32 raw.immediate) 3]

def instructionAt (memory : Bytes.Memory) (pc : Nat) : Instruction :=
  ⟨(memory pc).toNat, (memory (pc + 1)).toNat % 16, (memory (pc + 1)).toNat / 16,
    (BitVec.ofNat 16 ((memory (pc + 2)).toNat + 256 * (memory (pc + 3)).toNat)).toInt,
    (Bytes.read memory (pc + 4)).toNat⟩

def Encodable (raw : Instruction) : Prop :=
  raw.opcode < 256 ∧ raw.destination < 16 ∧ raw.source < 16 ∧
    -32768 ≤ raw.offset ∧ raw.offset < 32768 ∧ raw.immediate < 2^32

def Fetched (memory : Bytes.Memory) (pc : Nat) (raw : Instruction) : Prop :=
  ∀ index, index < 8 → memory (pc + index) = (instructionBytes raw)[index]!

theorem instruction_bytes_length (raw : Instruction) : (instructionBytes raw).length = 8 := rfl

theorem half_bytes (value : BitVec 16) :
    (Bytes.byte value 0).toNat + 256 * (Bytes.byte value 1).toNat = value.toNat := by
  have bound := value.isLt
  simp [Bytes.byte, BitVec.toNat_ofNat]
  omega

theorem fetched_instruction (memory : Bytes.Memory) (pc : Nat) (raw : Instruction)
    (valid : Encodable raw) (fetched : Fetched memory pc raw) : instructionAt memory pc = raw := by
  have h0 := fetched 0 (by decide)
  have h1 := fetched 1 (by decide)
  have h2 := fetched 2 (by decide)
  have h3 := fetched 3 (by decide)
  have h4 := fetched 4 (by decide)
  have h5 := fetched 5 (by decide)
  have h6 := fetched 6 (by decide)
  have h7 := fetched 7 (by decide)
  simp only [instructionBytes, List.getElem!_cons_zero, List.getElem!_cons_succ, Nat.add_zero] at h0 h1 h2 h3 h4 h5 h6 h7
  have registerBound : raw.destination + 16 * raw.source < 256 := by
    have := valid.2.1; have := valid.2.2.1; omega
  have destination : (raw.destination + 16 * raw.source) % 16 = raw.destination := by
    have := valid.2.1; omega
  have source : (raw.destination + 16 * raw.source) / 16 = raw.source := by
    have := valid.2.1; omega
  have offset : (BitVec.ofInt 16 raw.offset).toInt = raw.offset :=
    BitVec.toInt_ofInt_eq_self (by decide) (by have := valid.2.2.2.1; omega)
      (by have := valid.2.2.2.2.1; omega)
  have immediate := Bytes.word_bytes (BitVec.ofNat 32 raw.immediate)
  simp only [BitVec.toNat_ofNat, Nat.mod_eq_of_lt valid.2.2.2.2.2] at immediate
  unfold instructionAt
  simp only [h0, h1, h2, h3, Bytes.read_toNat, Bytes.readNat, Nat.add_assoc]
  simp only [show 4 + 1 = 5 from rfl, show 4 + 2 = 6 from rfl, show 4 + 3 = 7 from rfl,
    h4, h5, h6, h7, half_bytes, BitVec.ofNat_toNat, offset, immediate,
    BitVec.toNat_ofNat, Nat.mod_eq_of_lt valid.1, Nat.mod_eq_of_lt registerBound, destination, source]
  simp [offset]

theorem instruction_at_encodable (memory : Bytes.Memory) (pc : Nat) : Encodable (instructionAt memory pc) := by
  have opcode := (memory pc).isLt
  have registers := (memory (pc + 1)).isLt
  have offsetLower := BitVec.le_toInt (BitVec.ofNat 16 ((memory (pc + 2)).toNat + 256 * (memory (pc + 3)).toNat))
  have offsetUpper := BitVec.toInt_lt (x := BitVec.ofNat 16 ((memory (pc + 2)).toNat + 256 * (memory (pc + 3)).toNat))
  have immediate := (Bytes.read memory (pc + 4)).isLt
  unfold Encodable instructionAt
  simp only
  omega

theorem instruction_at_fetched (memory : Bytes.Memory) (pc : Nat) :
    Fetched memory pc (instructionAt memory pc) := by
  intro index small
  have b1 := (memory (pc + 1)).isLt
  have b2 := (memory (pc + 2)).isLt
  have b3 := (memory (pc + 3)).isLt
  have b4 := (memory (pc + 4)).isLt
  have b5 := (memory (pc + 5)).isLt
  have b6 := (memory (pc + 6)).isLt
  have b7 := (memory (pc + 7)).isLt
  have cases : index = 0 ∨ index = 1 ∨ index = 2 ∨ index = 3 ∨
      index = 4 ∨ index = 5 ∨ index = 6 ∨ index = 7 := by omega
  rcases cases with rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl
  all_goals simp only [instructionBytes, instructionAt, List.getElem!_cons_zero, List.getElem!_cons_succ,
    BitVec.ofInt_toInt, BitVec.ofNat_toNat, BitVec.setWidth_eq, Nat.add_zero]
  all_goals apply BitVec.eq_of_toNat_eq
  all_goals simp [Bytes.byte, Bytes.read_toNat, Bytes.readNat, Nat.add_assoc, BitVec.toNat_ofNat]
  all_goals omega

theorem fetched_iff (memory : Bytes.Memory) (pc : Nat) (raw : Instruction) (valid : Encodable raw) :
    Fetched memory pc raw ↔ instructionAt memory pc = raw := by
  constructor
  · exact fetched_instruction memory pc raw valid
  · intro same
    rw [← same]
    exact instruction_at_fetched memory pc

theorem fetched_unique {memory pc one two} (left : Fetched memory pc one) (right : Fetched memory pc two)
    (first : Encodable one) (second : Encodable two) : one = two :=
  (fetched_instruction memory pc one first left).symm.trans (fetched_instruction memory pc two second right)

theorem fetched_frame (before after : Bytes.Memory) (pc : Nat) (raw : Instruction)
    (fetched : Fetched before pc raw)
    (same : ∀ index, index < 8 → after (pc + index) = before (pc + index)) : Fetched after pc raw :=
  fun index small => (same index small).trans (fetched index small)

def programBytes (program : Program) : List Bytes.Byte := program.flatMap instructionBytes

/-- One immutable raw source image. ELF extraction and association with the
compiled native image remain supplied interfaces, not inferred from this map. -/
def Image (memory : Bytes.Memory) (pc : Nat) (program : Program) : Prop :=
  ∀ index, index < (programBytes program).length → memory (pc + index) = (programBytes program)[index]!

theorem program_bytes_cons (raw : Instruction) (rest : Program) :
    programBytes (raw :: rest) = instructionBytes raw ++ programBytes rest := rfl

theorem program_bytes_length (program : Program) : (programBytes program).length = 8 * program.length := by
  induction program with
  | nil => rfl
  | cons raw rest ih => simp [program_bytes_cons, instruction_bytes_length, ih, Nat.mul_add, Nat.add_comm]

theorem image_head (memory : Bytes.Memory) (pc : Nat) (raw : Instruction) (rest : Program)
    (image : Image memory pc (raw :: rest)) : Fetched memory pc raw := by
  intro index small
  rw [image index (by rw [program_bytes_length]; simp; omega), program_bytes_cons]
  simp only [List.getElem!_eq_getElem?_getD,
    List.getElem?_append_left (l₂ := programBytes rest) (by simpa [instruction_bytes_length] using small : index < (instructionBytes raw).length)]

theorem image_tail (memory : Bytes.Memory) (pc : Nat) (raw : Instruction) (rest : Program)
    (image : Image memory pc (raw :: rest)) : Image memory (pc + 8) rest := by
  intro index small
  have total : 8 + index < (programBytes (raw :: rest)).length := by
    rw [program_bytes_cons, List.length_append, instruction_bytes_length]; omega
  rw [show pc + 8 + index = pc + (8 + index) by omega, image _ total, program_bytes_cons]
  simp only [List.getElem!_eq_getElem?_getD,
    List.getElem?_append_right (l₁ := instructionBytes raw) (l₂ := programBytes rest) (by simp [instruction_bytes_length] : (instructionBytes raw).length ≤ 8 + index),
    instruction_bytes_length, Nat.add_sub_cancel_left]

theorem image_suffix (memory : Bytes.Memory) (pc : Nat) (earlier later : Program)
    (image : Image memory pc (earlier ++ later)) : Image memory (pc + 8 * earlier.length) later := by
  induction earlier generalizing pc with
  | nil => simpa using image
  | cons raw rest ih =>
    have tail := ih (pc + 8) (image_tail memory pc raw (rest ++ later) image)
    simpa [List.length_cons, Nat.mul_add, Nat.add_assoc, Nat.add_comm, Nat.add_left_comm] using tail

theorem image_instruction (memory : Bytes.Memory) (pc : Nat) (earlier later : Program) (raw : Instruction)
    (image : Image memory pc (earlier ++ raw :: later)) (valid : Encodable raw) :
    instructionAt memory (pc + 8 * earlier.length) = raw :=
  fetched_instruction memory _ raw valid
    (image_head memory _ raw later (image_suffix memory pc earlier (raw :: later) image))

/-- Indexed source records in the SAME initial program image supply their
actual eight bytes. Instruction indices and byte addresses stay distinct. -/
theorem image_fetched_index (memory : Bytes.Memory) (pc : Nat) (program : Program) (index : Nat) (raw : Instruction)
    (image : Image memory pc program) (found : program[index]? = some raw) :
    Fetched memory (pc + 8 * index) raw := by
  induction program generalizing pc index with
  | nil => simp at found
  | cons first rest ih =>
    cases index with
    | zero =>
      have same : first = raw := by simpa using found
      subst first
      simpa using image_head memory pc raw rest image
    | succ index =>
      have later : rest[index]? = some raw := by simpa using found
      have fetched := ih (pc + 8) index (image_tail memory pc first rest image) later
      simpa only [Nat.mul_succ, Nat.add_assoc, Nat.add_comm, Nat.add_left_comm] using fetched

theorem image_decoded_index (memory : Bytes.Memory) (pc : Nat) (program : Program) (index : Nat) (raw : Instruction)
    (image : Image memory pc program) (found : program[index]? = some raw) (valid : Encodable raw) :
    instructionAt memory (pc + 8 * index) = raw :=
  fetched_instruction memory _ raw valid (image_fetched_index memory pc program index raw image found)

def move (wide : Bool) (value : Nat) : Instruction :=
  ⟨if wide then 0xb7 else 0xb4, 0, 0, 0, value⟩
def exit : Instruction := ⟨0x95, 0, 0, 0, 0⟩
def returnCode (wide : Bool) (value : Nat) : Program := [move wide value, exit]

/-- A finite translation certificate for a whole scalar leaf. MOV64 immediates
are signed 32-bit; this fragment accepts their nonnegative half. MOV32
zero-extends the complete unsigned 32-bit immediate. -/
def Certificate (code : Program) (value : Nat) : Prop :=
  (code = returnCode true value ∧ value < 2^31) ∨
  (code = returnCode false value ∧ value < 2^32)

instance (code : Program) (value : Nat) : Decidable (Certificate code value) := by
  unfold Certificate
  infer_instance

structure Machine where
  pc : Nat
  result : Word
  heap : Heap
  halted : Bool

/-- The hardware fragment uses ordinary register moves and EXIT. There are
no memory instructions, calls, guards or version lookups in these programs. -/
def tick (code : Program) (s : Machine) : Option (Option Nat × Machine) := do
  if s.halted then none else
  let instruction ← code[s.pc]?
  if instruction = exit then
    some (some s.result.toNat, { s with pc := s.pc + 1, halted := true })
  else if instruction = move true instruction.immediate ∧ instruction.immediate < 2^31 then
    some (none, { s with pc := s.pc + 1, result := BitVec.ofNat 64 instruction.immediate })
  else if instruction = move false instruction.immediate ∧ instruction.immediate < 2^32 then
    some (none, { s with pc := s.pc + 1, result := BitVec.ofNat 64 instruction.immediate })
  else none

def Step (code : Program) (s : Machine) (event : Option Nat) (u : Machine) : Prop :=
  tick code s = some (event, u)

def Invariant (value : Nat) (s : Machine) : Prop :=
  (s.pc = 0 ∧ s.halted = false) ∨
  (s.pc = 1 ∧ s.halted = false ∧ s.result = BitVec.ofNat 64 value) ∨
  (s.pc = 2 ∧ s.halted = true ∧ s.result = BitVec.ofNat 64 value)

structure Source where
  heap : Heap
  returned : Bool

inductive SourceStep (value : Nat) : Source → Option Nat → Source → Prop where
  | prepare (s : Source) : SourceStep value s none s
  | result (h : Heap) : SourceStep value ⟨h, false⟩ (some value) ⟨h, true⟩

def decode (s : Machine) : Source := ⟨s.heap, s.halted⟩

theorem value_bound {code value} (certificate : Certificate code value) : value < 2^64 := by
  rcases certificate with ⟨_, bound⟩ | ⟨_, bound⟩ <;> omega

theorem scalar_step {code value s u event} (certificate : Certificate code value)
    (valid : Invariant value s) (step : Step code s event u) :
    Invariant value u ∧ u.heap = s.heap ∧ SourceStep value (decode s) event (decode u) := by
  have bounded := value_bound certificate
  rcases certificate with ⟨rfl, bound⟩ | ⟨rfl, bound⟩ <;>
    rcases valid with ⟨pc, halted⟩ | ⟨pc, halted, result⟩ | ⟨pc, halted, result⟩
  all_goals simp [Step, tick, pc, halted, returnCode, move, exit, bound] at step
  all_goals rcases step with ⟨rfl, rfl⟩
  all_goals refine ⟨?_, rfl, ?_⟩
  all_goals try { simp_all [Invariant] }
  all_goals first
    | simpa [decode, halted] using (SourceStep.prepare (value := value) (decode s))
    | simpa [decode, halted, result, BitVec.toNat_ofNat, Nat.mod_eq_of_lt bounded] using
        (SourceStep.result (value := value) s.heap)

/-- No memory-safety hypothesis is needed for this leaf: every allowed step
leaves all memory unchanged, for arbitrary register bits and heaps. -/
theorem scalar_trace {code value s u trace} (certificate : Certificate code value)
    (valid : Invariant value s) (run : Execution (Step code) s trace u) :
    Invariant value u ∧ u.heap = s.heap ∧ Execution (SourceStep value) (decode s) trace (decode u) := by
  induction run with
  | nil => exact ⟨valid, rfl, .nil _⟩
  | cons first rest ih =>
    obtain ⟨next, heap, source⟩ := scalar_step certificate valid first
    obtain ⟨final, memory, history⟩ := ih next
    exact ⟨final, memory.trans heap, .cons source history⟩

/-- Raw instruction execution actually reaches the source return; this
prevents satisfying refinement merely by providing an empty step relation. -/
theorem scalar_terminates {code value} (certificate : Certificate code value) (h : Heap) (r : Word) :
    Execution (Step code) ⟨0, r, h, false⟩ [value] ⟨2, BitVec.ofNat 64 value, h, true⟩ := by
  have bounded := value_bound certificate
  rcases certificate with ⟨rfl, bound⟩ | ⟨rfl, bound⟩
  all_goals
    refine Execution.cons (a := none) (u := ⟨1, BitVec.ofNat 64 value, h, false⟩) ?_ ?_
    · simp [Step, tick, returnCode, move, exit, bound]
    · refine Execution.cons (a := some value) ?_ (.nil _)
      simp [Step, tick, returnCode, move, exit, BitVec.toNat_ofNat, Nat.mod_eq_of_lt bounded]

/-- The actual compiler/verifier bridge for the admitted scalar fragment.
Reachable machine states satisfy Invariant by scalar_trace, starting at PC 0.
Memory safety is the stronger property that every address retains its value. -/
def bridge {code value} (certificate : Certificate code value) (initialHeap : Heap) :
    ExecutionBridge
      (fun (s : {s : Machine // Invariant value s}) event (u : {s : Machine // Invariant value s}) =>
        Step code s.val event u.val)
      (SourceStep value) where
  decode := fun s => decode s.val
  simulation := fun s event u step => (scalar_step certificate s.property step).2.2
  memorySafe := fun s => s.val.heap = initialHeap
  safeStep := by
    intro s event u safe step
    exact (scalar_step certificate s.property step).2.1.trans safe

end Replacement.EBPFOS.Scalar
