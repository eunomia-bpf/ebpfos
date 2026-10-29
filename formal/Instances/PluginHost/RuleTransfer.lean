import Core.RuleTransfer
import Instances.PluginHost.NativeGraph
import Instances.PluginHost.RuleSelection

namespace Replacement.Plugin.RuleEpoch
open RuleSelection NativeArena NativePointer PointerTransfer

/-- The already checked rule-change history has no active parent, yet still
holds its callback. It may invalidate a cache, but cannot move the graph. -/
theorem cache_quiet_not_drained : Quiet Rules.changed 0 ∧ ¬ RuleTransfer.Drained Rules.changed := by
  have idle : ∀ thread, Rules.changed.active thread = none := by
    intro thread
    by_cases same : thread = 0 <;>
      simp [Rules.changed, Rules.returned, Rules.pending, Rules.begun, Rules.resolved, Rules.initial, put, same]
  refine ⟨?_, RuleTransfer.queued_blocks_transfer (s := Rules.changed) (slot := 7) (task := Rules.task) rfl⟩
  intro thread task origin active found
  rw [idle thread] at active
  cases active

/-- Concrete scalar/next/interior field kinds, the native allocation result,
root conversion and the new policy epoch are joined in one cold transition. -/
theorem prepare_epoch {Observation objects} (body : Behavior RuleTransfer.Resource Observation)
    (s : RuleSelection.State Rules.Context RuleTransfer.Resource) (rule : Rules.Context → Choice)
    (wf : RuleSelection.WellFormed s) (drained : RuleTransfer.Drained s)
    (old next : Placement objects 3) (after : Arena) (valid : Valid s.resource.arena)
    (allocated : reserve s.resource.arena valid NativeGraph.extended = some (next, after))
    (owned : old.base + (old.layout.capacity + 1) * objects ≤ s.resource.arena.next)
    (values : Fin objects → Word) (links interior : Fin objects → Reference objects 3)
    (roots : List (Reference objects 3))
    (represented : Represents old (NativeGraph.graph values links interior) s.resource.memory)
    (rooted : s.resource.roots = roots.map (encode old)) :
    let result := RuleTransfer.publish s rule
      (RuleTransfer.prepared old next NativeGraph.extended after NativeGraph.kind s.resource)
    RuleTransfer.Step body .live s none result ∧ RuleSelection.WellFormed result ∧
      Valid result.resource.arena ∧
      Represents next (NativeGraph.graph values links interior) result.resource.memory ∧
      result.resource.roots = roots.map (encode next) := by
  have correct := RuleTransfer.allocated_graph s rule old NativeGraph.extended next after NativeGraph.kind
    valid allocated owned (NativeGraph.graph values links interior) roots
    (NativeGraph.typed values links interior) represented rooted
  exact ⟨.upgrade s rule objects 3 old NativeGraph.extended next after NativeGraph.kind drained valid allocated owned,
    RuleTransfer.publish_preserves wf drained _ _, correct.1, correct.2.1, correct.2.2.1⟩

theorem return_epoch {Observation objects} (body : Behavior RuleTransfer.Resource Observation)
    (s : RuleSelection.State Rules.Context RuleTransfer.Resource) (rule : Rules.Context → Choice)
    (wf : RuleSelection.WellFormed s) (drained : RuleTransfer.Drained s)
    (current original : Placement objects 3) (separate : Separated original current)
    (oldOwned : original.base + (original.layout.capacity + 1) * objects ≤ s.resource.arena.next)
    (currentOwned : current.base + (current.layout.capacity + 1) * objects ≤ s.resource.arena.next)
    (values : Fin objects → Word) (links interior : Fin objects → Reference objects 3)
    (roots : List (Reference objects 3))
    (represented : Represents current (NativeGraph.graph values links interior) s.resource.memory)
    (rooted : s.resource.roots = roots.map (encode current)) :
    let result := RuleTransfer.publish s rule (RuleTransfer.returned current original NativeGraph.kind s.resource)
    RuleTransfer.Step body .live s none result ∧ RuleSelection.WellFormed result ∧
      Represents original (NativeGraph.graph values links interior) result.resource.memory ∧
      result.resource.roots = roots.map (encode original) ∧ result.resource.arena = s.resource.arena := by
  have correct := RuleTransfer.retained_graph s rule current original NativeGraph.kind separate
    (NativeGraph.graph values links interior) roots (NativeGraph.typed values links interior) represented rooted
  exact ⟨.returnTo s rule objects 3 current original NativeGraph.kind drained separate oldOwned currentOwned,
    RuleTransfer.publish_preserves wf drained _ _, correct⟩

end Replacement.Plugin.RuleEpoch
