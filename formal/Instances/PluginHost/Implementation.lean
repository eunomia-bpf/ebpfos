import Instances.PluginHost.Progress

namespace Replacement.Plugin.Implementation

open Replacement.Plugin.Objects
abbrev SourceStep := EvolutionTrust.Step scopeCertificate Progress.invariants expectedLayout []
abbrev Machine := EvolutionTrust.World × Nat

/-- A lower-level controller model. The private phase is proof-visible and
adds no operation-path instruction. This is not an extracted C semantics. -/
inductive Step : Machine → Option RunningObservation → Machine → Prop where
  | privateWork (s : EvolutionTrust.World) (n : Nat) (actual : SourceStep s none s) :
      Step (s, n + 1) none (s, n)
  | control (s u : EvolutionTrust.World) (event : Option RunningObservation) (actual : SourceStep s event u)
      (decrease : Evolution.workFuel u.running 7 < Evolution.workFuel s.running 7) : Step (s, 0) event (u, 1)
  | foreign (s u : EvolutionTrust.World) (n : Nat) (event : Option RunningObservation) (actual : SourceStep s event u) :
      Step (s, n) event (u, n)

def bridge : ExecutionBridge Step SourceStep where
  decode := Prod.fst
  simulation := by intro s event u actual; cases actual <;> assumption
  memorySafe := fun s => EvolutionTrust.WellFormed scopeCertificate Progress.invariants expectedLayout s.1 ∧ s.2 ≤ 1
  safeStep := by
    intro s event u safe actual
    cases actual with
    | privateWork world n actual => exact ⟨EvolutionTrust.preservation safe.1 actual, by have bound := safe.2; change n + 1 ≤ 1 at bound; omega⟩
    | control world next event actual decrease => exact ⟨EvolutionTrust.preservation safe.1 actual, Nat.le_refl _⟩
    | foreign world next n event actual => exact ⟨EvolutionTrust.preservation safe.1 actual, safe.2⟩

def progress : EvolutionTrust.PrivateProgress bridge 7 where
  remaining := Prod.snd
  budget := 1
  bounded := fun _ safe => safe.2
  work := fun s _ u => Evolution.workFuel s.1.running 7 ≠ 0 ∧
    (Evolution.workFuel u.1.running 7 < Evolution.workFuel s.1.running 7 ∨
      (Evolution.workFuel u.1.running 7 = Evolution.workFuel s.1.running 7 ∧ u.2 < s.2))
  stable := by
    intro s event u actual same
    cases actual with
    | privateWork => simp
    | control world next event actual decrease => change Evolution.workFuel next.running 7 = Evolution.workFuel world.running 7 at same; omega
    | foreign => exact Nat.le_refl _
  productive := by intro s event u _ selected; exact selected

def initial : EvolutionTrust.World := ⟨Progress.read, fun _ => .native⟩
def promoted : EvolutionTrust.World := { initial with tier := LocalTrust.promote initial.tier ⟨10, 1⟩ }
def aborted : EvolutionTrust.World := ⟨Progress.aborted, promoted.tier⟩
def responded : EvolutionTrust.World := ⟨Progress.responded, promoted.tier⟩

theorem initial_wellFormed : EvolutionTrust.WellFormed scopeCertificate Progress.invariants expectedLayout initial := by
  refine ⟨Progress.read_wellFormed, ?_⟩
  constructor <;> intro obligation relevant classification <;>
    exact LocalTrust.local_obligations (localContracts Progress.invariants _) obligation relevant

private theorem promote : SourceStep initial none promoted := by
  apply EvolutionTrust.Step.promote initial ⟨10, 1⟩
  · intro obligation relevant checked previous
    exact LocalTrust.local_obligations (localContracts Progress.invariants _) obligation relevant
  · intro obligation relevant remaining
    exact LocalTrust.local_obligations (localContracts Progress.invariants _) obligation relevant

private theorem abort : SourceStep promoted none aborted :=
  .running promoted aborted none (Evolution.work_actual Progress.abort_work) rfl rfl
private theorem respond : SourceStep aborted (some (.switching (.response 7 false))) responded :=
  .running aborted responded _ (Evolution.work_actual Progress.respond_work) rfl rfl

private theorem idle {s : EvolutionTrust.World}
    (wf : EvolutionTrust.WellFormed scopeCertificate Progress.invariants expectedLayout s) : SourceStep s none s :=
  .running s s none (EvolutionTrust.idle wf.running) rfl rfl

def states : Nat → Machine
  | 0 => (initial, 1)
  | 1 => (promoted, 1)
  | 2 => (promoted, 0)
  | 3 => (aborted, 1)
  | 4 => (aborted, 0)
  | _ + 5 => (responded, 1)
def labels : Nat → Option RunningObservation
  | 4 => some (.switching (.response 7 false))
  | _ => none

theorem run : Run Step states labels := by
  intro n
  have promotedWF := EvolutionTrust.preservation initial_wellFormed promote
  have abortedWF := EvolutionTrust.preservation promotedWF abort
  cases n with
  | zero => exact .foreign initial promoted 1 none promote
  | succ n => cases n with
    | zero => exact .privateWork promoted 0 (idle promotedWF)
    | succ n => cases n with
      | zero => exact .control promoted aborted none abort (Evolution.work_decreases Progress.abort_work)
      | succ n => cases n with
        | zero => exact .privateWork aborted 0 (idle abortedWF)
        | succ n => cases n with
          | zero => exact .control aborted responded _ respond (Evolution.work_decreases Progress.respond_work)
          | succ n => exact .foreign responded responded 1 none (idle (EvolutionTrust.preservation abortedWF respond))

private theorem selected (n : Nat) (which : n = 1 ∨ n = 2 ∨ n = 3 ∨ n = 4) :
    EvolutionTrust.implementationWork progress states labels n := by
  rcases which with rfl | rfl | rfl | rfl <;>
    simp [EvolutionTrust.implementationWork, Evolution.Response.seen, Evolution.Response.responds, labels,
      progress, states, initial, promoted, aborted, responded, Evolution.workFuel, Progress.read, Progress.prepared,
      Progress.aborted, Progress.responded, Progress.preparedRequest, Progress.request, Evolution.invocation,
      Evolution.requestOnly, put]

theorem bounded_turns : FairProgress.BoundedTurns (fun n => HiddenProgress.rank progress.budget
    (EvolutionTrust.primary bridge 7 states labels n) (progress.remaining (states n)))
    (EvolutionTrust.implementationWork progress states labels) 2 := by
  intro n pending
  cases n with
  | zero => exact ⟨1, by omega, by omega, selected 1 (Or.inl rfl)⟩
  | succ n => cases n with
    | zero => exact ⟨1, by omega, by omega, selected 1 (Or.inl rfl)⟩
    | succ n => cases n with
      | zero => exact ⟨2, by omega, by omega, selected 2 (Or.inr (Or.inl rfl))⟩
      | succ n => cases n with
        | zero => exact ⟨3, by omega, by omega, selected 3 (Or.inr (Or.inr (Or.inl rfl)))⟩
        | succ n => cases n with
          | zero => exact ⟨4, by omega, by omega, selected 4 (Or.inr (Or.inr (Or.inr rfl)))⟩
          | succ n => simp [HiddenProgress.rank, progress, EvolutionTrust.primary, Evolution.Response.traceFuel,
              bridge, states, responded, Progress.responded, Evolution.workFuel, Evolution.requestOnly, put] at pending

theorem response_after_hidden_work :
    (∃ turn decision, turn < 10 ∧ labels turn = some (.switching (.response 7 decision))) ∧
    (bridge.decode (states 5)).tier ⟨10, 1⟩ = .verified ∧
    (bridge.decode (states 5)).running.system.world.machine.heap 40 = 11 := by
  have response := EvolutionTrust.bounded_endpoint progress states labels 2 ⟨initial_wellFormed, by decide⟩ initial_wellFormed
    (by simp [bridge, states, initial, Progress.read, Progress.prepared, Evolution.requestOnly, put]) run bounded_turns
  refine ⟨?_, by simp [bridge, states, responded, promoted, LocalTrust.promote], rfl⟩
  simpa [HiddenProgress.rank, progress, EvolutionTrust.primary, Evolution.Response.traceFuel, Evolution.Response.seen,
    bridge, states, initial, Progress.read, Progress.prepared, Progress.preparedRequest, Progress.request,
    Evolution.invocation, Evolution.workFuel, Evolution.requestOnly, put] using response

end Replacement.Plugin.Implementation
