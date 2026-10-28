import Core.Consistency

namespace Replacement.FairProgress

/-- A continuously unfinished task eventually receives one productive turn.
This is a scheduler assumption, not an assumption that the task terminates. -/
def WeaklyFair (rank : Nat → Nat) (work : Nat → Prop) : Prop :=
  ∀ start, (∀ time, start ≤ time → rank time ≠ 0) → ∃ time, start ≤ time ∧ work time

/-- A productive turn occurs within each scheduling window while unfinished.
The gap counts transitions in the modeled interleaving, not wall-clock time. -/
def BoundedTurns (rank : Nat → Nat) (work : Nat → Prop) (gap : Nat) : Prop :=
  ∀ start, rank start ≠ 0 → ∃ time, start ≤ time ∧ time < start + gap ∧ work time

theorem rank_le (rank : Nat → Nat) (decreases : ∀ n, rank (n + 1) ≤ rank n)
    {start time : Nat} (after : start ≤ time) : rank time ≤ rank start := by
  obtain ⟨delta, rfl⟩ := Nat.exists_eq_add_of_le after
  induction delta with
  | zero => exact Nat.le_refl _
  | succ delta ih => exact Nat.le_trans (decreases (start + delta)) (ih (by omega))

theorem eventually_zero (rank : Nat → Nat) (work : Nat → Prop)
    (nonincrease : ∀ n, rank (n + 1) ≤ rank n)
    (productive : ∀ n, work n → rank (n + 1) < rank n)
    (fair : WeaklyFair rank work) : ∃ time, rank time = 0 := by
  classical
  apply Classical.byContradiction
  intro never
  have positive : ∀ n, rank n ≠ 0 := by simpa using never
  have impossible : ∀ value start, rank start = value → False := by
    intro value
    induction value using Nat.strongRecOn with
    | ind value ih =>
      intro start equal
      obtain ⟨time, after, scheduled⟩ := fair start (fun n _ => positive n)
      have bound := rank_le rank nonincrease after
      have strict := productive time scheduled
      exact ih (rank (time + 1)) (by omega) (time + 1) rfl
  exact impossible (rank 0) 0 rfl

theorem bounded_zero (rank : Nat → Nat) (work : Nat → Prop) (gap : Nat)
    (nonincrease : ∀ n, rank (n + 1) ≤ rank n)
    (productive : ∀ n, work n → rank (n + 1) < rank n)
    (scheduled : BoundedTurns rank work gap) :
    ∃ time, time ≤ rank 0 * gap ∧ rank time = 0 := by
  have finish : ∀ fuel start, rank start ≤ fuel →
      ∃ time, start ≤ time ∧ time ≤ start + fuel * gap ∧ rank time = 0 := by
    intro fuel
    induction fuel with
    | zero =>
      intro start bound
      exact ⟨start, Nat.le_refl _, by omega, by omega⟩
    | succ fuel ih =>
      intro start bound
      by_cases done : rank start = 0
      · exact ⟨start, Nat.le_refl _, by omega, done⟩
      · obtain ⟨turn, after, within, selected⟩ := scheduled start done
        have smaller := productive turn selected
        have before := rank_le rank nonincrease after
        obtain ⟨time, later, deadline, zero⟩ := ih (turn + 1) (by omega)
        refine ⟨time, by omega, ?_, zero⟩
        rw [Nat.succ_mul]
        omega
  obtain ⟨time, after, deadline, zero⟩ := finish (rank 0) 0 (Nat.le_refl _)
  exact ⟨time, by simpa using deadline, zero⟩

end Replacement.FairProgress
