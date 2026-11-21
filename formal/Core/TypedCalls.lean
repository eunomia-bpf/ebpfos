import Core.TypedFields

namespace Replacement.TypedCalls

open TypedFields

def CalleeSaved (register : Nat) : Prop := 6 ≤ register ∧ register ≤ 10

instance (register : Nat) : Decidable (CalleeSaved register) := by
  unfold CalleeSaved
  infer_instance

structure Frame where
  returnPC : Nat
  registers : Nat → Nat
  stack : Nat → Nat

structure Machine where
  pc : Nat
  heap : Heap
  registers : Nat → Nat
  stack : Nat → Nat
  frames : List Frame

/-- A modeled BPF call gets separate local stack storage and frame pointer.
Allocation, disjointness and lifetime are external to this transition. -/
def enter (target framePointer : Nat) (freshStack : Nat → Nat) (s : Machine) : Machine :=
  { pc := target, heap := s.heap,
    registers := put s.registers 10 framePointer,
    stack := freshStack,
    frames := ⟨s.pc + 1, s.registers, s.stack⟩ :: s.frames }

def entryTypes (types : RegisterTypes) (stackTag : Nat) : RegisterTypes :=
  put types 10 (.pointer stackTag)

def returnRegisters (saved returned : Nat → Nat) (register : Nat) : Nat :=
  if register = 0 then returned 0 else
  if CalleeSaved register then saved register else returned register

/-- R1-R5 are caller-clobbered; scalar type here asserts no pointer provenance.
Their actual returned bits are retained, rather than invented as zero. -/
def returnTypes (caller callee : RegisterTypes) (register : Nat) : Kind :=
  if register = 0 then callee 0 else
  if CalleeSaved register then caller register else .scalar

def leave (s : Machine) : Option Machine :=
  match s.frames with
  | [] => none
  | frame :: rest => some {
      pc := frame.returnPC, heap := s.heap,
      registers := returnRegisters frame.registers s.registers,
      stack := frame.stack, frames := rest }

def body (code : List Instruction) (s : Machine) : Machine :=
  let result := run code ⟨s.heap, s.registers⟩
  { s with pc := s.pc + code.length, heap := result.heap, registers := result.registers }

def invoke (target framePointer : Nat) (freshStack : Nat → Nat)
    (code : List Instruction) (s : Machine) : Option Machine :=
  leave (body code (enter target framePointer freshStack s))

theorem entry_registers_typed (live : Nat → Nat → Prop) (types : RegisterTypes)
    (s : Machine) (target framePointer stackTag : Nat) (freshStack : Nat → Nat)
    (registers : RegistersTyped types live s.registers) (allocated : live framePointer stackTag) :
    RegistersTyped (entryTypes types stackTag) live
      (enter target framePointer freshStack s).registers := by
  intro register
  by_cases same : register = 10
  · subst register
    simpa [entryTypes, enter, put, Accepts] using allocated
  · simpa [entryTypes, enter, put, same] using registers register

theorem return_registers_typed (live : Nat → Nat → Prop) (caller callee : RegisterTypes)
    (saved returned : Nat → Nat) (before : RegistersTyped caller live saved)
    (after : RegistersTyped callee live returned) :
    RegistersTyped (returnTypes caller callee) live (returnRegisters saved returned) := by
  intro register
  by_cases result : register = 0
  · subst register
    simpa [returnTypes, returnRegisters] using after 0
  · by_cases preserved : CalleeSaved register
    · simpa [returnTypes, returnRegisters, result, preserved] using before register
    · simp [returnTypes, returnRegisters, result, preserved, Accepts]

theorem invoke_exists (target framePointer : Nat) (freshStack : Nat → Nat)
    (code : List Instruction) (s : Machine) :
    ∃ result, invoke target framePointer freshStack code s = some result := by
  simp [invoke, body, enter, leave]

theorem return_program_counter (target framePointer : Nat) (freshStack : Nat → Nat)
    (code : List Instruction) (s result : Machine)
    (actual : invoke target framePointer freshStack code s = some result) :
    result.pc = s.pc + 1 := by
  simp [invoke, body, enter, leave] at actual
  subst result
  rfl

theorem return_stack (target framePointer : Nat) (freshStack : Nat → Nat)
    (code : List Instruction) (s result : Machine)
    (actual : invoke target framePointer freshStack code s = some result) :
    result.stack = s.stack ∧ result.frames = s.frames := by
  simp [invoke, body, enter, leave] at actual
  subst result
  exact ⟨rfl, rfl⟩

theorem return_callee_saved (target framePointer : Nat) (freshStack : Nat → Nat)
    (code : List Instruction) (s result : Machine) (register : Nat)
    (preserved : CalleeSaved register)
    (actual : invoke target framePointer freshStack code s = some result) :
    result.registers register = s.registers register := by
  have nonzero : register ≠ 0 := by have := preserved.1; omega
  simp [invoke, body, enter, leave] at actual
  subst result
  simp [returnRegisters, nonzero, preserved]

theorem return_result (target framePointer : Nat) (freshStack : Nat → Nat)
    (code : List Instruction) (s result : Machine)
    (actual : invoke target framePointer freshStack code s = some result) :
    result.registers 0 = (run code ⟨s.heap, put s.registers 10 framePointer⟩).registers 0 := by
  simp [invoke, body, enter, leave] at actual
  subst result
  simp [returnRegisters]

theorem invoke_typed (schema : Schema) (live : Nat → Nat → Prop) (authority : Authority)
    (types : RegisterTypes) (target framePointer stackTag : Nat) (freshStack : Nat → Nat)
    (code : List Instruction) (s result : Machine)
    (certificate : ProgramCertificate schema authority (entryTypes types stackTag) code)
    (heap : HeapTyped schema live s.heap) (registers : RegistersTyped types live s.registers)
    (allocated : live framePointer stackTag)
    (actual : invoke target framePointer freshStack code s = some result) :
    HeapTyped schema live result.heap ∧
      RegistersTyped (returnTypes types (finalTypes schema (entryTypes types stackTag) code))
        live result.registers := by
  have entered := entry_registers_typed live types s target framePointer stackTag freshStack registers allocated
  have typed := program_typed schema live authority code (entryTypes types stackTag)
    ⟨s.heap, put s.registers 10 framePointer⟩ certificate heap entered
  have returned := return_registers_typed live types
    (finalTypes schema (entryTypes types stackTag) code) s.registers _ registers typed.2
  simp [invoke, body, enter, leave] at actual
  subst result
  exact ⟨typed.1, returned⟩

theorem invoke_frame (target framePointer : Nat) (freshStack : Nat → Nat)
    (code : List Instruction) (s result : Machine) (address : Address)
    (outside : ¬ Writes code address)
    (actual : invoke target framePointer freshStack code s = some result) :
    result.heap address = s.heap address := by
  have frame := program_frame code (⟨s.heap, put s.registers 10 framePointer⟩ : TypedFields.Machine) address outside
  simp [invoke, body, enter, leave] at actual
  subst result
  exact frame

end Replacement.TypedCalls
