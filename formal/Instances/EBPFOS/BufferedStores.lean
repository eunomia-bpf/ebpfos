import Core.X86Store
import Instances.EBPFOS.TypedFields

namespace Replacement.EBPFOS.BufferedStores
open Replacement.TypedFields

/-- The original raw BPF STX certificate identifies the native address. The
shared source/LOAD address arithmetic is reused, not implemented separately. -/
theorem native_store_address (raw : Scalar.Instruction) (schema : Schema) (authority : Authority)
    (types : RegisterTypes) (source base : Fin 11) (offset : X86Load.Displacement)
    (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine) (displacement address : Nat)
    (certificate : TypedFields.StoreCertificate raw schema authority types
      (TypedFields.nativeView (X86Store.view s cpu context)) base.val source.val displacement address)
    (meaning : offset.value = BitVec.ofNat 64 displacement) :
    (X86Load.address context ⟨ImmediateJIT.registerMap source, ImmediateJIT.registerMap base, offset⟩).toNat = address :=
  TypedFields.native_effective_address (ImmediateJIT.registerMap source) base offset (X86Store.view s cpu context)
    displacement address certificate.2.1 (by have := certificate.2.2.1; omega)
    (by have := certificate.2.2.2.1; omega) meaning

/-- Actual fetched STORE bytes and the original static field/source type
evidence produce a typed ISSUED word in the original physical CPU queue.
Committed memory is unchanged. No runtime pointer/authority test is added. -/
theorem certified_buffered_store (raw : Scalar.Instruction) (schema : Schema) (live : Nat → Nat → Prop)
    (authority : Authority) (types : RegisterTypes) (source base : Fin 11) (offset : X86Load.Displacement)
    (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine) (displacement address : Nat)
    (certificate : TypedFields.StoreCertificate raw schema authority types
      (TypedFields.nativeView (X86Store.view s cpu context)) base.val source.val displacement address)
    (meaning : offset.value = BitVec.ofNat 64 displacement)
    (registers : RegistersTyped types live (TypedFields.nativeView (X86Store.view s cpu context)).registers)
    (fetched : X86Store.Fetched (X86Store.view s cpu context)
      ⟨ImmediateJIT.registerMap source, ImmediateJIT.registerMap base, offset⟩) :
    ∃ cell, (NativeCells.address cell).toNat = address ∧ raw.opcode = 0x7b ∧ authority.writable address ∧
      Accepts live (schema address) (context.registers (ImmediateJIT.registerMap source)).toNat ∧
      X86Store.Step cpu (s, context)
        (some (.store cpu cell (context.registers (ImmediateJIT.registerMap source))))
        (X86Store.issue s cpu context ⟨ImmediateJIT.registerMap source, ImmediateJIT.registerMap base, offset⟩ cell) ∧
      (X86Store.issue s cpu context ⟨ImmediateJIT.registerMap source, ImmediateJIT.registerMap base, offset⟩ cell).1.memory = s.memory ∧
      (X86Store.issue s cpu context ⟨ImmediateJIT.registerMap source, ImmediateJIT.registerMap base, offset⟩ cell).1.buffers cpu =
        s.buffers cpu ++ [(cell, context.registers (ImmediateJIT.registerMap source))] := by
  let instruction : X86Load.Instruction := ⟨ImmediateJIT.registerMap source, ImmediateJIT.registerMap base, offset⟩
  have resolved := native_store_address raw schema authority types source base offset s cpu context displacement address certificate meaning
  have aligned : (X86Load.address context instruction).toNat % 8 = 0 := by rw [resolved]; exact certificate.2.2.2.2.1
  obtain ⟨cell, cellAddress⟩ := NativeCells.address_complete (X86Load.address context instruction) aligned
  have sourceType := certificate.2.2.2.2.2.2
  have typed := registers source.val
  rw [sourceType] at typed
  have accepted : Accepts live (schema address) (context.registers (ImmediateJIT.registerMap source)).toNat := by
    simpa [TypedFields.nativeView, TypedFields.nativeRegisters, source.isLt, X86Store.view] using typed
  have effects := X86Store.issue_effects s cpu context instruction cell
  refine ⟨cell, (congrArg BitVec.toNat cellAddress).trans resolved, ?_, certificate.2.2.2.2.2.1,
    accepted, X86Store.Step.store s context instruction cell fetched cellAddress.symm, effects.2.2.2.1, effects.2.2.2.2.1⟩
  have shape := certificate.1
  simp [shape]

end Replacement.EBPFOS.BufferedStores
