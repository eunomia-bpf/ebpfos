import Instances.EBPFOS.SafeCalls
import Instances.EBPFOS.FieldWriter

/-! Call-site contracts and B3 authority for certified word accesses.
The verifier supplies a live span for each resolved call node. Only a
trusted, owned base pointing into a resident type carries a write type.
The operator's integer fields are resolved against the fixed base layout. -/
namespace Replacement.EBPFOS.SafeCalls.B3

open ContextTyping

structure Buffer where
  base : BitVec 64
  capacity : Nat
  writable : Bool
  writeType : Option Nat
  deriving DecidableEq

structure Demand where
  minimum : Nat
  write : Bool
  maximum : Nat := 2^64 - 1
  deriving DecidableEq

/-- A nonnull buffer may have length zero. Capacity comes from the
caller, while the scalar maximum is a separate callee precondition. -/
def Meets (a : Buffer) (count : Nat) (d : Demand) : Prop :=
  a.base.toNat ≠ 0 ∧ a.base.toNat + a.capacity ≤ 2^64 ∧
  d.minimum ≤ count ∧ count ≤ a.capacity ∧ count ≤ d.maximum ∧
  (d.write = true → a.writable = true)

instance (a : Buffer) (count : Nat) (d : Demand) : Decidable (Meets a count d) := by
  unfold Meets
  infer_instance

/-- One resolved base and the caller's inclusive bounds on its byte count. -/
structure Span where
  buffer : Buffer
  lo : Nat
  hi : Nat
  deriving DecidableEq

def Span.accepts (s : Span) (d : Demand) : Bool :=
  decide (s.lo ≤ s.hi ∧ d.minimum ≤ s.lo ∧ Meets s.buffer s.hi d)

/-- The endpoints suffice even when successive executions of the same
call site pass different lengths. Inverted bounds cannot pass vacuously. -/
theorem accepts_iff (s : Span) (d : Demand) :
    s.accepts d = true ↔ s.lo ≤ s.hi ∧
      ∀ count, s.lo ≤ count → count ≤ s.hi → Meets s.buffer count d := by
  rw [Span.accepts, decide_eq_true_eq]
  constructor
  · rintro ⟨ordered, minimum, nonnull, extent, _, capacity, maximum, permission⟩
    exact ⟨ordered, fun n low high => ⟨nonnull, extent, Nat.le_trans minimum low,
      Nat.le_trans high capacity, Nat.le_trans high maximum, permission⟩⟩
  · rintro ⟨ordered, all⟩
    exact ⟨ordered, (all s.lo (Nat.le_refl _) ordered).2.2.1,
      all s.hi ordered (Nat.le_refl _)⟩

variable {a : Buffer} {count : Nat} {d : Demand}

/-- An unchanged base and count may be passed on with at most the
permission received by this callee. The caller's spare capacity is hidden. -/
def forward (a : Buffer) (count : Nat) (d : Demand) : Buffer :=
  { a with capacity := count, writable := d.write }

theorem forward_sound {next : Demand} (outer : Meets a count d)
    (inner : Meets (forward a count d) count next) : Meets a count next := by
  obtain ⟨nonnull, extent, _, fits, _, permission⟩ := outer
  obtain ⟨_, _, required, _, maximum, forwarded⟩ := inner
  exact ⟨nonnull, extent, required, fits, maximum, fun h => permission (forwarded h)⟩

/-- A concrete caller proves its own span. An independently checked
relay can use only its entry contract, the original base and the scalar
identity attached to that buffer. Zero denotes a missing identity. -/
inductive Argument where
  | span (s : Span)
  | relay (sizeId countId : Nat) (offset : Int)
  deriving DecidableEq

/-- A replacement must accept the full old length interval without
asking a read-only caller for write permission. -/
def Demand.covers (next old : Demand) : Bool :=
  decide (next.minimum ≤ old.minimum ∧ old.maximum ≤ next.maximum ∧
    (next.write = true → old.write = true))

def Argument.accepts (arg : Argument) (source : Option Demand) (d : Demand) : Bool :=
  match arg with
  | .span s => s.accepts d
  | .relay sizeId countId offset =>
    source.any fun outer => decide (sizeId ≠ 0 ∧ countId = sizeId ∧ offset = 0 ∧
      d.covers outer = true)

/-- Every resolved alternative has its own call node. A forwarding
edge requires contracts at both ends. -/
def checkCalls (p : Program) (demand : Nat → Option Demand)
    (args : Nat → Option Argument) : Bool :=
  p.nodes.zipIdx.all fun (n, pc) =>
    match n.action with
    | .call target _ =>
      match demand target, args pc with
      | none, none => true
      | some d, some arg => arg.accepts (demand n.owner) d
      | _, _ => false
    | _ => true

variable {p : Program} {demand : Nat → Option Demand} {args : Nat → Option Argument}

private theorem checked_arg (checked : checkCalls p demand args = true)
    {pc : Nat} {n : Node} {target resume} (found : p.nodes[pc]? = some n)
    (call : n.action = .call target resume) {arg : Argument} (actual : args pc = some arg) :
    ∃ next, demand target = some next ∧ arg.accepts (demand n.owner) next = true := by
  have member : (n, pc) ∈ p.nodes.zipIdx := List.mem_zipIdx_iff_getElem?.mpr found
  have site := List.all_eq_true.mp checked _ member
  cases dst : demand target with
  | none => simp [call, dst, actual] at site
  | some next => exact ⟨next, rfl, by simpa [call, dst, actual] using site⟩

/-- A finite chain of resolved calls that forward their input. Scalar
identities are local to an edge and can differ between frames. -/
inductive Relays (p : Program) (args : Nat → Option Argument) : Nat → Nat → Prop
  | done {id} : Relays p args id id
  | step {pc n target resume sizeId countId offset last} :
      p.nodes[pc]? = some n → n.action = .call target resume →
      args pc = some (.relay sizeId countId offset) →
      Relays p args target last → Relays p args n.owner last

theorem relay_step (checked : checkCalls p demand args = true)
    {pc : Nat} {n : Node} {target resume sizeId countId offset}
    (found : p.nodes[pc]? = some n) (call : n.action = .call target resume)
    (actual : args pc = some (.relay sizeId countId offset))
    (entry : demand n.owner = some d) :
    sizeId ≠ 0 ∧ countId = sizeId ∧ offset = 0 ∧
    ∃ next, demand target = some next ∧ (next.write = true → d.write = true) ∧
      ∀ buf len, Meets buf len d → Meets (forward buf len d) len next := by
  obtain ⟨next, dst, ok⟩ := checked_arg checked found call actual
  simp only [Argument.accepts, entry, Option.any_some, decide_eq_true_eq, Demand.covers] at ok
  obtain ⟨known, same, base, lo, hi, permission⟩ := ok
  refine ⟨known, same, base, next, dst, permission, ?_⟩
  rintro buf len ⟨nonnull, extent, minimum, fits, maximum, _⟩
  exact ⟨nonnull, Nat.le_trans (Nat.add_le_add_left fits _) extent, Nat.le_trans lo minimum,
    Nat.le_refl _, Nat.le_trans maximum hi, permission⟩

/-- Every downstream demand holds on the original buffer. No chain
can turn a read-only entry into a writable one. -/
theorem relay_path (checked : checkCalls p demand args = true)
    {first last} (path : Relays p args first last) (entry : demand first = some d) :
    ∃ final, demand last = some final ∧ (final.write = true → d.write = true) ∧
      ∀ buf len, Meets buf len d → Meets buf len final := by
  induction path generalizing d with
  | done => exact ⟨d, entry, id, fun _ _ h => h⟩
  | step found call actual _ ih =>
    obtain ⟨_, _, _, next, dst, permission, pass⟩ := relay_step checked found call actual entry
    obtain ⟨final, out, write, rest⟩ := ih dst
    exact ⟨final, out, fun h => permission (write h),
      fun buf len h => forward_sound h (rest _ len (pass buf len h))⟩

theorem site_meets (checked : checkCalls p demand args = true) {pc : Nat} {n : Node}
    {target resume} (found : p.nodes[pc]? = some n) (call : n.action = .call target resume)
    {s : Span} (actual : args pc = some (.span s)) {last} (path : Relays p args target last) :
    ∃ final, demand last = some final ∧ s.lo ≤ s.hi ∧
      ∀ len, s.lo ≤ len → len ≤ s.hi → Meets s.buffer len final := by
  obtain ⟨outer, entry, ok⟩ := checked_arg checked found call actual
  obtain ⟨ordered, all⟩ := (accepts_iff s outer).mp ok
  obtain ⟨final, out, _, pass⟩ := relay_path checked path entry
  exact ⟨final, out, ordered, fun len l h => pass _ len (all len l h)⟩

/-- Resolve the initial call and discharge the last callee's demand for
every possible count at this instruction, without a native postcondition. -/
theorem reached_site {b : Boundary} {m u : Machine}
    {native : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop}
    (checked : check p = true) (safe : Admitted p b) (here : Located p b m.pc m.stack)
    (sites : checkCalls p demand args = true)
    (run : ContextTyping.Execution (ContextTyping.Step p native) m u)
    {n : Node} {target resume} (found : p.nodes[u.pc]? = some n)
    (call : n.action = .call target resume)
    {s : Span} (actual : args u.pc = some (.span s))
    {last} (path : Relays p args target last) :
    ∃ f final, p.functions[target]? = some f ∧ Target p b u.pc target f ∧
      demand last = some final ∧ s.lo ≤ s.hi ∧
      ∀ len, s.lo ≤ len → len ≤ s.hi → Meets s.buffer len final := by
  obtain ⟨f, fn, allowed, _⟩ := calls_resolve checked safe here run found call
  obtain ⟨final, facts⟩ := site_meets sites found call actual path
  exact ⟨f, final, fn, allowed, facts⟩

/-- A branch represents one indirect call through a resolved method
slot. Each arm must use the same argument and continuation. -/
def Arm (p : Program) (b : Boundary) (args : Nat → Option Argument)
    (arg : Argument) (resume pc target : Nat) : Prop :=
  b.indirect pc = true ∧ args pc = some arg ∧
    ∃ n, p.nodes[pc]? = some n ∧ n.action = .call target resume

private def matchesArm (p : Program) (b : Boundary) (args : Nat → Option Argument)
    (arg : Argument) (resume pc target : Nat) : Bool :=
  b.indirect pc && decide (args pc = some arg) && (p.nodes[pc]?).any fun n =>
    match n.action with
    | .call id next => id == target && next == resume
    | _ => false

/-- Targets come from the resident slot resolution, independently of
the component's branch. Order and repeated targets do not matter. -/
def checkDispatch (p : Program) (b : Boundary) (args : Nat → Option Argument)
    (arg : Argument) (resume : Nat) (arms targets : List Nat) : Bool :=
  let hit := matchesArm p b args arg resume
  !targets.isEmpty && (arms.all fun pc => targets.any (hit pc)) &&
    targets.all fun id => arms.any fun pc => hit pc id

variable {arms targets : List Nat} {resume : Nat} {b : Boundary}

theorem dispatch_iff {arg : Argument} :
    checkDispatch p b args arg resume arms targets = true ↔
      targets ≠ [] ∧
      (∀ pc ∈ arms, ∃ id ∈ targets, Arm p b args arg resume pc id) ∧
      ∀ id ∈ targets, ∃ pc ∈ arms, Arm p b args arg resume pc id := by
  have hit (pc id : Nat) :
      matchesArm p b args arg resume pc id = true ↔ Arm p b args arg resume pc id := by
    cases h : p.nodes[pc]? with
    | none => simp [matchesArm, Arm, h]
    | some n => cases act : n.action <;> simp [matchesArm, Arm, h, act, and_assoc]
  simp [checkDispatch, List.all_eq_true, List.any_eq_true, hit, and_assoc]

/-- One argument must satisfy all methods. The lower and upper limits
can come from different methods, as can the need for a writable view. -/
def Demand.combine (d e : Demand) : Demand :=
  ⟨max d.minimum e.minimum, d.write || e.write, min d.maximum e.maximum⟩

/-- A missing contract invalidates the entire slot. In particular,
there is no default demand for an unresolved or empty slot. -/
def slotDemand (demand : Nat → Option Demand) : List Nat → Option Demand
  | [] => none
  | [id] => demand id
  | id :: next :: rest => do
    let d ← demand id
    let e ← slotDemand demand (next :: rest)
    return d.combine e

private theorem slot_all (ok : Demand → Prop)
    (both : ∀ d e, ok (d.combine e) ↔ ok d ∧ ok e) (ids : List Nat) :
    (∃ d, slotDemand demand ids = some d ∧ ok d) ↔
      ids ≠ [] ∧ ∀ id ∈ ids, ∃ d, demand id = some d ∧ ok d := by
  induction ids with
  | nil => simp [slotDemand]
  | cons i rest ih =>
    cases rest with
    | nil => simp [slotDemand]
    | cons j tail =>
      have step : (∃ d, slotDemand demand (i :: j :: tail) = some d ∧ ok d) ↔
          (∃ d, demand i = some d ∧ ok d) ∧
          (∃ d, slotDemand demand (j :: tail) = some d ∧ ok d) := by
        rw [slotDemand]
        cases demand i <;> cases slotDemand demand (j :: tail) <;> simp [both]
      rw [step, ih]
      simp

private theorem combine_meets (d e : Demand) :
    Meets a count (d.combine e) ↔ Meets a count d ∧ Meets a count e := by
  simp only [Demand.combine, Meets, Bool.or_eq_true, or_imp]
  constructor
  · rintro ⟨base, extent, lo, fits, hi, left, right⟩
    exact ⟨⟨base, extent, by omega, fits, by omega, left⟩,
           ⟨base, extent, by omega, fits, by omega, right⟩⟩
  · rintro ⟨⟨base, extent, lo, fits, hi, left⟩, _, _, lo', _, hi', right⟩
    exact ⟨base, extent, by omega, fits, by omega, left, right⟩

theorem slot_meets_iff :
    (∃ d, slotDemand demand targets = some d ∧ Meets a count d) ↔
      targets ≠ [] ∧ ∀ id ∈ targets, ∃ d, demand id = some d ∧ Meets a count d :=
  slot_all (Meets a count) combine_meets targets

/-- Summarizing the slot is exact for the caller's entire span or for
an independent forwarding contract, including the count identity. -/
theorem slot_accepts_iff {arg : Argument} {source : Option Demand} :
    (∃ d, slotDemand demand targets = some d ∧ arg.accepts source d = true) ↔
      targets ≠ [] ∧ ∀ id ∈ targets, ∃ d, demand id = some d ∧ arg.accepts source d = true := by
  apply slot_all (fun d => arg.accepts source d = true)
  intro d e
  cases arg with
  | span s =>
    simp only [Argument.accepts, accepts_iff, combine_meets]
    constructor
    · rintro ⟨ordered, all⟩
      exact ⟨⟨ordered, fun n lo hi => (all n lo hi).1⟩,
             ⟨ordered, fun n lo hi => (all n lo hi).2⟩⟩
    · rintro ⟨⟨ordered, left⟩, _, right⟩
      exact ⟨ordered, fun n lo hi => ⟨left n lo hi, right n lo hi⟩⟩
  | relay =>
    cases source with
    | none => simp [Argument.accepts]
    | some outer =>
      simp only [Argument.accepts, Option.any_some, decide_eq_true_eq,
        Demand.combine, Demand.covers, Bool.or_eq_true, or_imp]
      constructor
      · rintro ⟨known, same, base, lo, hi, left, right⟩
        exact ⟨⟨known, same, base, by omega, by omega, left⟩,
               ⟨known, same, base, by omega, by omega, right⟩⟩
      · rintro ⟨⟨known, same, base, lo, hi, left⟩, _, _, _, lo', hi', right⟩
        exact ⟨known, same, base, by omega, by omega, left, right⟩

/-- A single relay of the old contract tests necessity, even when
the callers seen so far use only a strict subinterval. -/
theorem covers_iff {next : Demand} :
    next.covers d = true ↔
      ∀ arg : Argument, ∀ source, arg.accepts source d = true →
        arg.accepts source next = true := by
  rw [Demand.covers, decide_eq_true_eq]
  constructor
  · rintro ⟨lo, hi, write⟩ arg source accepted
    cases arg with
    | span s =>
      obtain ⟨ordered, all⟩ := (accepts_iff s d).mp accepted
      refine (accepts_iff s next).mpr ⟨ordered, ?_⟩
      intro n low high
      obtain ⟨base, extent, minimum, fits, maximum, permission⟩ := all n low high
      exact ⟨base, extent, Nat.le_trans lo minimum, fits, Nat.le_trans maximum hi, permission ∘ write⟩
    | relay =>
      cases source with
      | none => simp [Argument.accepts] at accepted
      | some outer =>
        simp only [Argument.accepts, Option.any_some, decide_eq_true_eq, Demand.covers] at accepted ⊢
        obtain ⟨known, same, base, minimum, maximum, permission⟩ := accepted
        exact ⟨known, same, base, Nat.le_trans lo minimum, Nat.le_trans maximum hi, permission ∘ write⟩
  · intro all
    have pass := all (.relay 1 1 0) (some d) (by simp [Argument.accepts, Demand.covers])
    simp only [Argument.accepts, Option.any_some, decide_eq_true_eq, Demand.covers] at pass
    exact pass.2.2.2

/-- The old slot summary is fixed. The replacement may change both
the target list and the contracts of the methods it retains. -/
def checkReplacement (old : Demand) (demand : Nat → Option Demand)
    (targets : List Nat) : Bool :=
  (slotDemand demand targets).any fun next => next.covers old

theorem replacement_iff :
    checkReplacement d demand targets = true ↔
      ∀ arg : Argument, ∀ source, arg.accepts source d = true →
        targets ≠ [] ∧ ∀ id ∈ targets, ∃ next, demand id = some next ∧
          arg.accepts source next = true := by
  simp only [← slot_accepts_iff]
  cases summary : slotDemand demand targets with
  | none =>
    have relay : (Argument.relay 1 1 0).accepts (some d) d = true := by
      simp [Argument.accepts, Demand.covers]
    constructor
    · simp [checkReplacement, summary]
    · intro all
      obtain ⟨_, impossible, _⟩ := all _ _ relay
      cases impossible
  | some next => simp [checkReplacement, summary, covers_iff]

/-- On a buffer realizing the old maximum and offering exactly the
old permission, both endpoints suffice to test every new method.
Extra permission could mask a newly writable target. -/
theorem replacement_endpoints (fits : Meets a d.maximum d) (rights : a.writable = d.write) :
    checkReplacement d demand targets = true ↔
      targets ≠ [] ∧ ∀ id ∈ targets, ∃ next, demand id = some next ∧
        Meets a d.minimum next ∧ Meets a d.maximum next := by
  have ordered := fits.2.2.1
  rw [replacement_iff]
  constructor
  · intro keep
    have accepted : (Span.mk a d.minimum d.maximum).accepts d = true := by
      rw [Span.accepts, decide_eq_true_eq]
      exact ⟨ordered, Nat.le_refl _, fits⟩
    obtain ⟨nonempty, all⟩ := keep (.span ⟨a, d.minimum, d.maximum⟩) none accepted
    refine ⟨nonempty, ?_⟩
    intro id member
    obtain ⟨next, found, ok⟩ := all id member
    have pass := ((accepts_iff ⟨a, d.minimum, d.maximum⟩ next).mp ok).2
    exact ⟨next, found, pass _ (Nat.le_refl _) ordered, pass _ ordered (Nat.le_refl _)⟩
  · rintro ⟨nonempty, all⟩ arg source accepted
    refine ⟨nonempty, ?_⟩
    intro id member
    obtain ⟨next, found, low, _, _, _, _, high, write⟩ := all id member
    have covers : next.covers d = true := by
      rw [Demand.covers, decide_eq_true_eq]
      exact ⟨low.2.2.1, high, fun h => rights.symm.trans (write h)⟩
    exact ⟨next, found, covers_iff.mp covers arg source accepted⟩

private theorem replacement_targets :
    checkReplacement d demand targets = true ↔
      targets ≠ [] ∧ ∀ id ∈ targets, (demand id).any (fun next => next.covers d) = true := by
  rw [replacement_iff]
  constructor
  · intro keep
    obtain ⟨nonempty, all⟩ := keep (.relay 1 1 0) (some d) (by simp [Argument.accepts, Demand.covers])
    refine ⟨nonempty, ?_⟩
    intro id member
    obtain ⟨next, known, ok⟩ := all id member
    simp only [Argument.accepts, Option.any_some, decide_eq_true_eq] at ok
    rw [known]
    exact ok.2.2.2
  · rintro ⟨nonempty, all⟩ arg source accepted
    refine ⟨nonempty, ?_⟩
    intro id member
    have pass := all id member
    cases known : demand id with
    | none => simp [known] at pass
    | some next =>
      rw [known] at pass
      exact ⟨next, rfl, covers_iff.mp pass arg source accepted⟩

/-- Reuse an old method's result only while its identity and entire
contract match. A newly added method needs a check even if its old
declaration was already present elsewhere in the program. -/
def recheckSlot (old : Demand) (previous : Nat → Option Demand) (prior : List Nat)
    (demand : Nat → Option Demand) (targets : List Nat) : Bool :=
  !targets.isEmpty && targets.all fun id =>
    (decide (id ∈ prior) && decide (demand id = previous id)) ||
    (demand id).any fun next => next.covers old

theorem recheckSlot_eq {previous : Nat → Option Demand} {prior : List Nat}
    (summary : slotDemand previous prior = some d) :
    recheckSlot d previous prior demand targets = checkReplacement d demand targets := by
  have old : checkReplacement d previous prior = true := by
    simp [checkReplacement, summary, Demand.covers]
  have reuse := (replacement_targets.mp old).2
  rw [Bool.eq_iff_iff, replacement_targets]
  simp only [recheckSlot, Bool.and_eq_true, Bool.or_eq_true, decide_eq_true_eq,
    List.all_eq_true, Bool.not_eq_true', List.isEmpty_eq_false_iff]
  constructor
  · rintro ⟨nonempty, all⟩
    refine ⟨nonempty, ?_⟩
    intro id member
    rcases all id member with ⟨was, same⟩ | checked
    · rw [same]
      exact reuse id was
    · exact checked
  · rintro ⟨nonempty, all⟩
    exact ⟨nonempty, fun id member => .inr (all id member)⟩

private theorem arm_owner (checked : check p = true) {pc arm : Nat} {n node : Node}
    (found : p.nodes[pc]? = some n) (branch : n.action = .branch arms)
    (edge : arm ∈ arms) (atPC : p.nodes[arm]? = some node) : node.owner = n.owner := by
  obtain ⟨_, _, ok⟩ := node_action (checked_node checked found)
  have all := (Bool.and_eq_true_iff.mp (by simpa only [branch] using ok)).2
  have cont := List.all_eq_true.mp all _ edge
  simp [continues, atPC] at cont
  exact cont.1

/-- Recover the common contract from independently checked call nodes.
The enclosing function owns every arm, even if its targets differ. -/
theorem checked_slot (checked : check p = true) (sites : checkCalls p demand args = true)
    {pc : Nat} {n : Node} (found : p.nodes[pc]? = some n) (branch : n.action = .branch arms)
    {arg : Argument} (slot : checkDispatch p b args arg resume arms targets = true) :
    ∃ d, slotDemand demand targets = some d ∧ arg.accepts (demand n.owner) d = true := by
  obtain ⟨nonempty, _, cover⟩ := dispatch_iff.mp slot
  refine slot_accepts_iff.mpr ⟨nonempty, ?_⟩
  intro id member
  obtain ⟨arm, edge, _, actual, node, atPC, call⟩ := cover id member
  have owner := arm_owner checked found branch edge atPC
  rw [← owner]
  exact checked_arg sites atPC call actual

/-- For an ordered caller interval, every refusal has a witness at a
real call arm. Either the method lacks a contract or one of the two
endpoints already violates it. No search over intermediate lengths is needed. -/
theorem rejected_slot_iff {s : Span} (ordered : s.lo ≤ s.hi)
    (slot : checkDispatch p b args (.span s) resume arms targets = true) :
    (¬ ∃ d, slotDemand demand targets = some d ∧ s.accepts d = true) ↔
      ∃ id ∈ targets, ∃ pc ∈ arms, Arm p b args (.span s) resume pc id ∧
        (demand id = none ∨ ∃ d, demand id = some d ∧
          (¬ Meets s.buffer s.lo d ∨ ¬ Meets s.buffer s.hi d)) := by
  obtain ⟨nonempty, _, cover⟩ := dispatch_iff.mp slot
  have summary := slot_accepts_iff (demand := demand) (targets := targets)
    (arg := .span s) (source := none)
  simp only [Argument.accepts] at summary
  rw [summary]
  constructor
  · intro denied
    apply Classical.byContradiction
    intro absent
    apply denied
    refine ⟨nonempty, ?_⟩
    intro id member
    obtain ⟨pc, edge, arm⟩ := cover id member
    cases known : demand id with
    | none => exact False.elim (absent ⟨id, member, pc, edge, arm, .inl known⟩)
    | some d =>
      have lo : Meets s.buffer s.lo d := by
        apply Classical.byContradiction
        intro h
        exact absent ⟨id, member, pc, edge, arm, .inr ⟨d, known, .inl h⟩⟩
      have hi : Meets s.buffer s.hi d := by
        apply Classical.byContradiction
        intro h
        exact absent ⟨id, member, pc, edge, arm, .inr ⟨d, known, .inr h⟩⟩
      refine ⟨d, rfl, ?_⟩
      rw [Span.accepts, decide_eq_true_eq]
      exact ⟨ordered, lo.2.2.1, hi⟩
  · rintro ⟨id, member, _, _, _, reason⟩ ⟨_, all⟩
    obtain ⟨d, known, ok⟩ := all id member
    have pass := (accepts_iff s d).mp ok |>.2
    rcases reason with missing | ⟨other, lookup, bad⟩
    · simp [known] at missing
    · have same := Option.some.inj (known.symm.trans lookup)
      subst other
      exact bad.elim (fun h => h (pass s.lo (Nat.le_refl _) ordered))
        (fun h => h (pass s.hi ordered (Nat.le_refl _)))

private theorem reached_arm {m u : Machine}
    {native : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop}
    (checked : check p = true) (safe : Admitted p b) (here : Located p b m.pc m.stack)
    (run : ContextTyping.Execution (ContextTyping.Step p native) m u)
    {n : Node} (found : p.nodes[u.pc]? = some n) (branch : n.action = .branch arms)
    {arg : Argument} (slot : checkDispatch p b args arg resume arms targets = true)
    {target} (member : target ∈ targets) :
    ∃ pc ∈ arms, Arm p b args arg resume pc target ∧
      ∃ f, p.functions[target]? = some f ∧ Target p b pc target f := by
  obtain ⟨pc, edge, arm⟩ := (dispatch_iff.mp slot).2.2 target member
  obtain ⟨node, atPC, call⟩ := arm.2.2
  have step : ContextTyping.Execution (ContextTyping.Step p native) u
      ⟨pc, u.state, u.stack⟩ := .cons (.branch found branch edge) (.nil _)
  obtain ⟨f, fn, allowed, _⟩ :=
    calls_resolve checked safe (execution_located checked safe here run) step atPC call
  exact ⟨pc, edge, arm, f, fn, allowed⟩

/-- Reaching the dispatch suffices to check any resident alternative,
even one not taken in a particular run. Its exact target is admitted
and the original count interval meets every forwarded demand. -/
theorem reached_method {m u : Machine}
    {native : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop}
    (checked : check p = true) (safe : Admitted p b) (here : Located p b m.pc m.stack)
    (sites : checkCalls p demand args = true)
    (run : ContextTyping.Execution (ContextTyping.Step p native) m u)
    {n : Node} (found : p.nodes[u.pc]? = some n) (branch : n.action = .branch arms)
    {s : Span} (slot : checkDispatch p b args (.span s) resume arms targets = true)
    {target last} (member : target ∈ targets) (path : Relays p args target last) :
    ∃ pc ∈ arms, Arm p b args (.span s) resume pc target ∧
      ∃ f final, p.functions[target]? = some f ∧ Target p b pc target f ∧
        demand last = some final ∧ s.lo ≤ s.hi ∧
        ∀ len, s.lo ≤ len → len ≤ s.hi → Meets s.buffer len final := by
  obtain ⟨pc, edge, arm, f, fn, allowed⟩ :=
    reached_arm checked safe here run found branch slot member
  obtain ⟨node, atPC, call⟩ := arm.2.2
  obtain ⟨final, facts⟩ := site_meets sites atPC call arm.2.1 path
  exact ⟨pc, edge, arm, f, final, fn, allowed, facts⟩

/-- A dispatch that forwards the enclosing function's input must use
that function's contract. Every method preserves the count identity
and base. Subsequent relays see only the forwarded bytes and rights. -/
theorem reached_relay {m u : Machine}
    {native : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop}
    (checked : check p = true) (safe : Admitted p b) (here : Located p b m.pc m.stack)
    (sites : checkCalls p demand args = true)
    (run : ContextTyping.Execution (ContextTyping.Step p native) m u)
    {n : Node} (found : p.nodes[u.pc]? = some n) (branch : n.action = .branch arms)
    {sizeId countId offset}
    (slot : checkDispatch p b args (.relay sizeId countId offset) resume arms targets = true)
    {target last} (member : target ∈ targets) (path : Relays p args target last) :
    sizeId ≠ 0 ∧ countId = sizeId ∧ offset = 0 ∧
    ∃ pc ∈ arms, Arm p b args (.relay sizeId countId offset) resume pc target ∧
      ∃ f outer final,
      p.functions[target]? = some f ∧ Target p b pc target f ∧
      demand n.owner = some outer ∧ demand last = some final ∧
      (final.write = true → outer.write = true) ∧
      ∀ buf len, Meets buf len outer → Meets (forward buf len outer) len final := by
  obtain ⟨pc, edge, arm, f, fn, allowed⟩ :=
    reached_arm checked safe here run found branch slot member
  obtain ⟨node, atPC, call⟩ := arm.2.2
  have owner := arm_owner checked found branch edge atPC
  cases entry : demand node.owner with
  | none =>
    obtain ⟨_, _, required⟩ := checked_arg sites atPC call arm.2.1
    simp [Argument.accepts, entry] at required
  | some outer =>
    obtain ⟨known, same, base, next, dst, permission, pass⟩ :=
      relay_step sites atPC call arm.2.1 entry
    obtain ⟨final, out, write, rest⟩ := relay_path sites path dst
    exact ⟨known, same, base, pc, edge, arm, f, outer, final, fn, allowed, owner ▸ entry, out,
      fun h => permission (write h), fun buf len h => rest _ len (pass buf len h)⟩

structure Field where
  typeId : Nat
  offset : Nat
  size : Nat
  deriving DecidableEq

/-- The component requests an exact field for one subprogram. Requests
never populate the operator's grant table. -/
def writeAllowed (grants : List Field) (requests : List (Nat × Field))
    (owner : Nat) (a : Buffer) (d : Demand) (offset : Nat) : Bool :=
  match a.writeType with
  | none => false
  | some id =>
    let field : Field := ⟨id, offset, 4⟩
    d.write && decide (field ∈ grants) && decide ((owner, field) ∈ requests)

/-- Byte authority depends only on the resident type, object base and
operator grants. A different component request cannot enlarge it. -/
def Authorized (grants : List Field) (a : Buffer) (point : Nat) : Prop :=
  ∃ id off i, a.writeType = some id ∧ (⟨id, off, 4⟩ : Field) ∈ grants ∧
    i < 4 ∧ point = a.base.toNat + off + i

variable {grants : List Field} {requests : List (Nat × Field)} {owner offset : Nat}

theorem exact_grant (ok : writeAllowed grants requests owner a d offset = true) :
    d.write = true ∧ ∃ id, a.writeType = some id ∧ (⟨id, offset, 4⟩ : Field) ∈ grants ∧
      (owner, ⟨id, offset, 4⟩) ∈ requests := by
  cases ty : a.writeType with
  | none => simp [writeAllowed, ty] at ok
  | some id =>
    simp [writeAllowed, ty] at ok
    exact ⟨ok.1.1, id, rfl, ok.1.2, ok.2⟩

/-- Discharge the existing word reader's borrow from the caller span
and the independently checked body offset. -/
theorem read_borrow {readable : Nat → Prop} (meets : Meets a count d)
    (live : ∀ i, i < a.capacity → readable (a.base.toNat + i))
    (inside : offset + 4 ≤ d.minimum) (aligned : (a.base.toNat + offset) % 4 = 0) :
    FieldReader.Borrow readable a.base count offset := by
  obtain ⟨_, extent, lo, hi, _⟩ := meets
  exact ⟨by omega, by omega, aligned, fun i h => live i (by omega)⟩

theorem write_borrow {writable : Nat → Prop} (meets : Meets a count d)
    (live : a.writable = true → ∀ i, i < a.capacity → writable (a.base.toNat + i))
    (inside : offset + 4 ≤ d.minimum) (aligned : (a.base.toNat + offset) % 4 = 0)
    (ok : writeAllowed grants requests owner a d offset = true) :
    FieldWriter.Borrow writable (Authorized grants a) a.base count offset := by
  obtain ⟨write, id, ty, grant, _⟩ := exact_grant ok
  obtain ⟨_, extent, lo, hi, _, permission⟩ := meets
  exact ⟨by omega, by omega, aligned, fun i h => live (permission write) i (by omega),
    fun i h => ⟨id, offset, i, ty, grant, h, rfl⟩⟩

theorem actual_meets (sites : checkCalls p demand args = true)
    {pc : Nat} {n : Node} {first target resume} (found : p.nodes[pc]? = some n)
    (call : n.action = .call first resume) (path : Relays p args first target)
    (contract : demand target = some d)
    {lo hi : Nat} (arg : args pc = some (.span ⟨a, lo, hi⟩))
    (low : lo ≤ count) (high : count ≤ hi) : Meets a count d := by
  obtain ⟨final, dst, _, all⟩ := site_meets sites found call arg path
  have eq := Option.some.inj (dst.symm.trans contract)
  subst final
  exact all count low high

/-- A certified load can use a read-only argument. Every loaded byte is
readable and the instruction leaves the entire backing memory unchanged. -/
theorem load_frame {readable : Nat → Prop} (sites : checkCalls p demand args = true)
    {pc : Nat} {n : Node} {first target resume} (found : p.nodes[pc]? = some n)
    (call : n.action = .call first resume) (path : Relays p args first target)
    (contract : demand target = some d)
    {lo hi : Nat} (arg : args pc = some (.span ⟨a, lo, hi⟩))
    (low : lo ≤ count) (high : count ≤ hi)
    (live : ∀ i, i < a.capacity → readable (a.base.toNat + i))
    (inside : offset + 4 ≤ d.minimum) (aligned : (a.base.toNat + offset) % 4 = 0)
    {program s u event} (certificate : FieldReader.Certificate program offset)
    (valid : FieldReader.Invariant s) (argument : s.argument = a.base)
    (actual : FieldReader.tick program s = some (event, u)) :
    u.bytes = s.bytes ∧
      ∀ i, i < 4 → readable ((s.argument + BitVec.ofNat 64 offset).toNat + i) := by
  have meets := actual_meets sites found call path contract arg low high
  have borrow := read_borrow meets live inside aligned
  have extent : s.argument.toNat + count ≤ 2^64 := argument.symm ▸ borrow.extent
  have effect := FieldReader.instruction_refines certificate valid count extent borrow.field actual
  rw [argument]
  exact ⟨effect.2.1, FieldReader.access_readable borrow⟩

/-- Even with arbitrary component requests, every byte changed by the
certified instruction is live, writable and covered by an operator grant. -/
theorem store_frame {writable : Nat → Prop} (sites : checkCalls p demand args = true)
    {pc : Nat} {n : Node} {first target resume} (found : p.nodes[pc]? = some n)
    (call : n.action = .call first resume) (path : Relays p args first target)
    (contract : demand target = some d)
    {lo hi : Nat} (arg : args pc = some (.span ⟨a, lo, hi⟩))
    (low : lo ≤ count) (high : count ≤ hi)
    (live : a.writable = true → ∀ i, i < a.capacity → writable (a.base.toNat + i))
    (inside : offset + 4 ≤ d.minimum) (aligned : (a.base.toNat + offset) % 4 = 0)
    (ok : writeAllowed grants requests target a d offset = true)
    {program s u event} (certificate : FieldWriter.Certificate program offset)
    (valid : FieldWriter.Invariant s) (argument : s.argument = a.base)
    (actual : FieldWriter.tick program s = some (event, u)) :
    ∀ point, ¬ (writable point ∧ Authorized grants a point) → u.bytes point = s.bytes point := by
  have meets := actual_meets sites found call path contract arg low high
  have borrow := write_borrow meets live inside aligned ok
  have both : FieldWriter.Borrow writable (fun i => writable i ∧ Authorized grants a i)
      s.argument count offset := by
    rw [argument]
    refine ⟨borrow.extent, borrow.field, borrow.aligned, borrow.live, ?_⟩
    intro i small
    have pair := FieldWriter.access_authorized borrow i small
    rwa [Bytes.address_no_wrap a.base offset count borrow.extent borrow.field] at pair
  exact FieldWriter.instruction_scope_frame certificate valid _ _ both
    (fun _ h deny => deny h) actual

namespace Resident

/-- Start a candidate at every comma. A leading comma supplied by the
decoder gives the first item the same boundary as all later items. -/
private def entries : List Char → List (List Char)
  | [] => []
  | c :: cs =>
    if c = ',' then cs.takeWhile (· != ',') :: entries cs else entries cs

private theorem mem_entries {item raw : List Char} :
    item ∈ entries raw ↔
      ∃ left right, raw = left ++ ',' :: right ∧ item = right.takeWhile (· != ',') := by
  induction raw with
  | nil =>
    constructor
    · simp [entries]
    · rintro ⟨left, right, eq, _⟩
      cases left <;> contradiction
  | cons c cs ih =>
    constructor
    · intro hit
      have tail : item ∈ entries cs ∨ (c = ',' ∧ item = cs.takeWhile (· != ',')) := by
        by_cases sep : c = ','
        · simp [entries, sep, or_comm] at hit ⊢
          exact hit
        · exact .inl (by simpa [entries, sep] using hit)
      rcases tail with later | ⟨rfl, eq⟩
      · obtain ⟨left, right, eq, take⟩ := ih.mp later
        exact ⟨c :: left, right, by rw [eq]; rfl, take⟩
      · exact ⟨[], cs, rfl, eq⟩
    · rintro ⟨left, right, eq, take⟩
      cases left with
      | nil =>
        simp at eq
        obtain ⟨rfl, rfl⟩ := eq
        simp [entries, take]
      | cons d ds =>
        have later := ih.mpr ⟨ds, right, (List.cons.inj eq).2, take⟩
        by_cases sep : c = ',' <;> simp [entries, sep, later]

/-- A complete operator entry, with both delimiter boundaries. -/
def Whole (raw : String) (key : List Char) : Prop :=
  ∃ left right, ',' :: raw.toList = left ++ ',' :: (key ++ right) ∧
    (right = [] ∨ ∃ rest, right = ',' :: rest)

private theorem take_iff {key rest : List Char} (clean : ',' ∉ key) :
    key = rest.takeWhile (· != ',') ↔
      ∃ right, rest = key ++ right ∧ (right = [] ∨ ∃ tail, right = ',' :: tail) := by
  induction key generalizing rest with
  | nil =>
    cases rest with
    | nil => simp
    | cons c cs => by_cases h : c = ',' <;> simp [h]
  | cons c cs ih =>
    simp at clean
    cases rest with
    | nil => simp
    | cons d ds =>
      by_cases sep : d = ','
      · subst d
        simp [clean.1]
      · by_cases same : c = d
        · subst d
          simpa [sep] using ih clean.2 (rest := ds)
        · simp [sep, same, Ne.symm same]

/-- Names are nonempty and contain neither delimiter. The input is the
operator value after command-line processing, up to the first NUL. -/
def NameOK (s : String) : Prop :=
  s ≠ "" ∧ '.' ∉ s.toList ∧ ',' ∉ s.toList

instance (s : String) : Decidable (NameOK s) := by unfold NameOK; infer_instance

private def pair (item : List Char) : Option (String × String) := do
  let name := String.mk (item.takeWhile (· != '.'))
  let '.' :: suffix := item.dropWhile (· != '.') | none
  let member := String.mk suffix
  if NameOK name ∧ NameOK member then some (name, member) else none

private theorem pair_iff {item : List Char} {name member : String} :
    pair item = some (name, member) ↔
      NameOK name ∧ NameOK member ∧ item = name.toList ++ '.' :: member.toList := by
  constructor
  · intro hit
    unfold pair at hit
    split at hit
    · rename_i suffix eq
      dsimp only at hit
      split at hit
      · rename_i ok
        obtain ⟨rfl, rfl⟩ := Prod.mk.inj (Option.some.inj hit)
        refine ⟨ok.1, ok.2, ?_⟩
        have both := (List.takeWhile_append_dropWhile (p := (· != '.')) (l := item)).symm
        rw [eq] at both
        exact both
      · contradiction
    · contradiction
  · rintro ⟨a, b, rfl⟩
    have good : ∀ c ∈ name.toList, (c != '.') = true := by
      intro c mem
      exact bne_iff_ne.mpr (fun eq => a.2.1 (eq ▸ mem))
    unfold pair
    rw [List.takeWhile_append_of_pos good, List.dropWhile_append_of_pos good]
    cases name
    cases member
    simp [a, b]

def bootPolicy (raw : String) : List (String × String) :=
  (entries (',' :: raw.toList)).filterMap pair

theorem bootPolicy_iff {raw name member : String} :
    (name, member) ∈ bootPolicy raw ↔
      NameOK name ∧ NameOK member ∧ Whole raw (name.toList ++ '.' :: member.toList) := by
  have clean (a : NameOK name) (b : NameOK member) :
      ',' ∉ name.toList ++ '.' :: member.toList := by
    simp only [List.mem_append, List.mem_cons, a.2.2, b.2.2]
    decide
  rw [bootPolicy, List.mem_filterMap]
  constructor
  · rintro ⟨item, mem, hit⟩
    obtain ⟨a, b, rfl⟩ := pair_iff.mp hit
    obtain ⟨left, rest, eq, take⟩ := mem_entries.mp mem
    obtain ⟨right, rfl, tail⟩ := (take_iff (clean a b)).mp take
    exact ⟨a, b, left, right, eq, tail⟩
  · rintro ⟨a, b, left, right, eq, tail⟩
    exact ⟨_, mem_entries.mpr ⟨left, _, eq, (take_iff (clean a b)).mpr ⟨right, rfl, tail⟩⟩,
      pair_iff.mpr ⟨a, b, rfl⟩⟩

structure IntegerLayout where
  bytes : Nat
  bitOffset : Nat
  bits : Nat
  deriving DecidableEq

/-- A decoded resident member. A missing integer layout means the
resolved leaf is not an integer. Offsets are in bits. -/
structure Member where
  name : String
  bitOffset : Nat
  bitfield : Bool
  integer : Option IntegerLayout

structure Record where
  name : String
  bytes : Nat
  members : List Member

/-- Search by position first. A later member at the same offset cannot
replace the selected member if its type or policy check fails. -/
private def candidate (off : Nat) (m : Member) : Bool :=
  m.name != "" && !m.bitfield && m.bitOffset == off * 8

/-- Resolve just the field of this word store. The operator supplies
decoded structure/member pairs. The component cannot add entries. -/
def resolve (layout : Nat → Option Record) (policy : List (String × String))
    (id off : Nat) : List Field :=
  match layout id with
  | none => []
  | some r =>
    match r.members.find? (candidate off) with
    | none => []
    | some m =>
      if r.name ≠ "" ∧ off + 4 ≤ r.bytes ∧ m.integer = some ⟨4, 0, 32⟩ ∧
          (r.name, m.name) ∈ policy then [⟨id, off, 4⟩] else []

/-- The first named non-bitfield member at this bit position is an
entire 32-bit integer in the resident object and its name is granted. -/
def Selected (layout : Nat → Option Record) (policy : List (String × String))
    (id off : Nat) : Prop :=
  ∃ r m earlier later, layout id = some r ∧ r.name ≠ "" ∧ off + 4 ≤ r.bytes ∧
    r.members = earlier ++ m :: later ∧
    (∀ prev ∈ earlier, prev.name ≠ "" → prev.bitfield = false → prev.bitOffset ≠ off * 8) ∧
    m.name ≠ "" ∧ m.bitfield = false ∧ m.bitOffset = off * 8 ∧
    m.integer = some ⟨4, 0, 32⟩ ∧ (r.name, m.name) ∈ policy

variable {layout : Nat → Option Record} {policy : List (String × String)} {id : Nat}

private theorem first_iff {ms : List Member} {m : Member} :
    ms.find? (candidate offset) = some m ↔
      (m.name ≠ "" ∧ m.bitfield = false ∧ m.bitOffset = offset * 8) ∧
      ∃ earlier later, ms = earlier ++ m :: later ∧
        ∀ prev ∈ earlier, prev.name ≠ "" → prev.bitfield = false → prev.bitOffset ≠ offset * 8 := by
  rw [List.find?_eq_some_iff_append]
  have skip (prev : Member) : (!candidate offset prev) = true ↔
      (prev.name ≠ "" → prev.bitfield = false → prev.bitOffset ≠ offset * 8) := by
    cases bit : prev.bitfield <;> by_cases name : prev.name = "" <;> simp [candidate, bit, name]
  simp only [skip]
  simp [candidate, and_assoc]

theorem resolve_iff {field : Field} :
    field ∈ resolve layout policy id offset ↔
      field = ⟨id, offset, 4⟩ ∧ Selected layout policy id offset := by
  constructor
  · intro grant
    unfold resolve at grant
    split at grant
    · contradiction
    · rename_i r record
      split at grant
      · contradiction
      · rename_i m first
        split at grant
        · rename_i ok
          obtain ⟨named, fits, word, allowed⟩ := ok
          obtain ⟨⟨name, plain, pos⟩, earlier, later, parts, skip⟩ := first_iff.mp first
          exact ⟨by simpa using grant, r, m, earlier, later, record, named, fits, parts,
            skip, name, plain, pos, word, allowed⟩
        · contradiction
  · rintro ⟨rfl, r, m, earlier, later, record, named, fits, parts, skip,
      name, plain, pos, word, allowed⟩
    have first : r.members.find? (candidate offset) = some m :=
      first_iff.mpr ⟨⟨name, plain, pos⟩, earlier, later, parts, skip⟩
    simp [resolve, record, first, named, fits, word, allowed]

/-- The type index comes from the checked pointer. The request must
also belong to the subprogram that performs the store. -/
def allows (layout : Nat → Option Record) (policy : List (String × String))
    (requests : List (Nat × Field)) (owner : Nat) (a : Buffer) (d : Demand) (off : Nat) : Bool :=
  a.writeType.any fun id => writeAllowed (resolve layout policy id off) requests owner a d off

theorem allows_iff :
    allows layout policy requests owner a d offset = true ↔
      d.write = true ∧ ∃ id, a.writeType = some id ∧ Selected layout policy id offset ∧
        (owner, ⟨id, offset, 4⟩) ∈ requests := by
  cases ty : a.writeType <;> simp [allows, writeAllowed, ty, resolve_iff, and_assoc]

/-- A successful store request has a single complete entry that would
authorize the very same store on its own. Other entries cannot supply
part of a name, a different member or a missing subprogram request. -/
theorem boot_allows_iff {raw : String} :
    allows layout (bootPolicy raw) requests owner a d offset = true ↔
      ∃ name member, NameOK name ∧ NameOK member ∧
        Whole raw (name.toList ++ '.' :: member.toList) ∧
        allows layout [(name, member)] requests owner a d offset = true := by
  constructor
  · intro ok
    obtain ⟨write, id, ty, selected, row⟩ := allows_iff.mp ok
    obtain ⟨r, m, pre, post, found, named, bound, parts, skip, valid, plain, pos, word, grant⟩ :=
      selected
    obtain ⟨name, member, whole⟩ := bootPolicy_iff.mp grant
    exact ⟨r.name, m.name, name, member, whole, allows_iff.mpr ⟨write, id, ty,
      ⟨r, m, pre, post, found, named, bound, parts, skip, valid, plain, pos, word, by simp⟩, row⟩⟩
  · rintro ⟨name, member, aName, aMember, whole, ok⟩
    obtain ⟨write, id, ty, selected, row⟩ := allows_iff.mp ok
    obtain ⟨r, m, pre, post, found, named, bound, parts, skip, valid, plain, pos, word, grant⟩ :=
      selected
    have same := List.mem_singleton.mp grant
    exact allows_iff.mpr ⟨write, id, ty,
      ⟨r, m, pre, post, found, named, bound, parts, skip, valid, plain, pos, word,
        by rw [same]; exact bootPolicy_iff.mpr ⟨aName, aMember, whole⟩⟩, row⟩

/-- Even with other grants at adjacent offsets, a changed byte must
belong to this requested member of the actual resident type. -/
theorem named_store {writable : Nat → Prop} (sites : checkCalls p demand args = true)
    {pc : Nat} {n : Node} {first target resume} (found : p.nodes[pc]? = some n)
    (call : n.action = .call first resume) (path : Relays p args first target)
    (contract : demand target = some d)
    {lo hi : Nat} (arg : args pc = some (.span ⟨a, lo, hi⟩))
    (low : lo ≤ count) (high : count ≤ hi)
    (live : a.writable = true → ∀ i, i < a.capacity → writable (a.base.toNat + i))
    (inside : offset + 4 ≤ d.minimum) (aligned : (a.base.toNat + offset) % 4 = 0)
    (ok : allows layout policy requests target a d offset = true)
    {program s u event} (certificate : FieldWriter.Certificate program offset)
    (valid : FieldWriter.Invariant s) (argument : s.argument = a.base)
    (actual : FieldWriter.tick program s = some (event, u)) :
    ∃ id, a.writeType = some id ∧ Selected layout policy id offset ∧
      (target, ⟨id, offset, 4⟩) ∈ requests ∧
      ∀ point, u.bytes point ≠ s.bytes point →
        writable point ∧ a.base.toNat + offset ≤ point ∧ point < a.base.toNat + offset + 4 := by
  obtain ⟨_, id, ty, selected, row⟩ := allows_iff.mp ok
  have grant : writeAllowed (resolve layout policy id offset) requests target a d offset = true := by
    simpa [allows, ty] using ok
  have frame := store_frame sites found call path contract arg low high live inside aligned
    grant certificate valid argument actual
  refine ⟨id, ty, selected, row, ?_⟩
  intro point changed
  have auth := Classical.byContradiction fun deny => changed (frame point deny)
  obtain ⟨writableHere, other, off, i, _, hit, small, eq⟩ := auth
  have same := (resolve_iff.mp hit).1
  cases same
  exact ⟨writableHere, by omega, by omega⟩

/-- Alias information supplied by the owner of the backing storage.
Overlapping spans agree on the object base and resident type. Permissions
and capacities of two views of one object need not agree. -/
def Compatible (root view : Buffer) : Prop :=
  view.base.toNat + view.capacity ≤ root.base.toNat ∨
  root.base.toNat + root.capacity ≤ view.base.toNat ∨
  (view.base = root.base ∧ view.writeType = root.writeType)

/-- A fixed aligned word with no grant under this resident layout. -/
structure Protected (layout : Nat → Option Record) (policy : List (String × String))
    (root : Buffer) (off : Nat) : Prop where
  inside : off + 4 ≤ root.capacity
  aligned : (root.base.toNat + off) % 4 = 0
  denied : ∀ id, root.writeType = some id → ¬ Selected layout policy id off

variable {root : Buffer} {off : Nat}

/-- The resident supplies whole objects in address order. Check the
declared type, extent and only adjacent boundaries. Shorter argument
views are checked separately and never define the object layout. -/
private def whole (layout : Nat → Option Record) (a : Buffer) : Bool :=
  a.writeType.any fun id => (layout id).any fun r =>
    decide (a.base.toNat ≠ 0 ∧ 0 < a.capacity ∧ a.capacity = r.bytes ∧
      a.base.toNat + a.capacity ≤ 2^64)

def checkObjects (layout : Nat → Option Record) : List Buffer → Bool
  | [] => true
  | a :: rest =>
    whole layout a &&
      rest.head?.all (fun b => decide (a.base.toNat + a.capacity ≤ b.base.toNat)) &&
      checkObjects layout rest

private def beforeObject (a b : Buffer) : Prop :=
  a.base.toNat + a.capacity ≤ b.base.toNat

variable {objects : List Buffer}

/-- Adjacent bounds suffice for every pair, including objects separated
by gaps. In particular the final object cannot wrap past the address space. -/
theorem checkObjects_iff :
    checkObjects layout objects = true ↔
      (∀ a ∈ objects, a.base.toNat ≠ 0 ∧ 0 < a.capacity ∧
        a.base.toNat + a.capacity ≤ 2^64 ∧
        ∃ id r, a.writeType = some id ∧ layout id = some r ∧ a.capacity = r.bytes) ∧
      objects.Pairwise (fun a b => a.base.toNat + a.capacity ≤ b.base.toNat) := by
  induction objects with
  | nil => simp [checkObjects]
  | cons a rest ih =>
    have valid : whole layout a = true ↔ a.base.toNat ≠ 0 ∧ 0 < a.capacity ∧
        a.base.toNat + a.capacity ≤ 2^64 ∧
        ∃ id r, a.writeType = some id ∧ layout id = some r ∧ a.capacity = r.bytes := by
      cases ty : a.writeType with
      | none => simp [whole, ty]
      | some id =>
        cases recd : layout id <;> simp [whole, ty, recd] <;> omega
    rw [checkObjects, Bool.and_eq_true, Bool.and_eq_true, valid, ih,
      List.forall_mem_cons, List.pairwise_cons]
    constructor
    · rintro ⟨⟨head, adjacent⟩, bounds, pairs⟩
      refine ⟨⟨head, bounds⟩, ?_, pairs⟩
      cases rest with
      | nil => simp
      | cons b tail =>
        simp only [List.head?_cons, Option.all_some, decide_eq_true_eq] at adjacent
        rw [List.forall_mem_cons]
        refine ⟨adjacent, ?_⟩
        intro c member
        have := (List.pairwise_cons.mp pairs).1 c member
        omega
    · rintro ⟨⟨head, bounds⟩, all, pairs⟩
      refine ⟨⟨head, ?_⟩, bounds, pairs⟩
      cases rest with
      | nil => rfl
      | cons b tail => exact decide_eq_true (all b (by simp))

/-- A view can narrow an owner's span. It cannot move the base,
change the resident type, or obtain write access from a read-only object. -/
def binds (objects : List Buffer) (a : Buffer) : Bool :=
  objects.any fun obj => decide (a.base = obj.base ∧ a.writeType = obj.writeType ∧
    a.capacity ≤ obj.capacity ∧ (a.writable = true → obj.writable = true))

private theorem separate {other : Buffer}
    (pairs : objects.Pairwise beforeObject) (seen : root ∈ objects) (hit : other ∈ objects) :
    beforeObject root other ∨ beforeObject other root ∨ root = other := by
  induction objects with
  | nil => contradiction
  | cons obj tail ih =>
    obtain ⟨all, rest⟩ := List.pairwise_cons.mp pairs
    rcases List.mem_cons.mp seen with rfl | inTail <;>
      rcases List.mem_cons.mp hit with rfl | otherTail
    · exact .inr (.inr rfl)
    · exact .inl (all _ otherTail)
    · exact .inr (.inl (all _ inTail))
    · exact ih rest inTail otherTail

/-- A byte range can belong to at most one whole object in the table. -/
theorem overlap_unique {other : Buffer} (checked : checkObjects layout objects = true)
    (seen : root ∈ objects) (hit : other ∈ objects)
    (left : root.base.toNat < other.base.toNat + other.capacity)
    (right : other.base.toNat < root.base.toNat + root.capacity) :
    root = other := by
  rcases separate (checkObjects_iff.mp checked).2 seen hit with before | after | same
  · exact False.elim (Nat.not_lt_of_ge before right)
  · exact False.elim (Nat.not_lt_of_ge after left)
  · exact same

theorem binds_compatible (checked : checkObjects layout objects = true)
    (seen : root ∈ objects) (bound : binds objects a = true) : Compatible root a := by
  obtain ⟨obj, hit, test⟩ := List.any_eq_true.mp bound
  obtain ⟨base, ty, cap, _⟩ := of_decide_eq_true test
  rcases separate (checkObjects_iff.mp checked).2 seen hit with left | right | rfl
  · exact .inr (.inl (by rw [base]; exact left))
  · left
    rw [base]
    unfold beforeObject at right
    omega
  · exact .inr (.inr ⟨base, ty⟩)

/-- Check concrete shared write views at resolved calls. A relay keeps
the original base and type. Untyped or read-only arguments cannot
authorize an issued store. -/
def checkViews (p : Program) (args : Nat → Option Argument) (objects : List Buffer) : Bool :=
  p.nodes.zipIdx.all fun (n, pc) =>
    match n.action, args pc with
    | .call _ _, some (.span s) =>
      !(s.buffer.writable && s.buffer.writeType.isSome) || binds objects s.buffer
    | _, _ => true

/-- Any certified word store is either separate from the observed
word or addresses exactly that word with a grant on the observed type. -/
private theorem classify_store (fits : off + 4 ≤ root.capacity)
    (align : (root.base.toNat + off) % 4 = 0)
    (alias : Compatible root a) (meets : Meets a count d)
    (inside : offset + 4 ≤ d.minimum) (aligned : (a.base.toNat + offset) % 4 = 0)
    (ok : allows layout policy requests owner a d offset = true) :
    ByteEffects.Disjoint (a.base.toNat + offset) (root.base.toNat + off) ∨
      (a.base.toNat + offset = root.base.toNat + off ∧
        ∃ id, root.writeType = some id ∧ Selected layout policy id off) := by
  obtain ⟨_, _, low, high, _⟩ := meets
  unfold ByteEffects.Disjoint
  rcases alias with before | after | ⟨base, ty⟩
  · left; omega
  · left; omega
  · rw [base] at aligned ⊢
    by_cases same : offset = off
    · subst offset
      obtain ⟨_, id, typed, selected, _⟩ := allows_iff.mp ok
      exact .inr ⟨rfl, id, ty.symm.trans typed, selected⟩
    · left; omega

theorem denied_disjoint (guard : Protected layout policy root off)
    (alias : Compatible root a) (meets : Meets a count d)
    (inside : offset + 4 ≤ d.minimum) (aligned : (a.base.toNat + offset) % 4 = 0)
    (ok : allows layout policy requests owner a d offset = true) :
    ByteEffects.Disjoint (a.base.toNat + offset) (root.base.toNat + off) := by
  rcases classify_store guard.inside guard.aligned alias meets inside aligned ok with
    separate | ⟨_, id, typed, selected⟩
  · exact separate
  · exact False.elim (guard.denied id typed selected)

/-- Project certified writer instructions onto shared memory. Each
instruction can have its own span, count, owner, requests and code.
The layout, operator policy and observed object stay fixed. The caller
can discharge the span premise with B3.actual_meets. -/
inductive WriteStep (layout : Nat → Option Record) (policy : List (String × String))
    (root : Buffer) : Bytes.Memory → Option FieldWriter.Event → Bytes.Memory → Prop where
  | instruction {a count d offset requests owner program s u event} :
      Compatible root a → Meets a count d → offset + 4 ≤ d.minimum →
      (a.base.toNat + offset) % 4 = 0 →
      allows layout policy requests owner a d offset = true →
      FieldWriter.Certificate program offset → FieldWriter.Invariant s → s.argument = a.base →
      FieldWriter.tick program s = some (event, u) →
      WriteStep layout policy root s.bytes event u.bytes

/-- Keep the final callee on each store event. All calls use the same
request list and binding of subprograms to certified writer bodies.
The span comes from a concrete call followed by zero or more relays. -/
inductive IssuedFor (p : Program) (demand : Nat → Option Demand) (args : Nat → Option Argument)
    (layout : Nat → Option Record) (policy : List (String × String)) (accept : Buffer → Prop)
    (requests : List (Nat × Field)) (bodies : Nat → Option FieldWriter.Program) :
    Bytes.Memory → Option (Nat × FieldWriter.Event) → Bytes.Memory → Prop where
  | instruction {pc n first resume owner a lo hi count d offset program s u event} :
      p.nodes[pc]? = some n → n.action = .call first resume → Relays p args first owner →
      args pc = some (.span ⟨a, lo, hi⟩) → lo ≤ count → count ≤ hi →
      demand owner = some d → bodies owner = some program →
      accept a → offset + 4 ≤ d.minimum → (a.base.toNat + offset) % 4 = 0 →
      allows layout policy requests owner a d offset = true →
      FieldWriter.Certificate program offset → FieldWriter.Invariant s → s.argument = a.base →
      FieldWriter.tick program s = some (event, u) →
      IssuedFor p demand args layout policy accept requests bodies s.bytes
        (event.map (fun e => (owner, e))) u.bytes

/-- Observe one object using per-step alias evidence. -/
abbrev Issued (p : Program) (demand : Nat → Option Demand) (args : Nat → Option Argument)
    (layout : Nat → Option Record) (policy : List (String × String)) (root : Buffer)
    (requests : List (Nat × Field)) (bodies : Nat → Option FieldWriter.Program) :=
  IssuedFor p demand args layout policy (Compatible root) requests bodies

variable {bodies : Nat → Option FieldWriter.Program}

/-- Erasing the callee preserves the entire memory execution. Every
store overlapping the observed object has an exact request by that
callee, even if several callees store the same value at the same address. -/
theorem issued_trace (sites : checkCalls p demand args = true) {before after trace}
    (run : Replacement.Execution (Issued p demand args layout policy root requests bodies)
      before trace after) :
    Replacement.Execution (WriteStep layout policy root) before (trace.map Prod.snd) after ∧
    ∀ owner addr value, (owner, addr, value) ∈ trace →
      root.base.toNat < addr + 4 → addr < root.base.toNat + root.capacity →
      ∃ id off, root.writeType = some id ∧ addr = root.base.toNat + off ∧
        Selected layout policy id off ∧ (owner, ⟨id, off, 4⟩) ∈ requests ∧
        bodies owner = some (FieldWriter.code off) := by
  induction run with
  | nil => exact ⟨.nil _, by simp⟩
  | @cons before mid after event tail step _ ih =>
    cases step with
    | @instruction pc n first resume owner a lo hi count d offset program s u event
        found call path arg low high contract body alias inside aligned ok cert valid base actual =>
      have meets := actual_meets sites found call path contract arg low high
      have erased := Replacement.Execution.cons
        (WriteStep.instruction alias meets inside aligned ok cert valid base actual) ih.1
      constructor
      · cases event <;> simpa using erased
      intro who addr value member start stop
      rcases List.mem_append.mp member with hit | later
      · obtain ⟨_, extent, minimum, capacity, _⟩ := meets
        have bound : s.argument.toNat + count ≤ 2^64 := by rw [base]; omega
        rcases FieldWriter.instruction_effect cert valid count bound (by omega) actual with
          ⟨rfl, _⟩ | ⟨rfl, _⟩
        · simp at hit
        rw [base] at hit
        change (who, addr, value) ∈ [(owner, a.base.toNat + offset, FieldWriter.data s.value)] at hit
        simp only [List.mem_singleton, Prod.mk.injEq] at hit
        obtain ⟨rfl, rfl, rfl⟩ := hit
        rcases alias with left | right | ⟨same, ty⟩
        · omega
        · omega
        obtain ⟨_, id, typed, selected, request⟩ := allows_iff.mp ok
        exact ⟨id, offset, ty.symm.trans typed, by rw [same], selected, request,
          body.trans (congrArg some cert.1)⟩
      · exact ih.2 who addr value later start stop


private theorem written_byte (mem : Bytes.Memory) (addr i : Nat) (v : Bytes.Word)
    (small : i < 4) : Bytes.write mem addr v (addr + i) = Bytes.byte v i := by
  have cases : i = 0 ∨ i = 1 ∨ i = 2 ∨ i = 3 := by omega
  rcases cases with rfl | rfl | rfl | rfl <;> simp [Bytes.write, put]

/-- For any byte of the observed object, either no event touched it or
the last covering store determines its value and has a resident grant.
The byte itself need not be aligned. An equal-value store still counts. -/
theorem byte_history {before after trace}
    (run : Replacement.Execution (WriteStep layout policy root) before trace after)
    {point : Nat} (low : root.base.toNat ≤ point)
    (high : point < root.base.toNat + root.capacity) :
    (after point = before point ∧
      ∀ e ∈ trace, point < e.1 ∨ e.1 + 4 ≤ point) ∨
    ∃ pre post id off value i,
      trace = pre ++ (root.base.toNat + off, value) :: post ∧
      root.writeType = some id ∧ Selected layout policy id off ∧
      point = root.base.toNat + off + i ∧ i < 4 ∧ after point = Bytes.byte value i ∧
      ∀ e ∈ post, point < e.1 ∨ e.1 + 4 ≤ point := by
  induction run with
  | nil => exact .inl ⟨rfl, by simp⟩
  | @cons before mid after event tail first _ ih =>
    cases first with
    | @instruction a count d offset requests owner program s u event alias meets inside
        aligned ok cert valid arg actual =>
      obtain ⟨_, extent, minimum, capacity, _⟩ := meets
      have bound : s.argument.toNat + count ≤ 2^64 := by rw [arg]; omega
      rcases FieldWriter.instruction_effect cert valid count bound (by omega) actual with
        ⟨rfl, same⟩ | ⟨rfl, stored⟩
      · rw [same] at ih
        exact ih
      · rw [stored, arg] at ih
        rw [arg]
        rcases ih with ⟨unchanged, quiet⟩ | ⟨pre, post, id, off, v, i, split, rest⟩
        · by_cases miss : point < a.base.toNat + offset ∨ a.base.toNat + offset + 4 ≤ point
          · exact .inl ⟨unchanged.trans (Bytes.write_frame _ _ _ _ miss),
              List.forall_mem_cons.mpr ⟨miss, quiet⟩⟩
          rcases alias with left | right | ⟨base, ty⟩
          · omega
          · omega
          obtain ⟨_, id, typed, selected, _⟩ := allows_iff.mp ok
          rw [base] at unchanged miss ⊢
          let i := point - (root.base.toNat + offset)
          have atByte : point = root.base.toNat + offset + i := by unfold i; omega
          have small : i < 4 := by unfold i; omega
          refine .inr ⟨[], tail, id, offset, _, i, rfl, ty.symm.trans typed, selected,
            atByte, small, unchanged.trans ?_, quiet⟩
          rw [atByte]
          exact written_byte _ _ _ _ small
        · exact .inr ⟨(a.base.toNat + offset, FieldWriter.data s.value) :: pre,
            post, id, off, v, i, by rw [split]; rfl, rest⟩

/-- Retain every store to this address in execution order, including
repeated values. Other words and silent exits contribute nothing. -/
def writesAt (addr : Nat) (trace : List FieldWriter.Event) : List Bytes.Word :=
  trace.filterMap fun e => if e.1 = addr then some e.2 else none

/-- Alignment excludes partial overlaps. A whole word therefore has
one last writer, and projecting away other fields preserves its value. -/
theorem word_history (fits : off + 4 ≤ root.capacity)
    (align : (root.base.toNat + off) % 4 = 0) {before after trace}
    (run : Replacement.Execution (WriteStep layout policy root) before trace after) :
    let addr := root.base.toNat + off
    let values := writesAt addr trace
    Bytes.read after addr = values.getLast?.getD (Bytes.read before addr) ∧
      (values ≠ [] → ∃ id, root.writeType = some id ∧ Selected layout policy id off) := by
  dsimp only
  induction run with
  | nil => exact ⟨rfl, fun h => False.elim (h rfl)⟩
  | @cons before mid after event tail first _ ih =>
    cases first with
    | @instruction a count d offset requests owner program s u event alias meets inside
        aligned ok cert valid arg actual =>
      have shape := classify_store fits align alias meets inside aligned ok
      obtain ⟨_, extent, low, high, _⟩ := meets
      have bound : s.argument.toNat + count ≤ 2^64 := by rw [arg]; omega
      rcases FieldWriter.instruction_effect cert valid count bound (by omega) actual with
        ⟨rfl, same⟩ | ⟨rfl, stored⟩
      · rw [same] at ih
        exact ih
      · rw [stored, arg] at ih
        rw [arg]
        rcases shape with separate | ⟨same, grant⟩
        · have miss : a.base.toNat + offset ≠ root.base.toNat + off := by
            unfold ByteEffects.Disjoint at separate
            omega
          rw [ByteEffects.disjoint_read _ _ _ _ separate] at ih
          simpa [writesAt, miss] using ih
        · rw [same, Bytes.write_read] at ih
          rw [same]
          refine ⟨ih.1.trans ?_, fun _ => grant⟩
          simp [writesAt, List.getLast?_cons]

/-- Preserve the full store trace, including stores of an unchanged
value. Silent exits do not contribute a write. -/
theorem protected_trace (guard : Protected layout policy root off)
    {before after trace}
    (run : Replacement.Execution (WriteStep layout policy root) before trace after) :
    Replacement.Execution (ByteEffects.Step (root.base.toNat + off)) before trace after := by
  induction run with
  | nil => exact .nil _
  | cons first _ ih =>
    cases first with
    | @instruction a count d offset requests owner program s u event alias meets inside
        aligned ok cert valid arg actual =>
      have separate := denied_disjoint guard alias meets inside aligned ok
      obtain ⟨_, extent, low, high, _⟩ := meets
      have bound : s.argument.toNat + count ≤ 2^64 := by rw [arg]; omega
      rcases FieldWriter.instruction_effect cert valid count bound (by omega) actual with
        ⟨rfl, same⟩ | ⟨rfl, stored⟩
      · rw [same] at ih
        exact ih
      · rw [stored, arg] at ih
        rw [arg]
        exact .cons (.store _ _ _ separate) ih

theorem protected_read (guard : Protected layout policy root off)
    {before after trace}
    (run : Replacement.Execution (WriteStep layout policy root) before trace after) :
    Bytes.read after (root.base.toNat + off) = Bytes.read before (root.base.toNat + off) :=
  ByteEffects.protected_history (protected_trace guard run)

/-- An ungranted word sees no stores at all, even if the original
value could have been restored before the reader ran. -/
theorem protected_quiet (guard : Protected layout policy root off)
    {before after trace}
    (run : Replacement.Execution (WriteStep layout policy root) before trace after) :
    writesAt (root.base.toNat + off) trace = [] := by
  have grant := (word_history guard.inside guard.aligned run).2
  cases values : writesAt (root.base.toNat + off) trace with
  | nil => rfl
  | cons =>
    obtain ⟨id, typed, selected⟩ := grant (by rw [values]; simp)
    exact False.elim (guard.denied id typed selected)

/-- A certified reader observes the last stored word, or the original
word when all the stores were elsewhere. The borrow is independent of
the policy that authorized these writes. -/
theorem word_load (fits : off + 4 ≤ root.capacity)
    {before after trace}
    (run : Replacement.Execution (WriteStep layout policy root) before trace after)
    {program} (cert : FieldReader.Certificate program off)
    {readable : Nat → Prop} (borrow : FieldReader.Borrow readable root.base count off)
    (result : FieldReader.Word) :
    let addr := root.base.toNat + off
    let value := ((writesAt addr trace).getLast?.getD (Bytes.read before addr)).toNat
    Replacement.Execution (FieldReader.Step program) ⟨0, result, root.base, after, false⟩ [value]
      ⟨2, BitVec.ofNat 64 value, root.base, after, true⟩ ∧
    ∀ i, i < 4 → readable ((root.base + BitVec.ofNat 64 off).toNat + i) := by
  have final := congrArg BitVec.toNat (word_history fits borrow.aligned run).1
  rw [Bytes.read_toNat] at final
  have executed := FieldReader.field_execution cert after root.base result count
    borrow.extent borrow.field
  rw [final] at executed
  exact ⟨executed, FieldReader.access_readable borrow⟩

/-- A certified reader invoked after those writes returns the original
word. The reader still needs its own extent and live read permission. -/
theorem protected_load (guard : Protected layout policy root off)
    {before after trace}
    (run : Replacement.Execution (WriteStep layout policy root) before trace after)
    {program} (cert : FieldReader.Certificate program off)
    {readable : Nat → Prop} (borrow : FieldReader.Borrow readable root.base count off)
    (result : FieldReader.Word) :
    let value := Bytes.readNat before (root.base.toNat + off)
    Replacement.Execution (FieldReader.Step program) ⟨0, result, root.base, after, false⟩ [value]
      ⟨2, BitVec.ofNat 64 value, root.base, after, true⟩ ∧
    ∀ i, i < 4 → readable ((root.base + BitVec.ofNat 64 off).toNat + i) := by
  have executed := word_load guard.inside run cert borrow result
  simpa only [protected_quiet guard run, List.getLast?_nil, Option.getD_none,
    Bytes.read_toNat] using executed

private theorem bound_of_call (views : checkViews p args objects = true)
    {pc : Nat} {n : Node} {first resume lo hi id : Nat}
    (found : p.nodes[pc]? = some n) (call : n.action = .call first resume)
    (arg : args pc = some (.span ⟨a, lo, hi⟩))
    (writable : a.writable = true) (typed : a.writeType = some id) :
    binds objects a = true := by
  have member : (n, pc) ∈ p.nodes.zipIdx := List.mem_zipIdx_iff_getElem?.mpr found
  have site := List.all_eq_true.mp views _ member
  simpa [call, arg, writable, typed] using site

/-- Recover the alias premise for any resident object from two checks
on one snapshot. The execution supplies no per-instruction alias proof. -/
theorem observe {before after trace} (checked : checkObjects layout objects = true)
    (views : checkViews p args objects = true) (sites : checkCalls p demand args = true)
    (run : Replacement.Execution
      (IssuedFor p demand args layout policy (fun _ => True) requests bodies) before trace after)
    (seen : root ∈ objects) :
    Replacement.Execution (Issued p demand args layout policy root requests bodies)
      before trace after := by
  induction run with
  | nil => exact .nil _
  | cons step _ ih =>
    cases step with
    | @instruction pc n first resume owner a lo hi count d offset program s u event
        found call path arg low high contract body _ inside aligned ok cert valid base actual =>
      have meets := actual_meets sites found call path contract arg low high
      obtain ⟨write, id, typed, _, _⟩ := allows_iff.mp ok
      have writable := meets.2.2.2.2.2 write
      have bound := bound_of_call views found call arg writable typed
      exact .cons (.instruction found call path arg low high contract body
        (binds_compatible checked seen bound) inside aligned ok cert valid base actual) ih

/-- The same trace preserves every protected word in the table, even
when different owners issue writes through different views. -/
theorem objects_quiet {before after trace} (checked : checkObjects layout objects = true)
    (views : checkViews p args objects = true) (sites : checkCalls p demand args = true)
    (run : Replacement.Execution
      (IssuedFor p demand args layout policy (fun _ => True) requests bodies) before trace after) :
    ∀ obj ∈ objects, ∀ off, Protected layout policy obj off →
      writesAt (obj.base.toNat + off) (trace.map Prod.snd) = [] ∧
      Bytes.read after (obj.base.toNat + off) = Bytes.read before (obj.base.toNat + off) := by
  intro obj seen offset guard
  have writes := (issued_trace sites (observe checked views sites run seen)).1
  exact ⟨protected_quiet guard writes, protected_read guard writes⟩

/-- The complete store log reconstructs memory, and every entry belongs
to one writable object. Even a partial overlap with a different listed
object is impossible. This includes writes that leave the value intact. -/
theorem table_trace {before after trace} (checked : checkObjects layout objects = true)
    (views : checkViews p args objects = true) (sites : checkCalls p demand args = true)
    (run : Replacement.Execution
      (IssuedFor p demand args layout policy (fun _ => True) requests bodies) before trace after) :
    after = trace.foldl (fun mem e => Bytes.write mem e.2.1 e.2.2) before ∧
    ∀ owner addr value, (owner, addr, value) ∈ trace →
      ∃ obj ∈ objects, obj.writable = true ∧
        (∃ id off, obj.writeType = some id ∧ addr = obj.base.toNat + off ∧
          off + 4 ≤ obj.capacity ∧ Selected layout policy id off ∧
          (owner, ⟨id, off, 4⟩) ∈ requests ∧ bodies owner = some (FieldWriter.code off)) ∧
        ∀ other ∈ objects, other.base.toNat < addr + 4 →
          addr < other.base.toNat + other.capacity → other = obj := by
  induction run with
  | nil => exact ⟨rfl, by simp⟩
  | @cons before mid after event tail step _ ih =>
    cases step with
    | @instruction pc n first resume owner a lo hi count d offset program s u event
        found call path arg low high contract body _ inside aligned ok cert valid base actual =>
      have meets := actual_meets sites found call path contract arg low high
      obtain ⟨_, extent, minimum, capacity, _, permission⟩ := meets
      have limit : s.argument.toNat + count ≤ 2^64 := by rw [base]; omega
      rcases FieldWriter.instruction_effect cert valid count limit (by omega) actual with
        ⟨rfl, same⟩ | ⟨rfl, stored⟩
      · rw [same] at ih
        exact ih
      rw [stored] at ih
      refine ⟨ih.1, ?_⟩
      intro who addr value member
      rcases List.mem_cons.mp member with hit | later
      · simp only [Prod.mk.injEq] at hit
        obtain ⟨rfl, rfl, rfl⟩ := hit
        obtain ⟨write, id, typed, selected, row⟩ := allows_iff.mp ok
        have bound := bound_of_call views found call arg (permission write) typed
        obtain ⟨obj, seen, test⟩ := List.any_eq_true.mp bound
        obtain ⟨origin, ty, cap, access⟩ := of_decide_eq_true test
        rw [base, origin]
        have fits : offset + 4 ≤ obj.capacity := by omega
        refine ⟨obj, seen, access (permission write),
          ⟨id, offset, ty.symm.trans typed, rfl, fits, selected, row,
            body.trans (congrArg some cert.1)⟩, ?_⟩
        intro other present start stop
        exact overlap_unique checked present seen (by omega) (by omega)
      · exact ih.2 who addr value later

private theorem replay_miss (trace : List (Nat × FieldWriter.Event)) (mem : Bytes.Memory)
    (point : Nat) (miss : ∀ e ∈ trace, point < e.2.1 ∨ e.2.1 + 4 ≤ point) :
    trace.foldl (fun m e => Bytes.write m e.2.1 e.2.2) mem point = mem point := by
  induction trace generalizing mem with
  | nil => rfl
  | cons e tail ih =>
    obtain ⟨first, rest⟩ := List.forall_mem_cons.mp miss
    exact (ih _ rest).trans (Bytes.write_frame _ _ _ _ first)

/-- A byte outside all writable objects has no covering store, even
temporarily. This covers gaps and read-only objects with granted fields. -/
theorem outside_writable {before after trace} (checked : checkObjects layout objects = true)
    (views : checkViews p args objects = true) (sites : checkCalls p demand args = true)
    (run : Replacement.Execution
      (IssuedFor p demand args layout policy (fun _ => True) requests bodies) before trace after)
    {point : Nat} (outside : ∀ obj ∈ objects, obj.writable = true →
      point < obj.base.toNat ∨ obj.base.toNat + obj.capacity ≤ point) :
    after point = before point ∧ ∀ e ∈ trace, point < e.2.1 ∨ e.2.1 + 4 ≤ point := by
  obtain ⟨replay, stores⟩ := table_trace checked views sites run
  suffices miss : ∀ e ∈ trace, point < e.2.1 ∨ e.2.1 + 4 ≤ point from
    ⟨by rw [replay]; exact replay_miss _ _ _ miss, miss⟩
  rintro ⟨owner, addr, value⟩ hit
  obtain ⟨obj, seen, writable, ⟨_, _, _, eq, fits, _⟩, _⟩ := stores owner addr value hit
  have := outside obj seen writable
  change point < addr ∨ addr + 4 ≤ point
  omega

/-- A field grant on a type does not make every instance writable. -/
theorem readonly_bytes {before after trace} (checked : checkObjects layout objects = true)
    (views : checkViews p args objects = true) (sites : checkCalls p demand args = true)
    (run : Replacement.Execution
      (IssuedFor p demand args layout policy (fun _ => True) requests bodies) before trace after)
    (seen : root ∈ objects) (readonly : root.writable = false) {point : Nat}
    (low : root.base.toNat ≤ point) (high : point < root.base.toNat + root.capacity) :
    after point = before point ∧ ∀ e ∈ trace, point < e.2.1 ∨ e.2.1 + 4 ≤ point := by
  apply outside_writable checked views sites run
  intro obj present writable
  rcases separate (checkObjects_iff.mp checked).2 seen present with left | right | rfl
  · unfold beforeObject at left
    omega
  · unfold beforeObject at right
    omega
  · simp [readonly] at writable

end Resident

/- The same global function is called twice with separately checked
counts. A nonnull empty span is allowed for a body requiring no bytes. -/
private def task : ContextTyping.State := ⟨.task, true, false, [], []⟩
private def twice : Program :=
  ⟨[], [⟨task, task, 0, false, false⟩, ⟨task, task, 3, false, false⟩],
    [⟨0, task, .call 1 1⟩, ⟨0, task, .call 1 2⟩, ⟨0, task, .ret⟩, ⟨1, task, .ret⟩]⟩

private def buffer : Buffer := ⟨4096, 8, true, some 7⟩
private def reader : Demand := {minimum := 0, write := false}
private def writer : Demand := {minimum := 8, write := true}
private def accepts (d : Demand) (second : Option Span) : Bool :=
  checkCalls twice (fun _ => some d) fun pc =>
    if pc = 0 then some (.span ⟨buffer, 8, 8⟩) else second.map Argument.span

example : check twice = true ∧ accepts writer (some ⟨buffer, 8, 8⟩) = true := by decide
example : accepts reader (some ⟨buffer, 0, 0⟩) = true := by decide
example : accepts reader (some ⟨{buffer with base := 0}, 0, 0⟩) = false := by decide
example : accepts reader (some ⟨buffer, 0, 9⟩) = false := by decide
example : accepts writer (some ⟨buffer, 7, 8⟩) = false := by decide
example : accepts reader (some ⟨buffer, 7, 6⟩) = false := by decide
example : accepts writer none = false := by decide
example : accepts writer (some ⟨forward buffer 8 reader, 8, 8⟩) = false := by decide
example : accepts reader
    (some ⟨{buffer with base := BitVec.ofNat 64 (2^64 - 4)}, 8, 8⟩) = false := by decide

-- The larger backing object does not relax a scalar maximum of eight.
example : accepts {reader with maximum := 8}
    (some ⟨{buffer with capacity := 16}, 0, 8⟩) = true := by decide
example : accepts {reader with maximum := 8}
    (some ⟨{buffer with capacity := 16}, 0, 9⟩) = false := by decide

/- The caller supplies eight writable bytes. The first relay hides
write permission. Even though this particular caller has enough space,
the last callee may rely only on the middle function's contract. -/
private def chain : Program :=
  ⟨[], [0, 2, 4, 6].map (fun pc => ⟨task, task, pc, false, false⟩),
    [⟨0, task, .call 1 1⟩, ⟨0, task, .ret⟩, ⟨1, task, .call 2 3⟩, ⟨1, task, .ret⟩,
     ⟨2, task, .call 3 5⟩, ⟨2, task, .ret⟩, ⟨3, task, .ret⟩]⟩

private def chainArgs (last : Argument) : Nat → Option Argument
  | 0 => some (.span ⟨buffer, 8, 8⟩)
  | 2 => some (.relay 3 3 0)
  | 4 => some last
  | _ => none

private def chainOK (last : Argument) (leaf : Demand) : Bool :=
  checkCalls chain (fun id => [none, some writer, some reader, some leaf][id]?.join)
    (chainArgs last)

example : check chain = true ∧ chainOK (.relay 5 5 0) reader = true := by decide
example : chainOK (.relay 0 0 0) reader = false := by decide
example : chainOK (.relay 5 6 0) reader = false := by decide
example : chainOK (.relay 5 5 8) reader = false := by decide
example : chainOK (.relay 5 5 0) {reader with write := true} = false := by decide
example : chainOK (.relay 5 5 0) {reader with minimum := 4} = false := by decide
example : chainOK (.relay 5 5 0) {reader with maximum := 8} = false := by decide

/- The same argument can reach either method. Checking the two nodes
in isolation would allow a smaller count interval on the second arm. -/
private def methods : Program :=
  ⟨[], [0, 4, 5].map (fun pc => ⟨task, task, pc, false, false⟩),
    [⟨0, task, .branch [1, 2]⟩, ⟨0, task, .call 1 3⟩, ⟨0, task, .call 2 3⟩,
     ⟨0, task, .ret⟩, ⟨1, task, .ret⟩, ⟨2, task, .ret⟩]⟩

private def boundary : Boundary :=
  ⟨fun _ => some .verified, fun _ => none, fun pc => pc == 1 || pc == 2⟩

private def counts (hi : Nat) : Argument := .span ⟨buffer, 4, hi⟩
private def methodArgs (hi : Nat) : Nat → Option Argument
  | 1 => some (counts 8)
  | 2 => some (counts hi)
  | _ => none

private def limits (hi : Nat) (id : Nat) : Option Demand :=
  some {reader with maximum := if id = 2 then hi else 8}

example : check methods = true ∧
    checkCalls methods (limits 8) (methodArgs 8) = true ∧
    checkDispatch methods boundary (methodArgs 8) (counts 8) 3 [1, 2] [2, 1] = true ∧
    checkCalls methods (limits 4) (methodArgs 8) = false ∧
    checkCalls methods (limits 4) (methodArgs 4) = true ∧
    checkDispatch methods boundary (methodArgs 4) (counts 8) 3 [1, 2] [1, 2] = false := by decide

example :
    let test := checkDispatch methods boundary (methodArgs 8) (counts 8)
    test 3 [1, 1] [1, 2] = false ∧ test 3 [1, 2] [1] = false ∧
    test 3 [] [] = false ∧ test 4 [1, 2] [1, 2] = false ∧
    checkDispatch methods {boundary with indirect := fun pc => pc == 1}
      (methodArgs 8) (counts 8) 3 [1, 2] [1, 2] = false := by decide

/- All arms can agree on the same erroneous relay. The per-call
checks still reject a different count or a writable second method. -/
example :
    let args := fun count pc =>
      if pc == 1 || pc == 2 then some (Argument.relay 3 count 0) else none
    let demands := fun write id => some {reader with write := id == 2 && write}
    checkDispatch methods boundary (args 2) (.relay 3 2 0) 3 [1, 2] [1, 2] = true ∧
    checkCalls methods (demands false) (args 2) = false ∧
    checkCalls methods (demands true) (args 3) = false ∧
    checkCalls methods (demands false) (args 3) = true := by decide

/- Distinct methods supply the lower bound, upper bound and write
requirement. Repeating a method cannot hide the writable alternative. -/
private def mixed : Nat → Option Demand
  | 1 => some ⟨4, false, 12⟩
  | 2 => some ⟨0, false, 8⟩
  | 3 => some ⟨0, true, 16⟩
  | _ => none

example :
    let slot := slotDemand mixed [2, 1, 3, 2]
    slot.any (fun d => d.minimum == 4 && d.maximum == 8 && d.write) = true ∧
    slot.any (Span.accepts ⟨buffer, 4, 8⟩) = true ∧
    slot.any (Span.accepts ⟨{buffer with writable := false}, 4, 8⟩) = false ∧
    slot.any (Span.accepts ⟨buffer, 3, 8⟩) = false ∧
    (slotDemand mixed [2, 4, 1]).isNone = true := by decide

/- The old methods accept four to eight bytes without write permission.
Adding method 3 changes the common permission even though its own
contract is unchanged. Narrowing method 2 also needs a fresh check. -/
example :
    let old : Demand := ⟨4, false, 8⟩
    let keep := recheckSlot old mixed [1, 2]
    let shorter := fun id => if id == 2 then some {old with maximum := 6} else mixed id
    slotDemand mixed [1, 2] = some old ∧
    keep mixed [2, 1, 2] = true ∧ keep mixed [1] = true ∧
    keep mixed [1, 2, 3] = false ∧ keep shorter [1, 2] = false ∧
    keep mixed [1, 4] = false ∧ keep mixed [] = false := by decide

private def field : Field := ⟨7, 4, 4⟩
private def rows := [(1, field)]

example : writeAllowed [field] rows 1 buffer writer 4 = true := by decide
example : writeAllowed [] rows 1 buffer writer 4 = false := by decide
example : writeAllowed [field] rows 0 buffer writer 4 = false := by decide
example : writeAllowed [field] rows 1 buffer reader 4 = false := by decide
example : writeAllowed [field] rows 1 {buffer with writeType := none} writer 4 = false := by decide
example : writeAllowed [⟨7, 0, 4⟩] rows 1 buffer writer 4 = false := by decide
example : writeAllowed [field] [(1, ⟨7, 4, 8⟩)] 1 buffer writer 4 = false := by decide

namespace Resident

private def word : Member := ⟨"count", 32, false, some ⟨4, 0, 32⟩⟩
private def policy := [("item", "count")]
private def table (members : List Member) (size : Nat) (id : Nat) : Option Record :=
  if id = 7 then some ⟨"item", size, members⟩ else none

example : bootPolicy ",item.count,,item.count," = policy ++ policy ∧
    bootPolicy "item.,.count,item..count,item,count" = [] := by decide

example : allows (table [word] 8) (bootPolicy "item.counted,other.count") rows 1 buffer writer 4 =
      false ∧
    allows (table [word] 8) (bootPolicy "xitem.count, item.count") rows 1 buffer writer 4 = false ∧
    allows (table [word] 8) (bootPolicy "item.counted,item.count,x") rows 1 buffer writer 4 = true ∧
    allows (table [word] 8) (bootPolicy "item.count") rows 0 buffer writer 4 = false := by decide

/- A matching request cannot supply a missing operator grant, use a
different structure's grant or delegate the request to a sibling. -/
example : allows (table [word] 8) policy rows 1 buffer writer 4 = true ∧
    allows (table [word] 8) [] rows 1 buffer writer 4 = false ∧
    allows (table [word] 8) [("other", "count")] rows 1 buffer writer 4 = false ∧
    allows (table [word] 8) policy rows 0 buffer writer 4 = false ∧
    allows (table [word] 7) policy rows 1 buffer writer 4 = false := by decide

/- Only unnamed members and bitfields are skipped at this position.
An earlier pointer or a different named integer ends the search. -/
example : resolve (table [{word with name := ""}, {word with bitfield := true}, word] 8)
      policy 7 4 = [field] ∧
    resolve (table [{word with integer := none}, word] 8) policy 7 4 = [] ∧
    resolve (table [{word with name := "other"}, word] 8) policy 7 4 = [] := by decide

example : resolve (table [{word with bitOffset := 33}] 8) policy 7 4 = [] ∧
    resolve (table [{word with integer := some ⟨4, 1, 31⟩}] 8) policy 7 4 = [] ∧
    resolve (table [{word with integer := some ⟨8, 0, 64⟩}] 8) policy 7 4 = [] := by decide

/- The operator grants the second word only. A view rebased four
bytes earlier would write the first word with that same grant. -/
private theorem first_protected : Protected (table [word] 8) policy buffer 0 := by
  refine ⟨by decide, by decide, ?_⟩
  intro id ty selected
  have eq : id = 7 := by simpa [buffer] using ty.symm
  subst id
  have hit := (resolve_iff (field := (⟨7, 0, 4⟩ : Field))).mpr ⟨rfl, selected⟩
  have deny : (⟨7, 0, 4⟩ : Field) ∉ resolve (table [word] 8) policy 7 0 := by decide
  exact deny hit

private def shifted : Buffer := {buffer with base := 4092}

example : Meets shifted 8 writer ∧
    allows (table [word] 8) policy rows 1 shifted writer 4 = true ∧
    ¬ Compatible buffer shifted ∧
    ∃ u, FieldWriter.tick (FieldWriter.code 4) ⟨0, shifted.base, 1, fun _ => 0, false⟩ =
      some (some (4096, 1), u) ∧ Bytes.read u.bytes 4096 ≠ 0 := by
  refine ⟨by decide, by decide, ?_, ?_⟩
  · unfold Compatible
    decide
  · exact ⟨⟨1, shifted.base, 1, Bytes.write (fun _ => 0) 4096 1, false⟩, rfl, by decide⟩

-- The shifted view fails both as a second object and as an argument
-- bound to the original object. An adjacent object is allowed.
example : checkObjects (table [word] 8) [shifted, buffer] = false ∧
    checkObjects (table [word] 8) [buffer, {buffer with base := 4104}] = true ∧
    checkViews twice (fun _ => some (.span ⟨shifted, 8, 8⟩)) [buffer] = false := by decide

example : binds [buffer] {buffer with capacity := 4} = true ∧
    binds [buffer] {buffer with capacity := 9} = false ∧
    binds [buffer] {buffer with writeType := some 8} = false ∧
    binds [{buffer with writable := false}] buffer = false := by decide

private theorem adjacent (mem : Bytes.Memory) (v : FieldWriter.Word) :
    WriteStep (table [word] 8) policy buffer mem (some (4100, FieldWriter.data v))
      (Bytes.write mem 4100 (FieldWriter.data v)) := by
  exact .instruction (a := buffer) (count := 8) (d := writer) (offset := 4)
    (requests := rows) (owner := 1) (program := FieldWriter.code 4)
    (s := ⟨0, buffer.base, v, mem, false⟩)
    (u := ⟨1, buffer.base, v, Bytes.write mem 4100 (FieldWriter.data v), false⟩)
    (.inr (.inr ⟨rfl, rfl⟩)) (by decide) (by decide) (by decide) (by decide)
    (by decide) (.inl ⟨rfl, rfl⟩) rfl rfl

example (mem : Bytes.Memory) (v w : FieldWriter.Word) :
    Bytes.read (Bytes.write (Bytes.write mem 4100 (FieldWriter.data v)) 4100
      (FieldWriter.data w)) 4096 = Bytes.read mem 4096 :=
  protected_read first_protected (.cons (adjacent mem v) (.cons (adjacent _ w) (.nil _)))

end Resident

end Replacement.EBPFOS.SafeCalls.B3
