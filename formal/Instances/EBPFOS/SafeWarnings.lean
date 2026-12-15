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
private def scanCalls (p : Program) (b : Boundary) (target : Nat)
    (allow : Node → Nat → Nat → Bool) : Bool :=
  p.nodes.zipIdx.all fun (n, pc) =>
    match n.action with
    | .call id resume =>
      if id = target then
        !b.indirect pc &&
        (b.resident id).any (fun c => c.registered && !c.blocking) &&
        (p.functions[id]?).any (fun f => f.external && decide (f.before = f.after)) &&
        allow n pc resume
      else true
    | _ => true

def scan (p : Program) (b : Boundary) (w : Policy) (slot root : Nat)
    (arg : Nat → Option Nat) : Bool :=
  scanCalls p b w.target fun n pc resume =>
    accepts w ⟨slot, root, n.owner, pc, resume, n.before⟩ (arg pc)

variable {p : Program} {b : Boundary} {w : Policy} {slot root : Nat}
  {arg : Nat → Option Nat} {m u : Machine} {n : Node} {resume : Nat}
  {native : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop}

private theorem reachedCall {id : Nat} {allow : Node → Nat → Nat → Bool}
    (checked : check p = true) (safe : Admitted p b)
    (sites : scanCalls p b id allow = true) (initial : checkResume p b root m = true)
    (start : Located p b m.pc m.stack)
    (sound : NativeSound native)
    (run : ContextTyping.Execution (ContextTyping.Step p native) m u)
    (found : p.nodes[u.pc]? = some n) (call : n.action = .call id resume) :
    allow n u.pc resume = true ∧ u.state = n.before ∧
    b.indirect u.pc = false ∧ b.member id = none ∧
    (∃ c, b.resident id = some c ∧ c.registered = true ∧
      c.permitted = true ∧ c.blocking = false) ∧
    ∃ f, p.functions[id]? = some f ∧ f.external = true ∧
      f.before = u.state ∧ f.after = u.state := by
  have now := resume_preserved checked safe initial sound run
  have actual : u.state = n.before := by
    simpa [found] using (Bool.and_eq_true_iff.mp now).1
  have test := List.all_eq_true.mp sites (n, u.pc) (List.mem_zipIdx_iff_getElem?.mpr found)
  cases fn : p.functions[id]? with
  | none => simp [call, fn] at test
  | some f =>
    cases row : b.resident id with
    | none => simp [call, row] at test
    | some c =>
      simp [call, fn, row] at test
      obtain ⟨⟨⟨direct, registered, quiet⟩, ext, same⟩, ok⟩ := test
      obtain ⟨node, lookup, tier, _⟩ := execution_located checked safe start run
      have eq := Option.some.inj (lookup.symm.trans found)
      subst node
      have target := safe found tier call fn
      simp [Target, ext, row, Contract.allowed, registered, direct] at target
      have pre := (call_facts (checked_node checked found) call fn).1
      exact ⟨ok, actual, direct, target.1,
        ⟨c, rfl, registered, target.2.1, quiet⟩, f, rfl, ext,
        pre.symm.trans actual.symm, same.symm.trans (pre.symm.trans actual.symm)⟩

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
  obtain ⟨ok, actual, rest⟩ := reachedCall checked safe sites initial start sound run found call
  exact ⟨by rw [actual]; exact accepts_iff.mp ok, rest⟩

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

namespace Once

/-- The shared 16-bit flags in a single resident image, indexed before
filtering. Histories record completed updates in serialization order.
A mark may originate from any entry using the same record. -/
abbrev Flags := Nat → BitVec 16

inductive Change where
  | mark (index : Nat)
  | clear
  deriving DecidableEq

def update (f : Flags) : Change → Flags
  | .mark i => put f i (f i ||| 4)
  | .clear => fun i => f i &&& ~~~4

def seen (f : Flags) (i : Nat) : Bool := (f i).getLsbD 2

private theorem mask_bit {j : Nat} (small : j < 16) :
    (4 : BitVec 16).getLsbD j = decide (j = 2) := by
  have all : ∀ k : Fin 16, (4 : BitVec 16).getLsbD k.val = decide (k.val = 2) := by decide
  exact all ⟨j, small⟩

private theorem recover (v : BitVec 16) :
    v = if v.getLsbD 2 then (v &&& ~~~4) ||| 4 else v &&& ~~~4 := by
  apply BitVec.eq_of_getLsbD_eq
  intro j small
  by_cases eq : j = 2
  · subst j
    cases bit : v.getLsbD 2 <;> simp [bit, BitVec.getLsbD_not, mask_bit small, small]
  · split <;>
      simp only [BitVec.getLsbD_or, BitVec.getLsbD_and, BitVec.getLsbD_not, mask_bit small] <;>
      simp [eq, small]

/-- Neither operation changes the warning kind, message flags, taint
code or any other bit outside BUGFLAG_DONE, even at unrelated slots. -/
theorem stable (f : Flags) (changes : List Change) (i : Nat) :
    changes.foldl update f i &&& ~~~4 = f i &&& ~~~4 := by
  induction changes generalizing f with
  | nil => rfl
  | cons c cs ih =>
    rw [List.foldl_cons, ih]
    cases c with
    | clear => simp [update, BitVec.and_assoc]
    | mark k =>
      by_cases same : i = k
      · subst k
        simp only [update, put, if_pos rfl]
        apply BitVec.eq_of_getLsbD_eq
        intro j small
        simp only [BitVec.getLsbD_and, BitVec.getLsbD_or, BitVec.getLsbD_not, mask_bit small]
        have bit := mask_bit small
        by_cases eq : j = 2 <;> simp [eq, small] at bit <;> simp [eq, small, bit]
      · simp [update, put, same]

/-- The newest mark of this record or global clear determines whether
reporting is suppressed. Unrelated calls do not shadow an earlier mark. -/
def latest (initial : Bool) (i : Nat) (changes : List Change) : Bool :=
  match changes.reverse.find? (fun c => c == .clear || c == .mark i) with
  | some (.mark _) => true
  | some .clear => false
  | none => initial

theorem seen_history (f : Flags) (changes : List Change) (i : Nat) :
    seen (changes.foldl update f) i = latest (seen f i) i changes := by
  rw [← List.reverse_reverse changes]
  generalize changes.reverse = xs
  induction xs with
  | nil => rfl
  | cons c cs ih =>
    rw [List.reverse_cons, List.foldl_append, List.foldl_cons, List.foldl_nil]
    cases c with
    | clear => simp [latest, update, seen, List.find?_cons, BitVec.getLsbD_not]
    | mark k =>
      by_cases eq : i = k
      · subst k
        simp [latest, seen, update, put, List.find?_cons]
      · have different : (Change.mark k == Change.mark i) = false := by
          simp [Ne.symm eq]
        simpa [update, put, seen, eq, latest, List.find?_cons, different] using ih

/-- The mutable flag view after a report agrees with the abstract
shared once state at every ordinal. A repeated request is idempotent. -/
theorem mark_delivery (f : Flags) (i resume : Nat) (panic : Bool) :
    seen (update f (.mark i)) = (deliver (seen f) i resume panic).seen := by
  funext j
  by_cases eq : j = i
  · subst j
    cases h : seen f i <;> simp [deliver, h, put] <;> simp [update, put, seen]
  · simp [deliver, seen, update, put, eq]
    split <;> simp [put, eq, seen]

/-- Given an eligible linked record, a matching resident flag word
may be fresh or already marked. A first report carries the original
taint code. Panic prevents resumption only on an unsuppressed report. -/
theorem approved_delivery {t : Linked.Table} {i : Nat} {f : Flags}
    (eligible : ∃ o, t.rows[i]? = some (some ⟨o, 0x903, 12, true, false⟩))
    (original : ∀ j r, t.rows[j]? = some (some r) → (f j &&& ~~~4).toNat = r.flags)
    (changes : List Change) (workerNext : Nat) (panic : Bool) :
    let now := changes.foldl update f
    let prior := latest (seen f i) i changes
    let d := deliver (seen now) i workerNext panic
    now i = (if prior then 0x907 else 0x903) ∧
    now i >>> 8 = 9 ∧ d.reported = !prior ∧
    d.next = (if !prior && panic then none else some workerNext) := by
  obtain ⟨o, found⟩ := eligible
  have flags : f i &&& ~~~4 = 0x903 :=
    BitVec.eq_of_toNat_eq (original i _ found)
  have word := recover (changes.foldl update f i)
  rw [stable, flags, ← seen, seen_history] at word
  dsimp only
  rw [word]
  simp only [deliver, seen_history]
  cases latest (seen f i) i changes <;> cases panic <;> simp

end Once

namespace Deferred

/-- A request records the DONE value observed before the bitmap update.
A take is a worker's test-and-clear, successful only on a set bit.
Neither is a change to the resident once flags. -/
inductive Event where
  | request (entry site : Nat) (done : Bool)
  | take (site : Nat)
  deriving DecidableEq

def step (bits : Nat → Bool) : Event → Nat → Bool
  | .request _ i false => put bits i true
  | .request _ _ true => bits
  | .take i => put bits i false

def pending (events : List Event) : Nat → Bool :=
  events.foldl step (fun _ => false)

private theorem bit_iff (events : List Event) (bits : Nat → Bool) (i : Nat) :
    events.foldl step bits i = true ↔
      (bits i = true ∧ Event.take i ∉ events) ∨
      ∃ before entry after, events = before ++ .request entry i false :: after ∧
        Event.take i ∉ after := by
  induction events generalizing bits with
  | nil => simp
  | cons e es ih =>
    rw [List.foldl_cons, ih]
    have split : (∃ before entry after,
        e :: es = before ++ .request entry i false :: after ∧ Event.take i ∉ after) ↔
        ((∃ entry, e = .request entry i false) ∧ Event.take i ∉ es) ∨
        ∃ before entry after, es = before ++ .request entry i false :: after ∧
          Event.take i ∉ after := by
      constructor
      · rintro ⟨before, entry, after, eq, survives⟩
        cases before with
        | nil =>
          obtain ⟨rfl, rfl⟩ := List.cons.inj eq
          exact Or.inl ⟨⟨entry, rfl⟩, survives⟩
        | cons a rest => exact Or.inr ⟨rest, entry, after, (List.cons.inj eq).2, survives⟩
      · rintro (⟨⟨entry, rfl⟩, survives⟩ | ⟨before, entry, after, rfl, survives⟩)
        · exact ⟨[], entry, es, rfl, survives⟩
        · exact ⟨e :: before, entry, after, rfl, survives⟩
    rw [split]
    cases e with
    | take j =>
      by_cases eq : i = j <;> simp [step, put, eq]
    | request entry j done =>
      by_cases eq : i = j <;> cases done <;> simp [step, put, eq, or_assoc]
      · exact fun _ survives => Or.inl survives
      · simp [Ne.symm eq]

/-- Requests for one site coalesce until the next take. An observation
of DONE, a native report or a reset does not cancel a pending request. -/
theorem pending_iff {events : List Event} {i : Nat} :
    pending events i = true ↔
      ∃ before entry after, events = before ++ .request entry i false :: after ∧
        Event.take i ∉ after := by
  simp [pending, bit_iff]

/-- At a successful take, the worker can recover an authorized source
in the history without retaining component memory in the bitmap. This
uses an entry grant, independently of any stronger inline-site check. -/
theorem authorized_take {events : List Event} {i : Nat} {t : Linked.Table}
    {grant : Nat → Nat → Prop}
    (admitted : ∀ entry j done, Event.request entry j done ∈ events →
      grant entry j ∧ j < 2^32 ∧ ∃ o, t.rows[j]? = some (some ⟨o, 0x903, 12, true, false⟩))
    (hit : pending events i = true) :
    (∃ before entry after, events = before ++ .request entry i false :: after ∧
      Event.take i ∉ after ∧ grant entry i) ∧
    i < 2^32 ∧ (∃ o, t.rows[i]? = some (some ⟨o, 0x903, 12, true, false⟩)) ∧
    pending (events ++ [.take i]) i = false := by
  obtain ⟨before, entry, after, eq, survives⟩ := pending_iff.mp hit
  obtain ⟨allowed, small, found⟩ := admitted entry i false (by rw [eq]; simp)
  exact ⟨⟨before, entry, after, eq, survives, allowed⟩, small, found,
    by simp [pending, List.foldl_append, step, put]⟩

/-- Entry numbers denote resolved resident identities, with separate
identities for functions and operations slots. A missing or unsupported
binding at either stage is represented by none. -/
structure Submission where
  program : Program
  boundary : Boundary
  target : Nat
  operand : Nat → Option Nat
  requested : Option Nat
  published : Option Nat

/-- Entry grants allow multiple eligible ordinals per entry. Check the
constant at each instruction, then bind the grant to the actual destination.
Programs without warning calls incur no warning-specific restriction. -/
def validate (t : Linked.Table) (grant : Nat → Nat → Bool) (s : Submission) : Bool :=
  scanCalls s.program s.boundary s.target fun _ pc _ =>
    match s.requested, s.operand pc with
    | some entry, some i =>
      decide (s.published = some entry) && decide (Linked.Fits t) &&
      decide (i < 2^32) && grant entry i &&
      (t.rows[i]?.join).any fun r => decide (r = ⟨r.origin, 0x903, 12, true, false⟩)
    | _, _ => false

/-- The publication and the resolved instruction determine the entry
and constant in the event. Execution and exact decoding are external
obligations. No grant or record test appears in this relation. -/
def Source (s : Submission) (entry i : Nat) : Prop :=
  s.published = some entry ∧ ∃ pc n resume,
    s.program.nodes[pc]? = some n ∧ n.action = .call s.target resume ∧
    s.operand pc = some i

theorem source_grant {t : Linked.Table} {grant : Nat → Nat → Bool}
    {s : Submission} {entry i : Nat}
    (valid : validate t grant s = true) (src : Source s entry i) :
    s.requested = some entry ∧ Linked.Fits t ∧ grant entry i = true ∧
    i < 2^32 ∧ ∃ o, t.rows[i]? = some (some ⟨o, 0x903, 12, true, false⟩) := by
  obtain ⟨published, pc, n, resume, found, call, arg⟩ := src
  have hit := List.all_eq_true.mp valid (n, pc) (List.mem_zipIdx_iff_getElem?.mpr found)
  cases requested : s.requested with
  | none => simp [call, requested] at hit
  | some id =>
    cases row : t.rows[i]? with
    | none => simp [call, requested, arg, row] at hit
    | some item =>
      cases item with
      | none => simp [call, requested, arg, row] at hit
      | some r =>
        simp [call, requested, arg, published, row] at hit
        obtain ⟨_, ⟨⟨⟨eq, layout⟩, small⟩, allowed⟩, shape⟩ := hit
        subst id
        exact ⟨rfl, layout, allowed, small, r.origin, by rw [← shape]⟩

/-- A worker can combine calls from several published versions in one
fixed image. Every successful take has a matching entry grant on a
source after the last take, even if that version is no longer current. -/
theorem published_take {t : Linked.Table} {grant : Nat → Nat → Bool}
    {versions : List Submission} {events : List Event} {i : Nat}
    (valid : versions.all (validate t grant) = true)
    (coverage : ∀ entry j done, Event.request entry j done ∈ events →
      ∃ s ∈ versions, Source s entry j)
    (hit : pending events i = true) :
    (∃ before entry after, events = before ++ .request entry i false :: after ∧
      Event.take i ∉ after ∧ grant entry i = true ∧
      ∃ s ∈ versions, s.requested = some entry ∧ Source s entry i) ∧
    i < 2^32 ∧ (∃ o, t.rows[i]? = some (some ⟨o, 0x903, 12, true, false⟩)) ∧
    pending (events ++ [.take i]) i = false := by
  refine authorized_take (grant := fun entry j => grant entry j = true ∧
    ∃ s ∈ versions, s.requested = some entry ∧ Source s entry j) ?_ hit
  intro entry j done member
  obtain ⟨s, listed, src⟩ := coverage entry j done member
  obtain ⟨eq, _, ok, rest⟩ := source_grant (List.all_eq_true.mp valid s listed) src
  exact ⟨⟨ok, s, listed, eq, src⟩, rest⟩

/-- The cursor is the first unexamined ordinal. At the table size
the worker is idle. A fresh bit incurs a scheduling obligation until
the caller submits the work, possibly after the current pass ends. -/
structure Worker where
  events : List Event
  due : Nat
  queued : Bool
  cursor : Nat

namespace Worker

def request (w : Worker) (entry i : Nat) (done : Bool) : Worker :=
  { w with events := w.events ++ [.request entry i done],
           due := if done || pending w.events i then w.due else w.due + 1 }

def schedule (w : Worker) : Worker :=
  { w with due := w.due - 1, queued := true }

/-- Expand the set-bit iterator into ordinal visits. Only a successful
test-and-clear produces a take. Starting a pass consumes the queued
work item and allows another pass to be scheduled while this one runs. -/
def advance (count : Nat) (w : Worker) : Worker :=
  if w.cursor < count then
    { w with cursor := w.cursor + 1,
             events := if pending w.events w.cursor then w.events ++ [.take w.cursor] else w.events }
  else if w.queued then {w with cursor := 0, queued := false}
  else w

inductive Reachable (count : Nat) : Worker → Prop where
  | initial : Reachable count ⟨[], 0, false, count⟩
  | submit {w entry i done} : Reachable count w → i < count →
      Reachable count (w.request entry i done)
  | wake {w} : Reachable count w → 0 < w.due → Reachable count w.schedule
  | visit {w} : Reachable count w → Reachable count (advance count w)

variable {count i : Nat} {w : Worker}

private theorem advance_bits :
    pending (advance count w).events i = true ↔
      pending w.events i = true ∧ (w.cursor < count → i ≠ w.cursor) := by
  by_cases active : w.cursor < count
  · cases old : pending w.events w.cursor
    · simp only [advance, if_pos active, old, Bool.false_eq_true, if_false,
        true_implies, iff_self_and]
      intro h _ eq
      subst i
      simp [old] at h
    · simp only [advance, if_pos active, old, if_true]
      by_cases eq : i = w.cursor <;> simp [active, eq, pending, List.foldl_append, step, put]
  · cases q : w.queued <;> simp [advance, active, q]

/-- Coalescing cannot strand a bit behind the cursor. If the current
pass cannot reach it, another pass is queued or a caller owes a wake. -/
theorem covered (run : Reachable count w) (hit : pending w.events i = true) :
    i < count ∧ (w.cursor ≤ i ∨ w.queued = true ∨ 0 < w.due) := by
  induction run with
  | initial => simp [pending] at hit
  | @submit w entry j done _ fits ih =>
    have clear : pending (w.request entry j done).events i = true ↔
        pending w.events i = true ∨ (i = j ∧ done = false) := by
      cases done <;> by_cases eq : i = j <;>
        simp [request, pending, List.foldl_append, step, put, eq]
    simp only [request]
    rcases clear.mp hit with old | ⟨rfl, rfl⟩
    · obtain ⟨size, rest⟩ := ih old
      exact ⟨size, rest.imp_right fun h => h.imp_right fun due => by split <;> omega⟩
    · cases prev : pending w.events i with
      | false => exact ⟨fits, .inr (.inr (by simp))⟩
      | true => simpa using ih prev
  | wake _ _ ih => exact ⟨(ih hit).1, .inr (.inl rfl)⟩
  | @visit w _ ih =>
    have old := (advance_bits (count := count) (w := w) (i := i)).mp hit
    obtain ⟨size, rest⟩ := ih old.1
    by_cases active : w.cursor < count
    · simp only [advance, if_pos active]
      rcases rest with cursor | queued | due
      · have := old.2 active
        exact ⟨size, .inl (by omega)⟩
      · exact ⟨size, .inr (.inl queued)⟩
      · exact ⟨size, .inr (.inr due)⟩
    · cases q : w.queued
      · simpa [advance, active, q] using And.intro size rest
      · simp [advance, active, q, size]

/-- One unit per ordinal and one to start a queued pass. -/
def remaining (count : Nat) (w : Worker) : Nat :=
  count - w.cursor + if w.queued then count + 1 else 0

theorem budget (count : Nat) (w : Worker) :
    remaining count w ≤ 2 * count + 1 ∧
    remaining count (advance count w) = remaining count w - 1 := by
  cases q : w.queued <;> by_cases active : w.cursor < count <;>
    simp [remaining, advance, active, q] <;> omega

/-- The successful takes during a stretch of worker progress without
new requests or scheduling submissions. Idle steps are harmless. -/
def takes (count : Nat) (w : Worker) : Nat → List Nat
  | 0 => []
  | fuel + 1 =>
    let rest := takes count (advance count w) fuel
    if w.cursor < count ∧ pending w.events w.cursor then w.cursor :: rest else rest

/-- With every wake submitted, the rest of the current pass and at
most one more pass suffice. Each pending site is taken exactly once,
including when its requests came from different versions. -/
theorem drain (run : Reachable count w) (submitted : w.due = 0)
    {fuel : Nat} (enough : remaining count w ≤ fuel) :
    (takes count w fuel).Nodup ∧
    ∀ i, i ∈ takes count w fuel ↔ pending w.events i = true := by
  induction fuel generalizing w with
  | zero =>
    refine ⟨List.nodup_nil, fun i => ⟨by simp [takes], ?_⟩⟩
    intro hit
    obtain ⟨small, rest⟩ := covered run hit
    cases q : w.queued <;> simp [remaining, q, submitted] at enough rest <;> omega
  | succ fuel ih =>
    have quiet : (advance count w).due = 0 := by
      unfold advance
      split
      · exact submitted
      · split <;> exact submitted
    obtain ⟨unique, exactBits⟩ := ih (.visit run) quiet (by rw [(budget count w).2]; omega)
    simp only [takes]
    split
    · rename_i found
      refine ⟨List.nodup_cons.mpr ⟨?_, unique⟩, fun i => ?_⟩
      · simp [exactBits, advance_bits, found.1]
      · rw [List.mem_cons, exactBits, advance_bits]
        by_cases eq : i = w.cursor <;> simp [eq, found.2]
    · rename_i skip
      refine ⟨unique, fun i => ?_⟩
      rw [exactBits, advance_bits]
      exact ⟨And.left, fun hit => ⟨hit, fun active eq => skip ⟨active, eq ▸ hit⟩⟩⟩

/-- A complete drain of the linked table takes only candidates from
authorized calls. A take may still be suppressed by the shared DONE bit. -/
theorem published_drain {t : Linked.Table} {grant : Nat → Nat → Bool}
    {versions : List Submission} (valid : versions.all (validate t grant) = true)
    (coverage : ∀ entry j done, Event.request entry j done ∈ w.events →
      ∃ s ∈ versions, Source s entry j)
    (run : Reachable t.rows.length w) (submitted : w.due = 0)
    (seen : i ∈ takes t.rows.length w (2 * t.rows.length + 1)) :
    (∃ before entry after, w.events = before ++ .request entry i false :: after ∧
      Event.take i ∉ after ∧ grant entry i = true ∧
      ∃ s ∈ versions, s.requested = some entry ∧ Source s entry i) ∧
    i < 2^32 ∧ ∃ o, t.rows[i]? = some (some ⟨o, 0x903, 12, true, false⟩) := by
  have hit := ((drain run submitted (budget _ _).1).2 i).mp seen
  obtain ⟨source, small, record, _⟩ := published_take valid coverage hit
  exact ⟨source, small, record⟩

end Worker

end Deferred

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

private theorem returnFrom {id : Nat} {allow : Node → Nat → Nat → Bool}
    {resolve : Nat → Option Nat} {resources : List Resource}
    {required : List Root} {r : Root} {entry : ContextTyping.Function}
    {heap : Heap} {schema : TypedFields.Schema} {live : Nat → Nat → Prop}
    {protectedCell : Address → Prop} {writes : List (Address × Nat)}
    {result : ContextTyping.State}
    (checked : check p = true) (safe : Admitted p b)
    (roots : checkRoots p b.member resolve resources required = true) (needed : r ∈ required)
    (binding : resolve r.slot = some root) (first : p.functions[root]? = some entry)
    (sites : scanCalls p b id allow = true) (sound : NativeSound native)
    (run : ContextTyping.Execution (ContextTyping.Step p native) ⟨entry.entry, r.before, []⟩ u)
    (found : p.nodes[u.pc]? = some n) (call : n.action = .call id resume)
    (returned : ∃ g, p.functions[id]? = some g ∧ native g u.state result)
    (typed : TypedFields.HeapTyped schema live heap)
    (privateWrites : ∀ x ∈ writes, ¬ protectedCell x.1 ∧ schema x.1 = .scalar) :
    allow n u.pc resume = true ∧ u.state = n.before ∧ b.indirect u.pc = false ∧
    (∃ c, b.resident id = some c ∧ c.registered = true ∧ c.permitted = true ∧ c.blocking = false) ∧
    result = u.state ∧ b.member id = none ∧
    checkResume p b root ⟨resume, result, u.stack⟩ = true ∧
    TypedFields.HeapTyped schema live (store heap writes) ∧
    ∀ a, protectedCell a → store heap writes a = heap a := by
  obtain ⟨_, index, f, resolved, lookup, tier, _, _, _, _, initial⟩ :=
    root_start (next := b) checked roots needed
  have eq := Option.some.inj (resolved.symm.trans binding)
  subst index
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
  obtain ⟨approved, actual, direct, external, permitted, fn, callee, ext, pre, post⟩ :=
    reachedCall checked safe sites initial start sound run found call
  have paused := resume_preserved checked safe initial sound run
  obtain ⟨g, lookup, executed⟩ := returned
  have eq := Option.some.inj (lookup.symm.trans callee)
  subst g
  have step : ContextTyping.Step p native u ⟨resume, result, u.stack⟩ :=
    .nativeCall found call callee ext executed
  exact ⟨approved, actual, direct, permitted, (sound _ _ _ ext pre.symm executed).trans post, external,
    resume_preserved checked safe paused sound (.cons step (.nil _)),
    report_frame typed privateWrites⟩

/-- Bind the checked slot to its resolved entry. The caller's return is
independent of subsequent reporting. The normal successor preserves
the resource state, caller stack and root admission. The
memory conclusion uses the complete resident write footprint. -/
theorem returning_site {resolve : Nat → Option Nat} {resources : List Resource}
    {required : List Root} {r : Root} {entry : ContextTyping.Function}
    {heap : Heap} {schema : TypedFields.Schema} {live : Nat → Nat → Prop}
    {protectedCell : Address → Prop} {writes : List (Address × Nat)}
    {result : ContextTyping.State} {i : Nat}
    (checked : check p = true) (safe : Admitted p b)
    (roots : checkRoots p b.member resolve resources required = true) (needed : r ∈ required)
    (binding : resolve r.slot = some root) (first : p.functions[root]? = some entry)
    (sites : scan p b w r.slot root arg = true) (sound : NativeSound native)
    (run : ContextTyping.Execution (ContextTyping.Step p native) ⟨entry.entry, r.before, []⟩ u)
    (found : p.nodes[u.pc]? = some n) (call : n.action = .call w.target resume)
    (operand : arg u.pc = some i)
    (returned : ∃ g, p.functions[w.target]? = some g ∧ native g u.state result)
    (typed : TypedFields.HeapTyped schema live heap)
    (privateWrites : ∀ x ∈ writes, ¬ protectedCell x.1 ∧ schema x.1 = .scalar) :
    Approved w ⟨r.slot, root, n.owner, u.pc, resume, u.state⟩ (some i) ∧
    result = u.state ∧ b.member w.target = none ∧
    checkResume p b root ⟨resume, result, u.stack⟩ = true ∧
    TypedFields.HeapTyped schema live (store heap writes) ∧
    ∀ a, protectedCell a → store heap writes a = heap a := by
  obtain ⟨ok, actual, _, _, rest⟩ := returnFrom checked safe roots needed binding first sites
    sound run found call returned typed privateWrites
  refine ⟨?_, rest⟩
  rw [actual, ← operand]
  exact accepts_iff.mp ok

/-- Entry grants need no inline-site identity. The reached instruction
supplies its own constant and a source for the deferred queue. Ordinary
program permission still comes from admission at the verified root. -/
theorem Deferred.returning_request {s : Deferred.Submission} {t : Linked.Table}
    {grant : Nat → Nat → Bool} {resolve : Nat → Option Nat} {resources : List Resource}
    {required : List Root} {r : Root} {entry : ContextTyping.Function}
    {heap : Heap} {schema : TypedFields.Schema} {live : Nat → Nat → Prop}
    {protectedCell : Address → Prop} {writes : List (Address × Nat)}
    {result : ContextTyping.State}
    (checked : check s.program = true) (safe : Admitted s.program s.boundary)
    (roots : checkRoots s.program s.boundary.member resolve resources required = true)
    (needed : r ∈ required) (binding : resolve r.slot = some root)
    (first : s.program.functions[root]? = some entry) (destination : s.published = some r.slot)
    (valid : Deferred.validate t grant s = true) (sound : NativeSound native)
    (run : ContextTyping.Execution (ContextTyping.Step s.program native) ⟨entry.entry, r.before, []⟩ u)
    (found : s.program.nodes[u.pc]? = some n) (call : n.action = .call s.target resume)
    (returned : ∃ g, s.program.functions[s.target]? = some g ∧ native g u.state result)
    (typed : TypedFields.HeapTyped schema live heap)
    (privateWrites : ∀ x ∈ writes, ¬ protectedCell x.1 ∧ schema x.1 = .scalar) :
    (∃ i, s.operand u.pc = some i ∧ Deferred.Source s r.slot i ∧
      s.requested = some r.slot ∧ Linked.Fits t ∧ grant r.slot i = true ∧
      i < 2^32 ∧ ∃ o, t.rows[i]? = some (some ⟨o, 0x903, 12, true, false⟩)) ∧
    s.boundary.indirect u.pc = false ∧
    (∃ c, s.boundary.resident s.target = some c ∧ c.registered = true ∧
      c.permitted = true ∧ c.blocking = false) ∧
    result = u.state ∧ s.boundary.member s.target = none ∧
    checkResume s.program s.boundary root ⟨resume, result, u.stack⟩ = true ∧
    TypedFields.HeapTyped schema live (store heap writes) ∧
    ∀ a, protectedCell a → store heap writes a = heap a := by
  obtain ⟨ok, _, rest⟩ := returnFrom checked safe roots needed binding first valid
    sound run found call returned typed privateWrites
  refine ⟨?_, rest⟩
  cases operand : s.operand u.pc with
  | none => cases s.requested <;> simp [operand] at ok
  | some i =>
    have source : Deferred.Source s r.slot i := ⟨destination, u.pc, n, resume, found, call, operand⟩
    exact ⟨i, rfl, source, Deferred.source_grant valid source⟩

end Replacement.EBPFOS.SafeCalls.Warnings
