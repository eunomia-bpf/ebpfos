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
