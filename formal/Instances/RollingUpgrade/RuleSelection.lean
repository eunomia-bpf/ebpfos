import Core.RuleSelection
import Instances.RollingUpgrade.Model

namespace Replacement.Rolling.Rules
open RuleSelection

structure Context where
  node : Nat
  tenant : Nat
  sample : Nat

/-- Routing is a rule over each root request, not a permanent version
attachment to a node. A forwarded continuation carries its resolved choice. -/
def rule (context : Context) : Choice :=
  ⟨.policy context.tenant, fun _ => some ⟨9, if context.sample % 2 = 0 then 1 else 2⟩⟩

def behavior : Behavior Network (Option Observation) :=
  fun provider _entry localState before observation after next =>
    protocol.live provider ∧ ProtocolStep before observation after ∧ next = localState + 1

theorem accepted_step {mode s u event}
    (accepted : Accepts s.resource) (actual : @RuleSelection.Step Context Network (Option Observation) behavior mode s event u) :
    Accepts u.resource := by
  cases actual with
  | action thread task innerContext entry provider observation resource next active selected run =>
    exact protocol_preserves accepted run.2.1
  | resolve | invalidate | update | begin | enqueue | resume | cancel | finish | load | retire => exact accepted

/-- Root-request versions, queued continuations and acknowledged durable state
share one history. Resource transitions remain storage/messages, not RAM. -/
theorem histories {s u : RuleSelection.State Context Network} {trace}
    (wf : RuleSelection.WellFormed s) (accepted : Accepts s.resource)
    (run : Execution (RuleSelection.Step behavior .live) s trace u) :
    RuleSelection.WellFormed u ∧ Accepts u.resource ∧
      Execution (RuleSelection.Step behavior .fixed) s trace u := by
  have durable : Accepts u.resource := by
    induction run with
    | nil => exact accepted
    | cons first rest ih => exact ih (RuleSelection.preservation wf first) (accepted_step accepted first)
  exact ⟨(RuleSelection.consistency wf run).1, durable, (RuleSelection.consistency wf run).2⟩

end Replacement.Rolling.Rules
