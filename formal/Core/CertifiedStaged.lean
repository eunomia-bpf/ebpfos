import Core.Staged
import Core.TwoVersion

namespace Replacement

def CertifiedStagedStep {body : Body} (cert : ScopeCertificate body) (env : Envelope)
    (s : StagedSystem) (a : Option RunningObservation) (u : StagedSystem) : Prop :=
  StagedStep body s a u ∧
  ScopeAdmitted cert s.system.machine ∧ ScopeAdmitted cert u.system.machine ∧
  (∀ k p, s.system.machine.bindings k = some p → env.members p) ∧
  (∀ k p, u.system.machine.bindings k = some p → env.members p)

theorem staged_certified_execution {body : Body} (cert : ScopeCertificate body) (env : Envelope)
    {s u : StagedSystem} {trace : List RunningObservation}
    (wf : SystemWellFormed s.system) (run : Execution (CertifiedStagedStep cert env) s trace u) :
    Execution (CertifiedRunningStep cert env) s.system.machine
      (trace.filterMap operationObservation) u.system.machine := by
  induction run with
  | nil => exact .nil _
  | @cons s mid u a trace step rest ih =>
    obtain ⟨actual, _, next⟩ := staged_step_projections wf step.1
    have tail := ih next
    have h : CertifiedRunningStep cert env s.system.machine (a.bind operationObservation) mid.system.machine :=
      ⟨⟨actual, step.2.1, step.2.2.1⟩, ⟨actual, step.2.2.2.1, step.2.2.2.2⟩⟩
    have all := Execution.cons h tail
    cases a with
    | none => simpa using all
    | some event => cases event <;> simpa [operationObservation] using all

/-- The whole running system, not an independent copy of its switch table:
local pairs compose to operation consistency, scoped traces, representation
invariants and an atomic switch history, with dependency leases preserved. -/
theorem local_staged_composition {body : Body} (cert : ScopeCertificate body)
    (invariants : RepresentationInvariants) (members : Provider → Prop)
    (certificates : LocalCertificates body invariants members)
    {s u : StagedSystem} {trace : List RunningObservation}
    (wf : SystemWellFormed s.system) (valid : allRepresentations members invariants s.system.machine.heap)
    (run : Execution (CertifiedStagedStep cert (representationEnvelope members invariants)) s trace u) :
    Execution AtomicStep (atomicView s.switches) (trace.filterMap switchObservation) (atomicView u.switches) ∧
    VersionConsistent body s.system.machine (trace.filterMap operationObservation) ∧
    allRepresentations members invariants u.system.machine.heap ∧ SystemWellFormed u.system ∧
    ∀ sc, Execution (IsolatedStep body cert.regions sc) (scopeView cert.regions sc s.system.machine)
      ((trace.filterMap operationObservation).filter (fun e => eventScope e == sc))
      (scopeView cert.regions sc u.system.machine) := by
  have raw := execution_weaken (fun _ _ _ h => h.1) run
  have staged := staged_running_guarantees wf raw
  have certified := staged_certified_execution cert _ wf run
  have guarantees := two_version_composition cert invariants members certificates wf.1 valid certified
  exact ⟨staged.2.1, guarantees.1, guarantees.2.1, staged.2.2, guarantees.2.2⟩

end Replacement

namespace Replacement

/-- The joined theorem also covers infinite mixed operation/switch histories.
Private preparations are stutters at the operation projection, and the exact
same state sequence supplies each scope's isolated execution. -/
theorem infinite_local_staged_composition {body : Body} (cert : ScopeCertificate body)
    (invariants : RepresentationInvariants) (members : Provider → Prop)
    (certificates : LocalCertificates body invariants members)
    (states : Nat → StagedSystem) (labels : Nat → Option RunningObservation)
    (wf : SystemWellFormed (states 0).system)
    (valid : allRepresentations members invariants (states 0).system.machine.heap)
    (run : Run (CertifiedStagedStep cert (representationEnvelope members invariants)) states labels) :
    Run AtomicStep (fun n => atomicView (states n).switches) (fun n => (labels n).bind switchObservation) ∧
    InfiniteVersionConsistent body (fun n => (states n).system.machine)
      (fun n => (labels n).bind operationObservation) ∧
    (∀ n, allRepresentations members invariants (states n).system.machine.heap) ∧
    ∀ sc, Run (IsolatedStep body cert.regions sc)
      (fun n => scopeView cert.regions sc (states n).system.machine)
      (fun n => scopeLabel sc ((labels n).bind operationObservation)) := by
  have formed : ∀ n, SystemWellFormed (states n).system := by
    intro n
    induction n with
    | zero => exact wf
    | succ n ih => exact (staged_step_projections ih (run n).1).2.2
  have projected : Run (CertifiedRunningStep cert (representationEnvelope members invariants))
      (fun n => (states n).system.machine) (fun n => (labels n).bind operationObservation) := by
    intro n
    have actual := (staged_step_projections (formed n) (run n).1).1
    exact ⟨⟨actual, (run n).2.1, (run n).2.2.1⟩,
      ⟨actual, (run n).2.2.2.1, (run n).2.2.2.2⟩⟩
  have combined := infinite_two_version_composition cert invariants members certificates _ _ wf.1 valid projected
  exact ⟨fun n => (staged_step_projections (formed n) (run n).1).2.1,
    combined.1, combined.2.1, combined.2.2⟩

end Replacement
