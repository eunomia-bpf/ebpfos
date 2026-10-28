import Core.EvolutionTrust

namespace Replacement.EvolutionMemory

/-- Retained fields have an injective physical address. Other addresses may
be private fields initialized at transfer. Ordinary commands use the statically
relocated instruction, not this descriptor as a run-time accessor. -/
structure Format where
  address : Address → Address
  logical : Address → Option Address
  inverse : ∀ a, logical (address a) = some a
  default : Address → Nat

def Format.decode (format : Format) (heap : Heap) : Heap := fun a => heap (format.address a)
def Format.encode (format : Format) (heap : Heap) : Heap :=
  fun a => match format.logical a with | some logical => heap logical | none => format.default a

@[simp] theorem decode_encode (format : Format) (heap : Heap) : format.decode (format.encode heap) = heap := by
  funext a
  simp [Format.decode, Format.encode, format.inverse]

def relocate (format : Format) : Command → Command
  | .read a => .read (format.address a)
  | .write a value => .write (format.address a) value
  | .emit value => .emit value
  | .pure => .pure

theorem direct_memory (format : Format) (command : Command) (heap : Heap) :
    format.decode (execute (relocate format command) heap).1 = (execute command (format.decode heap)).1 ∧
    (execute (relocate format command) heap).2 = (execute command (format.decode heap)).2 := by
  cases command with
  | read | emit | pure => exact ⟨rfl, rfl⟩
  | write a value =>
    refine ⟨?_, rfl⟩
    funext b
    have injective : format.address b = format.address a ↔ b = a := by
      constructor
      · intro same
        exact Option.some.inj (by simpa [format.inverse] using congrArg format.logical same)
      · exact congrArg format.address
    simp [Format.decode, execute, relocate, put, injective]

theorem private_write (format : Format) (heap : Heap) (address value : Nat)
    (unmapped : format.logical address = none) :
    format.decode (put heap address value) = format.decode heap := by
  funext a
  have distinct : format.address a ≠ address := by
    intro same
    have impossible := format.inverse a
    rw [same, unmapped] at impossible
    cases impossible
  simp [Format.decode, put, distinct]

/-- A single physical heap is kept separately from all running metadata. -/
structure Metadata where
  bindings : Bindings
  threads : ThreadId → Option Operation
  resident : Provider → Prop
  objects : Nat → Option Objects.Descriptor
  references : Nat → Option Nat
  registry : Registry
  shared : bindings = registry.bindings
  requests : Nat → Option SwitchRequest
  admitted : Provider → Prop
  tier : Provider → TrustTier

def metadata (s : EvolutionTrust.World) : Metadata :=
  ⟨s.running.system.world.machine.bindings, s.running.system.world.machine.threads,
    s.running.system.world.machine.resident, s.running.system.world.objects, s.running.system.world.references,
    s.running.system.registry, s.running.system.shared, s.running.requests, s.running.admitted, s.tier⟩

def assemble (m : Metadata) (heap : Heap) : EvolutionTrust.World :=
  ⟨⟨⟨⟨⟨m.bindings, heap, m.threads, m.resident⟩, m.objects, m.references⟩, m.registry, m.shared⟩,
    m.requests, m.admitted⟩, m.tier⟩

theorem assemble_metadata (s : EvolutionTrust.World) : assemble (metadata s) s.running.system.world.machine.heap = s := by
  cases s with | mk running tier =>
    cases running with | mk system requests admitted =>
      cases system with | mk world registry shared =>
        cases world with | mk machine objects references =>
          cases machine
          rfl

structure World where
  format : Format
  metadata : Metadata
  heap : Heap

def project (s : World) : EvolutionTrust.World := assemble s.metadata (s.format.decode s.heap)
def represented (format : Format) (s : EvolutionTrust.World) : World :=
  ⟨format, metadata s, format.encode s.running.system.world.machine.heap⟩

@[simp] theorem project_represented (format : Format) (s : EvolutionTrust.World) :
    project (represented format s) = s := by
  simp [project, represented, assemble_metadata]

def migrate (s : World) (format : Format) : World :=
  ⟨format, s.metadata, format.encode (s.format.decode s.heap)⟩

@[simp] theorem migration_preserves_state (s : World) (format : Format) :
    project (migrate s format) = project s := by simp [project, migrate]

def commandOf : Option Event → Command
  | some (.action _ _ _ _ command _) => command
  | _ => .pure

def Result (heap : Heap) : Option Event → Prop
  | some (.action _ _ _ _ command result) => result = (execute command heap).2
  | _ => True

theorem primitive_memory {body s u event} (step : AdmissibleStep body s event u) :
    u.heap = (execute (commandOf event) s.heap).1 ∧ Result s.heap event := by
  cases step <;> exact ⟨rfl, by trivial⟩

theorem object_memory {body s u event} (step : Objects.Step body s event u) :
    u.machine.heap = (execute (commandOf event) s.machine.heap).1 ∧ Result s.machine.heap event := by
  cases step with
  | ordinary u event actual => exact primitive_memory actual
  | create | retain | release | remove => exact ⟨rfl, trivial⟩

theorem system_memory {body s u event} (step : Objects.SystemStep body s event u) :
    u.world.machine.heap = (execute (commandOf event) s.world.machine.heap).1 ∧ Result s.world.machine.heap event := by
  cases step with
  | world u event actual => exact object_memory actual
  | lifecycle u event actual same => simp [same, commandOf, execute, Result]

theorem running_memory {body certificate invariants layout held s u event}
    (wf : @EvolutionTrust.WellFormed body certificate invariants layout s)
    (step : EvolutionTrust.Step certificate invariants layout held s event u) :
    u.running.system.world.machine.heap =
      (execute (commandOf (event.bind operationObservation)) s.running.system.world.machine.heap).1 ∧
    Result s.running.system.world.machine.heap (event.bind operationObservation) :=
  system_memory (Evolution.system_step (EvolutionTrust.actual_step wf step).actual)

def next (s : World) (event : Option RunningObservation) (u : EvolutionTrust.World) : World :=
  ⟨s.format, metadata u, (execute (relocate s.format (commandOf (event.bind operationObservation))) s.heap).1⟩

theorem project_next {body certificate invariants layout held s u event}
    (wf : @EvolutionTrust.WellFormed body certificate invariants layout (project s))
    (step : EvolutionTrust.Step certificate invariants layout held (project s) event u) :
    project (next s event u) = u := by
  have memory := (running_memory wf step).1
  change u.running.system.world.machine.heap =
    (execute (commandOf (event.bind operationObservation)) (s.format.decode s.heap)).1 at memory
  have direct := (direct_memory s.format (commandOf (event.bind operationObservation)) s.heap).1
  change assemble (metadata u) (s.format.decode (execute (relocate s.format (commandOf (event.bind operationObservation))) s.heap).1) = u
  rw [direct, ← memory]
  exact assemble_metadata u

theorem action_result {body certificate invariants layout held s u thread scope entry provider command result}
    (wf : @EvolutionTrust.WellFormed body certificate invariants layout (project s))
    (step : EvolutionTrust.Step certificate invariants layout held (project s)
      (some (.operation (.action thread scope entry provider command result))) u) :
    result = (execute (relocate s.format command) s.heap).2 := by
  have observed := (running_memory wf step).2
  change result = (execute command (s.format.decode s.heap)).2 at observed
  exact observed.trans (direct_memory s.format command s.heap).2.symm

/-- Epochs install relocated code with the transferred heap at a global
operation boundary. Private writes are internal implementation fields, not
erased ordinary operation events. Both are direct physical state changes. -/
inductive Step {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat) (held : List RollbackCapability) :
    World → Option RunningObservation → World → Prop where
  | running (s : World) (event : Option RunningObservation) (u : EvolutionTrust.World)
      (actual : EvolutionTrust.Step certificate invariants layout held (project s) event u) :
      Step certificate invariants layout held s event (next s event u)
  | epoch (s : World) (format : Format) (quiet : ∀ thread, s.metadata.threads thread = none) :
      Step certificate invariants layout held s none (migrate s format)
  | privateWrite (s : World) (address value : Nat) (unmapped : s.format.logical address = none) :
      Step certificate invariants layout held s none { s with heap := put s.heap address value }

theorem simulation {body certificate invariants layout held s u event}
    (wf : @EvolutionTrust.WellFormed body certificate invariants layout (project s))
    (step : Step certificate invariants layout held s event u) :
    EvolutionTrust.Step certificate invariants layout held (project s) event (project u) := by
  cases step with
  | running event u actual => simpa [project_next wf actual] using actual
  | epoch format quiet =>
    rw [migration_preserves_state]
    exact .running _ _ none (EvolutionTrust.idle wf.running) rfl rfl
  | privateWrite address value unmapped =>
    have same : project { s with heap := put s.heap address value } = project s := by
      simp [project, private_write s.format s.heap address value unmapped]
    rw [same]
    exact .running _ _ none (EvolutionTrust.idle wf.running) rfl rfl

theorem history {body certificate invariants layout held s u trace}
    (wf : @EvolutionTrust.WellFormed body certificate invariants layout (project s))
    (run : Execution (Step certificate invariants layout held) s trace u) :
    EvolutionTrust.WellFormed certificate invariants layout (project u) ∧
    Execution (EvolutionTrust.Step certificate invariants layout held) (project s) trace (project u) := by
  induction run with
  | nil => exact ⟨wf, .nil _⟩
  | cons first rest ih =>
    have actual := simulation wf first
    obtain ⟨final, projected⟩ := ih (EvolutionTrust.preservation wf actual)
    exact ⟨final, .cons actual projected⟩

/-- Every accepted logical continuation has a direct physical realization.
The representation proof preserves enabled behavior as well as traces. -/
theorem realize_history {body certificate invariants layout held before after trace}
    (wf : @EvolutionTrust.WellFormed body certificate invariants layout before)
    (run : Execution (EvolutionTrust.Step certificate invariants layout held) before trace after)
    (s : World) (same : project s = before) :
    ∃ u, Execution (Step certificate invariants layout held) s trace u ∧
      project u = after ∧ u.format = s.format := by
  induction run generalizing s with
  | nil => exact ⟨s, .nil _, same, rfl⟩
  | @cons before mid after event trace first rest ih =>
    have formed : EvolutionTrust.WellFormed certificate invariants layout (project s) := by rw [same]; exact wf
    have actual : EvolutionTrust.Step certificate invariants layout held (project s) event mid := by rw [same]; exact first
    obtain ⟨u, tail, final, format⟩ := ih (EvolutionTrust.preservation wf first)
      (next s event mid) (project_next formed actual)
    exact ⟨u, .cons (.running s event mid actual) tail, final, format⟩

theorem migration_future {body certificate invariants layout held s after trace}
    (wf : @EvolutionTrust.WellFormed body certificate invariants layout (project s))
    (run : Execution (EvolutionTrust.Step certificate invariants layout held) (project s) trace after)
    (format : Format) :
    ∃ u, Execution (Step certificate invariants layout held) (migrate s format) trace u ∧
      project u = after ∧ u.format = format := by
  exact realize_history wf run (migrate s format) (migration_preserves_state s format)

theorem composition {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat) (held : List RollbackCapability)
    {s u : World} {trace : List RunningObservation}
    (wf : EvolutionTrust.WellFormed certificate invariants layout (project s))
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

theorem infinite_composition {body : Body} (certificate : ScopeCertificate body)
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

end Replacement.EvolutionMemory
