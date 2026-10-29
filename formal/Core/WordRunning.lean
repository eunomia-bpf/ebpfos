import Core.WordMemory
import Core.Soundness

namespace Replacement.WordRunning

/-- One byte heap and the original running-system metadata. There is no
second logical heap to synchronize or check during ordinary calls. -/
structure State where
  bindings : Bindings
  bytes : Bytes.Memory
  threads : ThreadId → Option Operation
  resident : Provider → Prop

def project (s : State) : Replacement.State :=
  ⟨s.bindings, WordMemory.view s.bytes, s.threads, s.resident⟩

/-- Direct byte execution. Modes differ only in code resolution. Source word
width is a static admission obligation, not a guard in WordMemory.execute. -/
inductive Step (body : Body) (mode : Mode) : State → Option Event → State → Prop where
  | begin (s : State) (t : ThreadId) (sc : Scope) (kind : Boundary) (entries : List Entry)
      (idle : s.threads t = none) : Step body mode s (some (.begin t sc kind))
        {s with threads := put s.threads t (some ⟨sc, kind, entries, s.bindings, 0⟩)}
  | action (s : State) (t : ThreadId) (o : Operation) (e : Entry) (p : Provider) (c : Command) (next : Nat)
      (active : s.threads t = some o) (declared : e ∈ o.entries)
      (bound : resolve mode (project s) o e = some p)
      (run : body p e o.localState c (WordMemory.execute c s.bytes).2 next) :
      Step body mode s (some (.action t o.scope e p c (WordMemory.execute c s.bytes).2))
        {s with bytes := (WordMemory.execute c s.bytes).1, threads := put s.threads t (some {o with localState := next})}
  | finish (s : State) (t : ThreadId) (o : Operation) (active : s.threads t = some o) :
      Step body mode s (some (.finish t o.scope)) {s with threads := put s.threads t none}
  | publish (s : State) (tx : Transaction) :
      Step body mode s none {s with bindings := applyPatch tx.writes s.bindings}
  | load (s : State) (p : Provider) : Step body mode s none {s with resident := fun q => s.resident q ∨ q = p}
  | retire (s : State) (p : Provider) : Step body mode s none {s with resident := fun q => s.resident q ∧ q ≠ p}

inductive AdmissibleStep (body : Body) : State → Option Event → State → Prop where
  | begin (s : State) (t : ThreadId) (sc : Scope) (kind : Boundary) (entries : List Entry)
      (idle : s.threads t = none) (ready : Provided (project s) sc entries) :
      AdmissibleStep body s (some (.begin t sc kind))
        {s with threads := put s.threads t (some ⟨sc, kind, entries, s.bindings, 0⟩)}
  | action (s : State) (t : ThreadId) (o : Operation) (e : Entry) (p : Provider) (c : Command) (next : Nat)
      (active : s.threads t = some o) (declared : e ∈ o.entries) (bound : s.bindings ⟨o.scope, e⟩ = some p)
      (fits : WordMemory.Fits c)
      (run : body p e o.localState c (WordMemory.execute c s.bytes).2 next) :
      AdmissibleStep body s (some (.action t o.scope e p c (WordMemory.execute c s.bytes).2))
        {s with bytes := (WordMemory.execute c s.bytes).1, threads := put s.threads t (some {o with localState := next})}
  | finish (s : State) (t : ThreadId) (o : Operation) (active : s.threads t = some o) :
      AdmissibleStep body s (some (.finish t o.scope)) {s with threads := put s.threads t none}
  | publish (s : State) (tx : Transaction) (scopeOk : Scoped tx) (objects : ObjectBound tx.writes)
      (quiet : Quiescent (project s) tx.writes) (coherent : ResolutionMatches tx s.bindings)
      (resident : ∀ k p, applyPatch tx.writes s.bindings k = some p → s.resident p) :
      AdmissibleStep body s none {s with bindings := applyPatch tx.writes s.bindings}
  | load (s : State) (p : Provider) : AdmissibleStep body s none {s with resident := fun q => s.resident q ∨ q = p}
  | retire (s : State) (p : Provider) (quiet : Unreferenced (project s) p) :
      AdmissibleStep body s none {s with resident := fun q => s.resident q ∧ q ≠ p}

/-- The logical transition is derived from actual byte updates; post-state
agreement is a theorem, never an admission premise. -/
theorem project_step {body s u event} (step : AdmissibleStep body s event u) :
    Replacement.AdmissibleStep body (project s) event (project u) := by
  cases step with
  | begin t sc kind entries idle ready => exact .begin (project s) t sc kind entries idle ready
  | action t o e p c next active declared bound fits run =>
    obtain ⟨heap, result⟩ := WordMemory.direct_memory c s.bytes fits
    have logical := Replacement.AdmissibleStep.action (project s) t o e p c next active declared bound
      (by simpa only [project, result] using run)
    simpa only [project, heap, result] using logical
  | finish t o active => exact .finish (project s) t o active
  | publish tx scopeOk objects quiet coherent resident =>
    exact .publish (project s) tx scopeOk objects quiet coherent resident
  | load p => exact .load (project s) p
  | retire p quiet => exact .retire (project s) p quiet

theorem preservation {body s u event} (initial : WellFormed (project s))
    (step : AdmissibleStep body s event u) : WellFormed (project u) :=
  Replacement.preservation initial (project_step step)

theorem live_step {body s u event} (step : AdmissibleStep body s event u) : Step body .live s event u := by
  cases step with
  | begin t sc kind entries idle ready => exact .begin s t sc kind entries idle
  | action t o e p c next active declared bound fits run => exact .action s t o e p c next active declared bound run
  | finish t o active => exact .finish s t o active
  | publish tx scopeOk objects quiet coherent resident => exact .publish s tx
  | load p => exact .load s p
  | retire p quiet => exact .retire s p

theorem fixed_step {body s u event} (initial : WellFormed (project s))
    (step : AdmissibleStep body s event u) : Step body .fixed s event u := by
  cases step with
  | begin t sc kind entries idle ready => exact .begin s t sc kind entries idle
  | action t o e p c next active declared bound fits run =>
    exact .action s t o e p c next active declared ((initial.2 t o active e declared).trans bound) run
  | finish t o active => exact .finish s t o active
  | publish tx scopeOk objects quiet coherent resident => exact .publish s tx
  | load p => exact .load s p
  | retire p quiet => exact .retire s p

theorem history {body s u trace} (run : Execution (AdmissibleStep body) s trace u) :
    Execution (Replacement.AdmissibleStep body) (project s) trace (project u) := by
  induction run with
  | nil => exact .nil _
  | cons first rest ih => exact .cons (project_step first) ih

theorem byte_trace_equivalence {body s u trace} (initial : WellFormed (project s))
    (run : Execution (AdmissibleStep body) s trace u) :
    Execution (Step body .fixed) s trace u ∧ Replacement.VersionConsistent body (project s) trace := by
  refine ⟨?_, Replacement.core_soundness initial (history run)⟩
  induction run with
  | nil => exact .nil _
  | cons first rest ih => exact .cons (fixed_step initial first) (ih (preservation initial first))

theorem infinite_byte_consistency {body} (states : Nat → State) (labels : Nat → Option Event)
    (initial : WellFormed (project (states 0))) (run : Run (AdmissibleStep body) states labels) :
    Run (Step body .fixed) states labels ∧ InfiniteVersionConsistent body (fun n => project (states n)) labels := by
  have formed : ∀ n, WellFormed (project (states n)) := by
    intro n
    induction n with
    | zero => exact initial
    | succ n ih => exact preservation ih (run n)
  exact ⟨fun n => fixed_step (formed n) (run n), Replacement.infinite_soundness initial (fun n => project_step (run n))⟩

end Replacement.WordRunning
