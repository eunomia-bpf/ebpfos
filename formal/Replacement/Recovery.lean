import Replacement.Soundness

namespace Replacement

theorem restore_put {α β : Type} [DecidableEq α] (b : α → β) (k : α) (v : β) :
    put (put b k v) k (b k) = b := by
  funext a
  by_cases h : a = k <;> simp [put, h]

/-- Saved inverses handle duplicate writes to the same key in LIFO order. -/
theorem patch_exact (p : Patch) (before : Bindings) :
    undoPatch p before (applyPatch p before) = before := by
  induction p generalizing before with
  | nil => rfl
  | cons e es ih =>
    simp only [applyPatch, undoPatch, ih]
    exact restore_put before e.key e.value

theorem undo_frame (p : Patch) (before current : Bindings) (k : Key)
    (untouched : ¬ touches p k) : undoPatch p before current k = current k := by
  induction p generalizing before current with
  | nil => rfl
  | cons e es ih =>
    have hn : k ≠ e.key := by
      intro eq
      exact untouched ⟨e, by simp, eq.symm⟩
    have ht : ¬ touches es k := by
      rintro ⟨x, hx, hk⟩
      exact untouched ⟨x, by simp [hx], hk⟩
    simp only [undoPatch, put_other _ _ _ _ hn]
    exact ih (put before e.key e.value) current ht

theorem undo_restores (p : Patch) (before current : Bindings) (k : Key)
    (touched : touches p k) : undoPatch p before current k = before k := by
  induction p generalizing before current with
  | nil => obtain ⟨e, he, _⟩ := touched; simp at he
  | cons e es ih =>
    by_cases hn : k = e.key
    · simp [undoPatch, put, hn]
    · have ht : touches es k := by
        obtain ⟨x, hx, hk⟩ := touched
        rcases List.mem_cons.mp hx with hx | hx
        · subst x; exact False.elim (hn hk.symm)
        · exact ⟨x, hx, hk⟩
      simp only [undoPatch, put_other _ _ _ _ hn]
      simpa [put, hn] using ih (put before e.key e.value) current ht

theorem patch_pointwise (p : Patch) (b c : Bindings) (k : Key) (same : b k = c k) :
    applyPatch p b k = applyPatch p c k := by
  induction p generalizing b c with
  | nil => exact same
  | cons e es ih =>
    apply ih
    simp only [put]
    split <;> simp_all

def DisjointPatches (p q : Patch) : Prop :=
  ∀ k, touches p k → ¬ touches q k

/-- A saved inverse commutes with every independent foreign journal. This
supplies the algebraic premise of the episode theorem from static keys. -/
theorem inverse_commutes (p q : Patch) (saved current : Bindings)
    (disjoint : DisjointPatches p q) :
    undoPatch p saved (applyPatch q current) = applyPatch q (undoPatch p saved current) := by
  funext k
  by_cases hp : touches p k
  · rw [undo_restores p saved _ k hp,
      patch_frame q _ k (disjoint k hp), undo_restores p saved current k hp]
  · rw [undo_frame p saved _ k hp]
    exact patch_pointwise q current (undoPatch p saved current) k
      (undo_frame p saved current k hp).symm

/-- Recovery of a journal after an independent foreign journal preserves
EVERY binding of that foreign journal, rather than restoring the whole heap. -/
theorem recovery_exactness (p q : Patch) (before : Bindings)
    (disjoint : DisjointPatches p q) :
    undoPatch p before (applyPatch q (applyPatch p before)) = applyPatch q before := by
  rw [inverse_commutes p q before _ disjoint, patch_exact]

/-- A partial transition episode. The fourth argument is the state produced
by the foreign steps alone, starting from the same initial state. Own effects
may be state dependent: their saved inverse need only undo the actual step. -/
inductive Episode {A : Type} (foreign : (A → A) → Prop) :
    A → A → (A → A) → A → Prop where
  | start (initial : A) : Episode foreign initial initial id initial
  | own {initial current acc erased} (history : Episode foreign initial current acc erased)
      (forward inverse : A → A) (exactAt : inverse (forward current) = current)
      (independent : ∀ g, foreign g → ∀ x, inverse (g x) = g (inverse x)) :
      Episode foreign initial (forward current) (acc ∘ inverse) erased
  | other {initial current acc erased} (history : Episode foreign initial current acc erased)
      (g : A → A) (allowed : foreign g) :
      Episode foreign initial (g current) acc (g erased)

/-- Cordis's accumulator argument, generalized to any projection of state and
any length of interleaving. A binding projection leaves ordinary data out. -/
theorem episode_recovery {A : Type} {foreign : (A → A) → Prop}
    {initial current acc erased} (history : Episode foreign initial current acc erased) :
    acc current = erased ∧ ∀ g, foreign g → ∀ x, acc (g x) = g (acc x) := by
  induction history with
  | start => exact ⟨rfl, by intros; rfl⟩
  | @own current acc erased history forward inverse exactAt independent ih =>
    refine ⟨?_, ?_⟩
    · simpa [Function.comp_apply, exactAt] using ih.1
    · intro g hg x
      simp only [Function.comp_apply]
      rw [independent g hg x, ih.2 g hg (inverse x)]
  | other history g allowed ih =>
    exact ⟨(ih.2 g allowed _).trans (congrArg g ih.1), ih.2⟩

/-- With inverse_commutes, every journal confined to one static key set can
instantiate Episode; foreign patches are confined to its complement. -/
theorem patch_episode_step {foreign : (Bindings → Bindings) → Prop}
    {initial current acc erased} (history : Episode foreign initial current acc erased)
    (p : Patch)
    (independent : ∀ g, foreign g → ∃ q, g = applyPatch q ∧ DisjointPatches p q) :
    Episode foreign initial (applyPatch p current) (acc ∘ undoPatch p current) erased := by
  apply Episode.own history (applyPatch p) (undoPatch p current) (patch_exact p current)
  intro g hg x
  obtain ⟨q, rfl, disjoint⟩ := independent g hg
  exact inverse_commutes p q current x disjoint

/-- Binding rollback deliberately retains all ordinary data effects. -/
def rollbackBindings (s : State) (p : Patch) (saved : Bindings) : State :=
  { s with bindings := undoPatch p saved s.bindings }

theorem rollback_keeps_data (s : State) (p : Patch) (saved : Bindings) :
    (rollbackBindings s p saved).heap = s.heap := rfl

end Replacement
