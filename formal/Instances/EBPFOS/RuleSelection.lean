import Core.RuleSelection
import Instances.EBPFOS.Leaf
import Instances.EBPFOS.SafeCalls

namespace Replacement.EBPFOS.Rules
open RuleSelection

/-- The scalar identities exposed by bpf_kernel_rule_ctx; arbitrary pure
functions over this context are allowed by the mathematical selection model. -/
structure Context where
  task : Nat
  cgroup : Nat
  processSubtree : Nat
  netns : Nat
  object : Nat
  sampleHash : Nat
  binding : Nat

/-- The live cached leaf still executes its original complete MOV/EXIT body.
Selection gives no extra source, compiler, verifier or JIT correctness. -/
theorem selected_leaf (value : Provider → Entry → Nat) (provider : Provider) (entry : Entry)
    (code : Scalar.Program) (certificate : Scalar.Certificate code (value provider entry))
    (heap : Heap) (register : Scalar.Word) (localState : Nat) :
    Execution (Scalar.Step code) ⟨0, register, heap, false⟩ [value provider entry]
      ⟨2, BitVec.ofNat 64 (value provider entry), heap, true⟩ ∧
    memoryBody (leafBody value) provider entry localState heap (.emit (value provider entry), value provider entry)
      heap (localState + 1) := by
  obtain ⟨run, body⟩ := compiled_leaf provider entry code certificate heap register localState
  exact ⟨run, body, rfl, rfl⟩

theorem histories (value : Provider → Entry → Nat) {s u : RuleSelection.State Context Heap} {trace}
    (wf : RuleSelection.WellFormed s)
    (run : Execution (RuleSelection.Step (memoryBody (leafBody value)) .live) s trace u) :
    RuleSelection.WellFormed u ∧ Execution (RuleSelection.Step (memoryBody (leafBody value)) .fixed) s trace u :=
  RuleSelection.consistency wf run

namespace Ownership

/-- A task binding uses a native address. An operations binding uses
the original table, even if two versions prepared distinct copies. -/
inductive Target where
  | task (address : Nat)
  | table (original : Nat)
  deriving DecidableEq

/-- An ancestry starts at the root and includes the scoped group itself.
The empty path denotes an unscoped link. Each inner list describes one
alternative, including alternatives the current program never selects. -/
structure Link where
  ancestry : List Nat
  versions : List (List Target)
  program : Nat

def covers (path : List Nat) (target : Target) (link : Link) : Bool :=
  link.ancestry.isPrefixOf path && link.versions.any (fun v => decide (target ∈ v))

def conflict (a b : Link) : Bool :=
  (a.ancestry.isPrefixOf b.ancestry || b.ancestry.isPrefixOf a.ancestry) &&
    a.versions.any fun left => b.versions.any fun right =>
      left.any fun target => decide (target ∈ right)

def checkOwner (candidate : Link) (links : List Link) : Bool :=
  links.all fun other => !conflict candidate other

/-- Count links, not versions. Two alternatives on one link never
supply independent owners. The task path need not be occupied yet. -/
def Exclusive (links : List Link) : Prop :=
  ∀ path target, links.countP (covers path target) ≤ 1

variable {a b : Link} {links : List Link}

theorem conflict_iff :
    conflict a b = true ↔ ∃ path target, covers path target a ∧ covers path target b := by
  simp only [conflict, covers, Bool.and_eq_true, Bool.or_eq_true, List.isPrefixOf_iff_prefix,
    List.any_eq_true, decide_eq_true_eq]
  constructor
  · rintro ⟨order, left, l, right, r, t, lt, rt⟩
    rcases order with ab | ba
    · exact ⟨b.ancestry, t, ⟨ab, left, l, lt⟩, List.prefix_rfl, right, r, rt⟩
    · exact ⟨a.ancestry, t, ⟨List.prefix_rfl, left, l, lt⟩, ba, right, r, rt⟩
  · rintro ⟨_, t, ⟨ap, left, l, lt⟩, bp, right, r, rt⟩
    exact ⟨List.prefix_or_prefix_of_prefix ap bp, left, l, right, r, t, lt, rt⟩

/-- The pairwise admission test is necessary and sufficient for the
new list to have at most one owner at every path and target. -/
theorem attach_iff :
    Exclusive (a :: links) ↔ Exclusive links ∧ checkOwner a links = true := by
  have no (v : Bool) : (!v) = true ↔ ¬v = true := by cases v <;> decide
  simp only [Exclusive, checkOwner, List.all_eq_true, no,
    conflict_iff, List.countP_cons]
  constructor
  · intro unique
    refine ⟨fun path t => ?_, ?_⟩
    · have bound := unique path t
      omega
    · rintro other member ⟨path, t, first, second⟩
      have positive := List.countP_pos_iff.mpr ⟨other, member, second⟩
      have bound := unique path t
      rw [if_pos first] at bound
      omega
  · rintro ⟨old, allowed⟩ path t
    split
    · next hit =>
        have zero : links.countP (covers path t) = 0 :=
          List.countP_eq_zero.mpr fun other member overlap =>
            allowed other member ⟨path, t, hit, overlap⟩
        exact Nat.succ_le_succ (Nat.le_of_eq zero)
    · exact old path t

/-- Only an attached link with a matching optional expected program
can produce a successor. Failure publishes no successor. -/
def replace (current : Option Link) (expected : Option Nat) (next : Nat) : Option Link := do
  let link ← current
  if expected = none ∨ expected = some link.program then some {link with program := next}
  else none

theorem replace_iff {current : Option Link} {expected : Option Nat} {next : Nat} :
    replace current expected next = some b ↔
      ∃ link, current = some link ∧ (expected = none ∨ expected = some link.program) ∧
        b = {link with program := next} := by
  cases current with
  | none => simp [replace]
  | some link =>
    by_cases ok : expected = none ∨ expected = some link.program <;> simp [replace, ok, eq_comm]

/-- Two serialized replacements expecting the same old program cannot
both succeed if the first actually changes its identity. -/
theorem stale_after_replace {next later : Nat} (changed : next ≠ a.program) :
    replace (replace (some a) (some a.program) next) (some a.program) later = none := by
  simp [replace, Ne.symm changed]

/-- Successful publications, serialized at the ownership check. An
offline operation removes every link on that exact group identity. -/
inductive Published : List Link → Prop
  | empty : Published []
  | attach {link links} : Published links → checkOwner link links = true →
      Published (links ++ [link])
  | update {pre post old new expected next} : Published (pre ++ old :: post) →
      replace (some old) expected next = some new → Published (pre ++ new :: post)
  | detach {pre post link} : Published (pre ++ link :: post) → Published (pre ++ post)
  | offline {links path} : Published links → path ≠ [] →
      Published (links.filter fun link => link.ancestry != path)

theorem exclusive (published : Published links) : Exclusive links := by
  induction published with
  | empty => simp [Exclusive]
  | attach _ ok ih =>
    have unique := attach_iff.mpr ⟨ih, ok⟩
    simpa only [Exclusive, List.countP_append, List.countP_cons, List.countP_nil,
      Nat.zero_add] using unique
  | update _ ok ih =>
    obtain ⟨link, eq, _, rfl⟩ := replace_iff.mp ok
    cases Option.some.inj eq
    simpa only [Exclusive, List.countP_append, List.countP_cons, covers] using ih
  | detach _ ih =>
    intro path target
    have old := ih path target
    simp only [List.countP_append, List.countP_cons] at old ⊢
    omega
  | offline _ _ ih =>
    intro path target
    exact Nat.le_trans (List.filter_sublist.countP_le) (ih path target)

/-- Exact admission condition after removing a scope. Ancestors and
unscoped links remain in the list and can still prevent rebinding. -/
theorem rebind_iff {removed : List Nat} :
    checkOwner a (links.filter fun link => link.ancestry != removed) = true ↔
      ∀ other ∈ links, conflict a other = true → other.ancestry = removed := by
  simp only [checkOwner, List.all_eq_true, List.mem_filter, bne_iff_ne]
  constructor
  · intro ok other member clash
    by_cases gone : other.ancestry = removed
    · exact gone
    · have denied := ok other ⟨member, gone⟩
      simp [clash] at denied
  · rintro only other ⟨member, kept⟩
    cases hit : conflict a other with
    | false => rfl
    | true => exact False.elim (kept (only other member hit))

/-- Programs return one-based version indices. Zero and out-of-range
indices select no target. The ancestry comes from the task context. -/
def selects (path : Nat → List Nat) (run : Nat → Context → Nat)
    (ctx : Context) (target : Target) (link : Link) : Bool :=
  link.ancestry.isPrefixOf (path ctx.cgroup) &&
    match run link.program ctx with
    | 0 => false
    | i + 1 => link.versions[i]?.any fun version => decide (target ∈ version)

variable {path : Nat → List Nat} {run : Nat → Context → Nat} {ctx : Context} {target : Target}

theorem selects_iff :
    selects path run ctx target a = true ↔
      a.ancestry <+: path ctx.cgroup ∧ ∃ i version,
        run a.program ctx = i + 1 ∧ a.versions[i]? = some version ∧ target ∈ version := by
  unfold selects
  rw [Bool.and_eq_true, List.isPrefixOf_iff_prefix]
  apply and_congr_right
  intro _
  cases value : run a.program ctx with
  | zero => simp
  | succ i =>
    constructor
    · intro hit
      cases found : a.versions[i]? with
      | none => simp [found] at hit
      | some v => exact ⟨i, v, rfl, found, by simpa [found] using hit⟩
    · rintro ⟨j, v, same, found, member⟩
      cases Nat.succ.inj same
      simp [found, member]

/-- In one published snapshot, even arbitrary selection programs
cannot contribute two bindings for the same task address or table. -/
theorem selected_once (published : Published links) (path : Nat → List Nat)
    (run : Nat → Context → Nat) (ctx : Context) (target : Target) :
    links.countP (selects path run ctx target) ≤ 1 := by
  refine Nat.le_trans (List.countP_mono_left ?_) (exclusive published (path ctx.cgroup) target)
  intro link _ hit
  obtain ⟨scope, _, v, _, found, contains⟩ := selects_iff.mp hit
  exact Bool.and_eq_true_iff.mpr ⟨List.isPrefixOf_iff_prefix.mpr scope,
    List.any_eq_true.mpr ⟨v, List.mem_of_getElem? found, decide_eq_true contains⟩⟩

open ContextTyping SafeCalls.Publication

/-- One link's prepared versions in a common checked program. The
resident slot contracts are shared, but each alternative resolves its
own local function for each slot of each target. -/
structure VersionBindings where
  resources : List Resource
  required : Target → List Root
  resolve : Nat → Target → Nat → Option Nat

variable {q : Program} {tiers : Nat → Option TrustTier} {bindings : VersionBindings}

def checkTarget (q : Program) (tiers : Nat → Option TrustTier) (bindings : VersionBindings)
    (index : Nat) (target : Target) : Bool :=
  !(bindings.required target).isEmpty &&
    checkRoots q tiers (bindings.resolve index target) bindings.resources (bindings.required target)

def checkAlternatives (q : Program) (tiers : Nat → Option TrustTier)
    (bindings : VersionBindings) (link : Link) : Bool :=
  link.versions.zipIdx.all fun (version, i) => version.all (checkTarget q tiers bindings i)

/-- Scanning the prepared versions once is equivalent to checking every
possible selection. A constant selector witnesses each individual version. -/
theorem alternatives_iff (context : Context) :
    checkAlternatives q tiers bindings a = true ↔
      ∀ path run target, selects path run context target a = true →
        checkTarget q tiers bindings (run a.program context - 1) target = true := by
  constructor
  · intro checked path run target chosen
    obtain ⟨_, i, version, index, found, member⟩ := selects_iff.mp chosen
    have hit : (version, i) ∈ a.versions.zipIdx := List.mem_zipIdx_iff_getElem?.mpr found
    have valid := List.all_eq_true.mp checked _ hit
    rw [index, Nat.add_sub_cancel]
    exact List.all_eq_true.mp valid target member
  · intro all
    apply List.all_eq_true.mpr
    rintro ⟨version, i⟩ hit
    apply List.all_eq_true.mpr
    intro target member
    have found := List.mem_zipIdx_iff_getElem?.mp hit
    exact all (fun _ => a.ancestry) (fun _ _ => i + 1) target
      (selects_iff.mpr ⟨List.prefix_rfl, i, version, rfl, found, member⟩)

/-- Replacing the selector cannot expose an unchecked binding. This
requires the same prepared versions, slot resolutions and resident facts. -/
theorem replace_preserves {expected : Option Nat} {next : Nat}
    (ok : replace (some a) expected next = some b) :
    checkAlternatives q tiers bindings b = checkAlternatives q tiers bindings a := by
  obtain ⟨link, same, _, rfl⟩ := replace_iff.mp ok
  cases Option.some.inj same
  rfl

/-- A verified local entry together with its call boundary in the
program that supplied its body. -/
def VerifiedEntry (q : Program) (next : SafeCalls.Boundary) (r : Root) (id : Nat)
    (f : ContextTyping.Function) : Prop :=
  q.functions[id]? = some f ∧ next.member id = some .verified ∧ f.external = false ∧
  Typed q ⟨f.entry, r.before, []⟩ ∧
  ∀ native u, ContextTyping.Execution (ContextTyping.Step q native)
    ⟨f.entry, r.before, []⟩ u →
    ∀ n, q.nodes[u.pc]? = some n →
      ∀ callee resume, n.action = .call callee resume → next.member callee ≠ some .trusted

/-- The selected target has one contributing link. The actual version's
required entry starts verified, and no call at any depth targets trusted
code during a new execution in this snapshot. -/
theorem selected_root {p : Program} {old next : SafeCalls.Boundary}
    (published : Published links) (member : a ∈ links)
    (chosen : selects path run ctx target a = true)
    (checked : check q = true) (clean : violations p old = [])
    (updated : recheck p old q next = [])
    (bound : checkAlternatives q next.member bindings a = true) :
    links.countP (selects path run ctx target) = 1 ∧
    bindings.required target ≠ [] ∧ ∀ r ∈ bindings.required target,
      ∃ id f, bindings.resolve (run a.program ctx - 1) target r.slot = some id ∧
        VerifiedEntry q next r id f := by
  have unique := selected_once published path run ctx target
  have active := List.countP_pos_iff.mpr ⟨a, member, chosen⟩
  have valid := (alternatives_iff ctx).mp bound path run target chosen
  obtain ⟨nonempty, roots⟩ := Bool.and_eq_true_iff.mp valid
  refine ⟨by omega, by simpa using nonempty, ?_⟩
  intro r needed
  obtain ⟨_, id, f, resolved, found, tier, localFn, _, _, typed, safe⟩ :=
    published_root checked clean updated roots needed
  exact ⟨id, f, resolved, found, tier, localFn, typed,
    fun native u exec n atPC => ((safe native u exec).2 n atPC).1⟩

variable {Store Observation : Type} {body : Behavior Store Observation}
    {s started u : RuleSelection.State Context Store}
    {thread root point epoch : Nat} {scope : Scope} {kind : Boundary}
    {cache : Cache Context}

/-- The begin event installs an immutable record of the current
outer choice. A later rule update need not preserve that choice. -/
private theorem begin_choice (wf : RuleSelection.WellFormed s)
    (found : s.caches point = some cache)
    (start : RuleSelection.Step body .live s
      (some (.begin thread root point scope epoch kind)) started) :
    ∃ origin, started.origins root = some origin ∧ origin.choice = s.rule cache.context := by
  cases start
  rename_i selected current _ _ lookup
  have same := Option.some.inj (found.symm.trans lookup)
  subst cache
  exact ⟨⟨selected, point, kind⟩, by simp [put], outer_selection wf lookup current⟩

/-- The provider-to-function correspondence is needed only at the
original outer boundary. Old work may remain queued or resume after
the current rule has changed. Its own provider stays resident and
cannot be retired while the work holds the choice. -/
theorem retained_root {p : Program} {old next : SafeCalls.Boundary}
    {decode : Provider → Entry → Option Nat} {trace} {task : RuleSelection.Task} {place : Nat}
    (published : Published links) (member : a ∈ links)
    (chosen : selects path run cache.context target a = true)
    (checked : check q = true) (clean : violations p old = [])
    (updated : recheck p old q next = [])
    (bound : checkAlternatives q next.member bindings a = true)
    (mapped : ∀ r ∈ bindings.required target,
      ((s.rule cache.context).entries r.slot).bind (fun provider => decode provider r.slot) =
        bindings.resolve (run a.program cache.context - 1) target r.slot)
    (wf : RuleSelection.WellFormed s) (found : s.caches point = some cache)
    (start : RuleSelection.Step body .live s
      (some (.begin thread root point scope epoch kind)) started)
    (history : Replacement.Execution (RuleSelection.Step body .live) started trace u)
    (held : u.queued place = some task ∨ u.active place = some task)
    (lineage : task.origin = root) :
    bindings.required target ≠ [] ∧ ∀ r ∈ bindings.required target,
      ∃ provider id f, RuleSelection.resolve .live u task r.slot = some provider ∧
        u.resident provider ∧ ¬ RuleSelection.Unreferenced u provider ∧
        decode provider r.slot = some id ∧ VerifiedEntry q next r id f := by
  obtain ⟨_, nonempty, roots⟩ := selected_root published member chosen checked clean updated bound
  obtain ⟨origin, recorded, initial⟩ := begin_choice wf found start
  have formed := RuleSelection.preservation wf start
  have retained : task.choice = origin.choice ∧ Resident u.resident origin.choice := by
    rcases held with pending | active
    · exact queued_history_configuration formed history recorded pending lineage
    · exact active_history_configuration formed history recorded active lineage
  refine ⟨nonempty, ?_⟩
  intro r required
  obtain ⟨id, f, resolved, safe⟩ := roots r required
  have key := (mapped r required).trans resolved
  rw [← initial] at key
  cases binding : origin.choice.entries r.slot with
  | none => simp [binding] at key
  | some provider =>
    have live : task.choice.entries r.slot = some provider := by rw [retained.1, binding]
    refine ⟨provider, id, f, live, retained.2 _ _ binding, ?_, by simpa [binding] using key, safe⟩
    rcases held with pending | active
    · exact queued_blocks_retirement pending live
    · exact active_blocks_retirement active live

/- Both alternatives reserve the same table but count as one owner.
A task binding with the same number is a separate kind of target. -/
private def parent : Link := ⟨[1, 2], [[.table 7], [.table 7, .task 9]], 10⟩

example :
    checkOwner ⟨[1, 2, 3], [[.task 9]], 20⟩ [parent] = false ∧
    checkOwner ⟨[1], [[.table 7]], 20⟩ [parent] = false ∧
    checkOwner ⟨[], [[.table 7]], 20⟩ [parent] = false ∧
    checkOwner ⟨[1, 4], [[.table 7]], 20⟩ [parent] = true ∧
    checkOwner ⟨[1, 2], [[.task 7]], 20⟩ [parent] = true := by decide

/- Both versions have an entry, but only the first is verified.
There are no call edges to expose the second version's tier. -/
private def input : ContextTyping.State := ⟨.task, true, false, [], []⟩
private def leaves : Program :=
  ⟨[], [⟨input, input, 0, false, false⟩, ⟨input, input, 1, false, false⟩],
    [⟨0, input, .ret⟩, ⟨1, input, .ret⟩]⟩
private def slots : VersionBindings :=
  ⟨[], fun _ => [⟨0, input, input⟩], fun i _ _ => some i⟩

example :
    let tier := fun i => some (if i == 0 then TrustTier.verified else .trusted)
    check leaves = true ∧
    violations leaves ⟨tier, fun _ => none, fun _ => false⟩ = [] ∧
    checkTarget leaves tier slots 0 (.table 7) = true ∧
    checkAlternatives leaves tier slots parent = false ∧
    checkAlternatives leaves (fun _ => some .verified) slots parent = true ∧
    checkAlternatives leaves (fun _ => some .verified)
      {slots with required := fun _ => []} parent = false := by decide

end Ownership

end Replacement.EBPFOS.Rules
