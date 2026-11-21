import Core.X86Load
import Core.NativeCells

namespace Replacement.X86Store
open X86Immediate

/-- The ModR/M reg field is the STORE source, using the EXACT existing
base/displacement codec; only opcode89 differs from LOAD's8b. -/
abbrev Instruction := X86Load.Instruction
abbrev encode := X86Load.encodeOpcode 0x89
abbrev decode := X86Load.decodeOpcode 0x89

def Fetched (s : X86Immediate.Machine) (instruction : Instruction) : Prop :=
  ∀ index, index < (encode instruction).length → X86Immediate.code s index = (encode instruction)[index]!

theorem decode_encoded (instruction : Instruction) (bytes : Nat → Bytes.Byte)
    (fetched : ∀ index, index < (encode instruction).length → bytes index = (encode instruction)[index]!) :
    decode bytes = some (instruction, (encode instruction).length) :=
  X86Load.decode_opcode_encoded 0x89 instruction bytes fetched

/-- The per-CPU DATA byte view is derived from the one physical memory and
its ORIGINAL CPU FIFO. Code fetch/cache correspondence is still separate. -/
def view (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine) : X86Immediate.Machine :=
  {context with memory := NativeCells.cpuBytes s cpu}

def issue (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (instruction : Instruction) (cell : NativeCells.Cell) : NativeCells.Machine × X86Immediate.Machine :=
  let next := X86TSO.enqueue s cpu (cell, context.registers instruction.target)
  (next, view next cpu {context with pc := context.pc + BitVec.ofNat 64 (encode instruction).length})

/-- An aligned normal-word LOAD/STORE fragment, not a production admission test.
All other physical memory events reuse existing TSO directly. The local
context is the issuing context only; native scheduler/context binding remains
external, as do instruction fetch and all non-modeled unaligned/partial stores. -/
inductive Step (cpu : Nat) : (NativeCells.Machine × X86Immediate.Machine) →
    Option (X86TSO.Event NativeCells.Cell Word) → (NativeCells.Machine × X86Immediate.Machine) → Prop where
  | store (s : NativeCells.Machine) (context : X86Immediate.Machine) (instruction : Instruction) (cell : NativeCells.Cell)
      (fetched : Fetched (view s cpu context) instruction)
      (resolved : X86Load.address context instruction = NativeCells.address cell) :
      Step cpu (s, context) (some (.store cpu cell (context.registers instruction.target))) (issue s cpu context instruction cell)
  | load (s : NativeCells.Machine) (context : X86Immediate.Machine) (instruction : X86Load.Instruction)
      (cell : NativeCells.Cell) (fetched : X86Load.Fetched (view s cpu context) instruction)
      (resolved : X86Load.address context instruction = NativeCells.address cell) :
      Step cpu (s, context) (some (.load cpu cell (X86TSO.read s cpu cell)))
        (s, X86Load.execute instruction (X86Load.encode instruction).length (view s cpu context))
  | environment (s next : NativeCells.Machine) (context : X86Immediate.Machine) (event)
      (actual : X86TSO.Step s event next) : Step cpu (s, context) event (next, view next cpu context)

theorem store_decoded (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (instruction : Instruction) (fetched : Fetched (view s cpu context) instruction) :
    decode (X86Immediate.code (view s cpu context)) = some (instruction, (encode instruction).length) :=
  decode_encoded instruction _ fetched

theorem issue_effects (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (instruction : Instruction) (cell : NativeCells.Cell) :
    let next := issue s cpu context instruction cell
    next.2.pc = context.pc + BitVec.ofNat 64 (encode instruction).length ∧
      next.2.registers = context.registers ∧ next.2.flags = context.flags ∧
      next.1.memory = s.memory ∧
      next.1.buffers cpu = s.buffers cpu ++ [(cell, context.registers instruction.target)] ∧
      X86Control.readWord next.2.memory (NativeCells.address cell) = context.registers instruction.target := by
  refine ⟨rfl, rfl, rfl, rfl, ?_, ?_⟩
  · simp [issue, X86TSO.enqueue, put]
  · exact (NativeCells.forwarded_bytes _ cpu cell).trans (X86TSO.read_enqueue_same s cpu cell _)

theorem memory_step {cpu before after event} (actual : Step cpu before event after) :
    X86TSO.Step before.1 event after.1 := by
  cases actual with
  | store s context instruction cell fetched resolved => exact .store s cpu cell _
  | load s context instruction cell fetched resolved => exact .load s cpu cell
  | environment s next context event actual => exact actual

theorem memory_execution {cpu before after trace} (actual : Execution (Step cpu) before trace after) :
    Execution X86TSO.Step before.1 trace after.1 := by
  induction actual with
  | nil => exact .nil _
  | cons first rest ih => exact .cons (memory_step first) ih

theorem memory_run (cpu : Nat) (states : Nat → NativeCells.Machine × X86Immediate.Machine)
    (labels : Nat → Option (X86TSO.Event NativeCells.Cell Word)) (actual : Run (Step cpu) states labels) :
    Run X86TSO.Step (fun turn => (states turn).1) labels := fun turn => memory_step (actual turn)

theorem window_execution (window : NativeCells.Window) {cpu before after trace}
    (actual : Execution (Step cpu) before trace after) :
    Execution X86TSO.Step (NativeCells.project window before.1)
      (TSORegions.projectTrace (NativeCells.region window) BitVec.toNat trace) (NativeCells.project window after.1) :=
  NativeCells.project_execution window (memory_execution actual)

/-- LOAD's old fetched-byte semantics reads the EXACT data-forwarded view.
The result agrees with physical TSO newest-store forwarding, not just committed
bytes. This does not assert that an instruction cache forwards pending code. -/
theorem forwarded_native_load (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (instruction : X86Load.Instruction) (cell : NativeCells.Cell)
    (fetched : X86Load.Fetched (view s cpu context) instruction)
    (resolved : X86Load.address context instruction = NativeCells.address cell) :
    let next := X86Load.execute instruction (X86Load.encode instruction).length (view s cpu context)
    X86Load.tick (view s cpu context) = some next ∧
      next.registers instruction.target = X86TSO.read s cpu cell ∧
      X86TSO.Step s (some (.load cpu cell (next.registers instruction.target))) s := by
  have localStep := X86Load.fetched_tick (view s cpu context) instruction fetched
  have localRead := (X86Load.execute_effects (view s cpu context) instruction (X86Load.encode instruction).length).1
  have addressSame : X86Load.address (view s cpu context) instruction = NativeCells.address cell := resolved
  rw [addressSame] at localRead
  have result := localRead.trans (NativeCells.forwarded_bytes s cpu cell)
  exact ⟨localStep, result, by rw [result]; exact .load s cpu cell⟩

theorem load_step (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (instruction : X86Load.Instruction) (cell : NativeCells.Cell)
    (fetched : X86Load.Fetched (view s cpu context) instruction)
    (resolved : X86Load.address context instruction = NativeCells.address cell) :
    let next := X86Load.execute instruction (X86Load.encode instruction).length (view s cpu context)
    Step cpu (s, context) (some (.load cpu cell (X86TSO.read s cpu cell))) (s, next) ∧
      X86Load.tick (view s cpu context) = some next ∧
      next.registers instruction.target = X86TSO.read s cpu cell := by
  have actual := forwarded_native_load s cpu context instruction cell fetched resolved
  exact ⟨.load s context instruction cell fetched resolved, actual.1, actual.2.1⟩

/-- The entire physical shared state is unchanged by LOAD. Local PC, register
and flag effects reuse the existing native interpreter and original FIFO read. -/
theorem load_effects (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (instruction : X86Load.Instruction) (cell : NativeCells.Cell)
    (resolved : X86Load.address context instruction = NativeCells.address cell) :
    let next := X86Load.execute instruction (X86Load.encode instruction).length (view s cpu context)
    next.pc = context.pc + BitVec.ofNat 64 (X86Load.encode instruction).length ∧
      next.flags = context.flags ∧ next.memory = NativeCells.cpuBytes s cpu ∧
      next.registers = put context.registers instruction.target (X86TSO.read s cpu cell) := by
  refine ⟨rfl, rfl, rfl, ?_⟩
  change put context.registers instruction.target
    (X86Control.readWord (NativeCells.cpuBytes s cpu) (X86Load.address context instruction)) = _
  rw [resolved, NativeCells.forwarded_bytes]

end Replacement.X86Store
