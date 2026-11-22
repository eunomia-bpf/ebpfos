import Core.X86Store
import Core.ThreadScheduling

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

/-- Each annotated STORE is present in the original deterministic physical
trace, with its actual value; no fetched-step premise is needed. -/
theorem trace_store_event (cpu : Nat) (program : List Instruction) (s : State)
    (native : X86Store.Instruction) (address : NativeCells.Cell)
    (member : Instruction.store native address ∈ program) :
    ∃ value, X86TSO.Event.store cpu address value ∈ trace cpu program s := by
  induction program generalizing s with
  | nil => simp at member
  | cons instruction rest ih =>
    rcases List.mem_cons.mp member with same | later
    · subst instruction
      exact ⟨s.2.registers native.target, List.mem_cons_self⟩
    · obtain ⟨value, present⟩ := ih (next cpu instruction s) later
      exact ⟨value, List.mem_cons_of_mem _ present⟩

def Resolved (cpu : Nat) : List Instruction → State → Prop
  | [], _ => True
  | instruction :: rest, s =>
      X86Load.address s.2 (operand instruction) = NativeCells.address (cell instruction) ∧
        Resolved cpu rest (next cpu instruction s)

/-- One initial contiguous DATA-byte image. Native instruction-cache/image
correspondence remains a separate contract, as in the underlying fragment. -/
def Image (cpu : Nat) (program : List Instruction) (s : State) : Prop :=
  Bytes.Image (NativeCells.cpuBytes s.1 cpu) s.2.pc.toNat (bytes program)

def Fits (program : List Instruction) (origin : Word) : Prop :=
  origin.toNat + (bytes program).length < 2^64

theorem artifact_image (cpu : Nat) (program : List Instruction) (s : State)
    (base : Nat) (artifact : List Bytes.Byte)
    (image : Bytes.Image (NativeCells.cpuBytes s.1 cpu) base artifact)
    (fits : base + artifact.length < 2^64)
    (window : Bytes.Window base artifact s.2.pc.toNat (bytes program)) :
    Image cpu program s ∧ Fits program s.2.pc :=
  ⟨Bytes.image_window image window, Nat.lt_of_le_of_lt (Bytes.window_end window) fits⟩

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

/-- Every overlapping store word would contain a covered code byte. Thus
the existing region/writer rely already implies static store separation. -/
theorem separated_of_code_region (origin : Word) (program : List Instruction)
    (regionCells : NativeCells.Cell → Prop)
    (covered : ∀ address, codeCells origin program address → regionCells address)
    (stores : ∀ native address, Instruction.store native address ∈ program → ¬regionCells address) :
    Separated origin program := by
  intro instruction member
  cases instruction with
  | load => trivial
  | store native address =>
    change 8 * address.val + 8 ≤ origin.toNat ∨ origin.toNat + (bytes program).length ≤ 8 * address.val
    by_cases earlier : 8 * address.val + 8 ≤ origin.toNat
    · exact Or.inl earlier
    by_cases later : origin.toNat + (bytes program).length ≤ 8 * address.val
    · exact Or.inr later
    have positive : 0 < (bytes program).length := by
      have nonempty := List.length_pos_of_mem member
      have lower := (byte_length program).1
      omega
    have inside : codeCells origin program address := by
      refine ⟨max origin.toNat (8 * address.val) - origin.toNat, ?_, ?_⟩ <;> omega
    exact False.elim (stores native address member (covered address inside))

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

theorem interleaved_lower_step {Source : Type} (lower : Source → Instruction) {cpu before after event}
    (actual : InterleavedStep lower cpu before event after) :
    InterleavedStep id cpu (before.1.map lower, before.2) event (after.1.map lower, after.2) := by
  cases actual with
  | instruction instruction rest s resolved => exact .instruction (lower instruction) (rest.map lower) s resolved
  | environment program s memory event actual written =>
    exact .environment (program.map lower) s memory event actual (by simpa only [List.map_id] using written)

theorem interleaved_lower_execution {Source : Type} (lower : Source → Instruction) {cpu before after trace}
    (actual : Execution (InterleavedStep lower cpu) before trace after) :
    Execution (InterleavedStep id cpu) (before.1.map lower, before.2) trace (after.1.map lower, after.2) := by
  induction actual with
  | nil => exact .nil _
  | cons first rest ih => exact .cons (interleaved_lower_step lower first) ih

theorem interleaved_code_step {Source : Type} {lower : Source → Instruction} {cpu before after event}
    (ready : Ready lower cpu before) (actual : InterleavedStep lower cpu before event after) (cell : NativeCells.Cell)
    (inside : codeCells after.2.2.pc (after.1.map lower) cell) : codeCells before.2.2.pc (before.1.map lower) cell := by
  cases actual with
  | instruction instruction rest s resolved =>
    obtain ⟨index, small, same⟩ := inside
    change index < (bytes (rest.map lower)).length at small
    change ((next cpu (lower instruction) s).2.pc.toNat + index) / 8 = cell.val at same
    refine ⟨(encode (lower instruction)).length + index, ?_, ?_⟩
    · change (encode (lower instruction)).length + index < (bytes (lower instruction :: rest.map lower)).length
      simp only [bytes_cons, List.length_append]
      omega
    · rw [next_pc_bits cpu (lower instruction) (rest.map lower) s ready.2.1] at same
      simpa only [Nat.add_assoc] using same
  | environment => exact inside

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

/-- One ORIGINAL physical memory/FIFO machine, with separate CPU control
contexts. Context.memory is always refreshed by cpuView from that same machine;
it is not another physical heap. No CPU count or scheduler policy is added. -/
structure Global (Source : Type) where
  memory : NativeCells.Machine
  contexts : Nat → List Source × X86Immediate.Machine

def cpuView {Source : Type} (s : Global Source) (cpu : Nat) : List Source × State :=
  ((s.contexts cpu).1, (s.memory, X86Store.view s.memory cpu (s.contexts cpu).2))

def consume {Source : Type} (lower : Source → Instruction) (s : Global Source) (cpu : Nat)
    (instruction : Source) (rest : List Source) : Global Source :=
  let advanced := next cpu (lower instruction) (cpuView s cpu).2
  ⟨advanced.1, put s.contexts cpu (rest, advanced.2)⟩

def globalCode {Source : Type} (lower : Source → Instruction) (s : Global Source) (address : NativeCells.Cell) : Prop :=
  ∃ cpu, codeCells (s.contexts cpu).2.pc ((s.contexts cpu).1.map lower) address

def GlobalReady {Source : Type} (lower : Source → Instruction) (s : Global Source) : Prop :=
  ∀ cpu, Ready lower cpu (cpuView s cpu)

/-- Representation update at an already executed native boundary. Physical
state/context are the actual instruction endpoint; this is not a new ISA step. -/
def replaceContext {Source : Type} (s : Global Source) (cpu : Nat) (program : List Source) (actual : State) : Global Source :=
  ⟨actual.1, put s.contexts cpu (program, actual.2)⟩

theorem replace_context {Source : Type} (s : Global Source) (cpu : Nat) (program : List Source) (actual : State) :
    (replaceContext s cpu program actual).contexts cpu = (program, actual.2) := by simp [replaceContext, put]

theorem replace_other {Source : Type} (s : Global Source) (cpu other : Nat) (program : List Source) (actual : State)
    (different : other ≠ cpu) : (replaceContext s cpu program actual).contexts other = s.contexts other := by
  simp [replaceContext, put, different]

/-- Refresh only the redundant local DATA view at an existing boundary.
Every cpuView is identical; this is not an ISA instruction or memory event. -/
def refresh {Source : Type} (s : Global Source) (cpu : Nat) : Global Source :=
  replaceContext s cpu (s.contexts cpu).1 (cpuView s cpu).2

theorem refresh_cpuView {Source : Type} (s : Global Source) (cpu other : Nat) :
    cpuView (refresh s cpu) other = cpuView s other := by
  by_cases same : other = cpu <;> simp [refresh, cpuView, replaceContext, put, X86Store.view, same]

theorem refresh_context {Source : Type} (s : Global Source) (cpu : Nat) :
    (refresh s cpu).contexts cpu = ((s.contexts cpu).1, X86Store.view s.memory cpu (s.contexts cpu).2) :=
  replace_context s cpu _ _

theorem refresh_ready {Source : Type} (lower : Source → Instruction) (s : Global Source) (cpu : Nat)
    (ready : GlobalReady lower s) : GlobalReady lower (refresh s cpu) := by
  intro other
  rw [refresh_cpuView]
  exact ready other

theorem refresh_code {Source : Type} (lower : Source → Instruction) (s : Global Source) (cpu : Nat) (cell : NativeCells.Cell) :
    globalCode lower (refresh s cpu) cell ↔ globalCode lower s cell := by
  apply exists_congr
  intro other
  by_cases same : other = cpu <;> simp [refresh, replaceContext, cpuView, X86Store.view, put, same]

theorem protected_image (regionCells : NativeCells.Cell → Prop) (before after : NativeCells.Machine)
    (one two : Nat) (program : List Instruction) (context : X86Immediate.Machine)
    (image : Image one program (before, context)) (fits : Fits program context.pc)
    (covered : ∀ cell, codeCells context.pc program cell → regionCells cell)
    (first : NativeCells.Protected regionCells before) (second : NativeCells.Protected regionCells after)
    (same : ∀ cell, regionCells cell → after.memory cell = before.memory cell) : Image two program (after, context) := by
  intro index small
  have inside : context.pc.toNat + index < 2^64 := by unfold Fits at fits; omega
  rw [NativeCells.protected_byte_frame regionCells before after one two (context.pc.toNat + index) inside
    (covered _ ⟨index, small, rfl⟩) first second same]
  exact image index small

theorem replace_ready {Source : Type} (lower : Source → Instruction) (s : Global Source) (cpu : Nat)
    (program : List Source) (actual : State) (regionCells : NativeCells.Cell → Prop)
    (ready : GlobalReady lower s)
    (first : NativeCells.Protected regionCells s.memory) (second : NativeCells.Protected regionCells actual.1)
    (same : ∀ cell, regionCells cell → actual.1.memory cell = s.memory.memory cell)
    (oldCode : ∀ cell, globalCode lower s cell → regionCells cell)
    (newCode : ∀ cell, codeCells actual.2.pc (program.map lower) cell → regionCells cell)
    (image : Image cpu (program.map lower) (s.memory, actual.2)) (fits : Fits (program.map lower) actual.2.pc)
    (separate : Separated actual.2.pc (program.map lower)) : GlobalReady lower (replaceContext s cpu program actual) := by
  intro other
  by_cases equal : other = cpu
  · subst other
    simp only [cpuView, replaceContext, put, if_pos rfl]
    refine ⟨?_, fits, separate, ?_⟩
    · change Image cpu (program.map lower) (actual.1, X86Store.view actual.1 cpu actual.2)
      exact protected_image regionCells s.memory actual.1 cpu cpu (program.map lower) actual.2 image fits newCode first second same
    · exact NativeCells.protected_mono regionCells _ actual.1 newCode second
  · have original := ready other
    have covered : ∀ cell, codeCells (s.contexts other).2.pc ((s.contexts other).1.map lower) cell → regionCells cell :=
      fun cell inside => oldCode cell ⟨other, inside⟩
    simp only [cpuView, replaceContext, put, if_neg equal]
    exact ⟨protected_image regionCells s.memory actual.1 other other _ (s.contexts other).2 original.1 original.2.1 covered first second same,
      original.2.1, original.2.2.1, NativeCells.protected_mono regionCells _ actual.1 covered second⟩

theorem frame_header_ready {Source : Type} (lower : Source → Instruction) (s : Global Source) (cpu : Nat)
    (program : List Source) (cell : NativeCells.Cell) (regionCells : NativeCells.Cell → Prop)
    (ready : GlobalReady lower s) (safe : NativeCells.Protected regionCells s.memory)
    (outside : ¬regionCells cell) (oldCode : ∀ point, globalCode lower s point → regionCells point)
    (newCode : ∀ point, codeCells ((s.contexts cpu).2.pc + 4) (program.map lower) point → regionCells point)
    (image : Image cpu (program.map lower) (s.memory, {(s.contexts cpu).2 with pc := (s.contexts cpu).2.pc + 4}))
    (fits : Fits (program.map lower) ((s.contexts cpu).2.pc + 4))
    (separate : Separated ((s.contexts cpu).2.pc + 4) (program.map lower)) :
    let actual := X86Store.frameHeader s.memory cpu (s.contexts cpu).2 cell
    GlobalReady lower (replaceContext s cpu program actual) ∧ NativeCells.Protected regionCells actual.1 := by
  let actual := X86Store.frameHeader s.memory cpu (s.contexts cpu).2 cell
  have written : ConcurrentFields.Written (NativeCells.Away regionCells)
      (some (NativeCells.logicalEvent (.store cpu cell ((s.contexts cpu).2.registers X86Control.rbp)))) := by
    intro point inside equal
    have same : point = cell := Fin.ext equal.symm
    subst point
    exact outside inside
  have kept := NativeCells.protected_step regionCells safe (X86TSO.Step.store s.memory cpu cell _) written
  have pc : actual.2.pc = (s.contexts cpu).2.pc + 4 := (X86Store.frame_header_effects s.memory cpu (s.contexts cpu).2 cell).1
  have code : ∀ point, codeCells actual.2.pc (program.map lower) point → regionCells point := by rw [pc]; exact newCode
  have actualImage : Image cpu (program.map lower) (s.memory, actual.2) := by
    intro index small
    change NativeCells.cpuBytes s.memory cpu (actual.2.pc.toNat + index) = _
    rw [pc]
    exact image index small
  exact ⟨replace_ready lower s cpu program actual regionCells ready safe kept.1 kept.2 oldCode code actualImage
    (by rw [pc]; exact fits) (by rw [pc]; exact separate), kept.1⟩

/-- The real LEAVE/RET endpoint has the same physical memory. Its caller
segment image is supplied in PRE-return memory at the proved return site;
no desired post-return Ready or fetched caller instruction is assumed. -/
theorem frame_return_ready {Source : Type} (lower : Source → Instruction) (s : Global Source) (cpu : Nat)
    (program : List Source) (saved ret : NativeCells.Cell) (target : Word) (regionCells : NativeCells.Cell → Prop)
    (ready : GlobalReady lower s) (safe : NativeCells.Protected regionCells s.memory)
    (frame : (s.contexts cpu).2.registers X86Control.rbp = NativeCells.address saved)
    (adjacent : NativeCells.address saved + 8 = NativeCells.address ret)
    (returnWord : X86TSO.read s.memory cpu ret = target)
    (oldCode : ∀ cell, globalCode lower s cell → regionCells cell)
    (newCode : ∀ cell, codeCells target (program.map lower) cell → regionCells cell)
    (image : Image cpu (program.map lower) (s.memory, {(s.contexts cpu).2 with pc := target}))
    (fits : Fits (program.map lower) target) (separate : Separated target (program.map lower)) :
    GlobalReady lower (replaceContext s cpu program (X86Store.frameReturn s.memory cpu (s.contexts cpu).2)) := by
  let actual := X86Store.frameReturn s.memory cpu (s.contexts cpu).2
  have pc : actual.2.pc = target := (X86Store.frame_return_effects s.memory cpu (s.contexts cpu).2 saved ret frame adjacent).2.1.trans returnWord
  have actualImage : Image cpu (program.map lower) (s.memory, actual.2) := by
    intro index small
    change NativeCells.cpuBytes s.memory cpu (actual.2.pc.toNat + index) = _
    rw [pc]
    exact image index small
  exact replace_ready lower s cpu program actual regionCells ready safe safe (fun _ _ => rfl) oldCode
    (by rw [pc]; exact newCode) actualImage (by rw [pc]; exact fits) (by rw [pc]; exact separate)

theorem next_view (cpu : Nat) (instruction : Instruction) (s : State) :
    X86Store.view (next cpu instruction s).1 cpu (next cpu instruction s).2 = (next cpu instruction s).2 := by
  cases instruction <;> rfl

theorem consume_local {Source : Type} (lower : Source → Instruction) (s : Global Source) (cpu : Nat)
    (instruction : Source) (rest : List Source) :
    cpuView (consume lower s cpu instruction rest) cpu = (rest, next cpu (lower instruction) (cpuView s cpu).2) := by
  simp only [cpuView, consume, put, if_pos rfl, ite_true]
  rw [next_view]

theorem consume_other {Source : Type} (lower : Source → Instruction) (s : Global Source) (cpu : Nat)
    (instruction : Source) (rest : List Source) (other : Nat) (different : other ≠ cpu) :
    (consume lower s cpu instruction rest).contexts other = s.contexts other := by
  simp [consume, put, different]

/-- Every participating CPU may issue a native field instruction. Code-writer
evidence covers ALL remaining code windows, not only the issuing CPU's image.
These are semantic proof inputs, not new runtime checks. -/
inductive GlobalStep {Source : Type} (lower : Source → Instruction) :
    Global Source → Option (X86TSO.Event NativeCells.Cell Word) → Global Source → Prop where
  | instruction (s : Global Source) (cpu : Nat) (instruction : Source) (rest : List Source)
      (head : (s.contexts cpu).1 = instruction :: rest)
      (resolved : X86Load.address (s.contexts cpu).2 (operand (lower instruction)) = NativeCells.address (cell (lower instruction)))
      (written : ConcurrentFields.Written (NativeCells.Away (globalCode lower s))
        (some (NativeCells.logicalEvent (observation cpu (lower instruction) (cpuView s cpu).2)))) :
      GlobalStep lower s (some (observation cpu (lower instruction) (cpuView s cpu).2)) (consume lower s cpu instruction rest)
  | environment (s : Global Source) (memory : NativeCells.Machine) (event)
      (actual : X86TSO.Step s.memory event memory)
      (written : ConcurrentFields.Written (NativeCells.Away (globalCode lower s)) (event.map NativeCells.logicalEvent)) :
      GlobalStep lower s event {s with memory := memory}

theorem global_written_local {Source : Type} (lower : Source → Instruction) (s : Global Source) (cpu : Nat)
    (event : Option (X86TSO.Event NativeCells.Cell Word))
    (written : ConcurrentFields.Written (NativeCells.Away (globalCode lower s)) (event.map NativeCells.logicalEvent)) :
    ConcurrentFields.Written (NativeCells.Away (codeCells (cpuView s cpu).2.2.pc (((cpuView s cpu).1).map lower)))
      (event.map NativeCells.logicalEvent) :=
  ConcurrentFields.written_mono _ _ _ (fun _ _ prior address inside => prior address ⟨cpu, inside⟩) written

theorem global_project_step {Source : Type} {lower : Source → Instruction} {s u event}
    (ready : GlobalReady lower s) (actual : GlobalStep lower s event u) (cpu : Nat) :
    InterleavedStep lower cpu (cpuView s cpu) event (cpuView u cpu) := by
  cases actual with
  | instruction selected instruction rest head resolved written =>
    by_cases same : cpu = selected
    · subst cpu
      rw [consume_local]
      have before : cpuView s selected = (instruction :: rest, (cpuView s selected).2) := by
        apply Prod.ext
        · exact head
        · rfl
      rw [before]
      exact .instruction instruction rest _ resolved
    · have chosen := ready selected
      have image : Image selected (lower instruction :: rest.map lower) (cpuView s selected).2 := by
        simpa only [cpuView, head, List.map_cons] using chosen.1
      have fits : Fits (lower instruction :: rest.map lower) (cpuView s selected).2.2.pc := by
        simpa only [cpuView, head, List.map_cons] using chosen.2.1
      have physical := X86Store.memory_step (instruction_step selected (lower instruction) (rest.map lower)
        (cpuView s selected).2 image fits resolved)
      have projected := InterleavedStep.environment (lower := lower) (cpu := cpu) ((s.contexts cpu).1) (cpuView s cpu).2
        (consume lower s selected instruction rest).memory _ physical (global_written_local lower s cpu _ written)
      simpa only [cpuView, consume_other lower s selected instruction rest cpu same] using projected
  | environment memory event actual written =>
    exact .environment _ _ memory event actual (global_written_local lower s cpu event written)

theorem global_step {Source : Type} {lower : Source → Instruction} {s u event}
    (ready : GlobalReady lower s) (actual : GlobalStep lower s event u) :
    GlobalReady lower u ∧ X86TSO.Step s.memory event u.memory := by
  refine ⟨fun cpu => (interleaved_step (ready cpu) (global_project_step ready actual cpu)).1, ?_⟩
  exact X86Store.memory_step (interleaved_step (ready 0) (global_project_step ready actual 0)).2

theorem global_execution {Source : Type} {lower : Source → Instruction} {s u trace}
    (ready : GlobalReady lower s) (actual : Execution (GlobalStep lower) s trace u) :
    GlobalReady lower u ∧ Execution X86TSO.Step s.memory trace u.memory := by
  induction actual with
  | nil => exact ⟨ready, .nil _⟩
  | cons first rest ih =>
    have head := global_step ready first
    have tail := ih head.1
    exact ⟨tail.1, .cons head.2 tail.2⟩

theorem global_code_step {Source : Type} {lower : Source → Instruction} {s u event}
    (ready : GlobalReady lower s) (actual : GlobalStep lower s event u) (cell : NativeCells.Cell)
    (inside : globalCode lower u cell) : globalCode lower s cell := by
  obtain ⟨cpu, inside⟩ := inside
  exact ⟨cpu, interleaved_code_step (ready cpu) (global_project_step ready actual cpu) cell inside⟩

theorem global_code_execution {Source : Type} {lower : Source → Instruction} {s u trace}
    (ready : GlobalReady lower s) (actual : Execution (GlobalStep lower) s trace u) (cell : NativeCells.Cell)
    (inside : globalCode lower u cell) : globalCode lower s cell := by
  induction actual with
  | nil => exact inside
  | cons first rest ih => exact global_code_step ready first cell (ih (global_step ready first).1 inside)

theorem global_project_execution {Source : Type} {lower : Source → Instruction} {s u trace}
    (ready : GlobalReady lower s) (actual : Execution (GlobalStep lower) s trace u) (cpu : Nat) :
    Execution (InterleavedStep lower cpu) (cpuView s cpu) trace (cpuView u cpu) := by
  induction actual with
  | nil => exact .nil _
  | cons first rest ih => exact .cons (global_project_step ready first cpu) (ih (global_step ready first).1)

theorem global_run {Source : Type} {lower : Source → Instruction} (states : Nat → Global Source)
    (labels : Nat → Option (X86TSO.Event NativeCells.Cell Word)) (initial : GlobalReady lower (states 0))
    (actual : Run (GlobalStep lower) states labels) :
    (∀ turn, GlobalReady lower (states turn)) ∧ Run X86TSO.Step (fun turn => (states turn).memory) labels := by
  have ready : ∀ turn, GlobalReady lower (states turn) := by
    intro turn
    induction turn with
    | zero => exact initial
    | succ turn ih => exact (global_step ih (actual turn)).1
  exact ⟨ready, fun turn => (global_step (ready turn) (actual turn)).2⟩

theorem global_cpu_run {Source : Type} {lower : Source → Instruction} (cpu : Nat) (states : Nat → Global Source)
    (labels : Nat → Option (X86TSO.Event NativeCells.Cell Word)) (initial : GlobalReady lower (states 0))
    (actual : Run (GlobalStep lower) states labels) :
    Run (InterleavedStep lower cpu) (fun turn => cpuView (states turn) cpu) labels := by
  have ready := (global_run states labels initial actual).1
  exact fun turn => global_project_step (ready turn) (actual turn) cpu

theorem global_ready_of_buffers {Source : Type} (lower : Source → Instruction) (s : Global Source)
    (images : ∀ cpu, Image cpu ((s.contexts cpu).1.map lower) (cpuView s cpu).2)
    (fits : ∀ cpu, Fits ((s.contexts cpu).1.map lower) (s.contexts cpu).2.pc)
    (separate : ∀ cpu, Separated (s.contexts cpu).2.pc ((s.contexts cpu).1.map lower))
    (buffers : ∀ owner write, write ∈ s.memory.buffers owner → ¬globalCode lower s write.1) : GlobalReady lower s := by
  intro cpu
  exact ready_of_buffers lower cpu _ _ (images cpu) (fits cpu) (separate cpu)
    (fun owner write member inside => buffers owner write member ⟨cpu, inside⟩)

theorem global_position {Source : Type} {lower : Source → Instruction} {s u trace}
    (ready : GlobalReady lower s) (actual : Execution (GlobalStep lower) s trace u) (cpu : Nat) :
    (u.contexts cpu).2.pc.toNat + (bytes ((u.contexts cpu).1.map lower)).length =
      (s.contexts cpu).2.pc.toNat + (bytes ((s.contexts cpu).1.map lower)).length := by
  induction actual with
  | nil => rfl
  | cons first rest ih =>
    exact (ih (global_step ready first).1).trans
      (interleaved_position_step (ready cpu) (global_project_step ready first cpu))

/-- Completion determines the actual end PC from the initial encoded window,
even when other CPUs execute between this CPU's instructions. -/
theorem global_completed_pc {Source : Type} {lower : Source → Instruction} {s u trace}
    (ready : GlobalReady lower s) (actual : Execution (GlobalStep lower) s trace u) (cpu : Nat)
    (done : (u.contexts cpu).1 = []) :
    (u.contexts cpu).2.pc = (s.contexts cpu).2.pc + BitVec.ofNat 64 (bytes ((s.contexts cpu).1.map lower)).length := by
  have position := global_position ready actual cpu
  simp only [done, List.map_nil, bytes, List.flatMap_nil, List.length_nil, Nat.add_zero] at position
  have bits := congrArg (BitVec.ofNat 64) position
  simpa only [BitVec.ofNat_toNat, BitVec.ofNat_add] using bits

theorem global_run_position {Source : Type} {lower : Source → Instruction} (cpu : Nat) (states : Nat → Global Source)
    (labels : Nat → Option (X86TSO.Event NativeCells.Cell Word)) (initial : GlobalReady lower (states 0))
    (actual : Run (GlobalStep lower) states labels) :
    ∀ turn, ((states turn).contexts cpu).2.pc.toNat + (bytes (((states turn).contexts cpu).1.map lower)).length =
      ((states 0).contexts cpu).2.pc.toNat + (bytes (((states 0).contexts cpu).1.map lower)).length :=
  interleaved_run_position cpu (fun turn => cpuView (states turn) cpu) labels (initial cpu)
    (global_cpu_run cpu states labels initial actual)

/-- Relocate an encoded image between CPU DATA views while all pending code
writes are absent. This is not a claim about real instruction-cache coherence. -/
theorem image_cpu (one two : Nat) (program : List Instruction) (s : State)
    (image : Image one program s) (fits : Fits program s.2.pc)
    (safe : NativeCells.Protected (codeCells s.2.pc program) s.1) : Image two program s := by
  intro index small
  have inside : s.2.pc.toNat + index < 2^64 := by unfold Fits at fits; omega
  rw [NativeCells.protected_bytes_cpu _ s.1 two one _ inside safe ⟨index, small, rfl⟩]
  exact image index small

/-- Model context migration uses the EXISTING scheduler permutation. The
physical memory and CPU FIFOs are unchanged. Actual native save/restore code
and ownership representation remain separate refinement obligations. -/
def migrate {Source : Type} (s : Global Source) (one two : Nat) : Global Source :=
  {s with contexts := fun cpu => s.contexts (ThreadScheduling.swap one two cpu)}

theorem migrate_storage {Source : Type} (s : Global Source) (one two : Nat) :
    (migrate s one two).memory = s.memory ∧ (migrate s one two).memory.buffers = s.memory.buffers := ⟨rfl, rfl⟩

theorem migrate_twice {Source : Type} (s : Global Source) (one two : Nat) :
    migrate (migrate s one two) one two = s := by
  cases s with
  | mk memory contexts =>
    simp only [migrate, ThreadScheduling.swap_twice]

theorem migrate_code {Source : Type} (lower : Source → Instruction) (s : Global Source) (one two : Nat)
    (address : NativeCells.Cell) : globalCode lower (migrate s one two) address ↔ globalCode lower s address := by
  constructor
  · rintro ⟨cpu, inside⟩
    exact ⟨ThreadScheduling.swap one two cpu, inside⟩
  · rintro ⟨cpu, inside⟩
    exact ⟨ThreadScheduling.swap one two cpu, by simpa only [migrate, ThreadScheduling.swap_twice] using inside⟩

theorem migrate_ready {Source : Type} (lower : Source → Instruction) (s : Global Source) (one two : Nat)
    (ready : GlobalReady lower s) : GlobalReady lower (migrate s one two) := by
  intro cpu
  let previous := ThreadScheduling.swap one two cpu
  have prior := ready previous
  exact ⟨image_cpu previous cpu _ (s.memory, (s.contexts previous).2) prior.1 prior.2.1 prior.2.2.2,
    prior.2.1, prior.2.2.1, prior.2.2.2⟩

inductive ScheduledEvent where
  | memory (event : X86TSO.Event NativeCells.Cell Word)
  | migration (one two : Nat)

/-- Trace-level location of an existing control context. Physical FIFO owners
are unchanged; this is not a native context-switch implementation. -/
def contextCPU : Option ScheduledEvent → Nat → Nat
  | some (.migration one two), cpu => ThreadScheduling.swap one two cpu
  | _, cpu => cpu

def destination (trace : List ScheduledEvent) (cpu : Nat) : Nat :=
  trace.foldl (fun current event => contextCPU (some event) current) cpu

theorem destination_label (event : Option ScheduledEvent) (trace : List ScheduledEvent) (cpu : Nat) :
    destination (event.toList ++ trace) cpu = destination trace (contextCPU event cpu) := by
  cases event <;> rfl

theorem destination_append (first second : List ScheduledEvent) (cpu : Nat) :
    destination (first ++ second) cpu = destination second (destination first cpu) := by
  simp only [destination, List.foldl_append]

theorem contextCPU_twice (event : Option ScheduledEvent) (cpu : Nat) :
    contextCPU event (contextCPU event cpu) = cpu := by
  cases event with
  | none => rfl
  | some event => cases event with
    | memory => rfl
    | migration one two => exact ThreadScheduling.swap_twice one two cpu

theorem destination_reverse (trace : List ScheduledEvent) (cpu : Nat) :
    destination trace.reverse (destination trace cpu) = cpu := by
  induction trace generalizing cpu with
  | nil => rfl
  | cons event rest ih =>
    rw [List.reverse_cons, destination_append]
    change contextCPU (some event) (destination rest.reverse (destination rest (contextCPU (some event) cpu))) = cpu
    rw [ih]
    exact contextCPU_twice (some event) cpu

/-- Composition of already proved global native instructions and the existing
scheduler's context permutation, not a new scheduler or ISA implementation. -/
inductive ScheduledStep {Source : Type} (lower : Source → Instruction) :
    Global Source → Option ScheduledEvent → Global Source → Prop where
  | data {s u event} (actual : GlobalStep lower s event u) : ScheduledStep lower s (event.map ScheduledEvent.memory) u
  | migration (s : Global Source) (one two : Nat) :
      ScheduledStep lower s (some (.migration one two)) (migrate s one two)

theorem scheduled_global_execution {Source : Type} {lower : Source → Instruction} {s u trace}
    (actual : Execution (GlobalStep lower) s trace u) :
    Execution (ScheduledStep lower) s (trace.map ScheduledEvent.memory) u := by
  induction actual with
  | nil => exact .nil _
  | @cons before middle after event trace first rest ih =>
    cases event <;> simpa only [List.map_cons, List.map_nil, List.nil_append, List.cons_append] using
      Execution.cons (ScheduledStep.data first) ih

def memoryLabel : Option ScheduledEvent → Option (X86TSO.Event NativeCells.Cell Word)
  | some (.memory event) => some event
  | _ => none

theorem scheduled_step {Source : Type} {lower : Source → Instruction} {s u event}
    (ready : GlobalReady lower s) (actual : ScheduledStep lower s event u) :
    GlobalReady lower u ∧ RuleTSO.WithIdle X86TSO.Step s.memory (memoryLabel event) u.memory := by
  cases actual with
  | data actual =>
    rename_i inner
    have effect := global_step ready actual
    exact ⟨effect.1, Or.inr (by cases inner <;> exact effect.2)⟩
  | migration one two => exact ⟨migrate_ready lower s one two ready, Or.inl ⟨rfl, rfl⟩⟩

theorem scheduled_position_step {Source : Type} {lower : Source → Instruction} {s u event}
    (ready : GlobalReady lower s) (actual : ScheduledStep lower s event u) (cpu : Nat) :
    (u.contexts (contextCPU event cpu)).2.pc.toNat + (bytes ((u.contexts (contextCPU event cpu)).1.map lower)).length =
      (s.contexts cpu).2.pc.toNat + (bytes ((s.contexts cpu).1.map lower)).length := by
  cases actual with
  | data first =>
    rename_i event
    have same := interleaved_position_step (ready cpu) (global_project_step ready first cpu)
    cases event <;> exact same
  | migration one two => simp only [contextCPU, migrate, ThreadScheduling.swap_twice]

theorem scheduled_code_step {Source : Type} {lower : Source → Instruction} {s u event}
    (ready : GlobalReady lower s) (actual : ScheduledStep lower s event u) (cell : NativeCells.Cell)
    (inside : globalCode lower u cell) : globalCode lower s cell := by
  cases actual with
  | data first => exact global_code_step ready first cell inside
  | migration one two => exact (migrate_code lower s one two cell).mp inside

theorem scheduled_code_execution {Source : Type} {lower : Source → Instruction} {s u trace}
    (ready : GlobalReady lower s) (actual : Execution (ScheduledStep lower) s trace u) (cell : NativeCells.Cell)
    (inside : globalCode lower u cell) : globalCode lower s cell := by
  induction actual with
  | nil => exact inside
  | cons first rest ih => exact scheduled_code_step ready first cell (ih (scheduled_step ready first).1 inside)

theorem scheduled_position {Source : Type} {lower : Source → Instruction} {s u trace}
    (ready : GlobalReady lower s) (actual : Execution (ScheduledStep lower) s trace u) (cpu : Nat) :
    (u.contexts (destination trace cpu)).2.pc.toNat + (bytes ((u.contexts (destination trace cpu)).1.map lower)).length =
      (s.contexts cpu).2.pc.toNat + (bytes ((s.contexts cpu).1.map lower)).length := by
  induction actual generalizing cpu with
  | nil => rfl
  | cons first rest ih =>
    rw [destination_label]
    exact (ih (scheduled_step ready first).1 (contextCPU _ cpu)).trans (scheduled_position_step ready first cpu)

theorem scheduled_completed_pc {Source : Type} {lower : Source → Instruction} {s u trace}
    (ready : GlobalReady lower s) (actual : Execution (ScheduledStep lower) s trace u) (cpu : Nat)
    (done : (u.contexts (destination trace cpu)).1 = []) :
    (u.contexts (destination trace cpu)).2.pc =
      (s.contexts cpu).2.pc + BitVec.ofNat 64 (bytes ((s.contexts cpu).1.map lower)).length := by
  have position := scheduled_position ready actual cpu
  simp only [done, List.map_nil, bytes, List.flatMap_nil, List.length_nil, Nat.add_zero] at position
  have bits := congrArg (BitVec.ofNat 64) position
  simpa only [BitVec.ofNat_toNat, BitVec.ofNat_add] using bits

def scheduledMemoryTrace (trace : List ScheduledEvent) : List (X86TSO.Event NativeCells.Cell Word) :=
  trace.flatMap (fun event => (memoryLabel (some event)).toList)

theorem scheduled_trace_append (event : Option ScheduledEvent) (trace : List ScheduledEvent) :
    scheduledMemoryTrace (event.toList ++ trace) = (memoryLabel event).toList ++ scheduledMemoryTrace trace := by
  cases event with
  | none => rfl
  | some event => cases event <;> simp [scheduledMemoryTrace, memoryLabel]

theorem scheduled_execution {Source : Type} {lower : Source → Instruction} {s u trace}
    (ready : GlobalReady lower s) (actual : Execution (ScheduledStep lower) s trace u) :
    GlobalReady lower u ∧ Execution (RuleTSO.WithIdle X86TSO.Step) s.memory (scheduledMemoryTrace trace) u.memory := by
  induction actual with
  | nil => exact ⟨ready, .nil _⟩
  | cons first rest ih =>
    have head := scheduled_step ready first
    have tail := ih head.1
    rw [scheduled_trace_append]
    exact ⟨tail.1, .cons head.2 tail.2⟩

theorem scheduled_memory_execution {Source : Type} {lower : Source → Instruction} {s u trace}
    (ready : GlobalReady lower s) (actual : Execution (ScheduledStep lower) s trace u) :
    Execution X86TSO.Step s.memory (scheduledMemoryTrace trace) u.memory :=
  TSORegions.erase_idles X86TSO.Step (scheduled_execution ready actual).2

theorem scheduled_run {Source : Type} {lower : Source → Instruction} (states : Nat → Global Source)
    (labels : Nat → Option ScheduledEvent) (initial : GlobalReady lower (states 0))
    (actual : Run (ScheduledStep lower) states labels) :
    (∀ turn, GlobalReady lower (states turn)) ∧
      Run (RuleTSO.WithIdle X86TSO.Step) (fun turn => (states turn).memory) (fun turn => memoryLabel (labels turn)) := by
  have ready : ∀ turn, GlobalReady lower (states turn) := by
    intro turn
    induction turn with
    | zero => exact initial
    | succ turn ih => exact (scheduled_step ih (actual turn)).1
  exact ⟨ready, fun turn => (scheduled_step (ready turn) (actual turn)).2⟩

theorem scheduled_protected_step {Source : Type} {lower : Source → Instruction} (regionCells : NativeCells.Cell → Prop)
    {s u event} (ready : GlobalReady lower s) (safe : NativeCells.Protected regionCells s.memory)
    (actual : ScheduledStep lower s event u)
    (written : ConcurrentFields.Written (NativeCells.Away regionCells) ((memoryLabel event).map NativeCells.logicalEvent)) :
    GlobalReady lower u ∧ NativeCells.Protected regionCells u.memory ∧
      ∀ cell, regionCells cell → u.memory.memory cell = s.memory.memory cell := by
  have next := scheduled_step ready actual
  have kept := NativeCells.protected_idle_step regionCells safe next.2 written
  exact ⟨next.1, kept.1, kept.2⟩

/-- The protected region is FIXED and may include inactive caller/return code,
not merely this state's active remaining-program union. -/
theorem scheduled_protected_execution {Source : Type} {lower : Source → Instruction} (regionCells : NativeCells.Cell → Prop)
    {s u trace} (ready : GlobalReady lower s) (safe : NativeCells.Protected regionCells s.memory)
    (actual : Execution (ScheduledStep lower) s trace u)
    (writers : ∀ event ∈ trace, ConcurrentFields.Written (NativeCells.Away regionCells) ((memoryLabel (some event)).map NativeCells.logicalEvent)) :
    GlobalReady lower u ∧ NativeCells.Protected regionCells u.memory ∧
      ∀ cell, regionCells cell → u.memory.memory cell = s.memory.memory cell := by
  induction actual with
  | nil => exact ⟨ready, safe, fun _ _ => rfl⟩
  | @cons s middle u event trace first rest ih =>
    have written : ConcurrentFields.Written (NativeCells.Away regionCells) ((memoryLabel event).map NativeCells.logicalEvent) := by
      cases event with
      | none => trivial
      | some event => exact writers event (by simp)
    have next := scheduled_protected_step regionCells ready safe first written
    have tail := ih next.1 next.2.1 (fun observed member => writers observed (by simp [member]))
    exact ⟨tail.1, tail.2.1, fun cell inside => (tail.2.2 cell inside).trans (next.2.2 cell inside)⟩

theorem scheduled_protected_run {Source : Type} {lower : Source → Instruction} (regionCells : NativeCells.Cell → Prop)
    (states : Nat → Global Source) (labels : Nat → Option ScheduledEvent)
    (ready : GlobalReady lower (states 0)) (safe : NativeCells.Protected regionCells (states 0).memory)
    (actual : Run (ScheduledStep lower) states labels)
    (writers : ∀ turn, ConcurrentFields.Written (NativeCells.Away regionCells) ((memoryLabel (labels turn)).map NativeCells.logicalEvent)) :
    ∀ turn, GlobalReady lower (states turn) ∧ NativeCells.Protected regionCells (states turn).memory ∧
      ∀ cell, regionCells cell → (states turn).memory.memory cell = (states 0).memory.memory cell := by
  intro turn
  induction turn with
  | zero => exact ⟨ready, safe, fun _ _ => rfl⟩
  | succ turn ih =>
    have next := scheduled_protected_step regionCells ih.1 ih.2.1 (actual turn) (writers turn)
    exact ⟨next.1, next.2.1, fun cell inside => (next.2.2 cell inside).trans (ih.2.2 cell inside)⟩

/-- Arbitrary raw code bytes, including a dormant caller's return/epilogue
window, need not be expressible as the active field-only instruction list. -/
theorem scheduled_saved_bytes {Source : Type} {lower : Source → Instruction} (regionCells : NativeCells.Cell → Prop)
    {s u trace} (ready : GlobalReady lower s) (safe : NativeCells.Protected regionCells s.memory)
    (actual : Execution (ScheduledStep lower) s trace u)
    (writers : ∀ event ∈ trace, ConcurrentFields.Written (NativeCells.Away regionCells) ((memoryLabel (some event)).map NativeCells.logicalEvent))
    (encoded : List Bytes.Byte) (origin : Word) (one two : Nat)
    (fits : origin.toNat + encoded.length ≤ 2^64)
    (covered : ∀ index, index < encoded.length → ∀ cell : NativeCells.Cell, (origin.toNat + index) / 8 = cell.val → regionCells cell)
    (image : ∀ index, index < encoded.length → NativeCells.cpuBytes s.memory one (origin.toNat + index) = encoded[index]!) :
    ∀ index, index < encoded.length → NativeCells.cpuBytes u.memory two (origin.toNat + index) = encoded[index]! := by
  have kept := scheduled_protected_execution regionCells ready safe actual writers
  intro index small
  have inside : origin.toNat + index < 2^64 := by omega
  rw [NativeCells.protected_byte_frame regionCells s.memory u.memory one two (origin.toNat + index) inside
    (covered index small _ rfl) safe kept.2.1 kept.2.2]
  exact image index small

theorem scheduled_saved_bytes_run {Source : Type} {lower : Source → Instruction} (regionCells : NativeCells.Cell → Prop)
    (states : Nat → Global Source) (labels : Nat → Option ScheduledEvent)
    (ready : GlobalReady lower (states 0)) (safe : NativeCells.Protected regionCells (states 0).memory)
    (actual : Run (ScheduledStep lower) states labels)
    (writers : ∀ turn, ConcurrentFields.Written (NativeCells.Away regionCells) ((memoryLabel (labels turn)).map NativeCells.logicalEvent))
    (encoded : List Bytes.Byte) (origin : Word) (one : Nat) (fits : origin.toNat + encoded.length ≤ 2^64)
    (covered : ∀ index, index < encoded.length → ∀ cell : NativeCells.Cell, (origin.toNat + index) / 8 = cell.val → regionCells cell)
    (image : ∀ index, index < encoded.length → NativeCells.cpuBytes (states 0).memory one (origin.toNat + index) = encoded[index]!) :
    ∀ turn reader index, index < encoded.length →
      NativeCells.cpuBytes (states turn).memory reader (origin.toNat + index) = encoded[index]! := by
  have kept := scheduled_protected_run regionCells states labels ready safe actual writers
  intro turn reader index small
  have inside : origin.toNat + index < 2^64 := by omega
  rw [NativeCells.protected_byte_frame regionCells (states 0).memory (states turn).memory one reader
    (origin.toNat + index) inside (covered index small _ rfl) safe (kept turn).2.1 (kept turn).2.2]
  exact image index small

end Replacement.X86Program
