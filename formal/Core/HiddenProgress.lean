import Core.FairProgress

namespace Replacement.HiddenProgress

/-- A ghost measure for finite implementation work between abstract steps.
After abstract completion, later episodes and private state are ignored. -/
def rank (budget primary privateWork : Nat) : Nat :=
  if primary = 0 then 0 else primary * (budget + 1) + privateWork

theorem zero_iff (budget primary privateWork : Nat) : rank budget primary privateWork = 0 ↔ primary = 0 := by
  cases primary with
  | zero => simp [rank]
  | succ primary => simp [rank, Nat.succ_mul]

private theorem weighted_lt (budget before after privateBefore privateAfter : Nat)
    (bounded : privateAfter ≤ budget) (decrease : after < before) :
    after * (budget + 1) + privateAfter < before * (budget + 1) + privateBefore := by
  have bound := Nat.mul_le_mul_right (budget + 1) (Nat.succ_le_of_lt decrease)
  rw [Nat.succ_mul] at bound
  omega

theorem nonincrease (budget before after privateBefore privateAfter : Nat)
    (bounded : privateAfter ≤ budget) (primary : after ≤ before)
    (stable : after = before → before ≠ 0 → privateAfter ≤ privateBefore) :
    rank budget after privateAfter ≤ rank budget before privateBefore := by
  by_cases closed : before = 0
  · have done : after = 0 := by omega
    simp [rank, closed, done]
  by_cases done : after = 0
  · simp [rank, done]
  by_cases same : after = before
  · have privateBound := stable same closed
    simp only [rank, if_neg closed, if_neg done]
    rw [same]
    omega
  · have decrease : after < before := by omega
    have strict := weighted_lt budget before after privateBefore privateAfter bounded decrease
    simpa [rank, closed, done] using Nat.le_of_lt strict

theorem decreases (budget before after privateBefore privateAfter : Nat)
    (bounded : privateAfter ≤ budget) (pending : before ≠ 0)
    (productive : after < before ∨ (after = before ∧ privateAfter < privateBefore)) :
    rank budget after privateAfter < rank budget before privateBefore := by
  by_cases done : after = 0
  · have positive : rank budget before privateBefore ≠ 0 := by simpa [zero_iff] using pending
    simpa [rank, done] using Nat.pos_of_ne_zero positive
  simp only [rank, if_neg done, if_neg pending]
  rcases productive with decrease | ⟨same, decrease⟩
  · exact weighted_lt budget before after privateBefore privateAfter bounded decrease
  · rw [same]; omega

/-- Fair productive implementation steps finish even when some steps consume
only private work. A private counter is proof data, never a runtime guard. -/
theorem fair_completion (budget : Nat) (primary privateWork : Nat → Nat) (work : Nat → Prop)
    (bounded : ∀ n, privateWork n ≤ budget)
    (primaryStep : ∀ n, primary (n + 1) ≤ primary n)
    (stable : ∀ n, primary (n + 1) = primary n → primary n ≠ 0 → privateWork (n + 1) ≤ privateWork n)
    (productive : ∀ n, work n → primary n ≠ 0 ∧
      (primary (n + 1) < primary n ∨ (primary (n + 1) = primary n ∧ privateWork (n + 1) < privateWork n)))
    (fair : FairProgress.WeaklyFair (fun n => rank budget (primary n) (privateWork n)) work) :
    ∃ n, primary n = 0 := by
  obtain ⟨n, zero⟩ := FairProgress.eventually_zero (fun n => rank budget (primary n) (privateWork n)) work
    (fun n => nonincrease budget _ _ _ _ (bounded (n + 1)) (primaryStep n) (stable n))
    (fun n selected => decreases budget _ _ _ _ (bounded (n + 1)) (productive n selected).1 (productive n selected).2) fair
  exact ⟨n, (zero_iff _ _ _).mp zero⟩

theorem bounded_completion (budget gap : Nat) (primary privateWork : Nat → Nat) (work : Nat → Prop)
    (bounded : ∀ n, privateWork n ≤ budget)
    (primaryStep : ∀ n, primary (n + 1) ≤ primary n)
    (stable : ∀ n, primary (n + 1) = primary n → primary n ≠ 0 → privateWork (n + 1) ≤ privateWork n)
    (productive : ∀ n, work n → primary n ≠ 0 ∧
      (primary (n + 1) < primary n ∨ (primary (n + 1) = primary n ∧ privateWork (n + 1) < privateWork n)))
    (scheduled : FairProgress.BoundedTurns (fun n => rank budget (primary n) (privateWork n)) work gap) :
    ∃ n, n ≤ rank budget (primary 0) (privateWork 0) * gap ∧ primary n = 0 := by
  obtain ⟨n, deadline, zero⟩ := FairProgress.bounded_zero (fun n => rank budget (primary n) (privateWork n)) work gap
    (fun n => nonincrease budget _ _ _ _ (bounded (n + 1)) (primaryStep n) (stable n))
    (fun n selected => decreases budget _ _ _ _ (bounded (n + 1)) (productive n selected).1 (productive n selected).2) scheduled
  exact ⟨n, deadline, (zero_iff _ _ _).mp zero⟩

end Replacement.HiddenProgress
