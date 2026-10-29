import Core.RuleSelection
import Instances.PluginHost.Model

namespace Replacement.Plugin.Rules
open RuleSelection

structure Context where
  task : Nat
  cgroup : Nat
  object : Nat
  sample : Nat

/-- Versions remain unbound. Even equal task/cgroup/object identities may
select different code through a different stable sampling context. -/
def rule (context : Context) : Choice :=
  ⟨.policy context.cgroup, fun _ => some (if context.sample % 2 = 0 then v1 else v2)⟩

def alternate (context : Context) : Choice :=
  ⟨.policy context.cgroup, fun _ => some (if context.sample % 2 = 0 then v2 else v1)⟩

theorem same_object_different_choice :
    (rule ⟨1, 10, 7, 0⟩).scope = (rule ⟨1, 10, 7, 1⟩).scope ∧
    (rule ⟨1, 10, 7, 0⟩).entries 0 = some v1 ∧
    (rule ⟨1, 10, 7, 1⟩).entries 0 = some v2 := ⟨rfl, rfl, rfl⟩

/-- The existing unmediated plugin bodies instantiate inherited operation
and queued-work selection, independently of the rule vocabulary. -/
theorem histories {s u : RuleSelection.State Context Heap} {trace}
    (wf : RuleSelection.WellFormed s)
    (run : Execution (RuleSelection.Step (memoryBody body) .live) s trace u) :
    RuleSelection.WellFormed u ∧ Execution (RuleSelection.Step (memoryBody body) .fixed) s trace u :=
  RuleSelection.consistency wf run

def context : Context := ⟨1, 10, 7, 0⟩
def cached : Cache Context := ⟨0, context, rule context⟩
def task : Task := ⟨0, rule context, 0⟩
def initial : RuleSelection.State Context Heap :=
  ⟨0, rule, fun _ => none, fun _ => none, fun _ => none, fun _ => none, fun _ => 0, fun _ => True⟩
def resolved := {initial with caches := put initial.caches 0 (some cached)}
def begun := {resolved with origins := put resolved.origins 0 (some ⟨cached, 0, .syscall⟩), active := put resolved.active 0 (some task)}
def pending := {begun with queued := put begun.queued 7 (some task)}
def returned := {pending with active := put pending.active 0 none}
def changed := {returned with epoch := returned.epoch + 1, rule := alternate}
def resumed := {changed with active := put changed.active 1 (some task), queued := put changed.queued 7 none}
def final := {resumed with active := put resumed.active 1 (some {task with localState := 1})}
def inheritedTrace : List (RuleSelection.Event (Command × Nat)) :=
  [.begin 0 0 0 (.policy 10) 0 .syscall, .queued 0 7, .finish 0 0,
   .resumed 0 7 1, .action 1 0 (.policy 10) 0 v1 (.emit 1, 1)]

theorem initial_wellFormed : RuleSelection.WellFormed initial := by
  constructor <;> intro key value found <;> cases found

/-- A complete nonempty history resolves once, queues, finishes the parent,
changes the rule, resumes elsewhere and still emits the old version's answer.
The inner context would select differently if incorrectly re-resolved. -/
theorem deferred_after_update :
    (changed.rule context).entries 0 = some v2 ∧
    Execution (RuleSelection.Step (memoryBody body) .live) initial inheritedTrace final := by
  refine ⟨rfl, ?_⟩
  unfold inheritedTrace
  refine Execution.cons (step := RuleSelection.Step (memoryBody body) .live) (RuleSelection.Step.resolve (body := memoryBody body) (mode := .live) initial 0 context rfl (by intro t task origin active; cases active)
    (by intro e p selected; trivial)) ?_
  refine Execution.cons (step := RuleSelection.Step (memoryBody body) .live) (RuleSelection.Step.begin resolved 0 0 0 cached .syscall rfl rfl rfl rfl) ?_
  refine Execution.cons (step := RuleSelection.Step (memoryBody body) .live) (RuleSelection.Step.enqueue begun 0 7 task 0 rfl rfl) ?_
  refine Execution.cons (step := RuleSelection.Step (memoryBody body) .live) (RuleSelection.Step.finish pending 0 task rfl) ?_
  refine Execution.cons (step := RuleSelection.Step (memoryBody body) .live) (RuleSelection.Step.update returned alternate) ?_
  refine Execution.cons (step := RuleSelection.Step (memoryBody body) .live) (RuleSelection.Step.resume changed 7 1 task rfl rfl) ?_
  refine Execution.cons (step := RuleSelection.Step (memoryBody body) .live) (RuleSelection.Step.action resumed 1 task ⟨2, 99, 88, 1⟩ 0 v1 (.emit 1, 1) resumed.resource 1
    rfl rfl ?_) (Execution.nil _)
  exact ⟨Or.inr ⟨rfl, rfl, rfl⟩, rfl, rfl⟩

theorem deferred_consistent : RuleSelection.VersionConsistent (memoryBody body) initial inheritedTrace :=
  RuleSelection.guarantee_one initial_wellFormed deferred_after_update.2

end Replacement.Plugin.Rules
