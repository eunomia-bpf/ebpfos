import Replacement.Calculus

namespace Replacement

/-- All ordinary observations are retained, including read results, writes,
provider identity, scope and operation boundaries. Link preparation is silent.
This deliberately does not claim serializability of different operations. -/
def TraceEquivalent (left right : List Event) : Prop := left = right

def ReferenceExecution (body : Body) (initial : State) (trace : List Event) : Prop :=
  ∃ final, Execution (Step body .fixed) initial trace final

/-- Every operation in the witnessing execution uses the configuration captured
at its boundary, for its own scope, even across many interleaved memory steps. -/
def VersionConsistent (body : Body) (initial : State) (trace : List Event) : Prop :=
  ∃ referenceTrace, ReferenceExecution body initial referenceTrace ∧
    TraceEquivalent trace referenceTrace

/-- Prefix-closed safety also has an infinite-run reading: the SAME sequence
of states and labels is a run of the fixed-configuration machine. -/
def Run {S E : Type} (step : S → Option E → S → Prop)
    (states : Nat → S) (labels : Nat → Option E) : Prop :=
  ∀ n, step (states n) (labels n) (states (n + 1))

def InfiniteVersionConsistent (body : Body) (states : Nat → State)
    (labels : Nat → Option Event) : Prop := Run (Step body .fixed) states labels

end Replacement
