import Instances.EBPFOS.FieldProgram

namespace Replacement.EBPFOS.FieldJIT
open Replacement.TypedFields

/-- Source transcription of c642 is_imm8/emit_insn_suffix on the signed
16-bit bpf_insn.off field. No new compiler or production verifier is installed. -/
def short (offset : BitVec 16) : Prop := -128 ≤ offset.toInt ∧ offset.toInt ≤ 127

instance (offset : BitVec 16) : Decidable (short offset) := by unfold short; infer_instance

def displacement (offset : BitVec 16) : X86Load.Displacement :=
  if short offset then .byte (BitVec.ofInt 8 offset.toInt) else .word (offset.signExtend 32)

def operand (value base : Fin 11) (offset : BitVec 16) : X86Load.Instruction :=
  ⟨ImmediateJIT.registerMap value, ImmediateJIT.registerMap base, displacement offset⟩

def emittedBytes (write : Bool) (value base : Fin 11) (offset : BitVec 16) : List Bytes.Byte :=
  X86Load.encodeOpcode (if write then 0x89 else 0x8b) (operand value base offset)

theorem short_form (offset : BitVec 16) (fits : short offset) :
    displacement offset = .byte (BitVec.ofInt 8 offset.toInt) := by simp [displacement, fits]

theorem long_form (offset : BitVec 16) (wide : ¬short offset) :
    displacement offset = .word (offset.signExtend 32) := by simp [displacement, wide]

theorem displacement_value (offset : BitVec 16) : (displacement offset).value = offset.signExtend 64 := by
  unfold displacement
  split
  · rename_i fits
    apply BitVec.eq_of_toInt_eq
    change ((BitVec.ofInt 8 offset.toInt).signExtend 64).toInt = (offset.signExtend 64).toInt
    rw [BitVec.toInt_signExtend_of_le (by decide), BitVec.toInt_signExtend_of_le (by decide)]
    exact BitVec.toInt_ofInt_eq_self (by decide) (by have := fits.1; omega) (by have := fits.2; omega)
  · apply BitVec.eq_of_toInt_eq
    change ((offset.signExtend 32).signExtend 64).toInt = (offset.signExtend 64).toInt
    rw [BitVec.toInt_signExtend_of_le (by decide), BitVec.toInt_signExtend_of_le (by decide),
      BitVec.toInt_signExtend_of_le (by decide)]

theorem nonnegative_offset (offset : Nat) (bounded : offset < 32768) :
    (BitVec.ofNat 16 offset).toInt = Int.ofNat offset := by
  change (BitVec.ofInt 16 (offset : Int)).toInt = (offset : Int)
  exact BitVec.toInt_ofInt_eq_self (w := 16) (by decide) (by omega) (by omega)

theorem nonnegative_value (offset : Nat) (bounded : offset < 32768) :
    (displacement (BitVec.ofNat 16 offset)).value = BitVec.ofNat 64 offset := by
  rw [displacement_value]
  change BitVec.ofInt 64 (BitVec.ofNat 16 offset).toInt = BitVec.ofNat 64 offset
  rw [nonnegative_offset offset bounded]
  rfl

theorem nonnegative_short (offset : Nat) (bounded : offset < 32768) :
    short (BitVec.ofNat 16 offset) ↔ offset < 128 := by
  unfold short
  rw [nonnegative_offset offset bounded]
  change (-128 ≤ (offset : Int) ∧ (offset : Int) ≤ 127) ↔ offset < 128
  omega

theorem displacement_bytes (offset : BitVec 16) :
    (displacement offset).bytes =
      if short offset then [BitVec.ofInt 8 offset.toInt] else X86Immediate.immediate (offset.signExtend 32) := by
  unfold displacement
  split <;> rfl

theorem emitted_length (write : Bool) (value base : Fin 11) (offset : BitVec 16) :
    (emittedBytes write value base offset).length =
      3 + (if X86Immediate.low (ImmediateJIT.registerMap base) = 4 then 1 else 0) + (if short offset then 1 else 4) := by
  unfold emittedBytes X86Load.encodeOpcode operand
  simp only [List.length_append, List.length_cons, List.length_nil, displacement_bytes]
  split <;> split <;> simp [X86Immediate.immediate] <;> omega

theorem emitted_decode (write : Bool) (value base : Fin 11) (offset : BitVec 16) (bytes : Nat → Bytes.Byte)
    (fetched : ∀ index, index < (emittedBytes write value base offset).length →
      bytes index = (emittedBytes write value base offset)[index]!) :
    X86Load.decodeOpcode (if write then 0x89 else 0x8b) bytes =
      some (operand value base offset, (emittedBytes write value base offset).length) := by
  cases write <;> exact X86Load.decode_opcode_encoded _ _ bytes fetched

def load (target base : Fin 11) (offset : Nat) (cell : NativeCells.Cell) : FieldProgram.Instruction :=
  .load target base (displacement (BitVec.ofNat 16 offset)) cell

def store (source base : Fin 11) (offset : Nat) (cell : NativeCells.Cell) : FieldProgram.Instruction :=
  .store source base (displacement (BitVec.ofNat 16 offset)) cell

theorem load_bytes (target base : Fin 11) (offset : Nat) (cell : NativeCells.Cell) :
    X86Program.encode (FieldProgram.native (load target base offset cell)) = emittedBytes false target base (BitVec.ofNat 16 offset) := rfl

theorem store_bytes (source base : Fin 11) (offset : Nat) (cell : NativeCells.Cell) :
    X86Program.encode (FieldProgram.native (store source base offset cell)) = emittedBytes true source base (BitVec.ofNat 16 offset) := rfl

theorem certified_load_resolved (raw : Scalar.Instruction) (schema : Schema) (authority : Authority) (types : RegisterTypes)
    (target base : Fin 11) (offset : Nat) (cell : NativeCells.Cell) (context : X86Immediate.Machine)
    (certificate : TypedFields.LoadCertificate raw schema authority types (TypedFields.nativeView context)
      target.val base.val offset (NativeCells.address cell).toNat) :
    X86Load.address context (operand target base (BitVec.ofNat 16 offset)) = NativeCells.address cell := by
  apply BitVec.eq_of_toNat_eq
  exact TypedFields.native_load_address raw schema authority types target base _ context offset _ certificate
    (nonnegative_value offset certificate.2.2.1)

theorem certified_store_resolved (raw : Scalar.Instruction) (schema : Schema) (authority : Authority) (types : RegisterTypes)
    (source base : Fin 11) (offset : Nat) (cell : NativeCells.Cell) (physical : NativeCells.Machine)
    (cpu : Nat) (context : X86Immediate.Machine)
    (certificate : TypedFields.StoreCertificate raw schema authority types
      (TypedFields.nativeView (X86Store.view physical cpu context)) base.val source.val offset (NativeCells.address cell).toNat) :
    X86Load.address context (operand source base (BitVec.ofNat 16 offset)) = NativeCells.address cell := by
  apply BitVec.eq_of_toNat_eq
  exact BufferedStores.native_store_address raw schema authority types source base _ physical cpu context offset _ certificate
    (nonnegative_value offset certificate.2.2.1)

theorem load_global_step (raw : Scalar.Instruction) (schema : Schema) (authority : Authority) (types : RegisterTypes)
    (s : X86Program.Global FieldProgram.Instruction) (cpu : Nat) (target base : Fin 11) (offset : Nat)
    (cell : NativeCells.Cell) (rest : List FieldProgram.Instruction)
    (head : (s.contexts cpu).1 = load target base offset cell :: rest)
    (certificate : TypedFields.LoadCertificate raw schema authority types
      (TypedFields.nativeView (X86Store.view s.memory cpu (s.contexts cpu).2)) target.val base.val offset (NativeCells.address cell).toNat) :
    X86Program.GlobalStep FieldProgram.native s (some (.load cpu cell (X86TSO.read s.memory cpu cell)))
      (X86Program.consume FieldProgram.native s cpu (load target base offset cell) rest) := by
  have resolved := certified_load_resolved raw schema authority types target base offset cell
    (X86Store.view s.memory cpu (s.contexts cpu).2) certificate
  exact .instruction s cpu (load target base offset cell) rest head resolved True.intro

theorem store_global_step (raw : Scalar.Instruction) (schema : Schema) (authority : Authority) (types : RegisterTypes)
    (s : X86Program.Global FieldProgram.Instruction) (cpu : Nat) (source base : Fin 11) (offset : Nat)
    (cell : NativeCells.Cell) (rest : List FieldProgram.Instruction)
    (head : (s.contexts cpu).1 = store source base offset cell :: rest)
    (certificate : TypedFields.StoreCertificate raw schema authority types
      (TypedFields.nativeView (X86Store.view s.memory cpu (s.contexts cpu).2)) base.val source.val offset (NativeCells.address cell).toNat)
    (code : ConcurrentFields.Written (NativeCells.Away (X86Program.globalCode FieldProgram.native s))
      (some (.store cpu cell.val ((s.contexts cpu).2.registers (ImmediateJIT.registerMap source)).toNat))) :
    X86Program.GlobalStep FieldProgram.native s
      (some (.store cpu cell ((s.contexts cpu).2.registers (ImmediateJIT.registerMap source))))
      (X86Program.consume FieldProgram.native s cpu (store source base offset cell) rest) := by
  exact .instruction s cpu (store source base offset cell) rest head
    (certified_store_resolved raw schema authority types source base offset cell s.memory cpu (s.contexts cpu).2 certificate) code

theorem store_written_typed (raw : Scalar.Instruction) (schema : Schema) (live : Nat → Nat → Prop)
    (authority : Authority) (types : RegisterTypes) (s : X86Program.Global FieldProgram.Instruction)
    (cpu : Nat) (source base : Fin 11) (offset : Nat) (cell : NativeCells.Cell)
    (certificate : TypedFields.StoreCertificate raw schema authority types
      (TypedFields.nativeView (X86Store.view s.memory cpu (s.contexts cpu).2)) base.val source.val offset (NativeCells.address cell).toNat)
    (registers : RegistersTyped types live (TypedFields.nativeRegisters (s.contexts cpu).2)) :
    FieldProgram.scheduledWritten schema live
      (some (.memory (.store cpu cell ((s.contexts cpu).2.registers (ImmediateJIT.registerMap source))))) := by
  change Accepts live (NativeCells.indexedSchema schema cell.val)
    ((s.contexts cpu).2.registers (ImmediateJIT.registerMap source)).toNat
  rw [NativeCells.indexed_schema_at]
  have accepted := Replacement.TypedFields.store_value_typed schema live authority types
    (TypedFields.nativeView (X86Store.view s.memory cpu (s.contexts cpu).2)) (NativeCells.address cell).toNat source.val
    certificate.2.2.2.2.2 registers
  simpa [TypedFields.nativeView, TypedFields.nativeRegisters, X86Store.view, source.isLt] using accepted

abbrev Global := X86Program.Global FieldProgram.Instruction

/-- Proof annotations carrying the ORIGINAL raw field certificates. Native
displacement/address facts are derived by erase_step, not constructor inputs.
Authority/types are supplied source evidence, not inferred verifier acceptance.
Environment code/type guarantees remain the ORIGINAL explicit relies. -/
inductive CertifiedStep (schema : Schema) (live : Nat → Nat → Prop) :
    Global → Option X86Program.ScheduledEvent → Global → Prop where
  | load (s : Global) (cpu : Nat) (raw : Scalar.Instruction) (authority : Authority) (types : RegisterTypes)
      (target base : Fin 11) (offset : Nat)
      (cell : NativeCells.Cell) (rest : List FieldProgram.Instruction)
      (head : (s.contexts cpu).1 = FieldJIT.load target base offset cell :: rest)
      (certificate : TypedFields.LoadCertificate raw schema authority types
        (TypedFields.nativeView (X86Store.view s.memory cpu (s.contexts cpu).2)) target.val base.val offset (NativeCells.address cell).toNat) :
      CertifiedStep schema live s (some (.memory (.load cpu cell (X86TSO.read s.memory cpu cell))))
        (X86Program.consume FieldProgram.native s cpu (FieldJIT.load target base offset cell) rest)
  | store (s : Global) (cpu : Nat) (raw : Scalar.Instruction) (authority : Authority) (types : RegisterTypes)
      (source base : Fin 11) (offset : Nat)
      (cell : NativeCells.Cell) (rest : List FieldProgram.Instruction)
      (head : (s.contexts cpu).1 = FieldJIT.store source base offset cell :: rest)
      (certificate : TypedFields.StoreCertificate raw schema authority types
        (TypedFields.nativeView (X86Store.view s.memory cpu (s.contexts cpu).2)) base.val source.val offset (NativeCells.address cell).toNat)
      (registers : RegistersTyped types live (TypedFields.nativeRegisters (s.contexts cpu).2))
      (code : ConcurrentFields.Written (NativeCells.Away (X86Program.globalCode FieldProgram.native s))
        (some (.store cpu cell.val ((s.contexts cpu).2.registers (ImmediateJIT.registerMap source)).toNat))) :
      CertifiedStep schema live s
        (some (.memory (.store cpu cell ((s.contexts cpu).2.registers (ImmediateJIT.registerMap source)))))
        (X86Program.consume FieldProgram.native s cpu (FieldJIT.store source base offset cell) rest)
  | environment (s : Global) (memory : NativeCells.Machine) (event)
      (actual : X86TSO.Step s.memory event memory)
      (code : ConcurrentFields.Written (NativeCells.Away (X86Program.globalCode FieldProgram.native s)) (event.map NativeCells.logicalEvent))
      (written : ConcurrentFields.Written (fun point => Accepts live (NativeCells.indexedSchema schema point)) (event.map NativeCells.logicalEvent)) :
      CertifiedStep schema live s (event.map X86Program.ScheduledEvent.memory) {s with memory := memory}
  | migration (s : Global) (one two : Nat) :
      CertifiedStep schema live s (some (.migration one two)) (X86Program.migrate s one two)

theorem erase_step {schema live before after event}
    (actual : CertifiedStep schema live before event after) :
    X86Program.ScheduledStep FieldProgram.native before event after ∧ FieldProgram.scheduledWritten schema live event := by
  cases actual with
  | load cpu raw authority types target base offset cell rest head certificate =>
    exact ⟨.data (load_global_step raw schema authority types before cpu target base offset cell rest head certificate), True.intro⟩
  | store cpu raw authority types source base offset cell rest head certificate registers code =>
    exact ⟨.data (store_global_step raw schema authority types before cpu source base offset cell rest head certificate code),
      store_written_typed raw schema live authority types before cpu source base offset cell certificate registers⟩
  | environment memory event actual code written =>
    exact ⟨.data (.environment before memory event actual code), by cases event <;> exact written⟩
  | migration one two => exact ⟨.migration before one two, True.intro⟩

theorem erase_execution {schema live before after trace}
    (actual : Execution (CertifiedStep schema live) before trace after) :
    Execution (X86Program.ScheduledStep FieldProgram.native) before trace after ∧
      ∀ event ∈ trace, FieldProgram.scheduledWritten schema live (some event) := by
  induction actual with
  | nil => exact ⟨.nil _, by intro event member; cases member⟩
  | @cons before middle after event trace first rest ih =>
    refine ⟨.cons (erase_step first).1 ih.1, ?_⟩
    intro observed member
    rcases List.mem_append.mp member with here | later
    · cases event with
      | none => cases here
      | some event =>
        have same : observed = event := List.mem_singleton.mp here
        subst observed
        exact (erase_step first).2
    · exact ih.2 observed later

theorem erase_run {schema live} (states : Nat → Global) (labels : Nat → Option X86Program.ScheduledEvent)
    (actual : Run (CertifiedStep schema live) states labels) :
    Run (X86Program.ScheduledStep FieldProgram.native) states labels ∧
      ∀ turn, FieldProgram.scheduledWritten schema live (labels turn) :=
  ⟨fun turn => (erase_step (actual turn)).1, fun turn => (erase_step (actual turn)).2⟩

/-- Raw certificates, chosen displacement bytes and their original authority/
register evidence supply the prior global/captured execution theorem. There is
no separate resolved-address, displacement-meaning or typed-writer premise for
field instructions; environment relies remain explicit inside CertifiedStep. -/
theorem captured_execution {Context : Type} (schema : Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Authority) (components : Replacement.InterleavedCalls.Components) (address : Provider → Entry → Nat)
    {before after trace} (selector : ScheduledSelection.State Context)
    (continuations : Nat → List Replacement.InterleavedCalls.Instruction)
    (certified : Replacement.InterleavedCalls.Certified (NativeCells.indexedSchema schema) authority components)
    (wf : RuleSelection.WellFormed selector)
    (typed : ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components selector.resource)
    (ready : X86Program.GlobalReady FieldProgram.native before) (actual : Execution (CertifiedStep schema live) before trace after)
    (related : FieldProgram.SchedulerRelated continuations selector.resource before) :
    ∃ final sourceTrace,
      Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .live) selector
        (sourceTrace.map ScheduledSelection.Observation.machine) final ∧
      Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .fixed) selector
        (sourceTrace.map ScheduledSelection.Observation.machine) final ∧
      FieldProgram.TraceMatches trace sourceTrace ∧ FieldProgram.SchedulerRelated continuations final.resource after ∧
      RuleSelection.WellFormed final ∧ ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components final.resource ∧
      X86Program.GlobalReady FieldProgram.native after ∧ NativeCells.Typed schema live after.memory ∧
      final.active = selector.active ∧ final.queued = selector.queued ∧
      final.origins = selector.origins ∧ final.resident = selector.resident := by
  have erased := erase_execution actual
  exact FieldProgram.captured_scheduled_refinement schema live authority components address selector continuations
    certified wf typed ready erased.1 related erased.2

theorem captured_run {Context : Type} (schema : Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Authority) (components : Replacement.InterleavedCalls.Components) (address : Provider → Entry → Nat)
    (states : Nat → Global) (labels : Nat → Option X86Program.ScheduledEvent) (selector : ScheduledSelection.State Context)
    (continuations : Nat → List Replacement.InterleavedCalls.Instruction)
    (certified : Replacement.InterleavedCalls.Certified (NativeCells.indexedSchema schema) authority components)
    (wf : RuleSelection.WellFormed selector)
    (typed : ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components selector.resource)
    (initial : X86Program.GlobalReady FieldProgram.native (states 0)) (actual : Run (CertifiedStep schema live) states labels)
    (related : FieldProgram.SchedulerRelated continuations selector.resource (states 0)) :
    ∃ models : Nat → ScheduledSelection.State Context, models 0 = selector ∧
      Run (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .live) models
        (fun turn => (FieldProgram.scheduledLabel (models turn).resource (labels turn)).map ScheduledSelection.Observation.machine) ∧
      Run (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .fixed) models
        (fun turn => (FieldProgram.scheduledLabel (models turn).resource (labels turn)).map ScheduledSelection.Observation.machine) ∧
      (∀ turn, FieldProgram.SchedulerRelated continuations (models turn).resource (states turn)) ∧
      (∀ turn, RuleSelection.WellFormed (models turn)) ∧
      (∀ turn, ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components (models turn).resource) ∧
      (∀ turn, X86Program.GlobalReady FieldProgram.native (states turn)) ∧ (∀ turn, NativeCells.Typed schema live (states turn).memory) ∧
      (∀ turn, (models turn).active = selector.active ∧ (models turn).queued = selector.queued ∧
        (models turn).origins = selector.origins ∧ (models turn).resident = selector.resident) ∧
      Run (RuleTSO.WithIdle X86TSO.Step) (fun turn => (states turn).memory) (fun turn => X86Program.memoryLabel (labels turn)) := by
  have erased := erase_run states labels actual
  exact FieldProgram.captured_scheduled_run schema live authority components address states labels selector continuations
    certified wf typed initial erased.1 related erased.2

end Replacement.EBPFOS.FieldJIT
