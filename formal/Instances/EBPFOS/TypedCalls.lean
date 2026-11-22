import Core.TypedCalls
import Instances.EBPFOS.Scalar

namespace Replacement.EBPFOS.TypedCalls

open Replacement.TypedFields

def signedImmediate (encoded : Nat) : Int :=
  if encoded < 2^31 then Int.ofNat encoded else Int.ofNat encoded - 2^32

def callInstruction (encoded : Nat) : Scalar.Instruction := ⟨0x85, 0, 1, 0, encoded⟩

/-- The signed BPF pseudo-call displacement is relative to the next instruction.
Function-boundary membership is separate from decoding the instruction. -/
def decodeCall (raw : Scalar.Instruction) (pc : Nat) : Option Nat :=
  if raw = callInstruction raw.immediate ∧ raw.immediate < 2^32 then
    let target := Int.ofNat (pc + 1) + signedImmediate raw.immediate
    if target < 0 then none else some target.toNat
  else none

def callTick (raw : Scalar.Instruction) (framePointer : Nat) (freshStack : Nat → Nat)
    (s : Replacement.TypedCalls.Machine) : Option Replacement.TypedCalls.Machine :=
  (decodeCall raw s.pc).map (fun target => Replacement.TypedCalls.enter target framePointer freshStack s)

def exitTick (raw : Scalar.Instruction) (s : Replacement.TypedCalls.Machine) :
    Option Replacement.TypedCalls.Machine :=
  if raw = Scalar.exit then Replacement.TypedCalls.leave s else none

theorem decode_relative_call (encoded pc target : Nat) (width : encoded < 2^32)
    (resolved : Int.ofNat (pc + 1) + signedImmediate encoded = Int.ofNat target) :
    decodeCall (callInstruction encoded) pc = some target := by
  have normalized : (pc : Int) + 1 + signedImmediate encoded = (target : Int) := by
    simpa using resolved
  simp [decodeCall, callInstruction, width, normalized]

theorem call_instruction_executes (encoded target framePointer : Nat) (freshStack : Nat → Nat)
    (s : Replacement.TypedCalls.Machine) (width : encoded < 2^32)
    (resolved : Int.ofNat (s.pc + 1) + signedImmediate encoded = Int.ofNat target) :
    callTick (callInstruction encoded) framePointer freshStack s =
      some (Replacement.TypedCalls.enter target framePointer freshStack s) := by
  simp [callTick, decode_relative_call encoded s.pc target width resolved]

theorem fetched_call_executes (memory : Bytes.Memory) (rawPC encoded target framePointer : Nat)
    (freshStack : Nat → Nat) (s : Replacement.TypedCalls.Machine) (width : encoded < 2^32)
    (fetched : Scalar.Fetched memory rawPC (callInstruction encoded))
    (resolved : Int.ofNat (s.pc + 1) + signedImmediate encoded = Int.ofNat target) :
    decodeCall (Scalar.instructionAt memory rawPC) s.pc = some target ∧
      callTick (Scalar.instructionAt memory rawPC) framePointer freshStack s =
        some (Replacement.TypedCalls.enter target framePointer freshStack s) := by
  have raw := Scalar.fetched_instruction memory rawPC (callInstruction encoded)
    (by simp [Scalar.Encodable, callInstruction, width]) fetched
  rw [raw]
  exact ⟨decode_relative_call encoded s.pc target width resolved,
    call_instruction_executes encoded target framePointer freshStack s width resolved⟩

theorem exit_instruction_executes (s : Replacement.TypedCalls.Machine) :
    exitTick Scalar.exit s = Replacement.TypedCalls.leave s := by
  simp [exitTick]

/-- Decode the actual eight EXIT bytes at a named byte address. The source
machine PC remains an instruction index, independently of this address. -/
theorem fetched_exit_executes (memory : Bytes.Memory) (rawPC : Nat) (s : Replacement.TypedCalls.Machine)
    (fetched : Scalar.Fetched memory rawPC Scalar.exit) :
    exitTick (Scalar.instructionAt memory rawPC) s = Replacement.TypedCalls.leave s := by
  rw [Scalar.fetched_instruction memory rawPC Scalar.exit (by simp [Scalar.Encodable, Scalar.exit]) fetched]
  exact exit_instruction_executes s

/-- A genuine decoded CALL followed by the certified finite body and EXIT has
a returned state. Typing is obtained from the body certificate, not postulated
as a machine-bridge hypothesis. The body still uses word-cell field steps. -/
theorem encoded_call_returns_typed (schema : Schema) (live : Nat → Nat → Prop)
    (authority : Authority) (types : RegisterTypes) (encoded target framePointer stackTag : Nat)
    (freshStack : Nat → Nat) (code : List Instruction) (s : Replacement.TypedCalls.Machine)
    (width : encoded < 2^32)
    (resolved : Int.ofNat (s.pc + 1) + signedImmediate encoded = Int.ofNat target)
    (certificate : ProgramCertificate schema authority (Replacement.TypedCalls.entryTypes types stackTag) code)
    (heap : HeapTyped schema live s.heap) (registers : RegistersTyped types live s.registers)
    (allocated : live framePointer stackTag) :
    ∃ entered returned,
      callTick (callInstruction encoded) framePointer freshStack s = some entered ∧
      exitTick Scalar.exit (Replacement.TypedCalls.body code entered) = some returned ∧
      HeapTyped schema live returned.heap ∧
      RegistersTyped (Replacement.TypedCalls.returnTypes types
        (finalTypes schema (Replacement.TypedCalls.entryTypes types stackTag) code)) live returned.registers ∧
      returned.pc = s.pc + 1 ∧ returned.stack = s.stack ∧ returned.frames = s.frames := by
  obtain ⟨returned, actual⟩ := Replacement.TypedCalls.invoke_exists target framePointer freshStack code s
  have typed := Replacement.TypedCalls.invoke_typed schema live authority types target framePointer stackTag
    freshStack code s returned certificate heap registers allocated actual
  have pc := Replacement.TypedCalls.return_program_counter target framePointer freshStack code s returned actual
  have stack := Replacement.TypedCalls.return_stack target framePointer freshStack code s returned actual
  refine ⟨Replacement.TypedCalls.enter target framePointer freshStack s, returned,
    call_instruction_executes encoded target framePointer freshStack s width resolved, ?_, typed.1, typed.2, pc, stack⟩
  simpa [exitTick, Replacement.TypedCalls.invoke] using actual

/-- Body lookup is part of the modeled execution, so a certificate for an
unrelated body cannot establish the result of a call to another target. -/
def invokeDecoded (bodies : Nat → Option (List Instruction)) (raw : Scalar.Instruction)
    (framePointer : Nat) (freshStack : Nat → Nat) (s : Replacement.TypedCalls.Machine) :
    Option Replacement.TypedCalls.Machine := do
  let target ← decodeCall raw s.pc
  let code ← bodies target
  Replacement.TypedCalls.invoke target framePointer freshStack code s

theorem decoded_component_typed (schema : Schema) (live : Nat → Nat → Prop)
    (authority : Authority) (types : RegisterTypes) (encoded target framePointer stackTag : Nat)
    (freshStack : Nat → Nat) (bodies : Nat → Option (List Instruction))
    (code : List Instruction) (s : Replacement.TypedCalls.Machine)
    (width : encoded < 2^32)
    (resolved : Int.ofNat (s.pc + 1) + signedImmediate encoded = Int.ofNat target)
    (bound : bodies target = some code)
    (certificate : ProgramCertificate schema authority (Replacement.TypedCalls.entryTypes types stackTag) code)
    (heap : HeapTyped schema live s.heap) (registers : RegistersTyped types live s.registers)
    (allocated : live framePointer stackTag) :
    ∃ returned, invokeDecoded bodies (callInstruction encoded) framePointer freshStack s = some returned ∧
      HeapTyped schema live returned.heap ∧
      RegistersTyped (Replacement.TypedCalls.returnTypes types
        (finalTypes schema (Replacement.TypedCalls.entryTypes types stackTag) code)) live returned.registers ∧
      returned.pc = s.pc + 1 := by
  obtain ⟨returned, actual⟩ := Replacement.TypedCalls.invoke_exists target framePointer freshStack code s
  have typed := Replacement.TypedCalls.invoke_typed schema live authority types target framePointer stackTag
    freshStack code s returned certificate heap registers allocated actual
  refine ⟨returned, ?_, typed.1, typed.2,
    Replacement.TypedCalls.return_program_counter target framePointer freshStack code s returned actual⟩
  simp [invokeDecoded, decode_relative_call encoded s.pc target width resolved, bound, actual]

end Replacement.EBPFOS.TypedCalls
