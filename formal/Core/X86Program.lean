import Core.X86Store

namespace Replacement.X86Program
open X86Immediate

/-- The cell is a resolved mathematical address annotation. Encoding contains
only the existing native instruction, never this annotation. -/
inductive Instruction where
  | load (native : X86Load.Instruction) (cell : NativeCells.Cell)
  | store (native : X86Store.Instruction) (cell : NativeCells.Cell)

def operand : Instruction → X86Load.Instruction
  | .load native _ | .store native _ => native

def cell : Instruction → NativeCells.Cell
  | .load _ address | .store _ address => address

def encode : Instruction → List Bytes.Byte
  | .load native _ => X86Load.encode native
  | .store native _ => X86Store.encode native

def bytes (program : List Instruction) : List Bytes.Byte := program.flatMap encode

abbrev State := NativeCells.Machine × X86Immediate.Machine

/-- Composition of the EXISTING instruction interpreters; no new register,
byte-memory, decoder or FIFO implementation. -/
def next (cpu : Nat) (instruction : Instruction) (s : State) : State :=
  match instruction with
  | .load native _ =>
      (s.1, X86Load.execute native (X86Load.encode native).length (X86Store.view s.1 cpu s.2))
  | .store native address => X86Store.issue s.1 cpu s.2 native address

def observation (cpu : Nat) (instruction : Instruction) (s : State) : X86TSO.Event NativeCells.Cell Word :=
  match instruction with
  | .load _ address => .load cpu address (X86TSO.read s.1 cpu address)
  | .store native address => .store cpu address (s.2.registers native.target)

def run (cpu : Nat) : List Instruction → State → State
  | [], s => s
  | instruction :: rest, s => run cpu rest (next cpu instruction s)

def trace (cpu : Nat) : List Instruction → State → List (X86TSO.Event NativeCells.Cell Word)
  | [], _ => []
  | instruction :: rest, s => observation cpu instruction s :: trace cpu rest (next cpu instruction s)

def Resolved (cpu : Nat) : List Instruction → State → Prop
  | [], _ => True
  | instruction :: rest, s =>
      X86Load.address s.2 (operand instruction) = NativeCells.address (cell instruction) ∧
        Resolved cpu rest (next cpu instruction s)

/-- One initial contiguous DATA-byte image. Native instruction-cache/image
correspondence remains a separate contract, as in the underlying fragment. -/
def Image (cpu : Nat) (program : List Instruction) (s : State) : Prop :=
  ∀ index, index < (bytes program).length →
    NativeCells.cpuBytes s.1 cpu (s.2.pc.toNat + index) = (bytes program)[index]!

def Fits (program : List Instruction) (origin : Word) : Prop :=
  origin.toNat + (bytes program).length < 2^64

/-- Static code/data separation for a store; this is proof evidence only.
It is not a production address check or an exclusion enforced by a new gate. -/
def Outside (origin : Word) (program : List Instruction) : Instruction → Prop
  | .load _ _ => True
  | .store _ address =>
      8 * address.val + 8 ≤ origin.toNat ∨ origin.toNat + (bytes program).length ≤ 8 * address.val

def Separated (origin : Word) (program : List Instruction) : Prop :=
  ∀ instruction ∈ program, Outside origin program instruction

theorem bytes_cons (instruction : Instruction) (rest : List Instruction) :
    bytes (instruction :: rest) = encode instruction ++ bytes rest := rfl

theorem bytes_append (earlier later : List Instruction) : bytes (earlier ++ later) = bytes earlier ++ bytes later := by
  simp [bytes]

theorem encoding_length (instruction : Instruction) :
    4 ≤ (encode instruction).length ∧ (encode instruction).length ≤ 8 := by
  cases instruction with
  | load native _ => exact X86Load.encoding_length native
  | store native _ => simpa only [encode, X86Load.opcode_length] using X86Load.encoding_length native

theorem byte_length (program : List Instruction) :
    4 * program.length ≤ (bytes program).length ∧ (bytes program).length ≤ 8 * program.length := by
  induction program with
  | nil => simp [bytes]
  | cons instruction rest ih =>
    have length := encoding_length instruction
    simp only [bytes_cons, List.length_append, List.length_cons]
    omega

theorem next_pc (cpu : Nat) (instruction : Instruction) (s : State) :
    (next cpu instruction s).2.pc = s.2.pc + BitVec.ofNat 64 (encode instruction).length := by
  cases instruction <;> rfl

theorem next_flags (cpu : Nat) (instruction : Instruction) (s : State) :
    (next cpu instruction s).2.flags = s.2.flags := by cases instruction <;> rfl

theorem next_pc_bits (cpu : Nat) (instruction : Instruction) (rest : List Instruction) (s : State)
    (fits : Fits (instruction :: rest) s.2.pc) :
    (next cpu instruction s).2.pc.toNat = s.2.pc.toNat + (encode instruction).length := by
  have bounded : s.2.pc.toNat + (encode instruction).length < 2^64 := by
    simp only [Fits, bytes_cons, List.length_append] at fits
    omega
  rw [next_pc]
  simp [BitVec.toNat_add, BitVec.toNat_ofNat,
    Nat.mod_eq_of_lt (by omega : (encode instruction).length < 2^64), Nat.mod_eq_of_lt bounded]

theorem head_fetched (cpu : Nat) (instruction : Instruction) (rest : List Instruction) (s : State)
    (image : Image cpu (instruction :: rest) s) (fits : Fits (instruction :: rest) s.2.pc) :
    ∀ index, index < (encode instruction).length →
      X86Immediate.code (X86Store.view s.1 cpu s.2) index = (encode instruction)[index]! := by
  intro index small
  have total : index < (bytes (instruction :: rest)).length := by
    simp only [bytes_cons, List.length_append]; omega
  have bounded : s.2.pc.toNat + index < 2^64 := by unfold Fits at fits; omega
  change NativeCells.cpuBytes s.1 cpu (s.2.pc + BitVec.ofNat 64 index).toNat = _
  rw [show (s.2.pc + BitVec.ofNat 64 index).toNat = s.2.pc.toNat + index by
    simp [BitVec.toNat_add, BitVec.toNat_ofNat,
      Nat.mod_eq_of_lt (by omega : index < 2^64), Nat.mod_eq_of_lt bounded], image index total, bytes_cons]
  simp [List.getElem!_eq_getElem?_getD, List.getElem?_append_left small]

theorem instruction_step (cpu : Nat) (instruction : Instruction) (rest : List Instruction) (s : State)
    (image : Image cpu (instruction :: rest) s) (fits : Fits (instruction :: rest) s.2.pc)
    (resolved : X86Load.address s.2 (operand instruction) = NativeCells.address (cell instruction)) :
    X86Store.Step cpu s (some (observation cpu instruction s)) (next cpu instruction s) := by
  have fetched := head_fetched cpu instruction rest s image fits
  cases s with
  | mk physical context =>
    cases instruction with
    | load native address => exact .load physical context native address fetched resolved
    | store native address => exact .store physical context native address fetched resolved

theorem image_frame (cpu : Nat) (instruction : Instruction) (rest : List Instruction) (s : State)
    (outside : Outside s.2.pc (instruction :: rest) instruction) (point : Nat)
    (inside : s.2.pc.toNat ≤ point ∧ point < s.2.pc.toNat + (bytes (instruction :: rest)).length) :
    NativeCells.cpuBytes (next cpu instruction s).1 cpu point = NativeCells.cpuBytes s.1 cpu point := by
  cases instruction with
  | load native address => rfl
  | store native address =>
    change NativeCells.cpuBytes (X86TSO.enqueue s.1 cpu (address, s.2.registers native.target)) cpu point = _
    rw [NativeCells.enqueue_bytes]
    have separate : ¬(8 * address.val ≤ point ∧ point < 8 * address.val + 8) := by
      change 8 * address.val + 8 ≤ s.2.pc.toNat ∨
        s.2.pc.toNat + (bytes (.store native address :: rest)).length ≤ 8 * address.val at outside
      omega
    simp [separate]

theorem tail_image (cpu : Nat) (instruction : Instruction) (rest : List Instruction) (s : State)
    (image : Image cpu (instruction :: rest) s) (fits : Fits (instruction :: rest) s.2.pc)
    (outside : Outside s.2.pc (instruction :: rest) instruction) : Image cpu rest (next cpu instruction s) := by
  intro index small
  have pc := next_pc_bits cpu instruction rest s fits
  have total : (encode instruction).length + index < (bytes (instruction :: rest)).length := by
    simp only [bytes_cons, List.length_append]; omega
  rw [pc]
  rw [image_frame cpu instruction rest s outside _ (by omega)]
  rw [show s.2.pc.toNat + (encode instruction).length + index =
      s.2.pc.toNat + ((encode instruction).length + index) by omega,
    image _ total, bytes_cons]
  simp [List.getElem!_eq_getElem?_getD, List.getElem?_append_right (by omega :
    (encode instruction).length ≤ (encode instruction).length + index),
    show (encode instruction).length + index - (encode instruction).length = index by omega]

theorem tail_fits (cpu : Nat) (instruction : Instruction) (rest : List Instruction) (s : State)
    (fits : Fits (instruction :: rest) s.2.pc) : Fits rest (next cpu instruction s).2.pc := by
  unfold Fits
  rw [next_pc_bits cpu instruction rest s fits]
  simp only [Fits, bytes_cons, List.length_append] at fits
  omega

theorem tail_separated (cpu : Nat) (instruction : Instruction) (rest : List Instruction) (s : State)
    (fits : Fits (instruction :: rest) s.2.pc) (separate : Separated s.2.pc (instruction :: rest)) :
    Separated (next cpu instruction s).2.pc rest := by
  intro following member
  have outside := separate following (List.mem_cons_of_mem _ member)
  have pc := next_pc_bits cpu instruction rest s fits
  cases following with
  | load => trivial
  | store native address =>
    change 8 * address.val + 8 ≤ s.2.pc.toNat ∨
      s.2.pc.toNat + (bytes (instruction :: rest)).length ≤ 8 * address.val at outside
    change 8 * address.val + 8 ≤ (next cpu instruction s).2.pc.toNat ∨
      (next cpu instruction s).2.pc.toNat + (bytes rest).length ≤ 8 * address.val
    simp only [bytes_cons, List.length_append] at outside
    omega

theorem program_execution (cpu : Nat) (program : List Instruction) (s : State)
    (image : Image cpu program s) (fits : Fits program s.2.pc)
    (separate : Separated s.2.pc program) (resolved : Resolved cpu program s) :
    Execution (X86Store.Step cpu) s (trace cpu program s) (run cpu program s) := by
  induction program generalizing s with
  | nil => exact .nil _
  | cons instruction rest ih =>
    have outside := separate instruction (by simp)
    exact .cons (instruction_step cpu instruction rest s image fits resolved.1)
      (ih _ (tail_image cpu instruction rest s image fits outside) (tail_fits cpu instruction rest s fits)
        (tail_separated cpu instruction rest s fits separate) resolved.2)

theorem program_pc (cpu : Nat) (program : List Instruction) (s : State) :
    (run cpu program s).2.pc = s.2.pc + BitVec.ofNat 64 (bytes program).length := by
  induction program generalizing s with
  | nil => simp [run, bytes]
  | cons instruction rest ih =>
    rw [run, ih, next_pc, bytes_cons, List.length_append, BitVec.ofNat_add, BitVec.add_assoc]

theorem program_pc_bits (cpu : Nat) (program : List Instruction) (s : State) (fits : Fits program s.2.pc) :
    (run cpu program s).2.pc.toNat = s.2.pc.toNat + (bytes program).length := by
  have bounded : s.2.pc.toNat + (bytes program).length < 2^64 := fits
  rw [program_pc]
  simp [BitVec.toNat_add, BitVec.toNat_ofNat,
    Nat.mod_eq_of_lt (by omega : (bytes program).length < 2^64), Nat.mod_eq_of_lt bounded]

theorem earlier_pc (cpu : Nat) (earlier later : List Instruction) (s : State)
    (fits : Fits (earlier ++ later) s.2.pc) :
    (run cpu earlier s).2.pc.toNat = s.2.pc.toNat + (bytes earlier).length := by
  apply program_pc_bits
  simp only [Fits, bytes_append, List.length_append] at fits
  unfold Fits
  omega

theorem program_flags (cpu : Nat) (program : List Instruction) (s : State) :
    (run cpu program s).2.flags = s.2.flags := by
  induction program generalizing s with
  | nil => rfl
  | cons instruction rest ih => exact (ih (next cpu instruction s)).trans (next_flags cpu instruction s)

theorem run_append (cpu : Nat) (earlier later : List Instruction) (s : State) :
    run cpu (earlier ++ later) s = run cpu later (run cpu earlier s) := by
  induction earlier generalizing s with
  | nil => rfl
  | cons instruction rest ih => exact ih (next cpu instruction s)

theorem trace_append (cpu : Nat) (earlier later : List Instruction) (s : State) :
    trace cpu (earlier ++ later) s = trace cpu earlier s ++ trace cpu later (run cpu earlier s) := by
  induction earlier generalizing s with
  | nil => rfl
  | cons instruction rest ih => simp only [List.cons_append, trace, run, ih]

/-- Finite cells overlapping the encoded byte window. Even an unaligned code
window protects the WHOLE word containing each byte. -/
def codeCells (origin : Word) (program : List Instruction) (address : NativeCells.Cell) : Prop :=
  ∃ index, index < (bytes program).length ∧ (origin.toNat + index) / 8 = address.val

theorem outside_written (cpu : Nat) (instruction : Instruction) (rest : List Instruction) (s : State)
    (outside : Outside s.2.pc (instruction :: rest) instruction) :
    ConcurrentFields.Written (NativeCells.Away (codeCells s.2.pc (instruction :: rest)))
      (some (NativeCells.logicalEvent (observation cpu instruction s))) := by
  cases instruction with
  | load => trivial
  | store native address =>
    intro target inside equal
    obtain ⟨index, small, location⟩ := inside
    change 8 * address.val + 8 ≤ s.2.pc.toNat ∨
      s.2.pc.toNat + (bytes (.store native address :: rest)).length ≤ 8 * address.val at outside
    change address.val = target.val at equal
    omega

theorem code_cells_tail (cpu : Nat) (instruction : Instruction) (rest : List Instruction) (s : State)
    (fits : Fits (instruction :: rest) s.2.pc) (address : NativeCells.Cell)
    (inside : codeCells (next cpu instruction s).2.pc rest address) :
    codeCells s.2.pc (instruction :: rest) address := by
  obtain ⟨index, small, location⟩ := inside
  refine ⟨(encode instruction).length + index, ?_, ?_⟩
  · simp only [bytes_cons, List.length_append]; omega
  · rw [next_pc_bits cpu instruction rest s fits] at location
    simpa only [Nat.add_assoc] using location

theorem next_protected (cpu : Nat) (instruction : Instruction) (rest : List Instruction) (s : State)
    (image : Image cpu (instruction :: rest) s) (fits : Fits (instruction :: rest) s.2.pc)
    (outside : Outside s.2.pc (instruction :: rest) instruction)
    (resolved : X86Load.address s.2 (operand instruction) = NativeCells.address (cell instruction))
    (safe : NativeCells.Protected (codeCells s.2.pc (instruction :: rest)) s.1) :
    NativeCells.Protected (codeCells (next cpu instruction s).2.pc rest) (next cpu instruction s).1 := by
  have actual := X86Store.memory_step (instruction_step cpu instruction rest s image fits resolved)
  have kept := NativeCells.protected_step _ safe actual (outside_written cpu instruction rest s outside)
  exact NativeCells.protected_mono _ _ _ (code_cells_tail cpu instruction rest s fits) kept.1

theorem environment_image (cpu : Nat) (program : List Instruction) (s : State) (memory : NativeCells.Machine) (event)
    (image : Image cpu program s) (fits : Fits program s.2.pc)
    (safe : NativeCells.Protected (codeCells s.2.pc program) s.1)
    (actual : X86TSO.Step s.1 event memory)
    (written : ConcurrentFields.Written (NativeCells.Away (codeCells s.2.pc program)) (event.map NativeCells.logicalEvent)) :
    Image cpu program (memory, X86Store.view memory cpu s.2) := by
  intro index small
  have inside : s.2.pc.toNat + index < 2^64 := by unfold Fits at fits; omega
  change NativeCells.cpuBytes memory cpu (s.2.pc.toNat + index) = _
  rw [NativeCells.protected_byte_step _ safe actual written cpu _ inside ⟨index, small, rfl⟩]
  exact image index small

/-- A proof annotation of original native steps with remaining source items.
Instruction fetch is derived from an invariant, not a constructor premise.
Environment memory events retain every original TSO interleaving. Code-writing
rely evidence is mathematical only; it adds no runtime test or instruction. -/
inductive InterleavedStep {Source : Type} (lower : Source → Instruction) (cpu : Nat) :
    (List Source × State) → Option (X86TSO.Event NativeCells.Cell Word) → (List Source × State) → Prop where
  | instruction (instruction : Source) (rest : List Source) (s : State)
      (resolved : X86Load.address s.2 (operand (lower instruction)) = NativeCells.address (cell (lower instruction))) :
      InterleavedStep lower cpu (instruction :: rest, s) (some (observation cpu (lower instruction) s))
        (rest, next cpu (lower instruction) s)
  | environment (program : List Source) (s : State) (memory : NativeCells.Machine) (event)
      (actual : X86TSO.Step s.1 event memory)
      (written : ConcurrentFields.Written (NativeCells.Away (codeCells s.2.pc (program.map lower)))
        (event.map NativeCells.logicalEvent)) :
      InterleavedStep lower cpu (program, s) event (program, (memory, X86Store.view memory cpu s.2))

def Ready {Source : Type} (lower : Source → Instruction) (cpu : Nat) (s : List Source × State) : Prop :=
  Image cpu (s.1.map lower) s.2 ∧ Fits (s.1.map lower) s.2.2.pc ∧
    Separated s.2.2.pc (s.1.map lower) ∧ NativeCells.Protected (codeCells s.2.2.pc (s.1.map lower)) s.2.1

theorem interleaved_step {Source : Type} {lower : Source → Instruction} {cpu before after event}
    (ready : Ready lower cpu before) (actual : InterleavedStep lower cpu before event after) :
    Ready lower cpu after ∧ X86Store.Step cpu before.2 event after.2 := by
  cases actual with
  | instruction instruction rest s resolved =>
    have outside := ready.2.2.1 (lower instruction) (by simp)
    exact ⟨⟨tail_image cpu _ _ s ready.1 ready.2.1 outside,
      tail_fits cpu _ _ s ready.2.1, tail_separated cpu _ _ s ready.2.1 ready.2.2.1,
      next_protected cpu _ _ s ready.1 ready.2.1 outside resolved ready.2.2.2⟩,
      instruction_step cpu _ _ s ready.1 ready.2.1 resolved⟩
  | environment program s memory event actual written =>
    exact ⟨⟨environment_image cpu _ s memory event ready.1 ready.2.1 ready.2.2.2 actual written,
      ready.2.1, ready.2.2.1, (NativeCells.protected_step _ ready.2.2.2 actual written).1⟩,
      .environment s.1 memory s.2 event actual⟩

theorem interleaved_execution {Source : Type} {lower : Source → Instruction} {cpu before after trace}
    (ready : Ready lower cpu before) (actual : Execution (InterleavedStep lower cpu) before trace after) :
    Ready lower cpu after ∧ Execution (X86Store.Step cpu) before.2 trace after.2 := by
  induction actual with
  | nil => exact ⟨ready, .nil _⟩
  | cons first rest ih =>
    have head := interleaved_step ready first
    have tail := ih head.1
    exact ⟨tail.1, .cons head.2 tail.2⟩

theorem interleaved_run {Source : Type} {lower : Source → Instruction} (cpu : Nat)
    (states : Nat → List Source × State) (labels : Nat → Option (X86TSO.Event NativeCells.Cell Word))
    (initial : Ready lower cpu (states 0)) (actual : Run (InterleavedStep lower cpu) states labels) :
    (∀ turn, Ready lower cpu (states turn)) ∧ Run (X86Store.Step cpu) (fun turn => (states turn).2) labels := by
  have ready : ∀ turn, Ready lower cpu (states turn) := by
    intro turn
    induction turn with
    | zero => exact initial
    | succ turn ih => exact (interleaved_step ih (actual turn)).1
  exact ⟨ready, fun turn => (interleaved_step (ready turn) (actual turn)).2⟩

theorem ready_of_buffers {Source : Type} (lower : Source → Instruction) (cpu : Nat)
    (program : List Source) (s : State) (image : Image cpu (program.map lower) s)
    (fits : Fits (program.map lower) s.2.pc) (separate : Separated s.2.pc (program.map lower))
    (buffers : ∀ owner write, write ∈ s.1.buffers owner → ¬codeCells s.2.pc (program.map lower) write.1) :
    Ready lower cpu (program, s) :=
  ⟨image, fits, separate, NativeCells.protected_of_buffers _ _ buffers⟩

theorem interleaved_position_step {Source : Type} {lower : Source → Instruction} {cpu before after event}
    (ready : Ready lower cpu before) (actual : InterleavedStep lower cpu before event after) :
    after.2.2.pc.toNat + (bytes (after.1.map lower)).length =
      before.2.2.pc.toNat + (bytes (before.1.map lower)).length := by
  cases actual with
  | instruction instruction rest s resolved =>
    simp only [List.map_cons, bytes_cons, List.length_append]
    rw [next_pc_bits cpu (lower instruction) (rest.map lower) s ready.2.1]
    omega
  | environment => rfl

theorem interleaved_position {Source : Type} {lower : Source → Instruction} {cpu before after trace}
    (ready : Ready lower cpu before) (actual : Execution (InterleavedStep lower cpu) before trace after) :
    after.2.2.pc.toNat + (bytes (after.1.map lower)).length =
      before.2.2.pc.toNat + (bytes (before.1.map lower)).length := by
  induction actual with
  | nil => rfl
  | cons first rest ih => exact (ih (interleaved_step ready first).1).trans (interleaved_position_step ready first)

theorem interleaved_run_position {Source : Type} {lower : Source → Instruction} (cpu : Nat)
    (states : Nat → List Source × State) (labels : Nat → Option (X86TSO.Event NativeCells.Cell Word))
    (initial : Ready lower cpu (states 0)) (actual : Run (InterleavedStep lower cpu) states labels) :
    ∀ turn, (states turn).2.2.pc.toNat + (bytes ((states turn).1.map lower)).length =
      (states 0).2.2.pc.toNat + (bytes ((states 0).1.map lower)).length := by
  have ready := (interleaved_run cpu states labels initial actual).1
  intro turn
  induction turn with
  | zero => rfl
  | succ turn ih => exact (interleaved_position_step (ready turn) (actual turn)).trans ih

end Replacement.X86Program
