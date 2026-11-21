import Core.X86Store
import Instances.EBPFOS.TypedFields

namespace Replacement.EBPFOS.BufferedStores
open Replacement.TypedFields

/-- The original raw BPF STX certificate identifies the native address. The
shared source/LOAD address arithmetic is reused, not implemented separately. -/
theorem native_store_address (raw : Scalar.Instruction) (schema : Schema) (authority : Authority)
    (types : RegisterTypes) (source base : Fin 11) (offset : X86Load.Displacement)
    (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine) (displacement address : Nat)
    (certificate : TypedFields.StoreCertificate raw schema authority types
      (TypedFields.nativeView (X86Store.view s cpu context)) base.val source.val displacement address)
    (meaning : offset.value = BitVec.ofNat 64 displacement) :
    (X86Load.address context ⟨ImmediateJIT.registerMap source, ImmediateJIT.registerMap base, offset⟩).toNat = address :=
  TypedFields.native_effective_address (ImmediateJIT.registerMap source) base offset (X86Store.view s cpu context)
    displacement address certificate.2.1 (by have := certificate.2.2.1; omega)
    (by have := certificate.2.2.2.1; omega) meaning

/-- Actual fetched STORE bytes and the original static field/source type
evidence produce a typed ISSUED word in the original physical CPU queue.
Committed memory is unchanged. No runtime pointer/authority test is added. -/
theorem certified_buffered_store (raw : Scalar.Instruction) (schema : Schema) (live : Nat → Nat → Prop)
    (authority : Authority) (types : RegisterTypes) (source base : Fin 11) (offset : X86Load.Displacement)
    (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine) (displacement address : Nat)
    (certificate : TypedFields.StoreCertificate raw schema authority types
      (TypedFields.nativeView (X86Store.view s cpu context)) base.val source.val displacement address)
    (meaning : offset.value = BitVec.ofNat 64 displacement)
    (registers : RegistersTyped types live (TypedFields.nativeView (X86Store.view s cpu context)).registers)
    (fetched : X86Store.Fetched (X86Store.view s cpu context)
      ⟨ImmediateJIT.registerMap source, ImmediateJIT.registerMap base, offset⟩) :
    ∃ cell, (NativeCells.address cell).toNat = address ∧ raw.opcode = 0x7b ∧ authority.writable address ∧
      Accepts live (schema address) (context.registers (ImmediateJIT.registerMap source)).toNat ∧
      X86Store.Step cpu (s, context)
        (some (.store cpu cell (context.registers (ImmediateJIT.registerMap source))))
        (X86Store.issue s cpu context ⟨ImmediateJIT.registerMap source, ImmediateJIT.registerMap base, offset⟩ cell) ∧
      (X86Store.issue s cpu context ⟨ImmediateJIT.registerMap source, ImmediateJIT.registerMap base, offset⟩ cell).1.memory = s.memory ∧
      (X86Store.issue s cpu context ⟨ImmediateJIT.registerMap source, ImmediateJIT.registerMap base, offset⟩ cell).1.buffers cpu =
        s.buffers cpu ++ [(cell, context.registers (ImmediateJIT.registerMap source))] := by
  let instruction : X86Load.Instruction := ⟨ImmediateJIT.registerMap source, ImmediateJIT.registerMap base, offset⟩
  have resolved := native_store_address raw schema authority types source base offset s cpu context displacement address certificate meaning
  have aligned : (X86Load.address context instruction).toNat % 8 = 0 := by rw [resolved]; exact certificate.2.2.2.2.1
  obtain ⟨cell, cellAddress⟩ := NativeCells.address_complete (X86Load.address context instruction) aligned
  have sourceType := certificate.2.2.2.2.2.2
  have typed := registers source.val
  rw [sourceType] at typed
  have accepted : Accepts live (schema address) (context.registers (ImmediateJIT.registerMap source)).toNat := by
    simpa [TypedFields.nativeView, TypedFields.nativeRegisters, source.isLt, X86Store.view] using typed
  have effects := X86Store.issue_effects s cpu context instruction cell
  refine ⟨cell, (congrArg BitVec.toNat cellAddress).trans resolved, ?_, certificate.2.2.2.2.2.1,
    accepted, X86Store.Step.store s context instruction cell fetched cellAddress.symm, effects.2.2.2.1, effects.2.2.2.2.1⟩
  have shape := certificate.1
  simp [shape]

/-- The source certificate now preserves the ENTIRE finite committed/buffered
typed state, not only the newly issued word. It reuses the old certificate and
the original TSO type theorem through the proved finite-index embedding. -/
theorem certified_buffered_store_preserves (raw : Scalar.Instruction) (schema : Schema)
    (live : Nat → Nat → Prop) (authority : Authority) (types : RegisterTypes)
    (source base : Fin 11) (offset : X86Load.Displacement) (s : NativeCells.Machine)
    (cpu : Nat) (context : X86Immediate.Machine) (displacement address : Nat)
    (certificate : TypedFields.StoreCertificate raw schema authority types
      (TypedFields.nativeView (X86Store.view s cpu context)) base.val source.val displacement address)
    (meaning : offset.value = BitVec.ofNat 64 displacement)
    (registers : RegistersTyped types live (TypedFields.nativeView (X86Store.view s cpu context)).registers)
    (typed : NativeCells.Typed schema live s)
    (fetched : X86Store.Fetched (X86Store.view s cpu context)
      ⟨ImmediateJIT.registerMap source, ImmediateJIT.registerMap base, offset⟩) :
    ∃ cell, (NativeCells.address cell).toNat = address ∧ raw.opcode = 0x7b ∧ authority.writable address ∧
      X86Store.Step cpu (s, context)
        (some (.store cpu cell (context.registers (ImmediateJIT.registerMap source))))
        (X86Store.issue s cpu context ⟨ImmediateJIT.registerMap source, ImmediateJIT.registerMap base, offset⟩ cell) ∧
      NativeCells.Typed schema live
        (X86Store.issue s cpu context ⟨ImmediateJIT.registerMap source, ImmediateJIT.registerMap base, offset⟩ cell).1 := by
  obtain ⟨cell, resolved, opcode, writable, accepted, actual, _, _⟩ :=
    certified_buffered_store raw schema live authority types source base offset s cpu context
      displacement address certificate meaning registers fetched
  refine ⟨cell, resolved, opcode, writable, actual, ?_⟩
  apply NativeCells.typed_step typed (X86Store.memory_step actual)
  change Accepts live (NativeCells.indexedSchema schema cell.val)
    (context.registers (ImmediateJIT.registerMap source)).toNat
  rw [NativeCells.indexed_schema_at, resolved]
  exact accepted

/-- The actual forwarded LOAD obtains a live typed pointer from finite
committed cells AND their original CPU queues. No overlapping all-Nat byte
heap typing assumption, or unproved verifier-to-lifetime implication, is used. -/
theorem certified_forwarded_pointer_load (raw : Scalar.Instruction) (schema : Schema)
    (live : Nat → Nat → Prop) (authority : Authority) (types : RegisterTypes)
    (target base : Fin 11) (offset : X86Load.Displacement) (s : NativeCells.Machine)
    (cpu : Nat) (context : X86Immediate.Machine) (displacement address tag : Nat)
    (certificate : TypedFields.LoadCertificate raw schema authority types
      (TypedFields.nativeView (X86Store.view s cpu context)) target.val base.val displacement address)
    (meaning : offset.value = BitVec.ofNat 64 displacement)
    (typed : NativeCells.Typed schema live s) (field : schema address = .pointer tag)
    (fetched : X86Load.Fetched (X86Store.view s cpu context)
      ⟨ImmediateJIT.registerMap target, ImmediateJIT.registerMap base, offset⟩) :
    ∃ cell next, (NativeCells.address cell).toNat = address ∧ raw.opcode = 0x79 ∧ authority.readable address ∧
      X86Load.tick (X86Store.view s cpu context) = some next ∧
      next.registers (ImmediateJIT.registerMap target) = X86TSO.read s cpu cell ∧
      live (next.registers (ImmediateJIT.registerMap target)).toNat tag ∧
      X86TSO.Step s (some (.load cpu cell (next.registers (ImmediateJIT.registerMap target)))) s := by
  let instruction : X86Load.Instruction :=
    ⟨ImmediateJIT.registerMap target, ImmediateJIT.registerMap base, offset⟩
  have resolved := TypedFields.native_load_address raw schema authority types target base offset
    (X86Store.view s cpu context) displacement address certificate meaning
  have aligned : (X86Load.address context instruction).toNat % 8 = 0 := by
    rw [show X86Load.address context instruction = X86Load.address (X86Store.view s cpu context) instruction from rfl, resolved]
    exact certificate.2.2.2.2.1
  obtain ⟨cell, cellAddress⟩ := NativeCells.address_complete (X86Load.address context instruction) aligned
  have addressSame : (NativeCells.address cell).toNat = address :=
    (congrArg BitVec.toNat cellAddress).trans resolved
  have effects := X86Store.forwarded_native_load s cpu context instruction cell fetched cellAddress.symm
  have accepted := NativeCells.typed_read schema live s cpu cell typed
  rw [addressSame, field] at accepted
  refine ⟨cell, X86Load.execute instruction (X86Load.encode instruction).length (X86Store.view s cpu context),
    addressSame, ?_, certificate.2.2.2.2.2, effects.1, effects.2.1, ?_, effects.2.2⟩
  · simp [certificate.1]
  · rw [effects.2.1]
    exact accepted

/-- The native issued shared state equals the shared state of the ORIGINAL
typed-field instruction interpreter. Actual abstract code/head and register
binding remain explicit; no whole desired simulation is assumed. -/
theorem store_issue_refinement (schema : Schema) (s : NativeCells.Machine) (cpu : Nat)
    (context : X86Immediate.Machine) (instruction : X86Store.Instruction) (cell : NativeCells.Cell)
    (model : ConcurrentFields.Machine) (source : Nat) (rest : List Instruction)
    (shared : model.shared = NativeCells.logical s)
    (register : model.registers cpu source = (context.registers instruction.target).toNat) :
    (ConcurrentFields.issue (NativeCells.indexedSchema schema) model cpu (.store cell.val source) rest).shared =
      NativeCells.logical (X86Store.issue s cpu context instruction cell).1 := by
  change X86TSO.enqueue model.shared cpu (cell.val, model.registers cpu source) =
    NativeCells.logical (X86TSO.enqueue s cpu (cell, context.registers instruction.target))
  rw [NativeCells.logical_enqueue, shared, register]

theorem store_model_step (schema : Schema) (live : Nat → Nat → Prop)
    (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine)
    (instruction : X86Store.Instruction) (cell : NativeCells.Cell)
    (model : ConcurrentFields.Machine) (source : Nat) (rest : List Instruction)
    (shared : model.shared = NativeCells.logical s)
    (register : model.registers cpu source = (context.registers instruction.target).toNat)
    (head : model.code cpu = Instruction.store cell.val source :: rest) :
    ConcurrentFields.Step (NativeCells.indexedSchema schema) live model
      (some (.store cpu cell.val (context.registers instruction.target).toNat))
      (ConcurrentFields.issue (NativeCells.indexedSchema schema) model cpu (.store cell.val source) rest) ∧
      (ConcurrentFields.issue (NativeCells.indexedSchema schema) model cpu (.store cell.val source) rest).shared =
        NativeCells.logical (X86Store.issue s cpu context instruction cell).1 := by
  refine ⟨?_, store_issue_refinement schema s cpu context instruction cell model source rest shared register⟩
  rw [← register]
  exact .instruction model cpu (.store cell.val source) rest head

/-- One actual fetched STORE is connected to a provider/entry-bound action of
the EXISTING selector, in both live and captured modes, and to the SAME physical
FIFO state. Source code position, register binding, typed program and native
fetch/address evidence are all named. This is not whole-kernel refinement. -/
theorem selected_store_action {Context : Type} (schema : Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Authority) (components : Provider → Entry → List Instruction)
    (selector : RuleTSO.State Context) (thread cpu : Nat) (task : RuleSelection.Task)
    (innerContext : Context) (entry : Entry) (provider : Provider)
    (s : NativeCells.Machine) (context : X86Immediate.Machine)
    (instruction : X86Store.Instruction) (cell : NativeCells.Cell) (source : Nat) (rest : List Instruction)
    (wf : RuleSelection.WellFormed selector)
    (typed : ConcurrentFields.WellTyped (NativeCells.indexedSchema schema) live authority selector.resource)
    (active : selector.active thread = some task)
    (selected : RuleSelection.resolve .live selector task entry = some provider)
    (bodyHead : (components provider entry).drop task.localState = Instruction.store cell.val source :: rest)
    (code : selector.resource.code cpu = (components provider entry).drop task.localState)
    (shared : selector.resource.shared = NativeCells.logical s)
    (register : selector.resource.registers cpu source = (context.registers instruction.target).toNat)
    (fetched : X86Store.Fetched (X86Store.view s cpu context) instruction)
    (resolved : X86Load.address context instruction = NativeCells.address cell) :
    ∃ next,
      X86Store.Step cpu (s, context) (some (.store cpu cell (context.registers instruction.target)))
        (X86Store.issue s cpu context instruction cell) ∧
      RuleTSO.Step (RuleTSO.fieldBody (NativeCells.indexedSchema schema) components) .live selector
        (some (.action thread task.origin task.choice.scope entry provider
          (some (.store cpu cell.val (context.registers instruction.target).toNat)))) next ∧
      RuleTSO.Step (RuleTSO.fieldBody (NativeCells.indexedSchema schema) components) .fixed selector
        (some (.action thread task.origin task.choice.scope entry provider
          (some (.store cpu cell.val (context.registers instruction.target).toNat)))) next ∧
      next.resource.shared = NativeCells.logical (X86Store.issue s cpu context instruction cell).1 ∧
      RuleSelection.WellFormed next ∧
      ConcurrentFields.WellTyped (NativeCells.indexedSchema schema) live authority next.resource ∧
      NativeCells.Typed schema live (X86Store.issue s cpu context instruction cell).1 := by
  let operation : Instruction := .store cell.val source
  let resource := ConcurrentFields.issue (NativeCells.indexedSchema schema) selector.resource cpu operation rest
  let event := some (ConcurrentFields.observation selector.resource cpu operation)
  let next : RuleTSO.State Context :=
    {selector with
      resource := resource
      active := put selector.active thread (some {task with localState := task.localState + 1})}
  have selection := RuleTSO.selected_field_action (NativeCells.indexedSchema schema) components selector
    thread cpu task innerContext entry provider operation rest wf active selected bodyHead code
  have action : RuleTSO.Step (RuleTSO.fieldBody (NativeCells.indexedSchema schema) components) .live selector
      (some (.action thread task.origin task.choice.scope entry provider event)) next :=
    selection.1
  have effects := store_model_step schema live s cpu context instruction cell selector.resource source rest
    shared register (code.trans bodyHead)
  have nextTyped := ConcurrentFields.step_typed typed effects.1
  have physicalTyped : NativeCells.Typed schema live (X86Store.issue s cpu context instruction cell).1 := by
    apply NativeCells.typed_of_logical schema live
    rw [← effects.2]
    exact nextTyped.1
  have eventSame : event = some (.store cpu cell.val (context.registers instruction.target).toNat) := by
    simp only [event, operation, ConcurrentFields.observation, register]
  rw [eventSame] at action
  exact ⟨next, .store s context instruction cell fetched resolved, action, RuleTSO.reference_step wf action,
    effects.2, RuleTSO.preservation wf action, nextTyped, physicalTyped⟩

/-- All original environment events may interleave with fetched STOREs. Every
writer, including an exchange or another CPU, must satisfy the stated fixed
schema/live rely. The native execution itself is retained, not assumed equal
to an independently chosen abstract execution. -/
theorem typed_native_execution {schema live cpu before after trace}
    (initial : NativeCells.Typed schema live before.1)
    (actual : Execution (X86Store.Step cpu) before trace after)
    (writers : ∀ event ∈ trace,
      ConcurrentFields.Written (fun point => Accepts live (NativeCells.indexedSchema schema point))
        (some (NativeCells.logicalEvent event))) :
    NativeCells.Typed schema live after.1 ∧
      Execution X86TSO.Step (NativeCells.logical before.1) (trace.map NativeCells.logicalEvent)
        (NativeCells.logical after.1) :=
  ⟨NativeCells.typed_execution initial (X86Store.memory_execution actual) writers,
    NativeCells.logical_execution (X86Store.memory_execution actual)⟩

theorem typed_native_run {schema live} (cpu : Nat)
    (states : Nat → NativeCells.Machine × X86Immediate.Machine)
    (labels : Nat → Option (X86TSO.Event NativeCells.Cell X86Immediate.Word))
    (initial : NativeCells.Typed schema live (states 0).1) (actual : Run (X86Store.Step cpu) states labels)
    (writers : ∀ turn,
      ConcurrentFields.Written (fun point => Accepts live (NativeCells.indexedSchema schema point))
        ((labels turn).map NativeCells.logicalEvent)) :
    (∀ turn, NativeCells.Typed schema live (states turn).1) ∧
      Run X86TSO.Step (fun turn => NativeCells.logical (states turn).1)
        (fun turn => (labels turn).map NativeCells.logicalEvent) :=
  ⟨NativeCells.typed_run _ labels initial (X86Store.memory_run cpu states labels actual) writers,
    NativeCells.logical_run _ labels (X86Store.memory_run cpu states labels actual)⟩

/-! LOAD register correspondence for the same physical queues and source map.
The old snapshot LOAD proof supplies register effects only; heap correspondence
uses the proved finite logical-cell embedding instead of overlapping byte cells. -/

theorem load_registers_refinement (target base : Fin 11) (offset : X86Load.Displacement)
    (s : NativeCells.Machine) (cpu : Nat) (context : X86Immediate.Machine) (cell : NativeCells.Cell)
    (fetched : X86Load.Fetched (X86Store.view s cpu context)
      ⟨ImmediateJIT.registerMap target, ImmediateJIT.registerMap base, offset⟩)
    (resolved : X86Load.address context
      ⟨ImmediateJIT.registerMap target, ImmediateJIT.registerMap base, offset⟩ = NativeCells.address cell) :
    TypedFields.nativeRegisters
        (X86Load.execute ⟨ImmediateJIT.registerMap target, ImmediateJIT.registerMap base, offset⟩
          (X86Load.encode ⟨ImmediateJIT.registerMap target, ImmediateJIT.registerMap base, offset⟩).length
          (X86Store.view s cpu context)) =
      put (TypedFields.nativeRegisters context) target.val (X86TSO.read s cpu cell).toNat := by
  let instruction : X86Load.Instruction :=
    ⟨ImmediateJIT.registerMap target, ImmediateJIT.registerMap base, offset⟩
  have original := TypedFields.native_load_step target base offset fetched
    (X86Load.fetched_tick (X86Store.view s cpu context) instruction fetched)
  have registers := congrArg Replacement.TypedFields.Machine.registers original
  have value : TypedFields.nativeHeap (X86Store.view s cpu context).memory
      (X86Load.address (X86Store.view s cpu context) instruction).toNat = (X86TSO.read s cpu cell).toNat := by
    unfold TypedFields.nativeHeap
    rw [BitVec.ofNat_toNat]
    change (X86Control.readWord (NativeCells.cpuBytes s cpu) (X86Load.address context instruction)).toNat = _
    rw [resolved, NativeCells.forwarded_bytes]
  change TypedFields.nativeRegisters (X86Load.execute instruction (X86Load.encode instruction).length
      (X86Store.view s cpu context)) =
    put (TypedFields.nativeRegisters (X86Store.view s cpu context)) target.val
      (TypedFields.nativeHeap (X86Store.view s cpu context).memory
        (X86Load.address (X86Store.view s cpu context) instruction).toNat) at registers
  rw [value] at registers
  exact registers

theorem load_issue_refinement (schema : Schema) (s : NativeCells.Machine) (cpu : Nat)
    (context : X86Immediate.Machine) (target base : Fin 11) (offset : X86Load.Displacement)
    (cell : NativeCells.Cell) (model : ConcurrentFields.Machine) (rest : List Instruction)
    (shared : model.shared = NativeCells.logical s)
    (registers : model.registers cpu = TypedFields.nativeRegisters context)
    (fetched : X86Load.Fetched (X86Store.view s cpu context)
      ⟨ImmediateJIT.registerMap target, ImmediateJIT.registerMap base, offset⟩)
    (resolved : X86Load.address context
      ⟨ImmediateJIT.registerMap target, ImmediateJIT.registerMap base, offset⟩ = NativeCells.address cell) :
    let next := X86Load.execute ⟨ImmediateJIT.registerMap target, ImmediateJIT.registerMap base, offset⟩
      (X86Load.encode ⟨ImmediateJIT.registerMap target, ImmediateJIT.registerMap base, offset⟩).length
      (X86Store.view s cpu context)
    let logical := ConcurrentFields.issue (NativeCells.indexedSchema schema) model cpu (.load target.val cell.val) rest
    logical.shared = NativeCells.logical s ∧ logical.registers cpu = TypedFields.nativeRegisters next := by
  refine ⟨shared, ?_⟩
  rw [load_registers_refinement target base offset s cpu context cell fetched resolved]
  simp only [ConcurrentFields.issue, put, if_pos rfl, shared, registers,
    NativeCells.logical_read, ite_true]

theorem load_model_step (schema : Schema) (live : Nat → Nat → Prop)
    (s : NativeCells.Machine) (cpu : Nat) (target : Fin 11) (cell : NativeCells.Cell)
    (model : ConcurrentFields.Machine) (rest : List Instruction)
    (shared : model.shared = NativeCells.logical s)
    (head : model.code cpu = Instruction.load target.val cell.val :: rest) :
    ConcurrentFields.Step (NativeCells.indexedSchema schema) live model
      (some (.load cpu cell.val (X86TSO.read s cpu cell).toNat))
      (ConcurrentFields.issue (NativeCells.indexedSchema schema) model cpu (.load target.val cell.val) rest) := by
  have actual : ConcurrentFields.Step (NativeCells.indexedSchema schema) live model
      (some (ConcurrentFields.observation model cpu (.load target.val cell.val)))
      (ConcurrentFields.issue (NativeCells.indexedSchema schema) model cpu (.load target.val cell.val) rest) :=
    .instruction model cpu (.load target.val cell.val) rest head
  simpa only [ConcurrentFields.observation, shared, NativeCells.logical_read] using actual

/-- Fetched LOAD and the original field-program step have the same register
update and selected configuration. All CPU registers of the source map, native
fetch/address and provider/entry/code position bindings are explicit. -/
theorem selected_load_action {Context : Type} (schema : Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Authority) (components : Provider → Entry → List Instruction)
    (selector : RuleTSO.State Context) (thread cpu : Nat) (task : RuleSelection.Task)
    (innerContext : Context) (entry : Entry) (provider : Provider)
    (s : NativeCells.Machine) (context : X86Immediate.Machine) (target base : Fin 11)
    (offset : X86Load.Displacement) (cell : NativeCells.Cell) (rest : List Instruction)
    (wf : RuleSelection.WellFormed selector)
    (typed : ConcurrentFields.WellTyped (NativeCells.indexedSchema schema) live authority selector.resource)
    (active : selector.active thread = some task)
    (selected : RuleSelection.resolve .live selector task entry = some provider)
    (bodyHead : (components provider entry).drop task.localState = Instruction.load target.val cell.val :: rest)
    (code : selector.resource.code cpu = (components provider entry).drop task.localState)
    (shared : selector.resource.shared = NativeCells.logical s)
    (registers : selector.resource.registers cpu = TypedFields.nativeRegisters context)
    (fetched : X86Load.Fetched (X86Store.view s cpu context)
      ⟨ImmediateJIT.registerMap target, ImmediateJIT.registerMap base, offset⟩)
    (resolved : X86Load.address context
      ⟨ImmediateJIT.registerMap target, ImmediateJIT.registerMap base, offset⟩ = NativeCells.address cell) :
    let instruction : X86Load.Instruction :=
      ⟨ImmediateJIT.registerMap target, ImmediateJIT.registerMap base, offset⟩
    let native := X86Load.execute instruction (X86Load.encode instruction).length (X86Store.view s cpu context)
    ∃ next,
      X86Store.Step cpu (s, context) (some (.load cpu cell (X86TSO.read s cpu cell))) (s, native) ∧
      X86Load.tick (X86Store.view s cpu context) = some native ∧
      RuleTSO.Step (RuleTSO.fieldBody (NativeCells.indexedSchema schema) components) .live selector
        (some (.action thread task.origin task.choice.scope entry provider
          (some (.load cpu cell.val (X86TSO.read s cpu cell).toNat)))) next ∧
      RuleTSO.Step (RuleTSO.fieldBody (NativeCells.indexedSchema schema) components) .fixed selector
        (some (.action thread task.origin task.choice.scope entry provider
          (some (.load cpu cell.val (X86TSO.read s cpu cell).toNat)))) next ∧
      next.resource.shared = NativeCells.logical s ∧
      next.resource.registers cpu = TypedFields.nativeRegisters native ∧
      RuleSelection.WellFormed next ∧
      ConcurrentFields.WellTyped (NativeCells.indexedSchema schema) live authority next.resource ∧
      RegistersTyped (nextTypes (NativeCells.indexedSchema schema) (selector.resource.types cpu)
        (.load target.val cell.val)) live (TypedFields.nativeRegisters native) := by
  let instruction : X86Load.Instruction :=
    ⟨ImmediateJIT.registerMap target, ImmediateJIT.registerMap base, offset⟩
  let operation : Instruction := .load target.val cell.val
  let resource := ConcurrentFields.issue (NativeCells.indexedSchema schema) selector.resource cpu operation rest
  let event := some (ConcurrentFields.observation selector.resource cpu operation)
  let next : RuleTSO.State Context := {selector with
    resource := resource
    active := put selector.active thread (some {task with localState := task.localState + 1})}
  have selection := RuleTSO.selected_field_action (NativeCells.indexedSchema schema) components selector
    thread cpu task innerContext entry provider operation rest wf active selected bodyHead code
  have modelStep := load_model_step schema live s cpu target cell selector.resource rest shared (code.trans bodyHead)
  have effects := load_issue_refinement schema s cpu context target base offset cell selector.resource rest
    shared registers fetched resolved
  have nextTyped := ConcurrentFields.step_typed typed modelStep
  have nativeTyped : RegistersTyped (nextTypes (NativeCells.indexedSchema schema) (selector.resource.types cpu)
      operation) live (TypedFields.nativeRegisters
        (X86Load.execute instruction (X86Load.encode instruction).length (X86Store.view s cpu context))) := by
    rw [← effects.2]
    simpa only [ConcurrentFields.issue, put, if_pos rfl, ite_true] using nextTyped.2.1 cpu
  have action : RuleTSO.Step (RuleTSO.fieldBody (NativeCells.indexedSchema schema) components) .live selector
      (some (.action thread task.origin task.choice.scope entry provider event)) next := selection.1
  have eventSame : event = some (.load cpu cell.val (X86TSO.read s cpu cell).toNat) := by
    simp only [event, operation, ConcurrentFields.observation, shared, NativeCells.logical_read]
  rw [eventSame] at action
  have native := X86Store.load_step s cpu context instruction cell fetched resolved
  exact ⟨next, native.1, native.2.1, action, RuleTSO.reference_step wf action, effects.1, effects.2,
    RuleTSO.preservation wf action, nextTyped, nativeTyped⟩

end Replacement.EBPFOS.BufferedStores
