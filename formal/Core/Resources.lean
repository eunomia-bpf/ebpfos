import Core.TwoVersion

namespace Replacement

/-- The local-to-global argument needs an effect relation, not physical
shared memory. Resources can include durable storage and queued messages. -/
structure ResourceSystem (Resource Observation : Type) where
  live : Provider → Prop
  behavior : Provider → Resource → Option Observation → Resource → Prop
  invariant : Provider → Resource → Prop

structure ResourceLocalCertificates {Resource Observation : Type}
    (system : ResourceSystem Resource Observation) where
  own : ∀ p, system.live p → ∀ s event u,
    system.invariant p s → system.behavior p s event u → system.invariant p u
  peer : ∀ p q, system.live p → system.live q → p ≠ q → ∀ s event u,
    system.invariant p s → system.invariant q s → system.behavior p s event u → system.invariant q u

def ResourceStep {Resource Observation : Type} (system : ResourceSystem Resource Observation)
    (s : Resource) (event : Option Observation) (u : Resource) : Prop :=
  ∃ p, system.live p ∧ system.behavior p s event u

def ResourceAccepted {Resource Observation : Type} (system : ResourceSystem Resource Observation)
    (s : Resource) : Prop := ∀ p, system.live p → system.invariant p s

theorem resource_step_preserves {Resource Observation : Type}
    (system : ResourceSystem Resource Observation) (certificates : ResourceLocalCertificates system)
    {s u : Resource} {event : Option Observation} (initial : ResourceAccepted system s)
    (step : ResourceStep system s event u) : ResourceAccepted system u := by
  obtain ⟨p, live, action⟩ := step
  intro q hq
  by_cases same : p = q
  · subst q
    exact certificates.own p live s event u (initial p live) action
  · exact certificates.peer p q live hq same s event u (initial p live) (initial q hq) action

/-- Arbitrary interleavings of admitted versions preserve every live version's
representation, with message/storage observations retained in the trace. -/
theorem resource_composition {Resource Observation : Type}
    (system : ResourceSystem Resource Observation) (certificates : ResourceLocalCertificates system)
    {s u : Resource} {trace : List Observation} (initial : ResourceAccepted system s)
    (run : Execution (ResourceStep system) s trace u) : ResourceAccepted system u := by
  induction run with
  | nil => exact initial
  | cons step rest ih => exact ih (resource_step_preserves system certificates initial step)

/-- The direct-memory model is one concrete resource interpretation. -/
def memoryResource (body : Body) (members : Provider → Prop) (invariants : RepresentationInvariants) :
    ResourceSystem Heap (Command × Nat) where
  live := members
  invariant := invariants
  behavior := fun p h observation next => ∃ e l c result state,
    observation = some (c, result) ∧ body p e l c result state ∧ execute c h = (next, result)

theorem memory_resource_certificates {body : Body} {members : Provider → Prop}
    {invariants : RepresentationInvariants} (certificates : LocalCertificates body invariants members) :
    ResourceLocalCertificates (memoryResource body members invariants) := by
  constructor
  · intro p live s event u valid action
    obtain ⟨e, l, c, result, state, observation, run, executed⟩ := action
    have heap := congrArg Prod.fst executed
    have accepted := certificates.own p live e l c result state s run valid
    simpa [heap] using accepted
  · intro p q live hq different s event u vp vq action
    obtain ⟨e, l, c, result, state, observation, run, executed⟩ := action
    have heap := congrArg Prod.fst executed
    have accepted := (certificates.peers p q live hq different).oldPreservesNew e l c result state s run vp vq
    simpa [heap] using accepted

end Replacement
