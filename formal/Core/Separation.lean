import Core.Soundness

namespace Replacement

/-- None denotes a declared shared address; every other address is private to
one scope. This is a static classification, never consulted by execute. -/
abbrev Regions := Address → Option Scope

def Visible (regions : Regions) (sc : Scope) (a : Address) : Prop :=
  regions a = none ∨ regions a = some sc

instance visibleDecidable (regions : Regions) (sc : Scope) (a : Address) :
    Decidable (Visible regions sc a) := by unfold Visible; infer_instance

def heapView (regions : Regions) (sc : Scope) (h : Heap) : Heap :=
  fun a => if Visible regions sc a then h a else 0

def Access (regions : Regions) (sc : Scope) : Command → Prop
  | .read a => Visible regions sc a
  | .write a _ => Visible regions sc a
  | .emit _ | .pure => True

structure ScopeCertificate (body : Body) where
  regions : Regions
  admitted : Scope → Provider → Prop
  footprint : ∀ sc p e l c r n, admitted sc p → body p e l c r n → Access regions sc c

def ScopeAdmitted {body : Body} (cert : ScopeCertificate body) (s : State) : Prop :=
  ∀ k p, s.bindings k = some p → cert.admitted k.scope p

def SeparatedStep {body : Body} (cert : ScopeCertificate body)
    (s : State) (a : Option Event) (u : State) : Prop :=
  AdmissibleStep body s a u ∧ ScopeAdmitted cert s ∧ ScopeAdmitted cert u

/-- No read of an invisible address is introduced by the proof. -/
theorem execute_projection (regions : Regions) (sc : Scope) (h : Heap)
    (c : Command) (access : Access regions sc c) :
    heapView regions sc (execute c h).1 = (execute c (heapView regions sc h)).1 ∧
    (execute c h).2 = (execute c (heapView regions sc h)).2 := by
  cases c with
  | pure => exact ⟨rfl, rfl⟩
  | emit v => exact ⟨rfl, rfl⟩
  | read a =>
    change Visible regions sc a at access
    exact ⟨rfl, by simp [execute, heapView, access]⟩
  | write a v =>
    change Visible regions sc a at access
    refine ⟨?_, rfl⟩
    funext b
    by_cases hb : b = a
    · subst b; simp [execute, heapView, put, access, Access]
    · simp [execute, heapView, put, hb]

/-- Relational non-interference for an own command: changing all invisible
memory cannot change its result or its updated visible memory. -/
theorem local_noninterference (regions : Regions) (sc : Scope) (h k : Heap)
    (c : Command) (access : Access regions sc c)
    (same : heapView regions sc h = heapView regions sc k) :
    (execute c h).2 = (execute c k).2 ∧
    heapView regions sc (execute c h).1 = heapView regions sc (execute c k).1 := by
  obtain ⟨hm, hr⟩ := execute_projection regions sc h c access
  obtain ⟨km, kr⟩ := execute_projection regions sc k c access
  exact ⟨hr.trans ((congrArg (fun v => (execute c v).2) same).trans kr.symm),
    hm.trans ((congrArg (fun v => (execute c v).1) same).trans km.symm)⟩

structure LocalOperation where
  boundary : Boundary
  entries : List Entry
  snapshot : Entry → Option Provider
  localState : Nat

def localize (o : Operation) : LocalOperation :=
  ⟨o.boundary, o.entries, fun e => o.snapshot ⟨o.scope, e⟩, o.localState⟩

def selectOperation (sc : Scope) (o : Option Operation) : Option LocalOperation :=
  o.bind fun v => if v.scope = sc then some (localize v) else none

def scopeThreads (sc : Scope) (threads : ThreadId → Option Operation) :=
  fun t => selectOperation sc (threads t)

structure ScopeState where
  bindings : Entry → Option Provider
  heap : Heap
  threads : ThreadId → Option LocalOperation

def scopeView (regions : Regions) (sc : Scope) (s : State) : ScopeState :=
  ⟨fun e => s.bindings ⟨sc, e⟩, heapView regions sc s.heap,
    scopeThreads sc s.threads⟩

def eventScope : Event → Scope
  | .begin _ sc _ => sc
  | .action _ sc _ _ _ _ => sc
  | .finish _ sc => sc

def scopeLabel (sc : Scope) (a : Option Event) : Option Event :=
  a.bind fun e => if eventScope e = sc then some e else none

/-- An independent system running only this scope's operations. Its only
external memory transitions are writes to declared shared addresses. -/
inductive IsolatedStep (body : Body) (regions : Regions) (sc : Scope) :
    ScopeState → Option Event → ScopeState → Prop where
  | idle (s : ScopeState) : IsolatedStep body regions sc s none s
  | begin (s : ScopeState) (t : ThreadId) (kind : Boundary) (entries : List Entry)
      (idle : s.threads t = none) :
      IsolatedStep body regions sc s (some (.begin t sc kind))
        { s with threads := put s.threads t (some ⟨kind, entries, s.bindings, 0⟩) }
  | action (s : ScopeState) (t : ThreadId) (o : LocalOperation) (e : Entry)
      (p : Provider) (c : Command) (next : Nat) (active : s.threads t = some o)
      (declared : e ∈ o.entries) (bound : o.snapshot e = some p)
      (run : body p e o.localState c (execute c s.heap).2 next) :
      IsolatedStep body regions sc s (some (.action t sc e p c (execute c s.heap).2))
        { s with heap := (execute c s.heap).1, threads := put s.threads t (some { o with localState := next }) }
  | finish (s : ScopeState) (t : ThreadId) (o : LocalOperation)
      (active : s.threads t = some o) :
      IsolatedStep body regions sc s (some (.finish t sc)) { s with threads := put s.threads t none }
  | rebind (s : ScopeState) (next : Entry → Option Provider) :
      IsolatedStep body regions sc s none { s with bindings := next }
  | shared (s : ScopeState) (a v : Nat) (declared : regions a = none) :
      IsolatedStep body regions sc s none { s with heap := put s.heap a v }

@[simp] theorem select_put (sc : Scope) (threads : ThreadId → Option Operation)
    (t : ThreadId) (value : Option Operation) :
    (fun j => selectOperation sc (put threads t value j)) =
      put (fun j => selectOperation sc (threads j)) t (selectOperation sc value) := by
  funext j
  by_cases hj : j = t <;> simp [put, hj]

theorem scopeThreads_put (sc : Scope) (threads : ThreadId → Option Operation)
    (t : ThreadId) (value : Option Operation) :
    scopeThreads sc (put threads t value) = put (scopeThreads sc threads) t (selectOperation sc value) :=
  select_put sc threads t value

theorem put_current {A B : Type} [DecidableEq A] (f : A → B) (a : A) (v : B)
    (same : f a = v) : put f a v = f := by
  funext b
  by_cases hb : b = a <;> simp [put, hb, same]

theorem invisible_write (regions : Regions) (sc : Scope) (h : Heap) (a v : Nat)
    (invisible : ¬ Visible regions sc a) :
    heapView regions sc (put h a v) = heapView regions sc h := by
  funext b
  by_cases hb : b = a
  · subst b; simp [heapView, invisible]
  · simp [heapView, put, hb]

/-- One real shared-memory step projects to an own fixed-view step, a declared
shared environment step, or a stutter. No simulation premise is assumed. -/
theorem scope_step {body : Body} (cert : ScopeCertificate body) (sc : Scope)
    {s u : State} {a : Option Event} (wf : WellFormed s)
    (admitted : ScopeAdmitted cert s) (step : AdmissibleStep body s a u) :
    IsolatedStep body cert.regions sc (scopeView cert.regions sc s) (scopeLabel sc a)
      (scopeView cert.regions sc u) := by
  cases step with
  | begin t other kind entries idle ready =>
    by_cases eq : other = sc
    · subst other
      have h := IsolatedStep.begin (body := body) (regions := cert.regions) (sc := sc)
        (scopeView cert.regions sc s) t kind entries (by simp [scopeView, scopeThreads, idle, selectOperation])
      simpa [scopeView, scopeLabel, eventScope, scopeThreads_put, selectOperation, localize] using h
    · have h := IsolatedStep.idle (body := body) (regions := cert.regions) (sc := sc) (scopeView cert.regions sc s)
      have unchanged : put (scopeThreads sc s.threads) t none = scopeThreads sc s.threads :=
        put_current _ _ _ (by simp [scopeThreads, idle, selectOperation])
      simpa [scopeView, scopeLabel, eventScope, scopeThreads_put, selectOperation, eq, unchanged] using h
  | action t o e p c next active declared bound run =>
    have access := cert.footprint o.scope p e o.localState c _ next (admitted _ _ bound) run
    by_cases eq : o.scope = sc
    · have mem := execute_projection cert.regions sc s.heap c (eq ▸ access)
      have h := IsolatedStep.action (body := body) (regions := cert.regions) (sc := sc)
        (scopeView cert.regions sc s) t (localize o) e p c next
        (by simp [scopeView, scopeThreads, active, selectOperation, eq]) declared
        ((wf.2 t o active e declared).trans bound)
        (by simpa [scopeView, mem.2, localize] using run)
      simpa [scopeView, scopeLabel, eventScope, scopeThreads_put, selectOperation, localize, eq, mem.1, mem.2] using h
    · have ht : scopeThreads sc (put s.threads t (some { o with localState := next })) =
          scopeThreads sc s.threads := by
        rw [scopeThreads_put]
        funext j
        by_cases hj : j = t
        · subst j; simp [put, scopeThreads, selectOperation, eq, active]
        · simp [put, hj]
      cases c with
      | read addr =>
        simpa [scopeView, scopeLabel, eventScope, eq, execute, ht] using
          (IsolatedStep.idle (body := body) (regions := cert.regions) (sc := sc) (scopeView cert.regions sc s))
      | pure =>
        simpa [scopeView, scopeLabel, eventScope, eq, execute, ht] using
          (IsolatedStep.idle (body := body) (regions := cert.regions) (sc := sc) (scopeView cert.regions sc s))
      | emit v =>
        simpa [scopeView, scopeLabel, eventScope, eq, execute, ht] using
          (IsolatedStep.idle (body := body) (regions := cert.regions) (sc := sc) (scopeView cert.regions sc s))
      | write addr v =>
        by_cases shared : cert.regions addr = none
        · have mem := (execute_projection cert.regions sc s.heap (.write addr v)
              (Or.inl shared)).1
          simpa [scopeView, scopeLabel, eventScope, eq, execute, ht] using
            (show IsolatedStep body cert.regions sc (scopeView cert.regions sc s) none
              { scopeView cert.regions sc s with heap := heapView cert.regions sc (put s.heap addr v) } from
              by rw [show heapView cert.regions sc (put s.heap addr v) = put (heapView cert.regions sc s.heap) addr v from mem]
                 exact .shared _ addr v shared)
        · have invisible : ¬ Visible cert.regions sc addr := by
            intro visible
            rcases access with ha | ha
            · exact shared ha
            · rcases visible with hv | hv
              · exact shared hv
              · exact eq (Option.some.inj (ha.symm.trans hv))
          have mem := invisible_write cert.regions sc s.heap addr v invisible
          simpa [scopeView, scopeLabel, eventScope, eq, execute, ht, mem] using
            (IsolatedStep.idle (body := body) (regions := cert.regions) (sc := sc) (scopeView cert.regions sc s))
  | finish t o active =>
    by_cases eq : o.scope = sc
    · have h := IsolatedStep.finish (body := body) (regions := cert.regions) (sc := sc)
        (scopeView cert.regions sc s) t (localize o)
        (by simp [scopeView, scopeThreads, active, selectOperation, eq])
      simpa [scopeView, scopeLabel, eventScope, scopeThreads_put, selectOperation, eq] using h
    · have ht : scopeThreads sc (put s.threads t none) =
          scopeThreads sc s.threads := by
        rw [scopeThreads_put]
        funext j
        by_cases hj : j = t
        · subst j; simp [put, scopeThreads, selectOperation, eq, active]
        · simp [put, hj]
      simpa [scopeView, scopeLabel, eventScope, eq, ht] using
        (IsolatedStep.idle (body := body) (regions := cert.regions) (sc := sc) (scopeView cert.regions sc s))
  | publish tx scopeOk objects quiet coherent loaded =>
    simpa [scopeView, scopeLabel] using
      (IsolatedStep.rebind (body := body) (regions := cert.regions) (sc := sc)
        (scopeView cert.regions sc s) (fun e => applyPatch tx.writes s.bindings ⟨sc, e⟩))
  | load p =>
    simpa [scopeView, scopeLabel] using
      (IsolatedStep.idle (body := body) (regions := cert.regions) (sc := sc) (scopeView cert.regions sc s))
  | retire p quiet =>
    simpa [scopeView, scopeLabel] using
      (IsolatedStep.idle (body := body) (regions := cert.regions) (sc := sc) (scopeView cert.regions sc s))

/-- Whole-trace refinement into a system that has no foreign threads or
foreign private state. Shared writes are its explicitly declared environment. -/
theorem per_scope_refinement {body : Body} (cert : ScopeCertificate body) (sc : Scope)
    {s u : State} {trace : List Event} (wf : WellFormed s)
    (run : Execution (SeparatedStep cert) s trace u) :
    Execution (IsolatedStep body cert.regions sc) (scopeView cert.regions sc s)
      (trace.filter (fun e => eventScope e == sc)) (scopeView cert.regions sc u) := by
  induction run with
  | nil => exact .nil _
  | @cons s mid u a trace step rest ih =>
    have next := ih (preservation wf step.1)
    have hs := scope_step cert sc wf step.2.1 step.1
    have composed := Execution.cons hs next
    cases a with
    | none => simpa [scopeLabel] using composed
    | some e =>
      by_cases he : eventScope e = sc <;> simpa [scopeLabel, he] using composed

end Replacement
