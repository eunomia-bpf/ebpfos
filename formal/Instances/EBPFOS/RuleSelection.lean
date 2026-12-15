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

/-- Two candidates may each pass against the initial snapshot. Once
one publishes, either order admits the other exactly for disjoint
ownership. The first link can be inactive and still reserve a target. -/
theorem competing_attachments (published : Published links)
    (left : checkOwner a links = true) (right : checkOwner b links = true) :
    Published (links ++ [a]) ∧ Published (links ++ [b]) ∧
    checkOwner b (links ++ [a]) = (!conflict a b) ∧
    checkOwner a (links ++ [b]) = (!conflict a b) := by
  have symm : conflict b a = conflict a b := by
    rw [Bool.eq_iff_iff, conflict_iff, conflict_iff]
    exact ⟨fun ⟨p, t, x, y⟩ => ⟨p, t, y, x⟩, fun ⟨p, t, x, y⟩ => ⟨p, t, y, x⟩⟩
  refine ⟨.attach published left, .attach published right, ?_⟩
  simp only [checkOwner] at left right ⊢
  simp [left, right, symm]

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

private theorem selects_cover (hit : selects path run ctx target a = true) :
    covers (path ctx.cgroup) target a = true := by
  obtain ⟨scope, _, v, _, found, contains⟩ := selects_iff.mp hit
  exact Bool.and_eq_true_iff.mpr ⟨List.isPrefixOf_iff_prefix.mpr scope,
    List.any_eq_true.mpr ⟨v, List.mem_of_getElem? found, decide_eq_true contains⟩⟩

/-- In one published snapshot, even arbitrary selection programs
cannot contribute two bindings for the same task address or table. -/
theorem selected_once (published : Published links) (path : Nat → List Nat)
    (run : Nat → Context → Nat) (ctx : Context) (target : Target) :
    links.countP (selects path run ctx target) ≤ 1 := by
  refine Nat.le_trans (List.countP_mono_left ?_) (exclusive published (path ctx.cgroup) target)
  intro link _ hit
  exact selects_cover hit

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

/-- An open link can outlive its membership in the published list.
Keep its position so that other links retain their publication order.
The epoch counts successful updates and individual unlinks without wrap. -/
structure Handle where
  pre : List Link
  link : Link
  post : List Link
  attached : Bool
  epoch : Nat

namespace Handle

def active (h : Handle) : List Link :=
  h.pre ++ if h.attached then h.link :: h.post else h.post

inductive Outcome where
  | installed | stale | detached
  deriving DecidableEq

/-- One serialized attempt, assuming the resources for a successful
replacement are available. A failed comparison leaves the handle intact. -/
def update (h : Handle) (expected : Option Nat) (next : Nat) : Outcome × Handle :=
  match replace (if h.attached then some h.link else none) expected next with
  | some link => (.installed, {h with link, epoch := h.epoch + 1})
  | none => (if h.attached then .stale else .detached, h)

/-- Take the handle's own group offline. Other links on that same
identity are unlinked as well, each advancing the global epoch once. -/
def offline (h : Handle) : Handle :=
  let keep := fun l : Link => l.ancestry != h.link.ancestry
  let removed := fun l : Link => l.ancestry == h.link.ancestry
  { h with
    pre := h.pre.filter keep
    post := h.post.filter keep
    attached := false
    epoch := h.epoch + h.pre.countP removed + h.post.countP removed + h.attached.toNat}

variable {h : Handle}

theorem update_preserves (published : Published h.active) (expected : Option Nat) (next : Nat) :
    let result := h.update expected next
    Published result.2.active ∧
    checkAlternatives q tiers bindings result.2.link = checkAlternatives q tiers bindings h.link ∧
    (result.1 ≠ .installed → result.2 = h) := by
  cases live : h.attached with
  | false => simpa [update, live, replace] using published
  | true =>
    cases ok : replace (some h.link) expected next with
    | none => simpa [update, live, ok] using published
    | some link =>
      have prior : Published (h.pre ++ h.link :: h.post) := by simpa [active, live] using published
      simp only [update, live, if_true, ok]
      exact ⟨by simpa [active, live] using Published.update prior ok,
        replace_preserves ok, fun ne => False.elim (ne rfl)⟩

/-- Explicit rollback unlinks only this handle. An open descriptor
retains the program. Closing it again does not change the epoch. -/
def unlink (h : Handle) : Handle :=
  {h with attached := false, epoch := h.epoch + h.attached.toNat}

theorem unlink_preserves (published : Published h.active) :
    Published h.unlink.active ∧ h.unlink.unlink = h.unlink := by
  refine ⟨?_, rfl⟩
  cases live : h.attached with
  | false => simpa [active, unlink, live] using published
  | true =>
    have prior : Published (h.pre ++ h.link :: h.post) := by simpa [active, live] using published
    exact Published.detach prior

/-- Both orders leave the same active list. Unlink first takes
precedence even over a stale expectation. A successful update first
adds one epoch increment and changes the retained program. -/
theorem unlink_orders (live : h.attached = true) (expected : Option Nat) (next : Nat) :
    let result := h.update expected next
    h.unlink.update expected next = (.detached, h.unlink) ∧
    result.2.unlink.active = h.unlink.active ∧
    if expected = none ∨ expected = some h.link.program then
      result.1 = .installed ∧
      result.2.unlink = { h.unlink with
        link := {h.link with program := next}
        epoch := h.epoch + 2 }
    else result = (.stale, h) := by
  by_cases ok : expected = none ∨ expected = some h.link.program <;>
    simp [update, replace, live, ok, unlink, active]

private theorem count_unlink (live : h.attached = true) (pred : Link → Bool) :
    h.active.countP pred = h.unlink.active.countP pred + (if pred h.link then 1 else 0) := by
  simp [active, unlink, live, List.countP_append, List.countP_cons, Nat.add_assoc]

/-- A replacement may reuse the released reservations and add free
ones. It still cannot claim a neighboring link's target, even when
that link is in the same group and its selector is inactive. -/
theorem rebind_after_unlink (published : Published h.active) (live : h.attached = true) :
    checkOwner a h.unlink.active = true ↔
      ∀ path t, covers path t a = true →
        covers path t h.link = true ∨ h.active.countP (covers path t) = 0 := by
  have prior := exclusive published
  have free := exclusive (unlink_preserves published).1
  have iff : checkOwner a h.unlink.active = true ↔ Exclusive (a :: h.unlink.active) :=
    ⟨fun ok => attach_iff.mpr ⟨free, ok⟩, fun ok => (attach_iff.mp ok).2⟩
  rw [iff]
  constructor
  · intro unique path t hit
    have bound := unique path t
    rw [List.countP_cons, if_pos hit] at bound
    rw [count_unlink live]
    by_cases old : covers path t h.link = true
    · exact .inl old
    · right
      rw [if_neg old]
      omega
  · intro allowed path t
    rw [List.countP_cons]
    split
    · next hit =>
      have bound := prior path t
      rw [count_unlink live] at bound
      rcases allowed path t hit with old | vacant
      · rw [if_pos old] at bound
        exact bound
      · rw [count_unlink live] at vacant
        omega
    · exact free path t

/-- For a target reserved by the old link, no other selector can
supply a binding after rollback. Appending a new link leaves just
its own selection decision for that target. -/
theorem selection_after_unlink (published : Published h.active) (live : h.attached = true)
    (reserved : covers (path ctx.cgroup) target h.link = true) (run : Nat → Context → Nat)
    (fresh : Link) :
    let chosen := selects path run ctx target
    h.unlink.active.countP chosen = 0 ∧
    (h.unlink.active ++ [fresh]).countP chosen = if chosen fresh then 1 else 0 := by
  have bound := exclusive published (path ctx.cgroup) target
  have none : h.unlink.active.countP (covers (path ctx.cgroup) target) = 0 := by
    rw [count_unlink live, if_pos reserved] at bound
    omega
  have zero : h.unlink.active.countP (selects path run ctx target) = 0 :=
    Nat.eq_zero_of_le_zero (Nat.le_trans
      (List.countP_mono_left fun _ _ hit => selects_cover hit) (Nat.le_of_eq none))
  exact ⟨zero, by simp [List.countP_append, List.countP_cons, zero]⟩

theorem offline_effect (h : Handle) :
    h.offline.active = h.active.filter (fun l => l.ancestry != h.link.ancestry) ∧
    h.offline.epoch = h.epoch + h.active.countP (fun l => l.ancestry == h.link.ancestry) := by
  cases live : h.attached <;>
    simp [offline, active, live, List.filter_append, List.countP_append, List.countP_cons] <;>
    omega

theorem offline_preserves (published : Published h.active) (nonempty : h.link.ancestry ≠ []) :
    Published h.offline.active ∧
      (checkOwner a h.offline.active = true ↔
        ∀ other ∈ h.active, conflict a other = true → other.ancestry = h.link.ancestry) := by
  rw [(offline_effect h).1]
  exact ⟨Published.offline published nonempty, rebind_iff⟩

/-- In either serialization order the first distinct program wins.
The second attempt can propose any program, including the original. -/
theorem competing_updates (live : h.attached = true) {first : Nat}
    (changed : first ≠ h.link.program) (second : Nat) :
    let expected := some h.link.program
    let winner := {h with link := {h.link with program := first}, epoch := h.epoch + 1}
    h.update expected first = (.installed, winner) ∧
      winner.update expected second = (.stale, winner) := by
  simp [update, replace, live, Ne.symm changed]

/-- If the update goes first, the detached handle retains its new
program and the epoch has one extra increment. Removal first rejects
the same update. Both orders leave exactly the same published links. -/
theorem removal_orders (live : h.attached = true) (next : Nat) :
    let result := h.update (some h.link.program) next
    result.1 = .installed ∧
    result.2.offline = { h.offline with
      link := {h.link with program := next}
      epoch := h.offline.epoch + 1} ∧
    h.offline.update (some h.link.program) next = (.detached, h.offline) ∧
    result.2.offline.active = h.offline.active := by
  simp [update, replace, offline, active, live, Nat.add_assoc, Nat.add_comm, Nat.add_left_comm]

/-- Serialized operations on one open descriptor, indexed by the number
of installed programs. A failed comparison or detached update is still a
step. Attachments and publications through other handles are excluded. -/
inductive History : Handle → Nat → Handle → Prop where
  | done (h) : History h 0 h
  | update {h u n} (expected : Option Nat) (next : Nat)
      (tail : History (h.update expected next).2 n u) :
      History h ((if (h.update expected next).1 = .installed then 1 else 0) + n) u
  | unlink {h u n} (tail : History h.unlink n u) : History h n u
  | offline {h u n} (nonempty : h.link.ancestry ≠ []) (tail : History h.offline n u) :
      History h n u

variable {u : Handle} {n : Nat}

/-- No subsequent operation on a detached descriptor can install a
program or recover its reservations. Offlining can still remove peers. -/
theorem History.detached (steps : History h n u) (gone : h.attached = false) :
    n = 0 ∧ u.attached = false ∧ u.link = h.link := by
  induction steps with
  | done => exact ⟨rfl, gone, rfl⟩
  | @update h u n expected next _ ih =>
    have failed : h.update expected next = (.detached, h) := by simp [Handle.update, gone, replace]
    rw [failed] at ih
    simpa [failed] using ih gone
  | unlink _ ih => exact ih rfl
  | offline _ _ ih => exact ih rfl

private theorem update_count (h : Handle) (expected : Option Nat) (next : Nat) :
    let result := h.update expected next
    result.2.active.length = h.active.length ∧
      result.2.epoch = h.epoch + (if result.1 = .installed then 1 else 0) := by
  cases live : h.attached with
  | false => simp [update, live, replace]
  | true =>
    by_cases ok : expected = none ∨ expected = some h.link.program <;>
      simp [update, live, replace, ok, active]

private theorem offline_count (h : Handle) :
    h.offline.active.length ≤ h.active.length ∧
    h.offline.epoch + h.offline.active.length = h.epoch + h.active.length := by
  obtain ⟨links, ticks⟩ := offline_effect h
  have partition := List.length_eq_countP_add_countP
    (l := h.active) (fun l => l.ancestry == h.link.ancestry)
  have flip (v : Bool) : decide (¬ v = true) = !v := by cases v <;> rfl
  simp only [flip] at partition
  rw [links, ticks, ← List.countP_eq_length_filter]
  simp only [bne]
  omega

/-- An epoch advances once for every successful replacement and once
for every link actually removed, even across repeated cleanup. -/
theorem History.accounting (steps : History h n u) :
    u.active.length ≤ h.active.length ∧
      u.epoch = h.epoch + n + (h.active.length - u.active.length) := by
  induction steps with
  | done => simp
  | @update h u n expected next _ ih =>
    have counts := update_count h expected next
    dsimp only at counts
    omega
  | @unlink h u n _ ih =>
    have counts : h.unlink.epoch + h.unlink.active.length = h.epoch + h.active.length ∧
        h.unlink.active.length ≤ h.active.length := by
      cases live : h.attached <;> simp [active, Handle.unlink, live] <;> omega
    omega
  | @offline h u n _ _ ih =>
    have counts := offline_count h
    omega

/-- The initial ownership check and prepared alternatives remain
valid at every prefix, including after removal of the scoped group. -/
theorem History.preserves (steps : History h n u) (published : Published h.active) :
    Published u.active ∧
    checkAlternatives q tiers bindings u.link = checkAlternatives q tiers bindings h.link := by
  induction steps with
  | done => exact ⟨published, rfl⟩
  | update expected next _ ih =>
    obtain ⟨valid, same, _⟩ := update_preserves (q := q) (tiers := tiers)
      (bindings := bindings) published expected next
    obtain ⟨final, kept⟩ := ih valid
    exact ⟨final, kept.trans same⟩
  | unlink _ ih => exact ih (unlink_preserves published).1
  | @offline h _ _ nonempty _ ih => exact ih (offline_preserves (a := h.link) published nonempty).1

private theorem offline_same (equal : h.offline.epoch = h.epoch) : h.offline = h := by
  have keep (ls : List Link) (zero : ls.countP (fun l => l.ancestry == h.link.ancestry) = 0) :
      ls.filter (fun l => l.ancestry != h.link.ancestry) = ls := by
    apply List.filter_eq_self.mpr
    intro l mem
    have miss := List.countP_eq_zero.mp zero l mem
    simpa [bne] using miss
  simp only [offline] at equal
  cases live : h.attached with
  | true => simp [live] at equal; omega
  | false =>
    have left : h.pre.countP (fun l => l.ancestry == h.link.ancestry) = 0 := by omega
    have right : h.post.countP (fun l => l.ancestry == h.link.ancestry) = 0 := by omega
    simp [offline, keep _ left, keep _ right, left, right, live]
    cases h
    simp_all

/-- An unchanged epoch certifies the entire handle is unchanged.
Comparing program identities alone would miss a change and restore. -/
theorem History.same_epoch (steps : History h n u) :
    u.epoch = h.epoch ↔ u = h := by
  refine ⟨?_, fun eq => by rw [eq]⟩
  induction steps with
  | done => exact fun _ => rfl
  | @update h u n expected next tail ih =>
    intro equal
    have ticks := tail.accounting
    have count := update_count h expected next
    dsimp only at count
    have unchanged := ih (by omega)
    rw [unchanged]
    cases live : h.attached with
    | false => simp [Handle.update, live, replace]
    | true =>
      by_cases ok : expected = none ∨ expected = some h.link.program
      · simp [Handle.update, live, replace, ok] at ticks
        omega
      · simp [Handle.update, live, replace, ok]
  | @unlink h u n tail ih =>
    intro equal
    have ticks := tail.accounting
    have count : h.unlink.epoch = h.epoch + h.attached.toNat := rfl
    rw [ih (by omega)]
    have gone : h.attached.toNat = 0 := by omega
    cases h with
    | mk pre link post live epoch =>
      cases live <;> simp [Handle.unlink] at gone ⊢
  | @offline h u n _ tail ih =>
    intro equal
    have ticks := tail.accounting
    have count := offline_count h
    exact (ih (by omega)).trans (offline_same (by omega))

/-- A selector cannot contribute outside the link's subtree. This
holds even if the selected version would otherwise supply the target. -/
private theorem outside {l : Link} (miss : ¬ l.ancestry <+: path ctx.cgroup) :
    selects path run ctx target l = false := by
  cases hit : selects path run ctx target l with
  | false => rfl
  | true => exact (miss (selects_iff.mp hit).1).elim

/-- For a fixed task context and selector evaluation, the entire ordered
list of contributing links is unchanged outside the affected subtree.
Group removal can also drop peers on the same group identity. -/
theorem History.outside_scope (steps : History h n u)
    (miss : ¬ h.link.ancestry <+: path ctx.cgroup) :
    u.active.filter (selects path run ctx target) =
      h.active.filter (selects path run ctx target) := by
  induction steps with
  | done => rfl
  | @update h u n expected next _ ih =>
    cases live : h.attached with
    | false =>
      simp only [Handle.update, live, replace] at ih
      exact ih miss
    | true =>
      by_cases ok : expected = none ∨ expected = some h.link.program
      · have changed := outside (l := {h.link with program := next}) (path := path)
          (run := run) (target := target) (ctx := ctx) miss
        simp [Handle.update, live, replace, ok, active, List.filter_append,
          List.filter_cons, changed] at ih
        simpa [active, live, List.filter_append, List.filter_cons, outside miss] using ih miss
      · simp [Handle.update, live, replace, ok] at ih
        exact ih miss
  | @unlink h u n _ ih =>
    rw [ih miss]
    cases live : h.attached <;>
      simp [active, Handle.unlink, live, List.filter_append, List.filter_cons, outside miss]
  | @offline h u n _ _ ih =>
    rw [ih miss, (offline_effect h).1, List.filter_filter]
    apply List.filter_congr
    intro l _
    by_cases same : l.ancestry = h.link.ancestry
    · have denied : ¬ l.ancestry <+: path ctx.cgroup := by rwa [same]
      simp [outside denied]
    · simp [same]

/-- An update confined to one group is invisible to a task in any
disjoint subtree, even if the two links share targets. -/
theorem History.disjoint (steps : History h n u) {sibling : List Nat}
    (left : ¬ h.link.ancestry <+: sibling) (right : ¬ sibling <+: h.link.ancestry)
    (inside : sibling <+: path ctx.cgroup) :
    u.active.filter (selects path run ctx target) =
      h.active.filter (selects path run ctx target) := by
  apply steps.outside_scope
  intro overlap
  exact (List.prefix_or_prefix_of_prefix overlap inside).elim left right

end Handle

namespace Reopen

/-- Successful link information, with the first 64, next 32 and next
32 bits of the union represented by their unsigned values. These words
also exist on entry links, where they have a different meaning. -/
structure Info where
  kind : Nat
  program : Nat
  first : Nat
  second : Nat
  third : Nat

structure Rule where
  epoch : Nat
  versions : Nat
  detached : Bool
  program : Nat
  deriving DecidableEq

/-- The common link header discriminates the union. Entry has tag 15
and kernel rule has tag 16. A failed query supplies no information. -/
def probe : Option Info → Option Rule
  | none => none
  | some i =>
    if i.kind = 16 then some ⟨i.first, i.second, i.third != 0, i.program⟩ else none

inductive Report where
  | rule (row : Rule)
  | entries (members : List (Nat × Nat))
  deriving DecidableEq

/-- Opening probes once. Reporting on a rule queries again. The fallback
assumes successful entry enumeration and takes the arrays from that read.
The fallback alone does not establish that the descriptor is an entry. -/
def reopen (initial later : Option Info) (targets programs : List Nat) : Option Report :=
  if (probe initial).isSome then (probe later).map Report.rule
  else some (.entries (targets.zip programs))

/-- Neither a failed query nor a different union variant can supply a
rule report. All reported fields come from the second observation. -/
theorem rule_iff (initial later : Option Info) (targets programs : List Nat) (row : Rule) :
    reopen initial later targets programs = some (.rule row) ↔
      ∃ a b, initial = some a ∧ later = some b ∧ a.kind = 16 ∧ b.kind = 16 ∧
        row = ⟨b.first, b.second, b.third != 0, b.program⟩ := by
  cases initial with
  | none => simp [reopen, probe]
  | some a =>
    cases later with
    | none => by_cases ha : a.kind = 16 <;> simp [reopen, probe, ha]
    | some b =>
      by_cases ha : a.kind = 16 <;> by_cases hb : b.kind = 16 <;>
        simp [reopen, probe, ha, hb, eq_comm]

/-- For an entry, even a plausible rule payload cannot hide or reorder
any member of a coherent enumeration. -/
theorem entry_members (i : Info) (entry : i.kind = 15) (later : Option Info)
    (members : List (Nat × Nat)) :
    reopen (some i) later (members.map Prod.fst) (members.map Prod.snd) =
      some (.entries members) := by
  have zipped : (members.map Prod.fst).zip (members.map Prod.snd) = members := by
    induction members with
    | nil => rfl
    | cons p ps ih => simp [ih]
  simp [reopen, probe, entry, zipped]

def snapshot (h : Handle) : Info :=
  ⟨16, h.link.program, h.epoch, h.link.versions.length, (!h.attached).toNat⟩

/-- For accurate snapshots before and after a serialized history, the
report includes exactly the epoch increments, even after group removal.
This assumes coherent observations, without proving concurrent reads. -/
theorem history_report {h u : Handle} {n : Nat} (steps : Handle.History h n u)
    (targets programs : List Nat) :
    reopen (some (snapshot h)) (some (snapshot u)) targets programs =
      some (.rule ⟨h.epoch + n + (h.active.length - u.active.length),
        h.link.versions.length, !u.attached, u.link.program⟩) := by
  have versions : u.link.versions = h.link.versions := by
    induction steps with
    | done => rfl
    | @update h u n expected next _ ih =>
      cases live : h.attached <;>
        by_cases ok : expected = none ∨ expected = some h.link.program <;>
        simp [Handle.update, replace, live, ok] at ih <;> exact ih
    | @unlink h _ _ _ ih =>
      cases live : h.attached <;> simpa [Handle.unlink, live] using ih
    | offline _ _ ih => exact ih
  have det : ((!u.attached).toNat != 0) = (!u.attached) := by cases u.attached <;> rfl
  simp [reopen, probe, snapshot, steps.accounting.2, versions, det]

end Reopen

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

/- Removing one group retires both links on that identity, including
a different task binding. The neighboring scope keeps its table.
Reinstalling the original program leaves a matching expectation valid. -/
example :
    let other : Link := ⟨[1, 2], [[.task 8]], 11⟩
    let neighbor : Link := ⟨[1, 3], [[.table 7]], 12⟩
    let h : Handle := ⟨[other], parent, [neighbor], true, 40⟩
    let same := (h.update (some 10) 10).2
    let changed := (same.update (some 10) 13).2
    checkOwner parent [other, neighbor] = true ∧
    changed.link.program = 13 ∧ changed.epoch = 42 ∧
    changed.offline.epoch = 44 ∧ changed.offline.active.map Link.program = [12] ∧
    (changed.offline.update (some 10) 14).1 = .detached ∧
    checkOwner parent changed.offline.active = true := by decide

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
