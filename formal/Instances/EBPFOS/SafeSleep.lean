import Instances.EBPFOS.SafeCalls

/-! B1 on the resolved call graph of a fixed component. Each possible
target has its own call node, as in SafeCalls. Only resident contracts
seed the analysis. Local sleepability declarations are never consulted. -/
namespace Replacement.EBPFOS.SafeCalls

open ContextTyping

/-- A finite path to a blocking base-kernel target. -/
inductive Blocks (p : Program) (b : Boundary) : Nat → Prop
  | resident {id c} : b.member id = none → b.resident id = some c →
      c.blocking = true → Blocks p b id
  | caller {n target resume} : n ∈ p.nodes → n.action = .call target resume →
      Blocks p b target → Blocks p b n.owner

namespace B1

variable {p : Program} {b : Boundary}

private def marked (b : Boundary) (seen : List Nat) (id : Nat) : Bool :=
  seen.contains id || ((b.member id).isNone && (b.resident id).any (·.blocking))

private def hits (b : Boundary) (seen : List Nat) (n : Node) : Bool :=
  match n.action with
  | .call target _ => marked b seen target
  | _ => false

/-- Consume every edge whose target is marked. Each productive round
removes at least one node, including when a leaf has multiple callers. -/
private def propagate (b : Boundary) : Nat → List Node → List Nat → List Nat
  | 0, _, seen => seen
  | fuel + 1, pending, seen =>
    let rest := pending.filter (fun n => !hits b seen n)
    if rest.length < pending.length then
      propagate b fuel rest (((pending.filter (hits b seen)).map Node.owner) ++ seen)
    else seen

def blocking (p : Program) (b : Boundary) : Nat → Bool :=
  marked b (propagate b p.nodes.length p.nodes [])

private theorem marked_sound {seen : List Nat} {id}
    (sound : ∀ i ∈ seen, Blocks p b i) (h : marked b seen id = true) : Blocks p b id := by
  simp [marked] at h
  rcases h with known | ⟨outside, hit⟩
  · exact sound _ known
  · cases found : b.resident id with
    | none => simp [found] at hit
    | some c => exact .resident outside found (by simpa [found] using hit)

private theorem propagate_sound {fuel : Nat} {pending : List Node} {seen : List Nat}
    (nodes : pending ⊆ p.nodes) (sound : ∀ i ∈ seen, Blocks p b i) :
    ∀ i ∈ propagate b fuel pending seen, Blocks p b i := by
  induction fuel generalizing pending seen with
  | zero => exact sound
  | succ fuel ih =>
    rw [propagate]
    split
    · apply ih (fun _ h => nodes (List.mem_filter.mp h).1)
      intro i member
      rcases List.mem_append.mp member with fresh | old
      · obtain ⟨n, edge, rfl⟩ := List.mem_map.mp fresh
        obtain ⟨present, hit⟩ := List.mem_filter.mp edge
        unfold hits at hit
        split at hit
        · exact .caller (nodes present) (by assumption) (marked_sound sound hit)
        · contradiction
      · exact sound _ old
    · exact sound

/-- All initial marks survive and every pending edge is closed under the
final marks. No ordering or acyclicity premise is needed. -/
private theorem propagate_closed (b : Boundary) (fuel : Nat) (pending : List Node)
    (seen : List Nat) (bound : pending.length ≤ fuel) :
    let result := propagate b fuel pending seen
    seen ⊆ result ∧ ∀ n ∈ pending, hits b result n = true → n.owner ∈ result := by
  induction fuel generalizing pending seen with
  | zero =>
    have empty : pending = [] := List.length_eq_zero_iff.mp (by omega)
    simp [empty, propagate]
  | succ fuel ih =>
    rw [propagate]
    let rest := pending.filter (fun n => !hits b seen n)
    let fresh := (pending.filter (hits b seen)).map Node.owner
    by_cases shorter : rest.length < pending.length
    · rw [if_pos shorter]
      obtain ⟨keep, closed⟩ := ih rest (fresh ++ seen) (by omega)
      refine ⟨fun _ h => keep (List.mem_append_right _ h), ?_⟩
      intro n member hit
      by_cases old : hits b seen n = true
      · exact keep (List.mem_append_left _ (List.mem_map.mpr
          ⟨n, List.mem_filter.mpr ⟨member, old⟩, rfl⟩))
      · exact closed n (List.mem_filter.mpr ⟨member, by simp [old]⟩) hit
    · rw [if_neg shorter]
      have le : rest.length ≤ pending.length := List.length_filter_le _ _
      have all := List.length_filter_eq_length_iff.mp
        (show rest.length = pending.length by omega)
      refine ⟨List.Subset.refl _, ?_⟩
      intro n member hit
      have miss := all n member
      simp [hit] at miss

/-- Exactly the least backwards closure of the resident blocking set. -/
theorem blocking_iff {id} : blocking p b id = true ↔ Blocks p b id := by
  constructor
  · exact marked_sound (propagate_sound (List.Subset.refl _) (by simp))
  · intro path
    induction path with
    | resident outside found blocks => simp [blocking, marked, outside, found, blocks]
    | caller member action _ ih =>
      have closed := (propagate_closed b p.nodes.length p.nodes [] (Nat.le_refl _)).2
      have known := closed _ member (by simpa [hits, action] using ih)
      simp [blocking, marked, known]

/-- Check each verified call in its own context, including calls to
independently checked local bodies. -/
def checkCalls (p : Program) (b : Boundary) : Bool :=
  let blocks := blocking p b
  p.nodes.all fun n =>
    match b.member n.owner, n.action with
    | some .verified, .call target _ => !blocks target || sleepAllowed p.resources n.before
    | _, _ => true

theorem call_allowed (ok : checkCalls p b = true) {n : Node} {target resume}
    (member : n ∈ p.nodes) (verified : b.member n.owner = some .verified)
    (call : n.action = .call target resume) (path : Blocks p b target) :
    sleepAllowed p.resources n.before = true := by
  unfold checkCalls at ok
  have site := List.all_eq_true.mp ok n member
  simpa [verified, call, blocking_iff.mpr path] using site

/-- At any execution depth the current state permits sleep before entering
a transitive blocker, even if all local maySleep bits are false. -/
theorem reached_blocking_call {m u : Machine}
    {native : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop}
    (checked : check p = true) (safe : Admitted p b) (ok : checkCalls p b = true)
    (effects : NativeSound native) (scope : InScope p b m) (typed : Typed p m)
    (run : ContextTyping.Execution (ContextTyping.Step p native) m u)
    {n : Node} {target resume} (found : p.nodes[u.pc]? = some n)
    (call : n.action = .call target resume) (path : Blocks p b target) :
    sleepAllowed p.resources u.state = true := by
  obtain ⟨⟨current, atPC, state⟩, _⟩ := checked_execution checked effects typed run
  have same := Option.some.inj (atPC.symm.trans found)
  rw [state, same]
  exact call_allowed ok (lookup_member found)
    ((execution_in_scope checked safe scope run).1 _ found) call path

/-- Changing any submitted function declarations, including stripping
every sleepability tag, leaves the check on the same resolved graph intact. -/
theorem declarations_irrelevant (p : Program) (b : Boundary)
    (fs : List ContextTyping.Function) :
    checkCalls {p with functions := fs} b = checkCalls p b := rfl

/- A clean sibling precedes an untagged wrapper. The wrapper and its
caller share a leaf. Only the resident target is declared sleepable.
Moving the RCU release across the call changes the wrapper's entry
context but leaves the final native call in a sleepable state. -/
private def task (held : Bool) : ContextTyping.State :=
  ⟨.task, true, false, [held], []⟩

private def boundary : Boundary :=
  ⟨fun id => if id < 4 then some .verified else none,
   fun id => if id = 4 then some ⟨false, false, false, true, true⟩ else none,
   fun _ => false⟩

private def shared (late : Bool) : Program :=
  let held := task true
  let free := task false
  let entry := task late
  ⟨[⟨"rcu", .rcu⟩],
   [⟨held, free, 0, false, false⟩, ⟨held, held, 5, false, false⟩,
    ⟨entry, free, 6, false, false⟩, ⟨free, free, 9, false, false⟩,
    ⟨free, free, 0, true, true⟩],
   [⟨0, held, .call 1 1⟩,
    ⟨0, held, if late then .branch [2] else .primitive (.release 0) 2⟩,
    ⟨0, entry, .call 2 3⟩, ⟨0, free, .call 3 4⟩, ⟨0, free, .ret⟩,
    ⟨1, held, .ret⟩,
    ⟨2, entry, if late then .primitive (.release 0) 7 else .branch [7]⟩,
    ⟨2, free, .call 3 8⟩, ⟨2, free, .ret⟩,
    ⟨3, free, .call 4 10⟩, ⟨3, free, .ret⟩]⟩

example : check (shared true) = true ∧ checkCalls (shared true) boundary = false := by decide
example : check (shared false) = true ∧ checkCalls (shared false) boundary = true := by decide
example : blocking (shared true) boundary 1 = false ∧
    blocking (shared true) boundary 2 = true := by decide

end B1
end Replacement.EBPFOS.SafeCalls
