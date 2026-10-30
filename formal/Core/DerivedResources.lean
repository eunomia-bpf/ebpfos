import Core.DerivedContext

namespace Replacement.DerivedResources

/-- Finite must-held facts from the source resource solver. Tokens identify
source resources; a dropped token denotes a lost lifetime even if reacquired.
The finite checker certifies the solver's result, not its implementation. -/
structure Graph (points tokens : Nat) where
  entry : Fin points
  initial : Fin tokens → Bool
  before : Fin points → Fin tokens → Bool
  after : Fin points → Fin tokens → Bool
  edge : Fin points → Fin points → Bool
  required : Fin points → Fin tokens → Bool
  excluded : Fin points → Fin tokens → Bool
  releases : Fin points → Fin tokens → Bool
  invalidated : Fin tokens → Bool

/-- Resource facts must hold on every incoming edge, not merely one branch.
All releases are retained, including balanced release/reacquire sequences. -/
def check {n r : Nat} (g : Graph n r) : Bool := decide (
  (∀ token, g.initial token = g.before g.entry token) ∧
  (∀ source target token, g.edge source target = true → g.after source token = g.before target token) ∧
  (∀ point token, g.required point token = true → g.before point token = true) ∧
  (∀ point token, g.excluded point token = true → g.before point token = false) ∧
  (∀ point token, g.releases point token = true → g.invalidated token = true) ∧
  (∀ point token, g.releases point token = false →
    g.before point token = true → g.after point token = true))

/-- A source execution follows original CFG edges. The witness relates its
concrete resource states to each original action's local transfer rule. -/
inductive Reaches {n r : Nat} (g : Graph n r) : Fin n → (Fin r → Bool) → Prop where
  | entry : Reaches g g.entry g.initial
  | step {point next state} : Reaches g point state →
      g.edge point next = true → Reaches g next (g.after point)

/-- Every reached source point has the computed must state, with no path or
loop bound and no dynamic lookup on the original kernel call path. -/
theorem reached_state {n r : Nat} {g : Graph n r} (h : check g = true)
    {point state} (path : Reaches g point state) :
    ∀ token, state token = g.before point token := by
  have facts := of_decide_eq_true h
  cases path with
  | entry => exact facts.1
  | step _ edge => exact fun token => facts.2.1 _ _ token edge

/-- Source access requirements therefore hold on all paths, including at
joins. The statement assumes faithful source resource identity and transfer. -/
theorem reached_requirements {n r : Nat} {g : Graph n r} (h : check g = true)
    {point state} (path : Reaches g point state) {token}
    (required : g.required point token = true) : state token = true := by
  exact (reached_state h path token).trans ((of_decide_eq_true h).2.2.1 _ _ required)

theorem reached_exclusions {n r : Nat} {g : Graph n r} (h : check g = true)
    {point state} (path : Reaches g point state) {token}
    (excluded : g.excluded point token = true) : state token = false := by
  exact (reached_state h path token).trans ((of_decide_eq_true h).2.2.2.1 _ _ excluded)

/-- F7 may rely on continuous protection only if no source action releases
that token. Equality of entry/exit sets alone cannot discharge this fact. -/
theorem uninterrupted_lifetime {n r : Nat} {g : Graph n r} (h : check g = true)
    {token} (held : g.initial token = true) (kept : g.invalidated token = false)
    {point state} (path : Reaches g point state) : state token = true := by
  have facts := of_decide_eq_true h
  induction path with
  | entry => exact held
  | @step point next state path edge ih =>
    have noRelease : g.releases point token = false := by
      cases release : g.releases point token with
      | false => rfl
      | true => have bad := facts.2.2.2.2.1 point token release; simp [kept] at bad
    exact facts.2.2.2.2.2 point token noRelease ((reached_state h path token).symm.trans ih)

end Replacement.DerivedResources
