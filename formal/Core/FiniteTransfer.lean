import Core.EvolvingBytes
import Core.EvolutionProgress

namespace Replacement.FiniteTransfer

/-- The source remains a stopped immutable snapshot in a separate buffer.
All addresses and constants are selected before the transfer starts. -/
inductive Input where
  | saved (cell : Nat)
  | constant (value : Bytes.Word)

def Input.value (source : Bytes.Memory) : Input → Bytes.Word
  | .saved cell => Bytes.read source (WordMemory.address cell)
  | .constant value => value

structure Move where
  target : Nat
  input : Input

def targets (plan : List Move) : List Nat := plan.map Move.target

/-- One four-byte store per move; no policy or compatibility test executes. -/
def copy (source : Bytes.Memory) : List Move → Bytes.Memory → Bytes.Memory
  | [], target => target
  | move :: rest, target => copy source rest
      (Bytes.write target (WordMemory.address move.target) (move.input.value source))

theorem unwritten (source target : Bytes.Memory) (plan : List Move) (cell : Nat)
    (outside : cell ∉ targets plan) :
    WordMemory.view (copy source plan target) cell = WordMemory.view target cell := by
  induction plan generalizing target with
  | nil => rfl
  | cons move rest ih =>
    have different : cell ≠ move.target := by intro same; exact outside (by simp [targets, same])
    have tail : cell ∉ targets rest := by intro member; exact outside (by simp [targets] at member ⊢; exact Or.inr member)
    rw [copy, ih _ tail, WordMemory.view_write]
    simp [put, different]

theorem written (source target : Bytes.Memory) (plan : List Move)
    (unique : (targets plan).Nodup) (move : Move) (member : move ∈ plan) :
    WordMemory.view (copy source plan target) move.target = (move.input.value source).toNat := by
  induction plan generalizing target with
  | nil => cases member
  | cons first rest ih =>
    have clean : first.target ∉ targets rest ∧ (targets rest).Nodup := by
      simpa [targets] using unique
    rcases List.mem_cons.mp member with same | tail
    · subst move
      rw [copy, unwritten source _ rest first.target clean.1, WordMemory.view_write]
      simp [put]
    · exact ih _ clean.2 tail

theorem byte_frame (source target : Bytes.Memory) (plan : List Move) (point : Nat)
    (outside : point / 4 ∉ targets plan) : copy source plan target point = target point := by
  induction plan generalizing target with
  | nil => rfl
  | cons move rest ih =>
    have different : point / 4 ≠ move.target := by intro same; exact outside (by simp [targets, same])
    have tail : point / 4 ∉ targets rest := by intro member; exact outside (by simp [targets] at member ⊢; exact Or.inr member)
    rw [copy, ih _ tail]
    apply Bytes.write_frame
    unfold WordMemory.address
    omega

theorem append (source target : Bytes.Memory) (first second : List Move) :
    copy source (first ++ second) target = copy source second (copy source first target) := by
  induction first generalizing target with
  | nil => rfl
  | cons move rest ih => exact ih _

/-- Independently planned transfers commute when all their destination words
are disjoint. Their sources are immutable snapshots, not the evolving target. -/
theorem commute (sourceA sourceB target : Bytes.Memory) (first second : List Move)
    (uniqueA : (targets first).Nodup) (uniqueB : (targets second).Nodup)
    (separate : ∀ cell ∈ targets first, cell ∉ targets second) :
    copy sourceB second (copy sourceA first target) = copy sourceA first (copy sourceB second target) := by
  have words : WordMemory.view (copy sourceB second (copy sourceA first target)) =
      WordMemory.view (copy sourceA first (copy sourceB second target)) := by
    funext cell
    by_cases inA : cell ∈ targets first
    · have notB := separate cell inA
      obtain ⟨move, member, same⟩ := List.mem_map.mp inA
      subst cell
      rw [unwritten sourceB _ second _ notB,
        written sourceA _ first uniqueA move member, written sourceA _ first uniqueA move member]
    · by_cases inB : cell ∈ targets second
      · obtain ⟨move, member, same⟩ := List.mem_map.mp inB
        subst cell
        rw [unwritten sourceA _ first _ inA,
          written sourceB _ second uniqueB move member, written sourceB _ second uniqueB move member]
      · rw [unwritten sourceB _ second _ inB, unwritten sourceA _ first _ inA,
          unwritten sourceA _ first _ inA, unwritten sourceB _ second _ inB]
  rw [← WordMemory.encode_view (copy sourceB second (copy sourceA first target)), words,
    WordMemory.encode_view]

structure Cursor where
  pending : List Move
  bytes : Bytes.Memory

inductive Step (source : Bytes.Memory) : Cursor → Option Unit → Cursor → Prop where
  | write (move : Move) (rest : List Move) (target : Bytes.Memory) :
      Step source ⟨move :: rest, target⟩ none
        ⟨rest, Bytes.write target (WordMemory.address move.target) (move.input.value source)⟩

/-- A complete finite transfer has exactly the number of stores in its plan.
This counts abstract word stores, not instructions, allocation or wall time. -/
theorem terminates (source target : Bytes.Memory) (plan : List Move) :
    Evolution.Steps (Step source) plan.length ⟨plan, target⟩ [] ⟨[], copy source plan target⟩ := by
  induction plan generalizing target with
  | nil => exact .nil _
  | cons move rest ih => exact .cons (.write move rest target) (ih _)

/-- Untouched target storage must already have its required value. This is a
setup/frame obligation, not an infinite initialization performed by copy. -/
theorem exact (source target expected : Bytes.Memory) (plan : List Move)
    (unique : (targets plan).Nodup)
    (values : ∀ move ∈ plan, (move.input.value source).toNat = WordMemory.view expected move.target)
    (ready : ∀ cell, cell ∉ targets plan → WordMemory.view target cell = WordMemory.view expected cell) :
    copy source plan target = expected := by
  have words : WordMemory.view (copy source plan target) = WordMemory.view expected := by
    funext cell
    by_cases member : cell ∈ targets plan
    · obtain ⟨move, included, same⟩ := List.mem_map.mp member
      subst cell
      exact (written source target plan unique move included).trans (values move included)
    · exact (unwritten source target plan cell member).trans (ready cell member)
  rw [← WordMemory.encode_view (copy source plan target), words, WordMemory.encode_view]

def required (s : EvolvingBytes.World) (format : EvolutionMemory.Format) (cell : Nat) : Nat :=
  match format.logical cell with
  | some logical => WordMemory.view s.bytes (s.format.address logical)
  | none => format.default cell

theorem migrated_word (s : EvolvingBytes.World) (format : EvolutionMemory.Format)
    (defaults : EvolvingBytes.DefaultsFit format) (cell : Nat) :
    WordMemory.view (EvolvingBytes.migrate s format).bytes cell = required s format cell := by
  change WordMemory.view (WordMemory.encode (format.encode (s.format.decode (WordMemory.view s.bytes)))) cell = _
  rw [WordMemory.view_encode _ (EvolvingBytes.encoded_bounded s format defaults)]
  rfl

/-- Static plan facts refer only to source words, address maps and defaults. -/
def Valid (s : EvolvingBytes.World) (format : EvolutionMemory.Format) (plan : List Move) : Prop :=
  ∀ move ∈ plan, (move.input.value s.bytes).toNat = required s format move.target

def Ready (s : EvolvingBytes.World) (format : EvolutionMemory.Format)
    (target : Bytes.Memory) (plan : List Move) : Prop :=
  ∀ cell, cell ∉ targets plan → WordMemory.view target cell = required s format cell

/-- Refinement of the total mathematical epoch by a finite copy plan. The
value and uncovered-storage premises can be discharged for a finite arena. -/
theorem epoch {body certificate invariants layout held} (s : EvolvingBytes.World)
    (format : EvolutionMemory.Format) (defaults : EvolvingBytes.DefaultsFit format)
    (target : Bytes.Memory) (plan : List Move) (unique : (targets plan).Nodup)
    (values : Valid s format plan) (ready : Ready s format target plan)
    (quiet : ∀ thread, s.metadata.threads thread = none) :
    @EvolvingBytes.Step body certificate invariants layout held s none
      ⟨format, s.metadata, copy s.bytes plan target⟩ := by
  have same := exact s.bytes target (EvolvingBytes.migrate s format).bytes plan unique
    (fun move included => (values move included).trans (migrated_word s format defaults move.target).symm)
    (fun cell outside => (ready cell outside).trans (migrated_word s format defaults cell).symm)
  rw [same]
  exact .epoch s format defaults quiet

theorem remaining {source before after event} (step : Step source before event after) :
    after.pending.length + 1 = before.pending.length := by cases step; rfl

theorem completion_invariant {source before after event} (step : Step source before event after) :
    copy source before.pending before.bytes = copy source after.pending after.bytes := by cases step; rfl

end Replacement.FiniteTransfer
