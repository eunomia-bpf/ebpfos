import Instances.EBPFOS.Leaf

namespace Replacement.EBPFOS

/-- An entry's real register-only preparation is silent in the operation
trace. EXIT exposes its actual result, tagged with its selected scope. -/
def entryEvent (thread : ThreadId) (operation : Operation) (entry : Entry) (provider : Provider)
    (value : Nat) : Event := .action thread operation.scope entry provider (.emit value) value

def entryView (base : State) (thread : ThreadId) (operation : Operation) (source : Scalar.Source) : State :=
  { base with
    heap := source.heap
    threads := put base.threads thread
      (some { operation with localState := if source.returned then operation.localState + 1 else operation.localState }) }

theorem entryView_wellFormed (base : State) (thread : ThreadId) (operation : Operation)
    (wf : WellFormed base) (active : base.threads thread = some operation) (source : Scalar.Source) :
    WellFormed (entryView base thread operation source) := by
  refine ⟨wf.1, ?_⟩
  intro t o found e declared
  by_cases same : t = thread
  · subst t
    have equal := Option.some.inj (by simpa [entryView, put] using found)
    subst o
    exact wf.2 thread operation active e declared
  · exact wf.2 t o (by simpa [entryView, put, same] using found) e declared

/-- The ISA/source bridge connects to the operation calculus without assuming
that the selected body's instruction execution was already admissible. -/
theorem source_entry_step (value : Provider → Entry → Nat) (regions : Regions)
    (invariants : RepresentationInvariants) (members : Provider → Prop)
    (base : State) (thread : ThreadId) (operation : Operation) (entry : Entry) (provider : Provider)
    (wf : WellFormed base) (active : base.threads thread = some operation)
    (declared : entry ∈ operation.entries) (bound : base.bindings ⟨operation.scope, entry⟩ = some provider)
    (published : ∀ key p, base.bindings key = some p → members p)
    {s u : Scalar.Source} {event : Option Nat} (step : Scalar.SourceStep (value provider entry) s event u) :
    CertifiedRunningStep (leafScope value regions) (representationEnvelope members invariants)
      (entryView base thread operation s) (event.map (entryEvent thread operation entry provider))
      (entryView base thread operation u) := by
  have actual : AdmissibleStep (leafBody value) (entryView base thread operation s)
      (event.map (entryEvent thread operation entry provider)) (entryView base thread operation u) := by
    cases step with
    | prepare s => exact admissible_stutter _ _ (entryView_wellFormed base thread operation wf active s)
    | result heap =>
      have action := AdmissibleStep.action (body := leafBody value)
        (entryView base thread operation ⟨heap, false⟩) thread operation entry provider
        (.emit (value provider entry)) (operation.localState + 1)
        (by simp [entryView, put]) declared bound ⟨rfl, rfl, rfl⟩
      have override : put (put base.threads thread (some operation)) thread
          (some { operation with localState := operation.localState + 1 }) =
          put base.threads thread (some { operation with localState := operation.localState + 1 }) := by
        funext t; by_cases same : t = thread <;> simp [put, same]
      simpa [entryView, entryEvent, execute, override] using action
  refine ⟨⟨actual, ?_, ?_⟩, actual, ?_, ?_⟩
  · intro key p binding; trivial
  · intro key p binding; trivial
  · exact published
  · exact published

/-- Whole instruction histories, rather than one sampled return, refine
actual scoped operation commands and all retained representations. -/
theorem certified_entry_history (value : Provider → Entry → Nat) (regions : Regions)
    (invariants : RepresentationInvariants) (members : Provider → Prop)
    (base : State) (thread : ThreadId) (operation : Operation) (entry : Entry) (provider : Provider)
    (wf : WellFormed base) (active : base.threads thread = some operation)
    (declared : entry ∈ operation.entries) (bound : base.bindings ⟨operation.scope, entry⟩ = some provider)
    (published : ∀ key p, base.bindings key = some p → members p)
    {s u : Scalar.Machine} {trace : List Nat}
    (certificate : Scalar.Certificate code (value provider entry))
    (initial : Scalar.Invariant (value provider entry) s)
    (run : Execution (Scalar.Step code) s trace u) :
    u.heap = s.heap ∧
    Execution (CertifiedRunningStep (leafScope value regions) (representationEnvelope members invariants))
      (entryView base thread operation (Scalar.decode s))
      (trace.map (entryEvent thread operation entry provider))
      (entryView base thread operation (Scalar.decode u)) := by
  obtain ⟨valid, memory, source⟩ := Scalar.scalar_trace certificate initial run
  refine ⟨memory, ?_⟩
  clear run valid memory initial certificate
  generalize startEq : Scalar.decode s = start at source ⊢
  generalize endEq : Scalar.decode u = final at source ⊢
  clear startEq endEq
  induction source with
  | nil => exact .nil _
  | @cons s mid u event trace first rest ih =>
    have mapped := source_entry_step value regions invariants members base thread operation entry provider
      wf active declared bound published first
    have composed := Execution.cons mapped ih
    cases event <;> simpa using composed

end Replacement.EBPFOS

namespace Replacement.EBPFOS

/-- The generated ISA certificate reaches the running-system theorem. The
only initial operation premises are its resident selected binding and declared
entry; admissibility of the compiled body's steps is a conclusion. -/
theorem certified_entry_guarantees (value : Provider → Entry → Nat) (regions : Regions)
    (invariants : RepresentationInvariants) (members : Provider → Prop)
    (base : State) (thread : ThreadId) (operation : Operation) (entry : Entry) (provider : Provider)
    (wf : WellFormed base) (active : base.threads thread = some operation)
    (declared : entry ∈ operation.entries) (bound : base.bindings ⟨operation.scope, entry⟩ = some provider)
    (published : ∀ key p, base.bindings key = some p → members p)
    {s u : Scalar.Machine} {trace : List Nat}
    (certificate : Scalar.Certificate code (value provider entry))
    (initial : Scalar.Invariant (value provider entry) s)
    (accepted : allRepresentations members invariants s.heap)
    (run : Execution (Scalar.Step code) s trace u) :
    u.heap = s.heap ∧
    VersionConsistent (leafBody value) (entryView base thread operation (Scalar.decode s))
      (trace.map (entryEvent thread operation entry provider)) ∧
    allRepresentations members invariants (entryView base thread operation (Scalar.decode u)).heap ∧
    ∀ sc, Execution (IsolatedStep (leafBody value) regions sc)
      (scopeView regions sc (entryView base thread operation (Scalar.decode s)))
      ((trace.map (entryEvent thread operation entry provider)).filter (fun event => eventScope event == sc))
      (scopeView regions sc (entryView base thread operation (Scalar.decode u))) := by
  obtain ⟨memory, history⟩ := certified_entry_history value regions invariants members base thread operation
    entry provider wf active declared bound published certificate initial run
  have result := leaf_running_system value regions invariants members
    (entryView_wellFormed base thread operation wf active (Scalar.decode s)) accepted history
  exact ⟨memory, result⟩

end Replacement.EBPFOS
