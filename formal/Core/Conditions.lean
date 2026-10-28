import Core.Consistency

namespace Replacement

/-- Command independence includes returned values, not just final memory. -/
def Independent (c d : Command) : Prop := ∀ h,
  (execute d (execute c h).1).1 = (execute c (execute d h).1).1 ∧
  (execute c (execute d h).1).2 = (execute c h).2 ∧
  (execute d (execute c h).1).2 = (execute d h).2

/-- These are proof obligations over code/effect summaries. They are NOT
runtime permission tests. The full memory-compatibility contract is stronger
than the version-consistency theorem, which preserves the interleaving. -/
structure StaticConditions (body : Body) where
  owns : Provider → Entry → Address → Prop
  coRuns : Provider → Provider → Prop
  writeAuthority : ∀ p e l a v r n, body p e l (.write a v) r n → owns p e a
  sharedEffects : ∀ p q e f l m c d r s n k,
    coRuns p q → p ≠ q → body p e l c r n → body q f m d s k → Independent c d

/-- Each declared entry resolves to a resident version. -/
def Provided (s : State) (sc : Scope) (entries : List Entry) : Prop :=
  ∀ e ∈ entries, ∃ p, s.bindings ⟨sc, e⟩ = some p ∧ s.resident p

/-- Dependency resolution captured when preparation began remains current. -/
def ResolutionMatches (tx : Transaction) (b : Bindings) : Prop :=
  ∀ e ∈ tx.dependencies, b ⟨tx.scope, e⟩ = tx.captured ⟨tx.scope, e⟩ ∧
    tx.captured ⟨tx.scope, e⟩ ≠ none

/-- Publication changes no entry that a currently executing operation may use.
This is a switch-time obligation, discharged by boundaries/stack quiescence. -/
def Quiescent (s : State) (patch : Patch) : Prop :=
  ∀ t o, s.threads t = some o → ∀ e ∈ o.entries,
    ¬ touches patch ⟨o.scope, e⟩

/-- An extant object's bindings are immutable. New/freed object lifetimes
are outside this core fragment; layout extension is stated separately. -/
def ObjectBound (patch : Patch) : Prop :=
  ∀ e ∈ patch, ∀ id, e.key.scope ≠ .object id

def Scoped (tx : Transaction) : Prop :=
  ∀ e ∈ tx.writes, e.key.scope = tx.scope

/-- No code is reclaimed while a published entry or in-flight snapshot refers
to it. Thread snapshots are ghost descriptions of stacks, not counters. -/
def Unreferenced (s : State) (p : Provider) : Prop :=
  (∀ k, s.bindings k ≠ some p) ∧
  (∀ t o, s.threads t = some o → ∀ e ∈ o.entries,
    o.snapshot ⟨o.scope, e⟩ ≠ some p)

/-- Key invariant to be PROVED preserved, rather than assumed at every step. -/
def WellFormed (s : State) : Prop :=
  (∀ k p, s.bindings k = some p → s.resident p) ∧
  (∀ t o, s.threads t = some o → ∀ e ∈ o.entries,
    o.snapshot ⟨o.scope, e⟩ = s.bindings ⟨o.scope, e⟩)

inductive AdmissibleStep (body : Body) : State → Option Event → State → Prop where
  | begin (s : State) (t : ThreadId) (sc : Scope) (kind : Boundary)
      (entries : List Entry) (idle : s.threads t = none)
      (ready : Provided s sc entries) :
      AdmissibleStep body s (some (.begin t sc kind))
        { s with threads := put s.threads t (some ⟨sc, kind, entries, s.bindings, 0⟩) }
  | action (s : State) (t : ThreadId) (o : Operation) (e : Entry)
      (p : Provider) (c : Command) (next : Nat)
      (active : s.threads t = some o) (declared : e ∈ o.entries)
      (bound : s.bindings ⟨o.scope, e⟩ = some p)
      (run : body p e o.localState c (execute c s.heap).2 next) :
      AdmissibleStep body s
        (some (.action t o.scope e p c (execute c s.heap).2))
        { s with heap := (execute c s.heap).1, threads := put s.threads t (some { o with localState := next }) }
  | finish (s : State) (t : ThreadId) (o : Operation)
      (active : s.threads t = some o) :
      AdmissibleStep body s (some (.finish t o.scope))
        { s with threads := put s.threads t none }
  | publish (s : State) (tx : Transaction)
      (scopeOk : Scoped tx) (objects : ObjectBound tx.writes)
      (quiet : Quiescent s tx.writes) (coherent : ResolutionMatches tx s.bindings)
      (resident : ∀ k p, applyPatch tx.writes s.bindings k = some p → s.resident p) :
      AdmissibleStep body s none { s with bindings := applyPatch tx.writes s.bindings }
  | load (s : State) (p : Provider) :
      AdmissibleStep body s none { s with resident := fun q => s.resident q ∨ q = p }
  | retire (s : State) (p : Provider) (quiet : Unreferenced s p) :
      AdmissibleStep body s none { s with resident := fun q => s.resident q ∧ q ≠ p }

end Replacement

namespace Replacement

def CompatibleState {body : Body} (checks : StaticConditions body) (s : State) : Prop :=
  ∀ k l p q, s.bindings k = some p → s.bindings l = some q →
    p = q ∨ checks.coRuns p q

/-- An admitted program supplies static effect certificates and admissible
switches. These propositions live in the proof, not in execute. -/
def CheckedStep {body : Body} (checks : StaticConditions body)
    (s : State) (a : Option Event) (u : State) : Prop :=
  AdmissibleStep body s a u ∧ CompatibleState checks s ∧ CompatibleState checks u

end Replacement
