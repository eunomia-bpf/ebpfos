import Instances.EBPFOS.SafeCalls

/-! Frame ownership for the non-transferring safe profile. Each acquisition
has its own token, including nested RCU readers and references to one object.
Pairing operations are explicit primitives. Opaque calls must preserve the
held vector at their boundary, with their internals outside this proof. -/
namespace Replacement.EBPFOS.SafeCalls.B2

open ContextTyping

/-- Context typing permits declared transfers. B2 requires a frame to
return exactly its entry tokens, even when the caller would accept a leak. -/
def balanced (p : Program) : Bool :=
  p.functions.all fun f => f.before.held == f.after.held

def Keeps (before now : ContextTyping.State) : Prop :=
  ∀ i, owns before i = true → owns now i = true

/-- Count distinct held tokens of one kind, not just distinct objects. -/
def depth (p : Program) (s : ContextTyping.State) (kind : ResourceKind) : Nat :=
  (List.range p.resources.length).countP fun i => resourceIs p.resources i kind && owns s i

theorem depth_mono {a b : ContextTyping.State} (kept : Keeps a b)
    (p : Program) (kind : ResourceKind) : depth p a kind ≤ depth p b kind := by
  apply List.countP_mono_left
  intro i _ hit
  obtain ⟨ofKind, held⟩ := Bool.and_eq_true_iff.mp hit
  exact Bool.and_eq_true_iff.mpr ⟨ofKind, kept i held⟩

variable {p : Program} {b : Boundary} {m u : Machine}
  {native : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop}

private theorem same_tokens (balance : balanced p = true) {id : Nat} {f : ContextTyping.Function}
    (fn : p.functions[id]? = some f) : f.before.held = f.after.held :=
  beq_iff_eq.mp (List.all_eq_true.mp balance f (lookup_member fn))

private theorem width {rs s} (valid : validState rs s = true) :
    s.held.length = rs.length := by
  simp only [validState, Bool.and_eq_true, beq_iff_eq] at valid
  exact valid.1.1

/-- Equal boundaries turn the core intersection check into protection of
every entry token. Valid state widths rule out truncation by zip. -/
theorem entry_kept (checked : check p = true) (balance : balanced p = true)
    (typed : Typed p m) {n : Node} {f : ContextTyping.Function}
    (found : p.nodes[m.pc]? = some n) (fn : p.functions[n.owner]? = some f) :
    Keeps f.before m.state := by
  have guard := checked_inherited_token_continuity checked typed found fn
  have start := checked_function checked fn
  simp only [functionOK, Bool.and_eq_true] at start
  have before := width start.1.1.1.1
  obtain ⟨⟨current, atPC, state⟩, _⟩ := typed
  have now := width (Bool.and_eq_true_iff.mp (checked_node checked atPC)).1
  rw [← state] at now
  unfold inherited at guard
  rw [← same_tokens balance fn] at guard
  intro i held
  have token : f.before.held[i]? = some true := by
    cases h : f.before.held[i]? with
    | none => simp [owns, h] at held
    | some v => exact congrArg some (by simpa [owns, h] using held)
  obtain ⟨lt, bit⟩ := List.getElem?_eq_some_iff.mp token
  have valid : i < m.state.held.length := by omega
  have bound : i < ((f.before.held.zip f.before.held).zip m.state.held).length := by
    simp only [List.length_zip]
    omega
  have keep := List.all_eq_true.mp guard _ (List.getElem_mem bound)
  simpa [List.getElem_zip, bit, owns, List.getElem?_eq_getElem valid] using keep

/-- Every suspended caller's continuation records the tokens held at
the call, by frame typing and balance. Protection composes down the stack. -/
def Saved (p : Program) (stack : List Frame) (s : ContextTyping.State) : Prop :=
  ∀ frame ∈ stack, ∀ n, p.nodes[frame.resume]? = some n → Keeps n.before s

private theorem saved_kept (checked : check p = true) (balance : balanced p = true)
    {pc s stack} (typed : Typed p ⟨pc, s, stack⟩) (here : Located p b pc stack) :
    Saved p stack s := by
  induction stack generalizing pc s with
  | nil => simp [Saved]
  | cons frame rest ih =>
    obtain ⟨current, found, _, chain⟩ := here
    obtain ⟨owner, caller⟩ := chain
    obtain ⟨f, resume, fn, lookup, state⟩ := typed.2 frame (by simp)
    have keep : Keeps resume.before s := by
      have held := entry_kept checked balance typed found (owner.symm ▸ fn :
        p.functions[current.owner]? = some f)
      intro i h
      apply held i
      simpa [owns, state, same_tokens balance fn] using h
    have tail : Typed p ⟨frame.resume, resume.before, rest⟩ :=
      ⟨⟨resume, lookup, rfl⟩, fun fr mem => typed.2 fr (List.mem_cons_of_mem _ mem)⟩
    intro fr member n atPC
    rcases List.mem_cons.mp member with rfl | old
    · have eq := Option.some.inj (atPC.symm.trans lookup)
      exact eq.symm ▸ keep
    · have older := ih tail caller fr old n atPC
      exact fun i h => keep i (older i h)

theorem reached_frames (checked : check p = true) (balance : balanced p = true)
    (safe : Admitted p b) (effects : NativeSound native)
    (typed : Typed p m) (here : Located p b m.pc m.stack)
    (run : ContextTyping.Execution (ContextTyping.Step p native) m u) :
    ∀ frame ∈ u.stack, ∃ f caller,
      p.functions[frame.callee]? = some f ∧ p.nodes[frame.resume]? = some caller ∧
      caller.before.held = f.before.held ∧ Keeps caller.before u.state ∧
      ∀ kind, depth p caller.before kind ≤ depth p u.state kind := by
  have current := checked_execution checked effects typed run
  have saved := saved_kept checked balance current (execution_located checked safe here run)
  intro frame member
  obtain ⟨f, caller, fn, lookup, state⟩ := current.2 frame member
  have keep := saved frame member caller lookup
  exact ⟨f, caller, fn, lookup, by rw [state, same_tokens balance fn], keep, depth_mono keep p⟩

private theorem release_clears (s : ContextTyping.State) (token : Nat) :
    owns (ContextTyping.execute s (.release token)) token = false := by
  cases bit : s.held[token]? <;>
    simp [owns, ContextTyping.execute, List.getElem?_set_self', bit]

/-- Moving the released index to the front isolates the one bit that
changes. The remaining indices do not contain it a second time. -/
theorem depth_after_release {s : ContextTyping.State} {token : Nat} (held : owns s token = true)
    (p : Program) (kind : ResourceKind) :
    depth p s kind = depth p (ContextTyping.execute s (.release token)) kind +
      if resourceIs p.resources token kind then 1 else 0 := by
  by_cases bound : token < p.resources.length
  · have move := List.perm_cons_erase (List.mem_range.mpr bound)
    unfold depth
    rw [move.countP_eq, move.countP_eq (fun i => resourceIs p.resources i kind &&
      owns (ContextTyping.execute s (.release token)) i), List.countP_cons, List.countP_cons]
    simp only [held, release_clears, Bool.and_true, Bool.and_false,
      Bool.false_eq_true,
      ↓reduceIte, Nat.add_zero]
    apply congrArg (· + _)
    apply List.countP_congr
    intro i member
    have ne := (List.nodup_range.mem_erase_iff.mp member).1
    simp [owns, ContextTyping.execute, List.getElem?_set_ne ne.symm]
  · have missing : p.resources[token]? = none := List.getElem?_eq_none (Nat.le_of_not_lt bound)
    simp only [resourceIs, missing, Option.any_none, Bool.false_eq_true, ↓reduceIte, Nat.add_zero]
    apply List.countP_congr
    intro i member
    have ne : token ≠ i := by
      rintro rfl
      exact bound (List.mem_range.mp member)
    simp [owns, ContextTyping.execute, List.getElem?_set_ne ne]

/-- A release is a real step. Typing the successor protects both the
current frame's inherited tokens and every suspended caller's tokens. -/
private theorem release_keeps (checked : check p = true) (balance : balanced p = true)
    (safe : Admitted p b) (effects : NativeSound native)
    (typed : Typed p m) (here : Located p b m.pc m.stack)
    (run : ContextTyping.Execution (ContextTyping.Step p native) m u)
    {n : Node} {token next} (found : p.nodes[u.pc]? = some n)
    (action : n.action = .primitive (.release token) next) :
    owns u.state token = true ∧
    (∀ f, p.functions[n.owner]? = some f →
      Keeps f.before (ContextTyping.execute u.state (.release token))) ∧
    Saved p u.stack (ContextTyping.execute u.state (.release token)) := by
  have atCall := checked_execution checked effects typed run
  have allowed := checked_primitive_obligations checked atCall found action
  have step : ContextTyping.Step p native u
      ⟨next, ContextTyping.execute u.state (.release token), u.stack⟩ := .primitive found action
  have after := checked_step checked effects atCall step
  have saved := saved_kept checked balance after
    (step_located checked safe (execution_located checked safe here run) step)
  refine ⟨(Bool.and_eq_true_iff.mp (Bool.and_eq_true_iff.mp allowed).1).1, ?_, saved⟩
  intro f fn
  obtain ⟨_, _, ok⟩ := node_action (checked_node checked found)
  have cont := (Bool.and_eq_true_iff.mp (by simpa only [action] using ok)).2
  obtain ⟨dest, lookup, _⟩ := continues_sound cont
  have same : dest.owner = n.owner := by
    simp [continues, lookup] at cont
    exact cont.1
  exact entry_kept checked balance after lookup (same.symm ▸ fn)

theorem release_local (checked : check p = true) (balance : balanced p = true)
    (safe : Admitted p b) (effects : NativeSound native)
    (typed : Typed p m) (here : Located p b m.pc m.stack)
    (run : ContextTyping.Execution (ContextTyping.Step p native) m u)
    {n : Node} {token next} (found : p.nodes[u.pc]? = some n)
    (action : n.action = .primitive (.release token) next) :
    owns u.state token = true ∧
    (∀ f, p.functions[n.owner]? = some f → owns f.before token = false) ∧
    ∀ frame ∈ u.stack, ∀ caller, p.nodes[frame.resume]? = some caller →
      owns caller.before token = false := by
  obtain ⟨held, current, saved⟩ :=
    release_keeps checked balance safe effects typed here run found action
  have absent (s) (keep : Keeps s (ContextTyping.execute u.state (.release token))) :
      owns s token = false := by
    cases h : owns s token with
    | false => rfl
    | true =>
      have remains := keep token h
      simp [release_clears] at remains
  exact ⟨held, fun f fn => absent _ (current f fn),
    fun frame member caller lookup => absent _ (saved frame member caller lookup)⟩

/-- The active depth before a release is strictly above the entry
depth, including when a callback inherits several nested readers. -/
theorem release_above_entry (checked : check p = true) (balance : balanced p = true)
    (safe : Admitted p b) (effects : NativeSound native)
    (typed : Typed p m) (here : Located p b m.pc m.stack)
    (run : ContextTyping.Execution (ContextTyping.Step p native) m u)
    {n : Node} {token next} (found : p.nodes[u.pc]? = some n)
    (action : n.action = .primitive (.release token) next)
    {kind : ResourceKind} (ofKind : resourceIs p.resources token kind = true) :
    depth p u.state kind = depth p (ContextTyping.execute u.state (.release token)) kind + 1 ∧
    (∀ f, p.functions[n.owner]? = some f → depth p f.before kind < depth p u.state kind) ∧
    ∀ frame ∈ u.stack, ∀ caller, p.nodes[frame.resume]? = some caller →
      depth p caller.before kind < depth p u.state kind := by
  obtain ⟨held, current, saved⟩ :=
    release_keeps checked balance safe effects typed here run found action
  have delta := depth_after_release held p kind
  rw [if_pos ofKind] at delta
  have above (s) (keep : Keeps s (ContextTyping.execute u.state (.release token))) :
      depth p s kind < depth p u.state kind := by
    rw [delta]
    exact Nat.lt_succ_of_le (depth_mono keep p kind)
  exact ⟨delta, fun f fn => above _ (current f fn),
    fun frame member caller lookup => above _ (saved frame member caller lookup)⟩

/-- Includes the outermost return. No extra local acquisition can be
returned, even in exchange for another token of the same kind. -/
theorem return_exact (checked : check p = true) (balance : balanced p = true)
    (effects : NativeSound native) (typed : Typed p m)
    (run : ContextTyping.Execution (ContextTyping.Step p native) m u)
    {n : Node} {f : ContextTyping.Function} (found : p.nodes[u.pc]? = some n)
    (action : n.action = .ret) (fn : p.functions[n.owner]? = some f) :
    u.state.held = f.before.held ∧ ∀ kind, depth p u.state kind = depth p f.before kind := by
  have exit := checked_returns_preserve_obligations checked effects typed run found action fn
  rw [exit]
  exact ⟨(same_tokens balance fn).symm, fun kind => by simp [depth, owns, same_tokens balance fn]⟩

/-- A reference to this object exists, regardless of which slot holds it. -/
def HasRef (p : Program) (s : ContextTyping.State) (object : String) : Prop :=
  ∃ i, p.resources[i]? = some ⟨object, .reference⟩ ∧ owns s i = true

private theorem primitive_origin {s : ContextTyping.State} {op : Primitive} {object : String}
    (allowed : permitted p.resources s op = true)
    (live : HasRef p (ContextTyping.execute s op) object) : HasRef p s object := by
  obtain ⟨token, ref, now⟩ := live
  by_cases old : owns s token = true
  · exact ⟨token, ref, old⟩
  have basic := (Bool.and_eq_true_iff.mp allowed).1
  cases op with
  | acquire t | saveIRQ t | restoreIRQ t | release t =>
    by_cases eq : t = token
    · subst t
      simp [basicPermitted, resourceIs, ref, old] at basic
    · exact ⟨token, ref, by simpa [owns, ContextTyping.execute, List.getElem?_set_ne eq] using now⟩
  | getRef t parent =>
    by_cases eq : t = token
    · subst t
      cases src : p.resources[parent]? with
      | none => simp [basicPermitted, resourceIs, src] at basic
      | some r =>
        obtain ⟨name, kind⟩ := r
        simp [basicPermitted, resourceIs, sameObject, src, ref, old] at basic
        exact ⟨parent, by rw [src, basic.1.1, basic.1.2], basic.2⟩
    · exact ⟨token, ref, by simpa [owns, ContextTyping.execute, List.getElem?_set_ne eq] using now⟩
  | use | sleep | requireIRQ | disableIRQ | enableIRQ => exact ⟨token, ref, now⟩

/-- In the non-transferring profile a retained reference always has a
same-object predecessor. The statement applies to any finite execution
suffix, so a different live object cannot revive the last dropped one. -/
theorem reference_origin (checked : check p = true) (balance : balanced p = true)
    (effects : NativeSound native) (typed : Typed p m)
    (run : ContextTyping.Execution (ContextTyping.Step p native) m u)
    {object : String} (live : HasRef p u.state object) : HasRef p m.state object := by
  induction run with
  | nil => exact live
  | cons step _ ih =>
    have later := ih (checked_step checked effects typed step) live
    cases step with
    | primitive found action =>
      exact primitive_origin (checked_primitive_obligations checked typed found action) later
    | nativeCall found action callee external executed =>
      obtain ⟨⟨n, lookup, state⟩, _⟩ := typed
      have same := Option.some.inj (lookup.symm.trans found)
      have entry := (call_facts (checked_node checked found) action callee).1
      have before := state.trans (same ▸ entry)
      have after := effects _ _ _ external before executed
      obtain ⟨i, ref, bit⟩ := later
      exact ⟨i, ref, by simpa [owns, before, after, same_tokens balance callee] using bit⟩
    | call | branch | ret => exact later

/-- The bottom frame's PC is its saved continuation while a callee runs. -/
private def rootPC : Nat → List Frame → Nat
  | pc, [] => pc
  | _, frame :: rest => rootPC frame.resume rest

private def Root (p : Program) (id pc : Nat) (stack : List Frame) : Prop :=
  ∃ n, p.nodes[rootPC pc stack]? = some n ∧ n.owner = id

private theorem root_continues {id pc stack n next s}
    (root : Root p id pc stack) (found : p.nodes[pc]? = some n)
    (cont : continues p n.owner next s = true) : Root p id next stack := by
  cases stack with
  | cons => exact root
  | nil =>
    obtain ⟨dest, lookup, _⟩ := continues_sound cont
    have owner : dest.owner = n.owner := by
      simp [continues, lookup] at cont
      exact cont.1
    simp [Root, rootPC, found] at root
    exact ⟨dest, lookup, owner.trans root⟩

private theorem root_step {id} (checked : check p = true)
    (root : Root p id m.pc m.stack) (step : ContextTyping.Step p native m u) :
    Root p id u.pc u.stack := by
  cases step with
  | primitive found action =>
    obtain ⟨_, _, ok⟩ := node_action (checked_node checked found)
    exact root_continues root found (Bool.and_eq_true_iff.mp (by simpa only [action] using ok)).2
  | branch found action edge =>
    obtain ⟨_, _, ok⟩ := node_action (checked_node checked found)
    have all := (Bool.and_eq_true_iff.mp (by simpa only [action] using ok)).2
    exact root_continues root found (List.all_eq_true.mp all _ edge)
  | call found action callee _ | nativeCall found action callee _ _ =>
    have resume := root_continues root found (call_facts (checked_node checked found) action callee).2
    exact resume
  | ret => exact root

private theorem root_location (pc : Nat) (stack : List Frame) :
    rootPC pc stack = pc ∨ ∃ frame ∈ stack, rootPC pc stack = frame.resume := by
  induction stack generalizing pc with
  | nil => exact .inl rfl
  | cons frame rest ih =>
    right
    rcases ih frame.resume with top | ⟨f, mem, bottom⟩
    · exact ⟨frame, by simp, top⟩
    · exact ⟨f, List.mem_cons_of_mem _ mem, bottom⟩

/-- Every token borrowed at the outer entry survives while the root
executes, including time spent in nested calls and after matched returns. -/
private theorem root_after {id : Nat} (checked : check p = true)
    (root : Root p id m.pc m.stack)
    (run : ContextTyping.Execution (ContextTyping.Step p native) m u) :
    Root p id u.pc u.stack := by
  induction run with
  | nil => exact root
  | cons step _ ih => exact ih (root_step checked root step)

private theorem root_kept (checked : check p = true) (balance : balanced p = true)
    (safe : Admitted p b) (effects : NativeSound native)
    (typed : Typed p m) (here : Located p b m.pc m.stack)
    (run : ContextTyping.Execution (ContextTyping.Step p native) m u)
    {id f} (fn : p.functions[id]? = some f) (root : Root p id m.pc m.stack) :
    Keeps f.before u.state := by
  have final := root_after checked root run
  obtain ⟨n, found, owner⟩ := final
  have fn' : p.functions[n.owner]? = some f := owner.symm ▸ fn
  have current := checked_execution checked effects typed run
  rcases root_location u.pc u.stack with top | ⟨frame, mem, saved⟩
  · rw [top] at found
    exact entry_kept checked balance current found fn'
  · rw [saved] at found
    have suspended : Typed p ⟨frame.resume, n.before, []⟩ :=
      ⟨⟨n, found, rfl⟩, by simp⟩
    have start := entry_kept checked balance suspended found fn'
    have keep := saved_kept checked balance current (execution_located checked safe here run)
    exact fun i h => keep frame mem n found i (start i h)

private theorem local_start (checked : check p = true)
    {id f entry} (fn : p.functions[id]? = some f) (found : p.nodes[f.entry]? = some entry)
    (owner : entry.owner = id) (body : f.external = false)
    (tier : b.member id = some .verified) :
    Typed p ⟨f.entry, f.before, []⟩ ∧ Located p b f.entry [] ∧ Root p id f.entry [] := by
  have before : entry.before = f.before := by
    simpa [body, found] using (Bool.and_eq_true_iff.mp (checked_function checked fn)).2
  have typed : Typed p ⟨f.entry, f.before, []⟩ := ⟨⟨entry, found, before.symm⟩, by simp⟩
  have here : Located p b f.entry [] := ⟨entry, found, owner.symm ▸ tier, trivial⟩
  exact ⟨typed, here, entry, found, owner⟩

/-- Counts and token slots can change, but the set of referenced objects
equals the entry set throughout every checked execution from that entry. -/
theorem reference_objects (checked : check p = true) (balance : balanced p = true)
    (safe : Admitted p b) (effects : NativeSound native)
    {id f entry} (fn : p.functions[id]? = some f) (found : p.nodes[f.entry]? = some entry)
    (owner : entry.owner = id) (body : f.external = false)
    (tier : b.member id = some .verified)
    (run : ContextTyping.Execution (ContextTyping.Step p native) ⟨f.entry, f.before, []⟩ u)
    (object : String) : HasRef p u.state object ↔ HasRef p f.before object := by
  obtain ⟨typed, here, root⟩ := local_start checked fn found owner body tier
  have keep := root_kept checked balance safe effects typed here run fn root
  refine ⟨reference_origin checked balance effects typed run, ?_⟩
  rintro ⟨i, ref, held⟩
  exact ⟨i, ref, keep i held⟩

/-- Record the source PC of each step, excluding the final machine.
The list distinguishes different visits to one instruction in a loop. -/
def Follows (step : Machine → Machine → Prop) : Machine → List Nat → Machine → Prop
  | s, [], u => s = u
  | s, pc :: rest, u => pc = s.pc ∧ ∃ t, step s t ∧ Follows step t rest u

theorem follows_iff {step : Machine → Machine → Prop} :
    ContextTyping.Execution step m u ↔ ∃ pcs, Follows step m pcs u := by
  constructor
  · intro run
    induction run with
    | nil => exact ⟨[], rfl⟩
    | cons step _ ih =>
      obtain ⟨pcs, tail⟩ := ih
      exact ⟨_ :: pcs, rfl, _, step, tail⟩
  · rintro ⟨pcs, path⟩
    induction pcs generalizing m with
    | nil =>
      have eq : m = u := path
      exact eq ▸ .nil _
    | cons pc pcs ih =>
      obtain ⟨_, t, step, tail⟩ := path
      exact .cons step (ih tail)

/-- Track acquisitions, retains and releases by token. Interrupt save
slots use separate stack operations and are excluded from replay. -/
def tokenChange (p : Program) (token pc : Nat) : Option Bool :=
  match (p.nodes[pc]?).map Node.action with
  | some (.primitive (.acquire t) _) | some (.primitive (.getRef t _) _) =>
    if t = token then some true else none
  | some (.primitive (.release t) _) => if t = token then some false else none
  | _ => none

/-- A translation of instruction indices and function indices between
snapshots. Resource indices and the native effect relation stay fixed. -/
structure Relocation where
  pc : Nat → Nat
  fn : Nat → Nat

namespace Relocation

variable {q : Program} {r : Relocation} {pcs : List Nat}

def machine (r : Relocation) (s : Machine) : Machine :=
  ⟨r.pc s.pc, s.state, s.stack.map fun f => ⟨r.fn f.callee, r.pc f.resume⟩⟩

def action (r : Relocation) : Action → Action
  | .primitive op next => .primitive op (r.pc next)
  | .branch next => .branch (next.map r.pc)
  | .call id resume => .call (r.fn id) (r.pc resume)
  | .ret => .ret

deriving instance DecidableEq for ContextTyping.Action, ContextTyping.Function

/-- A native step may depend on the entire function record. Remap
only local entry points, leaving native records unchanged. -/
def checkTarget (r : Relocation) (p q : Program) : Action → Bool
  | .call id _ => (p.functions[id]?).any fun f =>
    decide (q.functions[r.fn id]? = some (if f.external then f else {f with entry := r.pc f.entry}))
  | _ => true

def checkAt (r : Relocation) (p q : Program) (i : Nat) : Bool :=
  (p.nodes[i]?).any fun n => (q.nodes[r.pc i]?).any fun t =>
    decide (t.owner = r.fn n.owner) && decide (t.action = r.action n.action) &&
      r.checkTarget p q n.action

/-- Compare the sources of executed steps. The paused instruction
need not match unless the execution visited it earlier. -/
def checkTrace (r : Relocation) (p q : Program) (pcs : List Nat) : Bool :=
  decide (p.resources = q.resources) && pcs.all (r.checkAt p q)

private theorem instruction {i : Nat} {n : Node} (ok : r.checkAt p q i = true)
    (found : p.nodes[i]? = some n) :
    ∃ t, q.nodes[r.pc i]? = some t ∧ t.owner = r.fn n.owner ∧
      t.action = r.action n.action ∧ r.checkTarget p q n.action = true := by
  cases h : q.nodes[r.pc i]? with
  | none => simp [checkAt, found, h] at ok
  | some t =>
    refine ⟨t, rfl, ?_⟩
    simpa [checkAt, found, h, and_assoc] using ok

private theorem actions_at {i : Nat} (ok : r.checkAt p q i = true) :
    ∃ a, (p.nodes[i]?).map Node.action = some a ∧
      (q.nodes[r.pc i]?).map Node.action = some (r.action a) := by
  cases found : p.nodes[i]? with
  | none => simp [checkAt, found] at ok
  | some n =>
    obtain ⟨_, atPC, _, same, _⟩ := instruction ok found
    exact ⟨n.action, rfl, by rw [atPC, ← same]; rfl⟩

private theorem move_step (ok : r.checkAt p q m.pc = true)
    (step : ContextTyping.Step p native m u) :
    ContextTyping.Step q native (r.machine m) (r.machine u) := by
  cases step with
  | primitive found act =>
    obtain ⟨_, atPC, _, same, _⟩ := instruction ok found
    rw [act] at same
    exact .primitive atPC same
  | branch found act chosen =>
    obtain ⟨_, atPC, _, same, _⟩ := instruction ok found
    rw [act] at same
    exact .branch atPC same (List.mem_map.mpr ⟨_, chosen, rfl⟩)
  | call found act lookup localFn =>
    obtain ⟨_, atPC, _, same, target⟩ := instruction ok found
    rw [act] at same
    simp only [act, checkTarget, lookup, Option.any_some, localFn, Bool.false_eq_true,
      if_false, decide_eq_true_eq] at target
    exact .call atPC same target rfl
  | nativeCall found act lookup ext effect =>
    obtain ⟨_, atPC, _, same, target⟩ := instruction ok found
    rw [act] at same
    simp only [act, checkTarget, lookup, Option.any_some, ext, if_true, decide_eq_true_eq] at target
    exact .nativeCall atPC same target ext effect
  | ret found act owner =>
    obtain ⟨_, atPC, sameOwner, same, _⟩ := instruction ok found
    rw [act] at same
    rw [owner] at sameOwner
    exact .ret atPC same sameOwner

/-- A witness from the old execution gives a path in the new snapshot
with the same token history and the translated stack, even across returns. -/
theorem replay (ok : r.checkTrace p q pcs = true)
    (path : Follows (ContextTyping.Step p native) m pcs u) :
    Follows (ContextTyping.Step q native) (r.machine m) (pcs.map r.pc) (r.machine u) ∧
    ∀ token, (pcs.map r.pc).filterMap (tokenChange q token) = pcs.filterMap (tokenChange p token) := by
  obtain ⟨_, all⟩ := Bool.and_eq_true_iff.mp ok
  clear ok
  induction pcs generalizing m with
  | nil =>
    have eq : m = u := path
    subst m
    exact ⟨rfl, fun _ => rfl⟩
  | cons i rest ih =>
    obtain ⟨rfl, t, step, tail⟩ := path
    rw [List.all_cons] at all
    obtain ⟨here, later⟩ := Bool.and_eq_true_iff.mp all
    obtain ⟨moved, events⟩ := ih tail later
    refine ⟨⟨rfl, _, move_step here step, moved⟩, fun token => ?_⟩
    have change : tokenChange q token (r.pc m.pc) = tokenChange p token m.pc := by
      obtain ⟨a, src, dst⟩ := Relocation.actions_at here
      unfold tokenChange
      rw [src, dst]
      cases a with
      | primitive op _ => cases op <;> rfl
      | _ => rfl
    simp only [List.map_cons, List.filterMap_cons, change, events]

open Publication

/-- Starting from an accepted translated state, replay constructs an
accepted pause and preserves the depth of each resource kind. -/
theorem replay_resume {id : Nat} (checked : check q = true) (safe : Admitted q b)
    (initial : checkResume q b id (r.machine m) = true) (sound : NativeSound native)
    (ok : r.checkTrace p q pcs = true) (path : Follows (ContextTyping.Step p native) m pcs u) :
    checkResume q b id (r.machine u) = true ∧
    ∀ k, depth q (r.machine u).state k = depth p u.state k := by
  have layout := of_decide_eq_true (Bool.and_eq_true_iff.mp ok).1
  refine ⟨resume_preserved checked safe initial sound
    (follows_iff.mpr ⟨_, (replay ok path).1⟩), fun k => ?_⟩
  simp only [depth, machine, layout]

/-- Resolve both indices in one snapshot. A slot can move to a
different function, or its function can change entry in place. -/
def binding (p : Program) (resolve : Nat → Option Nat) (slot : Nat) : Option (Nat × Nat) := do
  let id ← resolve slot
  let f ← p.functions[id]?
  return (id, f.entry)

/-- Compare the same required slot even when the trace is empty.
Checking only visited instructions would miss a redirected entry. -/
def checkBinding (r : Relocation) (p q : Program) (old next : Nat → Option Nat)
    (slot : Nat) : Bool :=
  (binding p old slot).any fun (id, entry) =>
    decide (binding q next slot = some (r.fn id, r.pc entry))

/-- The path starts at the resolved entry with the slot's input
resources and an empty stack. -/
def RootTrace (p : Program) (resolve : Nat → Option Nat) (root : Publication.Root)
    (native : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop)
    (pcs : List Nat) (u : Machine) : Prop :=
  ∃ id entry, binding p resolve root.slot = some (id, entry) ∧
    Follows (ContextTyping.Step p native) ⟨entry, root.before, []⟩ pcs u

/-- Replay from a required slot supplies both a path from its new
entry and the premise of published_resume. The path can serve as the
input to a later publication without assuming a new execution. -/
theorem published_replay {next : Boundary} {old resolve : Nat → Option Nat}
    {resources : List Resource} {required : List Publication.Root} {root : Publication.Root}
    (checked : check q = true) (clean : violations p b = [])
    (updated : recheck p b q next = [])
    (roots : checkRoots q next.member resolve resources required = true)
    (needed : root ∈ required) (sound : NativeSound native)
    (bound : r.checkBinding p q old resolve root.slot = true)
    (ok : r.checkTrace p q pcs = true) (path : RootTrace p old root native pcs u) :
    RootTrace q resolve root native (pcs.map r.pc) (r.machine u) ∧
    (resolve root.slot).any (fun id => checkResume q next id (r.machine u)) = true := by
  obtain ⟨id, entry, src, run⟩ := path
  obtain ⟨_, target, f, slot, lookup, _, _, _, _, _, initial⟩ :=
    root_start checked roots needed
  have dst : binding q resolve root.slot = some (target, f.entry) := by
    simp [binding, slot, lookup]
  simp only [checkBinding, src, Option.any_some, dst, decide_eq_true_eq,
    Option.some.injEq, Prod.mk.injEq] at bound
  obtain ⟨rfl, atEntry⟩ := bound
  rw [atEntry] at initial
  have moved := (replay ok run).1
  refine ⟨⟨r.fn id, r.pc entry, by rw [dst, atEntry], moved⟩, ?_⟩
  rw [slot, Option.any_some]
  exact resume_preserved checked (recheck_admits checked clean updated) initial sound
    (follows_iff.mpr ⟨_, moved⟩)

/-- A finite set of old instruction indices can cover all pauses from
one entry. A call reserves its continuation even before the callee runs.
Only a local target needs a body in this set. -/
def closedAt (p : Program) (region : List Nat) (i : Nat) : Bool :=
  (p.nodes[i]?).any fun n =>
    match n.action with
    | .primitive _ next => decide (next ∈ region)
    | .branch next => next.all fun pc => decide (pc ∈ region)
    | .call id resume =>
      decide (resume ∈ region) && (p.functions[id]?).any fun f =>
        f.external || decide (f.entry ∈ region)
    | .ret => true

def checkRegion (r : Relocation) (p q : Program) (entry : Nat) (region : List Nat) : Bool :=
  decide (entry ∈ region) && region.all (closedAt p region) && r.checkTrace p q region

/-- A return obtains its destination from the saved frame, so closing
the region requires tracking the whole stack as well as the current pc. -/
def Covered (region : List Nat) (s : Machine) : Prop :=
  s.pc ∈ region ∧ ∀ frame ∈ s.stack, frame.resume ∈ region

variable {region : List Nat} {entry : Nat}

private theorem covered_step (closed : region.all (closedAt p region) = true)
    (here : Covered region m) (step : ContextTyping.Step p native m u) :
    Covered region u := by
  have atPC := List.all_eq_true.mp closed m.pc here.1
  cases step with
  | primitive found act =>
    exact ⟨by simpa [closedAt, found, act] using atPC, here.2⟩
  | branch found act chosen =>
    simp [closedAt, found, act, List.all_eq_true] at atPC
    exact ⟨atPC _ chosen, here.2⟩
  | call found act lookup localFn =>
    simp [closedAt, found, act, lookup, localFn] at atPC
    refine ⟨atPC.2, ?_⟩
    intro frame member
    rcases List.mem_cons.mp member with rfl | tail
    · exact atPC.1
    · exact here.2 frame tail
  | nativeCall found act lookup ext _ =>
    exact ⟨by simpa [closedAt, found, act, lookup, ext] using atPC, here.2⟩
  | ret _ _ _ =>
    exact ⟨here.2 _ (List.mem_cons_self ..),
      fun frame member => here.2 frame (List.mem_cons_of_mem _ member)⟩

/-- The finite check covers every finite execution from the entry,
including repeated visits, nested calls and early pauses. -/
theorem region_covers {s : ContextTyping.State}
    (ok : r.checkRegion p q entry region = true)
    (path : Follows (ContextTyping.Step p native) ⟨entry, s, []⟩ pcs u) :
    r.checkTrace p q pcs = true ∧ Covered region u := by
  simp only [checkRegion, checkTrace, Bool.and_eq_true, decide_eq_true_eq] at ok
  obtain ⟨⟨start, closed⟩, layout, matchesAll⟩ := ok
  have walk {m : Machine} {trace : List Nat} (here : Covered region m)
      (run : Follows (ContextTyping.Step p native) m trace u) :
      trace.all (r.checkAt p q) = true ∧ Covered region u := by
    induction trace generalizing m with
    | nil =>
      have eq : m = u := run
      exact ⟨rfl, eq ▸ here⟩
    | cons i tail ih =>
      obtain ⟨rfl, t, step, rest⟩ := run
      obtain ⟨later, final⟩ := ih (covered_step closed here step) rest
      exact ⟨Bool.and_eq_true_iff.mpr ⟨List.all_eq_true.mp matchesAll _ here.1, later⟩, final⟩
  obtain ⟨all, final⟩ := walk ⟨start, by simp⟩ path
  exact ⟨Bool.and_eq_true_iff.mpr ⟨decide_eq_true layout, all⟩, final⟩

/-- Publication can use a closed region instead of an execution log.
The old pause must actually be reachable from the resolved slot. The
sequence witnessing reachability is needed only in the proof. -/
theorem published_region {next : Boundary} {old resolve : Nat → Option Nat}
    {resources : List Resource} {required : List Publication.Root} {root : Publication.Root}
    {id : Nat}
    (checked : check q = true) (clean : violations p b = [])
    (updated : recheck p b q next = [])
    (roots : checkRoots q next.member resolve resources required = true)
    (needed : root ∈ required) (sound : NativeSound native)
    (bound : r.checkBinding p q old resolve root.slot = true)
    (slot : binding p old root.slot = some (id, entry))
    (ok : r.checkRegion p q entry region = true)
    (run : ContextTyping.Execution (ContextTyping.Step p native) ⟨entry, root.before, []⟩ u) :
    (∃ trace, RootTrace q resolve root native trace (r.machine u)) ∧
    (resolve root.slot).any (fun target => checkResume q next target (r.machine u)) = true := by
  obtain ⟨pcs, path⟩ := follows_iff.mp run
  obtain ⟨moved, resume⟩ := published_replay checked clean updated roots needed sound bound
    (region_covers ok path).1 ⟨id, entry, slot, path⟩
  exact ⟨⟨_, moved⟩, resume⟩

/-- A rollback map only needs to invert the indices used by the
region. Include callees even when they have no local instruction. -/
def inverseAt (r back : Relocation) (p : Program) (i : Nat) : Bool :=
  (p.nodes[i]?).any fun n =>
    decide (back.pc (r.pc i) = i) && decide (back.fn (r.fn n.owner) = n.owner) &&
      match n.action with
      | .call target _ => decide (back.fn (r.fn target) = target)
      | _ => true

variable {back : Relocation}

private theorem inverse_pc (inv : region.all (r.inverseAt back p) = true)
    {i : Nat} (member : i ∈ region) : back.pc (r.pc i) = i := by
  have atPC := List.all_eq_true.mp inv i member
  cases found : p.nodes[i]? with
  | none => simp [inverseAt, found] at atPC
  | some n =>
    simp only [inverseAt, found, Option.any_some, Bool.and_eq_true, decide_eq_true_eq] at atPC
    exact atPC.1.1

private theorem reverse_at (inv : region.all (r.inverseAt back p) = true)
    {i : Nat} (member : i ∈ region) (closed : closedAt p region i = true)
    (ok : r.checkAt p q i = true) :
    closedAt q (region.map r.pc) (r.pc i) = true ∧ back.checkAt q p (r.pc i) = true := by
  have here := List.all_eq_true.mp inv i member
  cases found : p.nodes[i]? with
  | none => simp [closedAt, found] at closed
  | some n =>
    obtain ⟨t, dst, owner, same, target⟩ := instruction ok found
    simp only [inverseAt, found, Option.any_some, Bool.and_eq_true, decide_eq_true_eq] at here
    obtain ⟨⟨pc, fn⟩, callee⟩ := here
    have image : ∀ j ∈ region, r.pc j ∈ region.map r.pc :=
      fun j hj => List.mem_map.mpr ⟨j, hj, rfl⟩
    simp only [closedAt, found, Option.any_some] at closed
    simp only [closedAt, checkAt, dst, pc, found, Option.any_some, owner, fn, same,
      decide_eq_true_eq, Bool.and_eq_true, true_and]
    cases act : n.action with
    | ret => simp [action, checkTarget]
    | primitive op next =>
      have step : next ∈ region := by simpa [act] using closed
      simp [action, checkTarget, image next step, inverse_pc inv step]
    | branch next =>
      have subset : ∀ j ∈ next, j ∈ region := by
        simpa [act, List.all_eq_true] using closed
      have undo : (next.map r.pc).map back.pc = next := by
        rw [List.map_map]
        exact (List.map_congr_left (g := id) fun j hj =>
          inverse_pc inv (subset j hj)).trans (List.map_id _)
      have inside : ∀ j ∈ next.map r.pc, j ∈ region.map r.pc := by
        intro j hj
        obtain ⟨k, hk, rfl⟩ := List.mem_map.mp hj
        exact image _ (subset _ hk)
      simp only [action, checkTarget, undo, List.all_eq_true, decide_eq_true_eq, true_and, and_true]
      exact inside
    | call id resume =>
      have undo : back.fn (r.fn id) = id := by simpa [act] using callee
      cases lookup : p.functions[id]? with
      | none => simp [act, checkTarget, lookup] at target
      | some f =>
        simp only [act, checkTarget, lookup, Option.any_some, decide_eq_true_eq] at target
        simp only [act, lookup, Bool.and_eq_true, Option.any_some, decide_eq_true_eq] at closed
        obtain ⟨saved, dest⟩ := closed
        cases ext : f.external with
        | true =>
          simp [ext] at target
          simp [action, checkTarget, target, lookup, undo, image _ saved, inverse_pc inv saved, ext]
        | false =>
          have entryIn : f.entry ∈ region := by simpa [ext] using dest
          simp [ext] at target
          simp [action, checkTarget, target, lookup, undo, image _ saved, inverse_pc inv saved,
            inverse_pc inv entryIn, ext]
          exact ⟨⟨_, entryIn, rfl⟩, by rw [← ext]⟩

/-- Closing a region and validating its inverse also covers executions
that started in the replacement and took a different branch. -/
theorem reverse_region (ok : r.checkRegion p q entry region = true)
    (inv : region.all (r.inverseAt back p) = true) :
    back.checkRegion q p (r.pc entry) (region.map r.pc) = true := by
  simp only [checkRegion, checkTrace, Bool.and_eq_true, decide_eq_true_eq, List.all_eq_true] at ok ⊢
  obtain ⟨⟨start, closed⟩, layout, matched⟩ := ok
  have both : ∀ j ∈ region.map r.pc,
      closedAt q (region.map r.pc) j = true ∧ back.checkAt q p j = true := by
    intro j hit
    obtain ⟨i, member, rfl⟩ := List.mem_map.mp hit
    exact reverse_at inv member (closed i member) (matched i member)
  exact ⟨⟨List.mem_map.mpr ⟨entry, start, rfl⟩, fun j h => (both j h).1⟩,
    layout.symm, fun j h => (both j h).2⟩

private theorem undo_stack (inv : region.all (r.inverseAt back p) = true)
    (closed : region.all (closedAt p region) = true)
    (here : Covered region m)
    (saved : ∀ f ∈ m.stack, back.fn (r.fn f.callee) = f.callee)
    (path : Follows (ContextTyping.Step p native) m pcs u) :
    ∀ f ∈ u.stack, back.fn (r.fn f.callee) = f.callee := by
  induction pcs generalizing m with
  | nil =>
    have eq : m = u := path
    exact eq ▸ saved
  | cons pc tail ih =>
    obtain ⟨rfl, t, step, rest⟩ := path
    apply ih (covered_step closed here step) _ rest
    have atPC := List.all_eq_true.mp inv _ here.1
    cases step with
    | primitive | branch | nativeCall => exact saved
    | ret => exact fun f mem => saved f (List.mem_cons_of_mem _ mem)
    | call found act _ _ =>
      intro f mem
      rcases List.mem_cons.mp mem with rfl | old
      · simp only [inverseAt, found, Option.any_some, act, Bool.and_eq_true,
          decide_eq_true_eq] at atPC
        exact atPC.2
      · exact saved f old

/-- A round trip restores the precise pause, including each saved
callee and return address. The maps need only agree on the region. -/
theorem undo_pause {s : ContextTyping.State}
    (ok : r.checkRegion p q entry region = true)
    (inv : region.all (r.inverseAt back p) = true)
    (path : Follows (ContextTyping.Step p native) ⟨entry, s, []⟩ pcs u) :
    back.machine (r.machine u) = u := by
  have initial := (Bool.and_eq_true_iff.mp ok).1
  obtain ⟨start, closed⟩ := Bool.and_eq_true_iff.mp initial
  have saved := undo_stack inv closed ⟨of_decide_eq_true start, by simp⟩ (by simp) path
  obtain ⟨here, stack⟩ := (region_covers ok path).2
  simp only [machine, inverse_pc inv here, List.map_map]
  suffices (u.stack.map fun f => (⟨back.fn (r.fn f.callee), back.pc (r.pc f.resume)⟩ : Frame)) =
      u.stack by
    simp only [Function.comp_def, this]
  exact (List.map_congr_left (g := id) fun f mem => by
    simp only [saved f mem, inverse_pc inv (stack f mem), id_eq]).trans (List.map_id _)

private theorem inverse_image (ok : r.checkRegion p q entry region = true)
    (inv : region.all (r.inverseAt back p) = true) :
    (region.map r.pc).all (back.inverseAt r q) = true := by
  apply List.all_eq_true.mpr
  intro j hit
  obtain ⟨i, member, rfl⟩ := List.mem_map.mp hit
  have here := List.all_eq_true.mp inv i member
  have matched := List.all_eq_true.mp
    (Bool.and_eq_true_iff.mp (Bool.and_eq_true_iff.mp ok).2).2 i member
  cases found : p.nodes[i]? with
  | none => simp [inverseAt, found] at here
  | some n =>
    obtain ⟨_, dst, owner, same, _⟩ := instruction matched found
    simp only [inverseAt, found, Option.any_some, Bool.and_eq_true, decide_eq_true_eq] at here
    obtain ⟨⟨pc, fn⟩, callee⟩ := here
    simp only [inverseAt, dst, Option.any_some, owner, same, pc, fn, decide_true, Bool.true_and]
    cases act : n.action with
    | call id resume =>
      have target : back.fn (r.fn id) = id := by simpa [act] using callee
      simp [action, target]
    | _ => rfl

private theorem append_path {v : Machine} {more : List Nat}
    (first : Follows (ContextTyping.Step p native) m pcs u)
    (last : Follows (ContextTyping.Step p native) u more v) :
    Follows (ContextTyping.Step p native) m (pcs ++ more) v := by
  induction pcs generalizing m with
  | nil =>
    have same : m = u := first
    exact same.symm ▸ last
  | cons i tail ih =>
    obtain ⟨rfl, next, step, rest⟩ := first
    exact ⟨rfl, next, step, ih rest⟩

private theorem rollback_trace {s : ContextTyping.State} {v : Machine} {more : List Nat}
    (ok : r.checkRegion p q entry region = true)
    (inv : region.all (r.inverseAt back p) = true)
    (before : Follows (ContextTyping.Step p native) ⟨entry, s, []⟩ pcs u)
    (after : Follows (ContextTyping.Step q native) (r.machine u) more v) :
    Follows (ContextTyping.Step p native) u (more.map back.pc) (back.machine v) ∧
    r.machine (back.machine v) = v ∧
    back.checkTrace q p more = true := by
  have moved := (replay (region_covers ok before).1 before).1
  have whole : Follows (ContextTyping.Step q native) ⟨r.pc entry, s, []⟩
      (pcs.map r.pc ++ more) v := append_path moved after
  have rev := reverse_region ok inv
  have all := (region_covers rev whole).1
  simp only [checkTrace, List.all_append, Bool.and_eq_true] at all
  have tail : back.checkTrace q p more = true := Bool.and_eq_true_iff.mpr ⟨all.1, all.2.2⟩
  obtain ⟨run, _⟩ := replay tail after
  rw [undo_pause ok inv before] at run
  exact ⟨run, undo_pause rev (inverse_image ok inv) whole, tail⟩

/-- Work performed after publication corresponds to a continuation
from the exact old pause. The new endpoint is recovered by translating
that continuation's endpoint, even after more calls or returns. -/
theorem rollback_after {s : ContextTyping.State} {v : Machine} {more : List Nat}
    (ok : r.checkRegion p q entry region = true)
    (inv : region.all (r.inverseAt back p) = true)
    (before : Follows (ContextTyping.Step p native) ⟨entry, s, []⟩ pcs u)
    (after : Follows (ContextTyping.Step q native) (r.machine u) more v) :
    Follows (ContextTyping.Step p native) u (more.map back.pc) (back.machine v) ∧
    r.machine (back.machine v) = v ∧
    ∀ token, (more.map back.pc).filterMap (tokenChange p token) =
      more.filterMap (tokenChange q token) := by
  obtain ⟨run, same, tail⟩ := rollback_trace ok inv before after
  exact ⟨run, same, (replay tail after).2⟩

/-- Rollback still checks policy and root contracts in the restored
snapshot. The forward binding and inverse checks provide the reverse
entry and replay conditions for any pause reached in the replacement. -/
theorem published_rollback {next : Boundary} {old resolve : Nat → Option Nat}
    {resources : List Resource} {required : List Publication.Root} {root : Publication.Root}
    {id : Nat}
    (checked : check p = true) (clean : violations q next = [])
    (updated : recheck q next p b = [])
    (roots : checkRoots p b.member old resources required = true)
    (needed : root ∈ required) (sound : NativeSound native)
    (bound : r.checkBinding p q old resolve root.slot = true)
    (slot : binding p old root.slot = some (id, entry))
    (ok : r.checkRegion p q entry region = true)
    (inv : region.all (r.inverseAt back p) = true)
    (run : ContextTyping.Execution (ContextTyping.Step q native)
      ⟨r.pc entry, root.before, []⟩ u) :
    (∃ trace, RootTrace p old root native trace (back.machine u)) ∧
    (old root.slot).any (fun target => checkResume p b target (back.machine u)) = true := by
  have start : entry ∈ region := of_decide_eq_true
    (Bool.and_eq_true_iff.mp (Bool.and_eq_true_iff.mp ok).1).1
  have dest : binding q resolve root.slot = some (r.fn id, r.pc entry) := by
    simpa [checkBinding, slot] using bound
  have rootFn : back.fn (r.fn id) = id := by
    obtain ⟨_, owner, f, hit, lookup, _⟩ := root_start checked roots needed
    have same : owner = id ∧ f.entry = entry := by simpa [binding, hit, lookup] using slot
    obtain ⟨rfl, rfl⟩ := same
    have requiredEntry := List.all_eq_true.mp (Bool.and_eq_true_iff.mp roots).2 root needed
    have here := List.all_eq_true.mp inv _ start
    cases found : p.nodes[f.entry]? with
    | none => simp [inverseAt, found] at here
    | some n =>
      simp only [hit, lookup, found, Option.any_some, Bool.and_eq_true,
        beq_iff_eq] at requiredEntry
      have ownsEntry : n.owner = owner := requiredEntry.2.2
      simp only [inverseAt, found, Option.any_some, Bool.and_eq_true,
        decide_eq_true_eq, ownsEntry] at here
      exact here.1.2
  have reverse : back.checkBinding q p resolve old root.slot = true := by
    simp [checkBinding, dest, slot, rootFn, inverse_pc inv start]
  exact published_region checked clean updated roots needed sound reverse dest
    (reverse_region ok inv) run

/-- Two native targets can have identical records. Their distinct
indices must still be recovered when the call is mapped back. -/
example :
    let s : ContextTyping.State := ⟨.task, true, false, [], []⟩
    let p : Program := ⟨[], [⟨s, s, 0, false, false⟩, ⟨s, s, 0, true, false⟩,
      ⟨s, s, 0, true, false⟩], [⟨0, s, .call 1 1⟩, ⟨0, s, .ret⟩]⟩
    let same : Relocation := ⟨id, id⟩
    let swap : Relocation := ⟨id, fun i => if i = 1 then 2 else i⟩
    same.checkRegion p p 0 [0, 1] = true ∧
    [0, 1].all (same.inverseAt swap p) = false ∧
    swap.checkRegion p p 0 [0, 1] = false := by decide

/-- A valid slot and matching saved call do not establish reachability.
Moving the entry to the return leaves the original call in a dead block. -/
private def entryChange (entry : Nat) : Program :=
  let s : ContextTyping.State := ⟨.task, true, false, [], []⟩
  ⟨[], [⟨s, s, entry, false, false⟩, ⟨s, s, 2, false, false⟩],
    [⟨0, s, .call 1 1⟩, ⟨0, s, .ret⟩, ⟨1, s, .ret⟩]⟩

example :
    let s : ContextTyping.State := ⟨.task, true, false, [], []⟩
    let policy : Boundary := ⟨fun _ => some .verified, fun _ => none, fun _ => false⟩
    let slot := fun _ : Nat => some 0
    let same : Relocation := ⟨id, id⟩
    let before := entryChange 0
    let after := entryChange 1
    check before = true ∧ check after = true ∧
    checkRoots after policy.member slot [] [⟨0, s, s⟩] = true ∧
    checkResume after policy 0 ⟨2, s, [⟨1, 1⟩]⟩ = true ∧
    same.checkTrace before after [0] = true ∧
    same.checkBinding before after slot slot 0 = false := by decide

/-- The two executed instructions can match even if the proposed
region omits the pending return address. -/
example :
    let same : Relocation := ⟨id, id⟩
    let p := entryChange 0
    same.checkTrace p p [0, 2] = true ∧
    same.checkRegion p p 0 [0, 2] = false ∧
    same.checkRegion p p 0 [0, 1, 2] = true := by decide

end Relocation

private theorem token_step (checked : check p = true) (balance : balanced p = true)
    (effects : NativeSound native) (typed : Typed p m)
    {object token kind} (resource : p.resources[token]? = some ⟨object, kind⟩)
    (ordinary : kind ≠ .irqSave)
    (step : ContextTyping.Step p native m u) :
    owns u.state token = (tokenChange p token m.pc).getD (owns m.state token) := by
  cases step with
  | primitive found action =>
    have allowed := checked_primitive_obligations checked typed found action
    have basic := (Bool.and_eq_true_iff.mp allowed).1
    have len := width (Bool.and_eq_true_iff.mp allowed).2
    rename_i n op next
    cases op with
    | acquire t | getRef t _ =>
      by_cases eq : t = token
      · subst t
        obtain ⟨bound, _⟩ := List.getElem?_eq_some_iff.mp resource
        simp [ContextTyping.execute] at len
        have h : token < m.state.held.length := by rwa [len]
        simp [tokenChange, found, action, owns, ContextTyping.execute, List.getElem?_set_self', h]
      · simp [tokenChange, found, action, eq, owns, ContextTyping.execute, List.getElem?_set_ne eq]
    | release t =>
      by_cases eq : t = token
      · subst t
        simp [tokenChange, found, action, release_clears]
      · simp [tokenChange, found, action, eq, owns, ContextTyping.execute, List.getElem?_set_ne eq]
    | saveIRQ t | restoreIRQ t =>
      by_cases eq : t = token
      · subst t
        simp [basicPermitted, resourceIs, resource, ordinary] at basic
      · simp [tokenChange, found, action, owns, ContextTyping.execute, List.getElem?_set_ne eq]
    | use | sleep | disableIRQ | enableIRQ | requireIRQ =>
      simp [tokenChange, found, action, owns, ContextTyping.execute]
  | nativeCall found action callee external executed =>
    obtain ⟨⟨n, lookup, state⟩, _⟩ := typed
    have same := Option.some.inj (lookup.symm.trans found)
    have entry := (call_facts (checked_node checked found) action callee).1
    have before := state.trans (same ▸ entry)
    have after := effects _ _ _ external before executed
    simp [tokenChange, found, action, owns, before, after, same_tokens balance callee]
  | call found action _ _ | branch found action _ | ret found action _ =>
    simp [tokenChange, found, action]

private theorem change_requires (checked : check p = true) (typed : Typed p m)
    {token bit} (change : tokenChange p token m.pc = some bit) :
    owns m.state token = !bit := by
  obtain ⟨n, found, _⟩ := typed.1
  cases act : n.action with
  | primitive op next =>
    have basic := (Bool.and_eq_true_iff.mp
      (checked_primitive_obligations checked typed found act)).1
    cases op <;> simp [tokenChange, found, act] at change
    all_goals
      obtain ⟨rfl, rfl⟩ := change
      simp [basicPermitted] at basic
      simp [basic]
  | _ => simp [tokenChange, found, act] at change

/-- An inherited slot has no acquisition or release in the entire
recorded prefix, including nested calls. In particular, releasing a
borrowed reader and acquiring it again cannot restore its history. -/
theorem inherited_history (checked : check p = true) (balance : balanced p = true)
    (safe : Admitted p b) (effects : NativeSound native)
    {id f entry} (fn : p.functions[id]? = some f) (found : p.nodes[f.entry]? = some entry)
    (owner : entry.owner = id) (body : f.external = false)
    (tier : b.member id = some .verified)
    {object token kind} (resource : p.resources[token]? = some ⟨object, kind⟩)
    (ordinary : kind ≠ .irqSave) (held : owns f.before token = true)
    {pcs} (path : Follows (ContextTyping.Step p native) ⟨f.entry, f.before, []⟩ pcs u) :
    pcs.filterMap (tokenChange p token) = [] := by
  have quiet {start : Machine} {trace : List Nat}
      (typed : Typed p start) (here : Located p b start.pc start.stack)
      (root : Root p id start.pc start.stack)
      (run : Follows (ContextTyping.Step p native) start trace u) :
      trace.filterMap (tokenChange p token) = [] := by
    induction trace generalizing start with
    | nil => rfl
    | cons pc rest ih =>
      obtain ⟨rfl, next, step, tail⟩ := run
      have before := root_kept checked balance safe effects typed here (.nil _) fn root token held
      have after := root_kept checked balance safe effects typed here
        (.cons step (.nil _)) fn root token held
      have unchanged : tokenChange p token start.pc = none := by
        cases change : tokenChange p token start.pc with
        | none => rfl
        | some bit =>
          have prior := change_requires checked typed change
          have effect := token_step checked balance effects typed resource ordinary step
          cases bit <;> simp [before, after, change] at prior effect
      have later := ih (checked_step checked effects typed step)
        (step_located checked safe here step) (root_step checked root step) tail
      simp [unchanged, later]
  obtain ⟨typed, here, root⟩ := local_start checked fn found owner body tier
  exact quiet typed here root path

namespace IRQ

/-- Only calls from verified bodies can occur on the paths below.
Context checking separately rules out unresolved indices. -/
def externalOK (p : Program) (b : Boundary) : Bool :=
  p.nodes.all fun n =>
    match n.action with
    | .call target _ =>
      if b.member n.owner = some .verified then
        (p.functions[target]?).all fun f => !f.external || decide (f.before.saved = f.after.saved)
      else true
    | _ => true

/-- The obligation depends on the caller's tier. Native callees
themselves have no local tier in an admitted program. -/
theorem externalOK_iff :
    externalOK p b = true ↔
      ∀ {pc : Nat} {n : Node} {target resume : Nat} {f : ContextTyping.Function},
        p.nodes[pc]? = some n → b.member n.owner = some .verified →
        n.action = .call target resume → p.functions[target]? = some f →
        f.external = true → f.before.saved = f.after.saved := by
  constructor
  · intro ok pc n target resume f found tier action callee ext
    have test := List.all_eq_true.mp ok n (lookup_member found)
    simpa [action, tier, callee, ext] using test
  · intro preserves
    apply List.all_eq_true.mpr
    intro n mem
    obtain ⟨pc, found⟩ := List.mem_iff_getElem?.mp mem
    cases action : n.action with
    | call target resume =>
      by_cases tier : b.member n.owner = some .verified
      · cases callee : p.functions[target]? with
        | none => simp [tier, callee]
        | some f =>
          cases ext : f.external with
          | false => simp [tier, callee, ext]
          | true => simp [tier, callee, ext, preserves found tier action callee ext]
      · simp [tier]
    | _ => rfl

/-- With no native grants, call admission discharges the stack check
even when the program contains unrelated external declarations. -/
theorem closed (safe : Admitted p b) (localOnly : ∀ id, b.resident id = none) :
    externalOK p b = true := by
  apply externalOK_iff.mpr
  intro pc n target resume f found tier action callee ext
  have allowed := safe found tier action callee
  simp [Target, ext, localOnly] at allowed

abbrev Saves := List (Nat × Bool)

/-- Replay just the saves made since entry. A restore must match a
local save and the successor must have the interrupt bit saved then. -/
def advance (p : Program) (pc : Nat) (pending : Saves) : Option Saves := do
  let n ← p.nodes[pc]?
  match n.action with
  | .primitive (.saveIRQ t) _ => some ((t, n.before.irqOff) :: pending)
  | .primitive (.restoreIRQ t) next =>
    let (token, off) :: rest := pending | none
    let dest ← p.nodes[next]?
    if token = t ∧ dest.before.irqOff = off then some rest else none
  | _ => some pending

def replay (p : Program) : List Nat → Saves → Option Saves
  | [], pending => some pending
  | pc :: rest, pending => (advance p pc pending).bind (replay p rest)

private def Above (base now : ContextTyping.State) (pending : Saves) : Prop :=
  now.saved = pending ++ base.saved ∧ ∀ w ∈ pending, owns base w.1 = false

private theorem saved_held {s : ContextTyping.State} (valid : validState p.resources s = true)
    {w} (mem : w ∈ s.saved) : owns s w.1 = true := by
  exact (Bool.and_eq_true_iff.mp (List.all_eq_true.mp (Bool.and_eq_true_iff.mp valid).2 w mem)).2

private theorem advance_ok (checked : check p = true) (opaqueOK : externalOK p b = true)
    (effects : NativeSound native) (typed : Typed p m)
    (here : Located p b m.pc m.stack)
    {base : ContextTyping.State} (valid : validState p.resources base = true)
    (before : Keeps base m.state) (after : Keeps base u.state)
    {pending} (above : Above base m.state pending) (step : ContextTyping.Step p native m u) :
    ∃ next, advance p m.pc pending = some next ∧ Above base u.state next := by
  cases step with
  | primitive found action =>
    rename_i n op next
    have allowed := checked_primitive_obligations checked typed found action
    have basic := (Bool.and_eq_true_iff.mp allowed).1
    obtain ⟨current, lookup, state⟩ := typed.1
    have same := Option.some.inj (lookup.symm.trans found)
    subst current
    cases op with
    | saveIRQ t =>
      have fresh : owns base t = false := by
        cases h : owns base t with
        | false => rfl
        | true => simp [basicPermitted, before t h] at basic
      refine ⟨(t, m.state.irqOff) :: pending, by simp [advance, found, action, state], ?_⟩
      exact ⟨by simp [ContextTyping.execute, above.1], List.forall_mem_cons.mpr ⟨fresh, above.2⟩⟩
    | restoreIRQ t =>
      cases pending with
      | nil =>
        have eq : m.state.saved = base.saved := by simpa using above.1
        cases saved : base.saved with
        | nil => simp [basicPermitted, eq, saved] at basic
        | cons w rest =>
          obtain ⟨token, off⟩ := w
          have held := saved_held (p := p) valid (w := (token, off)) (by simp [saved])
          simp [basicPermitted, eq, saved] at basic
          have matchToken : token = t := basic.2
          subst token
          have kept := after t held
          cases bit : m.state.held[t]? <;>
            simp [owns, ContextTyping.execute, List.getElem?_set_self', bit] at kept
      | cons w rest =>
        obtain ⟨token, off⟩ := w
        have eq : m.state.saved = (token, off) :: (rest ++ base.saved) := above.1
        simp [basicPermitted, eq] at basic
        have matchToken : token = t := basic.2
        subst token
        obtain ⟨_, _, ok⟩ := node_action (checked_node checked found)
        have cont := (Bool.and_eq_true_iff.mp (by simpa only [action] using ok)).2
        obtain ⟨dest, atDest, destState⟩ := continues_sound cont
        have bit : dest.before.irqOff = off := by
          simp [destState, ← state, ContextTyping.execute, eq]
        exact ⟨rest, by simp [advance, found, action, atDest, bit],
          by simp [ContextTyping.execute, eq], (List.forall_mem_cons.mp above.2).2⟩
    | _ => exact ⟨pending, by simp [advance, found, action], above.1, above.2⟩
  | nativeCall found action callee external executed =>
    obtain ⟨current, lookup, state⟩ := typed.1
    have same := Option.some.inj (lookup.symm.trans found)
    subst current
    have entry := state.trans (call_facts (checked_node checked found) action callee).1
    have exit := effects _ _ _ external entry executed
    obtain ⟨node, atPC, tier, _⟩ := here
    have eq := Option.some.inj (atPC.symm.trans found)
    subst node
    have preserves := externalOK_iff.mp opaqueOK found tier action callee external
    refine ⟨pending, by simp [advance, found, action], ?_, above.2⟩
    simpa [exit, entry, preserves] using above.1
  | call found action _ _ | branch found action _ | ret found action _ =>
    exact ⟨pending, by simp [advance, found, action], above⟩

/-- Every prefix replays above the inherited stack. The result contains
only tokens absent at entry. At an outer return no local saves remain. -/
theorem history (checked : check p = true) (balance : balanced p = true)
    (opaqueOK : externalOK p b = true) (safe : Admitted p b) (effects : NativeSound native)
    {id f entry} (fn : p.functions[id]? = some f) (found : p.nodes[f.entry]? = some entry)
    (owner : entry.owner = id) (body : f.external = false)
    (tier : b.member id = some .verified)
    {pcs} (path : Follows (ContextTyping.Step p native) ⟨f.entry, f.before, []⟩ pcs u) :
    ∃ pending, replay p pcs [] = some pending ∧ u.state.saved = pending ++ f.before.saved ∧
      (∀ w ∈ pending, owns f.before w.1 = false) ∧
      (∀ n, p.nodes[u.pc]? = some n → u.stack = [] → n.action = .ret → pending = []) := by
  have valid : validState p.resources f.before = true := by
    have ok := checked_function checked fn
    simp only [functionOK, Bool.and_eq_true] at ok
    exact ok.1.1.1.1
  have follow {m : Machine} {trace : List Nat} {initial : Saves}
      (typed : Typed p m) (here : Located p b m.pc m.stack) (root : Root p id m.pc m.stack)
      (above : Above f.before m.state initial)
      (run : Follows (ContextTyping.Step p native) m trace u) :
      ∃ pending, replay p trace initial = some pending ∧ Above f.before u.state pending ∧
        Root p id u.pc u.stack := by
    induction trace generalizing m initial with
    | nil =>
      have eq : m = u := run
      subst m
      exact ⟨initial, rfl, above, root⟩
    | cons pc rest ih =>
      obtain ⟨rfl, next, step, tail⟩ := run
      have before := root_kept checked balance safe effects typed here (.nil _) fn root
      have after := root_kept checked balance safe effects typed here
        (.cons step (.nil _)) fn root
      obtain ⟨middle, update, kept⟩ := advance_ok checked opaqueOK effects typed here valid
        before after above step
      obtain ⟨pending, result, final, bottom⟩ := ih (checked_step checked effects typed step)
        (step_located checked safe here step) (root_step checked root step) kept tail
      exact ⟨pending, by simp [replay, update, result], final, bottom⟩
  obtain ⟨typed, here, root⟩ := local_start checked fn found owner body tier
  obtain ⟨pending, result, final, bottom⟩ := follow (initial := []) typed here root
    (by simp [Above]) path
  refine ⟨pending, result, final.1, final.2, ?_⟩
  intro n lookup empty ret
  have same : n.owner = id := by simpa [Root, rootPC, empty, lookup] using bottom
  have exit := checked_returns_preserve_obligations checked effects typed
    (follows_iff.mpr ⟨pcs, path⟩) lookup ret (same.symm ▸ fn : p.functions[n.owner]? = some f)
  have ok := checked_function checked fn
  simp only [functionOK, Bool.and_eq_true] at ok
  apply List.eq_nil_iff_forall_not_mem.mpr
  intro w mem
  have live : w ∈ f.after.saved := by rw [← exit, final.1]; exact List.mem_append_left _ mem
  have held := saved_held (p := p) ok.1.1.1.2 live
  have absent := final.2 w mem
  have old : owns f.before w.1 = true := by simpa only [owns, same_tokens balance fn] using held
  simp [old] at absent

variable {q : Program} {r back : Relocation}

/-- The trace check compares actions, not their state annotations.
Typing supplies the saved bit at the source and the restored bit at
the destination, even if the trace ends immediately after a restore. -/
private theorem move_advance (ok : r.checkAt p q m.pc = true)
    (old : Typed p m) (new : Typed q (r.machine m))
    (oldNext : Typed p u) (newNext : Typed q (r.machine u))
    (step : ContextTyping.Step p native m u) (pending : Saves) :
    advance q (r.pc m.pc) pending = advance p m.pc pending := by
  obtain ⟨n, found, before⟩ := old.1
  obtain ⟨t, atPC, _, same, _⟩ := Relocation.instruction ok found
  obtain ⟨current, lookup, state⟩ := new.1
  have eq : current = t := Option.some.inj (lookup.symm.trans atPC)
  subst current
  have source : t.before = n.before := state.symm.trans before
  have next : ∀ op dest, n.action = .primitive op dest → u.pc = dest := by
    intro op dest act
    cases step with
    | primitive hit action =>
      have sameNode := Option.some.inj (found.symm.trans hit)
      subst n
      rw [action] at act
      exact (Action.primitive.inj act).2
    | branch hit action _ | call hit action _ _ | nativeCall hit action _ _ _ |
      ret hit action _ =>
      have sameNode := Option.some.inj (found.symm.trans hit)
      subst n
      rw [action] at act
      contradiction
  cases act : n.action with
  | primitive op dest =>
    obtain ⟨a, pa, sa⟩ := oldNext.1
    obtain ⟨b, pb, sb⟩ := newNext.1
    change q.nodes[r.pc u.pc]? = some b at pb
    rw [next _ _ act] at pa pb
    have successor : b.before = a.before := sb.symm.trans sa
    cases op <;> simp [advance, found, atPC, same, act, Relocation.action, source, pa, pb, successor]
  | _ => simp [advance, found, atPC, same, act, Relocation.action]

/-- Renumbering a typed path preserves replay for every initial save
stack. An unmatched restore still fails after translation. -/
theorem relocated {pcs : List Nat} (checked : check p = true) (target : check q = true)
    (effects : NativeSound native) (old : Typed p m) (new : Typed q (r.machine m))
    (ok : r.checkTrace p q pcs = true) (path : Follows (ContextTyping.Step p native) m pcs u)
    (pending : Saves) :
    replay q (pcs.map r.pc) pending = replay p pcs pending := by
  induction pcs generalizing m pending with
  | nil => rfl
  | cons pc rest ih =>
    obtain ⟨rfl, next, step, tail⟩ := path
    simp only [Relocation.checkTrace, List.all_cons, Bool.and_eq_true] at ok
    have oldNext := checked_step checked effects old step
    have newNext := checked_step target effects new (Relocation.move_step ok.2.1 step)
    have restOK : r.checkTrace p q rest = true := Bool.and_eq_true_iff.mpr ⟨ok.1, ok.2.2⟩
    rw [List.map_cons, replay, replay, move_advance ok.2.1 old new oldNext newNext step]
    exact congrArg _ (funext (ih oldNext newNext restOK tail))

private theorem replay_append (first last : List Nat) (pending : Saves) :
    replay p (first ++ last) pending = (replay p first pending).bind (replay p last) := by
  induction first generalizing pending with
  | nil => rfl
  | cons pc rest ih =>
    cases update : advance p pc pending <;> simp [replay, update, ih]

/-- The save stack at a pause can feed the replacement directly. The
result of its continuation is exactly the local stack after rollback.
Only the original snapshot needs a balance and external stack check
for this region, since every replacement step maps back to it. -/
theorem rollback_history {pcs more region : List Nat} {v : Machine}
    (checked : check p = true) (target : check q = true) (balance : balanced p = true)
    (opaqueOK : externalOK p b = true) (safe : Admitted p b) (effects : NativeSound native)
    {id f entry} (fn : p.functions[id]? = some f) (found : p.nodes[f.entry]? = some entry)
    (owner : entry.owner = id) (body : f.external = false)
    (tier : b.member id = some .verified)
    (new : Typed q ⟨r.pc f.entry, f.before, []⟩)
    (ok : r.checkRegion p q f.entry region = true)
    (inv : region.all (r.inverseAt back p) = true)
    (before : Follows (ContextTyping.Step p native) ⟨f.entry, f.before, []⟩ pcs u)
    (after : Follows (ContextTyping.Step q native) (r.machine u) more v) :
    ∃ carried pending,
      replay p pcs [] = some carried ∧ replay q (pcs.map r.pc) [] = some carried ∧
      u.state.saved = carried ++ f.before.saved ∧
      replay q more carried = some pending ∧
      replay p (pcs ++ more.map back.pc) [] = some pending ∧
      v.state.saved = pending ++ f.before.saved ∧
      (∀ n, p.nodes[back.pc v.pc]? = some n → v.stack = [] → n.action = .ret → pending = []) := by
  have old := (local_start checked fn found owner body tier).1
  have prefixOK := (Relocation.region_covers ok before).1
  have moved := (Relocation.replay prefixOK before).1
  have whole : Follows (ContextTyping.Step q native) ⟨r.pc f.entry, f.before, []⟩
      (pcs.map r.pc ++ more) v := Relocation.append_path moved after
  have all := (Relocation.region_covers (Relocation.reverse_region ok inv) whole).1
  simp only [Relocation.checkTrace, List.all_append, Bool.and_eq_true] at all
  have tailOK : back.checkTrace q p more = true := Bool.and_eq_true_iff.mpr ⟨all.1, all.2.2⟩
  have paused := checked_execution checked effects old (follows_iff.mpr ⟨_, before⟩)
  have translated := checked_execution target effects new (follows_iff.mpr ⟨_, moved⟩)
  have restored : Typed p (back.machine (r.machine u)) := by
    rw [Relocation.undo_pause ok inv before]
    exact paused
  obtain ⟨carried, first, start, _⟩ := history checked balance opaqueOK safe effects
    fn found owner body tier before
  have continuation := (Relocation.rollback_after ok inv before after).1
  obtain ⟨pending, result, final, _, exit⟩ := history checked balance opaqueOK safe effects
    fn found owner body tier (Relocation.append_path before continuation)
  refine ⟨carried, pending, first, (relocated checked target effects old new prefixOK before
    []).trans first, start, ?_, result, final, ?_⟩
  · rw [replay_append, first] at result
    exact (relocated target checked effects translated restored tailOK after carried).symm.trans result
  · intro n lookup empty ret
    exact exit n lookup (by simp [Relocation.machine, empty]) ret

/-- Recover the local saves at a pause from the two stacks alone.
Check the entire inherited suffix, including the saved bits. -/
def checkpoint (base now : Saves) : Option Saves :=
  let depth := now.length - base.length
  if now.drop depth = base then some (now.take depth) else none

theorem checkpoint_iff {base now pending : Saves} :
    checkpoint base now = some pending ↔ now = pending ++ base := by
  constructor
  · unfold checkpoint
    dsimp only
    split
    · next suffix =>
      intro result
      have split := List.take_append_drop (now.length - base.length) now
      rw [suffix, Option.some.inj result] at split
      exact split.symm
    · simp
  · rintro rfl
    simp [checkpoint]

private theorem advance_injective {pc : Nat} {left right result : Saves}
    (a : advance p pc left = some result) (b : advance p pc right = some result) :
    left = right := by
  cases node : p.nodes[pc]? with
  | none => simp [advance, node] at a
  | some n =>
    cases act : n.action with
    | primitive op next =>
      cases op with
      | restoreIRQ t =>
        cases left with
        | nil => simp [advance, node, act] at a
        | cons x xs =>
          cases right with
          | nil => simp [advance, node, act] at b
          | cons y ys =>
            obtain ⟨tx, bx⟩ := x
            obtain ⟨ty, by'⟩ := y
            cases dest : p.nodes[next]? <;>
              simp [advance, node, act, dest] at a b
            simp_all
      | saveIRQ t =>
        have same := a.trans b.symm
        simpa [advance, node, act] using same
      | _ => simpa [advance, node, act] using a.trans b.symm
    | _ => simpa [advance, node, act] using a.trans b.symm

/-- For a fixed continuation a successful final stack determines its
starting stack. This does not require the trace to be reachable. -/
theorem replay_injective {pcs : List Nat} {left right result : Saves}
    (a : replay p pcs left = some result) (b : replay p pcs right = some result) :
    left = right := by
  induction pcs generalizing left right with
  | nil => exact Option.some.inj (a.trans b.symm)
  | cons pc rest ih =>
    cases x : advance p pc left with
    | none => simp [replay, x] at a
    | some l =>
      cases y : advance p pc right with
      | none => simp [replay, y] at b
      | some r =>
        simp only [replay, x, y, Option.bind_some] at a b
        have eq := ih a b
        exact advance_injective x (eq.symm ▸ y)

/-- For a reachable pause no prefix log is needed to recover local
saves. Exactly one starting stack replays to the recovered endpoint,
both in the replacement and after mapping its steps back. -/
theorem rollback_checkpoint {more region : List Nat} {v : Machine}
    (checked : check p = true) (target : check q = true) (balance : balanced p = true)
    (opaqueOK : externalOK p b = true) (safe : Admitted p b) (effects : NativeSound native)
    {id f entry} (fn : p.functions[id]? = some f) (found : p.nodes[f.entry]? = some entry)
    (owner : entry.owner = id) (body : f.external = false)
    (tier : b.member id = some .verified)
    (new : Typed q ⟨r.pc f.entry, f.before, []⟩)
    (ok : r.checkRegion p q f.entry region = true)
    (inv : region.all (r.inverseAt back p) = true)
    (before : ContextTyping.Execution (ContextTyping.Step p native) ⟨f.entry, f.before, []⟩ u)
    (after : Follows (ContextTyping.Step q native) (r.machine u) more v) :
    ∃ carried pending,
      checkpoint f.before.saved u.state.saved = some carried ∧
      checkpoint f.before.saved v.state.saved = some pending ∧
      ∀ proposed,
        (replay q more proposed = some pending ↔ proposed = carried) ∧
        (replay p (more.map back.pc) proposed = some pending ↔ proposed = carried) := by
  obtain ⟨pcs, path⟩ := follows_iff.mp before
  obtain ⟨carried, pending, first, _, start, replacement, original, finish, _⟩ :=
    rollback_history checked target balance opaqueOK safe effects fn found owner body tier
      new ok inv path after
  rw [replay_append, first] at original
  have restored : replay p (more.map back.pc) carried = some pending := original
  refine ⟨carried, pending, checkpoint_iff.mpr start, checkpoint_iff.mpr finish, fun _ =>
    ⟨⟨fun h => replay_injective h replacement, ?_⟩, ⟨fun h => replay_injective h restored, ?_⟩⟩⟩
  · rintro rfl
    exact replacement
  · rintro rfl
    exact restored

-- The outer save inherited at entry records interrupts enabled. A
-- nested save must restore the disabled state even after an enable.
private def inheritedSave : ContextTyping.State :=
  ⟨.task, true, true, [true, false, false], [(0, false)]⟩

private def nestedSave : Program :=
  let a := ContextTyping.execute inheritedSave (.saveIRQ 1)
  let b := ContextTyping.execute a .enableIRQ
  let c := ContextTyping.execute b (.saveIRQ 2)
  ⟨List.replicate 3 ⟨"flags", .irqSave⟩,
   [⟨inheritedSave, inheritedSave, 0, false, false⟩, ⟨a, a, 4, false, false⟩],
   [⟨0, inheritedSave, .primitive (.saveIRQ 1) 1⟩, ⟨0, a, .call 1 2⟩,
    ⟨0, a, .primitive (.restoreIRQ 1) 3⟩, ⟨0, inheritedSave, .ret⟩,
    ⟨1, a, .primitive .enableIRQ 5⟩, ⟨1, b, .primitive (.saveIRQ 2) 6⟩,
    ⟨1, c, .primitive (.restoreIRQ 2) 7⟩, ⟨1, b, .primitive .disableIRQ 8⟩,
    ⟨1, a, .ret⟩]⟩

example : check nestedSave = true ∧ balanced nestedSave = true ∧
    externalOK nestedSave ⟨fun _ => some .verified, fun _ => none, fun _ => false⟩ = true ∧
    replay nestedSave [0, 1, 4, 5] [] = some [(2, false), (1, true)] ∧
    replay nestedSave [0, 1, 4, 5, 6, 7, 8, 2] [] = some [] ∧
    replay nestedSave [0, 1, 4, 5, 2] [] = none ∧ replay nestedSave [2] [] = none := by decide

-- Action matching alone allows a different bit at the entry. Both
-- programs check independently, but the initial states do not match.
private def oneSave (off : Bool) : Program :=
  let start := {inheritedSave with irqOff := off}
  let saved := ContextTyping.execute start (.saveIRQ 1)
  ⟨nestedSave.resources, [⟨start, start, 0, false, false⟩],
   [⟨0, start, .primitive (.saveIRQ 1) 1⟩, ⟨0, saved, .primitive (.restoreIRQ 1) 2⟩,
    ⟨0, start, .ret⟩]⟩

example : check (oneSave false) = true ∧ check (oneSave true) = true ∧
    Relocation.checkTrace ⟨id, id⟩ (oneSave false) (oneSave true) [0, 1] = true ∧
    replay (oneSave false) [0] [] ≠ replay (oneSave true) [0] [] ∧
    replay (oneSave false) [1] [(1, false)] = some [] ∧
    replay (oneSave true) [1] [(1, false)] = none := by decide

-- The first body calls a native function which changes a saved bit.
-- The second has no calls. Both selections pass ordinary call admission.
private def changedBit : Program :=
  let other := {inheritedSave with saved := [(0, true)]}
  ⟨nestedSave.resources,
   [⟨inheritedSave, other, 0, false, false⟩,
    ⟨inheritedSave, inheritedSave, 2, false, false⟩,
    ⟨inheritedSave, other, 0, true, false⟩],
   [⟨0, inheritedSave, .call 2 1⟩, ⟨0, other, .ret⟩, ⟨1, inheritedSave, .ret⟩]⟩

private def selectBody (id : Nat) : Boundary :=
  ⟨fun i => if i = id then some .verified else none,
   fun _ => some ⟨true, true, true, false, false⟩, fun _ => false⟩

example : check changedBit = true ∧ balanced changedBit = true ∧
    Publication.violations changedBit (selectBody 0) = [] ∧
    Publication.violations changedBit (selectBody 1) = [] ∧
    externalOK changedBit (selectBody 0) = false ∧
    externalOK changedBit (selectBody 1) = true := by decide

end IRQ

/-- Keep only changes of one slot. Crediting a token held at the start
gives complete acquisition/release pairs followed by exactly one open
acquisition if the token is held at the end. This includes repeated
visits to the same instruction and reuse of the same slot. -/
theorem token_pairs (checked : check p = true) (balance : balanced p = true)
    (effects : NativeSound native) (typed : Typed p m)
    {object token kind} (resource : p.resources[token]? = some ⟨object, kind⟩)
    (ordinary : kind ≠ .irqSave)
    {pcs} (path : Follows (ContextTyping.Step p native) m pcs u) :
    ∃ count : Nat,
      (if owns m.state token then [true] else []) ++ pcs.filterMap (tokenChange p token) =
        (List.replicate count [true, false]).flatten ++
          (if owns u.state token then [true] else []) := by
  induction pcs generalizing m with
  | nil =>
    have eq : m = u := path
    subst u
    exact ⟨0, by simp⟩
  | cons pc pcs ih =>
    obtain ⟨rfl, t, step, tail⟩ := path
    obtain ⟨count, pairs⟩ := ih (checked_step checked effects typed step) tail
    rw [token_step checked balance effects typed resource ordinary step] at pairs
    cases change : tokenChange p token m.pc with
    | none => exact ⟨count, by simpa [change] using pairs⟩
    | some bit =>
      have before := change_requires checked typed change
      cases bit with
      | true => exact ⟨count, by simpa [before, change] using pairs⟩
      | false =>
        refine ⟨count + 1, ?_⟩
        simp [change] at pairs
        simp [before, change, List.replicate_succ, pairs]

/-- At a return, a slot absent both at the start of the path and in
the returning function's entry contract has no unmatched operation. -/
theorem return_pairs (checked : check p = true) (balance : balanced p = true)
    (effects : NativeSound native) (typed : Typed p m)
    {object token kind} (resource : p.resources[token]? = some ⟨object, kind⟩)
    (ordinary : kind ≠ .irqSave)
    {pcs} (path : Follows (ContextTyping.Step p native) m pcs u)
    {n f} (found : p.nodes[u.pc]? = some n) (action : n.action = .ret)
    (fn : p.functions[n.owner]? = some f)
    (empty : owns f.before token = false) (start : owns m.state token = false) :
    ∃ count : Nat, pcs.filterMap (tokenChange p token) =
      (List.replicate count [true, false]).flatten := by
  have run := follows_iff.mpr ⟨pcs, path⟩
  have exit := (return_exact checked balance effects typed run found action fn).1
  have dropped : owns u.state token = false := by simpa [owns, exit] using empty
  simpa [start, dropped] using token_pairs checked balance effects typed resource ordinary path

/-- Last ownership change, with its instruction address. A later retain
can reuse the slot after an earlier release. -/
def lastChange (p : Program) (token : Nat) : List Nat → Option (Nat × Bool)
  | [] => none
  | pc :: rest => (lastChange p token rest).orElse fun _ =>
      (tokenChange p token pc).map fun bit => (pc, bit)

theorem token_replay (checked : check p = true) (balance : balanced p = true)
    (effects : NativeSound native) (typed : Typed p m)
    {object token kind} (resource : p.resources[token]? = some ⟨object, kind⟩)
    (ordinary : kind ≠ .irqSave)
    {pcs} (path : Follows (ContextTyping.Step p native) m pcs u) :
    owns u.state token = ((lastChange p token pcs).map Prod.snd).getD (owns m.state token) := by
  induction pcs generalizing m with
  | nil =>
    have eq : m = u := path
    subst u
    rfl
  | cons pc rest ih =>
    obtain ⟨rfl, t, step, tail⟩ := path
    rw [ih (checked_step checked effects typed step) tail, token_step checked balance effects typed resource ordinary step]
    cases h : lastChange p token rest <;> cases c : tokenChange p token m.pc <;>
      simp [lastChange, h, c, Option.orElse]

theorem lastChange_split {token pc bit pcs} (last : lastChange p token pcs = some (pc, bit)) :
    ∃ pre post, pcs = pre ++ pc :: post ∧ tokenChange p token pc = some bit ∧
      ∀ j ∈ post, tokenChange p token j = none := by
  have quiet (xs : List Nat) (h : lastChange p token xs = none) :
      ∀ j ∈ xs, tokenChange p token j = none := by
    induction xs with
    | nil => simp
    | cons i xs ih =>
      cases tail : lastChange p token xs with
      | some => simp [lastChange, tail, Option.orElse] at h
      | none =>
        simp [lastChange, tail, Option.orElse] at h
        exact List.forall_mem_cons.mpr ⟨h, ih tail⟩
  induction pcs with
  | nil => simp [lastChange] at last
  | cons i xs ih =>
    cases tail : lastChange p token xs with
    | some pair =>
      simp [lastChange, tail, Option.orElse] at last
      subst pair
      obtain ⟨pre, post, eq, change, later⟩ := ih tail
      exact ⟨i :: pre, post, by rw [eq]; rfl, change, later⟩
    | none =>
      cases c : tokenChange p token i with
      | none => simp [lastChange, tail, c, Option.orElse] at last
      | some b =>
        simp [lastChange, tail, c, Option.orElse] at last
        obtain ⟨rfl, rfl⟩ := last
        exact ⟨[], xs, rfl, c, quiet xs tail⟩

/-- Starting with an empty slot, a live token must have a last
acquisition on the actual path, without any intervening release. -/
private theorem last_acquisition (checked : check p = true) (balance : balanced p = true)
    (effects : NativeSound native) (typed : Typed p m)
    {object token kind} (resource : p.resources[token]? = some ⟨object, kind⟩)
    (ordinary : kind ≠ .irqSave)
    {pcs} (path : Follows (ContextTyping.Step p native) m pcs u)
    (empty : owns m.state token = false) (live : owns u.state token = true) :
    ∃ pre pc post n op next, pcs = pre ++ pc :: post ∧ p.nodes[pc]? = some n ∧
      n.action = .primitive op next ∧ basicPermitted p.resources n.before op = true ∧
      (op = .acquire token ∨ ∃ parent, op = .getRef token parent) ∧
      ∀ j ∈ post, tokenChange p token j = none := by
  have eq := token_replay checked balance effects typed resource ordinary path
  rw [live, empty] at eq
  cases last : lastChange p token pcs with
  | none => simp [last] at eq
  | some pair =>
    obtain ⟨pc, bit⟩ := pair
    simp [last] at eq
    subst bit
    obtain ⟨pre, post, split, change, later⟩ := lastChange_split last
    have hit : ∃ n op next, p.nodes[pc]? = some n ∧ n.action = .primitive op next ∧
        (op = .acquire token ∨ ∃ parent, op = .getRef token parent) := by
      cases lookup : p.nodes[pc]? with
      | none => simp [tokenChange, lookup] at change
      | some n =>
        cases act : n.action with
        | primitive op next =>
          refine ⟨n, op, next, rfl, act, ?_⟩
          cases op <;> simp [tokenChange, lookup, act] at change ⊢ <;> simp [change]
        | _ => simp [tokenChange, lookup, act] at change
    obtain ⟨n, op, next, found, action, kindOf⟩ := hit
    obtain ⟨_, _, ok⟩ := node_action (checked_node checked found)
    rw [action] at ok
    exact ⟨pre, pc, post, n, op, next, split, found, action,
      (Bool.and_eq_true_iff.mp (Bool.and_eq_true_iff.mp ok).1).1, kindOf, later⟩

/-- The retain must be for this slot. Using it as a parent for another
reference does not replace the original acquisition. -/
theorem outstanding_retain (checked : check p = true) (balance : balanced p = true)
    (effects : NativeSound native) (typed : Typed p m)
    {object token} (ref : p.resources[token]? = some ⟨object, .reference⟩)
    {pcs} (path : Follows (ContextTyping.Step p native) m pcs u)
    (empty : owns m.state token = false) (live : owns u.state token = true) :
    ∃ pre pc post n parent next, pcs = pre ++ pc :: post ∧ p.nodes[pc]? = some n ∧
      n.action = .primitive (.getRef token parent) next ∧
      ∀ j ∈ post, tokenChange p token j = none := by
  obtain ⟨pre, pc, post, n, op, next, split, found, action, allowed, kind, later⟩ :=
    last_acquisition checked balance effects typed ref (by decide) path empty live
  rcases kind with rfl | ⟨parent, rfl⟩
  · simp [basicPermitted, resourceIs, ref] at allowed
  · exact ⟨pre, pc, post, n, parent, next, split, found, action, later⟩

/-- Start at any point where the mutex is absent, including immediately
after its release. Before another unlock the same token must be acquired
again, regardless of how many other mutexes the path acquires. -/
theorem mutex_reacquired (checked : check p = true) (balance : balanced p = true)
    (effects : NativeSound native) (typed : Typed p m)
    {object token} (mutex : p.resources[token]? = some ⟨object, .mutex⟩)
    {pcs} (path : Follows (ContextTyping.Step p native) m pcs u)
    (empty : owns m.state token = false)
    {n next} (found : p.nodes[u.pc]? = some n) (release : n.action = .primitive (.release token) next) :
    ∃ pre pc post node dest, pcs = pre ++ pc :: post ∧ p.nodes[pc]? = some node ∧
      node.action = .primitive (.acquire token) dest ∧
      ∀ j ∈ post, tokenChange p token j = none := by
  have reached := checked_execution checked effects typed (follows_iff.mpr ⟨pcs, path⟩)
  have ok := checked_primitive_obligations checked reached found release
  have live := (Bool.and_eq_true_iff.mp (Bool.and_eq_true_iff.mp ok).1).1
  obtain ⟨pre, pc, post, node, op, dest, split, lookup, act, allowed, kind, later⟩ :=
    last_acquisition checked balance effects typed mutex (by decide) path empty live
  rcases kind with rfl | ⟨parent, rfl⟩
  · exact ⟨pre, pc, post, node, dest, split, lookup, act, later⟩
  · simp [basicPermitted, resourceIs, mutex] at allowed

/-- Any path from a locally held token to a return whose entry
lacked it must contain a release of that very slot. Matching the number
of held tokens without releasing this one cannot suffice. -/
theorem return_releases (checked : check p = true) (balance : balanced p = true)
    (effects : NativeSound native) (typed : Typed p m)
    {object token kind} (resource : p.resources[token]? = some ⟨object, kind⟩)
    (ordinary : kind ≠ .irqSave)
    {pcs} (path : Follows (ContextTyping.Step p native) m pcs u)
    {n f} (found : p.nodes[u.pc]? = some n) (action : n.action = .ret)
    (fn : p.functions[n.owner]? = some f)
    (empty : owns f.before token = false) (live : owns m.state token = true) :
    ∃ pc ∈ pcs, ∃ node next, p.nodes[pc]? = some node ∧
      node.action = .primitive (.release token) next := by
  have run := follows_iff.mpr ⟨pcs, path⟩
  have exit := (return_exact checked balance effects typed run found action fn).1
  have dropped : owns u.state token = false := by simpa [owns, exit] using empty
  have eq := token_replay checked balance effects typed resource ordinary path
  rw [dropped, live] at eq
  cases last : lastChange p token pcs with
  | none => simp [last] at eq
  | some pair =>
    obtain ⟨pc, bit⟩ := pair
    simp [last] at eq
    subst bit
    obtain ⟨pre, post, split, change, _⟩ := lastChange_split last
    refine ⟨pc, by simp [split], ?_⟩
    cases lookup : p.nodes[pc]? with
    | none => simp [tokenChange, lookup] at change
    | some node =>
      cases act : node.action with
      | primitive op next =>
        refine ⟨node, next, rfl, ?_⟩
        cases op <;> simp [tokenChange, lookup, act] at change ⊢ <;> simp [change]
      | _ => simp [tokenChange, lookup, act] at change

namespace Counted

/-- Group distinct tokens by both resident identity and kind. Two
references to one object remain two slots, even under the same name. -/
def slots (p : Program) (resolve : String → Nat) (key : Nat) (kind : ResourceKind) : List Nat :=
  (List.range p.resources.length).filter fun i =>
    (p.resources[i]?).any fun r => decide (resolve r.object = key ∧ r.kind = kind)

def heldCount (s : ContextTyping.State) (ids : List Nat) : Nat :=
  ids.countP (owns s)

/-- Project the original instruction sequence in execution order.
A retain adds only the new reference, never its parent. -/
def change (p : Program) (ids : List Nat) (pc : Nat) : Option Bool :=
  match (p.nodes[pc]?).map Node.action with
  | some (.primitive (.acquire t) _) | some (.primitive (.getRef t _) _) =>
    if t ∈ ids then some true else none
  | some (.primitive (.release t) _) => if t ∈ ids then some false else none
  | _ => none

private theorem split_change {i : Nat} {ids : List Nat} (fresh : i ∉ ids) (pc : Nat) :
    (change p (i :: ids) pc).toList =
      (tokenChange p i pc).toList ++ (change p ids pc).toList := by
  unfold change tokenChange
  cases (p.nodes[pc]?).map Node.action with
  | none => rfl
  | some a =>
    cases a with
    | primitive op _ =>
      cases op <;> simp [List.mem_cons] <;> split <;> split <;> simp_all
    | _ => rfl

private theorem split_count {i : Nat} {ids : List Nat} (fresh : i ∉ ids)
    (pcs : List Nat) (bit : Bool) :
    (pcs.filterMap (change p (i :: ids))).count bit =
      (pcs.filterMap (tokenChange p i)).count bit + (pcs.filterMap (change p ids)).count bit := by
  induction pcs with
  | nil => rfl
  | cons pc tail ih =>
    have cons (f : Nat → Option Bool) :
        (pc :: tail).filterMap f = (f pc).toList ++ tail.filterMap f := by
      cases h : f pc <;> simp [h]
    simp only [cons, split_change fresh, List.count_append, ih]
    omega

private theorem token_count (checked : check p = true) (balance : balanced p = true)
    (effects : NativeSound native) (typed : Typed p m)
    {object i kind} (resource : p.resources[i]? = some ⟨object, kind⟩)
    (ordinary : kind ≠ .irqSave)
    {pcs} (path : Follows (ContextTyping.Step p native) m pcs u) :
    (if owns m.state i then 1 else 0) + (pcs.filterMap (tokenChange p i)).count true =
      (if owns u.state i then 1 else 0) + (pcs.filterMap (tokenChange p i)).count false := by
  obtain ⟨n, paired⟩ := token_pairs checked balance effects typed resource ordinary path
  have both (bit : Bool) : (List.replicate n [true, false]).flatten.count bit = n := by
    clear paired
    induction n with
    | zero => rfl
    | succ n ih => cases bit <;> simp [List.replicate_succ, List.count_cons, ih]
  have takes := congrArg (List.count true) paired
  have drops := congrArg (List.count false) paired
  cases a : owns m.state i <;> cases b : owns u.state i <;>
    simp [a, b, both] at takes drops ⊢ <;> omega

variable {kind : ResourceKind}

/-- Conservation for an arbitrary typed execution, even one that starts
or stops inside a call. Each visit contributes at most one event. -/
theorem conservation (checked : check p = true) (balance : balanced p = true)
    (effects : NativeSound native) (typed : Typed p m) (ordinary : kind ≠ .irqSave)
    {pcs} (path : Follows (ContextTyping.Step p native) m pcs u)
    (resolve : String → Nat) (key : Nat) :
    let ids := slots p resolve key kind
    let events := pcs.filterMap (change p ids)
    heldCount m.state ids + events.count true = heldCount u.state ids + events.count false := by
  have nodup : (slots p resolve key kind).Nodup :=
    List.nodup_range.sublist List.filter_sublist
  have member : ∀ i ∈ slots p resolve key kind, ∃ name, p.resources[i]? = some ⟨name, kind⟩ := by
    intro i hit
    have keep := (List.mem_filter.mp hit).2
    cases found : p.resources[i]? with
    | none => simp [found] at keep
    | some r =>
      obtain ⟨name, mode⟩ := r
      simp [found] at keep
      exact ⟨name, by rw [keep.2]⟩
  dsimp only
  generalize slots p resolve key kind = ids at *
  induction ids with
  | nil =>
    have silent : change p [] = fun _ => none := by
      funext pc
      unfold change
      split <;> simp
    have empty : pcs.filterMap (change p []) = [] := by
      clear path
      induction pcs <;> simp_all only [List.filterMap_nil, List.filterMap_cons, silent]
    simp [heldCount, empty]
  | cons i ids ih =>
    obtain ⟨fresh, rest⟩ := List.nodup_cons.mp nodup
    obtain ⟨⟨name, resource⟩, tail⟩ := List.forall_mem_cons.mp member
    have one := token_count checked balance effects typed resource ordinary path
    have others := ih rest tail
    rw [split_count fresh, split_count fresh]
    simp only [heldCount, List.countP_cons] at others ⊢
    omega

/-- In every finite prefix from a verified local entry, releases for
one object never outnumber new acquisitions of that kind. At the
outermost return the counts are equal, even for inherited objects. -/
theorem frame_balance (checked : check p = true) (balance : balanced p = true)
    (safe : Admitted p b) (effects : NativeSound native)
    {id f entry} (fn : p.functions[id]? = some f) (found : p.nodes[f.entry]? = some entry)
    (owner : entry.owner = id) (body : f.external = false)
    (tier : b.member id = some .verified) (ordinary : kind ≠ .irqSave)
    {pcs} (path : Follows (ContextTyping.Step p native) ⟨f.entry, f.before, []⟩ pcs u)
    (resolve : String → Nat) (key : Nat) :
    let events := pcs.filterMap (change p (slots p resolve key kind))
    events.count false ≤ events.count true ∧
      ∀ n, u.stack = [] → p.nodes[u.pc]? = some n → n.action = .ret →
        events.count false = events.count true := by
  obtain ⟨typed, here, root⟩ := local_start checked fn found owner body tier
  have run := follows_iff.mpr ⟨_, path⟩
  have kept := root_kept checked balance safe effects typed here run fn root
  have counts := conservation checked balance effects typed ordinary path resolve key
  have lower : heldCount f.before (slots p resolve key kind) ≤
      heldCount u.state (slots p resolve key kind) :=
    List.countP_mono_left fun i _ hit => kept i hit
  dsimp only at counts ⊢
  refine ⟨by omega, ?_⟩
  intro n empty lookup ret
  have final := root_after checked root run
  simp [Root, rootPC, empty, lookup] at final
  have exit := (return_exact checked balance effects typed run lookup ret (final.symm ▸ fn)).1
  have same : heldCount u.state (slots p resolve key kind) =
      heldCount f.before (slots p resolve key kind) := by
    have eq : owns u.state = owns f.before := by funext i; simp [owns, exit]
    rw [heldCount, heldCount, eq]
  omega

/-- Replay a single object's changes without saturating or wrapping.
Check the initial value even for an empty history. -/
def replay (limit : Nat) : Nat → List Bool → Option Nat
  | n, [] => if n ≤ limit then some n else none
  | n, true :: rest => if n < limit then replay limit (n+1) rest else none
  | n, false :: rest => if 0 < n ∧ n ≤ limit then replay limit (n-1) rest else none

private theorem replay_high {limit n : Nat} (high : limit < n) (events : List Bool) :
    replay limit n events = none := by
  cases events with
  | nil => simp [replay, Nat.not_le_of_lt high]
  | cons bit tail =>
    cases bit <;> simp [replay, Nat.not_le_of_lt high, Nat.not_lt_of_ge (Nat.le_of_lt high)]

private theorem replay_step {before after : Nat} (event : Option Bool)
    (eq : before + event.toList.count true = after + event.toList.count false)
    (limit : Nat) (rest : List Bool) :
    replay limit before (event.toList ++ rest) =
      if before ≤ limit then replay limit after rest else none := by
  by_cases high : limit < before
  · rw [replay_high high, if_neg (Nat.not_le_of_lt high)]
  rw [if_pos (by omega)]
  cases event with
  | none =>
    simp at eq
    subst after
    rfl
  | some bit =>
    cases bit <;> simp [List.count_cons] at eq
    · have pos : 0 < before := by omega
      have sub : before - 1 = after := by omega
      simp [replay, pos, sub, Nat.le_of_not_lt high]
    · have add : before + 1 = after := by omega
      simp only [Option.toList_some, List.cons_append, List.nil_append, replay, add]
      split
      · rfl
      · exact (replay_high (by omega) rest).symm

/-- The limit applies to the slots held together at a program point,
including those inherited from a caller. -/
def fits (p : Program) (ids : List Nat) (limit pc : Nat) : Bool :=
  (p.nodes[pc]?).any fun n => decide (heldCount n.before ids ≤ limit)

private theorem fits_state (typed : Typed p m) (ids : List Nat) (limit : Nat) :
    fits p ids limit m.pc = decide (heldCount m.state ids ≤ limit) := by
  obtain ⟨⟨n, found, same⟩, _⟩ := typed
  simp [fits, found, same]

/-- Exact on a path. Include the final PC since the last step may
acquire a token. A balanced history can still exceed the limit. -/
theorem replay_eq (checked : check p = true) (balance : balanced p = true)
    (effects : NativeSound native) (typed : Typed p m) (ordinary : kind ≠ .irqSave)
    {pcs} (path : Follows (ContextTyping.Step p native) m pcs u)
    (resolve : String → Nat) (key limit : Nat) :
    let ids := slots p resolve key kind
    replay limit (heldCount m.state ids) (pcs.filterMap (change p ids)) =
      if (pcs ++ [u.pc]).all (fits p ids limit) then some (heldCount u.state ids) else none := by
  dsimp only
  induction pcs generalizing m with
  | nil =>
    have same : m = u := path
    subst u
    simp [fits_state typed, replay]
  | cons pc tail ih =>
    obtain ⟨rfl, next, step, rest⟩ := path
    have one : Follows (ContextTyping.Step p native) m [m.pc] next :=
      ⟨rfl, next, step, rfl⟩
    have counts := conservation checked balance effects typed ordinary one resolve key
    dsimp only at counts
    let ids := slots p resolve key kind
    have head (xs : List Nat) :
        (m.pc :: xs).filterMap (change p ids) =
          (change p ids m.pc).toList ++ xs.filterMap (change p ids) := by
      cases h : change p ids m.pc <;> simp [h]
    rw [head] at counts ⊢
    simp only [List.filterMap_nil, List.append_nil] at counts
    rw [replay_step _ counts, ih (checked_step checked effects typed step) rest]
    simp only [List.cons_append, List.all_cons, fits_state typed, Bool.and_eq_true, decide_eq_true_eq]
    split <;> simp_all only [true_and, false_and, not_false_eq_true, if_false]

/-- Every finite prefix, including the empty one, can replay its
changes from the actual initial count without exhausting capacity. -/
def Suffices (p : Program)
    (native : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop)
    (m : Machine) (ids : List Nat) (limit : Nat) : Prop :=
  ∀ pcs u, Follows (ContextTyping.Step p native) m pcs u →
    replay limit (heldCount m.state ids) (pcs.filterMap (change p ids)) =
      some (heldCount u.state ids)

theorem suffices_iff (checked : check p = true) (balance : balanced p = true)
    (effects : NativeSound native) (typed : Typed p m) (ordinary : kind ≠ .irqSave)
    (resolve : String → Nat) (key limit : Nat) :
    let ids := slots p resolve key kind
    Suffices p native m ids limit ↔
      ∀ u, ContextTyping.Execution (ContextTyping.Step p native) m u →
        heldCount u.state ids ≤ limit := by
  dsimp only
  constructor
  · intro enough u run
    have final := checked_execution checked effects typed run
    obtain ⟨pcs, path⟩ := follows_iff.mp run
    have ok := enough pcs u path
    rw [replay_eq checked balance effects typed ordinary path resolve key limit] at ok
    split at ok
    · rename_i fitsAll
      have last := List.all_eq_true.mp fitsAll u.pc (by simp)
      simpa [fits_state final] using last
    · contradiction
  · intro bounded pcs u path
    rw [replay_eq checked balance effects typed ordinary path resolve key limit]
    apply if_pos
    induction pcs generalizing m with
    | nil =>
      have same : m = u := path
      subst u
      simp [fits_state typed, bounded m (.nil _)]
    | cons i rest ih =>
      obtain ⟨rfl, t, step, tail⟩ := path
      have later := ih (checked_step checked effects typed step)
        (fun v run => bounded v (.cons step run)) tail
      simp [fits_state typed, bounded m (.nil _), later]

/-- Check only the proposed region. A suspended call needs all saved
return addresses, including those not reached by following edges from
the current instruction. -/
def checkRegion (p : Program) (m : Machine) (region ids : List Nat) (limit : Nat) : Bool :=
  decide (m.pc ∈ region) && m.stack.all (fun f => decide (f.resume ∈ region)) &&
    region.all (Relocation.closedAt p region) && region.all (fits p ids limit)

theorem region_suffices (checked : check p = true) (balance : balanced p = true)
    (effects : NativeSound native) (typed : Typed p m) (ordinary : kind ≠ .irqSave)
    (resolve : String → Nat) (key limit : Nat) {region : List Nat}
    (ok : checkRegion p m region (slots p resolve key kind) limit = true) :
    Suffices p native m (slots p resolve key kind) limit := by
  simp only [checkRegion, Bool.and_eq_true, decide_eq_true_eq] at ok
  obtain ⟨⟨⟨start, stack⟩, closed⟩, bounds⟩ := ok
  apply (suffices_iff checked balance effects typed ordinary resolve key limit).mpr
  intro u run
  have here : Relocation.Covered region m :=
    ⟨start, fun f mem => of_decide_eq_true (List.all_eq_true.mp stack f mem)⟩
  have final : Relocation.Covered region u := by
    clear typed start stack
    induction run with
    | nil => exact here
    | cons step _ ih => exact ih (Relocation.covered_step closed here step)
  have atEnd := List.all_eq_true.mp bounds u.pc final.1
  simpa [fits_state (checked_execution checked effects typed run)] using atEnd

/-- A closed region can include unreachable states. A single execution
attaining its bound certifies the least capacity for all executions
from this entry or pause, without requiring every node to be reachable. -/
theorem region_minimum (checked : check p = true) (balance : balanced p = true)
    (effects : NativeSound native) (typed : Typed p m) (ordinary : kind ≠ .irqSave)
    (resolve : String → Nat) (key peak : Nat) {region : List Nat}
    (ok : checkRegion p m region (slots p resolve key kind) peak = true)
    (reached : ContextTyping.Execution (ContextTyping.Step p native) m u)
    (attained : heldCount u.state (slots p resolve key kind) = peak) (limit : Nat) :
    Suffices p native m (slots p resolve key kind) limit ↔ peak ≤ limit := by
  have exactBound := suffices_iff checked balance effects typed ordinary resolve key limit
  dsimp only at exactBound
  rw [exactBound]
  constructor
  · intro all
    rw [← attained]
    exact all u reached
  · intro wide v path
    have enough := region_suffices checked balance effects typed ordinary resolve key peak ok
    exact Nat.le_trans ((suffices_iff checked balance effects typed ordinary resolve key peak).mp
      enough v path) wide

/-- A sufficient static check. Unreachable nodes can make it
conservative. Disjoint lifetimes can share the same capacity. -/
def checkLimit (p : Program) (ids : List Nat) (limit : Nat) : Bool :=
  p.nodes.all fun n => decide (heldCount n.before ids ≤ limit)

theorem replay_checked (checked : check p = true) (balance : balanced p = true)
    (effects : NativeSound native) (typed : Typed p m) (ordinary : kind ≠ .irqSave)
    {pcs} (path : Follows (ContextTyping.Step p native) m pcs u)
    (resolve : String → Nat) (key limit : Nat)
    (bounded : checkLimit p (slots p resolve key kind) limit = true) :
    let ids := slots p resolve key kind
    replay limit (heldCount m.state ids) (pcs.filterMap (change p ids)) =
      some (heldCount u.state ids) := by
  have enough : Suffices p native m (slots p resolve key kind) limit := by
    apply (suffices_iff checked balance effects typed ordinary resolve key limit).mpr
    intro v run
    obtain ⟨⟨n, found, same⟩, _⟩ := checked_execution checked effects typed run
    simpa [same] using of_decide_eq_true (List.all_eq_true.mp bounded n (lookup_member found))
  exact enough pcs u path

/-- A segment needs at least `need` holdings and `spare` free slots
at entry. At the minimum entry count it leaves `finish` holdings. -/
structure Capacity where
  need : Nat
  spare : Nat
  finish : Nat
  deriving DecidableEq

namespace Capacity

def apply (a : Capacity) (limit start : Nat) : Option Nat :=
  if a.need ≤ start ∧ start + a.spare ≤ limit then
    some (start - a.need + a.finish)
  else none

/-- The second segment can spend the holdings left by the first.
Only the uncovered part of its demand raises the entry requirement. -/
def join (a b : Capacity) : Capacity :=
  ⟨a.need + (b.need - a.finish),
   max a.spare (a.finish + b.spare - a.need),
   b.finish + (a.finish - b.need)⟩

theorem apply_join (a b : Capacity) (limit start : Nat) :
    (a.join b).apply limit start =
      (a.apply limit start).bind (b.apply limit) := by
  by_cases ok : a.need ≤ start ∧ start + a.spare ≤ limit
  · have first : a.apply limit start = some (start - a.need + a.finish) :=
      if_pos ok
    rw [first]
    change (a.join b).apply limit start = b.apply limit (start - a.need + a.finish)
    simp only [apply, join]
    split <;> split
    · congr 1 <;> omega
    · omega
    · omega
    · rfl
  · have first : a.apply limit start = none := if_neg ok
    rw [first]
    exact if_neg (by simp only [join]; omega)

theorem join_assoc (a b c : Capacity) :
    (a.join b).join c = a.join (b.join c) := by
  simp only [join]
  congr 1 <;> omega

def summarize : List Bool → Capacity
  | [] => ⟨0, 0, 0⟩
  | true :: tail => join ⟨0, 1, 1⟩ (summarize tail)
  | false :: tail => join ⟨1, 0, 0⟩ (summarize tail)

theorem summarize_append (xs ys : List Bool) :
    summarize (xs ++ ys) = (summarize xs).join (summarize ys) := by
  induction xs with
  | nil => simp [summarize, join]
  | cons bit tail ih => cases bit <;> simp only [List.cons_append, summarize, ih, join_assoc]

theorem apply_eq (events : List Bool) (limit start : Nat) :
    (summarize events).apply limit start = replay limit start events := by
  induction events generalizing start with
  | nil => simp [summarize, apply, replay]
  | cons bit tail ih =>
    cases bit
    · rw [summarize, apply_join, replay]
      by_cases ok : 0 < start ∧ start ≤ limit
      · simp [apply, show 1 ≤ start from ok.1, ok, ok.2, ← ih]
      · have bad : ¬ (1 ≤ start ∧ start ≤ limit) := by omega
        simp [apply, bad, ok]
    · rw [summarize, apply_join, replay]
      by_cases ok : start < limit
      · simp [apply, ok, Nat.succ_le_of_lt ok, ← ih]
      · simp [apply, ok, show ¬ start + 1 ≤ limit by omega]

/-- The exact limit on this typed path includes holdings already
present at entry. The final state counts even when the last instruction
acquires a token. -/
theorem path_iff (checked : check p = true) (balance : balanced p = true)
    (effects : NativeSound native) (typed : Typed p m) (ordinary : kind ≠ .irqSave)
    {pcs} (path : Follows (ContextTyping.Step p native) m pcs u)
    (resolve : String → Nat) (key limit : Nat) :
    let ids := slots p resolve key kind
    let summary := summarize (pcs.filterMap (change p ids))
    (pcs ++ [u.pc]).all (fits p ids limit) = true ↔
      heldCount m.state ids + summary.spare ≤ limit := by
  let ids := slots p resolve key kind
  have enough : checkLimit p ids ids.length = true := by
    apply List.all_eq_true.mpr
    intro n _
    exact decide_eq_true (List.countP_le_length)
  have wide := replay_checked checked balance effects typed ordinary path resolve key _ enough
  have exactPath := replay_eq checked balance effects typed ordinary path resolve key limit
  dsimp only at wide exactPath ⊢
  rw [← apply_eq, apply] at wide exactPath
  split at wide
  · rename_i good
    simp only [good.1, true_and] at exactPath
    split at exactPath <;> split at exactPath
    · exact iff_of_true (by assumption) (by assumption)
    · contradiction
    · contradiction
    · exact iff_of_false (by assumption) (by assumption)
  · contradiction

/-- Checking the executed sites preserves the interleaving of changes
to different slots of one object. Separate per-token lists would lose
the distinction between retaining before and after a release. -/
theorem relocated {r : Relocation} {q : Program} {pcs : List Nat}
    (ok : r.checkTrace p q pcs = true) (resolve : String → Nat) (key : Nat)
    (kind : ResourceKind) :
    (pcs.map r.pc).filterMap (change q (slots q resolve key kind)) =
      pcs.filterMap (change p (slots p resolve key kind)) := by
  simp only [Relocation.checkTrace, Bool.and_eq_true, decide_eq_true_eq] at ok
  obtain ⟨layout, sites⟩ := ok
  have same : slots q resolve key kind = slots p resolve key kind := by
    unfold slots
    rw [layout]
  rw [same]
  induction pcs with
  | nil => rfl
  | cons i rest ih =>
    obtain ⟨here, later⟩ := Bool.and_eq_true_iff.mp sites
    have event : change q (slots p resolve key kind) (r.pc i) =
        change p (slots p resolve key kind) i := by
      obtain ⟨a, src, dst⟩ := Relocation.actions_at here
      unfold change
      rw [src, dst]
      cases a with
      | primitive op _ => cases op <;> rfl
      | _ => rfl
    simp only [List.map_cons, List.filterMap_cons, event, ih later]

/-- Combine a saved prefix and work done in the replacement. The
joined capacity test is exact for the entire restored path, including
both sides of the pause and the final state. Only the restored program
needs typing here. The bound concerns its states. -/
theorem rollback_iff {q : Program} {r back : Relocation} {entry : Nat}
    {region pcs more : List Nat} {s : ContextTyping.State} {v : Machine}
    (checked : check p = true) (balance : balanced p = true)
    (effects : NativeSound native) (typed : Typed p ⟨entry, s, []⟩)
    (ordinary : kind ≠ .irqSave)
    (ok : r.checkRegion p q entry region = true)
    (inv : region.all (r.inverseAt back p) = true)
    (before : Follows (ContextTyping.Step p native) ⟨entry, s, []⟩ pcs u)
    (after : Follows (ContextTyping.Step q native) (r.machine u) more v)
    (resolve : String → Nat) (key limit : Nat) :
    let ids := slots p resolve key kind
    let first := summarize (pcs.filterMap (change p ids))
    let last := summarize (more.filterMap (change q (slots q resolve key kind)))
    (pcs ++ more.map back.pc ++ [(back.machine v).pc]).all (fits p ids limit) = true ↔
      heldCount s ids + (first.join last).spare ≤ limit := by
  obtain ⟨tail, _, valid⟩ := Relocation.rollback_trace ok inv before after
  have exactPath := path_iff checked balance effects typed ordinary
    (Relocation.append_path before tail) resolve key limit
  dsimp only at exactPath ⊢
  rw [List.filterMap_append, summarize_append, relocated valid] at exactPath
  exact exactPath

-- These segments have zero net change, but only the second can
-- start at zero. The first can run at a full counter.
example :
    summarize [false, true] = ⟨1, 0, 1⟩ ∧
    summarize [true, false] = ⟨0, 1, 0⟩ ∧
    summarize [false, true, true, false] = ⟨1, 1, 1⟩ := by decide

end Capacity

end Counted

namespace Locks

/-- The resident resolver maps aliases to one lock identity. Independent
site facts record that identity, the lock kind and acquisition (true)
or release (false). Other instructions have no lock event. -/
abbrev Event := Nat × ResourceKind × Bool

def exclusive : ResourceKind → Bool
  | .spin | .spinIRQ | .mutex => true
  | _ => false

private def key (resolve : String → Option Nat) (r : Resource) : Option Nat :=
  if exclusive r.kind then resolve r.object else none

/-- Require a unique slot for each exclusive lock, even across kinds.
Reader and reference slots can repeat an object. -/
def checkKeys (p : Program) (resolve : String → Option Nat) : Bool :=
  p.resources.zipIdx.all fun (r, i) =>
    !exclusive r.kind || (resolve r.object).any fun k =>
      decide (p.resources.findIdx (fun s => key resolve s == some k) = i)

private def event (p : Program) (resolve : String → Option Nat) (token : Nat) (take : Bool) :
    Option Event := do
  let r ← p.resources[token]?
  let k ← key resolve r
  return (k, r.kind, take)

private def project (p : Program) (resolve : String → Option Nat) (n : Node) : Option Event :=
  match n.action with
  | .primitive (.acquire t) _ | .primitive (.getRef t _) _ => event p resolve t true
  | .primitive (.release t) _ => event p resolve t false
  | _ => none

/-- Compare the entire instruction list, including silent sites. This
also rejects missing or extra observations. Context typing separately
checks which operations are permitted for each resource kind. -/
def checkSites (p : Program) (resolve : String → Option Nat) (sites : List (Option Event)) : Bool :=
  checkKeys p resolve && decide (p.nodes.map (project p resolve) = sites)

def change (sites : List (Option Event)) (k pc : Nat) : Option Bool :=
  match sites[pc]?.getD none with
  | some (id, _, bit) => if id = k then some bit else none
  | none => none

variable {resolve : String → Option Nat} {sites : List (Option Event)}
  {object : String} {kind : ResourceKind} {token k : Nat}

private theorem canonical (checked : checkKeys p resolve = true)
    (resource : p.resources[token]? = some ⟨object, kind⟩) (lock : exclusive kind = true) :
    ∃ id, resolve object = some id ∧
      p.resources.findIdx (fun s => key resolve s == some id) = token := by
  have member : (⟨object, kind⟩, token) ∈ p.resources.zipIdx :=
    List.mem_zipIdx_iff_getElem?.mpr resource
  have ok := List.all_eq_true.mp checked _ member
  cases h : resolve object with
  | none => simp [lock, h] at ok
  | some id => exact ⟨id, rfl, by simpa [lock, h] using ok⟩

theorem unique (checked : checkKeys p resolve = true)
    (resource : p.resources[token]? = some ⟨object, kind⟩)
    (lock : exclusive kind = true) (bound : resolve object = some k)
    {other name mode} (second : p.resources[other]? = some ⟨name, mode⟩)
    (also : exclusive mode = true) (alias : resolve name = some k) : other = token := by
  obtain ⟨_, h, first⟩ := canonical checked resource lock
  obtain ⟨_, g, next⟩ := canonical checked second also
  rw [bound] at h
  rw [alias] at g
  cases h
  cases g
  exact next.symm.trans first

private theorem event_at (checked : checkKeys p resolve = true)
    (resource : p.resources[token]? = some ⟨object, kind⟩)
    (lock : exclusive kind = true) (bound : resolve object = some k)
    (i : Nat) (take : Bool) :
    (match event p resolve i take with
      | some (id, _, bit) => if id = k then some bit else none
      | none => none) = if i = token then some take else none := by
  by_cases eq : i = token
  · subst i
    simp [event, resource, key, lock, bound]
  cases found : p.resources[i]? with
  | none => simp [event, found, eq]
  | some r =>
    cases r with
    | mk name mode =>
      cases isLock : exclusive mode with
      | false => simp [event, found, key, isLock, eq]
      | true =>
        cases h : resolve name with
        | none => simp [event, found, key, isLock, h, eq]
        | some id =>
          have different : id ≠ k := by
            intro same
            subst id
            exact eq (unique checked resource lock bound found isLock h)
          simp [event, found, key, isLock, h, different, eq]

/-- Projecting the independently resolved events by lock identity gives
the same history as tracking the token, including repeated visits. -/
theorem change_eq (ok : checkSites p resolve sites = true)
    (resource : p.resources[token]? = some ⟨object, kind⟩)
    (lock : exclusive kind = true) (bound : resolve object = some k) :
    change sites k = tokenChange p token := by
  obtain ⟨checked, agree⟩ := Bool.and_eq_true_iff.mp ok
  rw [← of_decide_eq_true agree]
  funext pc
  cases found : p.nodes[pc]? with
  | none => simp [change, tokenChange, found]
  | some n =>
    cases act : n.action with
    | primitive op next =>
      cases op <;> simp [change, tokenChange, found, project, act] <;>
        exact event_at checked resource lock bound _ _
    | _ => simp [change, tokenChange, found, project, act]

private theorem event_key {i : Nat} {take bit : Bool}
    (hit : event p resolve i take = some (k, kind, bit)) :
    ∃ name, p.resources[i]? = some ⟨name, kind⟩ ∧ exclusive kind = true ∧
      resolve name = some k := by
  cases found : p.resources[i]? with
  | none => simp [event, found] at hit
  | some r =>
    obtain ⟨name, mode⟩ := r
    cases lock : exclusive mode with
    | false => simp [event, found, key, lock] at hit
    | true =>
      cases bound : resolve name with
      | none => simp [event, found, key, lock, bound] at hit
      | some id =>
        simp [event, found, key, lock, bound] at hit
        obtain ⟨rfl, rfl, _⟩ := hit
        exact ⟨name, rfl, lock, bound⟩

/-- Every reported operation has a token. The identity determines it
uniquely even if a different name or lock kind is proposed. -/
theorem site_binding (ok : checkSites p resolve sites = true)
    {pc : Nat} {take : Bool} (hit : sites[pc]? = some (some (k, kind, take))) :
    ∃ (token : Nat) (name : String), p.resources[token]? = some ⟨name, kind⟩ ∧ exclusive kind = true ∧
      resolve name = some k ∧ tokenChange p token pc = some take ∧
      ∀ j other mode, p.resources[j]? = some ⟨other, mode⟩ → exclusive mode = true →
        resolve other = some k → j = token := by
  have origin : ∃ (i : Nat) (name : String), p.resources[i]? = some ⟨name, kind⟩ ∧ exclusive kind = true ∧
      resolve name = some k := by
    rw [← of_decide_eq_true (Bool.and_eq_true_iff.mp ok).2, List.getElem?_map] at hit
    cases found : p.nodes[pc]? with
    | none => simp [found] at hit
    | some n =>
      have op : project p resolve n = some (k, kind, take) := by simpa [found] using hit
      cases act : n.action with
      | primitive prim next =>
        cases prim <;> simp only [project, act, reduceCtorEq] at op <;>
          exact ⟨_, event_key op⟩
      | _ => simp [project, act] at op
  obtain ⟨i, name, resource, lock, bound⟩ := origin
  refine ⟨i, name, resource, lock, bound, ?_, fun _ _ _ => ?_⟩
  · rw [← change_eq ok resource lock bound]
    simp [change, hit]
  · exact unique (Bool.and_eq_true_iff.mp ok).1 resource lock bound

private theorem ordinary (lock : exclusive kind = true) : kind ≠ .irqSave := by
  intro eq
  subst kind
  contradiction

/-- For every exclusive token the checked table supplies an identity.
Changes at all sites for that identity alternate, with exactly one
open acquisition at the end if the lock is still held. -/
theorem pairs (ok : checkSites p resolve sites = true)
    (checked : check p = true) (balance : balanced p = true)
    (effects : NativeSound native) (typed : Typed p m)
    (resource : p.resources[token]? = some ⟨object, kind⟩) (lock : exclusive kind = true)
    {pcs} (path : Follows (ContextTyping.Step p native) m pcs u) :
    ∃ id count, resolve object = some id ∧
      (if owns m.state token then [true] else []) ++ pcs.filterMap (change sites id) =
        (List.replicate count [true, false]).flatten ++
          (if owns u.state token then [true] else []) := by
  obtain ⟨id, bound, _⟩ := canonical (Bool.and_eq_true_iff.mp ok).1 resource lock
  obtain ⟨count, paired⟩ := token_pairs checked balance effects typed resource (ordinary lock) path
  exact ⟨id, count, bound, by rwa [change_eq ok resource lock bound]⟩

/-- No resolved acquisition or release through any alias of an
inherited lock occurs in a finite prefix, even across local calls. -/
theorem inherited (ok : checkSites p resolve sites = true)
    (checked : check p = true) (balance : balanced p = true)
    (safe : Admitted p b) (effects : NativeSound native)
    {id f entry} (fn : p.functions[id]? = some f) (found : p.nodes[f.entry]? = some entry)
    (owner : entry.owner = id) (body : f.external = false)
    (tier : b.member id = some .verified)
    (resource : p.resources[token]? = some ⟨object, kind⟩)
    (lock : exclusive kind = true) (held : owns f.before token = true)
    {pcs} (path : Follows (ContextTyping.Step p native) ⟨f.entry, f.before, []⟩ pcs u) :
    ∃ key, resolve object = some key ∧ pcs.filterMap (change sites key) = [] := by
  obtain ⟨key, bound, _⟩ := canonical (Bool.and_eq_true_iff.mp ok).1 resource lock
  refine ⟨key, bound, ?_⟩
  rw [change_eq ok resource lock bound]
  exact inherited_history checked balance safe effects fn found owner body tier resource
    (ordinary lock) held path

end Locks

/- Both paths hold exactly one mutex at the last unlock. Only the
identity of the unlock argument changes. -/
private def switchLock (last : Nat) : Program :=
  let start : ContextTyping.State := ⟨.task, true, false, [false, false], []⟩
  let first := ContextTyping.execute start (.acquire 0)
  let second := ContextTyping.execute start (.acquire 1)
  ⟨[⟨"a", .mutex⟩, ⟨"b", .mutex⟩], [⟨start, start, 0, false, true⟩],
    [⟨0, start, .primitive (.acquire 0) 1⟩, ⟨0, first, .primitive (.release 0) 2⟩,
     ⟨0, start, .primitive (.acquire 1) 3⟩, ⟨0, second, .primitive (.release last) 4⟩,
     ⟨0, start, .ret⟩]⟩

example : check (switchLock 1) = true ∧ check (switchLock 0) = false ∧
    lastChange (switchLock 1) 0 [0, 1, 2] = some (1, false) ∧
    lastChange (switchLock 1) 1 [0, 1, 2] = some (2, true) := by decide

private def refStart : ContextTyping.State := ⟨.task, true, false, [true, false, false], []⟩

-- The first root makes a nested call that retains one reference.
-- The other root enters with all three held. At a pause in the callee
-- the saved return still matters even though the call site is past.
private def separateRoots : Program :=
  let one := refStart
  let two := ContextTyping.execute one (.getRef 1 0)
  let three := ContextTyping.execute two (.getRef 2 0)
  ⟨List.replicate 3 ⟨"file", .reference⟩,
   [⟨one, one, 0, false, false⟩, ⟨one, one, 2, false, false⟩, ⟨three, three, 5, false, false⟩],
   [⟨0, one, .call 1 1⟩, ⟨0, one, .ret⟩, ⟨1, one, .primitive (.getRef 1 0) 3⟩,
    ⟨1, two, .primitive (.release 1) 4⟩, ⟨1, one, .ret⟩, ⟨2, three, .ret⟩]⟩

example :
    let p := separateRoots
    let ids := Counted.slots p (fun _ => 0) 0 .reference
    let root : Machine := ⟨0, refStart, []⟩
    let pause : Machine := ⟨3, ContextTyping.execute refStart (.getRef 1 0), [⟨1, 1⟩]⟩
    check p = true ∧ balanced p = true ∧
    Counted.checkLimit p ids 2 = false ∧
    Counted.checkRegion p root [0, 1, 2, 3, 4] ids 2 = true ∧
    Counted.checkRegion p root [0, 1, 2, 3, 4] ids 1 = false ∧
    Counted.checkRegion p root [0, 1] ids 2 = false ∧
    Counted.checkRegion p pause [3, 4] ids 2 = false ∧
    Counted.checkRegion p pause [1, 3, 4] ids 2 = true := by decide

/- Two retains of the same object. After either first release the depth
is two, but the remaining local reference comes from a different PC. -/
private def aliases (first second : Nat) : Program :=
  let rs : List Resource := List.replicate 3 ⟨"file", .reference⟩
  let start := refStart
  let one := ContextTyping.execute start (.getRef 1 0)
  let both := ContextTyping.execute one (.getRef 2 0)
  let remaining := ContextTyping.execute both (.release first)
  ⟨rs, [⟨start, start, 0, false, false⟩],
    [⟨0, start, .primitive (.getRef 1 0) 1⟩, ⟨0, one, .primitive (.getRef 2 0) 2⟩,
     ⟨0, both, .primitive (.release first) 3⟩, ⟨0, remaining, .primitive (.release second) 4⟩,
     ⟨0, start, .ret⟩]⟩

example : check (aliases 1 2) = true ∧ check (aliases 2 1) = true ∧
    check (aliases 1 1) = false ∧ check (aliases 2 2) = false ∧
    lastChange (aliases 1 2) 2 [0, 1, 2] = some (1, true) ∧
    lastChange (aliases 2 1) 1 [0, 1, 2] = some (0, true) := by decide

-- The last two drops restore the initial count. A limit of two
-- still fails at the second retain, even if the trace ends there.
example :
    let p := aliases 1 2
    let ids := Counted.slots p (fun _ => 7) 7 .reference
    let events := [0, 1, 2, 3].filterMap (Counted.change p ids)
    Counted.checkLimit p ids 2 = false ∧ Counted.checkLimit p ids 3 = true ∧
    Counted.replay 2 1 (events.take 2) = none ∧ Counted.replay 2 1 events = none ∧
    Counted.replay 3 1 events = some 1 := by decide

-- The token check accepts both mutex slots. The resident mapping
-- can still reveal that the two names identify the same lock.
private def mutexSites : List (Option Locks.Event) :=
  [some (7, .mutex, true), some (7, .mutex, false),
   some (8, .mutex, true), some (8, .mutex, false), none]

example :
    let resolve := fun name => some (if name = "a" then 7 else 8)
    Locks.checkSites (switchLock 1) resolve mutexSites = true ∧
    Locks.checkSites (switchLock 1) resolve
      (mutexSites.set 3 (some (7, .mutex, false))) = false ∧
    Locks.checkKeys (switchLock 1) (fun _ => some 7) = false ∧
    Locks.checkKeys {switchLock 1 with resources := [⟨"a", .spin⟩, ⟨"b", .spinIRQ⟩]}
      (fun _ => some 7) = false ∧
    Locks.checkSites (aliases 1 2) (fun _ => none) (List.replicate 5 none) = true := by decide

/- Reusing the first slot makes the second retain its only live origin. -/
private def reused : Program :=
  let p := aliases 1 2
  let start := refStart
  let one := ContextTyping.execute start (.getRef 1 0)
  {p with nodes := [⟨0, start, .primitive (.getRef 1 0) 1⟩,
    ⟨0, one, .primitive (.release 1) 2⟩, ⟨0, start, .primitive (.getRef 1 0) 3⟩,
    ⟨0, one, .primitive (.release 1) 4⟩, ⟨0, start, .ret⟩]}

example : check reused = true ∧ lastChange reused 1 [0, 1, 2] = some (2, true) := by decide

/- Two RCU tokens, two references to the same object, and a spin lock.
The second frame can acquire and release its own tokens while borrowing
the first reader and the original reference. -/
private def resources : List Resource :=
  [⟨"rcu", .rcu⟩, ⟨"rcu", .rcu⟩, ⟨"file", .reference⟩,
   ⟨"file", .reference⟩, ⟨"guard", .spin⟩]

private def held (a b c d e : Bool) : ContextTyping.State :=
  ⟨.task, true, false, [a, b, c, d, e], []⟩

private def base := held true false true false false
private def nested := held true true true false false
private def refs := held true true true true false
private def locked := held true true true true true

private def paired : Program :=
  ⟨resources, [⟨base, base, 0, false, false⟩, ⟨base, base, 2, false, false⟩],
    [⟨0, base, .call 1 1⟩, ⟨0, base, .ret⟩,
     ⟨1, base, .primitive (.acquire 1) 3⟩, ⟨1, nested, .primitive (.getRef 3 2) 4⟩,
     ⟨1, refs, .primitive (.acquire 4) 5⟩, ⟨1, locked, .primitive (.release 4) 6⟩,
     ⟨1, refs, .primitive (.release 3) 7⟩, ⟨1, nested, .primitive (.release 1) 8⟩,
     ⟨1, base, .ret⟩]⟩

example : check paired = true ∧ balanced paired = true ∧
    depth paired locked .rcu = 2 ∧ depth paired locked .reference = 2 := by decide

-- An inherited reader and reference are still held after the nested
-- call. The local operations balance separately, even for the same key.
example :
    let pcs := [0, 2, 3, 4, 5, 6, 7, 8]
    let readers := Counted.slots paired (fun _ => 7) 7 .rcu
    let refs := Counted.slots paired (fun _ => 7) 7 .reference
    Counted.heldCount base readers = 1 ∧ Counted.heldCount locked readers = 2 ∧
    (pcs.take 3).filterMap (Counted.change paired refs) = [true] ∧
    pcs.filterMap (Counted.change paired refs) = [true, false] ∧
    pcs.filterMap (Counted.change paired readers) = [true, false] := by decide

/- The call graph and entry/exit depths still match if the destination
slot is assigned to a different object. The retain must then fail. -/
example : check {paired with resources := resources.set 3 ⟨"other", .reference⟩} = false ∧
    balanced {paired with resources := resources.set 3 ⟨"other", .reference⟩} = true := by decide

/- The whole program returns balanced. Only the callee leaks a local
obligation, which its caller then discharges. -/
private def transfer (op : Primitive) (token : Nat) : Program :=
  let final := ContextTyping.execute base op
  ⟨resources, [⟨base, base, 0, false, false⟩, ⟨base, final, 3, false, false⟩],
    [⟨0, base, .call 1 1⟩, ⟨0, final, .primitive (.release token) 2⟩, ⟨0, base, .ret⟩,
     ⟨1, base, .primitive op 4⟩, ⟨1, final, .ret⟩]⟩

example : check (transfer (.getRef 3 2) 3) = true ∧
    balanced (transfer (.getRef 3 2) 3) = false := by decide
example : check (transfer (.acquire 4) 4) = true ∧
    balanced (transfer (.acquire 4) 4) = false := by decide
example : check (transfer (.acquire 1) 1) = true ∧
    balanced (transfer (.acquire 1) 1) = false := by decide

/- Returning a different reader fools a depth-only check. Reacquiring
the same token instead violates continuity at the intermediate node. -/
private def dropped := ContextTyping.execute base (.release 0)
private def replaced (token : Nat) := ContextTyping.execute dropped (.acquire token)

private def replaceReader (token : Nat) : Program :=
  let final := replaced token
  ⟨resources, [⟨base, final, 0, false, false⟩],
    [⟨0, base, .primitive (.release 0) 1⟩,
     ⟨0, dropped, .primitive (.acquire token) 2⟩, ⟨0, final, .ret⟩]⟩

example : check (replaceReader 1) = true ∧ balanced (replaceReader 1) = false ∧
    depth (replaceReader 1) base .rcu = depth (replaceReader 1) (replaced 1) .rcu := by decide
example : balanced (replaceReader 0) = true ∧ check (replaceReader 0) = false := by decide

end Replacement.EBPFOS.SafeCalls.B2
