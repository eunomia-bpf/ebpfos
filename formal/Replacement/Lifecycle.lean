import Replacement.Recovery

namespace Replacement

inductive Phase where
  | preparing | active | unloading
  deriving DecidableEq

/-- A scope-local installation. Preparation has a fixed dependency snapshot;
its pending journal is private until atomic publication. -/
structure Lease where
  scope : Scope
  dependencies : List Entry
  view : Bindings
  phase : Phase
  pending : Patch

structure Registry where
  bindings : Bindings
  leases : Nat → Option Lease

def leaseTransaction (l : Lease) : Transaction :=
  ⟨l.scope, l.dependencies, l.view, l.pending⟩

def LeaseReady (l : Lease) (b : Bindings) : Prop :=
  ResolutionMatches (leaseTransaction l) b

def RegistryWellFormed (r : Registry) : Prop :=
  ∀ i l, r.leases i = some l → l.phase ≠ .preparing → LeaseReady l r.bindings

def DependentsGone (r : Registry) (patch : Patch) : Prop :=
  ∀ i l, r.leases i = some l → l.phase ≠ .preparing →
    ∀ e ∈ l.dependencies, ¬ touches patch ⟨l.scope, e⟩

inductive LinkEvent where
  | begin (id : Nat)
  | iterate (id : Nat)
  | activate (id : Nat)
  | leave (id : Nat)
  | remove (id : Nat)
  | abort (id : Nat)
  | publish
  deriving DecidableEq

/-- Explicit lifecycle rules. Prepared effects are a private journal: no
operation can observe a partially published multi-entry configuration. A
separate Episode theorem covers implementations that apply reversible effects
while preparing. This registry models dependency retention, not data rollback. -/
inductive RegistryStep : Registry → Option LinkEvent → Registry → Prop where
  | begin (r : Registry) (i : Nat) (sc : Scope) (deps : List Entry)
      (fresh : r.leases i = none)
      (ready : ∀ e ∈ deps, r.bindings ⟨sc, e⟩ ≠ none) :
      RegistryStep r (some (.begin i))
        { r with leases := put r.leases i (some ⟨sc, deps, r.bindings, .preparing, []⟩) }
  | iterate (r : Registry) (i : Nat) (l : Lease) (edit : Edit)
      (found : r.leases i = some l) (preparing : l.phase = .preparing)
      (coherent : LeaseReady l r.bindings) :
      RegistryStep r (some (.iterate i))
        { r with leases := put r.leases i (some { l with pending := l.pending ++ [edit] }) }
  | activate (r : Registry) (i : Nat) (l : Lease)
      (found : r.leases i = some l) (preparing : l.phase = .preparing)
      (coherent : LeaseReady l r.bindings) :
      RegistryStep r (some (.activate i))
        { r with leases := put r.leases i (some { l with phase := .active }) }
  | leave (r : Registry) (i : Nat) (l : Lease)
      (found : r.leases i = some l) (active : l.phase = .active) :
      RegistryStep r (some (.leave i))
        { r with leases := put r.leases i (some { l with phase := .unloading }) }
  | remove (r : Registry) (i : Nat) (l : Lease)
      (found : r.leases i = some l) (unloading : l.phase = .unloading) :
      RegistryStep r (some (.remove i)) { r with leases := put r.leases i none }
  | abort (r : Registry) (i : Nat) (l : Lease)
      (found : r.leases i = some l) (preparing : l.phase = .preparing) :
      RegistryStep r (some (.abort i)) { r with leases := put r.leases i none }
  | publish (r : Registry) (patch : Patch) (ordered : DependentsGone r patch) :
      RegistryStep r (some .publish) { r with bindings := applyPatch patch r.bindings }

/-- Generic preservation for changing one lease, used by each lifecycle rule. -/
theorem registry_put (r : Registry) (i : Nat) (next : Option Lease)
    (wf : RegistryWellFormed r)
    (valid : ∀ l, next = some l → l.phase ≠ .preparing → LeaseReady l r.bindings) :
    RegistryWellFormed { r with leases := put r.leases i next } := by
  intro j l hj phase
  by_cases same : j = i
  · subst j
    exact valid l (by simpa using hj) phase
  · exact wf j l (by simpa [put, same] using hj) phase

theorem registry_preservation {r u : Registry} {a : Option LinkEvent}
    (wf : RegistryWellFormed r) (step : RegistryStep r a u) : RegistryWellFormed u := by
  cases step with
  | begin i sc deps fresh ready =>
    apply registry_put r i _ wf
    intro l hl phase
    cases Option.some.inj hl
    exact False.elim (phase rfl)
  | iterate i l edit found preparing coherent =>
    apply registry_put r i _ wf
    intro l' hl phase
    cases Option.some.inj hl
    exact False.elim (phase preparing)
  | activate i l found preparing coherent =>
    apply registry_put r i _ wf
    intro l' hl phase
    cases Option.some.inj hl
    exact coherent
  | leave i l found active =>
    apply registry_put r i _ wf
    intro l' hl phase
    cases Option.some.inj hl
    exact wf i l found (by simp [active])
  | remove i l found unloading =>
    apply registry_put r i _ wf
    intro l' hl; contradiction
  | abort i l found preparing =>
    apply registry_put r i _ wf
    intro l' hl; contradiction
  | publish patch ordered =>
    intro i l found phase e he
    obtain ⟨same, present⟩ := wf i l found phase e he
    exact ⟨(patch_frame patch r.bindings _ (ordered i l found phase e he)).trans same, present⟩

/-- Ordering at transition start: dependencies precede the consumer. -/
theorem begin_ordering {r u : Registry} {i : Nat}
    (step : RegistryStep r (some (.begin i)) u) :
    ∃ l, u.leases i = some l ∧ l.phase = .preparing ∧ l.view = r.bindings ∧
      ∀ e ∈ l.dependencies, r.bindings ⟨l.scope, e⟩ ≠ none := by
  cases step with
  | begin i sc deps fresh ready =>
    exact ⟨⟨sc, deps, r.bindings, .preparing, []⟩, by simp [put], rfl, rfl, ready⟩

/-- A provider cannot withdraw a key until ALL active or unloading consumers
of that key have left. Preparing consumers instead detect a stale snapshot. -/
theorem withdrawal_ordering (r : Registry) (patch : Patch)
    (wf : RegistryWellFormed r) (ordered : DependentsGone r patch)
    (key : Key) (withdrawn : applyPatch patch r.bindings key = none) :
    ∀ i l, r.leases i = some l → l.phase ≠ .preparing →
      ∀ e ∈ l.dependencies, key ≠ ⟨l.scope, e⟩ := by
  intro i l found phase e he eq
  subst key
  have same := patch_frame patch r.bindings ⟨l.scope, e⟩ (ordered i l found phase e he)
  have ready := wf i l found phase e he
  exact ready.2 (ready.1.symm.trans (same.symm.trans withdrawn))

/-- The identity of a lease's dependency view cannot change within one
installation episode. This includes scope and declared dependencies. -/
def ViewIdentity (l : Lease) := (l.scope, l.dependencies, l.view)

theorem view_fixed_step {r u : Registry} {a : Option LinkEvent}
    (step : RegistryStep r a u) (i : Nat) (before after : Lease)
    (hb : r.leases i = some before) (ha : u.leases i = some after) :
    ViewIdentity before = ViewIdentity after := by
  cases step with
  | begin j sc deps fresh ready =>
    by_cases same : i = j
    · subst i; rw [fresh] at hb; contradiction
    · have eq : before = after := Option.some.inj (hb.symm.trans (by simpa [put, same] using ha))
      exact congrArg ViewIdentity eq
  | iterate j l edit found preparing coherent =>
    by_cases same : i = j
    · subst i
      have b := Option.some.inj (found.symm.trans hb)
      have h := Option.some.inj (show some { l with pending := l.pending ++ [edit] } = some after by simpa using ha)
      subst before; subst after; rfl
    · exact congrArg ViewIdentity (Option.some.inj (hb.symm.trans (by simpa [put, same] using ha)))
  | activate j l found preparing coherent =>
    by_cases same : i = j
    · subst i
      have b := Option.some.inj (found.symm.trans hb)
      have h := Option.some.inj (show some { l with phase := .active } = some after by simpa using ha)
      subst before; subst after; rfl
    · exact congrArg ViewIdentity (Option.some.inj (hb.symm.trans (by simpa [put, same] using ha)))
  | leave j l found active =>
    by_cases same : i = j
    · subst i
      have b := Option.some.inj (found.symm.trans hb)
      have h := Option.some.inj (show some { l with phase := .unloading } = some after by simpa using ha)
      subst before; subst after; rfl
    · exact congrArg ViewIdentity (Option.some.inj (hb.symm.trans (by simpa [put, same] using ha)))
  | remove j l found unloading =>
    by_cases same : i = j
    · subst i; simp [put] at ha
    · exact congrArg ViewIdentity (Option.some.inj (hb.symm.trans (by simpa [put, same] using ha)))
  | abort j l found preparing =>
    by_cases same : i = j
    · subst i; simp [put] at ha
    · exact congrArg ViewIdentity (Option.some.inj (hb.symm.trans (by simpa [put, same] using ha)))
  | publish patch ordered => exact congrArg ViewIdentity (Option.some.inj (hb.symm.trans ha))

/-- No disappearance/reinsertion of the tracked installation is allowed inside
an episode; other installations may come and go freely. -/
def Continuing (i : Nat) (r : Registry) (a : Option LinkEvent) (u : Registry) : Prop :=
  RegistryStep r a u ∧ r.leases i ≠ none ∧ u.leases i ≠ none

theorem resolution_coherence {r u : Registry} {tr : List LinkEvent} (i : Nat)
    (run : Execution (Continuing i) r tr u) (before : Lease)
    (found : r.leases i = some before) :
    ∃ after, u.leases i = some after ∧ ViewIdentity before = ViewIdentity after := by
  induction run generalizing before with
  | nil => exact ⟨before, found, rfl⟩
  | @cons r mid u a tr step rest ih =>
    obtain ⟨hstep, _, present⟩ := step
    cases hm : mid.leases i with
    | none => exact False.elim (present hm)
    | some l =>
      obtain ⟨after, ha, hv⟩ := ih l hm
      exact ⟨after, ha, (view_fixed_step hstep i before l found hm).trans hv⟩

/-- Every successful preparation step sees its fixed snapshot. If the snapshot
has become stale, neither another iteration nor activation is possible. -/
theorem stale_cannot_activate {r u : Registry} {i : Nat} {l : Lease}
    (found : r.leases i = some l) (stale : ¬ LeaseReady l r.bindings) :
    ¬ RegistryStep r (some (.activate i)) u := by
  intro step
  cases step with
  | activate i l' found' preparing coherent =>
    have eq := Option.some.inj (found'.symm.trans found)
    subst l'
    exact stale coherent

theorem stale_cannot_iterate {r u : Registry} {i : Nat} {l : Lease}
    (found : r.leases i = some l) (stale : ¬ LeaseReady l r.bindings) :
    ¬ RegistryStep r (some (.iterate i)) u := by
  intro step
  cases step with
  | iterate i l' edit found' preparing coherent =>
    have eq := Option.some.inj (found'.symm.trans found)
    subst l'
    exact stale coherent

end Replacement

namespace Replacement

/-- Aborting a private prepared journal restores the visible binding table
exactly and leaves every other installation alone. Applied journals use the
stronger interleaved episode_recovery result. -/
theorem prepared_abort_exact {r u : Registry} {i : Nat}
    (step : RegistryStep r (some (.abort i)) u) :
    u.bindings = r.bindings ∧ ∀ j, j ≠ i → u.leases j = r.leases j := by
  cases step with
  | abort i l found preparing =>
    exact ⟨rfl, by intro j different; simp [put, different]⟩

end Replacement
