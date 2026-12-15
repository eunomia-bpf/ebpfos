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

private theorem actual_meets (sites : checkCalls p demand args = true)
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

end Replacement.EBPFOS.SafeCalls.B3
