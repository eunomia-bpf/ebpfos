import Core.TypedCalls
import Core.ConcurrentFields
import Core.TSORegions

namespace Replacement.InterleavedCalls
open TypedFields

inductive Instruction where
  | field (instruction : TypedFields.Instruction)
  | call (target : Nat)
  | exit

structure Function where
  input : RegisterTypes
  output : RegisterTypes
  stackTag : Nat
  code : List Instruction

abbrev Components := Nat → Option Function

def fields : List Instruction → List TypedFields.Instruction
  | .field instruction :: rest => instruction :: fields rest
  | _ => []

/-- Calls use a declared interface; the component bodies themselves are
certified separately. This supports recursive calls as a safety statement,
without assuming termination or executing a whole callee atomically. -/
def CodeTyped (schema : Schema) (authority : Authority) (components : Components) :
    RegisterTypes → RegisterTypes → List Instruction → Prop
  | input, output, [] => input = output
  | input, output, .field instruction :: rest =>
      Certificate schema authority input instruction ∧
        CodeTyped schema authority components (nextTypes schema input instruction) output rest
  | input, output, .call target :: rest =>
      ∃ function, components target = some function ∧
        TypedCalls.entryTypes input function.stackTag = function.input ∧
        CodeTyped schema authority components (TypedCalls.returnTypes input function.output) output rest
  | input, output, .exit :: _ => input = output

def Certified (schema : Schema) (authority : Nat → Authority) (components : Components) : Prop :=
  ∀ cpu target function, components target = some function →
    CodeTyped schema (authority cpu) components function.input function.output function.code

theorem prefix_certificate {schema authority components input output code}
    (typed : CodeTyped schema authority components input output code) :
    ProgramCertificate schema authority input (fields code) := by
  induction code generalizing input with
  | nil => trivial
  | cons instruction rest ih =>
    cases instruction with
    | field instruction => exact ⟨typed.1, ih typed.2⟩
    | call => trivial
    | exit => trivial

structure Frame where
  native : TypedCalls.Frame
  types : RegisterTypes
  code : List Instruction
  output : RegisterTypes

structure Control where
  pc : Nat
  stack : Nat → Nat
  frames : List Frame
  code : List Instruction
  output : RegisterTypes

structure State where
  data : ConcurrentFields.Machine
  control : Nat → Control

def StackTyped (schema : Schema) (live : Nat → Nat → Prop) (authority : Authority)
    (components : Components) : RegisterTypes → List Frame → Prop
  | _, [] => True
  | output, frame :: rest => RegistersTyped frame.types live frame.native.registers ∧
      CodeTyped schema authority components (TypedCalls.returnTypes frame.types output) frame.output frame.code ∧
      StackTyped schema live authority components frame.output rest

structure WellFormed (schema : Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Authority) (components : Components) (s : State) : Prop where
  data : ConcurrentFields.WellTyped schema live authority s.data
  code : ∀ cpu, CodeTyped schema (authority cpu) components (s.data.types cpu)
    (s.control cpu).output (s.control cpu).code
  bound : ∀ cpu, s.data.code cpu = fields (s.control cpu).code
  frames : ∀ cpu, StackTyped schema live (authority cpu) components (s.control cpu).output (s.control cpu).frames

def native (s : State) (cpu : Nat) : TypedCalls.Machine :=
  ⟨(s.control cpu).pc, s.data.shared.memory, s.data.registers cpu, (s.control cpu).stack,
    (s.control cpu).frames.map Frame.native⟩

def install (s : ConcurrentFields.Machine) (cpu : Nat) (registers : Nat → Nat)
    (types : RegisterTypes) (code : List TypedFields.Instruction) : ConcurrentFields.Machine :=
  {s with registers := put s.registers cpu registers, types := put s.types cpu types, code := put s.code cpu code}

theorem install_typed {schema live authority} (s : ConcurrentFields.Machine) (cpu : Nat)
    (registers : Nat → Nat) (types : RegisterTypes) (code : List TypedFields.Instruction)
    (typed : ConcurrentFields.WellTyped schema live authority s)
    (newRegisters : RegistersTyped types live registers)
    (newCode : ProgramCertificate schema (authority cpu) types code) :
    ConcurrentFields.WellTyped schema live authority (install s cpu registers types code) := by
  refine ⟨typed.1, ?_, ?_⟩
  · intro other
    by_cases same : other = cpu
    · simpa [install, put, same] using newRegisters
    · simpa [install, put, same] using typed.2.1 other
  · intro other
    by_cases same : other = cpu
    · simpa [install, put, same] using newCode
    · simpa [install, put, same] using typed.2.2 other

def fieldStep (schema : Schema) (s : State) (cpu : Nat) (instruction : TypedFields.Instruction)
    (rest : List Instruction) : State :=
  {data := ConcurrentFields.issue schema s.data cpu instruction (fields rest),
   control := put s.control cpu {(s.control cpu) with pc := (s.control cpu).pc + 1, code := rest}}

def enter (s : State) (cpu target : Nat) (function : Function) (rest : List Instruction)
    (framePointer : Nat) (freshStack : Nat → Nat) : State :=
  let entered := TypedCalls.enter target framePointer freshStack (native s cpu)
  let frame : Frame := ⟨⟨(s.control cpu).pc + 1, s.data.registers cpu, (s.control cpu).stack⟩,
    s.data.types cpu, rest, (s.control cpu).output⟩
  {data := install s.data cpu entered.registers function.input (fields function.code),
   control := put s.control cpu ⟨entered.pc, entered.stack, frame :: (s.control cpu).frames, function.code, function.output⟩}

def leave (s : State) (cpu : Nat) (frame : Frame) (rest : List Frame) : State :=
  {data := install s.data cpu (TypedCalls.returnRegisters frame.native.registers (s.data.registers cpu))
      (TypedCalls.returnTypes frame.types (s.data.types cpu)) (fields frame.code),
   control := put s.control cpu ⟨frame.native.returnPC, frame.native.stack, rest, frame.code, frame.output⟩}

inductive Observation where
  | data (event : ConcurrentFields.Observation)
  | call (cpu target : Nat)
  | exit (cpu returnPC : Nat)

inductive Step (schema : Schema) (live : Nat → Nat → Prop) (components : Components) :
    State → Option Observation → State → Prop where
  | field (s : State) (cpu : Nat) (instruction : TypedFields.Instruction) (rest : List Instruction)
      (head : (s.control cpu).code = .field instruction :: rest) :
      Step schema live components s (some (.data (ConcurrentFields.observation s.data cpu instruction)))
        (fieldStep schema s cpu instruction rest)
  | call (s : State) (cpu target : Nat) (function : Function) (rest : List Instruction)
      (framePointer : Nat) (freshStack : Nat → Nat)
      (head : (s.control cpu).code = .call target :: rest) (found : components target = some function)
      (allocated : live framePointer function.stackTag) :
      Step schema live components s (some (.call cpu target)) (enter s cpu target function rest framePointer freshStack)
  | exit (s : State) (cpu : Nat) (frame : Frame) (rest : List Frame) (unreachable : List Instruction)
      (head : (s.control cpu).code = .exit :: unreachable) (saved : (s.control cpu).frames = frame :: rest) :
      Step schema live components s (some (.exit cpu frame.native.returnPC)) (leave s cpu frame rest)
  | environment (s : State) (event : Option ConcurrentFields.Observation) (next : ConcurrentFields.Shared)
      (actual : X86TSO.Step s.data.shared event next)
      (rely : ConcurrentFields.Written (fun address => Accepts live (schema address)) event) :
      Step schema live components s (event.map Observation.data) {s with data := {s.data with shared := next}}

/-- Ordinary data effects preserve each continuation's endpoint. This is an
instruction-position identity, independent of heap/register typing. -/
theorem data_position {schema live components s u event}
    (actual : Step schema live components s (some (.data event)) u) (cpu : Nat) :
    (u.control cpu).pc + (u.control cpu).code.length =
      (s.control cpu).pc + (s.control cpu).code.length := by
  generalize observed : some (Observation.data event) = label at actual
  cases actual with
  | field actor instruction rest head =>
    by_cases same : cpu = actor
    · subst cpu
      simp [fieldStep, put, head, Nat.add_assoc, Nat.add_comm, Nat.add_left_comm]
    · simp [fieldStep, put, same]
  | environment => rfl
  | call => cases observed
  | exit => cases observed

theorem field_preservation {schema live authority components} (s : State) (cpu : Nat)
    (instruction : TypedFields.Instruction) (rest : List Instruction)
    (wf : WellFormed schema live authority components s)
    (head : (s.control cpu).code = .field instruction :: rest) :
    WellFormed schema live authority components (fieldStep schema s cpu instruction rest) := by
  have dataHead : s.data.code cpu = instruction :: fields rest := by rw [wf.bound cpu, head]; rfl
  have tail := wf.code cpu
  rw [head] at tail
  refine ⟨ConcurrentFields.issue_typed schema live authority s.data cpu instruction (fields rest) dataHead wf.data, ?_, ?_, ?_⟩
  · intro other
    by_cases same : other = cpu
    · simpa [fieldStep, ConcurrentFields.issue, put, same] using tail.2
    · simpa [fieldStep, ConcurrentFields.issue, put, same] using wf.code other
  · intro other
    by_cases same : other = cpu
    · simp [fieldStep, ConcurrentFields.issue, put, same]
    · simpa [fieldStep, ConcurrentFields.issue, put, same] using wf.bound other
  · intro other
    by_cases same : other = cpu <;> simpa [fieldStep, put, same] using wf.frames other

theorem enter_preservation {schema live authority components} (s : State) (cpu target : Nat)
    (function : Function) (rest : List Instruction) (framePointer : Nat) (freshStack : Nat → Nat)
    (certified : Certified schema authority components) (wf : WellFormed schema live authority components s)
    (head : (s.control cpu).code = .call target :: rest) (found : components target = some function)
    (allocated : live framePointer function.stackTag) :
    WellFormed schema live authority components (enter s cpu target function rest framePointer freshStack) := by
  obtain ⟨declared, lookup, inputs, continuation⟩ : ∃ declared, components target = some declared ∧
      TypedCalls.entryTypes (s.data.types cpu) declared.stackTag = declared.input ∧
      CodeTyped schema (authority cpu) components (TypedCalls.returnTypes (s.data.types cpu) declared.output)
        (s.control cpu).output rest := by simpa only [head, CodeTyped] using wf.code cpu
  have equal : declared = function := Option.some.inj (lookup.symm.trans found)
  subst declared
  have body := certified cpu target function found
  have registers := TypedCalls.entry_registers_typed live (s.data.types cpu) (native s cpu)
    target framePointer function.stackTag freshStack (wf.data.2.1 cpu) allocated
  rw [inputs] at registers
  refine ⟨install_typed s.data cpu _ function.input (fields function.code) wf.data registers (prefix_certificate body), ?_, ?_, ?_⟩
  · intro other
    by_cases same : other = cpu
    · simpa [enter, install, put, same] using body
    · simpa [enter, install, put, same] using wf.code other
  · intro other
    by_cases same : other = cpu
    · simp [enter, install, put, same]
    · simpa [enter, install, put, same] using wf.bound other
  · intro other
    by_cases same : other = cpu
    · subst other
      simp only [enter, put, if_pos rfl, StackTyped]
      exact ⟨wf.data.2.1 cpu, continuation, wf.frames cpu⟩
    · simpa [enter, put, same] using wf.frames other

theorem leave_preservation {schema live authority components} (s : State) (cpu : Nat)
    (frame : Frame) (rest : List Frame) (unreachable : List Instruction)
    (wf : WellFormed schema live authority components s)
    (head : (s.control cpu).code = .exit :: unreachable) (saved : (s.control cpu).frames = frame :: rest) :
    WellFormed schema live authority components (leave s cpu frame rest) := by
  have output : s.data.types cpu = (s.control cpu).output := by simpa only [head, CodeTyped] using wf.code cpu
  have stack := wf.frames cpu
  rw [saved] at stack
  have continuation : CodeTyped schema (authority cpu) components
      (TypedCalls.returnTypes frame.types (s.data.types cpu)) frame.output frame.code := by
    simpa only [output] using stack.2.1
  have registers := TypedCalls.return_registers_typed live frame.types (s.data.types cpu)
    frame.native.registers (s.data.registers cpu) stack.1 (wf.data.2.1 cpu)
  refine ⟨install_typed s.data cpu _ _ (fields frame.code) wf.data registers (prefix_certificate continuation), ?_, ?_, ?_⟩
  · intro other
    by_cases same : other = cpu
    · simpa [leave, install, put, same] using continuation
    · simpa [leave, install, put, same] using wf.code other
  · intro other
    by_cases same : other = cpu
    · simp [leave, install, put, same]
    · simpa [leave, install, put, same] using wf.bound other
  · intro other
    by_cases same : other = cpu
    · simpa [leave, put, same] using stack.2.2
    · simpa [leave, put, same] using wf.frames other

theorem preservation {schema live authority components s u event}
    (certified : Certified schema authority components) (wf : WellFormed schema live authority components s)
    (actual : Step schema live components s event u) : WellFormed schema live authority components u := by
  cases actual with
  | field cpu instruction rest head => exact field_preservation s cpu instruction rest wf head
  | call cpu target function rest framePointer freshStack head found allocated =>
    exact enter_preservation s cpu target function rest framePointer freshStack certified wf head found allocated
  | exit cpu frame rest unreachable head saved => exact leave_preservation s cpu frame rest unreachable wf head saved
  | environment event next actual rely =>
    exact ⟨⟨ConcurrentFields.typed_shared_step schema live actual wf.data.1 rely, wf.data.2⟩, wf.code, wf.bound, wf.frames⟩

theorem execution_typed {schema live authority components s u trace}
    (certified : Certified schema authority components) (wf : WellFormed schema live authority components s)
    (run : Execution (Step schema live components) s trace u) : WellFormed schema live authority components u := by
  induction run with
  | nil => exact wf
  | cons first _ ih => exact ih (preservation certified wf first)

theorem enter_native (s : State) (cpu target : Nat) (function : Function) (rest : List Instruction)
    (framePointer : Nat) (freshStack : Nat → Nat) :
    native (enter s cpu target function rest framePointer freshStack) cpu =
      TypedCalls.enter target framePointer freshStack (native s cpu) := by
  simp [native, enter, install, put, TypedCalls.enter]

theorem leave_native (s : State) (cpu : Nat) (frame : Frame) (rest : List Frame)
    (saved : (s.control cpu).frames = frame :: rest) :
    TypedCalls.leave (native s cpu) = some (native (leave s cpu frame rest) cpu) := by
  simp [native, saved, leave, install, put, TypedCalls.leave]

theorem run_typed {schema live authority components} (states : Nat → State)
    (labels : Nat → Option Observation) (certified : Certified schema authority components)
    (initial : WellFormed schema live authority components (states 0))
    (run : Run (Step schema live components) states labels) :
    ∀ turn, WellFormed schema live authority components (states turn) := by
  intro turn
  induction turn with
  | zero => exact initial
  | succ turn ih => exact preservation certified ih (run turn)

theorem enter_shared (s : State) (cpu target : Nat) (function : Function) (rest : List Instruction)
    (framePointer : Nat) (freshStack : Nat → Nat) :
    (enter s cpu target function rest framePointer freshStack).data.shared = s.data.shared := rfl

theorem leave_shared (s : State) (cpu : Nat) (frame : Frame) (rest : List Frame) :
    (leave s cpu frame rest).data.shared = s.data.shared := rfl

theorem enter_other_cpu (s : State) (cpu other target : Nat) (function : Function)
    (rest : List Instruction) (framePointer : Nat) (freshStack : Nat → Nat) (different : other ≠ cpu) :
    (enter s cpu target function rest framePointer freshStack).control other = s.control other ∧
    (enter s cpu target function rest framePointer freshStack).data.registers other = s.data.registers other ∧
    (enter s cpu target function rest framePointer freshStack).data.types other = s.data.types other ∧
    (enter s cpu target function rest framePointer freshStack).data.code other = s.data.code other := by
  simp [enter, install, put, different]

theorem leave_other_cpu (s : State) (cpu other : Nat) (frame : Frame) (rest : List Frame)
    (different : other ≠ cpu) :
    (leave s cpu frame rest).control other = s.control other ∧
    (leave s cpu frame rest).data.registers other = s.data.registers other ∧
    (leave s cpu frame rest).data.types other = s.data.types other ∧
    (leave s cpu frame rest).data.code other = s.data.code other := by
  simp [leave, install, put, different]

theorem leave_result (s : State) (cpu : Nat) (frame : Frame) (rest : List Frame) :
    (leave s cpu frame rest).data.registers cpu 0 = s.data.registers cpu 0 := by
  simp [leave, install, put, TypedCalls.returnRegisters]

theorem leave_saved_register (s : State) (cpu : Nat) (frame : Frame) (rest : List Frame)
    (register : Nat) (saved : TypedCalls.CalleeSaved register) :
    (leave s cpu frame rest).data.registers cpu register = frame.native.registers register := by
  have nonzero : register ≠ 0 := by have := saved.1; omega
  simp [leave, install, put, TypedCalls.returnRegisters, nonzero, saved]

theorem leave_continuation (s : State) (cpu : Nat) (frame : Frame) (rest : List Frame) :
    (leave s cpu frame rest).control cpu =
      ⟨frame.native.returnPC, frame.native.stack, rest, frame.code, frame.output⟩ := by
  simp [leave, put]

def memoryLabel : Option Observation → Option ConcurrentFields.Observation
  | some (.data event) => some event
  | _ => none

theorem memory_step {schema live components s u event} (actual : Step schema live components s event u) :
    RuleTSO.WithIdle X86TSO.Step s.data.shared (memoryLabel event) u.data.shared := by
  cases actual with
  | field cpu instruction rest head => exact Or.inr (ConcurrentFields.issue_memory_step schema s.data cpu instruction (fields rest))
  | call => exact Or.inl ⟨rfl, rfl⟩
  | exit => exact Or.inl ⟨rfl, rfl⟩
  | environment event next actual rely =>
    exact Or.inr (by cases event <;> simpa [memoryLabel] using actual)

def memoryTrace (trace : List Observation) : List ConcurrentFields.Observation :=
  trace.flatMap (fun event => (memoryLabel (some event)).toList)

theorem memory_trace_append (event : Option Observation) (trace : List Observation) :
    memoryTrace (event.toList ++ trace) = (memoryLabel event).toList ++ memoryTrace trace := by
  cases event with
  | none => rfl
  | some event => cases event <;> simp [memoryTrace, memoryLabel]

theorem memory_execution {schema live components s u trace} (run : Execution (Step schema live components) s trace u) :
    Execution (RuleTSO.WithIdle X86TSO.Step) s.data.shared (memoryTrace trace) u.data.shared := by
  induction run with
  | nil => exact .nil _
  | cons first _ ih =>
    rw [memory_trace_append]
    exact .cons (memory_step first) ih

theorem memory_execution_exact {schema live components s u trace}
    (run : Execution (Step schema live components) s trace u) :
    Execution X86TSO.Step s.data.shared (memoryTrace trace) u.data.shared :=
  TSORegions.erase_idles _ (memory_execution run)

theorem memory_run {schema live components} (states : Nat → State) (labels : Nat → Option Observation)
    (run : Run (Step schema live components) states labels) :
    Run (RuleTSO.WithIdle X86TSO.Step) (fun turn => (states turn).data.shared)
      (fun turn => memoryLabel (labels turn)) := fun turn => memory_step (run turn)

theorem joint_execution {schema live authority components s u trace}
    (certified : Certified schema authority components) (wf : WellFormed schema live authority components s)
    (run : Execution (Step schema live components) s trace u) :
    WellFormed schema live authority components u ∧
      Execution X86TSO.Step s.data.shared (memoryTrace trace) u.data.shared :=
  ⟨execution_typed certified wf run, memory_execution_exact run⟩

/-- Functional shared invariants still require the guarantee of EVERY issued
write, including environment writers. CALL/EXIT have no shared-memory effect. -/
def StableStep (schema : Schema) (live : Nat → Nat → Prop) (components : Components)
    (invariant : Heap → Prop) (s : State) (event : Option Observation) (u : State) : Prop :=
  Step schema live components s event u ∧
    ConcurrentFields.Written (ConcurrentFields.Preserves invariant) (memoryLabel event)

theorem invariant_step {schema live components invariant s u event}
    (valid : ConcurrentFields.Committed invariant s.data)
    (actual : StableStep schema live components invariant s event u) :
    ConcurrentFields.Committed invariant u.data := by
  rcases memory_step actual.1 with idle | effect
  · change invariant u.data.shared.memory ∧ ConcurrentFields.Buffered (ConcurrentFields.Preserves invariant) u.data.shared
    rw [← idle.2]
    exact valid
  · exact ConcurrentFields.shared_step invariant (ConcurrentFields.Preserves invariant)
      (fun _ _ allowed => allowed) effect valid.1 valid.2 actual.2

theorem invariant_execution {schema live components invariant s u trace}
    (valid : ConcurrentFields.Committed invariant s.data)
    (run : Execution (StableStep schema live components invariant) s trace u) :
    ConcurrentFields.Committed invariant u.data := by
  induction run with
  | nil => exact valid
  | cons first _ ih => exact ih (invariant_step valid first)

theorem invariant_run {schema live components invariant} (states : Nat → State) (labels : Nat → Option Observation)
    (initial : ConcurrentFields.Committed invariant (states 0).data)
    (run : Run (StableStep schema live components invariant) states labels) :
    ∀ turn, ConcurrentFields.Committed invariant (states turn).data := by
  intro turn
  induction turn with
  | zero => exact initial
  | succ turn ih => exact invariant_step ih (run turn)

/-- Data fields and original environment effects retain every saved call
frame. The claim follows from the actual old step, not a frame oracle. -/
theorem data_frames {schema live components s u event}
    (actual : Step schema live components s (some (.data event)) u) (cpu : Nat) :
    (u.control cpu).frames = (s.control cpu).frames := by
  generalize observed : some (Observation.data event) = label at actual
  cases actual with
  | field selected instruction rest head =>
    by_cases same : cpu = selected <;> simp [fieldStep, put, same]
  | environment => rfl
  | call => cases observed
  | exit => cases observed

end Replacement.InterleavedCalls
