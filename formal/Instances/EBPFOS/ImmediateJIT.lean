import Core.X86Immediate
import Instances.EBPFOS.Scalar

namespace Replacement.EBPFOS.ImmediateJIT
open X86Immediate

/-- The ordinary BPF R0..R10 mapping in c642's x86 JIT, including R8 and
R13..R15. Native-argument aliases and temporary registers are not BPF R0..R10. -/
def registerMap (bpf : Fin 11) : Register :=
  ⟨match bpf.val with
    | 0 => 0 | 1 => 7 | 2 => 6 | 3 => 2 | 4 => 1 | 5 => 8
    | 6 => 3 | 7 => 13 | 8 => 14 | 9 => 15 | _ => 5,
    by split <;> decide⟩

/-- Source-level transcription of emit_mov_imm32's three branches.
Binding the running image's bytes to this transcription remains explicit. -/
def emittedInstruction (signPropagate : Bool) (target : Register) (word : BitVec 32) : Instruction :=
  if signPropagate && word.msb then .movSign32 target word
  else if word = 0#32 then .xorSelf32 target
  else .mov32 target word

def emittedBytes (wide : Bool) (bpf : Fin 11) (word : BitVec 32) : List Bytes.Byte :=
  encode (emittedInstruction wide (registerMap bpf) word)

theorem register_map_injective : ∀ one two, registerMap one = registerMap two → one = two := by decide

theorem register_map_not_rsp : ∀ bpf, registerMap bpf ≠ X86Control.rsp := by decide

theorem emitted_destination (wide : Bool) (target : Register) (word : BitVec 32) :
    destination (emittedInstruction wide target word) = target := by
  by_cases signed : (wide && word.msb) = true
  · simp [emittedInstruction, signed, destination]
  · by_cases zero : word = 0#32 <;> simp [emittedInstruction, signed, zero, destination]

theorem emitted_value (wide : Bool) (target : Register) (word : BitVec 32) :
    value (emittedInstruction wide target word) =
      if wide then word.signExtend 64 else word.zeroExtend 64 := by
  cases wide with
  | false =>
    by_cases zero : word = 0#32
    · subst word; simp [emittedInstruction, value]
    · simp [emittedInstruction, zero, X86Immediate.value]
  | true =>
    cases signed : word.msb with
    | true => simp [emittedInstruction, signed, X86Immediate.value]
    | false =>
      rw [BitVec.signExtend_eq_setWidth_of_msb_false signed]
      by_cases zero : word = 0#32
      · subst word; simp [emittedInstruction, value]
      · simp [emittedInstruction, signed, zero, X86Immediate.value]

theorem emitted_tick (wide : Bool) (bpf : Fin 11) (word : BitVec 32) (s : Machine) (auxiliary : Bool)
    (fetched : Fetched s (emittedInstruction wide (registerMap bpf) word)) :
    tick auxiliary s = some (X86Immediate.execute (emittedInstruction wide (registerMap bpf) word)
      (emittedBytes wide bpf word).length auxiliary s) := fetched_tick _ _ _ fetched

theorem emitted_effects {wide : Bool} {bpf : Fin 11} {word : BitVec 32} {s u : Machine} {auxiliary : Bool}
    (fetched : Fetched s (emittedInstruction wide (registerMap bpf) word))
    (actual : tick auxiliary s = some u) :
    u.registers (registerMap bpf) = (if wide then word.signExtend 64 else word.zeroExtend 64) ∧
      u.memory = s.memory ∧ u.pc = s.pc + BitVec.ofNat 64 (emittedBytes wide bpf word).length ∧
      ∀ other, other ≠ bpf → u.registers (registerMap other) = s.registers (registerMap other) := by
  rw [fetched_result fetched actual]
  have effects := execute_effects s (emittedInstruction wide (registerMap bpf) word)
    (emittedBytes wide bpf word).length auxiliary
  refine ⟨?_, effects.2.1, effects.1, ?_⟩
  · simpa only [emitted_destination, emitted_value] using effects.2.2.1
  · intro other different
    apply effects.2.2.2
    rw [emitted_destination]
    exact fun equal => different (register_map_injective _ _ equal)

/-- MOV preserves all modeled flags. The zero optimization sets CF/OF/SF=0,
ZF/PF=1, leaves other bits alone, and admits either AF. -/
theorem emitted_flags {wide : Bool} {bpf : Fin 11} {word : BitVec 32} {s u : Machine} {auxiliary : Bool}
    (fetched : Fetched s (emittedInstruction wide (registerMap bpf) word))
    (actual : tick auxiliary s = some u) :
    u.flags = if word = 0#32 then xorFlags s.flags auxiliary else s.flags := by
  rw [fetched_result fetched actual, execute_flags]
  by_cases zero : word = 0#32
  · subst word
    simp [emittedInstruction, xorFlags]
  · by_cases signed : (wide && word.msb) = true
    · simp [emittedInstruction, signed, zero]
    · simp [emittedInstruction, signed, zero]

theorem bounded_immediate (wide : Bool) (value : Nat)
    (bounded : value < if wide then 2^31 else 2^32) :
    (if wide then (BitVec.ofNat 32 value).signExtend 64 else (BitVec.ofNat 32 value).zeroExtend 64) =
      BitVec.ofNat 64 value := by
  cases wide with
  | false =>
    apply BitVec.eq_of_toNat_eq
    simp only [Bool.false_eq_true, ite_false] at *
    have larger : value < 2^64 := by omega
    simp [BitVec.toNat_setWidth, BitVec.toNat_ofNat, Nat.mod_eq_of_lt bounded, Nat.mod_eq_of_lt larger]
  | true =>
    simp only [ite_true] at bounded
    have small : value < 2^32 := by omega
    have larger : value < 2^64 := by omega
    have sign : (BitVec.ofNat 32 value).msb = false := by
      apply BitVec.msb_eq_false_iff_two_mul_lt.mpr
      simp only [BitVec.toNat_ofNat, Nat.mod_eq_of_lt small]
      omega
    simp only [ite_true, BitVec.signExtend_eq_setWidth_of_msb_false sign]
    apply BitVec.eq_of_toNat_eq
    simp [BitVec.toNat_setWidth, BitVec.toNat_ofNat, Nat.mod_eq_of_lt small, Nat.mod_eq_of_lt larger]

/-- This discharges the MOV half of the old scalar bridge using ACTUAL fetched
bytes and native register effects. Heap projection is arbitrary because this
instruction changes no byte. EXIT's cleanup/return is not assumed or modeled here. -/
theorem scalar_move_refines (wide : Bool) (value : Nat) (s : Machine) (auxiliary : Bool)
    (heapView : Bytes.Memory → Heap) (bounded : value < if wide then 2^31 else 2^32)
    (fetched : Fetched s (emittedInstruction wide (registerMap ⟨0, by decide⟩) (BitVec.ofNat 32 value))) :
    ∃ u, tick auxiliary s = some u ∧ u.registers (registerMap ⟨0, by decide⟩) = BitVec.ofNat 64 value ∧
      heapView u.memory = heapView s.memory ∧
      Scalar.Step (Scalar.returnCode wide value)
        ⟨0, s.registers (registerMap ⟨0, by decide⟩), heapView s.memory, false⟩ none
        ⟨1, u.registers (registerMap ⟨0, by decide⟩), heapView u.memory, false⟩ := by
  let u := X86Immediate.execute (emittedInstruction wide (registerMap ⟨0, by decide⟩) (BitVec.ofNat 32 value))
    (emittedBytes wide ⟨0, by decide⟩ (BitVec.ofNat 32 value)).length auxiliary s
  have actual : tick auxiliary s = some u := emitted_tick wide ⟨0, by decide⟩ _ s auxiliary fetched
  have effects := emitted_effects fetched actual
  have result := effects.1.trans (bounded_immediate wide value bounded)
  refine ⟨u, actual, result, congrArg heapView effects.2.1, ?_⟩
  rw [result, effects.2.1]
  cases wide <;> simp only [Bool.false_eq_true, ite_false, ite_true] at bounded
  all_goals simp [Scalar.Step, Scalar.tick, Scalar.returnCode, Scalar.move, Scalar.exit, bounded]

theorem scalar_move_actual (wide : Bool) (value : Nat) {s u : Machine} {auxiliary : Bool}
    (heapView : Bytes.Memory → Heap) (bounded : value < if wide then 2^31 else 2^32)
    (fetched : Fetched s (emittedInstruction wide (registerMap ⟨0, by decide⟩) (BitVec.ofNat 32 value)))
    (actual : tick auxiliary s = some u) :
    Scalar.Step (Scalar.returnCode wide value)
      ⟨0, s.registers (registerMap ⟨0, by decide⟩), heapView s.memory, false⟩ none
      ⟨1, u.registers (registerMap ⟨0, by decide⟩), heapView u.memory, false⟩ := by
  obtain ⟨next, executed, _, _, modeled⟩ := scalar_move_refines wide value s auxiliary heapView bounded fetched
  have equal : u = next := Option.some.inj (actual.symm.trans executed)
  exact equal.symm ▸ modeled

end Replacement.EBPFOS.ImmediateJIT
