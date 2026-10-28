import Core

namespace Replacement.Rolling

/-- Durable storage and an idempotent outgoing reply log. Neither is a
process address: this instance uses the resource-parametric theorem. -/
structure Network where
  stored : Nat → Bool
  replies : Nat → Bool

inductive Observation where
  | stored (key : Nat)
  | acknowledged (key : Nat)
  deriving DecidableEq

inductive ProtocolStep : Network → Option Observation → Network → Prop where
  | store (s : Network) (key : Nat) :
      ProtocolStep s (some (.stored key)) { s with stored := put s.stored key true }
  | reply (s : Network) (key : Nat) (durable : s.stored key = true) :
      ProtocolStep s (some (.acknowledged key)) { s with replies := put s.replies key true }

def Accepts (s : Network) : Prop := ∀ key, s.replies key = true → s.stored key = true

/-- Both wire versions retain the same durable/reply contract. An upgrade
may change private implementation state without changing these effects. -/
def protocol : ResourceSystem Network Observation where
  live := fun p => p.component = 9 ∧ (p.version = 1 ∨ p.version = 2)
  behavior := fun _ => ProtocolStep
  invariant := fun _ => Accepts

theorem protocol_preserves {s u : Network} {event : Option Observation}
    (accepted : Accepts s) (step : ProtocolStep s event u) : Accepts u := by
  cases step with
  | store key =>
    intro k replied
    by_cases same : k = key
    · subst k; simp [put]
    · simpa [put, same] using accepted k replied
  | reply key durable =>
    intro k replied
    by_cases same : k = key
    · subst k; exact durable
    · exact accepted k (by simpa [put, same] using replied)

def certificates : ResourceLocalCertificates protocol where
  own := by intro p live s event u accepted step; exact protocol_preserves accepted step
  peer := by intro p q hp hq different s event u own peer step; exact protocol_preserves peer step

/-- Every interleaving of both wire versions is accepted by both readers. -/
theorem rolling_composition {s u : Network} {trace : List Observation}
    (initial : Accepts s) (run : Execution (ResourceStep protocol) s trace u) : Accepts u := by
  have result := resource_composition protocol certificates (fun _ _ => initial) run
  exact result ⟨9, 1⟩ ⟨rfl, Or.inl rfl⟩

/-- Direct durable writes commute, including repeated requests for one key. -/
theorem durable_writes_commute (s : Network) (a b : Nat) :
    put (put s.stored a true) b true = put (put s.stored b true) a true := by
  funext k
  by_cases ha : k = a <;> by_cases hb : k = b <;> simp [put, ha, hb]

structure Cluster where
  data : Network
  selection : Nat → Nat
  active : Nat → Option Nat

/-- A node keeps its wire version throughout one request. The active map is
history, not a run-time per-message version check. -/
def FixedRequests (s : Cluster) : Prop := ∀ node version,
  s.active node = some version → version = s.selection node

inductive RollingStep : Cluster → Option Observation → Cluster → Prop where
  | begin (s : Cluster) (node : Nat) (idle : s.active node = none) :
      RollingStep s none { s with active := put s.active node (some (s.selection node)) }
  | action (s : Cluster) (node version : Nat) (event : Option Observation) (next : Network)
      (active : s.active node = some version) (live : protocol.live ⟨9, version⟩)
      (actual : ProtocolStep s.data event next) :
      RollingStep s event { s with data := next }
  | finish (s : Cluster) (node : Nat) : RollingStep s none { s with active := put s.active node none }
  | replace (s : Cluster) (node version : Nat) (idle : s.active node = none)
      (supported : version = 1 ∨ version = 2) :
      RollingStep s none { s with selection := put s.selection node version }

theorem rolling_preservation {s u : Cluster} {event : Option Observation}
    (fixed : FixedRequests s) (accepted : Accepts s.data) (step : RollingStep s event u) :
    FixedRequests u ∧ Accepts u.data := by
  cases step with
  | begin node idle =>
    refine ⟨?_, accepted⟩
    intro n v active
    by_cases same : n = node
    · subst n; exact Option.some.inj (by simpa [put] using active) |>.symm
    · exact fixed n v (by simpa [put, same] using active)
  | action node version event next active live actual => exact ⟨fixed, protocol_preserves accepted actual⟩
  | finish node =>
    refine ⟨?_, accepted⟩
    intro n v active
    by_cases same : n = node
    · subst n; simp [put] at active
    · exact fixed n v (by simpa [put, same] using active)
  | replace node version idle supported =>
    refine ⟨?_, accepted⟩
    intro n v active
    have different : n ≠ node := by intro same; subst n; rw [idle] at active; contradiction
    simpa [put, different] using fixed n v active

/-- Node-local rolling changes and returns preserve request versions and the
old reader's data contract, for arbitrary histories and message order. -/
theorem rolling_history {s u : Cluster} {trace : List Observation}
    (fixed : FixedRequests s) (accepted : Accepts s.data)
    (run : Execution RollingStep s trace u) : FixedRequests u ∧ Accepts u.data := by
  induction run with
  | nil => exact ⟨fixed, accepted⟩
  | cons first rest ih =>
    have next := rolling_preservation fixed accepted first
    exact ih next.1 next.2

/-- Return to an installed old wire version at a request boundary. Storage
and already emitted replies are kept, not rolled back. -/
theorem rollback_available (s : Cluster) (node : Nat) (idle : s.active node = none) :
    RollingStep s none { s with selection := put s.selection node 1 } ∧
    ({ s with selection := put s.selection node 1 } : Cluster).data = s.data :=
  ⟨.replace s node 1 idle (Or.inl rfl), rfl⟩

/-- An incompatible writer that loses durable state violates the old reader's
contract as soon as an earlier acknowledgement exists. -/
theorem lost_acknowledgement_rejected :
    ¬ Accepts ⟨fun _ => false, fun key => key == 0⟩ := by
  intro valid
  have impossible := valid 0 rfl
  cases impossible

end Replacement.Rolling
