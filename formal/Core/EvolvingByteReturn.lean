import Core.EvolvingBytes
import Core.WordGuarantees
import Core.EvolutionMemoryRecovery

namespace Replacement.EvolvingBytes

theorem relocate_fits (format : EvolutionMemory.Format) (command : Command) :
    WordMemory.Fits (EvolutionMemory.relocate format command) ↔ WordMemory.Fits command := by
  cases command <;> rfl

theorem primitive_width {body s u event} (widths : WordRunning.Widths body)
    (step : AdmissibleStep body s event u) : WordMemory.Fits (EvolutionMemory.commandOf event) := by
  cases step with
  | action t o e p c next active declared bound run => exact widths _ _ _ _ _ _ run
  | begin | finish | publish | load | retire => trivial

theorem object_width {body s u event} (widths : WordRunning.Widths body)
    (step : Objects.Step body s event u) : WordMemory.Fits (EvolutionMemory.commandOf event) := by
  cases step with
  | ordinary u event actual => exact primitive_width widths actual
  | create | retain | release | remove => trivial

theorem system_width {body s u event} (widths : WordRunning.Widths body)
    (step : Objects.SystemStep body s event u) : WordMemory.Fits (EvolutionMemory.commandOf event) := by
  cases step with
  | world u event actual => exact object_width widths actual
  | lifecycle u event actual same => trivial

theorem running_width {body certificate invariants layout held s u event} (widths : WordRunning.Widths body)
    (wf : @EvolutionTrust.WellFormed body certificate invariants layout s)
    (step : EvolutionTrust.Step certificate invariants layout held s event u) :
    WordMemory.Fits (command event) :=
  system_width widths (Evolution.system_step (EvolutionTrust.actual_step wf step).actual)

/-- Every accepted logical continuation has a byte realization. Width is
proved from source bodies, not postulated separately for each resulting heap. -/
theorem realize_history {body certificate invariants layout held before after trace}
    (widths : WordRunning.Widths body)
    (wf : @EvolutionTrust.WellFormed body certificate invariants layout before)
    (run : Execution (EvolutionTrust.Step certificate invariants layout held) before trace after)
    (s : World) (same : project s = before) :
    ∃ u, Execution (Step certificate invariants layout held) s trace u ∧ project u = after ∧ u.format = s.format := by
  induction run generalizing s with
  | nil => exact ⟨s, .nil _, same, rfl⟩
  | @cons before mid after event trace first rest ih =>
    have formed : EvolutionTrust.WellFormed certificate invariants layout (project s) := by rw [same]; exact wf
    have actual : EvolutionTrust.Step certificate invariants layout held (project s) event mid := by rw [same]; exact first
    have fits := (relocate_fits s.format (command event)).mpr (running_width widths formed actual)
    obtain ⟨u, tail, final, format⟩ := ih (EvolutionTrust.preservation wf first)
      (next s event mid) (project_next formed actual fits)
    exact ⟨u, .cons (.running s event mid actual fits) tail, final, format⟩

theorem migration_future {body certificate invariants layout held s after trace}
    (widths : WordRunning.Widths body)
    (wf : @EvolutionTrust.WellFormed body certificate invariants layout (project s))
    (run : Execution (EvolutionTrust.Step certificate invariants layout held) (project s) trace after)
    (format : EvolutionMemory.Format) (defaults : DefaultsFit format) :
    ∃ u, Execution (Step certificate invariants layout held) (migrate s format) trace u ∧
      project u = after ∧ u.format = format :=
  realize_history widths wf run (migrate s format) (migration_preserves_state s format defaults)

theorem private_default (s : World) (format : EvolutionMemory.Format) (defaults : DefaultsFit format)
    (cell : Nat) (unmapped : format.logical cell = none) :
    WordMemory.view (migrate s format).bytes cell = format.default cell := by
  simp only [migrate, WordMemory.view_encode _ (encoded_bounded s format defaults)]
  simp [EvolutionMemory.Format.encode, unmapped]

theorem representation_return (s : World) (format : EvolutionMemory.Format)
    (defaults : DefaultsFit format) (oldDefaults : DefaultsFit s.format) :
    project (migrate (migrate s format) s.format) = project s :=
  (migration_preserves_state (migrate s format) s.format oldDefaults).trans (migration_preserves_state s format defaults)

structure AvailableStep {body : Body} (certificate : ScopeCertificate body) (invariants : RepresentationInvariants)
    (layout : Provider → Entry → Nat) (held : List RollbackCapability) (required : List Key)
    (s : World) (event : Option RunningObservation) (u : World) : Prop where
  actual : Step certificate invariants layout held s event u
  before : Runnable required s.metadata.resident s.metadata.bindings
  after : Runnable required u.metadata.resident u.metadata.bindings
  tiers : u.metadata.tier = s.metadata.tier
  members : u.metadata.admitted = s.metadata.admitted

theorem realize_available {body certificate invariants layout held required n before after trace}
    (widths : WordRunning.Widths body)
    (wf : @EvolutionTrust.WellFormed body certificate invariants layout before)
    (run : Evolution.Steps (EvolutionTrust.AvailableStep certificate invariants layout held required) n before trace after)
    (s : World) (same : project s = before) :
    ∃ u, Evolution.Steps (AvailableStep certificate invariants layout held required) n s trace u ∧
      project u = after ∧ u.format = s.format := by
  induction run generalizing s with
  | nil => exact ⟨s, .nil _, same, rfl⟩
  | @cons n before mid after event trace first rest ih =>
    have formed : EvolutionTrust.WellFormed certificate invariants layout (project s) := by rw [same]; exact wf
    have actual : EvolutionTrust.Step certificate invariants layout held (project s) event mid := by rw [same]; exact first.actual
    have fits := (relocate_fits s.format (command event)).mpr (running_width widths formed actual)
    have projected := project_next formed actual fits
    have previous : Runnable required s.metadata.resident s.metadata.bindings := by
      change Runnable required (project s).running.system.world.machine.resident (project s).running.system.world.machine.bindings
      rw [same]; exact first.before
    have upcoming : Runnable required (next s event mid).metadata.resident (next s event mid).metadata.bindings := first.after
    have tiers : (next s event mid).metadata.tier = s.metadata.tier := by
      change mid.tier = (project s).tier
      rw [same]; exact first.tiers
    have members : (next s event mid).metadata.admitted = s.metadata.admitted := by
      change mid.running.admitted = (project s).running.admitted
      rw [same]; exact first.members
    obtain ⟨u, tail, final, format⟩ := ih (EvolutionTrust.preservation wf first.actual) (next s event mid) projected
    exact ⟨u, .cons ⟨.running s event mid actual fits, previous, upcoming, tiers, members⟩ tail, final, format⟩

/-- A stopped transfer back to the captured format, followed by the complete
retained-binding episode. Current logical data, objects and proof tiers remain. -/
theorem complete_return {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat)
    (widths : WordRunning.Widths body)
    {s current : World} {trace : List RunningObservation} (capability : RollbackCapability)
    (captured : capability.before = s.metadata.bindings) (defaults : DefaultsFit s.format)
    (wf : EvolutionTrust.WellFormed certificate invariants layout (project s))
    (run : Execution (Step certificate invariants layout [capability]) s trace current)
    (quiet : ∀ thread, current.metadata.threads thread = none)
    (ordered : DependentsGone current.metadata.registry capability.transaction.writes)
    (required : List Key)
    (oldProvided : ∀ key ∈ required, touches capability.transaction.writes key → ∃ provider, capability.before key = some provider)
    (runnable : Runnable required current.metadata.resident current.metadata.bindings)
    (id : Nat) (fresh : current.metadata.requests id = none) :
    ∃ final, Evolution.Steps (AvailableStep certificate invariants layout [capability] required)
      ((inversePatch capability.transaction.writes capability.before).length + 4) current
      [.switching (.invoke id capability.transaction.scope), .switching (.response id true)] final ∧
      EvolutionTrust.WellFormed certificate invariants layout (project final) ∧
      final.format = s.format ∧ final.metadata.requests id = none ∧
      final.metadata.tier = current.metadata.tier ∧ final.metadata.admitted = current.metadata.admitted ∧
      final.metadata.objects = current.metadata.objects ∧ final.metadata.references = current.metadata.references ∧
      final.format.decode (WordMemory.view final.bytes) = current.format.decode (WordMemory.view current.bytes) ∧
      (∀ key, touches capability.transaction.writes key → final.metadata.bindings key = capability.before key) ∧
      (∀ key, ¬ touches capability.transaction.writes key → final.metadata.bindings key = current.metadata.bindings key) := by
  obtain ⟨cut, actual⟩ := history wf run
  have quietKeys : Quiescent (project current).running.system.world.machine capability.transaction.writes := by
    intro thread operation active
    change current.metadata.threads thread = some operation at active
    rw [quiet thread] at active
    cases active
  obtain ⟨target, episode, targetWF, closed, tiers, members, objects, references, data, restored, frame⟩ :=
    EvolutionTrust.complete_return certificate invariants layout capability captured wf actual quietKeys ordered
      required oldProvided runnable id fresh
  let migrated := migrate current s.format
  obtain ⟨final, returned, same, format⟩ := realize_available widths cut episode migrated (migration_preserves_state current s.format defaults)
  have epoch : AvailableStep certificate invariants layout [capability] required current none migrated :=
    ⟨.epoch current s.format defaults quiet, runnable, runnable, rfl, rfl⟩
  have first : Evolution.Steps (AvailableStep certificate invariants layout [capability] required) 1 current [] migrated :=
    .cons epoch (.nil _)
  have path := first.append returned
  refine ⟨final, ?_, ?_, format, ?_, ?_, ?_, ?_, ?_, ?_, ?_, ?_⟩
  · have count : 1 + ((inversePatch capability.transaction.writes capability.before).length + 3) =
        (inversePatch capability.transaction.writes capability.before).length + 4 := by omega
    simpa [count] using path
  · rw [same]; exact targetWF
  · change (project final).running.requests id = none
    rw [same]; exact closed
  · change (project final).tier = (project current).tier
    rw [same]; exact tiers
  · change (project final).running.admitted = (project current).running.admitted
    rw [same]; exact members
  · change (project final).running.system.world.objects = (project current).running.system.world.objects
    rw [same]; exact objects
  · change (project final).running.system.world.references = (project current).running.system.world.references
    rw [same]; exact references
  · change (project final).running.system.world.machine.heap = (project current).running.system.world.machine.heap
    rw [same]; exact data
  · change ∀ key, touches capability.transaction.writes key → (project final).running.system.world.machine.bindings key = capability.before key
    rw [same]; exact restored
  · change ∀ key, ¬ touches capability.transaction.writes key → (project final).running.system.world.machine.bindings key = current.metadata.bindings key
    rw [same]; exact frame

end Replacement.EvolvingBytes
