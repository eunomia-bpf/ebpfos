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

def pushIssue (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (source : Register) (cell : NativeCells.Cell) : NativeCells.Machine × X86Immediate.Machine :=
  let next := X86TSO.enqueue s cpu (cell, context.registers source)
  (next, view next cpu {context with
    pc := context.pc + BitVec.ofNat 64 (X86Control.pushBytes source).length
    registers := put context.registers X86Control.rsp (context.registers X86Control.rsp - 8)})

/-- An aligned normal-word LOAD/STORE, PUSH and direct CALL/RET fragment, not a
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

end Replacement.X86Store
