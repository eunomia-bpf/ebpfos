import Core.EvolutionMemory
import Core.WordPacking

namespace Replacement.EvolvingBytes

/-- Same object, request, binding and proof-tier metadata, with one byte heap.
The format describes statically compiled addresses, not a runtime accessor. -/
structure World where
  format : EvolutionMemory.Format
  metadata : EvolutionMemory.Metadata
  bytes : Bytes.Memory

def physical (s : World) : EvolutionMemory.World := ⟨s.format, s.metadata, WordMemory.view s.bytes⟩
def project (s : World) : EvolutionTrust.World := EvolutionMemory.project (physical s)

def DefaultsFit (format : EvolutionMemory.Format) : Prop := ∀ cell, format.default cell < 2^32

theorem decoded_bounded (s : World) : WordMemory.Bounded (s.format.decode (WordMemory.view s.bytes)) :=
  fun cell => WordMemory.view_bounded s.bytes (s.format.address cell)

theorem encoded_bounded (s : World) (format : EvolutionMemory.Format) (defaults : DefaultsFit format) :
    WordMemory.Bounded (format.encode (s.format.decode (WordMemory.view s.bytes))) := by
  intro cell
  simp only [EvolutionMemory.Format.encode]
  split
  · exact decoded_bounded s _
  · exact defaults cell

/-- One stopped representation transfer. Allocation, traversal and native
migration code are separate implementation obligations. -/
def migrate (s : World) (format : EvolutionMemory.Format) : World :=
  ⟨format, s.metadata, WordMemory.encode (format.encode (s.format.decode (WordMemory.view s.bytes)))⟩

theorem physical_migrate (s : World) (format : EvolutionMemory.Format) (defaults : DefaultsFit format) :
    physical (migrate s format) = EvolutionMemory.migrate (physical s) format := by
  simp only [physical, migrate, EvolutionMemory.migrate, WordMemory.view_encode _ (encoded_bounded s format defaults)]

theorem migration_preserves_state (s : World) (format : EvolutionMemory.Format) (defaults : DefaultsFit format) :
    project (migrate s format) = project s := by
  simp only [project, physical_migrate s format defaults, EvolutionMemory.migration_preserves_state]

def command (event : Option RunningObservation) : Command := EvolutionMemory.commandOf (event.bind operationObservation)
def relocated (s : World) (event : Option RunningObservation) : Command := EvolutionMemory.relocate s.format (command event)

def next (s : World) (event : Option RunningObservation) (u : EvolutionTrust.World) : World :=
  ⟨s.format, EvolutionMemory.metadata u, (WordMemory.execute (relocated s event) s.bytes).1⟩

theorem physical_next (s : World) (event : Option RunningObservation) (u : EvolutionTrust.World)
    (fits : WordMemory.Fits (relocated s event)) :
    physical (next s event u) = EvolutionMemory.next (physical s) event u := by
  have heap := (WordMemory.direct_memory (relocated s event) s.bytes fits).1
  simp only [physical, next, EvolutionMemory.next, relocated, command] at heap ⊢
  rw [heap]

theorem project_next {body certificate invariants layout held s u event}
    (wf : @EvolutionTrust.WellFormed body certificate invariants layout (project s))
    (step : EvolutionTrust.Step certificate invariants layout held (project s) event u)
    (fits : WordMemory.Fits (relocated s event)) : project (next s event u) = u := by
  rw [project, physical_next s event u fits]
  exact EvolutionMemory.project_next wf step

theorem action_result {body certificate invariants layout held s u thread scope entry provider c result}
    (wf : @EvolutionTrust.WellFormed body certificate invariants layout (project s))
    (step : EvolutionTrust.Step certificate invariants layout held (project s)
      (some (.operation (.action thread scope entry provider c result))) u)
    (fits : WordMemory.Fits (EvolutionMemory.relocate s.format c)) :
    result = (WordMemory.execute (EvolutionMemory.relocate s.format c) s.bytes).2 :=
  (EvolutionMemory.action_result wf step).trans (WordMemory.direct_memory _ s.bytes fits).2.symm

/-- Fit and unmapped-field facts are static proofs. None is an executable
check on the ordinary load/store path. -/
inductive Step {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat) (held : List RollbackCapability) :
    World → Option RunningObservation → World → Prop where
  | running (s : World) (event : Option RunningObservation) (u : EvolutionTrust.World)
      (actual : EvolutionTrust.Step certificate invariants layout held (project s) event u)
      (fits : WordMemory.Fits (relocated s event)) :
      Step certificate invariants layout held s event (next s event u)
  | epoch (s : World) (format : EvolutionMemory.Format) (defaults : DefaultsFit format)
      (quiet : ∀ thread, s.metadata.threads thread = none) :
      Step certificate invariants layout held s none (migrate s format)
  | privateWrite (s : World) (cell : Nat) (value : Bytes.Word) (unmapped : s.format.logical cell = none) :
      Step certificate invariants layout held s none
        {s with bytes := Bytes.write s.bytes (WordMemory.address cell) value}

/-- Actual byte updates derive the scalar memory model's whole transition.
There is no assumed post-state simulation in a running step. -/
theorem physical_step {body certificate invariants layout held s u event}
    (step : @Step body certificate invariants layout held s event u) :
    EvolutionMemory.Step certificate invariants layout held (physical s) event (physical u) := by
  cases step with
  | running event u actual fits =>
    rw [physical_next s event u fits]
    exact .running (physical s) event u actual
  | epoch format defaults quiet =>
    rw [physical_migrate s format defaults]
    exact .epoch (physical s) format quiet
  | privateWrite cell value unmapped =>
    have actual := EvolutionMemory.Step.privateWrite (certificate := certificate) (invariants := invariants)
      (layout := layout) (held := held) (physical s) cell value.toNat unmapped
    simpa only [physical, WordMemory.view_write] using actual

theorem simulation {body certificate invariants layout held s u event}
    (wf : @EvolutionTrust.WellFormed body certificate invariants layout (project s))
    (step : Step certificate invariants layout held s event u) :
    EvolutionTrust.Step certificate invariants layout held (project s) event (project u) :=
  EvolutionMemory.simulation wf (physical_step step)

theorem history {body certificate invariants layout held s u trace}
    (wf : @EvolutionTrust.WellFormed body certificate invariants layout (project s))
    (run : Execution (Step certificate invariants layout held) s trace u) :
    EvolutionTrust.WellFormed certificate invariants layout (project u) ∧
    Execution (EvolutionTrust.Step certificate invariants layout held) (project s) trace (project u) := by
  induction run with
  | nil => exact ⟨wf, .nil _⟩
  | cons first rest ih =>
    have actual := simulation wf first
    obtain ⟨final, tail⟩ := ih (EvolutionTrust.preservation wf actual)
    exact ⟨final, .cons actual tail⟩

theorem composition {body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat) (held : List RollbackCapability)
    {s u trace} (wf : EvolutionTrust.WellFormed certificate invariants layout (project s))
    (run : Execution (Step certificate invariants layout held) s trace u) :
    EvolutionTrust.WellFormed certificate invariants layout (project u) ∧
    Execution (Replacement.Step body .fixed) (project s).running.system.world.machine
      (trace.filterMap operationObservation) (project u).running.system.world.machine ∧
    Execution Evolution.AtomicStep (Evolution.atomic (project s).running) (trace.filterMap switchObservation) (Evolution.atomic (project u).running) ∧
    ∀ scope, Execution (IsolatedStep body certificate.regions scope)
      (scopeView certificate.regions scope (project s).running.system.world.machine)
      ((trace.filterMap operationObservation).filter (fun event => eventScope event == scope))
      (scopeView certificate.regions scope (project u).running.system.world.machine) :=
  EvolutionTrust.composition certificate invariants layout held wf (history wf run).2

theorem infinite_composition {body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat) (held : List RollbackCapability)
    (states : Nat → World) (labels : Nat → Option RunningObservation)
    (wf : EvolutionTrust.WellFormed certificate invariants layout (project (states 0)))
    (run : Run (Step certificate invariants layout held) states labels) :
    (∀ n, EvolutionTrust.WellFormed certificate invariants layout (project (states n))) ∧
    InfiniteVersionConsistent body (fun n => (project (states n)).running.system.world.machine)
      (fun n => (labels n).bind operationObservation) ∧
    Run Evolution.AtomicStep (fun n => Evolution.atomic (project (states n)).running) (fun n => (labels n).bind switchObservation) ∧
    ∀ scope, Run (IsolatedStep body certificate.regions scope)
      (fun n => scopeView certificate.regions scope (project (states n)).running.system.world.machine)
      (fun n => scopeLabel scope ((labels n).bind operationObservation)) := by
  have formed : ∀ n, EvolutionTrust.WellFormed certificate invariants layout (project (states n)) := by
    intro n
    induction n with
    | zero => exact wf
    | succ n ih => exact EvolutionTrust.preservation ih (simulation ih (run n))
  exact EvolutionTrust.infinite_composition certificate invariants layout held
    (fun n => project (states n)) labels wf (fun n => simulation (formed n) (run n))

end Replacement.EvolvingBytes
