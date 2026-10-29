import Instances.EBPFOS.Scalar

namespace Replacement.EBPFOS.FieldReader

abbrev Word := BitVec 64
abbrev Program := Scalar.Program

def load (offset : Nat) : Scalar.Instruction := ⟨0x61, 0, 1, Int.ofNat offset, 0⟩
def code (offset : Nat) : Program := [load offset, Scalar.exit]
def Certificate (program : Program) (offset : Nat) : Prop := program = code offset ∧ offset < 32768
instance (program : Program) (offset : Nat) : Decidable (Certificate program offset) := by
  unfold Certificate
  infer_instance

structure Machine where
  pc : Nat
  result : Word
  argument : Word
  bytes : Bytes.Memory
  halted : Bool

/-- BPF-visible direct RAM load and EXIT. There is no pointer-validity,
alignment, version or compatibility guard in this instruction semantics. -/
def tick (program : Program) (s : Machine) : Option (Option Nat × Machine) := do
  if s.halted then none else
  let instruction ← program[s.pc]?
  if instruction = Scalar.exit then
    some (none, { s with pc := s.pc + 1, halted := true })
  else if instruction = load instruction.offset.toNat then
    let value := Bytes.readNat s.bytes (s.argument + BitVec.ofNat 64 instruction.offset.toNat).toNat
    some (some value, { s with pc := s.pc + 1, result := BitVec.ofNat 64 value })
  else none

inductive Step (program : Program) : Machine → Option Nat → Machine → Prop where
  | instruction {s u event} (actual : tick program s = some (event, u)) : Step program s event u
  | environment (s : Machine) (bytes : Bytes.Memory) : Step program s none { s with bytes := bytes }

def Invariant (s : Machine) : Prop :=
  (s.pc = 0 ∧ s.halted = false) ∨
  (s.pc = 1 ∧ s.halted = false ∧ s.result.toNat < 2^32) ∨
  (s.pc = 2 ∧ s.halted = true ∧ s.result.toNat < 2^32)

structure Source where
  bytes : Bytes.Memory
  argument : Word
  result : Word
  loaded : Bool
  returned : Bool

/-- Source load/return semantics for the matched whole LLVM definition.
The read is observed where it occurs, not recomputed at function return. -/
inductive SourceStep (offset : Nat) : Source → Option Nat → Source → Prop where
  | load (bytes : Bytes.Memory) (argument result : Word) :
      SourceStep offset ⟨bytes, argument, result, false, false⟩
        (some (Bytes.readNat bytes (argument.toNat + offset)))
        ⟨bytes, argument, BitVec.ofNat 64 (Bytes.readNat bytes (argument.toNat + offset)), true, false⟩
  | finish (bytes : Bytes.Memory) (argument result : Word) :
      SourceStep offset ⟨bytes, argument, result, true, false⟩ none ⟨bytes, argument, result, true, true⟩
  | environment (s : Source) (bytes : Bytes.Memory) : SourceStep offset s none { s with bytes := bytes }

def decode (s : Machine) : Source := ⟨s.bytes, s.argument, s.result, decide (s.pc ≠ 0), s.halted⟩

/-- The original argument contract supplies a stable readable object. This
is semantic ownership/lifetime evidence, not a runtime predicate to execute. -/
structure Borrow (readable : Nat → Prop) (argument : Word) (size offset : Nat) : Prop where
  extent : argument.toNat + size ≤ 2^64
  field : offset + 4 ≤ size
  aligned : (argument.toNat + offset) % 4 = 0
  owned : ∀ index, index < size → readable (argument.toNat + index)

theorem access_readable {readable argument size offset}
    (borrow : Borrow readable argument size offset) (index : Nat) (small : index < 4) :
    readable ((argument + BitVec.ofNat 64 offset).toNat + index) := by
  rw [Bytes.address_no_wrap argument offset size borrow.extent borrow.field]
  simpa [Nat.add_assoc] using borrow.owned (offset + index) (by have := borrow.field; omega)

theorem instruction_refines {program offset s u event} (certificate : Certificate program offset)
    (valid : Invariant s) (size : Nat) (extent : s.argument.toNat + size ≤ 2^64) (inside : offset + 4 ≤ size)
    (actual : tick program s = some (event, u)) :
    Invariant u ∧ u.bytes = s.bytes ∧ u.argument = s.argument ∧ SourceStep offset (decode s) event (decode u) := by
  have nowrap := Bytes.address_no_wrap s.argument offset size extent inside
  have addressBound : s.argument.toNat + offset < 2^64 := by omega
  have valueBound := Bytes.read_bound s.bytes (s.argument.toNat + offset)
  rcases certificate with ⟨rfl, offsetBound⟩
  rcases valid with ⟨pc, halted⟩ | ⟨pc, halted, result⟩ | ⟨pc, halted, result⟩
  all_goals simp [tick, code, load, Scalar.exit, pc, halted, nowrap, Nat.mod_eq_of_lt addressBound] at actual
  all_goals rcases actual with ⟨rfl, rfl⟩
  all_goals refine ⟨?_, rfl, rfl, ?_⟩
  · simp [Invariant, pc, halted, BitVec.toNat_ofNat, Nat.mod_eq_of_lt (by omega : Bytes.readNat s.bytes (s.argument.toNat + offset) < 2^64), valueBound]
  · simpa [decode, pc, halted] using SourceStep.load (offset := offset) s.bytes s.argument s.result
  · simp [Invariant, pc, halted, result]
  · simpa [decode, pc, halted] using SourceStep.finish (offset := offset) s.bytes s.argument s.result

theorem step_refines {program offset s u event} (certificate : Certificate program offset)
    (valid : Invariant s) (size : Nat) (extent : s.argument.toNat + size ≤ 2^64) (inside : offset + 4 ≤ size)
    (actual : Step program s event u) :
    Invariant u ∧ u.argument = s.argument ∧ SourceStep offset (decode s) event (decode u) := by
  cases actual with
  | instruction actual =>
    have next := instruction_refines certificate valid size extent inside actual
    exact ⟨next.1, next.2.2⟩
  | environment bytes => exact ⟨valid, rfl, .environment (decode s) bytes⟩

/-- Interleaved environment writes may change data after the load. The source
keeps precisely the value actually read, and the argument remains fixed. -/
theorem source_refinement {program offset s u trace} (certificate : Certificate program offset)
    (valid : Invariant s) (size : Nat) (extent : s.argument.toNat + size ≤ 2^64) (inside : offset + 4 ≤ size)
    (run : Execution (Step program) s trace u) :
    Invariant u ∧ u.argument = s.argument ∧ Execution (SourceStep offset) (decode s) trace (decode u) := by
  induction run with
  | nil => exact ⟨valid, rfl, .nil _⟩
  | cons first rest ih =>
    obtain ⟨next, pointer, source⟩ := step_refines certificate valid size extent inside first
    obtain ⟨formed, finalPointer, tail⟩ := ih next (by simpa [pointer] using extent)
    exact ⟨formed, finalPointer.trans pointer, .cons source tail⟩

/-- Complete instruction execution, not only simulation of an empty run. -/
theorem field_execution {program offset} (certificate : Certificate program offset)
    (bytes : Bytes.Memory) (argument result : Word) (size : Nat)
    (extent : argument.toNat + size ≤ 2^64) (inside : offset + 4 ≤ size) :
    Execution (Step program) ⟨0, result, argument, bytes, false⟩ [Bytes.readNat bytes (argument.toNat + offset)]
      ⟨2, BitVec.ofNat 64 (Bytes.readNat bytes (argument.toNat + offset)), argument, bytes, true⟩ := by
  have nowrap := Bytes.address_no_wrap argument offset size extent inside
  have addressBound : argument.toNat + offset < 2^64 := by omega
  rcases certificate with ⟨rfl, offsetBound⟩
  refine Execution.cons (a := some (Bytes.readNat bytes (argument.toNat + offset)))
    (u := ⟨1, BitVec.ofNat 64 (Bytes.readNat bytes (argument.toNat + offset)), argument, bytes, false⟩) (Step.instruction ?_) ?_
  · simp [tick, code, load, Scalar.exit, nowrap, Nat.mod_eq_of_lt addressBound]
  · refine Execution.cons (a := none) (Step.instruction ?_) (Execution.nil _)
    simp [tick, code, load, Scalar.exit]

theorem read_then_environment {program offset} (certificate : Certificate program offset)
    (before after : Bytes.Memory) (argument result : Word) (size : Nat)
    (extent : argument.toNat + size ≤ 2^64) (inside : offset + 4 ≤ size) :
    Execution (Step program) ⟨0, result, argument, before, false⟩ [Bytes.readNat before (argument.toNat + offset)]
      ⟨2, BitVec.ofNat 64 (Bytes.readNat before (argument.toNat + offset)), argument, after, true⟩ := by
  have nowrap := Bytes.address_no_wrap argument offset size extent inside
  have addressBound : argument.toNat + offset < 2^64 := by omega
  rcases certificate with ⟨rfl, offsetBound⟩
  refine Execution.cons (a := some (Bytes.readNat before (argument.toNat + offset)))
    (u := ⟨1, BitVec.ofNat 64 (Bytes.readNat before (argument.toNat + offset)), argument, before, false⟩) (Step.instruction ?_) ?_
  · simp [tick, code, load, Scalar.exit, nowrap, Nat.mod_eq_of_lt addressBound]
  · refine Execution.cons (Step.environment _ after) ?_
    refine Execution.cons (a := none) (Step.instruction ?_) (Execution.nil _)
    simp [tick, code, load, Scalar.exit]

/-- All four bytes, not merely the first address, must belong to the declared
visible region. Changes to invisible bytes cannot change the loaded value. -/
theorem read_noninterference (regions : Regions) (scope : Scope) (argument : Word) (size offset : Nat)
    (borrow : Borrow (Visible regions scope) argument size offset) (before after : Bytes.Memory)
    (same : ∀ address, Visible regions scope address → before address = after address) :
    Bytes.readNat before (argument.toNat + offset) = Bytes.readNat after (argument.toNat + offset) := by
  have equal : Bytes.read after (argument.toNat + offset) = Bytes.read before (argument.toNat + offset) := by
    apply Bytes.read_frame
    intro index small
    have visible := access_readable borrow index small
    rw [Bytes.address_no_wrap argument offset size borrow.extent borrow.field] at visible
    exact (same _ visible).symm
  have result := congrArg BitVec.toNat equal
  simpa [Bytes.read_toNat] using result.symm

def wordView (bytes : Bytes.Memory) : Heap := fun address => Bytes.readNat bytes address

def body (address : Provider → Entry → Nat → Nat) : Body := fun p e localState command result next =>
  command = .read (address p e localState) ∧ next = result

theorem local_certificates (address : Provider → Entry → Nat → Nat) (invariants : RepresentationInvariants)
    (members : Provider → Prop) : LocalCertificates (body address) invariants members := by
  have own : ∀ p, PreservesOwn (body address) invariants p := by
    intro p e l c r n h run accepted
    obtain ⟨rfl, _⟩ := run
    exact accepted
  refine ⟨fun p _ => own p, ?_⟩
  intro p q hp hq different
  refine ⟨own p, own q, ?_, ?_, Or.inr ?_⟩
  · intro e l c r n h run accepted peer
    obtain ⟨rfl, _⟩ := run
    exact peer
  · intro e l c r n h run accepted peer
    obtain ⟨rfl, _⟩ := run
    exact peer
  · intro e f l m c d r s n k first second
    obtain ⟨rfl, _⟩ := first
    obtain ⟨rfl, _⟩ := second
    exact fun _ => ⟨rfl, rfl, rfl⟩

/-- A complete certified invocation produces the general calculus's direct
read result. Resolving the original call argument remains an explicit fact. -/
theorem compiled_read {program offset} (certificate : Certificate program offset)
    (bytes : Bytes.Memory) (argument result : Word) (size : Nat)
    (extent : argument.toNat + size ≤ 2^64) (inside : offset + 4 ≤ size)
    (address : Provider → Entry → Nat → Nat) (p : Provider) (entry localState : Nat)
    (resolved : address p entry localState = argument.toNat + offset) :
    Execution (Step program) ⟨0, result, argument, bytes, false⟩ [Bytes.readNat bytes (argument.toNat + offset)]
      ⟨2, BitVec.ofNat 64 (Bytes.readNat bytes (argument.toNat + offset)), argument, bytes, true⟩ ∧
    body address p entry localState (.read (address p entry localState))
      (execute (.read (address p entry localState)) (wordView bytes)).2
      (Bytes.readNat bytes (argument.toNat + offset)) := by
  refine ⟨field_execution certificate bytes argument result size extent inside, rfl, ?_⟩
  simp [execute, wordView, resolved]

end Replacement.EBPFOS.FieldReader
