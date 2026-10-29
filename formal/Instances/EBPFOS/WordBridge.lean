import Core.WordGuarantees
import Instances.EBPFOS.FieldStores

namespace Replacement.EBPFOS.WordBridge

/-- A complete original reader realizes the running model's byte command,
with the physical argument-to-cell relation stated explicitly. -/
theorem read_primitive {program offset} (certificate : FieldReader.Certificate program offset)
    (bytes : Bytes.Memory) (argument result : FieldReader.Word) (size cell : Nat)
    (extent : argument.toNat + size ≤ 2^64) (inside : offset + 4 ≤ size)
    (resolved : argument.toNat + offset = WordMemory.address cell) :
    Execution (FieldReader.Step program) ⟨0, result, argument, bytes, false⟩
      [(WordMemory.execute (.read cell) bytes).2]
      ⟨2, BitVec.ofNat 64 (WordMemory.execute (.read cell) bytes).2, argument,
        (WordMemory.execute (.read cell) bytes).1, true⟩ := by
  simpa only [WordMemory.execute, WordMemory.view, resolved] using
    FieldReader.field_execution certificate bytes argument result size extent inside

theorem store_primitive {program offset} (certificate : FieldWriter.Certificate program offset)
    (bytes : Bytes.Memory) (argument value : FieldWriter.Word) (size cell : Nat)
    (extent : argument.toNat + size ≤ 2^64) (inside : offset + 4 ≤ size)
    (resolved : argument.toNat + offset = WordMemory.address cell) :
    Execution (FieldWriter.Step program) ⟨0, argument, value, bytes, false⟩
      [(WordMemory.address cell, FieldWriter.data value)]
      ⟨2, argument, value, (WordMemory.execute (.write cell (FieldWriter.data value).toNat) bytes).1, true⟩ := by
  have cast : BitVec.ofNat 32 (FieldWriter.data value).toNat = FieldWriter.data value := by simp
  simpa only [WordMemory.execute, cast, resolved] using
    FieldWriter.field_execution certificate bytes argument value size extent inside

/-- Body, pointer and binding facts refer to the original source call.
Neither selected-body admissibility nor the instruction's post-state is assumed. -/
theorem read_action {body program offset} (certificate : FieldReader.Certificate program offset)
    (s : WordRunning.State) (t : ThreadId) (o : Operation) (e : Entry) (p : Provider) (next : Nat)
    (argument result : FieldReader.Word) (size cell : Nat)
    (extent : argument.toNat + size ≤ 2^64) (inside : offset + 4 ≤ size)
    (resolved : argument.toNat + offset = WordMemory.address cell)
    (active : s.threads t = some o) (declared : e ∈ o.entries) (bound : s.bindings ⟨o.scope, e⟩ = some p)
    (source : body p e o.localState (.read cell) (WordMemory.execute (.read cell) s.bytes).2 next) :
    WordRunning.AdmissibleStep body s (some (.action t o.scope e p (.read cell) (WordMemory.view s.bytes cell)))
      {s with threads := put s.threads t (some {o with localState := next})} ∧
    Execution (FieldReader.Step program) ⟨0, result, argument, s.bytes, false⟩ [WordMemory.view s.bytes cell]
      ⟨2, BitVec.ofNat 64 (WordMemory.view s.bytes cell), argument, s.bytes, true⟩ :=
  ⟨.action s t o e p (.read cell) next active declared bound trivial source,
    read_primitive certificate s.bytes argument result size cell extent inside resolved⟩

theorem store_action {body program offset} (certificate : FieldWriter.Certificate program offset)
    (s : WordRunning.State) (t : ThreadId) (o : Operation) (e : Entry) (p : Provider) (next : Nat)
    (argument value : FieldWriter.Word) (size cell : Nat)
    (extent : argument.toNat + size ≤ 2^64) (inside : offset + 4 ≤ size)
    (resolved : argument.toNat + offset = WordMemory.address cell)
    (active : s.threads t = some o) (declared : e ∈ o.entries) (bound : s.bindings ⟨o.scope, e⟩ = some p)
    (source : body p e o.localState (.write cell (FieldWriter.data value).toNat)
      (WordMemory.execute (.write cell (FieldWriter.data value).toNat) s.bytes).2 next) :
    WordRunning.AdmissibleStep body s
      (some (.action t o.scope e p (.write cell (FieldWriter.data value).toNat)
        (WordMemory.execute (.write cell (FieldWriter.data value).toNat) s.bytes).2))
      {s with bytes := (WordMemory.execute (.write cell (FieldWriter.data value).toNat) s.bytes).1, threads := put s.threads t (some {o with localState := next})} ∧
    Execution (FieldWriter.Step program) ⟨0, argument, value, s.bytes, false⟩
      [(WordMemory.address cell, FieldWriter.data value)]
      ⟨2, argument, value, (WordMemory.execute (.write cell (FieldWriter.data value).toNat) s.bytes).1, true⟩ :=
  ⟨.action s t o e p _ next active declared bound (FieldWriter.data value).isLt source,
    store_primitive certificate s.bytes argument value size cell extent inside resolved⟩

/-- Concrete deployment certificates, rather than an assumed program family. -/
theorem public_reader (p : Provider) (bytes : Bytes.Memory) (argument result : FieldReader.Word) (size cell : Nat)
    (extent : argument.toNat + size ≤ 2^64) (inside : 4 ≤ size)
    (resolved : argument.toNat = WordMemory.address cell) :
    Execution (FieldReader.Step (FieldRecords.readerCode p)) ⟨0, result, argument, bytes, false⟩
      [(WordMemory.execute (.read cell) bytes).2]
      ⟨2, BitVec.ofNat 64 (WordMemory.execute (.read cell) bytes).2, argument, bytes, true⟩ :=
  read_primitive (FieldRecords.reader_certificate p) bytes argument result size cell extent inside (by simpa using resolved)

theorem private_writer (bytes : Bytes.Memory) (argument value : FieldWriter.Word) (size cell : Nat)
    (extent : argument.toNat + size ≤ 2^64) (inside : 8 ≤ size)
    (resolved : argument.toNat + 4 = WordMemory.address cell) :
    Execution (FieldWriter.Step Generated.FieldSetPrivate32.code) ⟨0, argument, value, bytes, false⟩
      [(WordMemory.address cell, FieldWriter.data value)]
      ⟨2, argument, value, (WordMemory.execute (.write cell (FieldWriter.data value).toNat) bytes).1, true⟩ :=
  store_primitive Generated.FieldSetPrivate32.certificate bytes argument value size cell extent inside resolved

end Replacement.EBPFOS.WordBridge
