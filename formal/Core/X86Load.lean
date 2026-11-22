import Core.X86Control

namespace Replacement.X86Load
open X86Immediate

inductive Displacement where
  | byte (value : BitVec 8)
  | word (value : BitVec 32)
  deriving DecidableEq

def Displacement.value : Displacement → Word
  | .byte value => value.signExtend 64
  | .word value => value.signExtend 64

def Displacement.bytes : Displacement → List Bytes.Byte
  | .byte value => [value]
  | .word value => immediate value

def Displacement.mode : Displacement → Nat
  | .byte _ => 0x40
  | .word _ => 0x80

/-- The existing x86 displacement encoding chooses imm8 when signed-fit
holds, otherwise imm32. This is an encoder choice, not an admission check. -/
def Displacement.ofInt (offset : Int) : Displacement :=
  if -128 ≤ offset ∧ offset ≤ 127 then .byte (BitVec.ofInt 8 offset) else .word (BitVec.ofInt 32 offset)

theorem Displacement.ofInt_value (offset : Int) (lower : -(2^31) ≤ offset) (upper : offset < 2^31) :
    (Displacement.ofInt offset).value = BitVec.ofInt 64 offset := by
  unfold Displacement.ofInt
  split
  · rename_i short
    apply BitVec.eq_of_toInt_eq
    change ((BitVec.ofInt 8 offset).signExtend 64).toInt = (BitVec.ofInt 64 offset).toInt
    rw [BitVec.toInt_signExtend_of_le (by decide),
      BitVec.toInt_ofInt_eq_self (w := 8) (by decide) (by omega) (by omega),
      BitVec.toInt_ofInt_eq_self (w := 64) (by decide) (by omega) (by omega)]
  · apply BitVec.eq_of_toInt_eq
    change ((BitVec.ofInt 32 offset).signExtend 64).toInt = (BitVec.ofInt 64 offset).toInt
    rw [BitVec.toInt_signExtend_of_le (by decide),
      BitVec.toInt_ofInt_eq_self (w := 32) (by decide) (by omega) (by omega),
      BitVec.toInt_ofInt_eq_self (w := 64) (by decide) (by omega) (by omega)]

structure Instruction where
  target : Register
  base : Register
  offset : Displacement
  deriving DecidableEq

def extension (reg : Register) : Nat := if high reg then 1 else 0

def rex (instruction : Instruction) : Nat := 0x48 + extension instruction.base + 4 * extension instruction.target
def modrm (instruction : Instruction) : Nat :=
  instruction.offset.mode + 8 * low instruction.target + low instruction.base

/-- Base+disp addressing, including RSP/R12's no-index SIB. No RIP-relative,
scaled index, segment override, address-size override or probe load is implied. -/
def encodeOpcode (opcode : Bytes.Byte) (instruction : Instruction) : List Bytes.Byte :=
  [BitVec.ofNat 8 (rex instruction), opcode, BitVec.ofNat 8 (modrm instruction)] ++
    (if low instruction.base = 4 then [0x24] else []) ++ instruction.offset.bytes

abbrev encode := encodeOpcode 0x8b

def decodeOpcode (operation : Nat) (bytes : Nat → Bytes.Byte) : Option (Instruction × Nat) :=
  if header : (bytes 0).toNat = 0x48 ∨ (bytes 0).toNat = 0x49 ∨
      (bytes 0).toNat = 0x4c ∨ (bytes 0).toNat = 0x4d then
    if opcode : (bytes 1).toNat = operation ∧ 0x40 ≤ (bytes 2).toNat ∧ (bytes 2).toNat < 0xc0 then
      let baseBits := (bytes 2).toNat % 8
      let targetBits := ((bytes 2).toNat % 64) / 8
      let base := register (((bytes 0).toNat - 0x48) % 4) baseBits (by omega) (by omega)
      let target := register (((bytes 0).toNat - 0x48) / 4) targetBits (by omega) (by omega)
      let start := if baseBits = 4 then 4 else 3
      if baseBits ≠ 4 ∨ (bytes 3).toNat = 0x24 then
        if (bytes 2).toNat < 0x80 then some (⟨target, base, .byte (bytes start)⟩, start + 1)
        else some (⟨target, base, .word (Bytes.read bytes start)⟩, start + 4)
      else none
    else none
  else none

abbrev decode := decodeOpcode 0x8b

def address (s : Machine) (instruction : Instruction) : Word :=
  s.registers instruction.base + instruction.offset.value

/-- Fault-free snapshot LOAD semantics. Address formation uses PRE-state
registers even when destination aliases the base. The existing eight-byte
reader is reused; this is not a replacement for physical shared-memory TSO. -/
def execute (instruction : Instruction) (length : Nat) (s : Machine) : Machine :=
  {s with
    pc := s.pc + BitVec.ofNat 64 length
    registers := put s.registers instruction.target (X86Control.readWord s.memory (address s instruction))}

def tick (s : Machine) : Option Machine := do
  let (instruction, length) ← decode (X86Immediate.code s)
  some (execute instruction length s)

def Fetched (s : Machine) (instruction : Instruction) : Prop :=
  ∀ index, index < (encode instruction).length → X86Immediate.code s index = (encode instruction)[index]!

theorem encoding_length (instruction : Instruction) :
    4 ≤ (encode instruction).length ∧ (encode instruction).length ≤ 8 := by
  cases instruction with
  | mk target base offset =>
    cases offset <;> by_cases sib : low base = 4 <;> simp [encode, encodeOpcode, sib, Displacement.bytes, immediate]

theorem opcode_length (opcode : Bytes.Byte) (instruction : Instruction) :
    (encodeOpcode opcode instruction).length = (encode instruction).length := by simp [encode, encodeOpcode]

theorem register_encoding (instruction : Instruction) :
    (rex instruction = 0x48 ∨ rex instruction = 0x49 ∨ rex instruction = 0x4c ∨ rex instruction = 0x4d) ∧
      (rex instruction - 0x48) % 4 = extension instruction.base ∧
      (rex instruction - 0x48) / 4 = extension instruction.target ∧
      register (extension instruction.base) (low instruction.base) (register_parts instruction.base).1
        (by unfold extension; split <;> decide) = instruction.base ∧
      register (extension instruction.target) (low instruction.target) (register_parts instruction.target).1
        (by unfold extension; split <;> decide) = instruction.target := by
  have base := register_parts instruction.base
  have target := register_parts instruction.target
  refine ⟨?_, ?_, ?_, ?_, ?_⟩
  · cases hb : high instruction.base <;> cases ht : high instruction.target <;> simp [rex, extension, hb, ht]
  · cases hb : high instruction.base <;> cases ht : high instruction.target <;> simp [rex, extension, hb, ht]
  · cases hb : high instruction.base <;> cases ht : high instruction.target <;> simp [rex, extension, hb, ht]
  · apply Fin.ext; exact base.2
  · apply Fin.ext; exact target.2

theorem modrm_encoding (instruction : Instruction) :
    0x40 ≤ modrm instruction ∧ modrm instruction < 0xc0 ∧
      modrm instruction % 8 = low instruction.base ∧
      (modrm instruction % 64) / 8 = low instruction.target := by
  have base := (register_parts instruction.base).1
  have target := (register_parts instruction.target).1
  cases instruction with
  | mk targetReg baseReg offset =>
    cases offset <;> simp only [modrm, Displacement.mode] <;> dsimp only at base target <;> omega

theorem decode_opcode_encoded (opcode : Bytes.Byte) (instruction : Instruction) (bytes : Nat → Bytes.Byte)
    (fetched : ∀ index, index < (encodeOpcode opcode instruction).length → bytes index = (encodeOpcode opcode instruction)[index]!) :
    decodeOpcode opcode.toNat bytes = some (instruction, (encodeOpcode opcode instruction).length) := by
  have reg := register_encoding instruction
  have mode := modrm_encoding instruction
  have rexBound : rex instruction < 256 := by rcases reg.1 with h | h | h | h <;> omega
  have rexVal : (BitVec.ofNat 8 (rex instruction)).toNat = rex instruction := by
    simp [BitVec.toNat_ofNat, Nat.mod_eq_of_lt rexBound]
  have modVal : (BitVec.ofNat 8 (modrm instruction)).toNat = modrm instruction := by
    simp [BitVec.toNat_ofNat, Nat.mod_eq_of_lt (by omega : modrm instruction < 256)]
  have bound : 4 ≤ (encodeOpcode opcode instruction).length := by rw [opcode_length]; exact (encoding_length instruction).1
  have f0 := fetched 0 (by omega)
  have f1 := fetched 1 (by omega)
  have f2 := fetched 2 (by omega)
  simp only [encodeOpcode, List.cons_append, List.nil_append,
    List.getElem!_cons_zero, List.getElem!_cons_succ] at f0 f1 f2
  cases instruction with
  | mk target base offset =>
    cases offset with
    | byte value =>
      have short : modrm ⟨target, base, .byte value⟩ < 0x80 := by
        have one := (register_parts target).1
        have two := (register_parts base).1
        simp only [modrm, Displacement.mode]; omega
      by_cases sib : low base = 4
      · have f3 := fetched 3 (by simp [encodeOpcode, sib, Displacement.bytes])
        have f4 := fetched 4 (by simp [encodeOpcode, sib, Displacement.bytes])
        have baseSame := reg.2.2.2.1
        simp only [sib] at baseSame
        simp only [encodeOpcode, sib, ite_true, List.cons_append, List.nil_append, Displacement.bytes,
          List.getElem!_cons_zero, List.getElem!_cons_succ] at f3 f4
        simp [decodeOpcode, f0, f1, f2, f3, f4, rexVal, modVal, reg.1, reg.2.1, reg.2.2.1,
          reg.2.2.2.1, reg.2.2.2.2, mode.1, mode.2.1, mode.2.2.1, mode.2.2.2, short,
          sib, baseSame, encodeOpcode, Displacement.bytes]
      · have f3 := fetched 3 (by simp [encodeOpcode, sib, Displacement.bytes])
        simp only [encodeOpcode, sib, ite_false, List.cons_append, List.nil_append, Displacement.bytes,
          List.getElem!_cons_zero, List.getElem!_cons_succ] at f3
        simp [decodeOpcode, f0, f1, f2, f3, rexVal, modVal, reg.1, reg.2.1, reg.2.2.1,
          reg.2.2.2.1, reg.2.2.2.2, mode.1, mode.2.1, mode.2.2.1, mode.2.2.2, short,
          sib, encodeOpcode, Displacement.bytes]
    | word value =>
      have long : ¬modrm ⟨target, base, .word value⟩ < 0x80 := by
        simp only [modrm, Displacement.mode]; omega
      by_cases sib : low base = 4
      · have f3 := fetched 3 (by simp [encodeOpcode, sib, Displacement.bytes, immediate])
        have f4 := fetched 4 (by simp [encodeOpcode, sib, Displacement.bytes, immediate])
        have f5 := fetched 5 (by simp [encodeOpcode, sib, Displacement.bytes, immediate])
        have f6 := fetched 6 (by simp [encodeOpcode, sib, Displacement.bytes, immediate])
        have f7 := fetched 7 (by simp [encodeOpcode, sib, Displacement.bytes, immediate])
        have baseSame := reg.2.2.2.1
        simp only [sib] at baseSame
        simp only [encodeOpcode, sib, ite_true, List.cons_append, List.nil_append, Displacement.bytes,
          immediate, List.getElem!_cons_zero, List.getElem!_cons_succ] at f3 f4 f5 f6 f7
        simp [decodeOpcode, f0, f1, f2, f3, f4, f5, f6, f7, rexVal, modVal, reg.1, reg.2.1, reg.2.2.1,
          reg.2.2.2.1, reg.2.2.2.2, mode.1, mode.2.1, mode.2.2.1, mode.2.2.2, long, sib,
          baseSame, Bytes.read, Bytes.readNat, immediate_read, encodeOpcode, Displacement.bytes, immediate]
      · have f3 := fetched 3 (by simp [encodeOpcode, sib, Displacement.bytes, immediate])
        have f4 := fetched 4 (by simp [encodeOpcode, sib, Displacement.bytes, immediate])
        have f5 := fetched 5 (by simp [encodeOpcode, sib, Displacement.bytes, immediate])
        have f6 := fetched 6 (by simp [encodeOpcode, sib, Displacement.bytes, immediate])
        simp only [encodeOpcode, sib, ite_false, List.cons_append, List.nil_append, Displacement.bytes,
          immediate, List.getElem!_cons_zero, List.getElem!_cons_succ] at f3 f4 f5 f6
        simp [decodeOpcode, f0, f1, f2, f3, f4, f5, f6, rexVal, modVal, reg.1, reg.2.1, reg.2.2.1,
          reg.2.2.2.1, reg.2.2.2.2, mode.1, mode.2.1, mode.2.2.1, mode.2.2.2, long, sib,
          Bytes.read, Bytes.readNat, immediate_read, encodeOpcode, Displacement.bytes, immediate]

theorem decode_encoded (instruction : Instruction) (bytes : Nat → Bytes.Byte)
    (fetched : ∀ index, index < (encode instruction).length → bytes index = (encode instruction)[index]!) :
    decode bytes = some (instruction, (encode instruction).length) := decode_opcode_encoded 0x8b instruction bytes fetched

theorem fetched_tick (s : Machine) (instruction : Instruction) (fetched : Fetched s instruction) :
    tick s = some (execute instruction (encode instruction).length s) := by
  simp [tick, decode_encoded instruction (X86Immediate.code s) fetched]

theorem fetched_result {s u : Machine} {instruction : Instruction}
    (fetched : Fetched s instruction) (actual : tick s = some u) :
    u = execute instruction (encode instruction).length s :=
  Option.some.inj (actual.symm.trans (fetched_tick s instruction fetched))

theorem execute_effects (s : Machine) (instruction : Instruction) (length : Nat) :
    let next := execute instruction length s
    next.registers instruction.target = X86Control.readWord s.memory (address s instruction) ∧
      next.pc = s.pc + BitVec.ofNat 64 length ∧ next.memory = s.memory ∧ next.flags = s.flags ∧
      ∀ other, other ≠ instruction.target → next.registers other = s.registers other := by
  refine ⟨?_, rfl, rfl, rfl, ?_⟩
  · simp [execute, put]
  · intro other different; simp [execute, put, different]

theorem aliased_base (s : Machine) (base : Register) (offset : Displacement) (length : Nat) :
    (execute ⟨base, base, offset⟩ length s).registers base =
      X86Control.readWord s.memory (s.registers base + offset.value) := by simp [execute, address, put]

inductive Step : Machine → Option Nat → Machine → Prop where
  | load (s : Machine) (instruction : Instruction) (fetched : Fetched s instruction) :
      Step s none (execute instruction (encode instruction).length s)
  | previous {s u event} (actual : X86Control.NativeStep s event u) : Step s event u

theorem previous_execution {s u trace} (actual : Execution X86Control.NativeStep s trace u) :
    Execution Step s trace u := by
  induction actual with
  | nil => exact .nil _
  | cons first rest ih => exact .cons (.previous first) ih

def run : List Instruction → Machine → Machine
  | [], s => s
  | instruction :: rest, s => run rest (execute instruction (encode instruction).length s)

def ProgramFetched : List Instruction → Machine → Prop
  | [], _ => True
  | instruction :: rest, s => Fetched s instruction ∧ ProgramFetched rest (execute instruction (encode instruction).length s)

theorem fetched_execution (program : List Instruction) (s : Machine) (fetched : ProgramFetched program s) :
    Execution Step s [] (run program s) := by
  induction program generalizing s with
  | nil => exact .nil _
  | cons instruction rest ih => exact .cons (.load s instruction fetched.1) (ih _ fetched.2)

theorem run_memory_flags (program : List Instruction) (s : Machine) :
    (run program s).memory = s.memory ∧ (run program s).flags = s.flags := by
  induction program generalizing s with
  | nil => exact ⟨rfl, rfl⟩
  | cons instruction rest ih => exact ih (execute instruction (encode instruction).length s)

abbrev Slot := Register × Displacement

def loads (frame : Register) (slots : List Slot) : List Instruction :=
  slots.map (fun slot => ⟨slot.1, frame, slot.2⟩)

def restore (frame : Register) (slots : List Slot) (s : Machine) : Machine := run (loads frame slots) s

/-- The saved relation refers to INITIAL bytes at actual base+signed-offset
addresses. It does not assert a final restored state or native ownership. -/
def Saved (memory : Bytes.Memory) (base : Word) (expected : Register → Word) (slots : List Slot) : Prop :=
  ∀ slot, slot ∈ slots → X86Control.readWord memory (base + slot.2.value) = expected slot.1

theorem restore_registers (frame : Register) (slots : List Slot) (s : Machine) (expected : Register → Word)
    (notFrame : frame ∉ slots.map Prod.fst) (saved : Saved s.memory (s.registers frame) expected slots) :
    (restore frame slots s).registers frame = s.registers frame ∧
      (∀ target, target ∈ slots.map Prod.fst → (restore frame slots s).registers target = expected target) ∧
      (∀ other, other ∉ slots.map Prod.fst → (restore frame slots s).registers other = s.registers other) := by
  induction slots generalizing s with
  | nil => simp [restore, loads, run]
  | cons slot rest ih =>
    have separate : frame ≠ slot.1 := by intro equal; exact notFrame (by simp [equal])
    have tail : frame ∉ rest.map Prod.fst := fun member => notFrame (by simp [member])
    let instruction : Instruction := ⟨slot.1, frame, slot.2⟩
    let next := execute instruction (encode instruction).length s
    have effects := execute_effects s instruction (encode instruction).length
    have frameSame : next.registers frame = s.registers frame := effects.2.2.2.2 frame separate
    have savedTail : Saved next.memory (next.registers frame) expected rest := by
      rw [frameSame]
      intro item member
      exact saved item (List.mem_cons_of_mem _ member)
    have result := ih next tail savedTail
    change (restore frame rest next).registers frame = _ ∧ _ ∧ _
    refine ⟨result.1.trans frameSame, ?_, ?_⟩
    · intro target member
      simp only [List.map_cons, List.mem_cons] at member
      rcases member with equal | later
      · subst target
        by_cases again : slot.1 ∈ rest.map Prod.fst
        · exact result.2.1 _ again
        · exact (result.2.2 _ again).trans (effects.1.trans (saved slot (by simp)))
      · exact result.2.1 target later
    · intro other outside
      have notHead : other ≠ slot.1 := by intro equal; exact outside (by simp [equal])
      have notTail : other ∉ rest.map Prod.fst := fun member => outside (by simp [member])
      exact (result.2.2 other notTail).trans (effects.2.2.2.2 other notHead)

end Replacement.X86Load
