import Core.RuleSelection
import Instances.EBPFOS.Leaf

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

/-- In one published snapshot, even arbitrary selection programs
cannot contribute two bindings for the same task address or table. -/
theorem selected_once (published : Published links) (path : Nat → List Nat)
    (run : Nat → Context → Nat) (ctx : Context) (target : Target) :
    links.countP (selects path run ctx target) ≤ 1 := by
  refine Nat.le_trans (List.countP_mono_left ?_) (exclusive published (path ctx.cgroup) target)
  intro link _ hit
  obtain ⟨scope, choice⟩ := Bool.and_eq_true_iff.mp hit
  refine Bool.and_eq_true_iff.mpr ⟨scope, List.any_eq_true.mpr ?_⟩
  cases chosen : run link.program ctx with
  | zero => simp [chosen] at choice
  | succ i =>
    cases version : link.versions[i]? with
    | none => simp [chosen, version] at choice
    | some v =>
      exact ⟨v, List.mem_of_getElem? version, by simpa [chosen, version] using choice⟩

/- Both alternatives reserve the same table but count as one owner.
A task binding with the same number is a separate kind of target. -/
private def parent : Link := ⟨[1, 2], [[.table 7], [.table 7, .task 9]], 10⟩

example :
    checkOwner ⟨[1, 2, 3], [[.task 9]], 20⟩ [parent] = false ∧
    checkOwner ⟨[1], [[.table 7]], 20⟩ [parent] = false ∧
    checkOwner ⟨[], [[.table 7]], 20⟩ [parent] = false ∧
    checkOwner ⟨[1, 4], [[.table 7]], 20⟩ [parent] = true ∧
    checkOwner ⟨[1, 2], [[.task 7]], 20⟩ [parent] = true := by decide

end Ownership

end Replacement.EBPFOS.Rules
