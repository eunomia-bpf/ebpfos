import Instances.EBPFOS.SafeCalls
import Core.TypedFields

/-! A publication obligation for `void bpf_ebpfos_warn_once(u32 site)`.
A resolved function index identifies the resident operation. Instruction
decoding, binding the original inlined location to the new PC, and supplying
the current image's immutable record facts are separate obligations. -/
namespace Replacement.EBPFOS.SafeCalls.Warnings

open ContextTyping Publication

/-- One running image. The original site identity includes its owner and
inline chain. The mutable once bit is separate from the initial flags. -/
structure Record where
  origin : Nat
  flags : Nat
  size : Nat
  returns : Bool
  message : Bool
  deriving DecidableEq

/-- These facts come from the resident binding for this entry and code
snapshot. Multiple entries can share the same original site. -/
structure Binding where
  slot : Nat
  root : Nat
  owner : Nat
  pc : Nat
  resume : Nat
  context : ContextTyping.State
  deriving DecidableEq

structure Policy where
  target : Nat
  image : Nat → Option Record
  sites : Binding → List (Nat × Nat)

/-- Exactly one original site must match before consulting the operand.
No constant evidence (including an unknown argument) means refusal. -/
def accepts (w : Policy) (key : Binding) (argument : Option Nat) : Bool :=
  match w.sites key, argument with
  | [(origin, expected)], some i =>
    decide (i = expected) && decide (i < 2^32) && decide (w.image i = some ⟨origin, 0x903, 12, true, false⟩)
  | _, _ => false

def Approved (w : Policy) (key : Binding) (argument : Option Nat) : Prop :=
  ∃ origin i, w.sites key = [(origin, i)] ∧ argument = some i ∧ i < 2^32 ∧
    w.image i = some ⟨origin, 0x903, 12, true, false⟩

theorem accepts_iff {w : Policy} {key : Binding} {arg : Option Nat} :
    accepts w key arg = true ↔ Approved w key arg := by
  unfold accepts Approved
  cases w.sites key with
  | nil => simp
  | cons pair tail =>
    obtain ⟨origin, expected⟩ := pair
    cases tail <;> cases arg <;> simp [and_assoc]
    rintro rfl
    rfl

theorem constant_unique {w : Policy} {key : Binding} {a b : Option Nat}
    (left : accepts w key a = true) (right : accepts w key b = true) : a = b := by
  obtain ⟨_, i, x, rfl, _⟩ := accepts_iff.mp left
  obtain ⟨_, j, y, rfl, _⟩ := accepts_iff.mp right
  have eq : i = j := by simpa using congrArg (List.map Prod.snd) (x.symm.trans y)
  rw [eq]

namespace Linked

/-- Complete linked table, with one slot even for a record that did not
resolve to a warning. The upper bound is exclusive. -/
structure Table where
  base : Nat
  limit : Nat
  rows : List (Option Record)
  starts : List (Option Nat)
  stops : List (Option Nat)

/-- Each boundary symbol must have one definition. Keep undefined
occurrences as absent values so they cannot hide a duplicate. -/
def Fits (t : Table) : Prop :=
  t.limit = t.base + 12 * t.rows.length ∧ t.limit < 2^64 ∧ t.rows.length ≤ 2^32 ∧
  t.starts = [some t.base] ∧ t.stops = [some t.limit]

instance (t : Table) : Decidable (Fits t) := by
  unfold Fits
  infer_instance

private def wanted (origin : Nat) : Record := ⟨origin, 0x903, 12, true, false⟩

/-- Number every slot before selecting the eligible records. -/
def indices (t : Table) (origin : Nat) : List Nat :=
  (t.rows.zipIdx.filter fun row => decide (row.1 = some (wanted origin))).map Prod.snd

variable {t : Table} {origin i : Nat}

private theorem hit :
    i ∈ indices t origin ↔ t.rows[i]? = some (some (wanted origin)) := by
  simp only [indices, List.mem_map, List.mem_filter, List.mem_zipIdx_iff_getElem?,
    decide_eq_true_eq]
  constructor
  · rintro ⟨⟨row, j⟩, ⟨found, eq⟩, same⟩
    change row = _ at eq
    change j = i at same
    subst row j
    exact found
  · intro found
    exact ⟨⟨some (wanted origin), i⟩, ⟨found, rfl⟩, rfl⟩

private theorem unique :
    indices t origin = [i] ↔ t.rows[i]? = some (some (wanted origin)) ∧
      ∀ j, t.rows[j]? = some (some (wanted origin)) → j = i := by
  constructor
  · intro one
    refine ⟨hit.mp (by simp [one]), fun j found => ?_⟩
    simpa [one] using hit.mpr found
  · rintro ⟨found, only⟩
    have nodup : (indices t origin).Nodup := by
      unfold indices
      apply List.Nodup.sublist (List.Sublist.map Prod.snd List.filter_sublist)
      rw [List.zipIdx_map_snd]
      exact List.nodup_range'
    have mem := hit.mpr found
    have all : ∀ j ∈ indices t origin, j = i := fun j h => only j (hit.mp h)
    cases eq : indices t origin with
    | nil => simp [eq] at mem
    | cons j tail =>
      rw [eq] at all nodup
      obtain ⟨rfl, rest⟩ := List.forall_mem_cons.mp all
      cases tail with
      | nil => rfl
      | cons k ks =>
        have same := rest k (by simp)
        simp [same] at nodup

/-- Resolve a resident grant for one original inline instance against
the running image. A malformed extent or ambiguous grant supplies no site. -/
def policy (t : Table) (target : Nat) (grants : Binding → List Nat) : Policy where
  target := target
  image := fun i => t.rows[i]?.join
  sites := fun key =>
    if Fits t then
      match grants key with
      | [origin] => (indices t origin).map fun i => (origin, i)
      | _ => []
    else []

variable {target : Nat} {grants : Binding → List Nat} {key : Binding}

/-- The operand cannot disambiguate two records of the same original
site. The whole table must fit the ordinal space. -/
theorem approved_iff :
    Approved (policy t target grants) key (some i) ↔
      Fits t ∧ i < 2^32 ∧ ∃ o, grants key = [o] ∧
        t.rows[i]? = some (some ⟨o, 0x903, 12, true, false⟩) ∧
        ∀ j, t.rows[j]? = some (some ⟨o, 0x903, 12, true, false⟩) → j = i := by
  constructor
  · rintro ⟨o, j, sites, eq, small, _⟩
    have same := Option.some.inj eq
    subst j
    simp only [policy] at sites
    split at sites
    · rename_i extent
      split at sites
      · rename_i orig binding
        obtain ⟨k, one, pair⟩ := List.map_eq_singleton_iff.mp sites
        have idx := (Prod.mk.inj pair).2
        subst k
        exact ⟨extent, small, orig, binding, unique.mp one⟩
      · contradiction
    · contradiction
  · rintro ⟨extent, small, o, binding, found, only⟩
    have one : indices t o = [i] := unique.mpr ⟨found, only⟩
    exact ⟨o, i, by simp only [policy, if_pos extent, binding, one, List.map_cons, List.map_nil],
      rfl, small,
      by simp [policy, found]⟩

/-- Each approved request addresses one complete record. Recovering the
index by subtraction and division uses the full section base. -/
theorem record_address (ok : Approved (policy t target grants) key (some i)) :
    let address := t.base + 12 * i
    t.base ≤ address ∧ address + 12 ≤ t.limit ∧ address < 2^64 ∧
    (address - t.base) % 12 = 0 ∧ (address - t.base) / 12 = i := by
  obtain ⟨⟨extent, limit, _⟩, _, _, _, found, _⟩ := approved_iff.mp ok
  obtain ⟨bound, _⟩ := List.getElem?_eq_some_iff.mp found
  dsimp
  omega

/-- Inserting any nonempty prefix of records makes the old operand
invalid for the same grant, even if the old index is still in bounds. -/
theorem stale_after_prepend (ok : Approved (policy t target grants) key (some i))
    (extra : List (Option Record)) (added : extra ≠ []) (base limit : Nat)
    (starts stops : List (Option Nat)) :
    accepts (policy ⟨base, limit, extra ++ t.rows, starts, stops⟩ target grants) key (some i) = false := by
  obtain ⟨_, _, o, binding, found, _⟩ := approved_iff.mp ok
  apply Bool.eq_false_iff.mpr
  intro accepted
  obtain ⟨_, _, other, newBinding, _, only⟩ := approved_iff.mp (accepts_iff.mp accepted)
  have same : o = other := by simpa using binding.symm.trans newBinding
  subst other
  have moved := only (extra.length + i) (by
    rw [List.getElem?_append_right (by omega), Nat.add_sub_cancel_left]
    exact found)
  exact added (by simpa using (show extra.length = 0 by omega))

end Linked

/-- The direct, registered operation must preserve the resource state.
The ordinary call check separately enforces program permission. -/
def scan (p : Program) (b : Boundary) (w : Policy) (slot root : Nat)
    (arg : Nat → Option Nat) : Bool :=
  p.nodes.zipIdx.all fun (n, pc) =>
    match n.action with
    | .call id resume =>
      if id = w.target then
        !b.indirect pc &&
        (b.resident id).any (fun c => c.registered && !c.blocking) &&
        (p.functions[id]?).any (fun f => f.external && decide (f.before = f.after)) &&
        accepts w ⟨slot, root, n.owner, pc, resume, n.before⟩ (arg pc)
      else true
    | _ => true

variable {p : Program} {b : Boundary} {w : Policy} {slot root : Nat}
  {arg : Nat → Option Nat} {m u : Machine} {n : Node} {resume : Nat}
  {native : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop}

/-- Even before a call returns (or if reporting panics), the reached
instruction has an unambiguous authorization in the actual context. -/
theorem reached (checked : check p = true) (safe : Admitted p b)
    (sites : scan p b w slot root arg = true) (initial : checkResume p b root m = true)
    (start : Located p b m.pc m.stack)
    (sound : NativeSound native)
    (run : ContextTyping.Execution (ContextTyping.Step p native) m u)
    (found : p.nodes[u.pc]? = some n) (call : n.action = .call w.target resume) :
    Approved w ⟨slot, root, n.owner, u.pc, resume, u.state⟩ (arg u.pc) ∧
    b.indirect u.pc = false ∧ b.member w.target = none ∧
    (∃ c, b.resident w.target = some c ∧ c.registered = true ∧
      c.permitted = true ∧ c.blocking = false) ∧
    ∃ f, p.functions[w.target]? = some f ∧ f.external = true ∧
      f.before = u.state ∧ f.after = u.state := by
  have now := resume_preserved checked safe initial sound run
  have actual : u.state = n.before := by
    simpa [found] using (Bool.and_eq_true_iff.mp now).1
  have test := List.all_eq_true.mp sites (n, u.pc) (List.mem_zipIdx_iff_getElem?.mpr found)
  cases fn : p.functions[w.target]? with
  | none => simp [call, fn] at test
  | some f =>
    cases row : b.resident w.target with
    | none => simp [call, row] at test
    | some c =>
      simp [call, fn, row, accepts_iff] at test
      obtain ⟨⟨⟨direct, registered, quiet⟩, ext, same⟩, ok⟩ := test
      obtain ⟨node, lookup, tier, _⟩ := execution_located checked safe start run
      have eq := Option.some.inj (lookup.symm.trans found)
      subst node
      have target := safe found tier call fn
      simp [Target, ext, row, Contract.allowed, registered, direct] at target
      have pre := (call_facts (checked_node checked found) call fn).1
      exact ⟨by rw [actual]; exact ok, direct, target.1,
        ⟨c, rfl, registered, target.2.1, quiet⟩, f, rfl, ext,
        pre.symm.trans actual.symm, same.symm.trans (pre.symm.trans actual.symm)⟩

/-- Serialized reporting uses the image's shared once bit, even for calls
from distinct entries. A panic on the first report has no successor. -/
structure Delivery where
  seen : Nat → Bool
  reported : Bool
  next : Option Nat

def deliver (seen : Nat → Bool) (i resume : Nat) (panic : Bool) : Delivery :=
  if seen i then ⟨seen, false, some resume⟩
  else ⟨put seen i true, true, if panic then none else some resume⟩

theorem shared_once (seen : Nat → Bool) (i resume other : Nat) (panic later : Bool) :
    let d := deliver seen i resume panic
    d.reported = !seen i ∧ (d.next = none ↔ seen i = false ∧ panic = true) ∧
    (∀ j, j ≠ i → d.seen j = seen j) ∧
    deliver d.seen i other later = ⟨d.seen, false, some other⟩ := by
  cases h : seen i <;> cases panic <;> simp [deliver, h, put]
  all_goals intro j ne; simp [ne]

/-- The resident report may update private scalar cells. The list must
cover all writes, including any once and taint storage in the heap. -/
def store (heap : Heap) (writes : List (Address × Nat)) : Heap :=
  writes.foldl (fun h item => put h item.1 item.2) heap

open TypedFields in
theorem report_frame {heap : Heap} {schema : Schema} {live : Nat → Nat → Prop}
    {protectedCell : Address → Prop} {writes : List (Address × Nat)}
    (typed : HeapTyped schema live heap)
    (privateWrites : ∀ x ∈ writes, ¬ protectedCell x.1 ∧ schema x.1 = .scalar) :
    HeapTyped schema live (store heap writes) ∧
    ∀ a, protectedCell a → store heap writes a = heap a := by
  induction writes generalizing heap with
  | nil => exact ⟨typed, fun _ _ => rfl⟩
  | cons x xs ih =>
    obtain ⟨⟨outside, scalar⟩, rest⟩ := List.forall_mem_cons.mp privateWrites
    have updated : HeapTyped schema live (put heap x.1 x.2) := by
      intro a
      by_cases eq : a = x.1
      · rw [eq, scalar]
        trivial
      · simpa [put, eq] using typed a
    obtain ⟨ok, stable⟩ := ih updated rest
    refine ⟨ok, fun a inside => (stable a inside).trans ?_⟩
    have ne : a ≠ x.1 := fun eq => outside (eq ▸ inside)
    simp [put, ne]

/-- Bind the checked slot to its resolved entry. The normal successor
preserves the resource state, caller stack and root admission. The
memory conclusion uses the complete resident write footprint. -/
theorem returning_site {resolve : Nat → Option Nat} {resources : List Resource}
    {required : List Root} {r : Root} {entry : ContextTyping.Function}
    {heap : Heap} {schema : TypedFields.Schema} {live : Nat → Nat → Prop}
    {protectedCell : Address → Prop} {writes : List (Address × Nat)}
    {result : ContextTyping.State} {seen : Nat → Bool} {panic : Bool} {next : Nat} {i : Nat}
    (checked : check p = true) (safe : Admitted p b)
    (roots : checkRoots p b.member resolve resources required = true) (needed : r ∈ required)
    (binding : resolve r.slot = some root) (first : p.functions[root]? = some entry)
    (sites : scan p b w r.slot root arg = true) (sound : NativeSound native)
    (run : ContextTyping.Execution (ContextTyping.Step p native) ⟨entry.entry, r.before, []⟩ u)
    (found : p.nodes[u.pc]? = some n) (call : n.action = .call w.target resume)
    (operand : arg u.pc = some i) (normal : (deliver seen i resume panic).next = some next)
    (returned : ∃ g, p.functions[w.target]? = some g ∧ native g u.state result)
    (typed : TypedFields.HeapTyped schema live heap)
    (privateWrites : ∀ x ∈ writes, ¬ protectedCell x.1 ∧ schema x.1 = .scalar) :
    Approved w ⟨r.slot, root, n.owner, u.pc, resume, u.state⟩ (some i) ∧
    next = resume ∧ result = u.state ∧ b.member w.target = none ∧
    checkResume p b root ⟨next, result, u.stack⟩ = true ∧
    TypedFields.HeapTyped schema live (store heap writes) ∧
    ∀ a, protectedCell a → store heap writes a = heap a := by
  obtain ⟨_, id, f, resolved, lookup, tier, _, _, _, _, initial⟩ :=
    root_start (next := b) checked roots needed
  have eq := Option.some.inj (resolved.symm.trans binding)
  subst id
  have same := Option.some.inj (lookup.symm.trans first)
  subst f
  have start : Located p b entry.entry [] := by
    have valid := List.all_eq_true.mp (Bool.and_eq_true_iff.mp roots).2 r needed
    cases atEntry : p.nodes[entry.entry]? with
    | none => simp [binding, first, atEntry] at valid
    | some node =>
      have owner : node.owner = root := by
        simp [binding, first, atEntry] at valid
        exact valid.2.2
      exact ⟨node, atEntry, owner.symm ▸ tier, trivial⟩
  obtain ⟨approved, _, external, _, fn, callee, ext, pre, post⟩ :=
    reached checked safe sites initial start sound run found call
  have successor : next = resume := by
    cases h : seen i <;> cases panic <;> simp [deliver, h] at normal <;> exact normal.symm
  subst next
  have paused := resume_preserved checked safe initial sound run
  obtain ⟨g, lookup, executed⟩ := returned
  have eq := Option.some.inj (lookup.symm.trans callee)
  subst g
  have step : ContextTyping.Step p native u ⟨resume, result, u.stack⟩ :=
    .nativeCall found call callee ext executed
  rw [operand] at approved
  exact ⟨approved, rfl, (sound _ _ _ ext pre.symm executed).trans post, external,
    resume_preserved checked safe paused sound (.cons step (.nil _)),
    report_frame typed privateWrites⟩

end Replacement.EBPFOS.SafeCalls.Warnings
