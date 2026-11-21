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

/-- CALL's implicit aligned stack store uses the SAME physical CPU FIFO as
ordinary STORE. This is the pre-prologue architectural effect only. -/
def callIssue (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (offset : BitVec 32) (cell : NativeCells.Cell) : NativeCells.Machine × X86Immediate.Machine :=
  let next := X86TSO.enqueue s cpu (cell, context.pc + 5)
  (next, view next cpu {context with
    pc := context.pc + 5 + offset.signExtend 64
    registers := put context.registers X86Control.rsp (context.registers X86Control.rsp - 8)})

def returnIssue (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine) :
    NativeCells.Machine × X86Immediate.Machine :=
  (s, X86Control.execute .ret 1 (view s cpu context))

/-- An aligned normal-word LOAD/STORE and direct CALL/RET fragment, not a
production admission test. Other physical memory events reuse existing TSO. The local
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
  | call (s : NativeCells.Machine) (context : X86Immediate.Machine) (offset : BitVec 32) (cell : NativeCells.Cell)
      (fetched : X86Control.FetchedCall (view s cpu context) offset)
      (stack : context.registers X86Control.rsp - 8 = NativeCells.address cell) :
      Step cpu (s, context) (some (.store cpu cell (context.pc + 5))) (callIssue s cpu context offset cell)
  | ret (s : NativeCells.Machine) (context : X86Immediate.Machine) (cell : NativeCells.Cell)
      (fetched : X86Control.Fetched (view s cpu context) .ret)
      (stack : context.registers X86Control.rsp = NativeCells.address cell) :
      Step cpu (s, context) (some (.load cpu cell (X86TSO.read s cpu cell))) (returnIssue s cpu context)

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
  | call s context offset cell fetched stack => exact .store s cpu cell _
  | ret s context cell fetched stack => exact .load s cpu cell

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

theorem call_stack_cell (context : X86Immediate.Machine)
    (enough : 8 ≤ (context.registers X86Control.rsp).toNat)
    (aligned : (context.registers X86Control.rsp).toNat % 8 = 0) :
    ∃ cell : NativeCells.Cell, context.registers X86Control.rsp - 8 = NativeCells.address cell ∧
      (context.registers X86Control.rsp).toNat = (NativeCells.address cell).toNat + 8 := by
  have nowrap : (context.registers X86Control.rsp - 8).toNat = (context.registers X86Control.rsp).toNat - 8 := by
    exact BitVec.toNat_sub_of_le (by simpa [BitVec.le_def] using enough)
  obtain ⟨cell, same⟩ := NativeCells.address_complete (context.registers X86Control.rsp - 8)
    (by rw [nowrap]; omega)
  refine ⟨cell, same.symm, ?_⟩
  rw [same, nowrap]
  omega

theorem call_effects (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (offset : BitVec 32) (cell : NativeCells.Cell) :
    let next := callIssue s cpu context offset cell
    next.2.pc = context.pc + 5 + offset.signExtend 64 ∧
      next.2.registers = put context.registers X86Control.rsp (context.registers X86Control.rsp - 8) ∧
      next.2.flags = context.flags ∧ next.1.memory = s.memory ∧
      next.1.buffers cpu = s.buffers cpu ++ [(cell, context.pc + 5)] ∧
      X86Control.readWord next.2.memory (NativeCells.address cell) = context.pc + 5 := by
  refine ⟨rfl, rfl, rfl, rfl, ?_, ?_⟩
  · simp [callIssue, X86TSO.enqueue, put]
  · exact (NativeCells.forwarded_bytes _ cpu cell).trans (X86TSO.read_enqueue_same s cpu cell _)

theorem call_other_cpu (s : NativeCells.Machine) (cpu other : Nat) (context : X86Immediate.Machine)
    (offset : BitVec 32) (cell : NativeCells.Cell) (different : other ≠ cpu) :
    (callIssue s cpu context offset cell).1.buffers other = s.buffers other ∧
      X86TSO.read (callIssue s cpu context offset cell).1 other cell = X86TSO.read s other cell := by
  exact ⟨by simp [callIssue, X86TSO.enqueue, put, different], X86TSO.read_enqueue_other s cpu other _ cell different⟩

theorem call_private_window (window : NativeCells.Window) (s : NativeCells.Machine) (cpu : Nat)
    (context : X86Immediate.Machine) (offset : BitVec 32) (cell : NativeCells.Cell)
    (privateSlot : NativeCells.select window cell = none) :
    NativeCells.project window (callIssue s cpu context offset cell).1 = NativeCells.project window s :=
  TSORegions.enqueue_outside (NativeCells.region window) BitVec.toNat s cpu (context.pc + 5) privateSlot

theorem call_instruction (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (offset : BitVec 32) (cell : NativeCells.Cell)
    (fetched : X86Control.FetchedCall (view s cpu context) offset)
    (stack : context.registers X86Control.rsp - 8 = NativeCells.address cell) :
    X86Control.decodeCall (X86Immediate.code (view s cpu context)) = some offset ∧
      Step cpu (s, context) (some (.store cpu cell (context.pc + 5))) (callIssue s cpu context offset cell) :=
  ⟨X86Control.call_decoded _ offset fetched, .call s context offset cell fetched stack⟩

theorem return_effects (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (cell : NativeCells.Cell) (stack : context.registers X86Control.rsp = NativeCells.address cell) :
    let next := returnIssue s cpu context
    next.1 = s ∧ next.2.pc = X86TSO.read s cpu cell ∧
      next.2.registers = put context.registers X86Control.rsp (context.registers X86Control.rsp + 8) ∧
      next.2.flags = context.flags ∧ next.2.memory = NativeCells.cpuBytes s cpu := by
  refine ⟨rfl, ?_, rfl, rfl, rfl⟩
  change X86Control.readWord (NativeCells.cpuBytes s cpu) (context.registers X86Control.rsp) = _
  rw [stack, NativeCells.forwarded_bytes]

theorem return_instruction (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (cell : NativeCells.Cell) (fetched : X86Control.Fetched (view s cpu context) .ret)
    (stack : context.registers X86Control.rsp = NativeCells.address cell) :
    X86Control.tick (view s cpu context) = some (returnIssue s cpu context).2 ∧
      Step cpu (s, context) (some (.load cpu cell (X86TSO.read s cpu cell))) (returnIssue s cpu context) :=
  ⟨X86Control.fetched_tick _ .ret fetched, .ret s context cell fetched stack⟩

/-- Even before any stack store commits, RET reads CALL's newest own queued
return address. No empty-buffer or sequential-consistency premise is used. -/
theorem call_return (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (offset : BitVec 32) (cell : NativeCells.Cell)
    (callFetched : X86Control.FetchedCall (view s cpu context) offset)
    (stack : context.registers X86Control.rsp - 8 = NativeCells.address cell)
    (retFetched : X86Control.Fetched (view (callIssue s cpu context offset cell).1 cpu
      (callIssue s cpu context offset cell).2) .ret) :
    let called := callIssue s cpu context offset cell
    let returned := returnIssue called.1 cpu called.2
    Execution (Step cpu) (s, context) [.store cpu cell (context.pc + 5), .load cpu cell (context.pc + 5)] returned ∧
      returned.2.pc = context.pc + 5 ∧ returned.2.registers = context.registers ∧
      returned.2.flags = context.flags ∧ returned.1 = called.1 := by
  have slot : (callIssue s cpu context offset cell).2.registers X86Control.rsp = NativeCells.address cell := by
    simpa [callIssue, view, put] using stack
  have read : X86TSO.read (callIssue s cpu context offset cell).1 cpu cell = context.pc + 5 :=
    X86TSO.read_enqueue_same s cpu cell _
  have returned := return_effects (callIssue s cpu context offset cell).1 cpu (callIssue s cpu context offset cell).2 cell slot
  refine ⟨Execution.cons (Step.call s context offset cell callFetched stack)
    (Execution.cons (step := Step cpu) (a := some (X86TSO.Event.load cpu cell (context.pc + 5))) ?_ (Execution.nil _)),
    returned.2.1.trans read, ?_, rfl, rfl⟩
  · rw [← read]
    exact .ret _ _ cell retFetched slot
  · funext register
    by_cases same : register = X86Control.rsp <;>
      simp [returnIssue, callIssue, view, X86Control.execute, put, same, BitVec.sub_add_cancel]

/-- Lift an ORIGINAL physical history; only the CPU data byte view is refreshed.
This is not a second environment executor. -/
theorem environment_execution {before after trace} (cpu : Nat) (context : X86Immediate.Machine)
    (actual : Execution X86TSO.Step before trace after) :
    Execution (Step cpu) (before, view before cpu context) trace (after, view after cpu context) := by
  induction actual with
  | nil => exact .nil _
  | @cons before middle after event trace first rest ih =>
    have action := Step.environment (cpu := cpu) before middle (view before cpu context) event first
    exact .cons (by simpa [view] using action) ih

def callCommitted (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine) (cell : NativeCells.Cell) : NativeCells.Machine :=
  ⟨put (X86TSO.applyWrites (s.buffers cpu) s.memory) cell (context.pc + 5), put s.buffers cpu []⟩

/-- A chosen finite flush of the entire old FIFO followed by CALL's write.
This existence result asserts neither fairness nor eventual global drain. -/
theorem call_flushes (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (offset : BitVec 32) (cell : NativeCells.Cell) :
    Execution (Step cpu) (callIssue s cpu context offset cell) []
      (callCommitted s cpu context cell, view (callCommitted s cpu context cell) cpu (callIssue s cpu context offset cell).2) ∧
      X86TSO.read (callCommitted s cpu context cell) cpu cell = context.pc + 5 ∧
      (callCommitted s cpu context cell).buffers cpu = [] := by
  refine ⟨?_, ?_, by simp [callCommitted, put]⟩
  · have history := environment_execution cpu (callIssue s cpu context offset cell).2
      (X86TSO.flush_after_enqueue s cpu (cell, context.pc + 5))
    simpa [callIssue, view, callCommitted] using history
  · simp [X86TSO.read, callCommitted, put, X86TSO.pending]

theorem call_flushed_return (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (offset : BitVec 32) (cell : NativeCells.Cell)
    (callFetched : X86Control.FetchedCall (view s cpu context) offset)
    (stack : context.registers X86Control.rsp - 8 = NativeCells.address cell)
    (retFetched : X86Control.Fetched (view (callCommitted s cpu context cell) cpu
      (callIssue s cpu context offset cell).2) .ret) :
    let called := callIssue s cpu context offset cell
    let committed := callCommitted s cpu context cell
    let ready := view committed cpu called.2
    let returned := returnIssue committed cpu ready
    Execution (Step cpu) (s, context) [.store cpu cell (context.pc + 5), .load cpu cell (context.pc + 5)] returned ∧
      returned.2.pc = context.pc + 5 ∧ returned.2.registers = context.registers ∧
      returned.1.buffers cpu = [] ∧ returned.1.memory cell = context.pc + 5 := by
  have history := call_flushes s cpu context offset cell
  have slot : (view (callCommitted s cpu context cell) cpu (callIssue s cpu context offset cell).2).registers X86Control.rsp = NativeCells.address cell := by
    simpa [view, callIssue, put] using stack
  have action : Step cpu (callCommitted s cpu context cell, view (callCommitted s cpu context cell) cpu (callIssue s cpu context offset cell).2)
      (some (.load cpu cell (context.pc + 5)))
      (returnIssue (callCommitted s cpu context cell) cpu (view (callCommitted s cpu context cell) cpu (callIssue s cpu context offset cell).2)) := by
    rw [← history.2.1]
    exact .ret _ _ cell retFetched slot
  have suffix := history.1.append (Execution.cons action (Execution.nil _))
  have result := return_effects (callCommitted s cpu context cell) cpu
    (view (callCommitted s cpu context cell) cpu (callIssue s cpu context offset cell).2) cell slot
  refine ⟨Execution.cons (.call s context offset cell callFetched stack) suffix, result.2.1.trans history.2.1,
    ?_, history.2.2, ?_⟩
  · funext register
    by_cases same : register = X86Control.rsp <;>
      simp [returnIssue, callIssue, view, X86Control.execute, put, same, BitVec.sub_add_cancel]
  · simp [returnIssue, callCommitted, put]

end Replacement.X86Store
