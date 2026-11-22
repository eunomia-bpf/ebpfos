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

def load16 (target base : Fin 11) (offset : BitVec 16) (cell : NativeCells.Cell) : FieldProgram.Instruction :=
  .load target base (displacement offset) cell

def store16 (source base : Fin 11) (offset : BitVec 16) (cell : NativeCells.Cell) : FieldProgram.Instruction :=
  .store source base (displacement offset) cell

def load (target base : Fin 11) (offset : Nat) (cell : NativeCells.Cell) : FieldProgram.Instruction :=
  load16 target base (BitVec.ofNat 16 offset) cell

def store (source base : Fin 11) (offset : Nat) (cell : NativeCells.Cell) : FieldProgram.Instruction :=
  store16 source base (BitVec.ofNat 16 offset) cell

theorem load16_bytes (target base : Fin 11) (offset : BitVec 16) (cell : NativeCells.Cell) :
    X86Program.encode (FieldProgram.native (load16 target base offset cell)) = emittedBytes false target base offset := rfl

theorem store16_bytes (source base : Fin 11) (offset : BitVec 16) (cell : NativeCells.Cell) :
    X86Program.encode (FieldProgram.native (store16 source base offset cell)) = emittedBytes true source base offset := rfl

/-- Original nonnegative certificates specialize the signed contract; their
old source bounds and no-wrap address equality supply the modular equality. -/
theorem load_certificate16 (raw : Scalar.Instruction) (schema : Schema) (authority : Authority) (types : RegisterTypes)
    (s : Replacement.TypedFields.Machine) (target base offset : Nat) (cell : NativeCells.Cell)
    (certificate : TypedFields.LoadCertificate raw schema authority types s target base offset (NativeCells.address cell).toNat) :
    TypedFields.SignedLoadCertificate raw schema authority types s target base (BitVec.ofNat 16 offset) cell := by
  refine ⟨?_, ?_, certificate.2.2.2.2.2⟩
  · rw [nonnegative_offset offset certificate.2.2.1]
    exact certificate.1
  · rw [← displacement_value, nonnegative_value offset certificate.2.2.1, ← BitVec.ofNat_add, ← certificate.2.1, BitVec.ofNat_toNat]
    simp

theorem store_certificate16 (raw : Scalar.Instruction) (schema : Schema) (authority : Authority) (types : RegisterTypes)
    (s : Replacement.TypedFields.Machine) (source base offset : Nat) (cell : NativeCells.Cell)
    (certificate : TypedFields.StoreCertificate raw schema authority types s base source offset (NativeCells.address cell).toNat) :
    TypedFields.SignedStoreCertificate raw schema authority types s base source (BitVec.ofNat 16 offset) cell := by
  refine ⟨?_, ?_, certificate.2.2.2.2.2⟩
  · rw [nonnegative_offset offset certificate.2.2.1]
    exact certificate.1
  · rw [← displacement_value, nonnegative_value offset certificate.2.2.1, ← BitVec.ofNat_add, ← certificate.2.1, BitVec.ofNat_toNat]
    simp

theorem certified_load16_resolved (raw : Scalar.Instruction) (schema : Schema) (authority : Authority) (types : RegisterTypes)
    (target base : Fin 11) (offset : BitVec 16) (cell : NativeCells.Cell) (context : X86Immediate.Machine)
    (certificate : TypedFields.SignedLoadCertificate raw schema authority types (TypedFields.nativeView context)
      target.val base.val offset cell) :
    X86Load.address context (operand target base offset) = NativeCells.address cell := by
  simpa only [TypedFields.nativeView, TypedFields.nativeRegisters, dif_pos base.isLt, BitVec.ofNat_toNat,
    operand, X86Load.address, displacement_value] using certificate.2.1

theorem certified_store16_resolved (raw : Scalar.Instruction) (schema : Schema) (authority : Authority) (types : RegisterTypes)
    (source base : Fin 11) (offset : BitVec 16) (cell : NativeCells.Cell) (context : X86Immediate.Machine)
    (certificate : TypedFields.SignedStoreCertificate raw schema authority types (TypedFields.nativeView context)
      base.val source.val offset cell) :
    X86Load.address context (operand source base offset) = NativeCells.address cell := by
  simpa only [TypedFields.nativeView, TypedFields.nativeRegisters, dif_pos base.isLt, BitVec.ofNat_toNat,
    operand, X86Load.address, displacement_value] using certificate.2.1

theorem load16_global_step (raw : Scalar.Instruction) (schema : Schema) (authority : Authority) (types : RegisterTypes)
    (s : X86Program.Global FieldProgram.Instruction) (cpu : Nat) (target base : Fin 11) (offset : BitVec 16)
    (cell : NativeCells.Cell) (rest : List FieldProgram.Instruction)
    (head : (s.contexts cpu).1 = load16 target base offset cell :: rest)
    (certificate : TypedFields.SignedLoadCertificate raw schema authority types
      (TypedFields.nativeView (X86Store.view s.memory cpu (s.contexts cpu).2)) target.val base.val offset cell) :
    X86Program.GlobalStep FieldProgram.native s (some (.load cpu cell (X86TSO.read s.memory cpu cell)))
      (X86Program.consume FieldProgram.native s cpu (load16 target base offset cell) rest) :=
  .instruction s cpu (load16 target base offset cell) rest head
    (certified_load16_resolved raw schema authority types target base offset cell (X86Store.view s.memory cpu (s.contexts cpu).2) certificate) True.intro

theorem store16_global_step (raw : Scalar.Instruction) (schema : Schema) (authority : Authority) (types : RegisterTypes)
    (s : X86Program.Global FieldProgram.Instruction) (cpu : Nat) (source base : Fin 11) (offset : BitVec 16)
    (cell : NativeCells.Cell) (rest : List FieldProgram.Instruction)
    (head : (s.contexts cpu).1 = store16 source base offset cell :: rest)
    (certificate : TypedFields.SignedStoreCertificate raw schema authority types
      (TypedFields.nativeView (X86Store.view s.memory cpu (s.contexts cpu).2)) base.val source.val offset cell)
    (code : ConcurrentFields.Written (NativeCells.Away (X86Program.globalCode FieldProgram.native s))
      (some (.store cpu cell.val ((s.contexts cpu).2.registers (ImmediateJIT.registerMap source)).toNat))) :
    X86Program.GlobalStep FieldProgram.native s
      (some (.store cpu cell ((s.contexts cpu).2.registers (ImmediateJIT.registerMap source))))
      (X86Program.consume FieldProgram.native s cpu (store16 source base offset cell) rest) :=
  .instruction s cpu (store16 source base offset cell) rest head
    (certified_store16_resolved raw schema authority types source base offset cell (X86Store.view s.memory cpu (s.contexts cpu).2) certificate) code

theorem store16_written_typed (raw : Scalar.Instruction) (schema : Schema) (live : Nat → Nat → Prop)
    (authority : Authority) (types : RegisterTypes) (s : X86Program.Global FieldProgram.Instruction)
    (cpu : Nat) (source base : Fin 11) (offset : BitVec 16) (cell : NativeCells.Cell)
    (certificate : TypedFields.SignedStoreCertificate raw schema authority types
      (TypedFields.nativeView (X86Store.view s.memory cpu (s.contexts cpu).2)) base.val source.val offset cell)
    (registers : RegistersTyped types live (TypedFields.nativeRegisters (s.contexts cpu).2)) :
    FieldProgram.scheduledWritten schema live
      (some (.memory (.store cpu cell ((s.contexts cpu).2.registers (ImmediateJIT.registerMap source))))) := by
  change Accepts live (NativeCells.indexedSchema schema cell.val) ((s.contexts cpu).2.registers (ImmediateJIT.registerMap source)).toNat
  rw [NativeCells.indexed_schema_at]
  have accepted := Replacement.TypedFields.store_value_typed schema live authority types
    (TypedFields.nativeView (X86Store.view s.memory cpu (s.contexts cpu).2)) (NativeCells.address cell).toNat source.val
    certificate.2.2 registers
  simpa [TypedFields.nativeView, TypedFields.nativeRegisters, X86Store.view, source.isLt] using accepted

theorem load_bytes (target base : Fin 11) (offset : Nat) (cell : NativeCells.Cell) :
    X86Program.encode (FieldProgram.native (load target base offset cell)) = emittedBytes false target base (BitVec.ofNat 16 offset) := rfl

theorem store_bytes (source base : Fin 11) (offset : Nat) (cell : NativeCells.Cell) :
    X86Program.encode (FieldProgram.native (store source base offset cell)) = emittedBytes true source base (BitVec.ofNat 16 offset) := rfl

theorem certified_load_resolved (raw : Scalar.Instruction) (schema : Schema) (authority : Authority) (types : RegisterTypes)
    (target base : Fin 11) (offset : Nat) (cell : NativeCells.Cell) (context : X86Immediate.Machine)
    (certificate : TypedFields.LoadCertificate raw schema authority types (TypedFields.nativeView context)
      target.val base.val offset (NativeCells.address cell).toNat) :
    X86Load.address context (operand target base (BitVec.ofNat 16 offset)) = NativeCells.address cell :=
  certified_load16_resolved raw schema authority types target base (BitVec.ofNat 16 offset) cell context
    (load_certificate16 raw schema authority types _ target.val base.val offset cell certificate)

theorem certified_store_resolved (raw : Scalar.Instruction) (schema : Schema) (authority : Authority) (types : RegisterTypes)
    (source base : Fin 11) (offset : Nat) (cell : NativeCells.Cell) (physical : NativeCells.Machine)
    (cpu : Nat) (context : X86Immediate.Machine)
    (certificate : TypedFields.StoreCertificate raw schema authority types
      (TypedFields.nativeView (X86Store.view physical cpu context)) base.val source.val offset (NativeCells.address cell).toNat) :
    X86Load.address context (operand source base (BitVec.ofNat 16 offset)) = NativeCells.address cell :=
  certified_store16_resolved raw schema authority types source base (BitVec.ofNat 16 offset) cell (X86Store.view physical cpu context)
    (store_certificate16 raw schema authority types _ source.val base.val offset cell certificate)

theorem load_global_step (raw : Scalar.Instruction) (schema : Schema) (authority : Authority) (types : RegisterTypes)
    (s : X86Program.Global FieldProgram.Instruction) (cpu : Nat) (target base : Fin 11) (offset : Nat)
    (cell : NativeCells.Cell) (rest : List FieldProgram.Instruction)
    (head : (s.contexts cpu).1 = load target base offset cell :: rest)
    (certificate : TypedFields.LoadCertificate raw schema authority types
      (TypedFields.nativeView (X86Store.view s.memory cpu (s.contexts cpu).2)) target.val base.val offset (NativeCells.address cell).toNat) :
    X86Program.GlobalStep FieldProgram.native s (some (.load cpu cell (X86TSO.read s.memory cpu cell)))
      (X86Program.consume FieldProgram.native s cpu (load target base offset cell) rest) :=
  load16_global_step raw schema authority types s cpu target base (BitVec.ofNat 16 offset) cell rest head
    (load_certificate16 raw schema authority types _ target.val base.val offset cell certificate)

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
      (X86Program.consume FieldProgram.native s cpu (store source base offset cell) rest) :=
  store16_global_step raw schema authority types s cpu source base (BitVec.ofNat 16 offset) cell rest head
    (store_certificate16 raw schema authority types _ source.val base.val offset cell certificate) code

theorem store_written_typed (raw : Scalar.Instruction) (schema : Schema) (live : Nat → Nat → Prop)
    (authority : Authority) (types : RegisterTypes) (s : X86Program.Global FieldProgram.Instruction)
    (cpu : Nat) (source base : Fin 11) (offset : Nat) (cell : NativeCells.Cell)
    (certificate : TypedFields.StoreCertificate raw schema authority types
      (TypedFields.nativeView (X86Store.view s.memory cpu (s.contexts cpu).2)) base.val source.val offset (NativeCells.address cell).toNat)
    (registers : RegistersTyped types live (TypedFields.nativeRegisters (s.contexts cpu).2)) :
    FieldProgram.scheduledWritten schema live
      (some (.memory (.store cpu cell ((s.contexts cpu).2.registers (ImmediateJIT.registerMap source))))) :=
  store16_written_typed raw schema live authority types s cpu source base (BitVec.ofNat 16 offset) cell
    (store_certificate16 raw schema authority types _ source.val base.val offset cell certificate) registers

abbrev Global := X86Program.Global FieldProgram.Instruction

/-- Proof annotations carrying the ORIGINAL raw field certificates. Native
displacement/address facts are derived by erase_step, not constructor inputs.
Authority/types are supplied source evidence, not inferred verifier acceptance.
Environment code/type guarantees remain the ORIGINAL explicit relies. -/
inductive CertifiedStep (schema : Schema) (live : Nat → Nat → Prop) :
    Global → Option X86Program.ScheduledEvent → Global → Prop where
  | load16 (s : Global) (cpu : Nat) (raw : Scalar.Instruction) (authority : Authority) (types : RegisterTypes)
      (target base : Fin 11) (offset : BitVec 16)
      (cell : NativeCells.Cell) (rest : List FieldProgram.Instruction)
      (head : (s.contexts cpu).1 = FieldJIT.load16 target base offset cell :: rest)
      (certificate : TypedFields.SignedLoadCertificate raw schema authority types
        (TypedFields.nativeView (X86Store.view s.memory cpu (s.contexts cpu).2)) target.val base.val offset cell) :
      CertifiedStep schema live s (some (.memory (.load cpu cell (X86TSO.read s.memory cpu cell))))
        (X86Program.consume FieldProgram.native s cpu (FieldJIT.load16 target base offset cell) rest)
  | store16 (s : Global) (cpu : Nat) (raw : Scalar.Instruction) (authority : Authority) (types : RegisterTypes)
      (source base : Fin 11) (offset : BitVec 16)
      (cell : NativeCells.Cell) (rest : List FieldProgram.Instruction)
      (head : (s.contexts cpu).1 = FieldJIT.store16 source base offset cell :: rest)
      (certificate : TypedFields.SignedStoreCertificate raw schema authority types
        (TypedFields.nativeView (X86Store.view s.memory cpu (s.contexts cpu).2)) base.val source.val offset cell)
      (registers : RegistersTyped types live (TypedFields.nativeRegisters (s.contexts cpu).2))
      (code : ConcurrentFields.Written (NativeCells.Away (X86Program.globalCode FieldProgram.native s))
        (some (.store cpu cell.val ((s.contexts cpu).2.registers (ImmediateJIT.registerMap source)).toNat))) :
      CertifiedStep schema live s
        (some (.memory (.store cpu cell ((s.contexts cpu).2.registers (ImmediateJIT.registerMap source)))))
        (X86Program.consume FieldProgram.native s cpu (FieldJIT.store16 source base offset cell) rest)
  | environment (s : Global) (memory : NativeCells.Machine) (event)
      (actual : X86TSO.Step s.memory event memory)
      (code : ConcurrentFields.Written (NativeCells.Away (X86Program.globalCode FieldProgram.native s)) (event.map NativeCells.logicalEvent))
      (written : ConcurrentFields.Written (fun point => Accepts live (NativeCells.indexedSchema schema point)) (event.map NativeCells.logicalEvent)) :
      CertifiedStep schema live s (event.map X86Program.ScheduledEvent.memory) {s with memory := memory}
  | migration (s : Global) (one two : Nat) :
      CertifiedStep schema live s (some (.migration one two)) (X86Program.migrate s one two)

/-- Original nonnegative creation API, specializing the same signed step. -/
theorem CertifiedStep.load {schema live} (s : Global) (cpu : Nat) (raw : Scalar.Instruction)
    (authority : Authority) (types : RegisterTypes) (target base : Fin 11) (offset : Nat)
    (cell : NativeCells.Cell) (rest : List FieldProgram.Instruction)
    (head : (s.contexts cpu).1 = FieldJIT.load target base offset cell :: rest)
    (certificate : TypedFields.LoadCertificate raw schema authority types
      (TypedFields.nativeView (X86Store.view s.memory cpu (s.contexts cpu).2)) target.val base.val offset (NativeCells.address cell).toNat) :
    CertifiedStep schema live s (some (.memory (.load cpu cell (X86TSO.read s.memory cpu cell))))
      (X86Program.consume FieldProgram.native s cpu (FieldJIT.load target base offset cell) rest) :=
  .load16 s cpu raw authority types target base (BitVec.ofNat 16 offset) cell rest head
    (load_certificate16 raw schema authority types _ target.val base.val offset cell certificate)

theorem CertifiedStep.store {schema live} (s : Global) (cpu : Nat) (raw : Scalar.Instruction)
    (authority : Authority) (types : RegisterTypes) (source base : Fin 11) (offset : Nat)
    (cell : NativeCells.Cell) (rest : List FieldProgram.Instruction)
    (head : (s.contexts cpu).1 = FieldJIT.store source base offset cell :: rest)
    (certificate : TypedFields.StoreCertificate raw schema authority types
      (TypedFields.nativeView (X86Store.view s.memory cpu (s.contexts cpu).2)) base.val source.val offset (NativeCells.address cell).toNat)
    (registers : RegistersTyped types live (TypedFields.nativeRegisters (s.contexts cpu).2))
    (code : ConcurrentFields.Written (NativeCells.Away (X86Program.globalCode FieldProgram.native s))
      (some (.store cpu cell.val ((s.contexts cpu).2.registers (ImmediateJIT.registerMap source)).toNat))) :
    CertifiedStep schema live s (some (.memory (.store cpu cell ((s.contexts cpu).2.registers (ImmediateJIT.registerMap source)))))
      (X86Program.consume FieldProgram.native s cpu (FieldJIT.store source base offset cell) rest) :=
  .store16 s cpu raw authority types source base (BitVec.ofNat 16 offset) cell rest head
    (store_certificate16 raw schema authority types _ source.val base.val offset cell certificate) registers code

theorem erase_step {schema live before after event}
    (actual : CertifiedStep schema live before event after) :
    X86Program.ScheduledStep FieldProgram.native before event after ∧ FieldProgram.scheduledWritten schema live event := by
  cases actual with
  | load16 cpu raw authority types target base offset cell rest head certificate =>
    exact ⟨.data (load16_global_step raw schema authority types before cpu target base offset cell rest head certificate), True.intro⟩
  | store16 cpu raw authority types source base offset cell rest head certificate registers code =>
    exact ⟨.data (store16_global_step raw schema authority types before cpu source base offset cell rest head certificate code),
      store16_written_typed raw schema live authority types before cpu source base offset cell certificate registers⟩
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

/-- Source byte cursors are proof instrumentation. The second projection is
the SAME physical global machine. A cursor follows its saved context, whereas
the original CPU FIFOs remain at their physical CPU. -/
abbrev Located := (Nat → Nat) × Global

def advance (s : Located) (cpu : Nat) (instruction : FieldProgram.Instruction)
    (rest : List FieldProgram.Instruction) : Located :=
  (put s.1 cpu (s.1 cpu + 8), X86Program.consume FieldProgram.native s.2 cpu instruction rest)

def relocate (s : Located) (one two : Nat) : Located :=
  (fun cpu => s.1 (ThreadScheduling.swap one two cpu), X86Program.migrate s.2 one two)

theorem advance_position (s : Located) (cpu : Nat) (instruction : FieldProgram.Instruction)
    (rest : List FieldProgram.Instruction) : (advance s cpu instruction rest).1 cpu = s.1 cpu + 8 := by
  simp [advance, put]

theorem advance_other (s : Located) (cpu other : Nat) (instruction : FieldProgram.Instruction)
    (rest : List FieldProgram.Instruction) (different : other ≠ cpu) :
    (advance s cpu instruction rest).1 other = s.1 other := by simp [advance, put, different]

/-- Initial finite artifact coverage, carried only by proof cursors. No
range test is inserted into the original field/environment/migration steps. -/
def ImageWindow (base count : Nat) (s : Located) : Prop :=
  ∀ cpu, ∃ index, s.1 cpu = base + 8 * index ∧ index + (s.2.contexts cpu).1.length ≤ count

theorem advance_image_window (s : Located) (cpu : Nat) (instruction : FieldProgram.Instruction)
    (rest : List FieldProgram.Instruction) (base count : Nat)
    (head : (s.2.contexts cpu).1 = instruction :: rest) (initial : ImageWindow base count s) :
    ImageWindow base count (advance s cpu instruction rest) := by
  intro other
  by_cases same : other = cpu
  · subst other
    obtain ⟨index, cursor, room⟩ := initial cpu
    refine ⟨index + 1, ?_, ?_⟩
    · simp [advance, put, cursor, Nat.mul_add, Nat.add_assoc]
    · change index + 1 + (put s.2.contexts cpu _ cpu).1.length ≤ count
      simp only [put, if_pos rfl, ite_true]
      simp only [head, List.length_cons] at room
      omega
  · simpa [advance, X86Program.consume, put, same] using initial other

theorem relocate_twice (s : Located) (one two : Nat) : relocate (relocate s one two) one two = s := by
  apply Prod.ext
  · funext cpu
    simp [relocate, ThreadScheduling.swap_twice]
  · exact X86Program.migrate_twice s.2 one two

theorem load16_fetched (memory : Bytes.Memory) (pc : Nat) (schema : Schema) (authority : Authority)
    (types : RegisterTypes) (s : Replacement.TypedFields.Machine) (target base : Nat) (offset : BitVec 16) (cell : NativeCells.Cell)
    (certificate : TypedFields.SignedLoadCertificate (Scalar.instructionAt memory pc) schema authority types s
      target base offset cell) : Scalar.Fetched memory pc ⟨0x79, target, base, offset.toInt, 0⟩ := by
  rw [← certificate.1]
  exact Scalar.instruction_at_fetched memory pc

theorem store16_fetched (memory : Bytes.Memory) (pc : Nat) (schema : Schema) (authority : Authority)
    (types : RegisterTypes) (s : Replacement.TypedFields.Machine) (base source : Nat) (offset : BitVec 16) (cell : NativeCells.Cell)
    (certificate : TypedFields.SignedStoreCertificate (Scalar.instructionAt memory pc) schema authority types s
      base source offset cell) : Scalar.Fetched memory pc ⟨0x7b, base, source, offset.toInt, 0⟩ := by
  rw [← certificate.1]
  exact Scalar.instruction_at_fetched memory pc

theorem load_fetched (memory : Bytes.Memory) (pc : Nat) (schema : Schema) (authority : Authority)
    (types : RegisterTypes) (s : Replacement.TypedFields.Machine) (target base offset address : Nat)
    (certificate : TypedFields.LoadCertificate (Scalar.instructionAt memory pc) schema authority types s
      target base offset address) : Scalar.Fetched memory pc ⟨0x79, target, base, Int.ofNat offset, 0⟩ := by
  rw [← certificate.1]
  exact Scalar.instruction_at_fetched memory pc

theorem store_fetched (memory : Bytes.Memory) (pc : Nat) (schema : Schema) (authority : Authority)
    (types : RegisterTypes) (s : Replacement.TypedFields.Machine) (base source offset address : Nat)
    (certificate : TypedFields.StoreCertificate (Scalar.instructionAt memory pc) schema authority types s
      base source offset address) : Scalar.Fetched memory pc ⟨0x7b, base, source, Int.ofNat offset, 0⟩ := by
  rw [← certificate.1]
  exact Scalar.instruction_at_fetched memory pc

/-- Every field certificate is attached to the instruction read at the actual
cursor in ONE immutable bpfel byte image. Source heads, initial image binding,
authority/types and environment relies remain explicit. This relation adds
proof cursors only; all effects use the original consume/environment/migrate. -/
inductive ByteStep (memory : Bytes.Memory) (schema : Schema) (live : Nat → Nat → Prop) :
    Located → Option X86Program.ScheduledEvent → Located → Prop where
  | load16 (s : Located) (cpu : Nat) (authority : Authority) (types : RegisterTypes)
      (target base : Fin 11) (offset : BitVec 16) (cell : NativeCells.Cell) (rest : List FieldProgram.Instruction)
      (head : (s.2.contexts cpu).1 = FieldJIT.load16 target base offset cell :: rest)
      (certificate : TypedFields.SignedLoadCertificate (Scalar.instructionAt memory (s.1 cpu)) schema authority types
        (TypedFields.nativeView (X86Store.view s.2.memory cpu (s.2.contexts cpu).2))
        target.val base.val offset cell) :
      ByteStep memory schema live s (some (.memory (.load cpu cell (X86TSO.read s.2.memory cpu cell))))
        (advance s cpu (FieldJIT.load16 target base offset cell) rest)
  | store16 (s : Located) (cpu : Nat) (authority : Authority) (types : RegisterTypes)
      (source base : Fin 11) (offset : BitVec 16) (cell : NativeCells.Cell) (rest : List FieldProgram.Instruction)
      (head : (s.2.contexts cpu).1 = FieldJIT.store16 source base offset cell :: rest)
      (certificate : TypedFields.SignedStoreCertificate (Scalar.instructionAt memory (s.1 cpu)) schema authority types
        (TypedFields.nativeView (X86Store.view s.2.memory cpu (s.2.contexts cpu).2))
        base.val source.val offset cell)
      (registers : RegistersTyped types live (TypedFields.nativeRegisters (s.2.contexts cpu).2))
      (code : ConcurrentFields.Written (NativeCells.Away (X86Program.globalCode FieldProgram.native s.2))
        (some (.store cpu cell.val ((s.2.contexts cpu).2.registers (ImmediateJIT.registerMap source)).toNat))) :
      ByteStep memory schema live s
        (some (.memory (.store cpu cell ((s.2.contexts cpu).2.registers (ImmediateJIT.registerMap source)))))
        (advance s cpu (FieldJIT.store16 source base offset cell) rest)
  | environment (s : Located) (physical : NativeCells.Machine) (event)
      (actual : X86TSO.Step s.2.memory event physical)
      (code : ConcurrentFields.Written (NativeCells.Away (X86Program.globalCode FieldProgram.native s.2)) (event.map NativeCells.logicalEvent))
      (written : ConcurrentFields.Written (fun point => Accepts live (NativeCells.indexedSchema schema point)) (event.map NativeCells.logicalEvent)) :
      ByteStep memory schema live s (event.map X86Program.ScheduledEvent.memory) (s.1, {s.2 with memory := physical})
  | migration (s : Located) (one two : Nat) :
      ByteStep memory schema live s (some (.migration one two)) (relocate s one two)

theorem ByteStep.load {memory schema live} (s : Located) (cpu : Nat) (authority : Authority) (types : RegisterTypes)
    (target base : Fin 11) (offset : Nat) (cell : NativeCells.Cell) (rest : List FieldProgram.Instruction)
    (head : (s.2.contexts cpu).1 = FieldJIT.load target base offset cell :: rest)
    (certificate : TypedFields.LoadCertificate (Scalar.instructionAt memory (s.1 cpu)) schema authority types
      (TypedFields.nativeView (X86Store.view s.2.memory cpu (s.2.contexts cpu).2)) target.val base.val offset (NativeCells.address cell).toNat) :
    ByteStep memory schema live s (some (.memory (.load cpu cell (X86TSO.read s.2.memory cpu cell))))
      (advance s cpu (FieldJIT.load target base offset cell) rest) :=
  .load16 s cpu authority types target base (BitVec.ofNat 16 offset) cell rest head
    (load_certificate16 _ schema authority types _ target.val base.val offset cell certificate)

theorem ByteStep.store {memory schema live} (s : Located) (cpu : Nat) (authority : Authority) (types : RegisterTypes)
    (source base : Fin 11) (offset : Nat) (cell : NativeCells.Cell) (rest : List FieldProgram.Instruction)
    (head : (s.2.contexts cpu).1 = FieldJIT.store source base offset cell :: rest)
    (certificate : TypedFields.StoreCertificate (Scalar.instructionAt memory (s.1 cpu)) schema authority types
      (TypedFields.nativeView (X86Store.view s.2.memory cpu (s.2.contexts cpu).2)) base.val source.val offset (NativeCells.address cell).toNat)
    (registers : RegistersTyped types live (TypedFields.nativeRegisters (s.2.contexts cpu).2))
    (code : ConcurrentFields.Written (NativeCells.Away (X86Program.globalCode FieldProgram.native s.2))
      (some (.store cpu cell.val ((s.2.contexts cpu).2.registers (ImmediateJIT.registerMap source)).toNat))) :
    ByteStep memory schema live s (some (.memory (.store cpu cell ((s.2.contexts cpu).2.registers (ImmediateJIT.registerMap source)))))
      (advance s cpu (FieldJIT.store source base offset cell) rest) :=
  .store16 s cpu authority types source base (BitVec.ofNat 16 offset) cell rest head
    (store_certificate16 _ schema authority types _ source.val base.val offset cell certificate) registers code

theorem byte_step {memory schema live before after event}
    (actual : ByteStep memory schema live before event after) : CertifiedStep schema live before.2 event after.2 := by
  cases actual with
  | load16 cpu authority types target base offset cell rest head certificate =>
    exact .load16 before.2 cpu _ authority types target base offset cell rest head certificate
  | store16 cpu authority types source base offset cell rest head certificate registers code =>
    exact .store16 before.2 cpu _ authority types source base offset cell rest head certificate registers code
  | environment physical event actual code written => exact .environment before.2 physical event actual code written
  | migration one two => exact .migration before.2 one two

theorem byte_execution {memory schema live before after trace}
    (actual : Execution (ByteStep memory schema live) before trace after) :
    Execution (CertifiedStep schema live) before.2 trace after.2 := by
  induction actual with
  | nil => exact .nil _
  | cons first rest ih => exact .cons (byte_step first) ih

theorem byte_run {memory schema live} (states : Nat → Located) (labels : Nat → Option X86Program.ScheduledEvent)
    (actual : Run (ByteStep memory schema live) states labels) :
    Run (CertifiedStep schema live) (fun turn => (states turn).2) labels := fun turn => byte_step (actual turn)

theorem image_window_step {memory schema live before after event} (base count : Nat)
    (actual : ByteStep memory schema live before event after) (initial : ImageWindow base count before) :
    ImageWindow base count after := by
  cases actual with
  | load16 cpu authority types target register offset cell rest head certificate =>
    exact advance_image_window before cpu _ rest base count head initial
  | store16 cpu authority types source register offset cell rest head certificate registers code =>
    exact advance_image_window before cpu _ rest base count head initial
  | environment => exact initial
  | migration one two => exact fun cpu => initial (ThreadScheduling.swap one two cpu)

theorem image_window_execution {memory schema live before after trace} (base count : Nat)
    (actual : Execution (ByteStep memory schema live) before trace after) (initial : ImageWindow base count before) :
    ImageWindow base count after := by
  induction actual with
  | nil => exact initial
  | cons first rest ih => exact ih (image_window_step base count first initial)

/-- Any remaining field head lies inside the SAME finite program image and
decodes to its actual indexed source record. ELF/image association remains
an input, as do the existing per-field typed/address certificates. -/
theorem image_window_instruction (memory : Bytes.Memory) (base : Nat) (program : Scalar.Program)
    (image : Scalar.Image memory base program) (valid : ∀ raw ∈ program, Scalar.Encodable raw)
    (s : Located) (window : ImageWindow base program.length s) (cpu : Nat) (remaining : (s.2.contexts cpu).1 ≠ []) :
    ∃ index raw, index < program.length ∧ s.1 cpu = base + 8 * index ∧ program[index]? = some raw ∧
      Scalar.Fetched memory (s.1 cpu) raw ∧ Scalar.instructionAt memory (s.1 cpu) = raw := by
  obtain ⟨index, cursor, room⟩ := window cpu
  have positive := List.length_pos_iff.mpr remaining
  have small : index < program.length := by omega
  have found : program[index]? = some program[index] := by simp [small]
  have member : program[index] ∈ program := List.getElem_mem small
  refine ⟨index, program[index], small, cursor, found, ?_, ?_⟩
  · rw [cursor]
    exact Scalar.image_fetched_index memory base program index _ image found
  · rw [cursor]
    exact Scalar.image_decoded_index memory base program index _ image found (valid _ member)

/-- Compatibility name for the original global context route. -/
abbrev positionCPU := X86Program.contextCPU

theorem byte_extent {memory schema live before after event}
    (actual : ByteStep memory schema live before event after) (other : Nat) :
    after.1 other + 8 * (after.2.contexts other).1.length =
      before.1 (positionCPU event other) + 8 * (before.2.contexts (positionCPU event other)).1.length := by
  cases actual with
  | load16 cpu authority types target base offset cell rest head certificate =>
    by_cases same : other = cpu
    · subst other
      simp [advance, X86Program.consume, put, head, positionCPU, X86Program.contextCPU, Nat.mul_add,
        Nat.add_assoc, Nat.add_comm, Nat.add_left_comm]
    · simp [advance, X86Program.consume, put, same, positionCPU, X86Program.contextCPU]
  | store16 cpu authority types source base offset cell rest head certificate registers code =>
    by_cases same : other = cpu
    · subst other
      simp [advance, X86Program.consume, put, head, positionCPU, X86Program.contextCPU, Nat.mul_add,
        Nat.add_assoc, Nat.add_comm, Nat.add_left_comm]
    · simp [advance, X86Program.consume, put, same, positionCPU, X86Program.contextCPU]
  | environment physical event actual code written => cases event <;> rfl
  | migration one two => rfl

/-- The same original context's byte cursor advances by exactly eight bytes
per retired field instruction over an entire finite migrating history. -/
theorem byte_context_extent {memory schema live before after trace}
    (actual : Execution (ByteStep memory schema live) before trace after) (cpu : Nat) :
    after.1 (X86Program.destination trace cpu) + 8 * (after.2.contexts (X86Program.destination trace cpu)).1.length =
      before.1 cpu + 8 * (before.2.contexts cpu).1.length := by
  induction actual generalizing cpu with
  | nil => rfl
  | @cons before middle after event trace first rest ih =>
    have kept := byte_extent first (X86Program.contextCPU event cpu)
    have back : positionCPU event (X86Program.contextCPU event cpu) = cpu := X86Program.contextCPU_twice event cpu
    rw [back] at kept
    rw [X86Program.destination_label]
    exact (ih (X86Program.contextCPU event cpu)).trans kept

theorem scheduler_position {schema live components before after event}
    (actual : RuleTSO.WithIdle (ThreadScheduling.Step schema live components) before (FieldProgram.scheduledLabel before event) after)
    (cpu thread : Nat) :
    after.running cpu = before.running (positionCPU event cpu) ∧
      (after.threads thread).control.pc + (after.threads thread).control.code.length =
        (before.threads thread).control.pc + (before.threads thread).control.code.length := by
  rcases actual with ⟨silent, same⟩ | actual
  · subst after
    cases event with
    | none => exact ⟨rfl, rfl⟩
    | some event => simp [FieldProgram.scheduledLabel] at silent
  cases event with
  | none => cases actual; exact ⟨rfl, rfl⟩
  | some event =>
    cases event with
    | memory event =>
      have extent := ThreadScheduling.data_position actual thread
      have running : after.running = before.running := by
        generalize observed : FieldProgram.scheduledLabel before (some (.memory event)) = label at actual
        cases actual with
        | program => rfl
        | switch => cases observed
        | migrate => cases observed
        | flush => cases observed
      exact ⟨congrFun running cpu, extent⟩
    | migration one two => cases actual; exact ⟨rfl, rfl⟩

theorem scheduler_code_length (continuations : Nat → List Replacement.InterleavedCalls.Instruction)
    (model : ThreadScheduling.State) (physical : Global)
    (related : FieldProgram.SchedulerRelated continuations model physical) (cpu : Nat) :
    (model.threads (model.running cpu)).control.code.length =
      (physical.contexts cpu).1.length + (continuations (model.running cpu)).length := by
  have same := congrArg List.length (related.2 cpu).2
  simpa [ThreadScheduling.view, FieldProgram.code] using same

def Positioned (origins : Nat → Nat) (model : ThreadScheduling.State) (s : Located) : Prop :=
  ∀ cpu, s.1 cpu = origins (model.running cpu) + 8 * (model.threads (model.running cpu)).control.pc

/-- Finite raw-image and source histories share the actual thread PC at every
endpoint. Both histories and their exact matching trace are supplied; the
post-cursor/PC correspondence is derived, not a new endpoint assumption. -/
theorem byte_execution_positions {memory schema live components before after trace sourceTrace}
    (actual : Execution (ByteStep memory schema live) before trace after)
    (model next : ThreadScheduling.State) (continuations : Nat → List Replacement.InterleavedCalls.Instruction)
    (source : Execution (ThreadScheduling.Step (NativeCells.indexedSchema schema) live components) model sourceTrace next)
    (same : FieldProgram.TraceMatches trace sourceTrace)
    (related : FieldProgram.SchedulerRelated continuations model before.2)
    (nextRelated : FieldProgram.SchedulerRelated continuations next after.2)
    (origins : Nat → Nat) (initial : Positioned origins model before) : Positioned origins next after := by
  intro reader
  let cpu := X86Program.destination trace.reverse reader
  have arrived : X86Program.destination trace cpu = reader := by
    simpa only [List.reverse_reverse] using X86Program.destination_reverse trace.reverse reader
  have extent := byte_context_extent actual cpu
  have owner := FieldProgram.matched_context_execution source same cpu
  rw [arrived] at extent owner
  have position := FieldProgram.matched_position_execution source same (model.running cpu)
  have oldLength := scheduler_code_length continuations model before.2 related cpu
  have newLength := scheduler_code_length continuations next after.2 nextRelated reader
  have start := initial cpu
  rw [owner] at newLength ⊢
  omega

/-- The byte cursor is related to the SAME source thread's actual PC, not to
an independent guessed counter. Initial thread origins remain supplied. -/
theorem byte_position {memory schema live components before after event}
    (actual : ByteStep memory schema live before event after)
    (model next : ThreadScheduling.State) (continuations : Nat → List Replacement.InterleavedCalls.Instruction)
    (source : RuleTSO.WithIdle (ThreadScheduling.Step (NativeCells.indexedSchema schema) live components) model (FieldProgram.scheduledLabel model event) next)
    (related : FieldProgram.SchedulerRelated continuations model before.2)
    (nextRelated : FieldProgram.SchedulerRelated continuations next after.2)
    (origins : Nat → Nat) (initial : Positioned origins model before) : Positioned origins next after := by
  intro cpu
  have extent := byte_extent actual cpu
  have owner := (scheduler_position source cpu (model.running (positionCPU event cpu))).1
  have sourceExtent := (scheduler_position source cpu (model.running (positionCPU event cpu))).2
  have oldLength := scheduler_code_length continuations model before.2 related (positionCPU event cpu)
  have newLength := scheduler_code_length continuations next after.2 nextRelated cpu
  have start := initial (positionCPU event cpu)
  rw [owner] at newLength ⊢
  omega

theorem byte_run_positions {memory schema live components} (states : Nat → Located)
    (models : Nat → ThreadScheduling.State) (labels : Nat → Option X86Program.ScheduledEvent)
    (actual : Run (ByteStep memory schema live) states labels)
    (source : Run (RuleTSO.WithIdle (ThreadScheduling.Step (NativeCells.indexedSchema schema) live components)) models
      (fun turn => FieldProgram.scheduledLabel (models turn) (labels turn)))
    (continuations : Nat → List Replacement.InterleavedCalls.Instruction)
    (related : ∀ turn, FieldProgram.SchedulerRelated continuations (models turn) (states turn).2)
    (origins : Nat → Nat) (initial : Positioned origins (models 0) (states 0)) :
    ∀ turn, Positioned origins (models turn) (states turn) := by
  intro turn
  induction turn with
  | zero => exact initial
  | succ turn ih =>
    exact byte_position (actual turn) (models turn) (models (turn + 1)) continuations
      (source turn) (related turn) (related (turn + 1)) origins ih

theorem byte_captured_execution {Context : Type} (memory : Bytes.Memory) (schema : Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Authority) (components : Replacement.InterleavedCalls.Components) (address : Provider → Entry → Nat)
    {before after trace} (selector : ScheduledSelection.State Context)
    (continuations : Nat → List Replacement.InterleavedCalls.Instruction)
    (certified : Replacement.InterleavedCalls.Certified (NativeCells.indexedSchema schema) authority components)
    (wf : RuleSelection.WellFormed selector)
    (typed : ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components selector.resource)
    (ready : X86Program.GlobalReady FieldProgram.native before.2) (actual : Execution (ByteStep memory schema live) before trace after)
    (related : FieldProgram.SchedulerRelated continuations selector.resource before.2) :
    ∃ final sourceTrace,
      Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .live) selector
        (sourceTrace.map ScheduledSelection.Observation.machine) final ∧
      Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .fixed) selector
        (sourceTrace.map ScheduledSelection.Observation.machine) final ∧
      FieldProgram.TraceMatches trace sourceTrace ∧ FieldProgram.SchedulerRelated continuations final.resource after.2 ∧
      RuleSelection.WellFormed final ∧ ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components final.resource ∧
      X86Program.GlobalReady FieldProgram.native after.2 ∧ NativeCells.Typed schema live after.2.memory ∧
      final.active = selector.active ∧ final.queued = selector.queued ∧
      final.origins = selector.origins ∧ final.resident = selector.resident :=
  captured_execution schema live authority components address selector continuations certified wf typed ready (byte_execution actual) related

theorem byte_captured_run {Context : Type} (memory : Bytes.Memory) (schema : Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Authority) (components : Replacement.InterleavedCalls.Components) (address : Provider → Entry → Nat)
    (states : Nat → Located) (labels : Nat → Option X86Program.ScheduledEvent) (selector : ScheduledSelection.State Context)
    (continuations : Nat → List Replacement.InterleavedCalls.Instruction)
    (certified : Replacement.InterleavedCalls.Certified (NativeCells.indexedSchema schema) authority components)
    (wf : RuleSelection.WellFormed selector)
    (typed : ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components selector.resource)
    (initial : X86Program.GlobalReady FieldProgram.native (states 0).2) (actual : Run (ByteStep memory schema live) states labels)
    (related : FieldProgram.SchedulerRelated continuations selector.resource (states 0).2)
    (origins : Nat → Nat) (positions : Positioned origins selector.resource (states 0)) :
    ∃ models : Nat → ScheduledSelection.State Context, models 0 = selector ∧
      Run (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .live) models
        (fun turn => (FieldProgram.scheduledLabel (models turn).resource (labels turn)).map ScheduledSelection.Observation.machine) ∧
      Run (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .fixed) models
        (fun turn => (FieldProgram.scheduledLabel (models turn).resource (labels turn)).map ScheduledSelection.Observation.machine) ∧
      (∀ turn, FieldProgram.SchedulerRelated continuations (models turn).resource (states turn).2) ∧
      (∀ turn, Positioned origins (models turn).resource (states turn)) ∧
      (∀ turn, RuleSelection.WellFormed (models turn)) ∧
      (∀ turn, ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components (models turn).resource) ∧
      (∀ turn, X86Program.GlobalReady FieldProgram.native (states turn).2) ∧ (∀ turn, NativeCells.Typed schema live (states turn).2.memory) ∧
      (∀ turn, (models turn).active = selector.active ∧ (models turn).queued = selector.queued ∧
        (models turn).origins = selector.origins ∧ (models turn).resident = selector.resident) ∧
      Run (RuleTSO.WithIdle X86TSO.Step) (fun turn => (states turn).2.memory) (fun turn => X86Program.memoryLabel (labels turn)) := by
  obtain ⟨models, start, liveRun, fixedRun, allRelated, formed, allTyped, allReady, physicalTyped, metadata, physicalRun⟩ :=
    captured_run schema live authority components address (fun turn => (states turn).2) labels selector continuations
      certified wf typed initial (byte_run states labels actual) related
  have projected : Run (RuleTSO.WithIdle (ThreadScheduling.Step (NativeCells.indexedSchema schema) live components))
      (fun turn => (models turn).resource) (fun turn => FieldProgram.scheduledLabel (models turn).resource (labels turn)) := by
    intro turn
    have step := ScheduledSelection.scheduler_step (liveRun turn)
    cases mapped : FieldProgram.scheduledLabel (models turn).resource (labels turn) <;>
      simpa [ScheduledSelection.schedulerLabel, mapped] using step
  have initialPosition : Positioned origins (models 0).resource (states 0) := by simpa [start] using positions
  have allPositions := byte_run_positions states (fun turn => (models turn).resource) labels actual projected
    continuations allRelated origins initialPosition
  exact ⟨models, start, liveRun, fixedRun, allRelated, allPositions, formed, allTyped, allReady, physicalTyped, metadata, physicalRun⟩

end Replacement.EBPFOS.FieldJIT
