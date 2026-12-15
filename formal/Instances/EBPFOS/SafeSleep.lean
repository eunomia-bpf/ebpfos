import Instances.EBPFOS.SafeFrames

/-! B1 on the resolved call graph of a fixed component. Each possible
target has its own call node, as in SafeCalls. Resident contracts and explicit
blocking operations seed the analysis independently of local declarations. -/
namespace Replacement.EBPFOS.SafeCalls

open ContextTyping

/-- A finite path to a blocking kernel target or an explicit blocking operation. -/
inductive Blocks (p : Program) (b : Boundary) : Nat → Prop
  | resident {id c} : b.member id = none → b.resident id = some c →
      c.blocking = true → Blocks p b id
  | sleep {n next} : n ∈ p.nodes → n.action = .primitive .sleep next → Blocks p b n.owner
  | mutex {n token next} : n ∈ p.nodes → n.action = .primitive (.acquire token) next →
      resourceIs p.resources token .mutex = true → Blocks p b n.owner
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

/-- The same two primitive cases that require permission to sleep in
the context machine. The resource table determines the lock kind. -/
private def primitiveBlocks (p : Program) : Action → Bool
  | .primitive .sleep _ => true
  | .primitive (.acquire token) _ => resourceIs p.resources token .mutex
  | _ => false

private def seeds (p : Program) : List Nat :=
  (p.nodes.filter fun n => primitiveBlocks p n.action).map Node.owner

private theorem seeds_sound : ∀ i ∈ seeds p, Blocks p b i := by
  intro i hit
  obtain ⟨n, member, rfl⟩ := List.mem_map.mp hit
  obtain ⟨present, op⟩ := List.mem_filter.mp member
  unfold primitiveBlocks at op
  split at op
  · exact .sleep present (by assumption)
  · exact .mutex present (by assumption) op
  · contradiction

def blocking (p : Program) (b : Boundary) : Nat → Bool :=
  marked b (propagate b p.nodes.length p.nodes (seeds p))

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

/-- Exactly the least backwards closure of both kinds of blocking facts. -/
theorem blocking_iff {id} : blocking p b id = true ↔ Blocks p b id := by
  constructor
  · exact marked_sound (propagate_sound (List.Subset.refl _) seeds_sound)
  · intro path
    obtain ⟨keep, closed⟩ :=
      propagate_closed b p.nodes.length p.nodes (seeds p) (Nat.le_refl _)
    induction path with
    | resident outside found blocks => simp [blocking, marked, outside, found, blocks]
    | sleep member action =>
      have known := keep (List.mem_map.mpr
        ⟨_, List.mem_filter.mpr ⟨member, by simp [primitiveBlocks, action]⟩, rfl⟩)
      simp [blocking, marked, known]
    | mutex member action mutex =>
      have known := keep (List.mem_map.mpr
        ⟨_, List.mem_filter.mpr ⟨member, by simp [primitiveBlocks, action, mutex]⟩, rfl⟩)
      simp [blocking, marked, known]
    | caller member action _ ih =>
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

/-- The machine saves the return PC, not the call PC. Recover the
original call and its input state from each actual push. A continuation
can have a different state after a call that transfers resources. -/
private def Pushed (p : Program) (b : Boundary) (stack : List Frame) : Prop :=
  ∀ frame ∈ stack, ∃ n ∈ p.nodes, b.member n.owner = some .verified ∧
    n.action = .call frame.callee frame.resume ∧
    (∃ f, p.functions[frame.callee]? = some f ∧ n.before = f.before) ∧
    ∀ ret, p.nodes[frame.resume]? = some ret → ret.owner = n.owner

private theorem pushes {m u : Machine}
    {native : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop}
    (checked : check p = true) (safe : Admitted p b)
    (scope : InScope p b m) (saved : Pushed p b m.stack)
    (run : ContextTyping.Execution (ContextTyping.Step p native) m u) :
    Pushed p b u.stack := by
  induction run with
  | nil => exact saved
  | cons step _ ih =>
    apply ih (step_in_scope checked safe scope step)
    cases step with
    | primitive | branch | nativeCall => exact saved
    | ret => exact fun fr mem => saved fr (List.mem_cons_of_mem _ mem)
    | @call m n target resume f found action callee _ =>
      intro fr mem
      rcases List.mem_cons.mp mem with rfl | tail
      · obtain ⟨before, cont⟩ := call_facts (checked_node checked found) action callee
        refine ⟨n, lookup_member found, scope.1 _ found, action, ⟨f, callee, before⟩, ?_⟩
        intro ret lookup
        change p.nodes[resume]? = some ret at lookup
        have eq : ret.owner = n.owner ∧ ret.before = f.after := by
          simpa [continues, lookup] using cont
        exact eq.1
      · exact saved _ tail

private theorem chain_allowed (ok : checkCalls p b = true) {owner stack}
    (saved : Pushed p b stack) (chain : Matched p b owner stack) (path : Blocks p b owner) :
    ∀ frame ∈ stack, Blocks p b frame.callee ∧
      ∃ f, p.functions[frame.callee]? = some f ∧ sleepAllowed p.resources f.before = true := by
  induction stack generalizing owner with
  | nil => simp
  | cons fr rest ih =>
    obtain ⟨eq, ret, lookup, _, tail⟩ := chain
    obtain ⟨n, member, verified, call, ⟨f, fn, before⟩, caller⟩ := saved fr (by simp)
    have blocks : Blocks p b fr.callee := eq ▸ path
    intro frame mem
    rcases List.mem_cons.mp mem with rfl | older
    · exact ⟨blocks, f, fn, before ▸ call_allowed ok member verified call blocks⟩
    · have parent : Blocks p b ret.owner := by
        rw [caller ret lookup]
        exact .caller member call blocks
      exact ih (fun x h => saved x (List.mem_cons_of_mem _ h)) tail parent frame older

/-- In a blocking body every suspended local call entered a blocking
callee in a sleepable context. This uses only the call graph and control
flow. Sound native effects are needed separately for actual state typing. -/
theorem blocking_stack {pc st} {entry n : Node} {u : Machine}
    {native : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop}
    (checked : check p = true) (safe : Admitted p b) (ok : checkCalls p b = true)
    (start : p.nodes[pc]? = some entry) (verified : b.member entry.owner = some .verified)
    (run : ContextTyping.Execution (ContextTyping.Step p native) ⟨pc, st, []⟩ u)
    (found : p.nodes[u.pc]? = some n) (path : Blocks p b n.owner) :
    ∀ frame ∈ u.stack, Blocks p b frame.callee ∧
      ∃ f, p.functions[frame.callee]? = some f ∧ sleepAllowed p.resources f.before = true := by
  have scope : InScope p b ⟨pc, st, []⟩ := by
    refine ⟨?_, by simp⟩
    intro current atPC
    exact Option.some.inj (start.symm.trans atPC) ▸ verified
  have saved := pushes checked safe scope (by simp [Pushed]) run
  obtain ⟨current, atPC, _, chain⟩ := from_entry checked safe start verified run
  have same := Option.some.inj (atPC.symm.trans found)
  subst current
  exact chain_allowed ok saved chain path

private theorem sleep_depth_zero {p : Program} {s : ContextTyping.State}
    (allowed : sleepAllowed p.resources s = true) {k : ResourceKind}
    (atomic : k = .spin ∨ k = .spinIRQ ∨ k = .rcu) : B2.depth p s k = 0 := by
  apply List.countP_eq_zero.mpr
  intro i member hit
  obtain ⟨kind, held⟩ := Bool.and_eq_true_iff.mp hit
  have bound := List.mem_range.mp member
  have same : p.resources[i].kind = k := by
    simpa [resourceIs, List.getElem?_eq_getElem bound] using kind
  have bit : s.held[i]? = some true := by
    cases h : s.held[i]? with
    | none => simp [owns, h] at held
    | some v => exact congrArg some (by simpa [owns, h] using held)
  obtain ⟨lt, on⟩ := List.getElem?_eq_some_iff.mp bit
  have inside : i < (p.resources.zip s.held).length := by
    rw [List.length_zip]
    omega
  have clear := (Bool.and_eq_true_iff.mp allowed).2
  simp only [Bool.not_eq_true', List.any_eq_false] at clear
  have free := clear _ (List.getElem_mem inside)
  rcases atomic with rfl | rfl | rfl <;> simp [List.getElem_zip, on, same] at free

/-- Only the specific blocking instruction requires sleep permission.
Other instructions in a marked function may still hold atomic tokens. -/
def requiresSleep (p : Program) (b : Boundary) : Action → Bool
  | .call target _ => blocking p b target
  | action => primitiveBlocks p action

private theorem site_marks_owner {n : Node} (member : n ∈ p.nodes)
    (hit : requiresSleep p b n.action = true) : Blocks p b n.owner := by
  unfold requiresSleep at hit
  split at hit
  · exact .caller member (by assumption) (blocking_iff.mp hit)
  · exact seeds_sound _ (List.mem_map.mpr ⟨n, List.mem_filter.mpr ⟨member, hit⟩, rfl⟩)

/-- Restrict the verifier's scope to unmarked members for the control-flow
proof. All blocking queries still use the original boundary. -/
private def unmarked (p : Program) (b : Boundary) : Boundary :=
  {b with member := fun id => if blocking p b id then none else b.member id}

private theorem unmarked_iff {id : Nat} :
    (unmarked p b).member id = some .verified ↔
      b.member id = some .verified ∧ blocking p b id = false := by
  cases h : blocking p b id <;> simp [unmarked, h]

/-- The restriction keeps every call from a retained member. In
particular a removed member cannot become a new external target. -/
private theorem unmarked_admitted (safe : Admitted p b) : Admitted p (unmarked p b) := by
  intro pc n target resume f found tier action fn
  obtain ⟨verified, clear⟩ := unmarked_iff.mp tier
  have allowed := safe found verified action fn
  have targetClear : blocking p b target = false := by
    apply Bool.eq_false_iff.mpr
    intro hit
    have path : Blocks p b n.owner :=
      .caller (lookup_member found) action (blocking_iff.mp hit)
    simp [blocking_iff.mpr path] at clear
  simpa [Target, unmarked, targetClear] using allowed

/-- The instruction exists in a verified, unmarked body and is neither
a blocking primitive nor a call to a marked target. -/
def ClearAt (p : Program) (b : Boundary) (pc : Nat) : Prop :=
  ∃ n, p.nodes[pc]? = some n ∧ b.member n.owner = some .verified ∧
    blocking p b n.owner = false ∧ requiresSleep p b n.action = false

private theorem clear_at {pc : Nat} {n : Node} (found : p.nodes[pc]? = some n)
    (tier : (unmarked p b).member n.owner = some .verified) : ClearAt p b pc := by
  obtain ⟨verified, clear⟩ := unmarked_iff.mp tier
  refine ⟨n, found, verified, clear, Bool.eq_false_iff.mpr ?_⟩
  intro hit
  have path := site_marks_owner (lookup_member found) hit
  simp [blocking_iff.mpr path] at clear

private theorem clear_stack {owner stack}
    (tier : (unmarked p b).member owner = some .verified)
    (chain : Matched p (unmarked p b) owner stack) :
    ∀ frame ∈ stack, blocking p b frame.callee = false ∧ ClearAt p b frame.resume := by
  induction stack generalizing owner with
  | nil => simp
  | cons fr rest ih =>
    obtain ⟨same, caller, atPC, verified, tail⟩ := chain
    intro frame member
    rcases List.mem_cons.mp member with rfl | older
    · exact ⟨same ▸ (unmarked_iff.mp tier).2, clear_at atPC verified⟩
    · exact ih verified tail frame older

/-- A negative closure result at the verified entry excludes blocking
instructions throughout every finite execution, including saved returns.
This uses neither a per-call sleep check nor a native state postcondition. -/
theorem nonblocking_entry {pc st} {entry : Node} {u : Machine}
    {native : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop}
    (checked : check p = true) (safe : Admitted p b)
    (start : p.nodes[pc]? = some entry) (verified : b.member entry.owner = some .verified)
    (clear : blocking p b entry.owner = false)
    (run : ContextTyping.Execution (ContextTyping.Step p native) ⟨pc, st, []⟩ u) :
    ClearAt p b u.pc ∧
      ∀ frame ∈ u.stack, blocking p b frame.callee = false ∧ ClearAt p b frame.resume := by
  have tier := (unmarked_iff (p := p) (b := b)).mpr ⟨verified, clear⟩
  obtain ⟨n, found, current, chain⟩ :=
    from_entry checked (unmarked_admitted safe) start tier run
  exact ⟨clear_at found current, clear_stack current chain⟩

private theorem site_facts {u : Machine} {n : Node}
    (checked : check p = true) (ok : checkCalls p b = true)
    (typed : Typed p u) (found : p.nodes[u.pc]? = some n)
    (verified : b.member n.owner = some .verified)
    (hit : requiresSleep p b n.action = true) :
    Blocks p b n.owner ∧ sleepAllowed p.resources u.state = true := by
  have member := lookup_member found
  refine ⟨site_marks_owner member hit, ?_⟩
  unfold requiresSleep at hit
  split at hit
  · rename_i target resume call
    have path := blocking_iff.mp hit
    obtain ⟨⟨current, atPC, state⟩, _⟩ := typed
    rw [state, Option.some.inj (atPC.symm.trans found)]
    exact call_allowed ok member verified call path
  · unfold primitiveBlocks at hit
    split at hit
    · rename_i next sleep
      exact (Bool.and_eq_true_iff.mp (checked_primitive_obligations checked typed found sleep)).1
    · rename_i token next acquire
      have allowed := (Bool.and_eq_true_iff.mp
        (checked_primitive_obligations checked typed found acquire)).1
      obtain ⟨r, lookup, kind⟩ : ∃ r, p.resources[token]? = some r ∧ r.kind = .mutex := by
        cases h : p.resources[token]? with
        | none => simp [resourceIs, h] at hit
        | some r => exact ⟨r, rfl, by simpa [resourceIs, h] using hit⟩
      simpa [basicPermitted, resourceIs, lookup, kind] using (Bool.and_eq_true_iff.mp allowed).2
    · contradiction

/-- B1 checks the original inputs to suspended calls. B2 relates each
saved continuation to the running state. Only held tokens are preserved
across a balanced call, so the continuation need not permit sleep. -/
theorem blocking_frames_clear {pc st} {entry n : Node} {u : Machine}
    {native : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop}
    (checked : check p = true) (safe : Admitted p b)
    (ok : checkCalls p b = true) (balance : B2.balanced p = true)
    (effects : NativeSound native) (start : p.nodes[pc]? = some entry)
    (verified : b.member entry.owner = some .verified) (typed : Typed p ⟨pc, st, []⟩)
    (run : ContextTyping.Execution (ContextTyping.Step p native) ⟨pc, st, []⟩ u)
    (found : p.nodes[u.pc]? = some n) (hit : requiresSleep p b n.action = true)
    {k : ResourceKind} (atomic : k = .spin ∨ k = .spinIRQ ∨ k = .rcu) :
    sleepAllowed p.resources u.state = true ∧ B2.depth p u.state k = 0 ∧
    ∀ frame ∈ u.stack, Blocks p b frame.callee ∧
      ∃ f caller, p.functions[frame.callee]? = some f ∧ p.nodes[frame.resume]? = some caller ∧
        sleepAllowed p.resources f.before = true ∧ B2.depth p caller.before k = 0 := by
  obtain ⟨current, atPC, tier, _⟩ := from_entry checked safe start verified run
  have same := Option.some.inj (atPC.symm.trans found)
  subst current
  obtain ⟨path, allowed⟩ :=
    site_facts checked ok (checked_execution checked effects typed run) found tier hit
  have zero := sleep_depth_zero (p := p) allowed atomic
  refine ⟨allowed, zero, ?_⟩
  intro frame member
  obtain ⟨blocks, f, fn, before⟩ :=
    blocking_stack checked safe ok start verified run found path frame member
  have here : Located p b pc [] := ⟨entry, start, verified, trivial⟩
  obtain ⟨_, caller, _, lookup, _, _, lower⟩ :=
    B2.reached_frames checked balance safe effects typed here run frame member
  exact ⟨blocks, f, caller, fn, lookup, before, Nat.eq_zero_of_le_zero (zero ▸ lower k)⟩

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

/- A recursive pair is unmarked until one of its members can call
the blocking leaf. The leaf alone cannot mark a disconnected cycle. -/
private def cycle (linked : Bool) : Program :=
  let s := task false
  ⟨[⟨"rcu", .rcu⟩],
   [0, 2, 6].map (fun pc => ⟨s, s, pc, false, false⟩),
   [⟨0, s, .call 1 1⟩, ⟨0, s, .ret⟩,
    ⟨1, s, .branch [3, 4, 5]⟩, ⟨1, s, .call 0 5⟩,
    ⟨1, s, if linked then .call 2 5 else .branch [5]⟩, ⟨1, s, .ret⟩,
    ⟨2, s, .primitive .sleep 7⟩, ⟨2, s, .ret⟩]⟩

example : check (cycle false) = true ∧ check (cycle true) = true ∧
    blocking (cycle false) boundary 0 = false ∧ blocking (cycle false) boundary 1 = false ∧
    blocking (cycle false) boundary 2 = true ∧ blocking (cycle true) boundary 0 = true ∧
    blocking (cycle true) boundary 1 = true := by decide

/- A mark need not describe an executable path. The entry immediately
returns, but its owner also has an unreachable sleep instruction. -/
private def deadSleep : Program :=
  let s := task false
  ⟨[⟨"rcu", .rcu⟩], [⟨s, s, 0, false, false⟩],
    [⟨0, s, .ret⟩, ⟨0, s, .primitive .sleep 0⟩]⟩

example : check deadSleep = true ∧ blocking deadSleep boundary 0 = true ∧
    ∀ (native : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop)
      (u : Machine), ¬ ContextTyping.Step deadSleep native ⟨0, task false, []⟩ u := by
  refine ⟨by decide, by decide, ?_⟩
  intro native u step
  cases step <;> simp [deadSleep] at * <;> subst_vars <;> contradiction

/- Replace the only resident call with a primitive sleep. Its local
precondition holds even when the outer call was made under RCU. -/
private def explicitSleep (late : Bool) : Program :=
  let p := shared late
  {p with functions := p.functions.take 4
          nodes := p.nodes.set 9 ⟨3, task false, .primitive .sleep 10⟩}

example : check (explicitSleep true) = true ∧
    checkCalls (explicitSleep true) boundary = false ∧
    checkCalls (explicitSleep false) boundary = true := by decide

/- The wrapper enables interrupts before acquiring the lock. Both bodies
pass the context check. Only the mutex blocks at the caller's boundary. -/
private def acquireAfterEnable (kind : ResourceKind) : Program :=
  let free := task false
  let off := {free with irqOff := true}
  ⟨[⟨"lock", kind⟩],
   [⟨off, free, 0, false, false⟩, ⟨off, free, 2, false, false⟩],
   [⟨0, off, .call 1 1⟩, ⟨0, free, .ret⟩,
    ⟨1, off, .primitive .enableIRQ 3⟩, ⟨1, free, .primitive (.acquire 0) 4⟩,
    ⟨1, task true, .primitive (.release 0) 5⟩, ⟨1, free, .ret⟩]⟩

example : check (acquireAfterEnable .mutex) = true ∧
    checkCalls (acquireAfterEnable .mutex) boundary = false ∧
    check (acquireAfterEnable .spin) = true ∧
    checkCalls (acquireAfterEnable .spin) boundary = true := by decide

/- The callee sleeps, disables interrupts and returns. The suspended
call's input allows sleep while its continuation does not. -/
private def irqReturn : Program :=
  let on := task false
  let off := {on with irqOff := true}
  ⟨[⟨"rcu", .rcu⟩],
   [⟨on, off, 0, false, false⟩, ⟨on, off, 2, false, false⟩],
   [⟨0, on, .call 1 1⟩, ⟨0, off, .ret⟩, ⟨1, on, .primitive .sleep 3⟩,
    ⟨1, on, .primitive .disableIRQ 4⟩, ⟨1, off, .ret⟩]⟩

example (native : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop)
    (effects : NativeSound native) :
    let u : Machine := ⟨2, task false, [⟨1, 1⟩]⟩
    ContextTyping.Step irqReturn native ⟨0, task false, []⟩ u ∧
    sleepAllowed irqReturn.resources u.state = true ∧
    ∃ caller, irqReturn.nodes[1]? = some caller ∧
      B2.depth irqReturn caller.before .rcu = 0 ∧
      sleepAllowed irqReturn.resources caller.before = false := by
  let first : Node := ⟨0, task false, .call 1 1⟩
  let sleep : Node := ⟨1, task false, .primitive .sleep 3⟩
  let off := {task false with irqOff := true}
  let inner : ContextTyping.Function := ⟨task false, off, 2, false, false⟩
  have safe : Admitted irqReturn boundary := by
    intro pc n target resume f lookup _ action called
    have node := lookup_member lookup
    simp only [irqReturn, List.mem_cons, List.not_mem_nil, or_false] at node
    rcases node with rfl | rfl | rfl | rfl | rfl <;> cases action
    have eq : f = inner := Option.some.inj (called.symm.trans rfl)
    subst f
    exact ⟨rfl, sleep, rfl, rfl⟩
  have step : ContextTyping.Step irqReturn native
      ⟨0, task false, []⟩ ⟨2, task false, [⟨1, 1⟩]⟩ :=
    .call (n := first) (f := inner) (target := 1) (resume := 1) rfl rfl rfl rfl
  obtain ⟨allowed, _, stack⟩ := blocking_frames_clear
    (entry := first) (n := sleep) (k := .rcu) (by decide) safe (by decide) (by decide)
    effects rfl rfl ⟨⟨first, rfl, rfl⟩, by simp⟩ (.cons step (.nil _)) rfl rfl (by simp)
  obtain ⟨_, _, caller, _, found, _, zero⟩ := stack ⟨1, 1⟩ (by simp)
  have eq : caller = ⟨0, off, .ret⟩ := Option.some.inj (found.symm.trans rfl)
  subst caller
  exact ⟨step, allowed, _, found, zero, rfl⟩

end B1
end Replacement.EBPFOS.SafeCalls
