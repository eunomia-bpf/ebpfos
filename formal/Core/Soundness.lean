import Core.Conditions

namespace Replacement

@[simp] theorem put_same {α β : Type} [DecidableEq α] (f : α → β) (k : α) (v : β) :
    put f k v k = v := by simp [put]

@[simp] theorem put_other {α β : Type} [DecidableEq α] (f : α → β)
    (k a : α) (v : β) (h : a ≠ k) : put f k v a = f a := by simp [put, h]

theorem patch_frame (patch : Patch) (b : Bindings) (k : Key)
    (untouched : ¬ touches patch k) : applyPatch patch b k = b k := by
  induction patch generalizing b with
  | nil => rfl
  | cons e es ih =>
    have hn : k ≠ e.key := by
      intro eq
      exact untouched ⟨e, by simp, eq.symm⟩
    have ht : ¬ touches es k := by
      rintro ⟨x, hx, hk⟩
      exact untouched ⟨x, by simp [hx], hk⟩
    simpa [applyPatch, put, hn] using ih (put b e.key e.value) ht

/-- In particular an update in one realm cannot change a different realm. -/
theorem scope_isolation (tx : Transaction) (b : Bindings) (k : Key)
    (hs : Scoped tx) (different : k.scope ≠ tx.scope) :
    applyPatch tx.writes b k = b k := by
  apply patch_frame
  rintro ⟨e, he, hk⟩
  exact different (hk ▸ hs e he)

theorem preservation {body : Body} {s u : State} {a : Option Event}
    (wf : WellFormed s) (step : AdmissibleStep body s a u) : WellFormed u := by
  rcases wf with ⟨resident, stable⟩
  cases step with
  | begin t sc kind entries idle ready =>
    refine ⟨resident, ?_⟩
    intro t' o active e he
    by_cases same : t' = t
    · subst t'
      simp only [put_same] at active
      cases Option.some.inj active
      rfl
    · exact stable t' o (by simpa [put, same] using active) e he
  | action t o e p c next active declared bound run =>
    refine ⟨resident, ?_⟩
    intro t' o' active' e' he
    by_cases same : t' = t
    · subst t'
      simp only [put_same] at active'
      cases Option.some.inj active'
      exact stable t o active e' he
    · exact stable t' o' (by simpa [put, same] using active') e' he
  | finish t o active =>
    refine ⟨resident, ?_⟩
    intro t' o' active' e he
    by_cases same : t' = t
    · subst t'; simp [put] at active'
    · exact stable t' o' (by simpa [put, same] using active') e he
  | publish tx scopeOk objects quiet coherent loaded =>
    refine ⟨loaded, ?_⟩
    intro t o active e he
    exact (stable t o active e he).trans
      (patch_frame tx.writes s.bindings ⟨o.scope, e⟩ (quiet t o active e he)).symm
  | load p =>
    exact ⟨fun k q bound => Or.inl (resident k q bound), stable⟩
  | retire p quiet =>
    refine ⟨?_, stable⟩
    intro k q hq
    refine ⟨resident k q hq, ?_⟩
    intro eq
    subst q
    exact quiet.1 k hq

/-- The central simulation lemma uses the invariant proved above. It does not
assume trace equivalence or a simulation as a static condition. -/
theorem fixed_step {body : Body} {s u : State} {a : Option Event}
    (wf : WellFormed s) (step : AdmissibleStep body s a u) : Step body .fixed s a u := by
  cases step with
  | begin t sc kind entries idle ready => exact .begin s t sc kind entries idle
  | action t o e p c next active declared bound run =>
    exact .action s t o e p c next active declared
      ((wf.2 t o active e declared).trans bound) run
  | finish t o active => exact .finish s t o active
  | publish tx scopeOk objects quiet coherent loaded => exact .publish s tx
  | load p => exact .load s p
  | retire p quiet => exact .retire s p

theorem live_step {body : Body} {s u : State} {a : Option Event}
    (step : AdmissibleStep body s a u) : Step body .live s a u := by
  cases step with
  | begin t sc kind entries idle ready => exact .begin s t sc kind entries idle
  | action t o e p c next active declared bound run =>
    exact .action s t o e p c next active declared bound run
  | finish t o active => exact .finish s t o active
  | publish tx scopeOk objects quiet coherent loaded => exact .publish s tx
  | load p => exact .load s p
  | retire p quiet => exact .retire s p

theorem execution_preservation {body : Body} {s u : State} {tr : List Event}
    (wf : WellFormed s) (run : Execution (AdmissibleStep body) s tr u) : WellFormed u := by
  induction run with
  | nil => exact wf
  | cons step rest ih => exact ih (preservation wf step)

theorem core_simulation {body : Body} {s u : State} {tr : List Event}
    (wf : WellFormed s) (run : Execution (AdmissibleStep body) s tr u) :
    Execution (Step body .fixed) s tr u := by
  induction run with
  | nil s => exact .nil s
  | cons step rest ih => exact .cons (fixed_step wf step) (ih (preservation wf step))

theorem core_soundness {body : Body} {s u : State} {tr : List Event}
    (wf : WellFormed s) (run : Execution (AdmissibleStep body) s tr u) :
    VersionConsistent body s tr :=
  ⟨tr, ⟨u, core_simulation wf run⟩, rfl⟩

theorem execution_weaken {S E : Type} {r q : S → Option E → S → Prop}
    (weaken : ∀ s a u, r s a u → q s a u) {s u tr}
    (run : Execution r s tr u) : Execution q s tr u := by
  induction run with
  | nil s => exact .nil s
  | cons step rest ih => exact .cons (weaken _ _ _ step) ih

theorem static_soundness {body : Body} (checks : StaticConditions body)
    {s u : State} {tr : List Event} (wf : WellFormed s)
    (run : Execution (CheckedStep checks) s tr u) : VersionConsistent body s tr :=
  core_soundness wf (execution_weaken (fun _ _ _ h => h.1) run)

theorem infinite_soundness {body : Body} {states : Nat → State}
    {labels : Nat → Option Event} (wf : WellFormed (states 0))
    (run : Run (AdmissibleStep body) states labels) :
    InfiniteVersionConsistent body states labels := by
  have inv : ∀ n, WellFormed (states n) := by
    intro n
    induction n with
    | zero => exact wf
    | succ n ih => exact preservation ih (run n)
  intro n
  exact fixed_step (inv n) (run n)

/-- Direct data writes obey the source certificate, independently of linking. -/
theorem write_confinement {body : Body} (checks : StaticConditions body)
    {p e l a v r n} (run : body p e l (.write a v) r n) : checks.owns p e a :=
  checks.writeAuthority p e l a v r n run

end Replacement

namespace Replacement

/-- No active operation can call code that has been retired. -/
theorem active_code_resident {s : State} (wf : WellFormed s)
    {t o e p} (active : s.threads t = some o) (declared : e ∈ o.entries)
    (snapshot : o.snapshot ⟨o.scope, e⟩ = some p) : s.resident p :=
  wf.1 _ p ((wf.2 t o active e declared).symm.trans snapshot)

/-- Binding follows every extant object for the whole core execution, even
between operations. Allocation/free and generation draining are separate. -/
theorem object_binding_step {body : Body} {s u : State} {a : Option Event}
    (step : AdmissibleStep body s a u) (id e : Nat) :
    u.bindings ⟨.object id, e⟩ = s.bindings ⟨.object id, e⟩ := by
  cases step with
  | begin => rfl
  | action => rfl
  | finish => rfl
  | load => rfl
  | retire => rfl
  | publish tx scopeOk objects quiet coherent loaded =>
    apply patch_frame
    rintro ⟨edit, he, hk⟩
    exact objects edit he id (congrArg Key.scope hk)

theorem object_binding_execution {body : Body} {s u : State} {tr : List Event}
    (run : Execution (AdmissibleStep body) s tr u) (id e : Nat) :
    u.bindings ⟨.object id, e⟩ = s.bindings ⟨.object id, e⟩ := by
  induction run with
  | nil => rfl
  | cons step rest ih => exact ih.trans (object_binding_step step id e)

end Replacement
