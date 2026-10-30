import Core.ContextTyping

namespace Replacement.DerivedContext

/-- A finite source-image call graph. The five context bits have the same
order as ContextTyping.Kind and the runtime contract. Source bindings supply
roots; ordinary calls supply edges. Unknown source edges remain unresolved
in the producer and cannot justify a closed context certificate. -/
structure Image (functions : Nat) where
  root : Fin functions → Fin 5 → Bool
  edge : Fin functions → Fin functions → Bool
  context : Fin functions → Fin 5 → Bool

/-- The finite closure condition produced by monotone context propagation.
There is no path-length or recursion limit. This is a metadata condition,
not a test executed by a source function. -/
def check {n : Nat} (image : Image n) : Bool := decide (
  (∀ entry kind, image.root entry kind = true → image.context entry kind = true) ∧
  (∀ caller callee kind, image.edge caller callee = true →
    image.context caller kind = true → image.context callee kind = true))

inductive Reaches {n : Nat} (image : Image n) (kind : Fin 5) : Fin n → Prop where
  | entry {function} : image.root function kind = true → Reaches image kind function
  | call {caller callee} : Reaches image kind caller → image.edge caller callee = true →
      Reaches image kind callee

/-- Every call reachable from a source binding retains its source context,
including arbitrary recursive paths. Subsequent P7 checking must type the
body for every such context; this result alone grants no resource authority. -/
theorem derived_contexts_cover_calls {n : Nat} {image : Image n}
    (checked : check image = true) {kind : Fin 5} {function : Fin n}
    (path : Reaches image kind function) : image.context function kind = true := by
  have closure := of_decide_eq_true checked
  induction path with
  | entry root => exact closure.1 _ _ root
  | call path edge ih => exact closure.2 _ _ _ edge ih

/-- A recursive source call does not create a new permission or context. -/
theorem recursive_calls_preserve_context {n : Nat} {image : Image n}
    (checked : check image = true) {kind : Fin 5} {caller callee : Fin n}
    (path : Reaches image kind caller) (edge : image.edge caller callee = true) :
    image.context callee kind = true :=
  derived_contexts_cover_calls checked (.call path edge)

end Replacement.DerivedContext
