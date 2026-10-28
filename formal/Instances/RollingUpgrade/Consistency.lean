import Instances.RollingUpgrade.Model

namespace Replacement.Rolling.Versioned

/-- Response histories retain node identity and the producing code version,
including the version field carried by the native TCP example's replies. -/
structure Packet where
  node : Nat
  version : Nat
  observation : Observation
  deriving DecidableEq

def resolve (mode : Mode) (s : Cluster) (node : Nat) : Option Nat :=
  match mode with
  | .live => some (s.selection node)
  | .fixed => s.active node

/-- The live machine selects current code. The reference machine uses the
request's captured code identity. No equality of these views is a step premise. -/
inductive Step (mode : Mode) : Cluster → Option Packet → Cluster → Prop where
  | begin (s : Cluster) (node : Nat) (idle : s.active node = none) :
      Step mode s none { s with active := put s.active node (some (s.selection node)) }
  | action (s : Cluster) (node version : Nat) (event : Option Observation) (next : Network)
      (busy : s.active node ≠ none) (bound : resolve mode s node = some version)
      (supported : protocol.live ⟨9, version⟩) (actual : ProtocolStep s.data event next) :
      Step mode s (event.map (fun observation => ⟨node, version, observation⟩)) { s with data := next }
  | finish (s : Cluster) (node : Nat) : Step mode s none { s with active := put s.active node none }
  | replace (s : Cluster) (node version : Nat) (idle : s.active node = none)
      (supported : version = 1 ∨ version = 2) :
      Step mode s none { s with selection := put s.selection node version }

theorem captured_is_current (s : Cluster) (fixed : FixedRequests s) (node version : Nat)
    (busy : s.active node ≠ none) (bound : resolve .live s node = some version) :
    resolve .fixed s node = some version := by
  cases active : s.active node with
  | none => exact False.elim (busy active)
  | some captured =>
    have selected : s.selection node = version := Option.some.inj bound
    have equal := (fixed node captured active).trans selected
    simpa [resolve, equal] using active

/-- Initial coherence and drained replacement derive the reference view;
ordinary actions do not perform a version/snapshot comparison. -/
theorem reference_step {s u event} (fixed : FixedRequests s) (step : Step .live s event u) :
    Step .fixed s event u := by
  cases step with
  | begin node idle => exact .begin s node idle
  | action node version event next busy bound supported actual =>
    exact .action s node version event next busy (captured_is_current s fixed node version busy bound) supported actual
  | finish node => exact .finish s node
  | replace node version idle supported => exact .replace s node version idle supported

theorem preservation {s u event} (fixed : FixedRequests s) (accepted : Accepts s.data)
    (step : Step .live s event u) : FixedRequests u ∧ Accepts u.data := by
  cases step with
  | begin node idle => exact rolling_preservation fixed accepted (.begin s node idle)
  | action node version event next busy bound supported actual =>
    have captured := captured_is_current s fixed node version busy bound
    exact rolling_preservation fixed accepted (.action s node version event next captured supported actual)
  | finish node => exact rolling_preservation fixed accepted (.finish s node)
  | replace node version idle supported => exact rolling_preservation fixed accepted (.replace s node version idle supported)

/-- Exact node/version/response traces, including an arbitrary sequence of
rolling replacements and returns, witness fixed-version request execution. -/
theorem versioned_trace_equivalence {s u trace} (fixed : FixedRequests s) (accepted : Accepts s.data)
    (run : Execution (Step .live) s trace u) :
    Execution (Step .fixed) s trace u ∧ FixedRequests u ∧ Accepts u.data := by
  induction run with
  | nil => exact ⟨.nil _, fixed, accepted⟩
  | cons first rest ih =>
    obtain ⟨nextFixed, nextAccepted⟩ := preservation fixed accepted first
    obtain ⟨history, finalFixed, finalAccepted⟩ := ih nextFixed nextAccepted
    exact ⟨.cons (reference_step fixed first) history, finalFixed, finalAccepted⟩

theorem infinite_versioned_consistency (states : Nat → Cluster) (labels : Nat → Option Packet)
    (fixed : FixedRequests (states 0)) (accepted : Accepts (states 0).data)
    (run : Run (Step .live) states labels) :
    Run (Step .fixed) states labels ∧ (∀ n, FixedRequests (states n) ∧ Accepts (states n).data) := by
  have valid : ∀ n, FixedRequests (states n) ∧ Accepts (states n).data := by
    intro n
    induction n with
    | zero => exact ⟨fixed, accepted⟩
    | succ n ih => exact preservation ih.1 ih.2 (run n)
  exact ⟨fun n => reference_step (valid n).1 (run n), valid⟩

end Replacement.Rolling.Versioned
