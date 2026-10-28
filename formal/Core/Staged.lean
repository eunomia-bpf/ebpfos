import Core.Linearization
import Core.System

namespace Replacement

inductive RunningObservation where
  | operation (event : Event)
  | switching (event : SwitchObservation)

def operationObservation : RunningObservation → Option Event
  | .operation e => some e
  | .switching _ => none

def switchObservation : RunningObservation → Option SwitchObservation
  | .operation _ => none
  | .switching e => some e

/-- Actual operations, dependency leases and staged requests share one table. -/
structure StagedSystem where
  system : SystemState
  switches : SwitchMachine
  shared : system.machine.bindings = switches.bindings

inductive StagedStep (body : Body) : StagedSystem → Option RunningObservation → StagedSystem → Prop where
  | operation (s u : StagedSystem) (a : Option Event)
      (step : SystemStep body s.system a u.system) (same : u.switches = s.switches) :
      StagedStep body s (a.map RunningObservation.operation) u
  | switching (s u : StagedSystem) (a : Option SwitchObservation)
      (step : SwitchStep s.switches a u.switches)
      (running : u.system = s.system ∨ SystemStep body s.system none u.system) :
      StagedStep body s (a.map RunningObservation.switching) u

theorem reference_stutter (body : Body) (s : State) : Step body .fixed s none s :=
  .publish s ⟨.global, [], s.bindings, []⟩

theorem admissible_stutter (body : Body) (s : State) (wf : WellFormed s) :
    AdmissibleStep body s none s := by
  let tx : Transaction := ⟨.global, [], s.bindings, []⟩
  exact .publish s tx (by simp [tx, Scoped]) (by simp [tx, ObjectBound])
    (by simp [tx, Quiescent, touches]) (by simp [tx, ResolutionMatches]) wf.1

theorem system_admissible_projection {body : Body} {s u : SystemState} {a : Option Event}
    (wf : SystemWellFormed s) (step : SystemStep body s a u) :
    AdmissibleStep body s.machine a u.machine := by
  cases step with
  | thread u a step registry => exact step
  | link u step lifecycle => exact step
  | lifecycle u a step same => simpa [same] using admissible_stutter body s.machine wf.1

theorem staged_step_projections {body : Body} {s u : StagedSystem} {a : Option RunningObservation}
    (wf : SystemWellFormed s.system) (step : StagedStep body s a u) :
    AdmissibleStep body s.system.machine (a.bind operationObservation) u.system.machine ∧
    AtomicStep (atomicView s.switches) (a.bind switchObservation) (atomicView u.switches) ∧
    SystemWellFormed u.system := by
  cases step with
  | operation u event step same =>
    have actual := system_admissible_projection wf step
    have next := (system_simulation wf (.cons step (.nil _))).2
    refine ⟨?_, ?_, next⟩
    · cases event <;> simpa [operationObservation] using actual
    · cases event <;> simpa [switchObservation, same] using AtomicStep.idle (atomicView s.switches)
  | switching u event step running =>
    have main : AdmissibleStep body s.system.machine none u.system.machine ∧ SystemWellFormed u.system := by
      rcases running with same | advance
      · simpa [same] using And.intro (admissible_stutter body s.system.machine wf.1) wf
      · exact ⟨system_admissible_projection wf advance, (system_simulation wf (.cons advance (.nil _))).2⟩
    refine ⟨?_, ?_, main.2⟩
    · cases event <;> simpa [operationObservation] using main.1
    · cases event <;> simpa [switchObservation] using switch_simulation step

theorem staged_running_guarantees {body : Body} {s u : StagedSystem} {trace : List RunningObservation}
    (wf : SystemWellFormed s.system) (run : Execution (StagedStep body) s trace u) :
    Execution (Step body .fixed) s.system.machine (trace.filterMap operationObservation) u.system.machine ∧
    Execution AtomicStep (atomicView s.switches) (trace.filterMap switchObservation) (atomicView u.switches) ∧
    SystemWellFormed u.system := by
  induction run with
  | nil => exact ⟨.nil _, .nil _, wf⟩
  | @cons s mid u a trace step rest ih =>
    obtain ⟨main, atomic, next⟩ := staged_step_projections wf step
    obtain ⟨mainRest, atomicRest, final⟩ := ih next
    have mainAll := Execution.cons (fixed_step wf.1 main) mainRest
    have atomicAll := Execution.cons atomic atomicRest
    refine ⟨?_, ?_, final⟩
    · cases a with
      | none => simpa using mainAll
      | some event => cases event <;> simpa [operationObservation] using mainAll
    · cases a with
      | none => simpa using atomicAll
      | some event => cases event <;> simpa [switchObservation] using atomicAll

end Replacement
