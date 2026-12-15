import Core.Composition
import Core.ContextTyping
import Core.RootDiscovery

/-! Call targets at load time for one component and one fixed kernel.
The context machine represents each resolved target by a separate call.
Completeness of this resolution, including callbacks, is a premise. -/
namespace Replacement.EBPFOS.SafeCalls

open ContextTyping

/-- Facts from the resident kernel for this program, independent of the
submitted function declaration. A registered target cannot fall back to
a primitive name when its program permission is missing. -/
structure Contract where
  registered : Bool
  permitted : Bool
  nativeABI : Bool
  primitive : Bool
  blocking : Bool
  deriving DecidableEq

def Contract.allowed (c : Contract) (indirect : Bool) : Bool :=
  if c.registered then c.permitted && (!indirect || c.nativeABI) else c.primitive

/-- Both maps use resolved function indices. The call form is indexed by
the calling instruction. Only base-kernel contracts populate `resident`. -/
structure Boundary where
  member : Nat → Option TrustTier
  resident : Nat → Option Contract
  indirect : Nat → Bool

/-- A local call must enter the exact verified member. An external call
must resolve to a kernel contract and preserve its blocking classification. -/
def Target (p : Program) (b : Boundary) (pc target : Nat) (f : ContextTyping.Function) : Prop :=
  if f.external then
    b.member target = none ∧ ∃ c, b.resident target = some c ∧
      c.allowed (b.indirect pc) = true ∧ (c.blocking = true → f.maySleep = true)
  else
    b.member target = some .verified ∧
      ∃ entry, p.nodes[f.entry]? = some entry ∧ entry.owner = target

def Admitted (p : Program) (b : Boundary) : Prop :=
  ∀ {pc n target resume f}, p.nodes[pc]? = some n → b.member n.owner = some .verified →
    n.action = .call target resume → p.functions[target]? = some f → Target p b pc target f

def VerifiedAt (p : Program) (b : Boundary) (pc : Nat) : Prop :=
  ∀ n, p.nodes[pc]? = some n → b.member n.owner = some .verified

/-- Return continuations are part of the scope, even while a nested body runs. -/
def InScope (p : Program) (b : Boundary) (m : Machine) : Prop :=
  VerifiedAt p b m.pc ∧ ∀ frame ∈ m.stack, VerifiedAt p b frame.resume

private theorem continuation {p : Program} {b : Boundary} {owner pc s}
    (verified : b.member owner = some .verified) (next : continues p owner pc s = true) :
    VerifiedAt p b pc := by
  intro n lookup
  have same : n.owner = owner ∧ n.before = s := by simpa [continues, lookup] using next
  rwa [same.1]

variable {p : Program} {b : Boundary} {m u : Machine}
  {native : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop}

/-- The tier invariant is independent of the effects of native calls.
They resume at the original caller's continuation. -/
theorem step_in_scope (checked : check p = true) (safe : Admitted p b)
    (scope : InScope p b m) (step : ContextTyping.Step p native m u) :
    InScope p b u := by
  obtain ⟨current, stack⟩ := scope
  cases step with
  | primitive found action =>
    obtain ⟨_, _, ok⟩ := node_action (checked_node checked found)
    exact ⟨continuation (current _ found)
      (Bool.and_eq_true_iff.mp (by simpa only [action] using ok)).2, stack⟩
  | branch found action member =>
    obtain ⟨_, _, ok⟩ := node_action (checked_node checked found)
    have all := (Bool.and_eq_true_iff.mp (by simpa only [action] using ok)).2
    exact ⟨continuation (current _ found) (List.all_eq_true.mp all _ member), stack⟩
  | call found action callee localCall =>
    have verified := current _ found
    have target := safe found verified action callee
    simp only [Target, localCall, Bool.false_eq_true, ↓reduceIte] at target
    obtain ⟨tier, entry, lookup, owner⟩ := target
    refine ⟨?_, ?_⟩
    · intro n atEntry
      have same := Option.some.inj (atEntry.symm.trans lookup)
      simpa [same, owner] using tier
    · intro frame member
      rcases List.mem_cons.mp member with rfl | old
      · exact continuation verified (call_facts (checked_node checked found) action callee).2
      · exact stack frame old
  | nativeCall found action callee _ _ =>
    exact ⟨continuation (current _ found) (call_facts (checked_node checked found) action callee).2,
      stack⟩
  | ret _ _ _ =>
    exact ⟨stack _ (by simp), fun frame member => stack frame (List.mem_cons_of_mem _ member)⟩

theorem execution_in_scope (checked : check p = true) (safe : Admitted p b)
    (scope : InScope p b m)
    (run : ContextTyping.Execution (ContextTyping.Step p native) m u) : InScope p b u := by
  induction run with
  | nil => exact scope
  | cons step _ ih => exact ih (step_in_scope checked safe scope step)

private theorem Target.not_trusted {pc target f} (ok : Target p b pc target f) :
    b.member target ≠ some .trusted := by
  unfold Target at ok
  split at ok <;> simp [ok.1]

/-- Excluding trusted targets does not depend on native effect summaries. -/
theorem no_trusted_target (checked : check p = true) (safe : Admitted p b)
    (scope : InScope p b m) (run : ContextTyping.Execution (ContextTyping.Step p native) m u)
    {n : Node} {target resume : Nat} {f : ContextTyping.Function}
    (lookup : p.nodes[u.pc]? = some n) (action : n.action = .call target resume)
    (callee : p.functions[target]? = some f) :
    b.member target ≠ some .trusted := by
  exact (safe lookup ((execution_in_scope checked safe scope run).1 n lookup) action callee).not_trusted

/-- Each suspended caller has a verified continuation. Its owner must
match the next saved callee, all the way to the bottom of the stack. -/
def Matched (p : Program) (b : Boundary) : Nat → List Frame → Prop
  | _, [] => True
  | owner, frame :: tail => owner = frame.callee ∧
      ∃ n, p.nodes[frame.resume]? = some n ∧ b.member n.owner = some .verified ∧
        Matched p b n.owner tail

/-- The PC names a verified node and the saved frames match its owner. -/
def Located (p : Program) (b : Boundary) (pc : Nat) (stack : List Frame) : Prop :=
  ∃ n, p.nodes[pc]? = some n ∧ b.member n.owner = some .verified ∧ Matched p b n.owner stack

private theorem Located.at_node {pc stack n}
    (here : Located p b pc stack) (found : p.nodes[pc]? = some n) :
    b.member n.owner = some .verified ∧ Matched p b n.owner stack := by
  obtain ⟨node, lookup, facts⟩ := here
  exact Option.some.inj (lookup.symm.trans found) ▸ facts

private theorem resume_at {owner pc s stack}
    (member : b.member owner = some .verified) (chain : Matched p b owner stack)
    (valid : continues p owner pc s = true) : Located p b pc stack := by
  obtain ⟨n, found, _⟩ := continues_sound valid
  have eq : n.owner = owner ∧ n.before = s := by simpa [continues, found] using valid
  exact ⟨n, found, eq.1.symm ▸ member, eq.1.symm ▸ chain⟩

/-- Native steps can change state, but resume at the checked continuation. -/
theorem step_located (checked : check p = true) (safe : Admitted p b)
    (here : Located p b m.pc m.stack) (step : ContextTyping.Step p native m u) :
    Located p b u.pc u.stack := by
  cases step with
  | primitive found action =>
    obtain ⟨member, chain⟩ := here.at_node found
    obtain ⟨_, _, ok⟩ := node_action (checked_node checked found)
    exact resume_at member chain (Bool.and_eq_true_iff.mp (by simpa only [action] using ok)).2
  | branch found action edge =>
    obtain ⟨member, chain⟩ := here.at_node found
    obtain ⟨_, _, ok⟩ := node_action (checked_node checked found)
    have all := (Bool.and_eq_true_iff.mp (by simpa only [action] using ok)).2
    exact resume_at member chain (List.all_eq_true.mp all _ edge)
  | call found action callee localCall =>
    obtain ⟨member, chain⟩ := here.at_node found
    have ok := safe found member action callee
    simp only [Target, localCall, Bool.false_eq_true, ↓reduceIte] at ok
    obtain ⟨tier, entry, present, correct⟩ := ok
    have saved := resume_at member chain (call_facts (checked_node checked found) action callee).2
    refine ⟨entry, present, ?_, ?_⟩
    · rwa [correct]
    · exact ⟨correct, saved⟩
  | nativeCall found action callee _ _ =>
    obtain ⟨member, chain⟩ := here.at_node found
    exact resume_at member chain (call_facts (checked_node checked found) action callee).2
  | ret found _ _ => exact (here.at_node found).2.2

theorem execution_located (checked : check p = true) (safe : Admitted p b)
    (here : Located p b m.pc m.stack) (run : ContextTyping.Execution (ContextTyping.Step p native) m u) :
    Located p b u.pc u.stack := by
  induction run with
  | nil => exact here
  | cons step _ ih => exact ih (step_located checked safe here step)

/-- A verified entry with an empty stack establishes the invariant. -/
theorem from_entry {entry : Node} {pc st}
    (checked : check p = true) (safe : Admitted p b)
    (found : p.nodes[pc]? = some entry) (tier : b.member entry.owner = some .verified)
    (run : ContextTyping.Execution (ContextTyping.Step p native) ⟨pc, st, []⟩ u) :
    Located p b u.pc u.stack :=
  execution_located (m := ⟨pc, st, []⟩) checked safe ⟨entry, found, tier, trivial⟩ run

/-- The function table lookup is a conclusion, even for external calls. -/
theorem calls_resolve (checked : check p = true) (safe : Admitted p b)
    (here : Located p b m.pc m.stack) (run : ContextTyping.Execution (ContextTyping.Step p native) m u)
    {n : Node} {target resume : Nat} (atPC : p.nodes[u.pc]? = some n)
    (call : n.action = .call target resume) :
    ∃ f, p.functions[target]? = some f ∧ Target p b u.pc target f ∧
      b.member target ≠ some .trusted := by
  have member := ((execution_located checked safe here run).at_node atPC).1
  cases h : p.functions[target]? with
  | none =>
    obtain ⟨_, _, ok⟩ := node_action (checked_node checked atPC)
    simp [call, h] at ok
  | some f =>
    have ok := safe atPC member call h
    exact ⟨f, rfl, ok, ok.not_trusted⟩

/-- A nonempty return can take the matching step and restore the caller. -/
theorem returns_match (checked : check p = true) (safe : Admitted p b)
    (here : Located p b m.pc m.stack) {pc state frame rest}
    (run : ContextTyping.Execution (ContextTyping.Step p native) m ⟨pc, state, frame :: rest⟩)
    {n : Node} (found : p.nodes[pc]? = some n) (ret : n.action = .ret) :
    ContextTyping.Step p native ⟨pc, state, frame :: rest⟩ ⟨frame.resume, state, rest⟩ ∧
    Located p b frame.resume rest := by
  have chain := ((execution_located checked safe here run).at_node found).2
  exact ⟨.ret found ret chain.1, chain.2⟩

/-- At any depth, call permission and caller obligations hold together.
The native effect premise concerns the callee's postcondition only. -/
theorem reached_call (checked : check p = true) (safe : Admitted p b)
    (effects : NativeSound native) (scope : InScope p b m) (typed : Typed p m)
    (run : ContextTyping.Execution (ContextTyping.Step p native) m u)
    {n : Node} {target resume : Nat} {f : ContextTyping.Function}
    (lookup : p.nodes[u.pc]? = some n) (action : n.action = .call target resume)
    (callee : p.functions[target]? = some f) :
    u.state = f.before ∧
    (if f.external then
      b.member target = none ∧ ∃ c, b.resident target = some c ∧
        c.allowed (b.indirect u.pc) = true ∧
        (c.blocking = true → sleepAllowed p.resources u.state = true)
     else b.member target = some .verified) := by
  have caller := (execution_in_scope checked safe scope run).1 n lookup
  have targetOK := safe lookup caller action callee
  refine ⟨checked_calls_respect_context checked effects typed run lookup action callee, ?_⟩
  unfold Target at targetOK
  split at targetOK
  · rename_i external
    obtain ⟨outside, c, resident, allowed, blocking⟩ := targetOK
    rw [if_pos external]
    exact ⟨outside, c, resident, allowed, fun h =>
      checked_native_sleep_entry checked effects typed run lookup action callee external (blocking h)⟩
  · rename_i localCall
    rw [if_neg localCall]
    exact targetOK.1

namespace Publication

/-- Decision inputs include the resident row only for external calls.
Only a verified call needs a decision. A missing function fails closed. -/
private inductive Request where
  | skip
  | missing
  | component (target : Nat) (tier : Option TrustTier) (entryOwner : Option Nat)
  | kernel (target : Nat) (tier : Option TrustTier) (indirect maySleep : Bool)
      (contract : Option Contract)
  deriving DecidableEq

private def requestFor (p : Program) (b : Boundary) (pc target : Nat)
    (f : ContextTyping.Function) : Request :=
  if f.external then .kernel target (b.member target) (b.indirect pc) f.maySleep (b.resident target)
  else .component target (b.member target) ((p.nodes[f.entry]?).map Node.owner)

private def Request.allowed : Request → Bool
  | .skip => true
  | .missing => false
  | .component target tier owner =>
    decide (tier = some .verified) && decide (owner = some target)
  | .kernel _ tier indirect maySleep contract =>
    tier.isNone && contract.any fun c =>
      c.allowed indirect && (!c.blocking || maySleep)

private theorem permits_iff (p : Program) (b : Boundary) (pc target : Nat)
    (f : ContextTyping.Function) :
    (requestFor p b pc target f).allowed = true ↔ Target p b pc target f := by
  cases ext : f.external with
  | false =>
    cases h : p.nodes[f.entry]? <;> simp [requestFor, Request.allowed, Target, ext, h]
  | true =>
    cases row : b.resident target with
    | none => simp [requestFor, Request.allowed, Target, ext, row]
    | some c =>
      cases blocking : c.blocking <;> simp [requestFor, Request.allowed, Target, ext, row, blocking]

private def request (p : Program) (b : Boundary) (n : Node) (pc : Nat) : Request :=
  match n.action with
  | .call target _ =>
    if b.member n.owner = some .verified then
      match p.functions[target]? with
      | some f => requestFor p b pc target f
      | none => .missing
    else .skip
  | _ => .skip

private def siteOK (p : Program) (b : Boundary) (n : Node) (pc : Nat) : Bool :=
  (request p b n pc).allowed

/-- Report every failing resolved call index, including a verified
call whose target is absent from the function table. -/
def violations (p : Program) (b : Boundary) : List Nat :=
  (p.nodes.zipIdx.filter fun pair => !siteOK p b pair.1 pair.2).map Prod.snd

theorem violation_iff {pc : Nat} :
    pc ∈ violations p b ↔
      ∃ n target resume, p.nodes[pc]? = some n ∧ b.member n.owner = some .verified ∧
        n.action = .call target resume ∧
        ¬ ∃ f, p.functions[target]? = some f ∧ Target p b pc target f := by
  constructor
  · intro hit
    obtain ⟨⟨n, i⟩, member, rfl⟩ := List.mem_map.mp hit
    obtain ⟨node, bad⟩ := List.mem_filter.mp member
    have found := List.mem_zipIdx_iff_getElem?.mp node
    cases act : n.action with
    | call target resume =>
      by_cases verified : b.member n.owner = some .verified
      · refine ⟨n, target, resume, found, verified, act, ?_⟩
        rintro ⟨f, fn, allowed⟩
        simp [siteOK, request, act, verified, fn, (permits_iff _ _ _ _ _).mpr allowed] at bad
      · simp [siteOK, request, Request.allowed, act, verified] at bad
    | _ => simp [siteOK, request, Request.allowed, act] at bad
  · rintro ⟨n, target, resume, found, verified, act, missing⟩
    refine List.mem_map.mpr ⟨(n, pc), List.mem_filter.mpr
      ⟨List.mem_zipIdx_iff_getElem?.mpr found, ?_⟩, rfl⟩
    cases fn : p.functions[target]? with
    | none => simp [siteOK, request, Request.allowed, act, verified, fn]
    | some f =>
      have denied : (requestFor p b pc target f).allowed ≠ true :=
        fun h => missing ⟨f, fn, (permits_iff _ _ _ _ _).mp h⟩
      simp [siteOK, request, act, verified, fn, denied]

private theorem all_sites :
    violations p b = [] ↔
      ∀ {pc n}, p.nodes[pc]? = some n → siteOK p b n pc = true := by
  simp only [violations, List.map_eq_nil_iff, List.filter_eq_nil_iff]
  constructor
  · intro ok pc n found
    have h := ok (n, pc) (List.mem_zipIdx_iff_getElem?.mpr found)
    simpa using h
  · rintro ok ⟨n, pc⟩ node
    simp [ok (List.mem_zipIdx_iff_getElem?.mp node)]

/-- The context check already rules out missing function indices. On
that domain the executable test is equivalent to call admission. -/
theorem clean_iff (checked : check p = true) :
    violations p b = [] ↔ Admitted p b := by
  rw [List.eq_nil_iff_forall_not_mem]
  constructor
  · intro clean pc n target resume f found verified act fn
    exact Classical.byContradiction fun denied =>
      clean pc (violation_iff.mpr ⟨n, target, resume, found, verified, act, by
        simpa [fn] using denied⟩)
  · intro safe pc hit
    obtain ⟨n, target, resume, found, verified, act, missing⟩ := violation_iff.mp hit
    cases fn : p.functions[target]? with
    | none =>
      obtain ⟨_, _, ok⟩ := node_action (checked_node checked found)
      simp [act, fn] at ok
    | some f => exact missing ⟨f, fn, safe found verified act fn⟩

/-- Only reuse a decision at the same index with identical inputs.
External calls depend on the resolved target's policy row in each
snapshot. Missing rows and missing prior indices cannot supply grants. -/
def recheck (p : Program) (b : Boundary) (q : Program) (next : Boundary) : List Nat :=
  (q.nodes.zipIdx.filter fun (n, pc) =>
    let now := request q next n pc
    match p.nodes[pc]? with
    | none => !now.allowed
    | some old =>
      if request p b old pc = now then false else !now.allowed).map Prod.snd

/-- The complete ordered result agrees with a fresh check, including
when resident permissions and the replacement program change together. -/
theorem recheck_eq (clean : violations p b = []) (q : Program) (next : Boundary) :
    recheck p b q next = violations q next := by
  unfold recheck violations
  apply congrArg (List.map Prod.snd)
  apply List.filter_congr
  rintro ⟨n, pc⟩ _
  cases found : p.nodes[pc]? with
  | none => simp [found, siteOK]
  | some old =>
    have prior := all_sites.mp clean found
    unfold siteOK at prior
    by_cases same : request p b old pc = request q next n pc
    · rw [same] at prior
      simp [found, siteOK, same, prior]
    · simp [found, siteOK, same]

/-- With only resident policy changing, exactly the external calls
that lose authorization are reported. Neither a local edge nor an
unrelated resident row can produce a new failure. -/
theorem policy_violation_iff (clean : violations p b = [])
    (resident : Nat → Option Contract) {pc : Nat} :
    pc ∈ recheck p b p {b with resident := resident} ↔
      ∃ n target resume f, p.nodes[pc]? = some n ∧ b.member n.owner = some .verified ∧
        n.action = .call target resume ∧ p.functions[target]? = some f ∧
        f.external = true ∧ Target p b pc target f ∧ b.resident target ≠ resident target ∧
        ¬ Target p {b with resident := resident} pc target f := by
  rw [recheck_eq clean, violation_iff]
  constructor
  · rintro ⟨n, target, resume, found, verified, act, missing⟩
    have prior : ∃ f, p.functions[target]? = some f ∧ Target p b pc target f := by
      apply Classical.byContradiction
      intro denied
      have hit : pc ∈ violations p b :=
        violation_iff.mpr ⟨n, target, resume, found, verified, act, denied⟩
      simp [clean] at hit
    obtain ⟨f, fn, allowed⟩ := prior
    have denied : ¬ Target p {b with resident := resident} pc target f :=
      fun ok => missing ⟨f, fn, ok⟩
    refine ⟨n, target, resume, f, found, verified, act, fn, ?_, allowed, ?_, denied⟩
    · cases ext : f.external with
      | true => rfl
      | false => exact False.elim (denied (by simpa [Target, ext] using allowed))
    · intro same
      exact denied (by simpa [Target, same] using allowed)
  · rintro ⟨n, target, resume, f, found, verified, act, fn, _, _, _, denied⟩
    exact ⟨n, target, resume, found, verified, act, by simpa [fn] using denied⟩

theorem recheck_admits {q : Program} {next : Boundary}
    (checked : check q = true) (clean : violations p b = [])
    (updated : recheck p b q next = []) :
    Admitted q next := by
  rw [← clean_iff checked, ← recheck_eq clean]
  exact updated

/-- A new execution starts in the replacement program. Its own context
check is required even if every call decision could be reused. -/
theorem published_call {q : Program} {next : Boundary} {entry : Node} {pc st}
    (checked : check q = true) (clean : violations p b = [])
    (updated : recheck p b q next = [])
    (start : q.nodes[pc]? = some entry) (verified : next.member entry.owner = some .verified)
    (run : ContextTyping.Execution (ContextTyping.Step q native) ⟨pc, st, []⟩ u)
    {n : Node} {target resume : Nat} (found : q.nodes[u.pc]? = some n)
    (call : n.action = .call target resume) :
    ∃ f, q.functions[target]? = some f ∧
      Target q next u.pc target f ∧
      next.member target ≠ some .trusted := by
  exact calls_resolve (m := ⟨pc, st, []⟩) checked (recheck_admits checked clean updated)
    ⟨entry, start, verified, trivial⟩ run found call

/-- Required entry slots and their contexts come from resident policy.
The resolved function index for a slot may change on publication. -/
structure Root where
  slot : Nat
  before : ContextTyping.State
  after : ContextTyping.State

/-- Check the full required list even if no verified call changed.
A required entry must have a local body owned by the resolved member. -/
def checkRoots (q : Program) (tiers : Nat → Option TrustTier)
    (resolve : Nat → Option Nat) (resources : List Resource) (required : List Root) : Bool :=
  decide (q.resources = resources) && required.all fun r => (resolve r.slot).any fun id =>
    decide (tiers id = some .verified) &&
    (q.functions[id]?).any fun f =>
      !f.external && decide (f.before = r.before) && decide (f.after = r.after) &&
        (q.nodes[f.entry]?).any fun n => n.owner == id

/-- While the initial call is suspended, its continuation is in
the oldest frame. A return exposes the very same instruction. -/
private def bottom (pc : Nat) : List Frame → Nat
  | [] => pc
  | frame :: rest => bottom frame.resume rest

private def Rooted (q : Program) (id pc : Nat) (stack : List Frame) : Prop :=
  ∀ n, q.nodes[bottom pc stack]? = some n → n.owner = id

private theorem advance_root {id pc next : Nat} {stack : List Frame} {n : Node} {s}
    (root : Rooted p id pc stack) (found : p.nodes[pc]? = some n)
    (cont : continues p n.owner next s = true) : Rooted p id next stack := by
  cases stack with
  | cons => exact root
  | nil =>
    intro node lookup
    change p.nodes[next]? = some node at lookup
    have eq : node.owner = n.owner ∧ node.before = s := by simpa [continues, lookup] using cont
    exact eq.1.trans (root n found)

private theorem execution_rooted {id : Nat} (checked : check p = true)
    (root : Rooted p id m.pc m.stack)
    (run : ContextTyping.Execution (ContextTyping.Step p native) m u) :
    Rooted p id u.pc u.stack := by
  induction run with
  | nil => exact root
  | cons step _ ih =>
    apply ih
    cases step with
    | primitive found action =>
      obtain ⟨_, _, ok⟩ := node_action (checked_node checked found)
      exact advance_root root found (Bool.and_eq_true_iff.mp (by simpa only [action] using ok)).2
    | branch found action member =>
      obtain ⟨_, _, ok⟩ := node_action (checked_node checked found)
      have all := (Bool.and_eq_true_iff.mp (by simpa only [action] using ok)).2
      exact advance_root root found (List.all_eq_true.mp all _ member)
    | call found action callee _ =>
      have saved := advance_root root found (call_facts (checked_node checked found) action callee).2
      exact saved
    | nativeCall found action callee _ _ =>
      exact advance_root root found (call_facts (checked_node checked found) action callee).2
    | ret => exact root

private theorem witness {α : Type} {item : Option α} {test : α → Bool}
    (hit : item.any test = true) : ∃ x, item = some x ∧ test x = true := by
  cases item <;> simp_all

/-- A suspended local call must still exist with this callee and
continuation. Native calls never push frames in the context machine. -/
private def Saved (q : Program) (frame : Frame) : Prop :=
  ∃ (pc : Nat) (n : Node) (f : ContextTyping.Function),
    q.nodes[pc]? = some n ∧ n.action = .call frame.callee frame.resume ∧
    q.functions[frame.callee]? = some f ∧ f.external = false

private def checkSaved (q : Program) (frame : Frame) : Bool :=
  (q.functions[frame.callee]?).any (fun f => !f.external) &&
  q.nodes.any fun n => match n.action with
    | .call id pc => id == frame.callee && pc == frame.resume
    | _ => false

private theorem saved_iff {frame : Frame} :
    checkSaved p frame = true ↔ Saved p frame := by
  have action (n : Node) :
      (match n.action with
       | .call id pc => id == frame.callee && pc == frame.resume
       | _ => false) = true ↔ n.action = .call frame.callee frame.resume := by
    cases n.action <;> simp
  rw [checkSaved, Bool.and_eq_true, List.any_eq_true]
  constructor
  · rintro ⟨fn, n, member, hit⟩
    obtain ⟨f, lookup, localFn⟩ := witness fn
    obtain ⟨pc, found⟩ := List.mem_iff_getElem?.mp member
    exact ⟨pc, n, f, found, (action n).mp hit, lookup, by simpa using localFn⟩
  · rintro ⟨pc, n, f, found, call, lookup, localFn⟩
    exact ⟨by simp [lookup, localFn], n, lookup_member found, (action n).mpr call⟩

private theorem Saved.typed {frame : Frame} (saved : Saved p frame) (checked : check p = true) :
    FrameTyped p frame := by
  obtain ⟨pc, n, f, found, call, lookup, _⟩ := saved
  obtain ⟨node, atPC, state⟩ :=
    continues_sound (call_facts (checked_node checked found) call lookup).2
  exact ⟨f, node, lookup, atPC, state⟩

private def checkChain (q : Program) (next : Boundary) (root : Nat) :
    Nat → List Frame → Bool
  | pc, stack => (q.nodes[pc]?).any fun n =>
    decide (next.member n.owner = some .verified) &&
    match stack with
    | [] => n.owner == root
    | frame :: tail => n.owner == frame.callee && checkSaved q frame &&
        checkChain q next root frame.resume tail

private theorem chain_iff (id pc : Nat) (stack : List Frame) :
    checkChain p b id pc stack = true ↔ Located p b pc stack ∧
      Rooted p id pc stack ∧ ∀ frame ∈ stack, Saved p frame := by
  induction stack generalizing pc with
  | nil =>
    cases h : p.nodes[pc]? <;> simp [checkChain, Located, Matched, Rooted, bottom, h]
  | cons frame tail ih =>
    rw [checkChain]
    cases atPC : p.nodes[pc]? with
    | none => simp [Located, atPC]
    | some n =>
      simp only [Option.any_some, Bool.and_eq_true, decide_eq_true_eq,
        beq_iff_eq, saved_iff, ih, List.forall_mem_cons]
      constructor
      · rintro ⟨verified, ⟨same, saved⟩, here, root, rest⟩
        exact ⟨⟨n, atPC, verified, same, here⟩, root, saved, rest⟩
      · rintro ⟨here, root, saved, rest⟩
        obtain ⟨verified, same, next⟩ := here.at_node atPC
        exact ⟨verified, ⟨same, saved⟩, next, root, rest⟩

/-- Check a proposed machine state against one resolved replacement
root. Continuation contexts follow from the replacement's call sites. -/
def checkResume (q : Program) (next : Boundary) (id : Nat) (s : Machine) : Bool :=
  (q.nodes[s.pc]?).any (fun n => decide (s.state = n.before)) &&
    checkChain q next id s.pc s.stack

private theorem resume_iff {id : Nat} (checked : check p = true) :
    checkResume p b id m = true ↔ Typed p m ∧ Located p b m.pc m.stack ∧
      Rooted p id m.pc m.stack ∧ ∀ frame ∈ m.stack, Saved p frame := by
  rw [checkResume, Bool.and_eq_true, chain_iff]
  constructor
  · rintro ⟨test, here, root, saved⟩
    obtain ⟨n, found, state⟩ := witness test
    exact ⟨⟨⟨n, found, of_decide_eq_true state⟩, fun f hf => (saved f hf).typed checked⟩,
      here, root, saved⟩
  · rintro ⟨⟨⟨n, found, state⟩, _⟩, rest⟩
    exact ⟨by simp [found, state], rest⟩

private theorem saved_execution (initial : ∀ frame ∈ m.stack, Saved p frame)
    (run : ContextTyping.Execution (ContextTyping.Step p native) m u) :
    ∀ frame ∈ u.stack, Saved p frame := by
  induction run with
  | nil => exact initial
  | @cons start _ _ step _ ih =>
    apply ih
    cases step with
    | primitive | branch | nativeCall => exact initial
    | call found call lookup localFn =>
      exact List.forall_mem_cons.mpr ⟨⟨start.pc, _, _, found, call, lookup, localFn⟩, initial⟩
    | ret => exact (List.forall_mem_cons.mp initial).2

/-- Any later pause in this snapshot passes the same check. Sound
native effects are needed to keep the actual resource state typed. -/
theorem resume_preserved {id : Nat} (checked : check p = true) (safe : Admitted p b)
    (initial : checkResume p b id m = true) (sound : NativeSound native)
    (run : ContextTyping.Execution (ContextTyping.Step p native) m u) :
    checkResume p b id u = true := by
  obtain ⟨typed, here, root, saved⟩ := (resume_iff checked).mp initial
  exact (resume_iff checked).mpr ⟨checked_execution checked sound typed run,
    execution_located checked safe here run, execution_rooted checked root run,
    saved_execution saved run⟩

private theorem root_suffix {id : Nat} {f : ContextTyping.Function} {r : Root}
    (checked : check p = true) (safe : Admitted p b)
    (lookup : p.functions[id]? = some f) (post : f.after = r.after)
    (initial : checkResume p b id m = true)
    (run : ContextTyping.Execution (ContextTyping.Step p native) m u) :
    Located p b u.pc u.stack ∧ ∀ n, p.nodes[u.pc]? = some n →
      (∀ target resume, n.action = .call target resume → b.member target ≠ some .trusted) ∧
      (u.stack = [] → n.action = .ret → n.owner = id ∧ (NativeSound native → u.state = r.after)) := by
  obtain ⟨typed, here, start, _⟩ := (resume_iff checked).mp initial
  refine ⟨execution_located checked safe here run, ?_⟩
  intro n atPC
  constructor
  · intro target resume call
    obtain ⟨_, _, _, allowed⟩ := calls_resolve checked safe here run atPC call
    exact allowed
  · intro empty ret
    have root := execution_rooted checked start run
    rw [empty] at root
    have final := root n atPC
    refine ⟨final, fun effects => ?_⟩
    exact (checked_returns_preserve_obligations checked effects typed run atPC ret
      (final.symm ▸ lookup)).trans post

/-- A required binding supplies an accepted initial state, including
when the first pause occurs before the entry instruction executes. -/
theorem root_start {q : Program} {next : Boundary} {resolve : Nat → Option Nat}
    {resources : List Resource} {required : List Root} {r : Root}
    (checked : check q = true)
    (roots : checkRoots q next.member resolve resources required = true) (needed : r ∈ required) :
    q.resources = resources ∧
    ∃ id f, resolve r.slot = some id ∧ q.functions[id]? = some f ∧
      next.member id = some .verified ∧ f.external = false ∧
      f.before = r.before ∧ f.after = r.after ∧ Typed q ⟨f.entry, r.before, []⟩ ∧
      checkResume q next id ⟨f.entry, r.before, []⟩ = true := by
  obtain ⟨layout, bindings⟩ := Bool.and_eq_true_iff.mp roots
  refine ⟨of_decide_eq_true layout, ?_⟩
  have ok := List.all_eq_true.mp bindings r needed
  obtain ⟨id, binding, ok⟩ := witness ok
  obtain ⟨tier, fn⟩ := Bool.and_eq_true_iff.mp ok
  obtain ⟨f, lookup, valid⟩ := witness fn
  obtain ⟨test, node⟩ := Bool.and_eq_true_iff.mp valid
  obtain ⟨entry, found, owner⟩ := witness node
  simp only [Bool.and_eq_true, Bool.not_eq_true', decide_eq_true_eq] at test
  obtain ⟨⟨internal, pre⟩, post⟩ := test
  have same : entry.owner = id := by simpa using owner
  have verified : next.member id = some .verified := of_decide_eq_true tier
  have before : entry.before = f.before := by
    have spec := (Bool.and_eq_true_iff.mp (checked_function checked lookup)).2
    simpa [internal, found] using spec
  have typed : Typed q ⟨f.entry, r.before, []⟩ :=
    ⟨⟨entry, found, (before.trans pre).symm⟩, by simp⟩
  refine ⟨id, f, binding, lookup, verified, internal, pre, post, typed, ?_⟩
  simp [checkResume, checkChain, found, before, pre, same, verified]

/-- Each required slot supplies its own verified start, without assuming
the replacement retained the previous tier or entry index. At an empty
stack return the active owner is the resolved root again. Only the
postcondition on actual state needs sound native effects. -/
theorem published_root {q : Program} {next : Boundary} {resolve : Nat → Option Nat}
    {resources : List Resource} {required : List Root} {r : Root}
    (checked : check q = true) (clean : violations p b = [])
    (updated : recheck p b q next = [])
    (roots : checkRoots q next.member resolve resources required = true) (needed : r ∈ required) :
    q.resources = resources ∧
    ∃ id f, resolve r.slot = some id ∧ q.functions[id]? = some f ∧
      next.member id = some .verified ∧ f.external = false ∧
      f.before = r.before ∧ f.after = r.after ∧ Typed q ⟨f.entry, r.before, []⟩ ∧
      ∀ (native : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop)
        (u : Machine), ContextTyping.Execution (ContextTyping.Step q native)
          ⟨f.entry, r.before, []⟩ u →
        Located q next u.pc u.stack ∧
        ∀ n, q.nodes[u.pc]? = some n →
          (∀ target resume, n.action = .call target resume → next.member target ≠ some .trusted) ∧
          (u.stack = [] → n.action = .ret → n.owner = id ∧ (NativeSound native → u.state = r.after)) := by
  obtain ⟨layout, id, f, binding, lookup, verified, internal, pre, post, typed, initial⟩ :=
    root_start checked roots needed
  refine ⟨layout, id, f, binding, lookup, verified, internal, pre, post, typed, ?_⟩
  intro native u run
  exact root_suffix (r := r) checked (recheck_admits checked clean updated) lookup post initial run

/-- The resolver binds the oldest continuation to this required slot.
The proposed PC, resource state and saved frames are already expressed
in the new snapshot. Constructing a faithful translation is separate. -/
theorem published_resume {q : Program} {next : Boundary} {resolve : Nat → Option Nat}
    {resources : List Resource} {required : List Root} {r : Root}
    (checked : check q = true) (clean : violations p b = [])
    (updated : recheck p b q next = [])
    (roots : checkRoots q next.member resolve resources required = true) (needed : r ∈ required)
    (resume : (resolve r.slot).any (fun id => checkResume q next id m) = true)
    (run : ContextTyping.Execution (ContextTyping.Step q native) m u) :
    Typed q m ∧ Located q next u.pc u.stack ∧ ∀ n, q.nodes[u.pc]? = some n →
      (∀ target cont, n.action = .call target cont → next.member target ≠ some .trusted) ∧
      (u.stack = [] → n.action = .ret →
        resolve r.slot = some n.owner ∧ (NativeSound native → u.state = r.after)) := by
  obtain ⟨_, id, f, binding, lookup, _, _, _, post, _⟩ :=
    root_start checked roots needed
  rw [binding, Option.any_some] at resume
  obtain ⟨located, done⟩ := root_suffix (r := r) checked (recheck_admits checked clean updated)
    lookup post resume run
  refine ⟨((resume_iff checked).mp resume).1, located, ?_⟩
  intro n found
  obtain ⟨calls, exit⟩ := done n found
  refine ⟨calls, fun empty ret => ?_⟩
  obtain ⟨owner, state⟩ := exit empty ret
  exact ⟨by rw [owner, binding], state⟩

end Publication

namespace LocalOnly

open Publication

/-- Keep the original tiers of the selected bodies. No resident
permission can substitute for a verified body in this scope. Required
slots must be checked against this same restricted membership. -/
def boundary (b : Boundary) (ids : List Nat) : Boundary :=
  ⟨fun i => if i ∈ ids then b.member i else none, fun _ => none, b.indirect⟩

variable {ids : List Nat}
  {other : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop}

private theorem target_iff {pc target : Nat} {f : ContextTyping.Function} :
    Target p (boundary b ids) pc target f ↔
      f.external = false ∧ target ∈ ids ∧ b.member target = some .verified ∧
        ∃ entry, p.nodes[f.entry]? = some entry ∧ entry.owner = target := by
  cases ext : f.external <;> by_cases selected : target ∈ ids <;>
    simp [Target, boundary, ext, selected]

/-- Start at the resolved required slots. The root check still rejects
missing bindings and indices outside the function table. -/
private def seeds (p : Program) (resolve : Nat → Option Nat) (required : List Root) :=
  (List.finRange p.functions.length).filter fun id =>
    required.any fun r => resolve r.slot == some id.val

private def edge (p : Program) (i j : Fin p.functions.length) : Bool :=
  p.nodes.any fun n => n.owner == i.val &&
    match n.action with
    | .call target _ => target == j.val
    | _ => false

/-- Include every resolved call in a selected body, even when its
instruction is unreachable. Cycles do not need a recursion bound. -/
def discover (p : Program) (resolve : Nat → Option Nat) (required : List Root) : List Nat :=
  (RootDiscovery.discover (seeds p resolve required) (edge p)).map Fin.val

def accepts (p : Program) (b : Boundary) (resolve : Nat → Option Nat)
    (resources : List Resource) (required : List Root) (ids : List Nat) : Bool :=
  let localScope := boundary b ids
  checkRoots p localScope.member resolve resources required &&
    decide (violations p localScope = [])

variable {resolve : Nat → Option Nat} {resources : List Resource} {required : List Root}

private theorem selected {i : Nat} :
    (boundary b ids).member i = some .verified ↔ i ∈ ids ∧ b.member i = some .verified := by
  by_cases h : i ∈ ids <;> simp [boundary, h]

private theorem seed_iff {i : Fin p.functions.length} :
    i ∈ seeds p resolve required ↔ ∃ r ∈ required, resolve r.slot = some i.val := by
  have mem : i ∈ List.finRange p.functions.length := List.mem_ofFn.mpr ⟨i, rfl⟩
  simp [seeds, mem]

private theorem edge_iff {i j : Fin p.functions.length} :
    edge p i j = true ↔ ∃ n ∈ p.nodes, n.owner = i.val ∧
      ∃ resume, n.action = .call j.val resume := by
  simp only [edge, List.any_eq_true, Bool.and_eq_true, beq_iff_eq]
  apply exists_congr
  intro n
  cases n.action <;> simp

/-- Every accepted selection contains the discovered functions and
classifies them as verified. The induction follows the resolved graph,
so a missing intermediate body cannot suppress its own outgoing calls. -/
theorem least (checked : check p = true)
    (ok : accepts p b resolve resources required ids = true)
    {i : Nat} (hit : i ∈ discover p resolve required) :
    i ∈ ids ∧ b.member i = some .verified := by
  obtain ⟨roots, clean⟩ := Bool.and_eq_true_iff.mp ok
  have safe : Admitted p (boundary b ids) := (clean_iff checked).mp (of_decide_eq_true clean)
  obtain ⟨node, mem, rfl⟩ := List.mem_map.mp hit
  have path := (RootDiscovery.discovery_exact _ _ _).mp mem
  clear mem hit
  induction path with
  | root initial =>
    obtain ⟨r, needed, binding⟩ := seed_iff.mp initial
    obtain ⟨_, id, _, found, _, tier, _⟩ :=
      root_start (next := boundary b ids) checked roots needed
    rw [Option.some.inj (binding.symm.trans found)]
    exact selected.mp tier
  | next _ link ih =>
    obtain ⟨n, member, owner, resume, call⟩ := edge_iff.mp link
    obtain ⟨pc, found⟩ := List.mem_iff_getElem?.mp member
    have tier := (selected (b := b) (ids := ids)).mpr ih
    rw [← owner] at tier
    obtain ⟨_, _, okCall⟩ := node_action (checked_node checked found)
    rw [call] at okCall
    obtain ⟨f, fn, _⟩ := witness okCall
    have target := target_iff.mp (safe found tier call fn)
    exact ⟨target.2.1, target.2.2.1⟩

private theorem transfer {next : Boundary} (checked : check p = true)
    (ok : accepts p b resolve resources required ids = true)
    (tiers : ∀ i ∈ discover p resolve required, next.member i = some .verified) :
    accepts p next resolve resources required (discover p resolve required) = true := by
  obtain ⟨roots, clean⟩ := Bool.and_eq_true_iff.mp ok
  have safe : Admitted p (boundary b ids) := (clean_iff checked).mp (of_decide_eq_true clean)
  apply Bool.and_eq_true_iff.mpr
  constructor
  · obtain ⟨layout, all⟩ := Bool.and_eq_true_iff.mp roots
    refine Bool.and_eq_true_iff.mpr ⟨layout, List.all_eq_true.mpr ?_⟩
    intro r needed
    obtain ⟨_, id, f, binding, lookup, tier, _⟩ :=
      root_start (next := boundary b ids) checked roots needed
    obtain ⟨lt, _⟩ := List.getElem?_eq_some_iff.mp lookup
    have seed : (⟨id, lt⟩ : Fin p.functions.length) ∈ seeds p resolve required :=
      seed_iff.mpr ⟨r, needed, binding⟩
    have hit : id ∈ discover p resolve required :=
      List.mem_map.mpr ⟨_, RootDiscovery.discovered_root _ _ seed, rfl⟩
    have same := (selected (b := next)).mpr ⟨hit, tiers id hit⟩
    simpa only [binding, Option.any_some, tier, same] using List.all_eq_true.mp all r needed
  · apply decide_eq_true
    apply (clean_iff checked).mpr
    intro pc n target resume f found tier call lookup
    have hit := (selected.mp tier).1
    have prior := safe found (selected.mpr (least checked ok hit)) call lookup
    obtain ⟨body, _, _, owned⟩ := target_iff.mp prior
    obtain ⟨i, mem, owner⟩ := List.mem_map.mp hit
    obtain ⟨lt, _⟩ := List.getElem?_eq_some_iff.mp lookup
    have link : edge p i ⟨target, lt⟩ = true :=
      edge_iff.mpr ⟨n, lookup_member found, owner.symm, resume, call⟩
    have reached : target ∈ discover p resolve required :=
      List.mem_map.mpr ⟨_, RootDiscovery.discovered_successor _ _ mem link, rfl⟩
    exact target_iff.mpr ⟨body, reached, tiers target reached, owned⟩

/-- For a context-checked program, discovery succeeds exactly when
some selection passes both checks. Unrelated verified functions may
have external calls without preventing a local scope for these roots. -/
theorem discover_iff (checked : check p = true) :
    accepts p b resolve resources required (discover p resolve required) = true ↔
      ∃ ids, accepts p b resolve resources required ids = true := by
  refine ⟨fun ok => ⟨_, ok⟩, ?_⟩
  rintro ⟨ids, ok⟩
  exact transfer checked ok (fun _ hit => (least checked ok hit).2)

/-- Compute the obligations before consulting any actual tier table.
The hypothetical classification only tests the shape of the local
scope. In particular it cannot turn an external call into a local one. -/
def requirements (p : Program) (resolve : Nat → Option Nat) (resources : List Resource)
    (required : List Root) : Option (List Nat) :=
  let needs := discover p resolve required
  let candidate : Boundary := ⟨fun _ => some .verified, fun _ => none, fun _ => false⟩
  if accepts p candidate resolve resources required needs then some needs else none

/-- A failed structural check rules out every tier assignment. -/
theorem impossible_iff (checked : check p = true) :
    requirements p resolve resources required = none ↔
      ¬ ∃ next ids, accepts p next resolve resources required ids = true := by
  unfold requirements
  dsimp only
  split
  · next ok => exact iff_of_false (by simp) (fun h => h ⟨_, _, ok⟩)
  · next fail =>
    refine iff_of_true rfl ?_
    rintro ⟨next, ids, ok⟩
    exact fail (transfer checked ok (fun _ _ => rfl))

/-- Reuse the requirements only while the program, bindings and root
contracts stay fixed. Missing tier entries and trusted bodies both
count as gaps. No grant or indirect-call flag can fill a gap. -/
def gaps (b : Boundary) (needs : List Nat) : List Nat :=
  needs.filter fun i => decide (b.member i ≠ some .verified)

theorem gaps_iff (checked : check p = true) {needs : List Nat}
    (shape : requirements p resolve resources required = some needs) :
    gaps b needs = [] ↔ ∃ ids, accepts p b resolve resources required ids = true := by
  unfold requirements at shape
  dsimp only at shape
  split at shape
  · next ok =>
    cases shape
    simp only [gaps, List.filter_eq_nil_iff, decide_eq_true_eq]
    constructor
    · intro tiers
      exact ⟨_, transfer checked ok (fun i hit => Classical.byContradiction (tiers i hit))⟩
    · rintro ⟨ids, pass⟩ i hit
      exact fun gap => gap (least checked pass hit).2
  · contradiction

/-- A candidate entry must identify its own verified local body. -/
private def localBody (p : Program) (b : Boundary) (id : Nat) : Bool :=
  decide (b.member id = some .verified) &&
    (p.functions[id]?).any fun f =>
      !f.external && (p.nodes[f.entry]?).any fun n => n.owner == id

private def invalid (p : Program) (b : Boundary) :=
  (List.finRange p.functions.length).filter fun i => !localBody p b i.val

private def blocked (p : Program) (b : Boundary) :=
  RootDiscovery.discover (invalid p b) (fun i j => edge p j i)

/-- Compute one selection for all slot queries against the same program
and tiers. Remove invalid bodies and their transitive callers. -/
def available (p : Program) (b : Boundary) : List Nat :=
  let bad := blocked p b
  ((List.finRange p.functions.length).filter fun i => i ∉ bad).map Fin.val

/-- A previous reverse walk lists callers before their reasons for
exclusion. Recheck the reasons first, skipping duplicates and indices
outside the new table. A cycle cannot cite itself as its only reason. -/
private def retain {n : Nat} (roots : List (Fin n)) (link : Fin n → Fin n → Bool) :
    List Nat → List (Fin n)
  | [] => []
  | i :: rest =>
    let seen := retain roots link rest
    if h : i < n then
      let node := (⟨i, h⟩ : Fin n)
      if node ∉ seen ∧ RootDiscovery.enabled roots link seen node = true then node :: seen
      else seen
    else seen

private theorem retain_sound {n : Nat} (roots : List (Fin n)) (link : Fin n → Fin n → Bool)
    (hint : List Nat) :
    ∀ i ∈ retain roots link hint, RootDiscovery.Reached roots link i := by
  induction hint with
  | nil => simp [retain]
  | cons k rest ih =>
    rw [retain]
    dsimp only
    split
    · split
      · next ok =>
        intro i member
        rcases List.mem_cons.mp member with rfl | old
        · rcases (RootDiscovery.enabled_iff ..).mp ok.2 with root | ⟨j, mem, call⟩
          · exact .root root
          · exact .next (ih j mem) call
        · exact ih i old
      · exact ih
    · exact ih

/-- Exclusions justified by the supplied order using only current facts. -/
def validated (p : Program) (b : Boundary) (hint : List Nat) :=
  retain (invalid p b) (fun i j => edge p j i) hint

/-- Return the canonical selection and the exclusion order for a later
update. Only validated exclusions leave the initial inventory. The remaining
walk uses current edges and tiers, including newly invalid bodies. -/
def refresh (p : Program) (b : Boundary) (hint : List Nat) : List Nat × List Nat :=
  let roots := invalid p b
  let link := fun i j => edge p j i
  let seen := retain roots link hint
  let all := List.finRange p.functions.length
  let unseen := all.filter fun i => i ∉ seen
  let bad := RootDiscovery.walk roots link unseen.length unseen seen
  ((all.filter fun i => i ∉ bad).map Fin.val, bad.map Fin.val)

/-- No assumptions on the origin, order or completeness of the hint.
Stale indices cannot change the result relative to a fresh walk. -/
theorem refresh_eq (p : Program) (b : Boundary) (hint : List Nat) :
    (refresh p b hint).1 = available p b := by
  let roots := invalid p b
  let link := fun i j => edge p j i
  let seen := retain roots link hint
  let all := List.finRange p.functions.length
  let unseen := all.filter fun i => i ∉ seen
  have covers : ∀ i, i ∈ unseen ∨ i ∈ seen := by
    intro i
    by_cases h : i ∈ seen
    · exact .inr h
    · exact .inl (List.mem_filter.mpr ⟨List.mem_ofFn.mpr ⟨i, rfl⟩, by simp [h]⟩)
  have same (i) : i ∈ RootDiscovery.walk roots link unseen.length unseen seen ↔
      i ∈ blocked p b :=
    (RootDiscovery.walk_exact roots link _ unseen seen (Nat.le_refl _) covers
      (retain_sound roots link hint) i).trans (RootDiscovery.discovery_exact roots link i).symm
  apply congrArg (List.map Fin.val)
  apply List.filter_congr
  intro i _
  change decide (i ∉ RootDiscovery.walk roots link unseen.length unseen seen) =
    decide (i ∉ blocked p b)
  simp only [same]

private theorem retain_walk {n : Nat} (roots : List (Fin n)) (link : Fin n → Fin n → Bool)
    (fuel : Nat) (unseen seen : List (Fin n)) (unique : unseen.Nodup)
    (apart : ∀ i ∈ unseen, i ∉ seen)
    (valid : retain roots link (seen.map Fin.val) = seen) :
    let order := RootDiscovery.walk roots link fuel unseen seen
    retain roots link (order.map Fin.val) = order := by
  induction fuel generalizing unseen seen with
  | zero => exact valid
  | succ fuel ih =>
    cases found : unseen.find? (RootDiscovery.enabled roots link seen) with
    | none => simpa only [RootDiscovery.walk, found] using valid
    | some i =>
      have mem := List.mem_of_find?_eq_some found
      have ready := List.find?_some found
      have fresh := apart i mem
      have next : retain roots link ((i :: seen).map Fin.val) = i :: seen := by
        simp [retain, valid, i.isLt, fresh, ready]
      have disjoint : ∀ j ∈ unseen.erase i, j ∉ i :: seen := by
        intro j hit
        have ne : j ≠ i := fun eq => unique.not_mem_erase (eq ▸ hit)
        simp [ne, apart j (List.mem_of_mem_erase hit)]
      simpa only [RootDiscovery.walk, found] using
        ih (unseen.erase i) (i :: seen) (unique.erase _) disjoint next

private theorem inventory_unique (n : Nat) : (List.finRange n).Nodup := by
  induction n with
  | zero => simp
  | succ n ih =>
    rw [List.finRange_succ, List.nodup_cons]
    constructor
    · intro hit
      obtain ⟨i, _, eq⟩ := List.mem_map.mp hit
      exact Nat.succ_ne_zero i.val (congrArg Fin.val eq)
    · simpa [List.Nodup, List.pairwise_map, Ne] using ih

private theorem retain_stable {n : Nat} (roots : List (Fin n)) (link : Fin n → Fin n → Bool)
    (hint : List Nat) :
    let seen := retain roots link hint
    retain roots link (seen.map Fin.val) = seen := by
  induction hint with
  | nil => rfl
  | cons k rest ih =>
    simp only [retain, List.map_cons] at ih ⊢
    split
    · split
      · next h ok =>
        rw [List.map_cons, retain]
        simp [ih, h, ok.1, ok.2]
      · exact ih
    · exact ih

/-- The returned order can be reused in full against the same inputs.
No excluded body needs to enter the remaining inventory next time. -/
theorem reuse_all (p : Program) (b : Boundary) (hint : List Nat) :
    let order := (refresh p b hint).2
    (validated p b order).map Fin.val = order := by
  let roots := invalid p b
  let link := fun i j => edge p j i
  let seen := validated p b hint
  let unseen := (List.finRange p.functions.length).filter fun i => i ∉ seen
  have unique : unseen.Nodup := (inventory_unique _).filter _
  have apart : ∀ i ∈ unseen, i ∉ seen :=
    fun _ h => of_decide_eq_true (List.mem_filter.mp h).2
  exact congrArg (List.map Fin.val) (retain_walk roots link unseen.length unseen seen
    unique apart (retain_stable roots link hint))

private theorem available_iff {id : Nat} :
    id ∈ available p b ↔ ∃ i : Fin p.functions.length, i ∉ blocked p b ∧ i.val = id := by
  simp only [available, List.mem_map, List.mem_filter, decide_eq_true_eq]
  exact exists_congr fun i => by
    have mem : i ∈ List.finRange p.functions.length := List.mem_ofFn.mpr ⟨i, rfl⟩
    simp [mem]

private theorem good_body {i : Fin p.functions.length} (ok : i ∉ blocked p b) :
    localBody p b i.val = true := by
  apply Classical.byContradiction
  intro bad
  exact ok (RootDiscovery.discovered_root (invalid p b) _
    (List.mem_filter.mpr ⟨List.mem_ofFn.mpr ⟨i, rfl⟩, by simp [bad]⟩))

/-- Every resolved call from a surviving body has a surviving target,
even inside a cycle. The resource contracts of roots are checked later. -/
theorem available_clean (checked : check p = true) (b : Boundary) :
    violations p (boundary b (available p b)) = [] := by
  apply (clean_iff checked).mpr
  intro pc n target resume f found tier call lookup
  obtain ⟨i, ok, owner⟩ := available_iff.mp (selected.mp tier).1
  obtain ⟨lt, _⟩ := List.getElem?_eq_some_iff.mp lookup
  let j : Fin p.functions.length := ⟨target, lt⟩
  have link : edge p i j = true :=
    edge_iff.mpr ⟨n, lookup_member found, owner.symm, resume, call⟩
  have safe : j ∉ blocked p b :=
    fun hit => ok (RootDiscovery.discovered_successor (invalid p b)
      (fun x y => edge p y x) hit link)
  have valid : localBody p b target = true := good_body safe
  simp only [localBody, lookup, Option.any_some, Bool.and_eq_true, decide_eq_true_eq,
    Bool.not_eq_true'] at valid
  obtain ⟨verified, internal, entry⟩ := valid
  obtain ⟨node, atEntry, owned⟩ := witness entry
  exact target_iff.mpr ⟨internal, available_iff.mpr ⟨j, safe, rfl⟩, verified,
    node, atEntry, by simpa using owned⟩

private theorem avoids_blocked (checked : check p = true)
    (safe : Admitted p (boundary b ids)) {i : Fin p.functions.length}
    (hit : i.val ∈ ids) (valid : localBody p b i.val = true) :
    i ∉ blocked p b := by
  intro bad
  have path := (RootDiscovery.discovery_exact (invalid p b) (fun x y => edge p y x) i).mp bad
  clear bad
  induction path with
  | root initial =>
    have fail := (List.mem_filter.mp initial).2
    simp [valid] at fail
  | next _ link ih =>
    obtain ⟨n, member, owner, resume, call⟩ := edge_iff.mp link
    obtain ⟨pc, found⟩ := List.mem_iff_getElem?.mp member
    obtain ⟨_, _, okCall⟩ := node_action (checked_node checked found)
    rw [call] at okCall
    obtain ⟨f, lookup, _⟩ := witness okCall
    have tier := (selected (b := b)).mpr ⟨hit, of_decide_eq_true (Bool.and_eq_true_iff.mp valid).1⟩
    rw [← owner] at tier
    obtain ⟨internal, mem, verified, entry, atEntry, owned⟩ :=
      target_iff.mp (safe found tier call lookup)
    exact ih mem (by simp [localBody, verified, lookup, internal, atEntry, owned])

/-- After reverse propagation, a slot query needs only the root checks.
The result agrees with searching all selections for that entire list. -/
theorem available_iff_accepts (checked : check p = true) :
    checkRoots p (boundary b (available p b)).member resolve resources required = true ↔
      ∃ ids, accepts p b resolve resources required ids = true := by
  constructor
  · intro roots
    exact ⟨_, Bool.and_eq_true_iff.mpr ⟨roots, decide_eq_true (available_clean checked b)⟩⟩
  rintro ⟨ids, ok⟩
  obtain ⟨roots, clean⟩ := Bool.and_eq_true_iff.mp ok
  have safe : Admitted p (boundary b ids) := (clean_iff checked).mp (of_decide_eq_true clean)
  obtain ⟨layout, all⟩ := Bool.and_eq_true_iff.mp roots
  refine Bool.and_eq_true_iff.mpr ⟨layout, List.all_eq_true.mpr ?_⟩
  intro r needed
  obtain ⟨_, id, f, binding, lookup, tier, internal, _, _, typed, start⟩ :=
    root_start (next := boundary b ids) checked roots needed
  obtain ⟨entry, atEntry, _⟩ := typed.1
  have owned : entry.owner = id := ((resume_iff checked).mp start).2.2.1 entry atEntry
  obtain ⟨lt, _⟩ := List.getElem?_eq_some_iff.mp lookup
  obtain ⟨hit, verified⟩ := selected.mp tier
  have valid : localBody p b id = true := by
    simp [localBody, verified, lookup, internal, atEntry, owned]
  have keep : id ∈ available p b :=
    available_iff.mpr ⟨⟨id, lt⟩, avoids_blocked checked safe hit valid, rfl⟩
  have same := (selected (b := b)).mpr ⟨keep, verified⟩
  simpa only [binding, Option.any_some, tier, same] using List.all_eq_true.mp all r needed

/-- Independently admitted slots can share one selection, even when
their callees overlap. An empty batch still checks the resource layout. -/
theorem batch_iff (checked : check p = true) :
    (∃ ids, accepts p b resolve resources required ids = true) ↔
      p.resources = resources ∧
      ∀ r ∈ required, ∃ ids, accepts p b resolve resources [r] ids = true := by
  simp only [← available_iff_accepts checked, checkRoots, Bool.and_eq_true,
    decide_eq_true_eq, List.all_eq_true, List.mem_singleton]
  constructor
  · rintro ⟨layout, all⟩
    refine ⟨layout, fun r mem => ⟨layout, ?_⟩⟩
    rintro _ rfl
    exact all _ mem
  · rintro ⟨layout, each⟩
    exact ⟨layout, fun r mem => (each r mem).2 r rfl⟩

/-- A structurally impossible batch has either the wrong shared resource
layout or a single impossible slot. Checking the layout separately matters
for an empty batch. -/
theorem impossible_batch_iff (checked : check p = true) :
    requirements p resolve resources required = none ↔
      p.resources ≠ resources ∨
        ∃ r ∈ required, requirements p resolve resources [r] = none := by
  let candidate : Boundary := ⟨fun _ => some .verified, fun _ => none, fun _ => false⟩
  have fails (rs : List Root) :
      requirements p resolve resources rs = none ↔
        ¬ ∃ ids, accepts p candidate resolve resources rs ids = true := by
    rw [← discover_iff checked]
    simp [requirements, candidate]
  simp only [fails]
  rw [batch_iff checked]
  constructor
  · intro fail
    by_cases layout : p.resources = resources
    · right
      apply Classical.byContradiction
      intro none
      exact fail ⟨layout, fun r mem => Classical.byContradiction fun impossible =>
        none ⟨r, mem, impossible⟩⟩
    · exact .inl layout
  · rintro (layout | ⟨r, mem, fail⟩) ⟨same, each⟩
    · exact layout same
    · exact fail (each r mem)

/-- Withhold just one body in a hypothetical table. Failure then tests
whether that body is necessary, independently of the actual tiers. -/
private theorem necessary (checked : check p = true) {needs : List Nat}
    (shape : requirements p resolve resources required = some needs) (i : Nat) :
    i ∈ needs ↔ ¬ ∃ ids, accepts p
      ⟨fun j => if j = i then none else some .verified, fun _ => none, fun _ => false⟩
      resolve resources required ids = true := by
  rw [← gaps_iff checked shape]
  simp [gaps, List.filter_eq_nil_iff]

/-- The missing evidence for a batch is exactly the union of the gaps
for its individual slots. This is membership equality, independent of
traversal order, duplicate slots and sharing between callees. -/
theorem gap_origin_iff (checked : check p = true) {needs : List Nat}
    (shape : requirements p resolve resources required = some needs) (i : Nat) :
    i ∈ gaps b needs ↔ ∃ r ∈ required, ∃ single,
      requirements p resolve resources [r] = some single ∧ i ∈ gaps b single := by
  have possible := mt (impossible_batch_iff checked (resolve := resolve)
    (resources := resources) (required := required)).mpr (by simp [shape])
  have layout : p.resources = resources :=
    Classical.byContradiction fun mismatch => possible (.inl mismatch)
  simp only [gaps, List.mem_filter, decide_eq_true_eq]
  constructor
  · rintro ⟨hit, missing⟩
    have fail := (necessary checked shape i).mp hit
    rw [batch_iff checked] at fail
    apply Classical.byContradiction
    intro none
    refine fail ⟨layout, fun r mem => ?_⟩
    cases found : requirements p resolve resources [r] with
    | none => exact False.elim (possible (.inr ⟨r, mem, found⟩))
    | some single =>
      apply Classical.byContradiction
      intro blocked
      exact none ⟨r, mem, single, found, (necessary checked found i).mpr blocked, missing⟩
  · rintro ⟨r, mem, single, found, hit, missing⟩
    refine ⟨(necessary checked shape i).mpr ?_, missing⟩
    intro ok
    exact (necessary checked found i).mp hit (((batch_iff checked).mp ok).2 r mem)

/-- Even a call that has not taken a step must have an exact local
entry. In particular a missing native effect cannot hide a blocked call. -/
theorem reached (checked : check p = true) (clean : violations p (boundary b ids) = [])
    (here : Located p (boundary b ids) m.pc m.stack)
    (run : ContextTyping.Execution (ContextTyping.Step p native) m u)
    {n : Node} {target resume : Nat} (found : p.nodes[u.pc]? = some n)
    (call : n.action = .call target resume) :
    ∃ f, p.functions[target]? = some f ∧ f.external = false ∧ target ∈ ids ∧
      b.member target = some .verified ∧
      ∃ entry, p.nodes[f.entry]? = some entry ∧ entry.owner = target := by
  obtain ⟨f, lookup, permitted, _⟩ :=
    calls_resolve checked ((clean_iff checked).mp clean) here run found call
  exact ⟨f, lookup, target_iff.mp permitted⟩

/-- A step in a closed local scope keeps its successor under any native effects. -/
theorem move (safe : Admitted p (boundary b ids))
    (here : Located p (boundary b ids) m.pc m.stack)
    (step : ContextTyping.Step p native m u) : ContextTyping.Step p other m u := by
  cases step with
  | primitive found op => exact .primitive found op
  | branch found act chosen => exact .branch found act chosen
  | call found act lookup localFn => exact .call found act lookup localFn
  | ret found act owner => exact .ret found act owner
  | nativeCall found act lookup ext _ =>
    have localFn := (target_iff.mp (safe found (here.at_node found).1 act lookup)).1
    simp [ext] at localFn

/-- Replay the very same steps with an arbitrary native effect relation.
The intermediate states, including the return stack, are unchanged. -/
theorem replay (checked : check p = true) (clean : violations p (boundary b ids) = [])
    (here : Located p (boundary b ids) m.pc m.stack)
    (run : ContextTyping.Execution (ContextTyping.Step p native) m u) :
    ContextTyping.Execution (ContextTyping.Step p other) m u := by
  have safe : Admitted p (boundary b ids) := (clean_iff checked).mp clean
  induction run with
  | nil => exact .nil _
  | cons step _ ih =>
    exact .cons (move safe here step) (ih (step_located checked safe here step))

/-- Use the checked binding of a required slot at entry or a later
pause. Every subsequent pause passes the same check. At the outer
return the declared postcondition holds without a native effect premise. -/
theorem resume {resolve : Nat → Option Nat} {resources : List Resource}
    {required : List Root} {r : Root}
    (checked : check p = true) (clean : violations p (boundary b ids) = [])
    (roots : checkRoots p (boundary b ids).member resolve resources required = true)
    (needed : r ∈ required)
    (start : (resolve r.slot).any (fun id => checkResume p (boundary b ids) id m) = true)
    (run : ContextTyping.Execution (ContextTyping.Step p native) m u) :
    (resolve r.slot).any (fun id => checkResume p (boundary b ids) id u) = true ∧
    Typed p u ∧ ∀ n, p.nodes[u.pc]? = some n → u.stack = [] → n.action = .ret →
      resolve r.slot = some n.owner ∧ u.state = r.after := by
  obtain ⟨_, id, f, binding, lookup, _, _, _, post, _⟩ :=
    root_start (next := boundary b ids) checked roots needed
  rw [binding, Option.any_some] at start ⊢
  have safe : Admitted p (boundary b ids) := (clean_iff checked).mp clean
  have here := ((resume_iff checked).mp start).2.1
  have localRun := replay (other := fun _ _ _ => False) checked clean here run
  have sound : NativeSound (fun _ _ _ => False) := fun _ _ _ _ _ h => h.elim
  have final := resume_preserved checked safe start sound localRun
  refine ⟨final, ((resume_iff checked).mp final).1, ?_⟩
  intro n found empty ret
  have done := (root_suffix (r := r) checked safe lookup post start localRun).2 n found
  obtain ⟨owner, state⟩ := done.2 empty ret
  exact ⟨by rw [owner], state sound⟩

end LocalOnly

/- A context-correct call can still cross into a trusted body. Changing only
the callee tier leaves the source program and its context checks unchanged. -/
private def task : ContextTyping.State := ⟨.task, true, false, [], []⟩

private def pair : Program :=
  ⟨[], [⟨task, task, 0, false, false⟩, ⟨task, task, 2, false, false⟩],
    [⟨0, task, .call 1 1⟩, ⟨0, task, .ret⟩, ⟨1, task, .ret⟩]⟩

private def members (callee : TrustTier) : Boundary :=
  ⟨fun i => if i = 0 then some .verified else some callee, fun _ => none, fun _ => false⟩

example : check pair = true := by decide

example (tier : TrustTier) : Admitted pair (members tier) ↔ tier = .verified := by
  rw [← Publication.clean_iff (by decide)]
  cases tier <;> decide

/- Promoting the wrapper exposes its calls to a trusted leaf.
Demoting the leaf invalidates incoming calls.
Both call indices must be reported, even with the same target. -/
private def repeated : Program :=
  ⟨[], [⟨task, task, 0, false, false⟩, ⟨task, task, 3, false, false⟩],
   [⟨0, task, .call 1 1⟩, ⟨0, task, .call 1 2⟩, ⟨0, task, .ret⟩, ⟨1, task, .ret⟩]⟩

private def allTrusted : Boundary :=
  {members .trusted with member := fun _ => some .trusted}

example : check repeated = true ∧ Publication.violations repeated allTrusted = [] ∧
    Publication.recheck repeated allTrusted repeated (members .trusted) = [0, 1] := by decide

example : Publication.violations repeated (members .verified) = [] ∧
    Publication.recheck repeated (members .verified) repeated (members .trusted) = [0, 1] := by decide

/- An unchanged edge can still be invalid if the prior table was
never checked. Rechecking the empty change alone cannot admit it. -/
example : Publication.violations pair (members .trusted) = [0] ∧
    Publication.recheck pair (members .trusted) pair (members .trusted) = [] := by decide

/- The caller and the old callee both remain verified. The new
resolution points at a third function already classified as trusted. -/
private def redirected (target : Nat) : Program :=
  ⟨[], pair.functions ++ [⟨task, task, 3, false, false⟩],
    [⟨0, task, .call target 1⟩, ⟨0, task, .ret⟩, ⟨1, task, .ret⟩, ⟨2, task, .ret⟩]⟩

private def splitTiers : Boundary :=
  {members .verified with member := fun i => if i = 2 then some .trusted else some .verified}

example : check (redirected 1) = true ∧ check (redirected 2) = true ∧
    Publication.violations (redirected 1) splitTiers = [] ∧
    Publication.recheck (redirected 1) splitTiers (redirected 2)
      splitTiers = [0] := by decide

/- The target index is unchanged, but its entry now belongs to the
caller. Matching entry states alone do not establish ownership. -/
private def wrongOwner : Program :=
  {pair with functions := [⟨task, task, 0, false, false⟩, ⟨task, task, 1, false, false⟩]}

example : check wrongOwner = true ∧ Publication.violations pair splitTiers = [] ∧
    Publication.recheck pair splitTiers wrongOwner
      splitTiers = [0] := by decide

/- Demoting the root removes the call from the set of verified callers.
The call scan alone cannot establish that an entry is still verified. -/
private def required : List Publication.Root := [⟨7, task, task⟩, ⟨9, task, task⟩]

private def slots (second : Option Nat) (slot : Nat) : Option Nat :=
  if slot = 7 then some 0 else if slot = 9 then second else none

example : Publication.violations pair (members .verified) = [] ∧
    Publication.recheck pair (members .verified) pair allTrusted = [] ∧
    Publication.checkRoots pair allTrusted.member (slots (some 1)) [] required = false := by decide

/- Rebinding is allowed, but a missing slot, wrong owner or changed
return context fails even when the replacement passes context typing. -/
example : Publication.checkRoots pair splitTiers.member (slots (some 1)) [] required = true ∧
    Publication.checkRoots pair splitTiers.member (slots (some 0)) [] required = true ∧
    Publication.checkRoots pair splitTiers.member (slots none) [] required = false ∧
    Publication.checkRoots wrongOwner splitTiers.member (slots (some 1)) [] required = false ∧
    Publication.checkRoots pair splitTiers.member (slots (some 1)) []
      [⟨9, task, {task with irqOff := true}⟩] = false := by decide

/- Retargeting a verified call can invalidate a suspended frame even
when its continuation, the slot contracts and every tier still match. -/
example :
    let old := redirected 1
    let next := redirected 2
    let verified := members .verified
    let paused : Machine := ⟨2, task, [⟨1, 1⟩]⟩
    check next = true ∧ Publication.violations old verified = [] ∧
    Publication.recheck old verified next verified = [] ∧
    Publication.checkRoots next verified.member (slots (some 1)) [] required = true ∧
    Publication.checkResume old verified 0 paused = true ∧
    Publication.checkResume next verified 0 paused = false ∧
    Publication.checkResume next verified 0 ⟨3, task, [⟨2, 1⟩]⟩ = true := by decide

/- Only the second call is indirect. Changing the ABI permission
requires a fresh check even though the two targets are identical. -/
private def externalPair : Program :=
  {repeated with
    functions := [⟨task, task, 0, false, false⟩, ⟨task, task, 0, true, false⟩]
    nodes := repeated.nodes.take 3}

private def registered (abi : Bool) : Boundary :=
  ⟨fun i => if i = 0 then some .verified else none,
   fun _ => some ⟨true, true, abi, true, false⟩, fun pc => pc == 1⟩

example : check externalPair = true ∧
    Publication.violations externalPair (registered true) = [] ∧
    Publication.recheck externalPair (registered true) externalPair (registered false) = [1] ∧
    Publication.violations externalPair (registered false) = [1] := by decide

-- The third body calls outside the component. A root at the first
-- body needs the second, but only rebinding a slot to the third makes
-- its external call relevant. Out-of-range slots still fail.
private def isolated : Program :=
  ⟨[], pair.functions ++ [⟨task, task, 3, false, false⟩, ⟨task, task, 0, true, false⟩],
    pair.nodes ++ [⟨2, task, .call 3 3⟩]⟩

example :
    let test := fun second =>
      let resolve := slots second
      LocalOnly.accepts isolated (members .verified) resolve [] required
        (LocalOnly.discover isolated resolve required)
    check isolated = true ∧ test (some 0) = true ∧ test (some 2) = false ∧
    test (some 4) = false ∧ test none = false ∧
    LocalOnly.accepts isolated (members .verified) (slots (some 0)) [] required [0, 1, 2] =
      false := by decide

-- The first two bodies call one another and depend on the third.
-- Losing the third excludes the whole cycle but leaves the fourth.
private def cycleWithExit : Program :=
  ⟨[], [⟨task, task, 0, false, false⟩, ⟨task, task, 2, false, false⟩,
        ⟨task, task, 3, false, false⟩, ⟨task, task, 4, false, false⟩],
    [⟨0, task, .call 1 1⟩, ⟨0, task, .call 2 0⟩, ⟨1, task, .call 0 2⟩,
     ⟨2, task, .ret⟩, ⟨3, task, .ret⟩]⟩

example :
    let ids := LocalOnly.available cycleWithExit splitTiers
    let query := Publication.checkRoots cycleWithExit
      (LocalOnly.boundary splitTiers ids).member
    check cycleWithExit = true ∧
    LocalOnly.available cycleWithExit (members .verified) = [0, 1, 2, 3] ∧
    ids = [3] ∧ query (fun _ => some 3) [] required = true ∧
    query (slots (some 3)) [] required = false ∧
    query (fun _ => some 3) [⟨"lock", .spin⟩] [] = false := by decide

-- Dropping the edge to the trusted body frees the cycle. The old
-- callers no longer justify one another. Reintroducing that edge
-- rediscovers both callers even with a truncated or corrupted hint.
example :
    let cut := {cycleWithExit with nodes := cycleWithExit.nodes.set 1 ⟨0, task, .ret⟩}
    let prior := LocalOnly.refresh cycleWithExit splitTiers []
    let now := LocalOnly.refresh cut splitTiers prior.2
    check cut = true ∧ prior = ([3], [1, 0, 2]) ∧ now = ([0, 1, 3], [2]) ∧
    LocalOnly.refresh cycleWithExit splitTiers now.2 = prior ∧
    LocalOnly.refresh cut splitTiers [0, 1, 0, 99, 2, 2] = now ∧
    LocalOnly.refresh cycleWithExit (members .verified) prior.2 = ([0, 1, 2, 3], []) := by decide

-- A repeated callee leaves one obligation. The external call from
-- the third body rules out every tier assignment.
example :
    let needs := LocalOnly.requirements repeated (slots (some 0)) [] required
    needs.map (LocalOnly.gaps (members .trusted)) = some [1] ∧
    needs.map (LocalOnly.gaps (members .verified)) = some [] ∧
    LocalOnly.requirements isolated (slots (some 2)) [] required = none ∧
    LocalOnly.requirements isolated (slots none) [] required = none := by decide

-- An approved native target still leaves two outstanding local calls.
-- Switching to a verified body closes both only if the scope includes it.
example :
    let scope := LocalOnly.boundary (members .verified) [0, 1]
    let partialScope := LocalOnly.boundary (members .verified) [0]
    let missingRoot := LocalOnly.boundary (members .verified) [1]
    Publication.violations externalPair (registered true) = [] ∧
    Publication.violations externalPair (LocalOnly.boundary (registered true) [0, 1]) = [0, 1] ∧
    Publication.violations repeated scope = [] ∧
    Publication.violations repeated partialScope = [0, 1] ∧
    Publication.violations repeated (LocalOnly.boundary (members .trusted) [0, 1]) = [0, 1] ∧
    Publication.violations repeated missingRoot = [] ∧
    Publication.checkRoots repeated missingRoot.member (slots (some 0)) [] required = false ∧
    Publication.checkRoots repeated scope.member (slots (some 0)) [] required = true := by decide

/- A missing row, revocation of program permission or a new blocking
requirement affects both sites. An unrelated row affects neither. -/
private def rowAt (id : Nat) (row : Option Contract) : Boundary :=
  {registered true with resident := fun i => if i = id then row else (registered true).resident i}

example : Publication.recheck externalPair (registered true) externalPair (rowAt 1 none) = [0, 1] ∧
    Publication.recheck externalPair (registered true) externalPair
      (rowAt 1 (some ⟨true, false, true, true, false⟩)) = [0, 1] ∧
    Publication.recheck externalPair (registered true) externalPair
      (rowAt 1 (some ⟨true, true, true, true, true⟩)) = [0, 1] ∧
    Publication.recheck externalPair (registered true) externalPair (rowAt 2 none) = [] := by decide

/- Only the call form at index 1 changes. The fixed contract
permits a direct call but withholds the indirect ABI. -/
private def directOnly : Boundary :=
  {registered false with indirect := fun _ => false}

example : Publication.violations externalPair directOnly = [] ∧
    Publication.recheck externalPair directOnly externalPair (registered false) = [1] := by decide

example : Publication.violations {pair with functions := pair.functions.take 1}
    (members .verified) = [0] := by decide

-- A declaration cannot hide a resident primitive's blocking behavior.
example : ¬ Target pair
    ⟨fun _ => none, fun _ => some ⟨false, false, false, true, true⟩, fun _ => false⟩
    0 1 ⟨task, task, 0, true, false⟩ := by simp [Target, Contract.allowed]

-- A primitive name cannot override registration. Register calls also need the native ABI.
example : Contract.allowed ⟨true, false, true, true, false⟩ false = false := by decide
example : Contract.allowed ⟨true, true, false, false, false⟩ false = true := by decide
example : Contract.allowed ⟨true, true, false, false, false⟩ true = false := by decide

/- A local call, an external call and a return preserve control even when
the external step changes the interrupt flag against its declaration. -/
namespace NativeEffects

private def inner : ContextTyping.Function := ⟨task, task, 2, false, false⟩
private def external : ContextTyping.Function := ⟨task, task, 0, true, true⟩
private def first : Node := ⟨0, task, .call 1 1⟩
private def nested : Node := ⟨1, task, .call 2 3⟩
private def last : Node := ⟨1, task, .ret⟩
private def prog : Program :=
  ⟨[], [⟨task, task, 0, false, false⟩, inner, external],
    [first, ⟨0, task, .ret⟩, nested, last]⟩
private def contract : Contract := ⟨true, true, true, false, true⟩
private def boundary : Boundary :=
  ⟨fun i => if i < 2 then some .verified else none,
   fun i => if i = 2 then some contract else none, fun pc => pc == 2⟩
private def start : Machine := ⟨0, task, []⟩

private theorem checked : check prog = true := by decide
private theorem admitted : Admitted prog boundary := by
  rw [← Publication.clean_iff checked]
  decide

private def arbitrary (_ : ContextTyping.Function)
    (_ _ : ContextTyping.State) : Prop := True

private def altered := {task with irqOff := true}
private def resumed : Machine := ⟨3, altered, [⟨1, 1⟩]⟩
private def finalState : Machine := ⟨1, altered, []⟩

private def pushed : Machine := ⟨2, task, [⟨1, 1⟩]⟩
private theorem push : ContextTyping.Step prog arbitrary start pushed :=
  .call (n := first) (f := inner) (target := 1) (resume := 1) rfl rfl rfl rfl
private theorem invoke : ContextTyping.Step prog arbitrary pushed resumed :=
  .nativeCall (n := nested) (f := external) (target := 2) (resume := 3)
    rfl rfl rfl rfl trivial

theorem control_without_typing :
    ∃ (p : Program) (b : Boundary) (m u : Machine)
      (native : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop),
      check p = true ∧ Admitted p b ∧ Typed p m ∧ m.stack = [] ∧
      Located p b m.pc m.stack ∧ ¬ NativeSound native ∧
      ContextTyping.Execution (ContextTyping.Step p native) m u ∧
      Located p b u.pc u.stack ∧ ¬ Typed p u := by
  have entered : Located prog boundary start.pc start.stack := ⟨first, rfl, rfl, trivial⟩
  have prefixRun : ContextTyping.Execution (ContextTyping.Step prog arbitrary) start resumed :=
    .cons push (.cons invoke (.nil _))
  obtain ⟨ret, location⟩ := returns_match checked admitted entered prefixRun (n := last) rfl rfl
  have run : ContextTyping.Execution (ContextTyping.Step prog arbitrary) start finalState :=
    .cons push (.cons invoke (.cons ret (.nil _)))
  refine ⟨prog, boundary, start, finalState, arbitrary, checked, admitted,
    ⟨⟨first, rfl, rfl⟩, by simp [start]⟩, rfl, entered, ?_, run, location, ?_⟩
  · intro sound
    have bad := sound external task altered rfl rfl trivial
    cases bad
  · rintro ⟨⟨n, found, state⟩, _⟩
    have eq : n = ⟨0, task, .ret⟩ := Option.some.inj (found.symm.trans rfl)
    subst n
    cases state

end NativeEffects

end Replacement.EBPFOS.SafeCalls
