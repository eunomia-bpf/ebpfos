import Core.ByteEffects

namespace Replacement.WordMemory

/-- Logical cells occupy disjoint four-byte words in one physical byte heap.
This is a static address map, never an accessor installed in executing code. -/
def address (cell : Nat) : Nat := 4 * cell
def view (bytes : Bytes.Memory) : Heap := fun cell => Bytes.readNat bytes (address cell)

theorem cells_disjoint {first second : Nat} (different : first ≠ second) :
    ByteEffects.Disjoint (address first) (address second) := by
  unfold ByteEffects.Disjoint address
  omega

theorem view_write (bytes : Bytes.Memory) (cell : Nat) (value : Bytes.Word) :
    view (Bytes.write bytes (address cell) value) = put (view bytes) cell value.toNat := by
  funext other
  by_cases same : other = cell
  · subst other
    simpa [view, Bytes.read_toNat, put] using congrArg BitVec.toNat (Bytes.write_read bytes (address cell) value)
  · have frame := congrArg BitVec.toNat (ByteEffects.disjoint_read bytes (address cell) (address other) value
      (cells_disjoint (Ne.symm same)))
    simpa [view, Bytes.read_toNat, put, same] using frame

def execute : Command → Bytes.Memory → Bytes.Memory × Nat
  | .read cell, bytes => (bytes, view bytes cell)
  | .write cell value, bytes =>
      (Bytes.write bytes (address cell) (BitVec.ofNat 32 value), (BitVec.ofNat 32 value).toNat)
  | .emit value, bytes => (bytes, value)
  | .pure, bytes => (bytes, 0)

/-- Source scalar width is discharged statically. Execute contains no fit test. -/
def Fits : Command → Prop
  | .write _ value => value < 2^32
  | _ => True

theorem direct_memory (command : Command) (bytes : Bytes.Memory) (fits : Fits command) :
    view (execute command bytes).1 = (Replacement.execute command (view bytes)).1 ∧
    (execute command bytes).2 = (Replacement.execute command (view bytes)).2 := by
  cases command with
  | read | emit | pure => exact ⟨rfl, rfl⟩
  | write cell value =>
    have scalar : (BitVec.ofNat 32 value).toNat = value := by
      exact Nat.mod_eq_of_lt fits
    exact ⟨(view_write bytes cell _).trans (by rw [scalar]; rfl), scalar⟩

theorem aligned_address (physical : Nat) (aligned : physical % 4 = 0) :
    address (physical / 4) = physical := by
  have decomposition := Nat.mod_add_div physical 4
  simp only [aligned, Nat.zero_add] at decomposition
  exact decomposition

/-- Every byte of a cell inherits its statically declared scope. -/
def byteRegions (regions : Regions) : Regions := fun physical => regions (physical / 4)

theorem cell_visible (regions : Regions) (scope : Scope) (cell index : Nat) (small : index < 4) :
    Visible (byteRegions regions) scope (address cell + index) ↔ Visible regions scope cell := by
  have original : (address cell + index) / 4 = cell := by unfold address; omega
  simp only [Visible, byteRegions, original]

/-- Equal visible bytes yield equal results and equal updated visible bytes.
Read authority covers all four bytes; no ordinary access is mediated. -/
theorem physical_noninterference (regions : Regions) (scope : Scope) (command : Command)
    (before after : Bytes.Memory) (access : Access regions scope command)
    (same : ∀ point, Visible (byteRegions regions) scope point → before point = after point) :
    (execute command before).2 = (execute command after).2 ∧
    ∀ point, Visible (byteRegions regions) scope point →
      (execute command before).1 point = (execute command after).1 point := by
  cases command with
  | read cell =>
    have equal : Bytes.read before (address cell) = Bytes.read after (address cell) := by
      apply Bytes.read_frame
      intro index small
      exact same _ ((cell_visible regions scope cell index small).mpr access)
    exact ⟨by simpa [execute, view, Bytes.read_toNat] using congrArg BitVec.toNat equal, same⟩
  | write cell value =>
    refine ⟨rfl, ?_⟩
    intro point visible
    exact ByteEffects.write_congr_at before after (address cell) point _ (same point visible)
  | emit | pure => exact ⟨rfl, same⟩

/-- Omitting scalar-width evidence would break the source-cell simulation. -/
theorem wide_write_is_not_source_write :
    view (execute (.write 0 (2^32)) (fun _ => 0)).1 0 ≠
      (Replacement.execute (.write 0 (2^32)) (view (fun _ => 0))).1 0 := by decide

end Replacement.WordMemory
