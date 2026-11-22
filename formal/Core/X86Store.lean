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

def leaveIssue (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine) :
    NativeCells.Machine × X86Immediate.Machine :=
  (s, X86Control.execute .leave 1 (view s cpu context))

def pushIssue (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (source : Register) (cell : NativeCells.Cell) : NativeCells.Machine × X86Immediate.Machine :=
  let next := X86TSO.enqueue s cpu (cell, context.registers source)
  (next, view next cpu {context with
    pc := context.pc + BitVec.ofNat 64 (X86Control.pushBytes source).length
    registers := put context.registers X86Control.rsp (context.registers X86Control.rsp - 8)})

/-- An aligned normal-word LOAD/STORE, PUSH and direct CALL/LEAVE/RET fragment, not a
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
  | push (s : NativeCells.Machine) (context : X86Immediate.Machine) (source : Register) (cell : NativeCells.Cell)
      (fetched : X86Control.FetchedPush (view s cpu context) source)
      (stack : context.registers X86Control.rsp - 8 = NativeCells.address cell) :
      Step cpu (s, context) (some (.store cpu cell (context.registers source))) (pushIssue s cpu context source cell)
  | leave (s : NativeCells.Machine) (context : X86Immediate.Machine) (cell : NativeCells.Cell)
      (fetched : X86Control.Fetched (view s cpu context) .leave)
      (stack : context.registers X86Control.rbp = NativeCells.address cell) :
      Step cpu (s, context) (some (.load cpu cell (X86TSO.read s cpu cell))) (leaveIssue s cpu context)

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
  | push s context source cell fetched stack => exact .store s cpu cell _
  | leave s context cell fetched stack => exact .load s cpu cell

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

theorem call_protected (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (offset : BitVec 32) (cell : NativeCells.Cell)
    (safe : NativeCells.OtherProtected (fun target => target = cell) cpu s) :
    NativeCells.OtherProtected (fun target => target = cell) cpu (callIssue s cpu context offset cell).1 ∧
      X86TSO.read (callIssue s cpu context offset cell).1 cpu cell = context.pc + 5 :=
  ⟨NativeCells.other_protected_enqueue _ cpu cpu s (cell, context.pc + 5) safe (Or.inl rfl),
    X86TSO.read_enqueue_same s cpu cell _⟩

/-- The actual callee history may contain arbitrary original TSO events and
local instruction effects. No desired final return word is a premise. -/
theorem call_body_slot (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (offset : BitVec 32) (cell : NativeCells.Cell) {after trace}
    (safe : NativeCells.OtherProtected (fun target => target = cell) cpu s)
    (body : Execution (Step cpu) (callIssue s cpu context offset cell) trace after)
    (writers : ∀ event ∈ trace, ConcurrentFields.Written (NativeCells.Away (fun target => target = cell)) (some (NativeCells.logicalEvent event))) :
    NativeCells.OtherProtected (fun target => target = cell) cpu after.1 ∧
      X86Control.readWord (NativeCells.cpuBytes after.1 cpu) (NativeCells.address cell) = context.pc + 5 := by
  have initial := call_protected s cpu context offset cell safe
  have final := NativeCells.other_protected_execution (fun target => target = cell) cpu (memory_execution body) initial.1 writers
  exact ⟨final.1, (NativeCells.forwarded_bytes after.1 cpu cell).trans ((final.2 cell rfl).trans initial.2)⟩

theorem call_body_return (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (offset : BitVec 32) (cell : NativeCells.Cell) {after trace}
    (callFetched : X86Control.FetchedCall (view s cpu context) offset)
    (callStack : context.registers X86Control.rsp - 8 = NativeCells.address cell)
    (safe : NativeCells.OtherProtected (fun target => target = cell) cpu s)
    (body : Execution (Step cpu) (callIssue s cpu context offset cell) trace after)
    (writers : ∀ event ∈ trace, ConcurrentFields.Written (NativeCells.Away (fun target => target = cell)) (some (NativeCells.logicalEvent event)))
    (retFetched : X86Control.Fetched (view after.1 cpu after.2) .ret)
    (returnStack : after.2.registers X86Control.rsp = NativeCells.address cell) :
    Execution (Step cpu) (s, context)
      (.store cpu cell (context.pc + 5) :: (trace ++ [.load cpu cell (context.pc + 5)])) (returnIssue after.1 cpu after.2) ∧
      (returnIssue after.1 cpu after.2).2.pc = context.pc + 5 ∧
      (returnIssue after.1 cpu after.2).2.flags = after.2.flags ∧
      (returnIssue after.1 cpu after.2).1 = after.1 := by
  have slot := (call_body_slot s cpu context offset cell safe body writers).2
  have read : X86TSO.read after.1 cpu cell = context.pc + 5 := by rwa [NativeCells.forwarded_bytes] at slot
  have action : Step cpu after (some (.load cpu cell (context.pc + 5))) (returnIssue after.1 cpu after.2) := by
    rw [← read]
    exact .ret after.1 after.2 cell retFetched returnStack
  have suffix := body.append (Execution.cons action (Execution.nil _))
  have returned := return_effects after.1 cpu after.2 cell returnStack
  exact ⟨Execution.cons (.call s context offset cell callFetched callStack) suffix, returned.2.1.trans read, rfl, rfl⟩

theorem call_body_run (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (offset : BitVec 32) (cell : NativeCells.Cell)
    (states : Nat → NativeCells.Machine × X86Immediate.Machine)
    (labels : Nat → Option (X86TSO.Event NativeCells.Cell Word))
    (start : states 0 = callIssue s cpu context offset cell) (actual : Run (Step cpu) states labels)
    (safe : NativeCells.OtherProtected (fun target => target = cell) cpu s)
    (writers : ∀ turn, ConcurrentFields.Written (NativeCells.Away (fun target => target = cell)) ((labels turn).map NativeCells.logicalEvent)) :
    ∀ turn, NativeCells.OtherProtected (fun target => target = cell) cpu (states turn).1 ∧
      X86Control.readWord (NativeCells.cpuBytes (states turn).1 cpu) (NativeCells.address cell) = context.pc + 5 := by
  have initial := call_protected s cpu context offset cell safe
  have formed : NativeCells.OtherProtected (fun target => target = cell) cpu (states 0).1 := by simpa [start] using initial.1
  have history := NativeCells.other_protected_run (fun target => target = cell) cpu (fun turn => (states turn).1) labels
    (memory_run cpu states labels actual) formed writers
  intro turn
  refine ⟨(history turn).1, ?_⟩
  rw [NativeCells.forwarded_bytes, (history turn).2 cell rfl]
  change X86TSO.read (states 0).1 cpu cell = context.pc + 5
  rw [start]
  exact initial.2

theorem call_run_return (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (offset : BitVec 32) (cell : NativeCells.Cell)
    (states : Nat → NativeCells.Machine × X86Immediate.Machine)
    (labels : Nat → Option (X86TSO.Event NativeCells.Cell Word))
    (start : states 0 = callIssue s cpu context offset cell) (actual : Run (Step cpu) states labels)
    (safe : NativeCells.OtherProtected (fun target => target = cell) cpu s)
    (writers : ∀ turn, ConcurrentFields.Written (NativeCells.Away (fun target => target = cell)) ((labels turn).map NativeCells.logicalEvent))
    (turn : Nat) (fetched : X86Control.Fetched (view (states turn).1 cpu (states turn).2) .ret)
    (stack : (states turn).2.registers X86Control.rsp = NativeCells.address cell) :
    Step cpu (states turn) (some (.load cpu cell (context.pc + 5))) (returnIssue (states turn).1 cpu (states turn).2) ∧
      (returnIssue (states turn).1 cpu (states turn).2).2.pc = context.pc + 5 := by
  have slot := (call_body_run s cpu context offset cell states labels start actual safe writers turn).2
  have read : X86TSO.read (states turn).1 cpu cell = context.pc + 5 := by rwa [NativeCells.forwarded_bytes] at slot
  refine ⟨?_, (return_effects (states turn).1 cpu (states turn).2 cell stack).2.1.trans read⟩
  rw [← read]
  exact .ret _ _ cell fetched stack

/-- An ACTUAL old fence, followed by arbitrary protected original TSO history,
makes the return word available on ANY physical destination CPU. Task/context
restore, real code fetch and the fence's implementation remain supplied. -/
theorem call_body_published_return (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (offset : BitVec 32) (cell : NativeCells.Cell) {after trace published final suffix}
    (safe : NativeCells.OtherProtected (fun target => target = cell) cpu s)
    (body : Execution (Step cpu) (callIssue s cpu context offset cell) trace after)
    (writers : ∀ event ∈ trace, ConcurrentFields.Written (NativeCells.Away (fun target => target = cell)) (some (NativeCells.logicalEvent event)))
    (fence : X86TSO.Step after.1 (some (.fence cpu)) published)
    (later : Execution X86TSO.Step published suffix final)
    (laterWriters : ∀ event ∈ suffix, ConcurrentFields.Written (NativeCells.Away (fun target => target = cell)) (some (NativeCells.logicalEvent event)))
    (destination : Nat) (restored : X86Immediate.Machine)
    (fetched : X86Control.Fetched (view final destination restored) .ret)
    (stack : restored.registers X86Control.rsp = NativeCells.address cell) :
    NativeCells.Protected (fun target => target = cell) final ∧
      Step destination (final, restored) (some (.load destination cell (context.pc + 5))) (returnIssue final destination restored) ∧
      (returnIssue final destination restored).2.pc = context.pc + 5 := by
  have held := call_body_slot s cpu context offset cell safe body writers
  have slot := held.2
  have read : X86TSO.read after.1 cpu cell = context.pc + 5 := by rwa [NativeCells.forwarded_bytes] at slot
  have publication := NativeCells.other_protected_fence (fun target => target = cell) cpu held.1 fence
  have stable := NativeCells.protected_execution (fun target => target = cell) later publication.1 laterWriters
  have committed : published.memory cell = context.pc + 5 := by
    have available := (publication.2 cell rfl destination).trans read
    rwa [NativeCells.protected_read _ published destination cell publication.1 rfl] at available
  have available : X86TSO.read final destination cell = context.pc + 5 := by
    rw [NativeCells.protected_read _ final destination cell stable.1 rfl, stable.2 cell rfl, committed]
  refine ⟨stable.1, ?_, (return_effects final destination restored cell stack).2.1.trans available⟩
  rw [← available]
  exact .ret final restored cell fetched stack

theorem push_effects (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (source : Register) (cell : NativeCells.Cell) :
    let next := pushIssue s cpu context source cell
    next.2.pc = context.pc + BitVec.ofNat 64 (X86Control.pushBytes source).length ∧
      next.2.registers = put context.registers X86Control.rsp (context.registers X86Control.rsp - 8) ∧
      next.2.flags = context.flags ∧ next.1.memory = s.memory ∧
      next.1.buffers cpu = s.buffers cpu ++ [(cell, context.registers source)] ∧
      X86Control.readWord next.2.memory (NativeCells.address cell) = context.registers source := by
  refine ⟨rfl, rfl, rfl, rfl, ?_, ?_⟩
  · simp [pushIssue, X86TSO.enqueue, put]
  · exact (NativeCells.forwarded_bytes _ cpu cell).trans (X86TSO.read_enqueue_same s cpu cell _)

theorem push_instruction (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (source : Register) (cell : NativeCells.Cell)
    (fetched : X86Control.FetchedPush (view s cpu context) source)
    (stack : context.registers X86Control.rsp - 8 = NativeCells.address cell) :
    X86Control.decodePush (X86Immediate.code (view s cpu context)) = some source ∧
      Step cpu (s, context) (some (.store cpu cell (context.registers source))) (pushIssue s cpu context source cell) :=
  ⟨X86Control.push_decoded _ source fetched, .push s context source cell fetched stack⟩

def copyNext (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (destination source : Register) : NativeCells.Machine × X86Immediate.Machine :=
  (s, X86Control.execute (.copy destination source) 3 (view s cpu context))

/-- Composition of the ORIGINAL physical memory relation with the existing
fetched control COPY semantics. COPY has unchanged physical memory and emits
no memory observation. No second machine, decoder or FIFO is introduced. -/
inductive NativeStep (cpu : Nat) : (NativeCells.Machine × X86Immediate.Machine) →
    Option (X86TSO.Event NativeCells.Cell Word) → (NativeCells.Machine × X86Immediate.Machine) → Prop where
  | physical {s u event} (actual : Step cpu s event u) : NativeStep cpu s event u
  | copy (s : NativeCells.Machine) (context : X86Immediate.Machine) (destination source : Register)
      (fetched : X86Control.Fetched (view s cpu context) (.copy destination source)) :
      NativeStep cpu (s, context) none (copyNext s cpu context destination source)

theorem copy_instruction (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (destination source : Register)
    (fetched : X86Control.Fetched (view s cpu context) (.copy destination source)) :
    X86Control.tick (view s cpu context) = some (copyNext s cpu context destination source).2 ∧
      NativeStep cpu (s, context) none (copyNext s cpu context destination source) :=
  ⟨X86Control.fetched_tick _ (.copy destination source) fetched, .copy s context destination source fetched⟩

theorem native_memory_step {cpu before after event} (actual : NativeStep cpu before event after) :
    RuleTSO.WithIdle X86TSO.Step before.1 event after.1 := by
  cases actual with
  | physical actual => exact Or.inr (memory_step actual)
  | copy => exact Or.inl ⟨rfl, rfl⟩

theorem physical_execution {cpu before after trace} (actual : Execution (Step cpu) before trace after) :
    Execution (NativeStep cpu) before trace after := by
  induction actual with
  | nil => exact .nil _
  | cons first rest ih => exact .cons (.physical first) ih

theorem native_memory_execution {cpu before after trace} (actual : Execution (NativeStep cpu) before trace after) :
    Execution X86TSO.Step before.1 trace after.1 := by
  apply TSORegions.erase_idles
  induction actual with
  | nil => exact .nil _
  | cons first rest ih => exact .cons (native_memory_step first) ih

theorem native_memory_run (cpu : Nat) (states : Nat → NativeCells.Machine × X86Immediate.Machine)
    (labels : Nat → Option (X86TSO.Event NativeCells.Cell Word)) (actual : Run (NativeStep cpu) states labels) :
    Run (RuleTSO.WithIdle X86TSO.Step) (fun turn => (states turn).1) labels := fun turn => native_memory_step (actual turn)

def frameHeader (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine) (cell : NativeCells.Cell) :
    NativeCells.Machine × X86Immediate.Machine :=
  let pushed := pushIssue s cpu context X86Control.rbp cell
  copyNext pushed.1 cpu pushed.2 X86Control.rbp X86Control.rsp

theorem frame_header_view (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine) (cell : NativeCells.Cell) :
    view (frameHeader s cpu context cell).1 cpu (frameHeader s cpu context cell).2 = (frameHeader s cpu context cell).2 := rfl

theorem frame_header_effects (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine) (cell : NativeCells.Cell) :
    let next := frameHeader s cpu context cell
    next.2.pc = context.pc + 4 ∧
      next.2.registers = put (put context.registers X86Control.rsp (context.registers X86Control.rsp - 8))
        X86Control.rbp (context.registers X86Control.rsp - 8) ∧
      next.2.flags = context.flags ∧ next.1 = X86TSO.enqueue s cpu (cell, context.registers X86Control.rbp) ∧
      X86Control.readWord next.2.memory (NativeCells.address cell) = context.registers X86Control.rbp := by
  refine ⟨?_, ?_, rfl, rfl, ?_⟩
  · change context.pc + 1 + 3 = context.pc + 4
    rw [BitVec.add_assoc]
    rfl
  · simp [frameHeader, pushIssue, copyNext, view, X86Control.execute, put, X86Control.rsp, X86Control.rbp]
  · exact (NativeCells.forwarded_bytes _ cpu cell).trans (X86TSO.read_enqueue_same s cpu cell _)

theorem frame_header_execution (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine) (cell : NativeCells.Cell)
    (pushFetched : X86Control.FetchedPush (view s cpu context) X86Control.rbp)
    (stack : context.registers X86Control.rsp - 8 = NativeCells.address cell)
    (copyFetched : X86Control.Fetched (view (pushIssue s cpu context X86Control.rbp cell).1 cpu
      (pushIssue s cpu context X86Control.rbp cell).2) (.copy X86Control.rbp X86Control.rsp)) :
    Execution (NativeStep cpu) (s, context) [.store cpu cell (context.registers X86Control.rbp)] (frameHeader s cpu context cell) := by
  refine Execution.cons (step := NativeStep cpu)
    (NativeStep.physical (Step.push s context X86Control.rbp cell pushFetched stack)) ?_
  exact Execution.cons (step := NativeStep cpu) (a := none) (NativeStep.copy _ _ _ _ copyFetched) (Execution.nil _)

def headerBytes : List Bytes.Byte :=
  X86Control.pushBytes X86Control.rbp ++ X86Control.encode (.copy X86Control.rbp X86Control.rsp)

theorem frame_header_bytes : headerBytes = [0x55, 0x48, 0x89, 0xe5] := rfl

def HeaderFetched (context : X86Immediate.Machine) : Prop :=
  ∀ index, index < 4 → X86Immediate.code context index = headerBytes[index]!

def HeaderSeparate (context : X86Immediate.Machine) (cell : NativeCells.Cell) : Prop :=
  ∀ index, index < 4 → ¬(8 * cell.val ≤ (context.pc + BitVec.ofNat 64 index).toNat ∧
    (context.pc + BitVec.ofNat 64 index).toNat < 8 * cell.val + 8)

/-- Existing region coverage and the writer's exclusion imply byte separation;
no additional stack/code check is required by the instruction fragment. -/
theorem header_separate_of_code_region (context : X86Immediate.Machine) (cell : NativeCells.Cell)
    (regionCells : NativeCells.Cell → Prop)
    (covered : ∀ index, index < 4 →
      regionCells ⟨(context.pc + BitVec.ofNat 64 index).toNat / 8,
        by have bound := (context.pc + BitVec.ofNat 64 index).isLt; omega⟩)
    (outside : ¬regionCells cell) : HeaderSeparate context cell := by
  intro index small overlap
  have same : (⟨(context.pc + BitVec.ofNat 64 index).toNat / 8,
      by have bound := (context.pc + BitVec.ofNat 64 index).isLt; omega⟩ : NativeCells.Cell) = cell := by
    apply Fin.ext
    change (context.pc + BitVec.ofNat 64 index).toNat / 8 = cell.val
    omega
  exact outside (same ▸ covered index small)

/-- One initial four-byte image and ordinary code/stack separation derive
BOTH changing-PC fetches. PUSH's physical code-byte frame is proved using the
original enqueue_bytes theorem, not assumed as a post-PUSH image. -/
theorem frame_header_fetched (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine) (cell : NativeCells.Cell)
    (image : HeaderFetched (view s cpu context)) (separate : HeaderSeparate context cell) :
    X86Control.FetchedPush (view s cpu context) X86Control.rbp ∧
      X86Control.Fetched (view (pushIssue s cpu context X86Control.rbp cell).1 cpu
        (pushIssue s cpu context X86Control.rbp cell).2) (.copy X86Control.rbp X86Control.rsp) := by
  constructor
  · intro index small
    have zero : index = 0 := by change index < 1 at small; omega
    subst index
    exact image 0 (by decide)
  · intro index small
    change index < 3 at small
    have shifted : (context.pc + 1 + BitVec.ofNat 64 index).toNat =
        (context.pc + BitVec.ofNat 64 (1 + index)).toNat := by
      rw [BitVec.add_assoc, BitVec.ofNat_add]
      rfl
    change NativeCells.cpuBytes (X86TSO.enqueue s cpu (cell, context.registers X86Control.rbp)) cpu
      (context.pc + 1 + BitVec.ofNat 64 index).toNat = _
    rw [shifted, NativeCells.enqueue_bytes, if_neg (separate (1 + index) (by omega))]
    have original := image (1 + index) (by omega)
    have tail : headerBytes[1 + index]! = (X86Control.encode (.copy X86Control.rbp X86Control.rsp))[index]! := by
      rw [Nat.add_comm 1 index]
      rfl
    exact original.trans tail

theorem frame_header_image_execution (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine) (cell : NativeCells.Cell)
    (image : HeaderFetched (view s cpu context)) (separate : HeaderSeparate context cell)
    (stack : context.registers X86Control.rsp - 8 = NativeCells.address cell) :
    Execution (NativeStep cpu) (s, context) [.store cpu cell (context.registers X86Control.rbp)] (frameHeader s cpu context cell) := by
  have fetched := frame_header_fetched s cpu context cell image separate
  exact frame_header_execution s cpu context cell fetched.1 stack fetched.2

theorem leave_effects (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (cell : NativeCells.Cell) (stack : context.registers X86Control.rbp = NativeCells.address cell) :
    let next := leaveIssue s cpu context
    next.1 = s ∧ next.2.pc = context.pc + 1 ∧
      next.2.registers = put (put context.registers X86Control.rsp (context.registers X86Control.rbp + 8))
        X86Control.rbp (X86TSO.read s cpu cell) ∧
      next.2.flags = context.flags ∧ next.2.memory = NativeCells.cpuBytes s cpu := by
  refine ⟨rfl, rfl, ?_, rfl, rfl⟩
  change put (put context.registers X86Control.rsp (context.registers X86Control.rbp + 8))
    X86Control.rbp (X86Control.readWord (NativeCells.cpuBytes s cpu) (context.registers X86Control.rbp)) = _
  rw [stack, NativeCells.forwarded_bytes]

theorem leave_instruction (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (cell : NativeCells.Cell) (fetched : X86Control.Fetched (view s cpu context) .leave)
    (stack : context.registers X86Control.rbp = NativeCells.address cell) :
    X86Control.tick (view s cpu context) = some (leaveIssue s cpu context).2 ∧
      Step cpu (s, context) (some (.load cpu cell (X86TSO.read s cpu cell))) (leaveIssue s cpu context) :=
  ⟨X86Control.fetched_tick _ .leave fetched, .leave s context cell fetched stack⟩

def frameReturn (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine) :
    NativeCells.Machine × X86Immediate.Machine :=
  let left := leaveIssue s cpu context
  returnIssue left.1 cpu left.2

/-- The two actual memory reads are the saved RBP word and the adjacent
return-PC word. All other registers, including RAX, retain their body values. -/
theorem frame_return_effects (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (saved ret : NativeCells.Cell)
    (stack : context.registers X86Control.rbp = NativeCells.address saved)
    (adjacent : NativeCells.address saved + 8 = NativeCells.address ret) :
    let next := frameReturn s cpu context
    next.1 = s ∧ next.2.pc = X86TSO.read s cpu ret ∧
      next.2.registers X86Control.rbp = X86TSO.read s cpu saved ∧
      next.2.registers X86Control.rsp = NativeCells.address ret + 8 ∧
      next.2.flags = context.flags ∧ next.2.memory = NativeCells.cpuBytes s cpu ∧
      ∀ other, other ≠ X86Control.rbp → other ≠ X86Control.rsp →
        next.2.registers other = context.registers other := by
  have effects := X86Control.leave_ret (view s cpu context)
  have frame : (view s cpu context).registers X86Control.rbp = NativeCells.address saved := stack
  refine ⟨rfl, ?_, ?_, ?_, rfl, rfl, ?_⟩
  · change (X86Control.execute .ret 1 (X86Control.execute .leave 1 (view s cpu context))).pc = _
    rw [effects.1, frame, adjacent]
    exact NativeCells.forwarded_bytes s cpu ret
  · exact effects.2.2.1.trans (by rw [frame]; exact NativeCells.forwarded_bytes s cpu saved)
  · change (X86Control.execute .ret 1 (X86Control.execute .leave 1 (view s cpu context))).registers X86Control.rsp = _
    rw [effects.2.1, frame]
    rw [← adjacent, BitVec.add_assoc]
    rfl
  · intro other notFrame notStack
    exact effects.2.2.2.2.2 other notStack notFrame

/-- Both opcode fetches follow from one two-byte image. LEAVE changes no
physical memory, so no post-LEAVE image or post-LEAVE stack value is assumed. -/
def ReturnFetched (context : X86Immediate.Machine) : Prop :=
  ∀ index, index < 2 → X86Immediate.code context index = ([0xc9, 0xc3] : List Bytes.Byte)[index]!

theorem frame_return_fetched (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (image : ReturnFetched (view s cpu context)) :
    X86Control.Fetched (view s cpu context) .leave ∧
      X86Control.Fetched (view (leaveIssue s cpu context).1 cpu (leaveIssue s cpu context).2) .ret := by
  constructor
  · intro index small
    have zero : index = 0 := by change index < 1 at small; omega
    subst index
    exact image 0 (by decide)
  · intro index small
    have zero : index = 0 := by change index < 1 at small; omega
    subst index
    simpa [X86Immediate.code, view, leaveIssue, X86Control.execute, X86Control.encode] using image 1 (by decide)

theorem frame_return_execution (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (saved ret : NativeCells.Cell) (image : ReturnFetched (view s cpu context))
    (stack : context.registers X86Control.rbp = NativeCells.address saved)
    (adjacent : NativeCells.address saved + 8 = NativeCells.address ret) :
    Execution (NativeStep cpu) (s, context)
      [.load cpu saved (X86TSO.read s cpu saved), .load cpu ret (X86TSO.read s cpu ret)]
      (frameReturn s cpu context) := by
  have fetched := frame_return_fetched s cpu context image
  have retStack : (leaveIssue s cpu context).2.registers X86Control.rsp = NativeCells.address ret := by
    simp only [leaveIssue, view, X86Control.execute, put, X86Control.rsp, X86Control.rbp, ↓reduceIte]
    exact (congrArg (fun word => word + 8) stack).trans adjacent
  exact Execution.cons (step := NativeStep cpu) (NativeStep.physical (.leave s context saved fetched.1 stack))
    (Execution.cons (step := NativeStep cpu) (NativeStep.physical (.ret _ _ ret fetched.2 retStack)) (Execution.nil _))

def frameCells (saved ret : NativeCells.Cell) : NativeCells.Cell → Prop :=
  fun cell => cell = saved ∨ cell = ret

def callFrame (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (offset : BitVec 32) (saved ret : NativeCells.Cell) : NativeCells.Machine × X86Immediate.Machine :=
  let called := callIssue s cpu context offset ret
  frameHeader called.1 cpu called.2 saved

/-- Address adjacency and distinctness are consequences of the two resolved
stack decrements. Modular arithmetic is allowed; no extra no-wrap gate is added. -/
theorem call_frame_slots (context : X86Immediate.Machine) (saved ret : NativeCells.Cell)
    (callStack : context.registers X86Control.rsp - 8 = NativeCells.address ret)
    (headerStack : context.registers X86Control.rsp - 8 - 8 = NativeCells.address saved) :
    NativeCells.address saved + 8 = NativeCells.address ret ∧ saved ≠ ret ∧
      NativeCells.address ret + 8 = context.registers X86Control.rsp := by
  have adjacent : NativeCells.address saved + 8 = NativeCells.address ret := by
    rw [← headerStack, BitVec.sub_add_cancel, callStack]
  refine ⟨adjacent, ?_, ?_⟩
  · intro equal
    rw [equal] at adjacent
    have bad : (8 : Word) = 0 := BitVec.add_right_eq_self.mp adjacent
    contradiction
  · rw [← callStack, BitVec.sub_add_cancel]

theorem call_frame_execution (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (offset : BitVec 32) (saved ret : NativeCells.Cell)
    (callFetched : X86Control.FetchedCall (view s cpu context) offset)
    (callStack : context.registers X86Control.rsp - 8 = NativeCells.address ret)
    (headerStack : context.registers X86Control.rsp - 8 - 8 = NativeCells.address saved)
    (headerImage : HeaderFetched (view (callIssue s cpu context offset ret).1 cpu (callIssue s cpu context offset ret).2))
    (headerSeparate : HeaderSeparate (callIssue s cpu context offset ret).2 saved) :
    Execution (NativeStep cpu) (s, context)
      [.store cpu ret (context.pc + 5), .store cpu saved (context.registers X86Control.rbp)]
      (callFrame s cpu context offset saved ret) := by
  have stack : (callIssue s cpu context offset ret).2.registers X86Control.rsp - 8 = NativeCells.address saved := by
    simpa [callIssue, view, put] using headerStack
  have header := frame_header_image_execution (callIssue s cpu context offset ret).1 cpu
    (callIssue s cpu context offset ret).2 saved headerImage headerSeparate stack
  have rbp : (callIssue s cpu context offset ret).2.registers X86Control.rbp = context.registers X86Control.rbp := by
    simp [callIssue, view, put, X86Control.rbp, X86Control.rsp]
  rw [rbp] at header
  exact Execution.cons (.physical (.call s context offset ret callFetched callStack)) header

/-- CALL and PUSH establish BOTH protected values in the original owner FIFO.
No initial empty queue or already committed saved word is required. -/
theorem call_frame_protected (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (offset : BitVec 32) (saved ret : NativeCells.Cell) (different : saved ≠ ret)
    (safe : NativeCells.OtherProtected (frameCells saved ret) cpu s) :
    NativeCells.OtherProtected (frameCells saved ret) cpu (callFrame s cpu context offset saved ret).1 ∧
      X86TSO.read (callFrame s cpu context offset saved ret).1 cpu saved = context.registers X86Control.rbp ∧
      X86TSO.read (callFrame s cpu context offset saved ret).1 cpu ret = context.pc + 5 := by
  have called := NativeCells.other_protected_enqueue (frameCells saved ret) cpu cpu s (ret, context.pc + 5) safe (Or.inl rfl)
  have pushed := NativeCells.other_protected_enqueue (frameCells saved ret) cpu cpu
    (callIssue s cpu context offset ret).1 (saved, (callIssue s cpu context offset ret).2.registers X86Control.rbp) called (Or.inl rfl)
  have rbp : (callIssue s cpu context offset ret).2.registers X86Control.rbp = context.registers X86Control.rbp := by
    simp [callIssue, view, put, X86Control.rbp, X86Control.rsp]
  refine ⟨pushed, ?_, ?_⟩
  · exact (X86TSO.read_enqueue_same _ cpu saved _).trans rbp
  · change X86TSO.read (X86TSO.enqueue (callIssue s cpu context offset ret).1 cpu
      (saved, (callIssue s cpu context offset ret).2.registers X86Control.rbp)) cpu ret = _
    rw [X86TSO.read_enqueue_away _ cpu cpu _ ret (by exact different)]
    exact X86TSO.read_enqueue_same s cpu ret _

theorem call_frame_memory_slots (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (offset : BitVec 32) (saved ret : NativeCells.Cell) {after trace}
    (different : saved ≠ ret) (safe : NativeCells.OtherProtected (frameCells saved ret) cpu s)
    (body : Execution X86TSO.Step (callFrame s cpu context offset saved ret).1 trace after)
    (writers : ∀ event ∈ trace, ConcurrentFields.Written (NativeCells.Away (frameCells saved ret))
      (some (NativeCells.logicalEvent event))) :
    NativeCells.OtherProtected (frameCells saved ret) cpu after ∧
      X86TSO.read after cpu saved = context.registers X86Control.rbp ∧
      X86TSO.read after cpu ret = context.pc + 5 := by
  have initial := call_frame_protected s cpu context offset saved ret different safe
  have history := NativeCells.other_protected_execution (frameCells saved ret) cpu body initial.1 writers
  exact ⟨history.1, (history.2 saved (Or.inl rfl)).trans initial.2.1,
    (history.2 ret (Or.inr rfl)).trans initial.2.2⟩

theorem call_frame_body_slots (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (offset : BitVec 32) (saved ret : NativeCells.Cell) {after trace}
    (different : saved ≠ ret) (safe : NativeCells.OtherProtected (frameCells saved ret) cpu s)
    (body : Execution (NativeStep cpu) (callFrame s cpu context offset saved ret) trace after)
    (writers : ∀ event ∈ trace, ConcurrentFields.Written (NativeCells.Away (frameCells saved ret))
      (some (NativeCells.logicalEvent event))) :
    NativeCells.OtherProtected (frameCells saved ret) cpu after.1 ∧
      X86TSO.read after.1 cpu saved = context.registers X86Control.rbp ∧
      X86TSO.read after.1 cpu ret = context.pc + 5 := by
  exact call_frame_memory_slots s cpu context offset saved ret different safe (native_memory_execution body) writers

/-- Initial fixed code protection survives the actual two buffered stores.
The proof region can include inactive caller/epilogue images, independently
of active field lists. This is no runtime readonly test or write refusal. -/
theorem call_frame_code (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (offset : BitVec 32) (saved ret : NativeCells.Cell) (regionCells : NativeCells.Cell → Prop)
    (safe : NativeCells.Protected regionCells s) (savedOutside : ¬regionCells saved) (retOutside : ¬regionCells ret) :
    NativeCells.Protected regionCells (callFrame s cpu context offset saved ret).1 ∧
      (callFrame s cpu context offset saved ret).1.memory = s.memory := by
  have allowed (cell : NativeCells.Cell) (value : Word) (outside : ¬regionCells cell) :
      ConcurrentFields.Written (NativeCells.Away regionCells) (some (NativeCells.logicalEvent (.store cpu cell value))) := by
    intro point inside equal
    have same : point = cell := Fin.ext equal.symm
    exact outside (same ▸ inside)
  have called := NativeCells.protected_step regionCells safe (.store s cpu ret (context.pc + 5))
    (allowed ret _ retOutside)
  have pushed := NativeCells.protected_step regionCells called.1
    (.store (callIssue s cpu context offset ret).1 cpu saved ((callIssue s cpu context offset ret).2.registers X86Control.rbp))
    (allowed saved _ savedOutside)
  exact ⟨pushed.1, rfl⟩

/-- The original fixed-code region also transports the four header bytes.
This uses the physical FIFO byte view; no instruction-cache claim is made. -/
theorem protected_header_image (regionCells : NativeCells.Cell → Prop) (before after : NativeCells.Machine)
    (cpu : Nat) (context : X86Immediate.Machine)
    (image : HeaderFetched (view before cpu context))
    (covered : ∀ index, index < 4 →
      regionCells ⟨(context.pc + BitVec.ofNat 64 index).toNat / 8, by have bound := (context.pc + BitVec.ofNat 64 index).isLt; omega⟩)
    (first : NativeCells.Protected regionCells before) (second : NativeCells.Protected regionCells after)
    (same : ∀ cell, regionCells cell → after.memory cell = before.memory cell) :
    HeaderFetched (view after cpu context) := by
  intro index small
  change NativeCells.cpuBytes after cpu (context.pc + BitVec.ofNat 64 index).toNat = _
  rw [NativeCells.protected_byte_frame regionCells before after cpu cpu _
    (context.pc + BitVec.ofNat 64 index).isLt (covered index small) first second same]
  exact image index small

theorem protected_return_image (regionCells : NativeCells.Cell → Prop) (before after : NativeCells.Machine)
    (cpu : Nat) (context : X86Immediate.Machine)
    (image : ReturnFetched (view before cpu context))
    (covered : ∀ index, index < 2 →
      regionCells ⟨(context.pc + BitVec.ofNat 64 index).toNat / 8, by have bound := (context.pc + BitVec.ofNat 64 index).isLt; omega⟩)
    (first : NativeCells.Protected regionCells before) (second : NativeCells.Protected regionCells after)
    (same : ∀ cell, regionCells cell → after.memory cell = before.memory cell) :
    ReturnFetched (view after cpu context) := by
  intro index small
  change NativeCells.cpuBytes after cpu (context.pc + BitVec.ofNat 64 index).toNat = _
  rw [NativeCells.protected_byte_frame regionCells before after cpu cpu _
    (context.pc + BitVec.ofNat 64 index).isLt (covered index small) first second same]
  exact image index small

theorem call_frame_body_run (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (offset : BitVec 32) (saved ret : NativeCells.Cell)
    (states : Nat → NativeCells.Machine × X86Immediate.Machine)
    (labels : Nat → Option (X86TSO.Event NativeCells.Cell Word))
    (start : states 0 = callFrame s cpu context offset saved ret)
    (actual : Run (NativeStep cpu) states labels) (different : saved ≠ ret)
    (safe : NativeCells.OtherProtected (frameCells saved ret) cpu s)
    (writers : ∀ turn, ConcurrentFields.Written (NativeCells.Away (frameCells saved ret))
      ((labels turn).map NativeCells.logicalEvent)) :
    ∀ turn, NativeCells.OtherProtected (frameCells saved ret) cpu (states turn).1 ∧
      X86TSO.read (states turn).1 cpu saved = context.registers X86Control.rbp ∧
      X86TSO.read (states turn).1 cpu ret = context.pc + 5 := by
  have initial := call_frame_protected s cpu context offset saved ret different safe
  have formed : NativeCells.OtherProtected (frameCells saved ret) cpu (states 0).1 := by simpa [start] using initial.1
  have history := NativeCells.other_protected_idle_run (frameCells saved ret) cpu (fun turn => (states turn).1) labels
    (native_memory_run cpu states labels actual) formed writers
  intro turn
  refine ⟨(history turn).1, ?_, ?_⟩
  · exact ((history turn).2 saved (Or.inl rfl)).trans (by simpa only [start] using initial.2.1)
  · exact ((history turn).2 ret (Or.inr rfl)).trans (by simpa only [start] using initial.2.2)

/-- A finite actual CALL/header/body/LEAVE/RET history restores the saved
RBP, caller RSP and pushed return PC. Values are derived from the issuing
stores and protected body, never assumed as a post-body saved-word oracle. -/
theorem call_frame_body_return (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (offset : BitVec 32) (saved ret : NativeCells.Cell) {after trace}
    (callFetched : X86Control.FetchedCall (view s cpu context) offset)
    (callStack : context.registers X86Control.rsp - 8 = NativeCells.address ret)
    (headerStack : context.registers X86Control.rsp - 8 - 8 = NativeCells.address saved)
    (headerImage : HeaderFetched (view (callIssue s cpu context offset ret).1 cpu (callIssue s cpu context offset ret).2))
    (headerSeparate : HeaderSeparate (callIssue s cpu context offset ret).2 saved)
    (safe : NativeCells.OtherProtected (frameCells saved ret) cpu s)
    (body : Execution (NativeStep cpu) (callFrame s cpu context offset saved ret) trace after)
    (writers : ∀ event ∈ trace, ConcurrentFields.Written (NativeCells.Away (frameCells saved ret))
      (some (NativeCells.logicalEvent event)))
    (returnImage : ReturnFetched (view after.1 cpu after.2))
    (frame : after.2.registers X86Control.rbp = NativeCells.address saved) :
    Execution (NativeStep cpu) (s, context)
      ([.store cpu ret (context.pc + 5), .store cpu saved (context.registers X86Control.rbp)] ++
        trace ++ [.load cpu saved (context.registers X86Control.rbp), .load cpu ret (context.pc + 5)])
      (frameReturn after.1 cpu after.2) ∧
      (frameReturn after.1 cpu after.2).2.pc = context.pc + 5 ∧
      (frameReturn after.1 cpu after.2).2.registers X86Control.rbp = context.registers X86Control.rbp ∧
      (frameReturn after.1 cpu after.2).2.registers X86Control.rsp = context.registers X86Control.rsp ∧
      (frameReturn after.1 cpu after.2).1 = after.1 ∧
      (frameReturn after.1 cpu after.2).2.flags = after.2.flags ∧
      ∀ other, other ≠ X86Control.rbp → other ≠ X86Control.rsp →
        (frameReturn after.1 cpu after.2).2.registers other = after.2.registers other := by
  have slots := call_frame_slots context saved ret callStack headerStack
  have held := call_frame_body_slots s cpu context offset saved ret slots.2.1 safe body writers
  have entryExec := call_frame_execution s cpu context offset saved ret callFetched callStack headerStack headerImage headerSeparate
  have suffix := frame_return_execution after.1 cpu after.2 saved ret returnImage frame slots.1
  rw [held.2.1, held.2.2] at suffix
  have returned := frame_return_effects after.1 cpu after.2 saved ret frame slots.1
  exact ⟨(entryExec.append body).append suffix, returned.2.1.trans held.2.2,
    returned.2.2.1.trans held.2.1, returned.2.2.2.1.trans slots.2.2,
    rfl, rfl, returned.2.2.2.2.2.2⟩

/-- An arbitrary infinite native run keeps COPY idles and every original
physical environment event. At ANY turn where the actual epilogue is fetched
and RBP still names this frame, its two reads give the original caller values.
No assumption or conclusion forces that turn to occur. -/
theorem call_frame_run_return (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (offset : BitVec 32) (saved ret : NativeCells.Cell)
    (callStack : context.registers X86Control.rsp - 8 = NativeCells.address ret)
    (headerStack : context.registers X86Control.rsp - 8 - 8 = NativeCells.address saved)
    (states : Nat → NativeCells.Machine × X86Immediate.Machine)
    (labels : Nat → Option (X86TSO.Event NativeCells.Cell Word))
    (start : states 0 = callFrame s cpu context offset saved ret)
    (actual : Run (NativeStep cpu) states labels)
    (safe : NativeCells.OtherProtected (frameCells saved ret) cpu s)
    (writers : ∀ turn, ConcurrentFields.Written (NativeCells.Away (frameCells saved ret))
      ((labels turn).map NativeCells.logicalEvent))
    (turn : Nat) (image : ReturnFetched (view (states turn).1 cpu (states turn).2))
    (frame : (states turn).2.registers X86Control.rbp = NativeCells.address saved) :
    Execution (NativeStep cpu) (states turn)
      [.load cpu saved (context.registers X86Control.rbp), .load cpu ret (context.pc + 5)]
      (frameReturn (states turn).1 cpu (states turn).2) ∧
      (frameReturn (states turn).1 cpu (states turn).2).2.pc = context.pc + 5 ∧
      (frameReturn (states turn).1 cpu (states turn).2).2.registers X86Control.rbp = context.registers X86Control.rbp ∧
      (frameReturn (states turn).1 cpu (states turn).2).2.registers X86Control.rsp = context.registers X86Control.rsp := by
  have slots := call_frame_slots context saved ret callStack headerStack
  have held := call_frame_body_run s cpu context offset saved ret states labels start actual slots.2.1 safe writers turn
  have suffix := frame_return_execution (states turn).1 cpu (states turn).2 saved ret image frame slots.1
  rw [held.2.1, held.2.2] at suffix
  have returned := frame_return_effects (states turn).1 cpu (states turn).2 saved ret frame slots.1
  exact ⟨suffix, returned.2.1.trans held.2.2, returned.2.2.1.trans held.2.1,
    returned.2.2.2.1.trans slots.2.2⟩

/-- Both actual CALL/header words become available to every reader after
the original owner publication and an arbitrary protected physical suffix. -/
theorem call_frame_memory_published_slots (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (offset : BitVec 32) (saved ret : NativeCells.Cell) {after trace published final suffix}
    (different : saved ≠ ret) (safe : NativeCells.OtherProtected (frameCells saved ret) cpu s)
    (body : Execution X86TSO.Step (callFrame s cpu context offset saved ret).1 trace after)
    (writers : ∀ event ∈ trace, ConcurrentFields.Written (NativeCells.Away (frameCells saved ret))
      (some (NativeCells.logicalEvent event)))
    (fence : X86TSO.Step after (some (.fence cpu)) published)
    (later : Execution X86TSO.Step published suffix final)
    (laterWriters : ∀ event ∈ suffix, ConcurrentFields.Written (NativeCells.Away (frameCells saved ret))
      (some (NativeCells.logicalEvent event))) :
    NativeCells.Protected (frameCells saved ret) final ∧ ∀ reader,
      X86TSO.read final reader saved = context.registers X86Control.rbp ∧
      X86TSO.read final reader ret = context.pc + 5 := by
  have held := call_frame_memory_slots s cpu context offset saved ret different safe body writers
  have publication := NativeCells.other_protected_fence (frameCells saved ret) cpu held.1 fence
  have stable := NativeCells.protected_execution (frameCells saved ret) later publication.1 laterWriters
  have available (cell : NativeCells.Cell) (inside : frameCells saved ret cell) (reader : Nat) :
      X86TSO.read final reader cell = X86TSO.read after cpu cell := by
    rw [NativeCells.protected_read _ final reader cell stable.1 inside, stable.2 cell inside]
    have exposed := publication.2 cell inside reader
    rwa [NativeCells.protected_read _ published reader cell publication.1 inside] at exposed
  exact ⟨stable.1, fun reader => ⟨(available saved (Or.inl rfl) reader).trans held.2.1,
    (available ret (Or.inr rfl) reader).trans held.2.2⟩⟩

/-- The ORIGINAL completed owner fence publishes both established stack
words. An arbitrary protected physical suffix can run on every CPU before
the real restored destination context executes the same fetched epilogue.
This proves no native context-switch implementation and inserts no fence. -/
theorem call_frame_memory_published_return (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (offset : BitVec 32) (saved ret : NativeCells.Cell) {after trace published final suffix}
    (callStack : context.registers X86Control.rsp - 8 = NativeCells.address ret)
    (headerStack : context.registers X86Control.rsp - 8 - 8 = NativeCells.address saved)
    (safe : NativeCells.OtherProtected (frameCells saved ret) cpu s)
    (body : Execution X86TSO.Step (callFrame s cpu context offset saved ret).1 trace after)
    (writers : ∀ event ∈ trace, ConcurrentFields.Written (NativeCells.Away (frameCells saved ret))
      (some (NativeCells.logicalEvent event)))
    (fence : X86TSO.Step after (some (.fence cpu)) published)
    (later : Execution X86TSO.Step published suffix final)
    (laterWriters : ∀ event ∈ suffix, ConcurrentFields.Written (NativeCells.Away (frameCells saved ret))
      (some (NativeCells.logicalEvent event)))
    (destination : Nat) (restored : X86Immediate.Machine)
    (image : ReturnFetched (view final destination restored))
    (frame : restored.registers X86Control.rbp = NativeCells.address saved) :
    NativeCells.Protected (frameCells saved ret) final ∧
      Execution (NativeStep destination) (final, restored)
        [.load destination saved (context.registers X86Control.rbp), .load destination ret (context.pc + 5)]
        (frameReturn final destination restored) ∧
      (frameReturn final destination restored).2.pc = context.pc + 5 ∧
      (frameReturn final destination restored).2.registers X86Control.rbp = context.registers X86Control.rbp ∧
      (frameReturn final destination restored).2.registers X86Control.rsp = context.registers X86Control.rsp ∧
      (frameReturn final destination restored).1 = final ∧
      (frameReturn final destination restored).2.flags = restored.flags ∧
      ∀ other, other ≠ X86Control.rbp → other ≠ X86Control.rsp →
        (frameReturn final destination restored).2.registers other = restored.registers other := by
  have slots := call_frame_slots context saved ret callStack headerStack
  have held := call_frame_memory_published_slots s cpu context offset saved ret slots.2.1 safe body writers fence later laterWriters
  have savedRead := (held.2 destination).1
  have retRead := (held.2 destination).2
  have epilogue := frame_return_execution final destination restored saved ret image frame slots.1
  rw [savedRead, retRead] at epilogue
  have returned := frame_return_effects final destination restored saved ret frame slots.1
  exact ⟨held.1, epilogue, returned.2.1.trans retRead, returned.2.2.1.trans savedRead,
    returned.2.2.2.1.trans slots.2.2, rfl, rfl, returned.2.2.2.2.2.2⟩

/-- The same physical publication result specializes to the original local
native body. The general theorem also accepts migrating global projections. -/
theorem call_frame_published_return (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (offset : BitVec 32) (saved ret : NativeCells.Cell) {after trace published final suffix}
    (callStack : context.registers X86Control.rsp - 8 = NativeCells.address ret)
    (headerStack : context.registers X86Control.rsp - 8 - 8 = NativeCells.address saved)
    (safe : NativeCells.OtherProtected (frameCells saved ret) cpu s)
    (body : Execution (NativeStep cpu) (callFrame s cpu context offset saved ret) trace after)
    (writers : ∀ event ∈ trace, ConcurrentFields.Written (NativeCells.Away (frameCells saved ret))
      (some (NativeCells.logicalEvent event)))
    (fence : X86TSO.Step after.1 (some (.fence cpu)) published)
    (later : Execution X86TSO.Step published suffix final)
    (laterWriters : ∀ event ∈ suffix, ConcurrentFields.Written (NativeCells.Away (frameCells saved ret))
      (some (NativeCells.logicalEvent event)))
    (destination : Nat) (restored : X86Immediate.Machine)
    (image : ReturnFetched (view final destination restored))
    (frame : restored.registers X86Control.rbp = NativeCells.address saved) :
    NativeCells.Protected (frameCells saved ret) final ∧
      Execution (NativeStep destination) (final, restored)
        [.load destination saved (context.registers X86Control.rbp), .load destination ret (context.pc + 5)]
        (frameReturn final destination restored) ∧
      (frameReturn final destination restored).2.pc = context.pc + 5 ∧
      (frameReturn final destination restored).2.registers X86Control.rbp = context.registers X86Control.rbp ∧
      (frameReturn final destination restored).2.registers X86Control.rsp = context.registers X86Control.rsp ∧
      (frameReturn final destination restored).1 = final ∧
      (frameReturn final destination restored).2.flags = restored.flags ∧
      ∀ other, other ≠ X86Control.rbp → other ≠ X86Control.rsp →
        (frameReturn final destination restored).2.registers other = restored.registers other :=
  call_frame_memory_published_return s cpu context offset saved ret callStack headerStack safe
    (native_memory_execution body) writers fence later laterWriters destination restored image frame

end Replacement.X86Store
