import Core.TypedFields
import Instances.EBPFOS.Scalar
import Core.X86Load
import Instances.EBPFOS.ImmediateJIT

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

/-- The original aligned word contract with the full signed bpf_insn.off.
The finite cell supplies alignment/extent; source pointer provenance, live
types and actual compiler/verifier correspondence remain separate evidence.
Address arithmetic is the original modular 64-bit register arithmetic. -/
def SignedLoadCertificate (raw : Scalar.Instruction) (schema : Schema) (authority : Authority)
    (types : RegisterTypes) (s : Machine) (destination base : Nat) (offset : BitVec 16) (cell : NativeCells.Cell) : Prop :=
  raw = ⟨0x79, destination, base, offset.toInt, 0⟩ ∧
  BitVec.ofNat 64 (s.registers base) + offset.signExtend 64 = NativeCells.address cell ∧
  Certificate schema authority types (.load destination (NativeCells.address cell).toNat)

def SignedStoreCertificate (raw : Scalar.Instruction) (schema : Schema) (authority : Authority)
    (types : RegisterTypes) (s : Machine) (base source : Nat) (offset : BitVec 16) (cell : NativeCells.Cell) : Prop :=
  raw = ⟨0x7b, base, source, offset.toInt, 0⟩ ∧
  BitVec.ofNat 64 (s.registers base) + offset.signExtend 64 = NativeCells.address cell ∧
  Certificate schema authority types (.store (NativeCells.address cell).toNat source)

theorem signed_load_encodable (target base : Fin 11) (offset : BitVec 16) :
    Scalar.Encodable ⟨0x79, target.val, base.val, offset.toInt, 0⟩ := by
  have lower := BitVec.le_toInt offset
  have upper := BitVec.toInt_lt (x := offset)
  have targetBound := target.isLt
  have baseBound := base.isLt
  change 0x79 < 256 ∧ target.val < 16 ∧ base.val < 16 ∧ -32768 ≤ offset.toInt ∧ offset.toInt < 32768 ∧ 0 < 2^32
  omega

theorem signed_store_encodable (source base : Fin 11) (offset : BitVec 16) :
    Scalar.Encodable ⟨0x7b, base.val, source.val, offset.toInt, 0⟩ := by
  have lower := BitVec.le_toInt offset
  have upper := BitVec.toInt_lt (x := offset)
  have sourceBound := source.isLt
  have baseBound := base.isLt
  change 0x7b < 256 ∧ base.val < 16 ∧ source.val < 16 ∧ -32768 ≤ offset.toInt ∧ offset.toInt < 32768 ∧ 0 < 2^32
  omega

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

/-- A finite-register snapshot view, not a bijection between unbounded model
IDs and native addresses. Only R0..R10 use the proved source register map. -/
def nativeRegisters (s : X86Immediate.Machine) (register : Nat) : Nat :=
  if valid : register < 11 then (s.registers (ImmediateJIT.registerMap ⟨register, valid⟩)).toNat else 0

def nativeHeap (memory : Bytes.Memory) (address : Nat) : Nat :=
  (X86Control.readWord memory (BitVec.ofNat 64 address)).toNat

def nativeView (s : X86Immediate.Machine) : Machine := ⟨nativeHeap s.memory, nativeRegisters s⟩

/-- Actual decoded native LOAD corresponds to the resolved typed-field LOAD.
This is a snapshot word/byte correspondence, not a physical TSO or alias proof. -/
theorem native_load_step (target base : Fin 11) (offset : X86Load.Displacement)
    {s u : X86Immediate.Machine}
    (fetched : X86Load.Fetched s ⟨ImmediateJIT.registerMap target, ImmediateJIT.registerMap base, offset⟩)
    (actual : X86Load.tick s = some u) :
    nativeView u = tick (.load target.val
      (X86Load.address s ⟨ImmediateJIT.registerMap target, ImmediateJIT.registerMap base, offset⟩).toNat) (nativeView s) := by
  rw [X86Load.fetched_result fetched actual]
  apply congrArg (Machine.mk (nativeHeap s.memory))
  funext register
  by_cases same : register = target.val
  · subst register
    simp [nativeView, nativeRegisters, nativeHeap, tick, X86Load.execute,
      target.isLt, put, BitVec.ofNat_toNat]
  · by_cases valid : register < 11
    · have different : ImmediateJIT.registerMap ⟨register, valid⟩ ≠ ImmediateJIT.registerMap target := by
        intro equal
        have original := ImmediateJIT.register_map_injective _ _ equal
        exact same (congrArg Fin.val original)
      simp [nativeView, nativeRegisters, tick, X86Load.execute, valid, different, put, same]
    · simp [nativeView, nativeRegisters, tick, X86Load.execute, valid, put, same]

theorem native_effective_address (target : X86Immediate.Register) (base : Fin 11)
    (offset : X86Load.Displacement) (s : X86Immediate.Machine) (displacement address : Nat)
    (resolved : address = (nativeView s).registers base.val + displacement)
    (small : displacement < 2^64) (bounded : address < 2^64)
    (meaning : offset.value = BitVec.ofNat 64 displacement) :
    (X86Load.address s ⟨target, ImmediateJIT.registerMap base, offset⟩).toNat = address := by
  have baseBits : (nativeView s).registers base.val = (s.registers (ImmediateJIT.registerMap base)).toNat := by
    simp [nativeView, nativeRegisters, base.isLt]
  rw [baseBits] at resolved
  simp only [X86Load.address, meaning, BitVec.toNat_add, BitVec.toNat_ofNat, Nat.mod_eq_of_lt small]
  rw [← resolved]
  exact Nat.mod_eq_of_lt bounded

theorem native_load_address (raw : Scalar.Instruction) (schema : Schema) (authority : Authority)
    (types : RegisterTypes) (target base : Fin 11) (offset : X86Load.Displacement) (s : X86Immediate.Machine)
    (displacement : Nat) (address : Nat)
    (certificate : LoadCertificate raw schema authority types (nativeView s) target.val base.val displacement address)
    (meaning : offset.value = BitVec.ofNat 64 displacement) :
    (X86Load.address s ⟨ImmediateJIT.registerMap target, ImmediateJIT.registerMap base, offset⟩).toNat = address :=
  native_effective_address (ImmediateJIT.registerMap target) base offset s displacement address certificate.2.1
    (by have := certificate.2.2.1; omega) (by have := certificate.2.2.2.1; omega) meaning

/-- The original aligned raw BPF pointer-load certificate now has a native
fetched-byte/register-effect witness. Authority, typed/live snapshot memory,
source register and displacement binding remain explicit, never runtime tests. -/
theorem certified_native_pointer_load (raw : Scalar.Instruction) (schema : Schema)
    (live : Nat → Nat → Prop) (authority : Authority) (types : RegisterTypes)
    (target base : Fin 11) (offset : X86Load.Displacement) {s u : X86Immediate.Machine}
    (displacement address tag : Nat)
    (certificate : LoadCertificate raw schema authority types (nativeView s) target.val base.val displacement address)
    (meaning : offset.value = BitVec.ofNat 64 displacement)
    (heap : HeapTyped schema live (nativeView s).heap)
    (registers : RegistersTyped types live (nativeView s).registers) (field : schema address = .pointer tag)
    (fetched : X86Load.Fetched s ⟨ImmediateJIT.registerMap target, ImmediateJIT.registerMap base, offset⟩)
    (actual : X86Load.tick s = some u) :
    raw.opcode = 0x79 ∧ authority.readable address ∧ HeapTyped schema live (nativeView u).heap ∧
      RegistersTyped (nextTypes schema types (.load target.val address)) live (nativeView u).registers ∧
      live (u.registers (ImmediateJIT.registerMap target)).toNat tag := by
  have resolved := native_load_address raw schema authority types target base offset s displacement address certificate meaning
  have step := native_load_step target base offset fetched actual
  rw [resolved] at step
  have typed := certified_pointer_load raw schema live authority types (nativeView s)
    target.val base.val displacement address tag certificate heap registers field
  refine ⟨typed.1, typed.2.1, ?_, ?_, ?_⟩
  · rw [step]; exact typed.2.2.1
  · rw [step]; exact typed.2.2.2.1
  · have result := typed.2.2.2.2
    rw [← step] at result
    simpa [nativeView, nativeRegisters, target.isLt] using result

end Replacement.EBPFOS.TypedFields
