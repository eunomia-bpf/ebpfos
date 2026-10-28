import Core.System
import Core.Layout

/-! A non-kernel instance: requests handled by two tenant views of one plugin.
The versions emit different answers but have identical writes to shared state.
No context mediates those writes. -/
namespace Replacement.Plugin

def body (p : Provider) (_entry : Entry) (localState : Nat) (c : Command) (result next : Nat) : Prop :=
  (c = .write p.component 1 ∧ result = 1 ∧ next = localState + 1) ∨
  (c = .emit p.version ∧ result = p.version ∧ next = localState + 1)

theorem same_value_writes (a b v : Nat) : Independent (.write a v) (.write b v) := by
  intro h
  refine ⟨?_, rfl, rfl⟩
  funext k
  by_cases ha : k = a <;> by_cases hb : k = b <;> simp [execute, put, ha, hb]

def checks : StaticConditions body where
  owns := fun provider _entry address => address = provider.component
  coRuns := fun _ _ => True
  writeAuthority := by
    intro p e l a v r n run
    rcases run with ⟨eq, _, _⟩ | ⟨eq, _, _⟩
    · cases eq; rfl
    · cases eq
  sharedEffects := by
    intro p q e f l m c d r s n k co distinct hp hq
    rcases hp with ⟨rfl, _, _⟩ | ⟨rfl, _, _⟩ <;>
      rcases hq with ⟨rfl, _, _⟩ | ⟨rfl, _, _⟩
    · exact same_value_writes _ _ _
    · intro h; exact ⟨rfl, rfl, rfl⟩
    · intro h; exact ⟨rfl, rfl, rfl⟩
    · intro h; exact ⟨rfl, rfl, rfl⟩

def v1 : Provider := ⟨7, 1⟩
def v2 : Provider := ⟨7, 2⟩

def bindings (k : Key) : Option Provider :=
  if k = ⟨.process 10, 0⟩ then some v1
  else if k = ⟨.process 20, 0⟩ then some v2 else none

def initial : State := ⟨bindings, fun _ => 0, fun _ => none, fun _ => True⟩
def op1 : Operation := ⟨.process 10, .syscall, [0], bindings, 0⟩
def op2 : Operation := ⟨.process 20, .syscall, [0], bindings, 0⟩

theorem initial_wellFormed : WellFormed initial := by
  constructor
  · intros; trivial
  · intro t o active; cases active

theorem ready1 : Provided initial (.process 10) [0] := by
  intro e he
  have eq : e = 0 := by simpa using he
  subst e
  exact ⟨v1, rfl, trivial⟩

theorem ready2 : Provided initial (.process 20) [0] := by
  intro e he
  have eq : e = 0 := by simpa using he
  subst e
  exact ⟨v2, rfl, trivial⟩

def trace : List Event :=
  [.begin 0 (.process 10) .syscall, .begin 1 (.process 20) .syscall,
   .action 0 (.process 10) 0 v1 (.emit 1) 1,
   .action 1 (.process 20) 0 v2 (.emit 2) 2,
   .action 0 (.process 10) 0 v1 (.write 7 1) 1,
   .action 1 (.process 20) 0 v2 (.write 7 1) 1,
   .finish 0 (.process 10), .finish 1 (.process 20)]

def startRequest (s : State) (t : ThreadId) (sc : Scope) : State :=
  { s with threads := put s.threads t (some ⟨sc, .syscall, [0], s.bindings, 0⟩) }

def act (s : State) (t : ThreadId) (o : Operation) (c : Command) (next : Nat) : State :=
  { s with heap := (execute c s.heap).1, threads := put s.threads t (some { o with localState := next }) }

def finishRequest (s : State) (t : ThreadId) : State :=
  { s with threads := put s.threads t none }

def stage1 := startRequest initial 0 (.process 10)
def stage2 := startRequest stage1 1 (.process 20)
def stage3 := act stage2 0 op1 (.emit 1) 1
def stage4 := act stage3 1 op2 (.emit 2) 1
def stage5 := act stage4 0 { op1 with localState := 1 } (.write 7 1) 2
def stage6 := act stage5 1 { op2 with localState := 1 } (.write 7 1) 2
def stage7 := finishRequest stage6 0
def finalState := finishRequest stage7 1

/-- A checked symbolic execution: two operations overlap, return different
version-specific answers, and write the same physical shared location. -/
theorem interleaved_execution : Execution (AdmissibleStep body) initial trace finalState := by
  unfold trace
  refine Execution.cons (AdmissibleStep.begin (body := body) initial 0 (.process 10) .syscall [0] rfl ready1) ?_
  refine Execution.cons (AdmissibleStep.begin (body := body) stage1 1 (.process 20) .syscall [0] rfl ready2) ?_
  refine Execution.cons (AdmissibleStep.action (body := body) stage2 0 op1 0 v1 (.emit 1) 1 rfl (by simp [op1]) rfl ?_) ?_
  · exact Or.inr ⟨rfl, rfl, rfl⟩
  refine Execution.cons (AdmissibleStep.action (body := body) stage3 1 op2 0 v2 (.emit 2) 1 rfl (by simp [op2]) rfl ?_) ?_
  · exact Or.inr ⟨rfl, rfl, rfl⟩
  refine Execution.cons (AdmissibleStep.action (body := body) stage4 0 { op1 with localState := 1 } 0 v1 (.write 7 1) 2 rfl (by simp [op1]) rfl ?_) ?_
  · exact Or.inl ⟨rfl, rfl, rfl⟩
  refine Execution.cons (AdmissibleStep.action (body := body) stage5 1 { op2 with localState := 1 } 0 v2 (.write 7 1) 2 rfl (by simp [op2]) rfl ?_) ?_
  · exact Or.inl ⟨rfl, rfl, rfl⟩
  refine Execution.cons (AdmissibleStep.finish (body := body) stage6 0 { op1 with localState := 2 } rfl) ?_
  exact Execution.cons (AdmissibleStep.finish (body := body) stage7 1 { op2 with localState := 2 } rfl) (.nil _)

theorem compatible (s : State) : CompatibleState checks s := by
  intro k l p q hp hq
  exact Or.inr trivial

theorem consistent : VersionConsistent body initial trace := by
  have run := interleaved_execution
  apply static_soundness checks initial_wellFormed
  exact execution_weaken (fun s _ u h => ⟨h, compatible s, compatible u⟩) run

/-- A non-identity, self-inverse field relocation, suitable for a plugin's
quiescent schema epoch. Other addresses keep their identity. -/
def swapAddress (a : Address) : Address := if a = 0 then 1 else if a = 1 then 0 else a

theorem swap_twice (a : Address) : swapAddress (swapAddress a) = a := by
  by_cases h0 : a = 0
  · subst a; rfl
  · by_cases h1 : a = 1
    · subst a; rfl
    · simp [swapAddress, h0, h1]

def swappedLayout : Layout := ⟨swapAddress, swapAddress, swap_twice, swap_twice⟩

/-- A necessary boundary condition, illustrated by an unsafe raw publication. -/
def busy : State := { initial with threads := put initial.threads 0 (some op1) }
def replacement : Patch := [⟨⟨.process 10, 0⟩, some v2⟩]
def mixed : State := { busy with bindings := applyPatch replacement busy.bindings }
def mixedAfter : State := { mixed with threads := put mixed.threads 0 (some { op1 with localState := 1 }) }

theorem unsafe_publication_is_raw : Step body .live busy none mixed :=
  .publish busy ⟨.process 10, [], bindings, replacement⟩

theorem unsafe_boundary_rejected : ¬ Quiescent busy replacement := by
  intro quiet
  exact quiet 0 op1 rfl 0 (by simp [op1]) ⟨⟨⟨.process 10, 0⟩, some v2⟩, by simp [replacement], rfl⟩

theorem mixed_live_action :
    Step body .live mixed (some (.action 0 (.process 10) 0 v2 (.emit 2) 2)) mixedAfter := by
  exact .action mixed 0 op1 0 v2 (.emit 2) 1 rfl (by simp [op1]) rfl (Or.inr ⟨rfl, rfl, rfl⟩)

theorem fixed_action_uses_snapshot {s u : State} {t sc e p c result}
    (step : Step body .fixed s (some (.action t sc e p c result)) u) :
    ∃ o, s.threads t = some o ∧ o.snapshot ⟨o.scope, e⟩ = some p := by
  generalize hevent : some (Event.action t sc e p c result) = event at step
  cases step with
  | begin => cases hevent
  | action t' o e' p' c' next active declared bound run =>
    cases hevent
    exact ⟨o, active, bound⟩
  | finish => cases hevent
  | publish => cases hevent
  | load => cases hevent
  | retire => cases hevent

theorem mixed_has_no_fixed_action :
    ¬ Step body .fixed mixed (some (.action 0 (.process 10) 0 v2 (.emit 2) 2)) mixedAfter := by
  intro step
  obtain ⟨o, active, bound⟩ := fixed_action_uses_snapshot step
  have eq : op1 = o := Option.some.inj (by simpa [mixed, busy, put] using active)
  subst o
  simp [op1, bindings, v1, v2] at bound

end Replacement.Plugin

namespace Replacement.Plugin

/-- Adjacent effect checks cannot be promoted to pairwise compatibility by
transitivity: a no-op middle version can commute with two conflicting ends. -/
theorem independence_not_transitive :
    Independent (.write 7 0) .pure ∧ Independent .pure (.write 7 2) ∧
      ¬ Independent (.write 7 0) (.write 7 2) := by
  refine ⟨by intro h; exact ⟨rfl, rfl, rfl⟩, by intro h; exact ⟨rfl, rfl, rfl⟩, ?_⟩
  intro independent
  have atKey := congrFun (independent (fun _ => 0)).1 7
  simp [execute, put] at atKey

end Replacement.Plugin
