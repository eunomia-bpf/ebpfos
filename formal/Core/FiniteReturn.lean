import Core.FiniteRecords
import Core.EvolvingByteReturn

namespace Replacement.FiniteTransfer

def prepared (s : EvolvingBytes.World) (format : EvolutionMemory.Format)
    (target : Bytes.Memory) (plan : List Move) : EvolvingBytes.World :=
  ⟨format, s.metadata, copy s.bytes plan target⟩

theorem prepared_eq (s : EvolvingBytes.World) (format : EvolutionMemory.Format)
    (defaults : EvolvingBytes.DefaultsFit format) (target : Bytes.Memory) (plan : List Move)
    (unique : (targets plan).Nodup) (values : Valid s format plan) (ready : Ready s format target plan) :
    prepared s format target plan = EvolvingBytes.migrate s format := by
  have same := exact s.bytes target (EvolvingBytes.migrate s format).bytes plan unique
    (fun move included => (values move included).trans (migrated_word s format defaults move.target).symm)
    (fun cell outside => (ready cell outside).trans (migrated_word s format defaults cell).symm)
  exact congrArg (fun bytes => EvolvingBytes.World.mk format s.metadata bytes) same

theorem preserves_state (s : EvolvingBytes.World) (format : EvolutionMemory.Format)
    (defaults : EvolvingBytes.DefaultsFit format) (target : Bytes.Memory) (plan : List Move)
    (unique : (targets plan).Nodup) (values : Valid s format plan) (ready : Ready s format target plan) :
    EvolvingBytes.project (prepared s format target plan) = EvolvingBytes.project s := by
  rw [prepared_eq s format defaults target plan unique values ready]
  exact EvolvingBytes.migration_preserves_state s format defaults

/-- Every accepted source continuation has a byte realization after the
finite transfer. It is not just a preservation result for stopped heaps. -/
theorem future {body certificate invariants layout held s after trace}
    (widths : WordRunning.Widths body)
    (wf : @EvolutionTrust.WellFormed body certificate invariants layout (EvolvingBytes.project s))
    (run : Execution (EvolutionTrust.Step certificate invariants layout held) (EvolvingBytes.project s) trace after)
    (format : EvolutionMemory.Format) (defaults : EvolvingBytes.DefaultsFit format)
    (target : Bytes.Memory) (plan : List Move) (unique : (targets plan).Nodup)
    (values : Valid s format plan) (ready : Ready s format target plan) :
    ∃ u, Execution (EvolvingBytes.Step certificate invariants layout held) (prepared s format target plan) trace u ∧
      EvolvingBytes.project u = after ∧ u.format = format := by
  rw [prepared_eq s format defaults target plan unique values ready]
  exact EvolvingBytes.migration_future widths wf run format defaults

/-- Runnable entries, object references and current proof tiers are unchanged
by the finite stopped transfer. These are facts, not loop-time checks. -/
theorem availability (s : EvolvingBytes.World) (format : EvolutionMemory.Format)
    (target : Bytes.Memory) (plan : List Move) (required : List Key)
    (runnable : Runnable required s.metadata.resident s.metadata.bindings) :
    Runnable required (prepared s format target plan).metadata.resident (prepared s format target plan).metadata.bindings ∧
    (prepared s format target plan).metadata = s.metadata := ⟨runnable, rfl⟩

/-- The finite plan implements the first epoch of an available rollback
witness while keeping the held code and currently admitted tiers. -/
theorem available_epoch {body certificate invariants layout held required}
    (s : EvolvingBytes.World) (format : EvolutionMemory.Format) (defaults : EvolvingBytes.DefaultsFit format)
    (target : Bytes.Memory) (plan : List Move) (unique : (targets plan).Nodup)
    (values : Valid s format plan) (ready : Ready s format target plan)
    (quiet : ∀ thread, s.metadata.threads thread = none)
    (runnable : Runnable required s.metadata.resident s.metadata.bindings) :
    @EvolvingBytes.AvailableStep body certificate invariants layout held required
      s none (prepared s format target plan) :=
  ⟨epoch s format defaults target plan unique values ready quiet, runnable, runnable, rfl, rfl⟩

theorem available_future {body certificate invariants layout held required s after trace n}
    (widths : WordRunning.Widths body)
    (wf : @EvolutionTrust.WellFormed body certificate invariants layout (EvolvingBytes.project s))
    (run : Evolution.Steps (EvolutionTrust.AvailableStep certificate invariants layout held required)
      n (EvolvingBytes.project s) trace after)
    (format : EvolutionMemory.Format) (defaults : EvolvingBytes.DefaultsFit format)
    (target : Bytes.Memory) (plan : List Move) (unique : (targets plan).Nodup)
    (values : Valid s format plan) (ready : Ready s format target plan) :
    ∃ u, Evolution.Steps (EvolvingBytes.AvailableStep certificate invariants layout held required)
      n (prepared s format target plan) trace u ∧ EvolvingBytes.project u = after ∧ u.format = format := by
  exact EvolvingBytes.realize_available widths wf run (prepared s format target plan)
    (preserves_state s format defaults target plan unique values ready)

theorem source_agreement (one two target : Bytes.Memory) (plan : List Move)
    (same : ∀ move ∈ plan, move.input.value one = move.input.value two) :
    copy one plan target = copy two plan target := by
  induction plan generalizing target with
  | nil => rfl
  | cons move rest ih =>
    rw [copy, copy, same move (by simp)]
    exact ih _ (fun item member => same item (List.mem_cons_of_mem move member))

/-- Return ignores added fields and any other source bytes that its retained
field plan never reads. The conclusion is equality of every output byte. -/
theorem return_ignores_added (one two target : Bytes.Memory) (count sourceBase targetBase : Nat)
    (same : ∀ record, record < count → ∀ field, field < 2 →
      WordMemory.view one (sourceBase + 3 * record + field + 1) =
      WordMemory.view two (sourceBase + 3 * record + field + 1)) :
    copy one (returnPopulation count sourceBase targetBase) target =
      copy two (returnPopulation count sourceBase targetBase) target := by
  apply source_agreement
  intro move included
  obtain ⟨slot, member, equal⟩ := List.mem_map.mp included
  subst move
  have small := List.mem_range.mp member
  have live : slot / 2 < count := by omega
  have inside : slot % 2 < 2 := Nat.mod_lt slot (by omega)
  apply BitVec.eq_of_toNat_eq
  simpa [Input.value, Bytes.read_toNat, WordMemory.view] using same (slot / 2) live (slot % 2) inside

/-- With no intervening retained-data change, returning into the original
buffer restores every byte, including the surrounding frame. With changes,
return_word instead establishes preservation of current data. -/
theorem round_trip (source temporary : Bytes.Memory) (count oldBase newBase : Nat) (added : Bytes.Word) :
    copy (copy source (population count oldBase newBase added) temporary)
      (returnPopulation count newBase oldBase) source = source := by
  have words : WordMemory.view (copy (copy source (population count oldBase newBase added) temporary)
      (returnPopulation count newBase oldBase) source) = WordMemory.view source := by
    funext cell
    by_cases live : oldBase ≤ cell ∧ cell < oldBase + 2 * count
    · obtain ⟨lower, upper⟩ := live
      let index := cell - oldBase
      have indexBound : index < 2 * count := Nat.sub_lt_left_of_lt_add lower upper
      have recordLive : index / 2 < count := (Nat.div_lt_iff_lt_mul (by decide : 0 < 2)).mpr (by simpa [Nat.mul_comm] using indexBound)
      have fieldInside : index % 2 < 2 := Nat.mod_lt index (by omega)
      have location : oldBase + 2 * (index / 2) + index % 2 = cell := by omega
      conv => lhs; arg 2; rw [← location]
      rw [return_word _ _ count newBase oldBase (index / 2) (index % 2) recordLive fieldInside]
      have newLocation : newBase + 3 * (index / 2) + index % 2 + 1 = newBase + 3 * (index / 2) + (index % 2 + 1) := by omega
      rw [newLocation, population_word _ _ count oldBase newBase added (index / 2) (index % 2 + 1) recordLive (by omega)]
      have nonzero : index % 2 + 1 ≠ 0 := Nat.succ_ne_zero _
      simpa only [nonzero, ↓reduceIte, Nat.add_sub_cancel] using congrArg (WordMemory.view source) location
    · apply unwritten
      rw [return_targets, List.mem_range'_1]
      exact live
  rw [← WordMemory.encode_view (copy (copy source (population count oldBase newBase added) temporary)
    (returnPopulation count newBase oldBase) source), words, WordMemory.encode_view]

end Replacement.FiniteTransfer
