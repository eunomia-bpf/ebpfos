import Core.EvolutionRetention
import Core.LocalTrust
import Core.Transfer

namespace Replacement.EvolutionTrust

/-- Tier annotations are proof metadata. Promotion changes no running memory,
binding, operation, object, reference, dependency lease or controller request. -/
structure World where
  running : Evolution.Machine
  tier : Provider → TrustTier

structure WellFormed {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat) (s : World) : Prop where
  running : Evolution.WellFormed certificate invariants layout s.running
  evidence : LocalTrust.Evidence body invariants s.tier (LocalTrust.Relevant s.running.admitted)

/-- Initial semantic certificates come from separately stated checked proofs
and remaining native/trusted assumptions, not a whole-system safety premise. -/
theorem initial_world {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat) (s : World)
    (system : Objects.SystemWellFormed s.running.system) (calls : Objects.CallsLive s.running.system.world)
    (types : Objects.LayoutsValid layout s.running.system.world)
    (scope : ScopeAdmitted certificate s.running.system.world.machine)
    (published : ∀ key provider, s.running.system.world.machine.bindings key = some provider → s.running.admitted provider)
    (accepted : allRepresentations s.running.admitted invariants s.running.system.world.machine.heap)
    (evidence : LocalTrust.Evidence body invariants s.tier (LocalTrust.Relevant s.running.admitted)) :
    WellFormed certificate invariants layout s :=
  ⟨⟨system, calls, types, scope, published, accepted, LocalTrust.mixed_certificates evidence⟩, evidence⟩

inductive Step {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat)
    (held : List RollbackCapability) : World → Option RunningObservation → World → Prop where
  | running (s u : World) (event : Option RunningObservation)
      (actual : Evolution.RetainedStep certificate invariants layout held s.running event u.running)
      (members : u.running.admitted = s.running.admitted) (tiers : u.tier = s.tier) :
      Step certificate invariants layout held s event u
  | admit (s : World) (provider : Provider)
      (new : LocalTrust.Evidence body invariants s.tier (LocalTrust.Added s.running.admitted provider))
      (accepted : invariants provider s.running.system.world.machine.heap) :
      Step certificate invariants layout held s none { s with running := Evolution.load s.running provider }
  | promote (s : World) (provider : Provider)
      (newProofs : ∀ obligation, LocalTrust.Relevant s.running.admitted obligation →
        LocalTrust.Checked (LocalTrust.promote s.tier provider) obligation →
        ¬ LocalTrust.Checked s.tier obligation → LocalTrust.Holds body invariants obligation)
      (remaining : ∀ obligation, LocalTrust.Relevant s.running.admitted obligation →
        ¬ LocalTrust.Checked (LocalTrust.promote s.tier provider) obligation →
        LocalTrust.Holds body invariants obligation) :
      Step certificate invariants layout held s none { s with tier := LocalTrust.promote s.tier provider }

private theorem idle {body certificate invariants layout held s}
    (wf : @Evolution.WellFormed body certificate invariants layout s) :
    Evolution.RetainedStep certificate invariants layout held s none s := by
  refine ⟨Evolution.Step.operate s s none ?_ rfl rfl [] ?_ rfl ?_ wf.scope wf.published, .keep _⟩
  · exact .world _ _ none (Objects.stutter body s.system.world wf.system.1) (Or.inl rfl)
  · intro edit member; cases member
  · intro id descriptor present absent
    rw [absent] at present
    contradiction

theorem actual_step {body certificate invariants layout held s u event}
    (wf : @WellFormed body certificate invariants layout s)
    (step : Step certificate invariants layout held s event u) :
    Evolution.RetainedStep certificate invariants layout held s.running event u.running := by
  cases step with
  | running u event actual members tiers => exact actual
  | admit provider new accepted =>
    have certificates := LocalTrust.extend_certificates provider wf.running.certificates new
    exact ⟨.admit s.running provider (certificates.own provider (Or.inr rfl))
      (fun p member different => certificates.peers p provider (Or.inl member) (Or.inr rfl) different) accepted,
      .load _ provider⟩
  | promote provider newProofs remaining => exact idle wf.running

theorem preservation {body certificate invariants layout held s u event}
    (wf : @WellFormed body certificate invariants layout s)
    (step : Step certificate invariants layout held s event u) :
    WellFormed certificate invariants layout u := by
  have actual := actual_step wf step
  refine ⟨Evolution.preservation wf.running actual.actual, ?_⟩
  cases step with
  | running u event actual members tiers => simpa [members, tiers] using wf.evidence
  | admit provider new accepted => exact LocalTrust.extend_evidence provider wf.evidence new
  | promote provider newProofs remaining => exact LocalTrust.promotion provider wf.evidence.proved newProofs remaining

/-- A mixed-trust history projects to actual execution of the same evolving
machine. Reclassification stutters; it inserts no call-path work. -/
theorem history {body certificate invariants layout held s u trace}
    (wf : @WellFormed body certificate invariants layout s)
    (run : Execution (Step certificate invariants layout held) s trace u) :
    WellFormed certificate invariants layout u ∧
    Execution (Evolution.RetainedStep certificate invariants layout held) s.running trace u.running := by
  induction run with
  | nil => exact ⟨wf, .nil _⟩
  | cons first rest ih =>
    obtain ⟨final, projected⟩ := ih (preservation wf first)
    exact ⟨final, .cons (actual_step wf first) projected⟩

/-- Finite histories keep all joined running-system conclusions after growing
families and promotions, under exactly the declared local tier evidence. -/
theorem composition {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat) (held : List RollbackCapability)
    {s u : World} {trace : List RunningObservation}
    (wf : WellFormed certificate invariants layout s)
    (run : Execution (Step certificate invariants layout held) s trace u) :
    WellFormed certificate invariants layout u ∧
    Execution (Replacement.Step body .fixed) s.running.system.world.machine
      (trace.filterMap operationObservation) u.running.system.world.machine ∧
    Execution Evolution.AtomicStep (Evolution.atomic s.running) (trace.filterMap switchObservation) (Evolution.atomic u.running) ∧
    ∀ scope, Execution (IsolatedStep body certificate.regions scope)
      (scopeView certificate.regions scope s.running.system.world.machine)
      ((trace.filterMap operationObservation).filter (fun event => eventScope event == scope))
      (scopeView certificate.regions scope u.running.system.world.machine) := by
  obtain ⟨final, actual⟩ := history wf run
  have joined := Evolution.composition certificate invariants layout wf.running
    (execution_weaken (fun _ _ _ step => step.actual) actual)
  exact ⟨final, joined.2⟩

theorem infinite_history {body certificate invariants layout held}
    (states : Nat → World) (labels : Nat → Option RunningObservation)
    (wf : @WellFormed body certificate invariants layout (states 0))
    (run : Run (Step certificate invariants layout held) states labels) :
    (∀ n, WellFormed certificate invariants layout (states n)) ∧
    Run (Evolution.RetainedStep certificate invariants layout held) (fun n => (states n).running) labels := by
  have formed : ∀ n, WellFormed certificate invariants layout (states n) := by
    intro n
    induction n with
    | zero => exact wf
    | succ n ih => exact preservation ih (run n)
  exact ⟨formed, fun n => actual_step (formed n) (run n)⟩

theorem checked_after {body certificate invariants layout held s u event}
    (step : @Step body certificate invariants layout held s event u)
    (obligation : LocalTrust.Obligation) (checked : LocalTrust.Checked s.tier obligation) :
    LocalTrust.Checked u.tier obligation := by
  cases step with
  | running u event actual members tiers => simpa [tiers] using checked
  | admit => exact checked
  | promote provider => exact LocalTrust.checked_monotone s.tier provider obligation checked

/-- Admission may add obligations, but no previously checked obligation becomes
assumed again, even across arbitrary interleavings and later promotions. -/
theorem history_checked {body certificate invariants layout held s u trace}
    (run : Execution (@Step body certificate invariants layout held) s trace u)
    (obligation : LocalTrust.Obligation) (checked : LocalTrust.Checked s.tier obligation) :
    LocalTrust.Checked u.tier obligation := by
  induction run with
  | nil => exact checked
  | cons first rest ih => exact ih (checked_after first obligation checked)

theorem infinite_composition {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat) (held : List RollbackCapability)
    (states : Nat → World) (labels : Nat → Option RunningObservation)
    (wf : WellFormed certificate invariants layout (states 0))
    (run : Run (Step certificate invariants layout held) states labels) :
    (∀ n, WellFormed certificate invariants layout (states n)) ∧
    InfiniteVersionConsistent body (fun n => (states n).running.system.world.machine)
      (fun n => (labels n).bind operationObservation) ∧
    Run Evolution.AtomicStep (fun n => Evolution.atomic (states n).running) (fun n => (labels n).bind switchObservation) ∧
    ∀ scope, Run (IsolatedStep body certificate.regions scope)
      (fun n => scopeView certificate.regions scope (states n).running.system.world.machine)
      (fun n => scopeLabel scope ((labels n).bind operationObservation)) := by
  obtain ⟨formed, actual⟩ := infinite_history states labels wf run
  have joined := Evolution.infinite_composition certificate invariants layout (fun n => (states n).running) labels
    wf.running (fun n => (actual n).actual)
  exact ⟨formed, joined.2⟩

/-- The joined endpoint is conditional on an actual execution bridge. A tier
label or successful verifier load does not establish that bridge. -/
theorem verified_end_to_end {Machine : Type} {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat) (held : List RollbackCapability)
    (machineStep : Machine → Option RunningObservation → Machine → Prop)
    (bridge : ExecutionBridge machineStep (Step certificate invariants layout held))
    {s u : Machine} {trace : List RunningObservation} (safe : bridge.memorySafe s)
    (wf : WellFormed certificate invariants layout (bridge.decode s))
    (run : Execution machineStep s trace u) :
    bridge.memorySafe u ∧ WellFormed certificate invariants layout (bridge.decode u) ∧
    Execution (Replacement.Step body .fixed) (bridge.decode s).running.system.world.machine
      (trace.filterMap operationObservation) (bridge.decode u).running.system.world.machine ∧
    Execution Evolution.AtomicStep (Evolution.atomic (bridge.decode s).running)
      (trace.filterMap switchObservation) (Evolution.atomic (bridge.decode u).running) ∧
    ∀ scope, Execution (IsolatedStep body certificate.regions scope)
      (scopeView certificate.regions scope (bridge.decode s).running.system.world.machine)
      ((trace.filterMap operationObservation).filter (fun event => eventScope event == scope))
      (scopeView certificate.regions scope (bridge.decode u).running.system.world.machine) := by
  obtain ⟨model, finalSafe⟩ := bridge_execution bridge safe run
  exact ⟨finalSafe, composition certificate invariants layout held wf model⟩

end Replacement.EvolutionTrust
