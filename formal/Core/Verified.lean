import Core.Composition
import Core.Transfer

namespace Replacement

/-- The conditional endpoint for actual executing code: a verified compiler /
verifier bridge discharges step simulation and memory safety; explicitly
assumed trusted/native contracts provide the remaining rely conditions. -/
theorem verified_tier_end_to_end {Machine : Type} {body : Body}
    (cert : ScopeCertificate body) (env : Envelope) (evidence : MixedEvidence body env)
    (machineStep : Machine → Option Event → Machine → Prop)
    (bridge : ExecutionBridge machineStep (CertifiedRunningStep cert env))
    {s u : Machine} {trace : List Event} (safe : bridge.memorySafe s)
    (wf : WellFormed (bridge.decode s)) (valid : env.invariant (bridge.decode s).heap)
    (run : Execution machineStep s trace u) :
    bridge.memorySafe u ∧ VersionConsistent body (bridge.decode s) trace ∧
      env.invariant (bridge.decode u).heap ∧
      ∀ sc, Execution (IsolatedStep body cert.regions sc) (scopeView cert.regions sc (bridge.decode s))
        (trace.filter (fun e => eventScope e == sc)) (scopeView cert.regions sc (bridge.decode u)) := by
  have lifted := bridge_execution bridge safe run
  have guarantees := running_system_guarantees cert env evidence wf valid lifted.1
  exact ⟨lifted.2, guarantees.1, guarantees.2.1, guarantees.2.2⟩

end Replacement
