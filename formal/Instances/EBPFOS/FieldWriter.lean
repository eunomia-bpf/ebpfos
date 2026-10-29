import Instances.EBPFOS.FieldReader
import Core.ByteEffects

namespace Replacement.EBPFOS.FieldWriter
abbrev Word := BitVec 64
abbrev Program := Scalar.Program
abbrev Event := Nat × Bytes.Word

def store (offset : Nat) : Scalar.Instruction := ⟨0x63, 1, 2, Int.ofNat offset, 0⟩
def code (offset : Nat) : Program := [store offset, Scalar.exit]
def Certificate (program : Program) (offset : Nat) : Prop := program = code offset ∧ offset < 32768
instance (program : Program) (offset : Nat) : Decidable (Certificate program offset) := by
  unfold Certificate
  infer_instance

structure Machine where
  pc : Nat
  argument : Word
  value : Word
  bytes : Bytes.Memory
  halted : Bool

def data (value : Word) : Bytes.Word := BitVec.ofNat 32 value.toNat

/-- Direct STXW from the second argument and void EXIT. No memory permission,
bounds, version or invariant check runs in this instruction semantics. -/
def tick (program : Program) (s : Machine) : Option (Option Event × Machine) := do
  if s.halted then none else
  let instruction ← program[s.pc]?
  if instruction = Scalar.exit then
    some (none, {s with pc := s.pc + 1, halted := true})
  else if instruction = store instruction.offset.toNat then
    let address := (s.argument + BitVec.ofNat 64 instruction.offset.toNat).toNat
    some (some (address, data s.value), {s with pc := s.pc + 1, bytes := Bytes.write s.bytes address (data s.value)})
  else none

inductive Step (program : Program) : Machine → Option Event → Machine → Prop where
  | instruction {s u event} (actual : tick program s = some (event, u)) : Step program s event u
  | environment (s : Machine) (bytes : Bytes.Memory) : Step program s none {s with bytes := bytes}

def Invariant (s : Machine) : Prop :=
  (s.pc = 0 ∧ s.halted = false) ∨ (s.pc = 1 ∧ s.halted = false) ∨ (s.pc = 2 ∧ s.halted = true)

structure Source where
  bytes : Bytes.Memory
  argument : Word
  value : Bytes.Word
  stored : Bool
  returned : Bool

inductive SourceStep (offset : Nat) : Source → Option Event → Source → Prop where
  | store (bytes : Bytes.Memory) (argument : Word) (value : Bytes.Word) :
      SourceStep offset ⟨bytes, argument, value, false, false⟩ (some (argument.toNat + offset, value))
        ⟨Bytes.write bytes (argument.toNat + offset) value, argument, value, true, false⟩
  | finish (bytes : Bytes.Memory) (argument : Word) (value : Bytes.Word) :
      SourceStep offset ⟨bytes, argument, value, true, false⟩ none ⟨bytes, argument, value, true, true⟩
  | environment (s : Source) (bytes : Bytes.Memory) : SourceStep offset s none {s with bytes := bytes}

def decode (s : Machine) : Source := ⟨s.bytes, s.argument, data s.value, decide (s.pc ≠ 0), s.halted⟩

/-- Writable lifetime comes from the original argument. Source write authority
covers the four-byte field, rather than every byte of the containing object. -/
structure Borrow (writable authorized : Nat → Prop) (argument : Word) (size offset : Nat) : Prop where
  extent : argument.toNat + size ≤ 2^64
  field : offset + 4 ≤ size
  aligned : (argument.toNat + offset) % 4 = 0
  live : ∀ index, index < size → writable (argument.toNat + index)
  authority : ∀ index, index < 4 → authorized (argument.toNat + offset + index)

theorem access_authorized {writable authorized argument size offset}
    (borrow : Borrow writable authorized argument size offset) (index : Nat) (small : index < 4) :
    writable ((argument + BitVec.ofNat 64 offset).toNat + index) ∧
    authorized ((argument + BitVec.ofNat 64 offset).toNat + index) := by
  rw [Bytes.address_no_wrap argument offset size borrow.extent borrow.field]
  exact ⟨by simpa [Nat.add_assoc] using borrow.live (offset + index) (by have := borrow.field; omega),
    borrow.authority index small⟩

theorem instruction_refines {program offset s u event} (certificate : Certificate program offset)
    (valid : Invariant s) (size : Nat) (extent : s.argument.toNat + size ≤ 2^64) (inside : offset + 4 ≤ size)
    (actual : tick program s = some (event, u)) :
    Invariant u ∧ u.argument = s.argument ∧ u.value = s.value ∧ SourceStep offset (decode s) event (decode u) := by
  have nowrap := Bytes.address_no_wrap s.argument offset size extent inside
  have addressBound : s.argument.toNat + offset < 2^64 := by omega
  rcases certificate with ⟨rfl, offsetBound⟩
  rcases valid with ⟨pc, halted⟩ | ⟨pc, halted⟩ | ⟨pc, halted⟩
  all_goals simp [tick, code, store, Scalar.exit, pc, halted, nowrap, Nat.mod_eq_of_lt addressBound] at actual
  all_goals rcases actual with ⟨rfl, rfl⟩
  all_goals refine ⟨?_, rfl, rfl, ?_⟩
  · simp [Invariant, pc, halted]
  · simpa [decode, pc, halted] using SourceStep.store (offset := offset) s.bytes s.argument (data s.value)
  · simp [Invariant, pc, halted]
  · simpa [decode, pc, halted] using SourceStep.finish (offset := offset) s.bytes s.argument (data s.value)

/-- Exact byte effect of each own instruction, including its observation.
EXIT is silent and leaves the current memory alone. -/
theorem instruction_effect {program offset s u event} (certificate : Certificate program offset)
    (valid : Invariant s) (size : Nat) (extent : s.argument.toNat + size ≤ 2^64) (inside : offset + 4 ≤ size)
    (actual : tick program s = some (event, u)) :
    (event = none ∧ u.bytes = s.bytes) ∨
    (event = some (s.argument.toNat + offset, data s.value) ∧
      u.bytes = Bytes.write s.bytes (s.argument.toNat + offset) (data s.value)) := by
  have nowrap := Bytes.address_no_wrap s.argument offset size extent inside
  have addressBound : s.argument.toNat + offset < 2^64 := by omega
  rcases certificate with ⟨rfl, offsetBound⟩
  rcases valid with ⟨pc, halted⟩ | ⟨pc, halted⟩ | ⟨pc, halted⟩
  all_goals simp [tick, code, store, Scalar.exit, pc, halted, nowrap, Nat.mod_eq_of_lt addressBound] at actual
  all_goals rcases actual with ⟨rfl, rfl⟩
  · exact Or.inr ⟨rfl, rfl⟩
  · exact Or.inl ⟨rfl, rfl⟩

theorem instruction_scope_frame {program offset s u event writable authorized}
    (certificate : Certificate program offset) (valid : Invariant s) (visible : Nat → Prop) (size : Nat)
    (borrow : Borrow writable authorized s.argument size offset)
    (privateField : ∀ point, authorized point → ¬ visible point)
    (actual : tick program s = some (event, u)) :
    ∀ point, visible point → u.bytes point = s.bytes point := by
  rcases instruction_effect certificate valid size borrow.extent borrow.field actual with silent | stored
  · simp [silent.2]
  · rw [stored.2]
    apply ByteEffects.write_visible_frame
    intro index small
    exact privateField _ (borrow.authority index small)

theorem step_refines {program offset s u event} (certificate : Certificate program offset)
    (valid : Invariant s) (size : Nat) (extent : s.argument.toNat + size ≤ 2^64) (inside : offset + 4 ≤ size)
    (actual : Step program s event u) :
    Invariant u ∧ u.argument = s.argument ∧ u.value = s.value ∧ SourceStep offset (decode s) event (decode u) := by
  cases actual with
  | instruction actual => exact instruction_refines certificate valid size extent inside actual
  | environment bytes => exact ⟨valid, rfl, rfl, .environment (decode s) bytes⟩

theorem source_refinement {program offset s u trace} (certificate : Certificate program offset)
    (valid : Invariant s) (size : Nat) (extent : s.argument.toNat + size ≤ 2^64) (inside : offset + 4 ≤ size)
    (run : Execution (Step program) s trace u) :
    Invariant u ∧ u.argument = s.argument ∧ u.value = s.value ∧
    Execution (SourceStep offset) (decode s) trace (decode u) := by
  induction run with
  | nil => exact ⟨valid, rfl, rfl, .nil _⟩
  | cons first rest ih =>
    obtain ⟨next, pointer, value, source⟩ := step_refines certificate valid size extent inside first
    obtain ⟨formed, finalPointer, finalValue, tail⟩ := ih next (by simpa [pointer] using extent)
    exact ⟨formed, finalPointer.trans pointer, finalValue.trans value, .cons source tail⟩

theorem field_execution {program offset} (certificate : Certificate program offset)
    (bytes : Bytes.Memory) (argument value : Word) (size : Nat)
    (extent : argument.toNat + size ≤ 2^64) (inside : offset + 4 ≤ size) :
    Execution (Step program) ⟨0, argument, value, bytes, false⟩ [(argument.toNat + offset, data value)]
      ⟨2, argument, value, Bytes.write bytes (argument.toNat + offset) (data value), true⟩ := by
  have nowrap := Bytes.address_no_wrap argument offset size extent inside
  have addressBound : argument.toNat + offset < 2^64 := by omega
  rcases certificate with ⟨rfl, offsetBound⟩
  refine Execution.cons (a := some (argument.toNat + offset, data value))
    (u := ⟨1, argument, value, Bytes.write bytes (argument.toNat + offset) (data value), false⟩) (Step.instruction ?_) ?_
  · simp [tick, code, store, Scalar.exit, nowrap, Nat.mod_eq_of_lt addressBound]
  · refine Execution.cons (a := none) (Step.instruction ?_) (Execution.nil _)
    simp [tick, code, store, Scalar.exit]

/-- An environment change after the store remains current at return. The
source does not replay its store or restore a private memory snapshot. -/
theorem store_then_environment {program offset} (certificate : Certificate program offset)
    (before after : Bytes.Memory) (argument value : Word) (size : Nat)
    (extent : argument.toNat + size ≤ 2^64) (inside : offset + 4 ≤ size) :
    Execution (Step program) ⟨0, argument, value, before, false⟩ [(argument.toNat + offset, data value)]
      ⟨2, argument, value, after, true⟩ := by
  have nowrap := Bytes.address_no_wrap argument offset size extent inside
  have addressBound : argument.toNat + offset < 2^64 := by omega
  rcases certificate with ⟨rfl, offsetBound⟩
  refine Execution.cons (a := some (argument.toNat + offset, data value))
    (u := ⟨1, argument, value, Bytes.write before (argument.toNat + offset) (data value), false⟩) (Step.instruction ?_) ?_
  · simp [tick, code, store, Scalar.exit, nowrap, Nat.mod_eq_of_lt addressBound]
  · refine Execution.cons (Step.environment _ after) ?_
    refine Execution.cons (a := none) (Step.instruction ?_) (Execution.nil _)
    simp [tick, code, store, Scalar.exit]

theorem retained_value {program offset} (certificate : Certificate program offset)
    (bytes : Bytes.Memory) (argument value : Word) (size retained : Nat)
    (extent : argument.toNat + size ≤ 2^64) (inside : offset + 4 ≤ size)
    (separate : ByteEffects.Disjoint (argument.toNat + offset) retained) :
    Execution (Step program) ⟨0, argument, value, bytes, false⟩ [(argument.toNat + offset, data value)]
      ⟨2, argument, value, Bytes.write bytes (argument.toNat + offset) (data value), true⟩ ∧
    Bytes.read (Bytes.write bytes (argument.toNat + offset) (data value)) retained = Bytes.read bytes retained :=
  ⟨field_execution certificate bytes argument value size extent inside, ByteEffects.disjoint_read _ _ _ _ separate⟩

end Replacement.EBPFOS.FieldWriter
