import Core.PointerTransfer

namespace Replacement.Plugin.NativeGraph
open NativeArena NativePointer PointerTransfer

/-- Exact native_graph.c layouts: retained scalar, next pointer and interior
pointer; the target adds one zero field and each object has one guard word. -/
def original : Layout 3 where
  capacity := 3
  slot := Fin.val
  bounded := fun field => field.isLt
  injective := fun _ _ same => Fin.ext same
  positive := by decide
  first := rfl

def extended : Layout 3 where
  capacity := 4
  slot := fun field => if field.val = 0 then 0 else field.val + 1
  bounded := by intro field; have := field.isLt; split <;> omega
  injective := by
    intro a b same
    apply Fin.ext
    split at same <;> split at same <;> omega
  positive := by decide
  first := rfl

def kind {objects : Nat} (index : Index objects 3) : Kind :=
  if index.2.val = 0 then .scalar else .pointer

def graph {objects : Nat} (values : Fin objects → Word)
    (next interior : Fin objects → Reference objects 3) (index : Index objects 3) : Value objects 3 :=
  if index.2.val = 0 then .scalar (values index.1)
  else .pointer (if index.2.val = 1 then next index.1 else interior index.1)

theorem typed {objects : Nat} (values : Fin objects → Word)
    (next interior : Fin objects → Reference objects 3) (index : Index objects 3) :
    (graph values next interior index).kind = kind index := by
  unfold graph kind
  split <;> rfl

/-- Arbitrary closed native graphs instantiate the allocator/copy result.
The proof discharges the concrete layout and field-type plan, not a premise
that conversion has already produced the desired native graph. -/
theorem prepare {objects : Nat} (old : Placement objects 3) (arena : Arena) (valid : Valid arena)
    {next after} (success : @reserve objects 3 arena valid extended = some (next, after))
    (older : old.base + (old.layout.capacity + 1) * objects ≤ arena.next)
    (values : Fin objects → Word) (links interior : Fin objects → Reference objects 3)
    (memory : Memory) (represented : Represents old (graph values links interior) memory) :
    Valid after ∧
    let initialized := fill next.base (5 * objects) 0 memory
    let final := copy old next kind (indices objects 3) initialized
    Represents next (graph values links interior) final ∧
    (∀ point, point < arena.next → final point = memory point) ∧
    (∀ point, next.base ≤ point → point < next.base + 5 * objects →
      (∀ index, point ≠ cell next index) → final point = 0) := by
  exact native_transfer old arena valid extended success older kind (graph values links interior)
    memory (typed values links interior) represented

end Replacement.Plugin.NativeGraph
