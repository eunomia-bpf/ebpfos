import Core.X86Immediate

namespace Replacement.X86Control
open X86Immediate

def rsp : Register := ⟨4, by decide⟩
def rbp : Register := ⟨5, by decide⟩
def rax : Register := ⟨0, by decide⟩

/-- Two existing little-endian four-byte reads form a finite eight-byte word.
Each address addition is modulo64; native mapping/fault freedom is external. -/
def readWord (memory : Bytes.Memory) (address : Word) : Word :=
  let bytes := fun offset => memory (address + BitVec.ofNat 64 offset).toNat
  (Bytes.read bytes 0).zeroExtend 64 ||| ((Bytes.read bytes 4).zeroExtend 64 <<< 32)

/-- Direct near CALL shares the existing rel32 byte extractor. Its implicit
stack STORE is modeled in the original physical X86Store.Step, rather than
the memory-preserving snapshot control class below. -/
def callBytes (offset : BitVec 32) : List Bytes.Byte := [0xe8] ++ immediate offset

def decodeCall (bytes : Nat → Bytes.Byte) : Option (BitVec 32) :=
  if (bytes 0).toNat = 0xe8 then some (Bytes.read bytes 1) else none

def FetchedCall (s : Machine) (offset : BitVec 32) : Prop :=
  ∀ index, index < 5 → X86Immediate.code s index = (callBytes offset)[index]!

theorem call_length (offset : BitVec 32) : (callBytes offset).length = 5 := rfl

theorem call_decoded (s : Machine) (offset : BitVec 32) (fetched : FetchedCall s offset) :
    decodeCall (X86Immediate.code s) = some offset := by
  have f0 := fetched 0 (by decide)
  have f1 := fetched 1 (by decide)
  have f2 := fetched 2 (by decide)
  have f3 := fetched 3 (by decide)
  have f4 := fetched 4 (by decide)
  simp only [callBytes, immediate, List.cons_append, List.nil_append,
    List.getElem!_cons_zero, List.getElem!_cons_succ] at f0 f1 f2 f3 f4
  simp [decodeCall, f0, f1, f2, f3, f4, Bytes.read, Bytes.readNat, immediate_read]

inductive Instruction where
  | pop (target : Register)
  | leave
  | ret
  | jump32 (displacement : BitVec 32)
  | copy (destination source : Register)
  deriving DecidableEq

def copyRex (destination source : Register) : Nat :=
  0x48 + (if high source then 4 else 0) + (if high destination then 1 else 0)

def encode : Instruction → List Bytes.Byte
  | .pop target => (if high target then [0x41] else []) ++ [BitVec.ofNat 8 (0x58 + low target)]
  | .leave => [0xc9]
  | .ret => [0xc3]
  | .jump32 offset => [0xe9] ++ immediate offset
  | .copy destination source =>
      [BitVec.ofNat 8 (copyRex destination source), 0x89,
        BitVec.ofNat 8 (0xc0 + 8 * low source + low destination)]

def decodeCopy (bytes : Nat → Bytes.Byte) : Option (Instruction × Nat) :=
  if form : 0x48 ≤ (bytes 0).toNat ∧ (bytes 0).toNat < 0x50 ∧
      (bytes 1).toNat = 0x89 ∧ 0xc0 ≤ (bytes 2).toNat then
    some (.copy
      (register (((bytes 0).toNat - 0x48) % 2) ((bytes 2).toNat % 8) (by omega) (by omega))
      (register (((bytes 0).toNat - 0x48) / 4) (((bytes 2).toNat - 0xc0) / 8)
        (by have := (bytes 2).isLt; omega) (by omega)), 3)
  else none

def decodePop (bytes : Nat → Bytes.Byte) (start extension : Nat) (extended : extension ≤ 1) :
    Option (Instruction × Nat) :=
  if opcode : 0x58 ≤ (bytes start).toNat ∧ (bytes start).toNat < 0x60 then
    some (.pop (register extension ((bytes start).toNat - 0x58) (by omega) extended), start + 1)
  else none

def decode (bytes : Nat → Bytes.Byte) : Option (Instruction × Nat) :=
  if (bytes 0).toNat = 0xc9 then some (.leave, 1)
  else if (bytes 0).toNat = 0xc3 then some (.ret, 1)
  else if (bytes 0).toNat = 0xe9 then some (.jump32 (Bytes.read bytes 1), 5)
  else if (bytes 0).toNat = 0x41 then decodePop bytes 1 1 (by decide)
  else if 0x48 ≤ (bytes 0).toNat ∧ (bytes 0).toNat < 0x50 then decodeCopy bytes
  else decodePop bytes 0 0 (by decide)

/-- POP RSP writes the loaded word last, after the implicit stack increment.
LEAVE reads the old frame pointer; RET reads the actual memory return address.
Flags and all memory remain unchanged in this fault-free fragment semantics. -/
def execute (instruction : Instruction) (length : Nat) (s : Machine) : Machine :=
  match instruction with
  | .pop target =>
      {s with
        pc := s.pc + BitVec.ofNat 64 length
        registers := put (put s.registers rsp (s.registers rsp + 8)) target (readWord s.memory (s.registers rsp))}
  | .leave =>
      {s with
        pc := s.pc + BitVec.ofNat 64 length
        registers := put (put s.registers rsp (s.registers rbp + 8)) rbp (readWord s.memory (s.registers rbp))}
  | .ret =>
      {s with
        pc := readWord s.memory (s.registers rsp)
        registers := put s.registers rsp (s.registers rsp + 8)}
  | .jump32 offset => {s with pc := s.pc + BitVec.ofNat 64 length + offset.signExtend 64}
  | .copy destination source =>
      {s with pc := s.pc + BitVec.ofNat 64 length, registers := put s.registers destination (s.registers source)}

def tick (s : Machine) : Option Machine := do
  let (instruction, length) ← decode (X86Immediate.code s)
  some (execute instruction length s)

def Fetched (s : Machine) (instruction : Instruction) : Prop :=
  ∀ index, index < (encode instruction).length →
    X86Immediate.code s index = (encode instruction)[index]!

theorem encoding_length (instruction : Instruction) :
    1 ≤ (encode instruction).length ∧ (encode instruction).length ≤ 5 := by
  cases instruction with
  | pop target => cases upper : high target <;> simp [encode, upper]
  | leave => decide
  | ret => decide
  | jump32 offset => simp [encode, immediate]
  | copy destination source => simp [encode]

theorem decode_encoded (instruction : Instruction) (bytes : Nat → Bytes.Byte)
    (fetched : ∀ index, index < (encode instruction).length → bytes index = (encode instruction)[index]!) :
    decode bytes = some (instruction, (encode instruction).length) := by
  cases instruction with
  | pop target =>
    have parts := register_parts target
    have byteBound : 0x58 + low target < 256 := by omega
    have byteVal : (BitVec.ofNat 8 (0x58 + low target)).toNat = 0x58 + low target := by
      simp [BitVec.toNat_ofNat, Nat.mod_eq_of_lt byteBound]
    have subtract : 0x58 + low target - 0x58 = low target := by omega
    have ordinary : 0x58 + low target ≠ 0xc9 ∧ 0x58 + low target ≠ 0xc3 ∧
        0x58 + low target ≠ 0xe9 ∧ 0x58 + low target ≠ 0x41 := by omega
    have notCopy : ¬(0x48 ≤ 0x58 + low target ∧ 0x58 + low target < 0x50) := by omega
    by_cases upper : 8 ≤ target.val
    · have f0 := fetched 0 (by simp [encode, high, upper])
      have f1 := fetched 1 (by simp [encode, high, upper])
      simp only [encode, high, upper, decide_true, ite_true, List.cons_append, List.nil_append,
        List.getElem!_cons_zero, List.getElem!_cons_succ] at f0 f1
      have same : register 1 (low target) parts.1 (by decide) = target := by
        apply Fin.ext; simpa [register, high, upper] using parts.2
      simp [decode, decodePop, f0, f1, byteVal, subtract, same,
        show 0x58 ≤ 0x58 + low target ∧ 0x58 + low target < 0x60 by omega, encode, high, upper]
    · have f0 := fetched 0 (by simp [encode, high, upper])
      simp only [encode, high, upper, decide_false, ite_false, List.nil_append,
        List.getElem!_cons_zero] at f0
      have same : register 0 (low target) parts.1 (by decide) = target := by
        apply Fin.ext; simpa [register, high, upper] using parts.2
      simp [decode, decodePop, f0, byteVal, subtract, same, ordinary, notCopy,
        show 0x58 ≤ 0x58 + low target ∧ 0x58 + low target < 0x60 by omega, encode, high, upper]
  | leave =>
    have first := fetched 0 (by decide)
    simp [encode] at first
    simp [decode, first, encode]
  | ret =>
    have first := fetched 0 (by decide)
    simp [encode] at first
    simp [decode, first, encode]
  | jump32 offset =>
    have f0 := fetched 0 (by simp [encode, immediate])
    have f1 := fetched 1 (by simp [encode, immediate])
    have f2 := fetched 2 (by simp [encode, immediate])
    have f3 := fetched 3 (by simp [encode, immediate])
    have f4 := fetched 4 (by simp [encode, immediate])
    simp only [encode, immediate, List.cons_append, List.nil_append,
      List.getElem!_cons_zero, List.getElem!_cons_succ] at f0 f1 f2 f3 f4
    simp [decode, f0, f1, f2, f3, f4, Bytes.read, Bytes.readNat, immediate_read, encode, immediate]
  | copy destination source =>
    have f0 := fetched 0 (by simp [encode])
    have f1 := fetched 1 (by simp [encode])
    have f2 := fetched 2 (by simp [encode])
    simp only [encode, List.getElem!_cons_zero, List.getElem!_cons_succ] at f0 f1 f2
    have bounded : ∀ destination source : Register,
        0x48 ≤ (BitVec.ofNat 8 (copyRex destination source)).toNat ∧
        (BitVec.ofNat 8 (copyRex destination source)).toNat < 0x50 := by decide
    have range := bounded destination source
    have c9 : (BitVec.ofNat 8 (copyRex destination source)).toNat ≠ 0xc9 := by omega
    have c3 : (BitVec.ofNat 8 (copyRex destination source)).toNat ≠ 0xc3 := by omega
    have e9 : (BitVec.ofNat 8 (copyRex destination source)).toNat ≠ 0xe9 := by omega
    have rex41 : (BitVec.ofNat 8 (copyRex destination source)).toNat ≠ 0x41 := by omega
    simp only [decode, f0, if_neg c9, if_neg c3, if_neg e9, if_neg rex41, if_pos range]
    have all : ∀ destination source : Register,
        decodeCopy (fun index => (encode (.copy destination source))[index]!) = some (.copy destination source, 3) := by decide
    simpa only [decodeCopy, f0, f1, f2, encode, List.getElem!_cons_zero, List.getElem!_cons_succ] using all destination source

theorem fetched_tick (s : Machine) (instruction : Instruction) (fetched : Fetched s instruction) :
    tick s = some (execute instruction (encode instruction).length s) := by
  simp [tick, decode_encoded instruction (X86Immediate.code s) fetched]

theorem fetched_result {s u : Machine} {instruction : Instruction}
    (fetched : Fetched s instruction) (actual : tick s = some u) :
    u = execute instruction (encode instruction).length s :=
  Option.some.inj (actual.symm.trans (fetched_tick s instruction fetched))

theorem copy_effects (s : Machine) (destination source : Register) (length : Nat) :
    let next := execute (.copy destination source) length s
    next.pc = s.pc + BitVec.ofNat 64 length ∧
      next.registers = put s.registers destination (s.registers source) ∧
      next.memory = s.memory ∧ next.flags = s.flags := ⟨rfl, rfl, rfl, rfl⟩

/-- PUSH uses the same register numbering/high-prefix helpers as POP. Its
physical implicit STORE is in the existing X86Store relation. -/
def pushBytes (source : Register) : List Bytes.Byte :=
  (if high source then [0x41] else []) ++ [BitVec.ofNat 8 (0x50 + low source)]

def decodePushAt (bytes : Nat → Bytes.Byte) (start extension : Nat) (extended : extension ≤ 1) : Option Register :=
  if form : 0x50 ≤ (bytes start).toNat ∧ (bytes start).toNat < 0x58 then
    some (register extension ((bytes start).toNat - 0x50) (by omega) extended)
  else none

def decodePush (bytes : Nat → Bytes.Byte) : Option Register :=
  if (bytes 0).toNat = 0x41 then decodePushAt bytes 1 1 (by decide) else decodePushAt bytes 0 0 (by decide)

def FetchedPush (s : Machine) (source : Register) : Prop :=
  ∀ index, index < (pushBytes source).length → X86Immediate.code s index = (pushBytes source)[index]!

theorem push_length (source : Register) : (pushBytes source).length = if high source then 2 else 1 := by
  cases upper : high source <;> simp [pushBytes, upper]

theorem push_decoded (s : Machine) (source : Register) (fetched : FetchedPush s source) :
    decodePush (X86Immediate.code s) = some source := by
  have all : ∀ source : Register, decodePush (fun index => (pushBytes source)[index]!) = some source := by decide
  cases upper : high source with
  | true =>
    have f0 := fetched 0 (by simp [push_length, upper])
    have f1 := fetched 1 (by simp [push_length, upper])
    simp only [pushBytes, upper, ite_true, List.cons_append, List.nil_append,
      List.getElem!_cons_zero, List.getElem!_cons_succ] at f0 f1
    simpa [decodePush, decodePushAt, pushBytes, upper, f0, f1] using all source
  | false =>
    have f0 := fetched 0 (by simp [push_length, upper])
    simp only [pushBytes, upper, ite_false, List.nil_append, List.getElem!_cons_zero] at f0
    have not41 : (BitVec.ofNat 8 (0x50 + low source)).toNat ≠ 0x41 := by
      have bound := (register_parts source).1
      simp [BitVec.toNat_ofNat, Nat.mod_eq_of_lt (by omega : 0x50 + low source < 256)]
      omega
    have not41n : (0x50 + low source) % 256 ≠ 0x41 := by simpa only [BitVec.toNat_ofNat] using not41
    simpa [decodePush, decodePushAt, pushBytes, upper, f0, not41, not41n] using all source

theorem memory_flags (s : Machine) (instruction : Instruction) (length : Nat) :
    (execute instruction length s).memory = s.memory ∧ (execute instruction length s).flags = s.flags := by
  cases instruction <;> exact ⟨rfl, rfl⟩

theorem pop_effects (s : Machine) (target : Register) (length : Nat) (notStack : target ≠ rsp) :
    let next := execute (.pop target) length s
    next.registers target = readWord s.memory (s.registers rsp) ∧
      next.registers rsp = s.registers rsp + 8 ∧
      ∀ other, other ≠ target → other ≠ rsp → next.registers other = s.registers other := by
  refine ⟨?_, ?_, ?_⟩
  · simp [execute, put]
  · simp [execute, put, Ne.symm notStack]
  · intro other different notStack
    simp [execute, put, different, notStack]

theorem pop_rsp (s : Machine) (length : Nat) :
    (execute (.pop rsp) length s).registers rsp = readWord s.memory (s.registers rsp) := by
  simp [execute, put]

theorem leave_effects (s : Machine) (length : Nat) :
    let next := execute .leave length s
    next.registers rbp = readWord s.memory (s.registers rbp) ∧
      next.registers rsp = s.registers rbp + 8 ∧
      ∀ other, other ≠ rbp → other ≠ rsp → next.registers other = s.registers other := by
  refine ⟨?_, ?_, ?_⟩
  · simp [execute, put]
  · simp [execute, put, rsp, rbp]
  · intro other notFrame notStack; simp [execute, put, notFrame, notStack]

theorem ret_effects (s : Machine) (length : Nat) :
    let next := execute .ret length s
    next.pc = readWord s.memory (s.registers rsp) ∧ next.registers rsp = s.registers rsp + 8 ∧
      ∀ other, other ≠ rsp → next.registers other = s.registers other := by
  refine ⟨rfl, ?_, ?_⟩
  · simp [execute, put]
  · intro other different; simp [execute, put, different]

theorem leave_ret (s : Machine) :
    let next := execute .ret 1 (execute .leave 1 s)
    next.pc = readWord s.memory (s.registers rbp + 8) ∧
      next.registers rsp = s.registers rbp + 16 ∧
      next.registers rbp = readWord s.memory (s.registers rbp) ∧
      next.memory = s.memory ∧ next.flags = s.flags ∧
      ∀ other, other ≠ rsp → other ≠ rbp → next.registers other = s.registers other := by
  refine ⟨?_, ?_, ?_, rfl, rfl, ?_⟩
  · simp [execute, put, rsp, rbp]
  · simp [execute, put, rsp, rbp, BitVec.add_assoc]
  · simp [execute, put, rsp, rbp]
  · intro other notStack notFrame; simp [execute, put, notStack, notFrame]

/-- Logical return labels are distinct from the physical stack reads. This
local ABI fragment does not purport to be a full physical TSO observation model. -/
def observation (s : Machine) : Instruction → Option Nat
  | .ret => some (s.registers rax).toNat
  | _ => none

inductive Step : Machine → Option Nat → Machine → Prop where
  | decoded (s : Machine) (instruction : Instruction) (fetched : Fetched s instruction) :
      Step s (observation s instruction) (execute instruction (encode instruction).length s)

theorem step_tick {s u event} (actual : Step s event u) : tick s = some u := by
  cases actual with
  | decoded instruction fetched => exact fetched_tick s instruction fetched

theorem step_deterministic {s one two first second}
    (left : Step s first one) (right : Step s second two) : one = two ∧ first = second := by
  have sameState := Option.some.inj ((step_tick left).symm.trans (step_tick right))
  refine ⟨sameState, ?_⟩
  cases left with
  | decoded instruction fetched =>
    cases right with
    | decoded other found =>
      have same := Option.some.inj ((decode_encoded instruction _ fetched).symm.trans (decode_encoded other _ found))
      have equal := congrArg Prod.fst same
      exact congrArg (observation s) equal

def run : List Instruction → Machine → Machine
  | [], s => s
  | instruction :: rest, s => run rest (execute instruction (encode instruction).length s)

/-- Each instruction is fetched at its ACTUAL changing PC, from the same
memory. No desired endpoint or entire-execution bridge is assumed. -/
def ProgramFetched : List Instruction → Machine → Prop
  | [], _ => True
  | instruction :: rest, s => Fetched s instruction ∧
      ProgramFetched rest (execute instruction (encode instruction).length s)

def trace : List Instruction → Machine → List Nat
  | [], _ => []
  | instruction :: rest, s => (observation s instruction).toList ++
      trace rest (execute instruction (encode instruction).length s)

theorem fetched_execution (program : List Instruction) (s : Machine) (fetched : ProgramFetched program s) :
    Execution Step s (trace program s) (run program s) := by
  induction program generalizing s with
  | nil => exact .nil _
  | cons instruction rest ih => exact .cons (.decoded s instruction fetched.1) (ih _ fetched.2)

theorem run_memory_flags (program : List Instruction) (s : Machine) :
    (run program s).memory = s.memory ∧ (run program s).flags = s.flags := by
  induction program generalizing s with
  | nil => exact ⟨rfl, rfl⟩
  | cons instruction rest ih =>
    obtain ⟨memory, flags⟩ := ih (execute instruction (encode instruction).length s)
    exact ⟨memory.trans (memory_flags s instruction _).1, flags.trans (memory_flags s instruction _).2⟩

theorem run_append (first second : List Instruction) (s : Machine) :
    run (first ++ second) s = run second (run first s) := by
  induction first generalizing s with
  | nil => rfl
  | cons instruction rest ih => exact ih (execute instruction (encode instruction).length s)

theorem trace_append (first second : List Instruction) (s : Machine) :
    trace (first ++ second) s = trace first s ++ trace second (run first s) := by
  induction first generalizing s with
  | nil => rfl
  | cons instruction rest ih =>
    simpa only [trace, run, List.cons_append, List.append_assoc] using
      congrArg ((observation s instruction).toList ++ ·) (ih (execute instruction (encode instruction).length s))

/-- Actual saved stack words, not an assumed restored-register postcondition.
The recursive cursor uses finite pointer arithmetic for each physical read. -/
def Saved (memory : Bytes.Memory) (expected : Register → Word) : Word → List Register → Prop
  | _, [] => True
  | cursor, target :: rest => readWord memory cursor = expected target ∧ Saved memory expected (cursor + 8) rest

def restore (registers : List Register) (s : Machine) : Machine := run (registers.map Instruction.pop) s

theorem restore_registers (registers : List Register) (s : Machine) (expected : Register → Word)
    (notStack : rsp ∉ registers) (saved : Saved s.memory expected (s.registers rsp) registers) :
    (restore registers s).registers rsp = s.registers rsp + BitVec.ofNat 64 (8 * registers.length) ∧
      (∀ target, target ∈ registers → (restore registers s).registers target = expected target) ∧
      (∀ other, other ≠ rsp → other ∉ registers → (restore registers s).registers other = s.registers other) := by
  induction registers generalizing s with
  | nil => simp [restore, run]
  | cons target rest ih =>
    have separate : target ≠ rsp := by intro equal; subst target; exact notStack (by simp)
    have tail : rsp ∉ rest := fun member => notStack (List.mem_cons_of_mem _ member)
    let next := execute (.pop target) (encode (.pop target)).length s
    have effects := pop_effects s target (encode (.pop target)).length separate
    have nextStack : next.registers rsp = s.registers rsp + 8 := effects.2.1
    have savedTail : Saved next.memory expected (next.registers rsp) rest := by
      rw [nextStack]
      exact saved.2
    have result := ih next tail savedTail
    change (restore rest next).registers rsp = _ ∧ _ ∧ _
    refine ⟨?_, ?_, ?_⟩
    · rw [result.1, nextStack]
      have sum : 8 * (target :: rest).length = 8 + 8 * rest.length := by simp; omega
      rw [sum, BitVec.ofNat_add]
      simp [BitVec.add_assoc]
    · intro other member
      rcases List.mem_cons.mp member with equal | later
      · subst other
        by_cases again : target ∈ rest
        · exact result.2.1 target again
        · exact (result.2.2 target separate again).trans (effects.1.trans saved.1)
      · exact result.2.1 other later
    · intro other different outside
      have notHead : other ≠ target := by intro equal; subst other; exact outside (by simp)
      have notTail : other ∉ rest := fun member => outside (List.mem_cons_of_mem _ member)
      exact (result.2.2 other different notTail).trans (effects.2.2 other notHead different)

theorem restore_trace (registers : List Register) (s : Machine) : trace (registers.map Instruction.pop) s = [] := by
  induction registers generalizing s with
  | nil => rfl
  | cons target rest ih => exact ih (execute (.pop target) (encode (.pop target)).length s)

theorem relative_target (s : Machine) (offset : BitVec 32) (target : Word)
    (resolved : s.pc + 5 + offset.signExtend 64 = target) (fetched : Fetched s (.jump32 offset)) :
    ∃ next, tick s = some next ∧ next.pc = target ∧ next.registers = s.registers ∧
      next.memory = s.memory ∧ next.flags = s.flags := by
  refine ⟨execute (.jump32 offset) 5 s, fetched_tick s (.jump32 offset) fetched, resolved, rfl, rfl, rfl⟩

/-- The existing register-immediate and control classes share ONE machine and
memory. This union reuses both decoded transitions rather than reexecuting them. -/
inductive NativeStep : Machine → Option Nat → Machine → Prop where
  | immediate {s u} (auxiliary : Bool) (actual : X86Immediate.tick auxiliary s = some u) : NativeStep s none u
  | control {s u event} (actual : Step s event u) : NativeStep s event u

theorem native_execution {s u trace} (actual : Execution Step s trace u) : Execution NativeStep s trace u := by
  induction actual with
  | nil => exact .nil _
  | cons first rest ih => exact .cons (.control first) ih

end Replacement.X86Control
