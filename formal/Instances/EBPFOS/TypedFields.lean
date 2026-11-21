import Core.TypedFields
import Instances.EBPFOS.Scalar

namespace Replacement.EBPFOS.TypedFields

open Replacement.TypedFields

/-- The correspondence is for a resolved, aligned 64-bit typed word field.
Byte packing, base-pointer provenance and LLVM/JIT execution are still explicit
bridges, not consequences of matching the opcode. -/
def LoadCertificate (raw : Scalar.Instruction) (schema : Schema) (authority : Authority)
    (types : RegisterTypes) (s : Machine) (destination base offset address : Nat) : Prop :=
  raw = ⟨0x79, destination, base, Int.ofNat offset, 0⟩ ∧
  address = s.registers base + offset ∧ offset < 32768 ∧ address + 8 ≤ 2^64 ∧
  address % 8 = 0 ∧ Certificate schema authority types (.load destination address)

def StoreCertificate (raw : Scalar.Instruction) (schema : Schema) (authority : Authority)
    (types : RegisterTypes) (s : Machine) (base source offset address : Nat) : Prop :=
  raw = ⟨0x7b, base, source, Int.ofNat offset, 0⟩ ∧
  address = s.registers base + offset ∧ offset < 32768 ∧ address + 8 ≤ 2^64 ∧
  address % 8 = 0 ∧ Certificate schema authority types (.store address source)

theorem certified_pointer_load (raw : Scalar.Instruction) (schema : Schema)
    (live : Nat → Nat → Prop) (authority : Authority) (types : RegisterTypes)
    (s : Machine) (destination base offset address tag : Nat)
    (certificate : LoadCertificate raw schema authority types s destination base offset address)
    (heap : HeapTyped schema live s.heap) (registers : RegistersTyped types live s.registers)
    (field : schema address = .pointer tag) :
    raw.opcode = 0x79 ∧ authority.readable address ∧
    HeapTyped schema live (tick (.load destination address) s).heap ∧
    RegistersTyped (nextTypes schema types (.load destination address)) live
      (tick (.load destination address) s).registers ∧
    live ((tick (.load destination address) s).registers destination) tag := by
  obtain ⟨shape, _, _, _, _, certified⟩ := certificate
  obtain ⟨memory, regs⟩ := step_typed schema live authority types _ s certified heap registers
  exact ⟨by simp [shape], certified, memory, regs, pointer_load schema live s destination address tag heap field⟩

theorem certified_pointer_store (raw : Scalar.Instruction) (schema : Schema)
    (live : Nat → Nat → Prop) (authority : Authority) (types : RegisterTypes)
    (s : Machine) (base source offset address tag : Nat)
    (certificate : StoreCertificate raw schema authority types s base source offset address)
    (heap : HeapTyped schema live s.heap) (registers : RegistersTyped types live s.registers)
    (field : schema address = .pointer tag) :
    raw.opcode = 0x7b ∧ authority.writable address ∧
    HeapTyped schema live (tick (.store address source) s).heap ∧
    live ((tick (.store address source) s).heap address) tag ∧
    ∀ other, other ≠ address → (tick (.store address source) s).heap other = s.heap other := by
  obtain ⟨shape, _, _, _, _, certified⟩ := certificate
  have memory := (step_typed schema live authority types _ s certified heap registers).1
  have stored := pointer_store schema live authority types s address source tag certified registers field
  refine ⟨by simp [shape], stored.1, memory, stored.2, ?_⟩
  intro other different
  simp [tick, put, different]

end Replacement.EBPFOS.TypedFields
