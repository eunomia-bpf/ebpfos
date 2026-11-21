import Core.ScheduledSelection
import Core.DataKOperations
import Core.Transfer
import Instances.EBPFOS.Scalar

namespace Replacement.EBPFOS.NativeRefinement

/-- Values are finite words; addresses remain explicit model cells. This lens
does not inject all mathematical IDs into a machine address space. -/
def wordRegion : TSORegions.Region Nat Nat :=
  ⟨id, some, fun _ _ => ⟨Option.some.inj, congrArg some⟩⟩

def shared (s : X86TSO.Machine Nat (BitVec 64)) : ConcurrentFields.Shared :=
  TSORegions.project wordRegion BitVec.toNat s

/-- The locked RMW's memory effect is one indivisible existing TSO exchange.
The empty local buffer is an x86 semantic premise, not a new runtime drain.
The returned old word is retained by the KOperation specification. -/
theorem locked_rmw (op : DataKOperations.Rmw) (s : X86TSO.Machine Nat (BitVec 64))
    (cpu address : Nat) (operand : BitVec 64) (empty : s.buffers cpu = []) :
    let result := DataKOperations.atomic op s.memory address operand
    X86TSO.Step s (some (.exchange cpu address result.2 (result.1 address))) {s with memory := result.1} ∧
      result.2 = s.memory address ∧ result.1 address = DataKOperations.calculate op (s.memory address) operand ∧
      ∀ other, other ≠ address → result.1 other = s.memory other := by
  dsimp only
  rw [DataKOperations.atomic_value]
  exact ⟨.exchange s cpu address _ empty, rfl, rfl, fun other different =>
    DataKOperations.atomic_frame op s.memory address other operand different⟩

theorem locked_rmw_projection (op : DataKOperations.Rmw) (s : X86TSO.Machine Nat (BitVec 64))
    (cpu address : Nat) (operand : BitVec 64) (empty : s.buffers cpu = []) :
    let result := DataKOperations.atomic op s.memory address operand
    X86TSO.Step (shared s) (some (.exchange cpu address result.2.toNat (result.1 address).toNat))
      (shared {s with memory := result.1}) := by
  have actual := (locked_rmw op s cpu address operand empty).1
  have lifted := TSORegions.project_step wordRegion BitVec.toNat actual
  change RuleTSO.WithIdle X86TSO.Step (shared s)
    (some (.exchange cpu address (s.memory address).toNat
      ((DataKOperations.atomic op s.memory address operand).1 address).toNat)) _ at lifted
  rcases lifted with idle | effect
  · cases idle.1
  · exact effect

theorem locked_rmw_typed (schema : TypedFields.Schema) (live : Nat → Nat → Prop)
    (op : DataKOperations.Rmw) (s : X86TSO.Machine Nat (BitVec 64)) (cpu address : Nat)
    (operand : BitVec 64) (empty : s.buffers cpu = []) (typed : ConcurrentFields.SharedTyped schema live (shared s))
    (resultTyped : TypedFields.Accepts live (schema address)
      ((DataKOperations.atomic op s.memory address operand).1 address).toNat) :
    ConcurrentFields.SharedTyped schema live
      (shared {s with memory := (DataKOperations.atomic op s.memory address operand).1}) :=
  ConcurrentFields.typed_shared_step schema live (locked_rmw_projection op s cpu address operand empty) typed resultTyped

/-- Here the eBPF-to-source half is already a proved finite instruction
fragment (MOV32/MOV64 plus EXIT), not an assumed compiler simulation. Only the
native retirement correspondence and its own safety premise remain supplied. -/
theorem native_scalar_execution {Native : Type} {code value}
    (certificate : Scalar.Certificate code value) (initialHeap : Heap)
    {nativeStep : Native → Option Nat → Native → Prop}
    (jitRetirement : RetirementBridge nativeStep
      (fun (s : {s : Scalar.Machine // Scalar.Invariant value s}) event
        (u : {s : Scalar.Machine // Scalar.Invariant value s}) => Scalar.Step code s.val event u.val))
    {s u : Native} {trace} (nativeSafe : jitRetirement.memorySafe s)
    (initial : (jitRetirement.decode s).val.heap = initialHeap) (run : Execution nativeStep s trace u) :
    Execution (Scalar.SourceStep value) (Scalar.decode (jitRetirement.decode s).val) trace
      (Scalar.decode (jitRetirement.decode u).val) ∧
      jitRetirement.memorySafe u ∧ (jitRetirement.decode u).val.heap = initialHeap := by
  obtain ⟨source, safe⟩ := retirement_execution
    (jitRetirement.compose (Scalar.bridge certificate initialHeap).retirement) ⟨nativeSafe, initial⟩ run
  exact ⟨source, safe⟩

/-- A precise conditional endpoint. jitRetirement is the x86 instruction/fetch/
register/stack/flags/order proof; compilerRetirement is the compiled eBPF/source
effect and model-binding proof. Neither is inferred from verifier acceptance,
KOperation descriptors or a successful JIT/build. Finite retirement permits
instruction expansion and silent bookkeeping without inventing infinite progress. -/
theorem native_scheduled_execution {Native Compiled Context : Type}
    {nativeStep : Native → Option ScheduledSelection.Observation → Native → Prop}
    {compiledStep : Compiled → Option ScheduledSelection.Observation → Compiled → Prop}
    {schema live authority components address}
    (jitRetirement : RetirementBridge nativeStep compiledStep)
    (compilerRetirement : RetirementBridge compiledStep (ScheduledSelection.Step schema live components address .live))
    (certified : InterleavedCalls.Certified schema authority components) {s u : Native} {trace}
    (nativeSafe : jitRetirement.memorySafe s)
    (compiledSafe : compilerRetirement.memorySafe (jitRetirement.decode s))
    (selector : @RuleSelection.WellFormed Context ThreadScheduling.State (compilerRetirement.decode (jitRetirement.decode s)))
    (typed : ThreadScheduling.WellFormed schema live authority components
      (compilerRetirement.decode (jitRetirement.decode s)).resource)
    (run : Execution nativeStep s trace u) :
    let first := compilerRetirement.decode (jitRetirement.decode s)
    let last := compilerRetirement.decode (jitRetirement.decode u)
    jitRetirement.memorySafe u ∧ compilerRetirement.memorySafe (jitRetirement.decode u) ∧
      RuleSelection.WellFormed last ∧ ThreadScheduling.WellFormed schema live authority components last.resource ∧
      Execution (ScheduledSelection.Step schema live components address .fixed) first trace last ∧
      Execution (ThreadScheduling.Step schema live components) first.resource
        (ScheduledSelection.schedulerTrace trace) last.resource ∧
      Execution X86TSO.Step first.resource.shared (ScheduledSelection.memoryTrace trace) last.resource.shared := by
  obtain ⟨modeled, safe⟩ := retirement_execution (jitRetirement.compose compilerRetirement)
    ⟨nativeSafe, compiledSafe⟩ run
  obtain ⟨formed, types, fixed, scheduled, memory⟩ := ScheduledSelection.joint_execution certified selector typed modeled
  exact ⟨safe.1, safe.2, formed, types, fixed, scheduled, memory⟩

end Replacement.EBPFOS.NativeRefinement
