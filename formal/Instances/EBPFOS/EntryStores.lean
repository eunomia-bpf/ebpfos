import Core.Objects
import Instances.EBPFOS.SafeFrames
import Instances.EBPFOS.SafeEntry
import Instances.EBPFOS.SafeFields

/-! Word stores through a typed entry argument. The prototype, optional
enclosing type and field layout come from the same resident snapshot.
A direct entry without a promotion keeps its prototype extent. -/
namespace Replacement.EBPFOS.EntryStores

open SafeCalls

/-- The entry key distinguishes direct entries and callback slots.
Type identities and all byte sizes come from the resident records. -/
structure Context where
  prototype : SafeEntry.Entry → Option Nat
  promote : SafeEntry.Entry → Nat → Option SafeEntry.Promotion
  layout : Nat → Option B3.Resident.Record

def Context.bounds (c : Context) : SafeEntry.Resident :=
  ⟨c.prototype, c.promote, fun id => (c.layout id).map (·.bytes)⟩

def Context.objectType (c : Context) (e : SafeEntry.Entry) : Option Nat := do
  let src ← c.prototype e
  return ((c.promote e src).map (·.target)).getD src

/-- The instruction displacement is relative to the argument. Both
the owner request and the operator grant use the enclosing object.
Spare capacity in the backing buffer does not enlarge the entry view. -/
def check (c : Context) (e : SafeEntry.Entry) (a : B3.Buffer)
    (policy : List (String × String)) (requests : List (Nat × B3.Field))
    (owner off : Nat) : Bool :=
  (c.bounds.resolve e).any fun v =>
    let index := v.offset + off
    let demand : B3.Demand := ⟨index + 4, true, 2^64 - 1⟩
    decide (a.writeType = c.objectType e) &&
    decide (B3.Meets a v.size demand) &&
    decide ((a.base.toNat + index) % 4 = 0) &&
    B3.Resident.allows c.layout policy requests owner a demand index

variable {c : Context} {e : SafeEntry.Entry} {a : B3.Buffer}
  {policy : List (String × String)} {requests : List (Nat × B3.Field)}
  {owner off : Nat}

/-- The exact acceptance conditions include a type match even when two
records have identical byte sizes and identically positioned members. -/
theorem check_iff :
    check c e a policy requests owner off = true ↔
    ∃ v id, c.bounds.resolve e = some v ∧ c.objectType e = some id ∧
      a.writeType = some id ∧ a.writable = true ∧ a.base.toNat ≠ 0 ∧
      a.base.toNat + a.capacity ≤ 2^64 ∧ v.size ≤ a.capacity ∧
      v.offset + off + 4 ≤ v.size ∧ (a.base.toNat + (v.offset + off)) % 4 = 0 ∧
      B3.Resident.Selected c.layout policy id (v.offset + off) ∧
      (owner, ⟨id, v.offset + off, 4⟩) ∈ requests := by
  cases view : c.bounds.resolve e with
  | none => simp [check, view]
  | some v =>
    simp only [check, view, Option.any_some, Bool.and_eq_true, decide_eq_true_eq,
      B3.Resident.allows_iff, Option.some.injEq]
    constructor
    · rintro ⟨⟨⟨same, nonnull, extent, inside, capacity, _, rights⟩, aligned⟩,
        _, id, ty, grant, row⟩
      exact ⟨v, id, rfl, same.symm.trans ty, ty, rights rfl, nonnull, extent, capacity,
        inside, aligned, grant, row⟩
    · rintro ⟨_, id, rfl, resolved, ty, rights, nonnull, extent, capacity, inside, aligned, grant, row⟩
      exact ⟨⟨⟨ty.trans resolved.symm, nonnull, extent, inside, capacity, by
        change _ ≤ 2^64 - 1
        omega, fun _ => rights⟩, aligned⟩, trivial, id, ty, grant, row⟩

/-- A write cannot skip the bounds needed for a load at the same
displacement, whatever grants and requests accompany the submission. -/
theorem read_bounds (ok : check c e a policy requests owner off = true) :
    SafeEntry.check c.bounds e ⟨0, 0⟩ (FieldReader.load off) = true := by
  obtain ⟨v, _, view, _, _, _, _, _, _, inside, _⟩ := check_iff.mp ok
  simp [SafeEntry.check, view, FieldReader.load, SafeEntry.loadWidth, SafeEntry.fits,
    SafeEntry.Range.rebase]
  omega

/-- Crossing the prototype end requires a larger resident type granted
at this entry. The selected field must belong to that very type. -/
theorem requires_promotion {src : Nat} {record : B3.Resident.Record}
    (ok : check c e a policy requests owner off = true)
    (proto : c.prototype e = some src) (found : c.layout src = some record)
    (outside : record.bytes < off + 4) :
    ∃ g, c.promote e src = some g ∧ g.target ≠ src ∧ a.writeType = some g.target ∧
      B3.Resident.Selected c.layout policy g.target (g.offset + off) ∧
      (owner, ⟨g.target, g.offset + off, 4⟩) ∈ requests := by
  have shape : c.bounds.size src = some record.bytes := by simp [Context.bounds, found]
  obtain ⟨g, bytes, promoted, other, size, fits, _⟩ :=
    SafeEntry.larger_view (width := 4) (read_bounds ok) proto shape rfl (by
      simp [SafeEntry.fits, FieldReader.load]; omega)
  obtain ⟨v, id, view, resolved, ty, _, _, _, _, _, _, grant, row⟩ := check_iff.mp ok
  change c.promote e src = some g at promoted
  have same : g.target = id := by simpa [Context.objectType, proto, promoted] using resolved
  subst id
  have equal : v.offset = g.offset := by
    have source : c.bounds.prototype e = some src := proto
    have parent : c.bounds.promote e src = some g := promoted
    by_cases zero : record.bytes = 0
    · simp [SafeEntry.Resident.resolve, source, shape, zero] at view
    simp [SafeEntry.Resident.resolve, source, shape, zero, parent, size, fits] at view
    rw [← view]
  rw [equal] at grant row
  exact ⟨g, promoted, other, ty, grant, row⟩

/-- A certified STXW either leaves memory unchanged on exit or writes
the selected word at the exact rebased address. The conclusion records
the store even when its value equals the previous contents. -/
theorem instruction {program : FieldWriter.Program} {s u : FieldWriter.Machine}
    {event : Option FieldWriter.Event} {v : SafeEntry.View}
    (ok : check c e a policy requests owner off = true)
    (view : c.bounds.resolve e = some v)
    (bound : s.argument = a.base + BitVec.ofNat 64 v.offset)
    (cert : FieldWriter.Certificate program off) (valid : FieldWriter.Invariant s)
    (step : FieldWriter.tick program s = some (event, u)) :
    let start := a.base.toNat + (v.offset + off)
    (event = none ∧ u.bytes = s.bytes) ∨
    (∃ id, c.objectType e = some id ∧ a.writeType = some id ∧ a.writable = true ∧
      B3.Resident.Selected c.layout policy id (v.offset + off) ∧
      (owner, ⟨id, v.offset + off, 4⟩) ∈ requests ∧
      start + 4 ≤ a.base.toNat + v.size ∧ start + 4 ≤ 2^64 ∧
      event = some (start, FieldWriter.data s.value) ∧
      Bytes.read u.bytes start = FieldWriter.data s.value ∧
      ∀ point, point < start ∨ start + 4 ≤ point → u.bytes point = s.bytes point) := by
  obtain ⟨w, id, other, resolved, ty, rights, _, extent, capacity, inside, _, grant, row⟩ :=
    check_iff.mp ok
  have eq := Option.some.inj (other.symm.trans view)
  subst w
  have arg := (SafeEntry.recover_base view (by omega) bound).1
  rcases FieldWriter.instruction_effect cert valid (v.size - v.offset)
    (by omega) (by omega) step with exit | ⟨issued, written⟩
  · exact Or.inl exit
  rw [arg, Nat.add_assoc] at issued written
  exact Or.inr ⟨id, resolved, ty, rights, grant, row, by omega, by omega, issued,
    by rw [written, Bytes.write_read], fun point outside => by
      rw [written]; exact Bytes.write_frame _ _ _ _ outside⟩

/-- A caller supplies a live, word-aligned object of the resolved type.
The address, capacity and contents need not be known at publication. -/
structure Binding (c : Context) (e : SafeEntry.Entry) (v : SafeEntry.View)
    (a : B3.Buffer) : Prop where
  view : c.bounds.resolve e = some v
  typed : a.writeType = c.objectType e
  rights : a.writable = true
  nonnull : a.base.toNat ≠ 0
  aligned : a.base.toNat % 4 = 0
  capacity : v.size ≤ a.capacity
  extent : a.base.toNat + a.capacity ≤ 2^64

/-- Changing the address or unused capacity cannot affect permission. -/
theorem relocate {b : B3.Buffer} {v : SafeEntry.View}
    (ok : check c e a policy requests owner off = true)
    (aligned : a.base.toNat % 4 = 0) (live : Binding c e v b) :
    check c e b policy requests owner off = true := by
  obtain ⟨u, id, view, type, _, _, _, _, _, inside, start, grant, row⟩ := check_iff.mp ok
  have eq := Option.some.inj (view.symm.trans live.view)
  subst u
  refine check_iff.mpr ⟨v, id, live.view, type, live.typed.trans type, live.rights,
    live.nonnull, live.extent, live.capacity, inside, ?_, grant, row⟩
  have := live.aligned
  omega

/-- Four is the least nonzero aligned address. A minimum-size buffer
there witnesses that the entry can have a live binding at all. -/
def admits (c : Context) (e : SafeEntry.Entry) (policy : List (String × String))
    (requests : List (Nat × B3.Field)) (owner off : Nat) : Bool :=
  (c.bounds.resolve e).any fun v =>
    check c e ⟨4, v.size, true, c.objectType e⟩ policy requests owner off

theorem admits_iff :
    admits c e policy requests owner off = true ↔
      ∃ a : B3.Buffer, a.base.toNat % 4 = 0 ∧ check c e a policy requests owner off = true := by
  have four : (4 : BitVec 64).toNat % 4 = 0 := by decide
  constructor
  · intro ok
    cases h : c.bounds.resolve e with
    | none => simp [admits, h] at ok
    | some v =>
      exact ⟨⟨4, v.size, true, c.objectType e⟩, four, by simpa [admits, h] using ok⟩
  · rintro ⟨a, aligned, ok⟩
    obtain ⟨v, _, view, _, _, _, nonnull, extent, capacity, _⟩ := check_iff.mp ok
    rw [admits, view, Option.any_some]
    apply relocate ok aligned (v := v)
    have nonzero : (4 : BitVec 64).toNat ≠ 0 := by decide
    refine ⟨view, rfl, rfl, nonzero, four, Nat.le_refl _, ?_⟩
    change 4 + v.size ≤ 2^64
    omega

/-- One writer body, one owner and one displacement across the complete
nonempty list of registrations. Each entry rebases the field separately. -/
def publish (c : Context) (entries : List SafeEntry.Entry) (program : FieldWriter.Program)
    (policy : List (String × String)) (requests : List (Nat × B3.Field))
    (owner off : Nat) : Bool :=
  decide (FieldWriter.Certificate program off) && !entries.isEmpty &&
    entries.all fun entry => admits c entry policy requests owner off

variable {entries : List SafeEntry.Entry} {program : FieldWriter.Program}

theorem publish_iff :
    publish c entries program policy requests owner off = true ↔
      FieldWriter.Certificate program off ∧ entries ≠ [] ∧
      ∀ e ∈ entries, ∃ a : B3.Buffer, a.base.toNat % 4 = 0 ∧
        check c e a policy requests owner off = true := by
  simp [publish, List.all_eq_true, admits_iff, and_assoc]

/-- A published body executes the selected store once and exits. The
argument may point to a different subobject at each registration. -/
theorem shared_execution {v : SafeEntry.View}
    (ok : publish c entries program policy requests owner off = true)
    (member : e ∈ entries) (live : Binding c e v a)
    (bytes : Bytes.Memory) (value : FieldWriter.Word) :
    let arg := a.base + BitVec.ofNat 64 v.offset
    let start := a.base.toNat + (v.offset + off)
    ∃ id, a.writeType = some id ∧ B3.Resident.Selected c.layout policy id (v.offset + off) ∧
      (owner, ⟨id, v.offset + off, 4⟩) ∈ requests ∧
      start + 4 ≤ a.base.toNat + v.size ∧ start + 4 ≤ 2^64 ∧
      Execution (FieldWriter.Step program) ⟨0, arg, value, bytes, false⟩
        [(start, FieldWriter.data value)]
        ⟨2, arg, value, Bytes.write bytes start (FieldWriter.data value), true⟩ := by
  obtain ⟨cert, _, all⟩ := publish_iff.mp ok
  obtain ⟨_, aligned, accepted⟩ := all e member
  obtain ⟨u, id, view, _, ty, _, _, extent, capacity, inside, _, grant, row⟩ :=
    check_iff.mp (relocate accepted aligned live)
  have eq := Option.some.inj (view.symm.trans live.view)
  subst u
  dsimp only
  refine ⟨id, ty, grant, row, by omega, by omega, ?_⟩
  have arg := (SafeEntry.recover_base (base := a.base) live.view (by omega)
    (arg := a.base + BitVec.ofNat 64 v.offset) rfl).1
  have run := FieldWriter.field_execution cert bytes (a.base + BitVec.ofNat 64 v.offset)
    value (v.size - v.offset) (by omega) (by omega)
  rw [arg, Nat.add_assoc] at run
  exact run

variable {objects : List B3.Buffer} {arg : FieldWriter.Word}

private def matchesArg (c : Context) (e : SafeEntry.Entry) (v : SafeEntry.View)
    (arg : FieldWriter.Word) (obj : B3.Buffer) : Bool :=
  decide (obj.base = arg - BitVec.ofNat 64 v.offset ∧ obj.writeType = c.objectType e ∧
    obj.writable = true ∧ obj.base.toNat % 4 = 0 ∧ v.size ≤ obj.capacity)

private theorem argument_eq {v : SafeEntry.View}
    (addr : arg.toNat = a.base.toNat + v.offset) :
    arg = a.base + BitVec.ofNat 64 v.offset := by
  have small : v.offset < 2^64 := by omega
  apply BitVec.eq_of_toNat_eq
  rw [BitVec.toNat_add, BitVec.toNat_ofNat, Nat.mod_eq_of_lt small]
  omega

/-- Resolve the enclosing base from the argument and resident offset.
The caller supplies neither a candidate buffer nor its permissions.
This is a relation to the resident table, not a call-path search. -/
def lookup (c : Context) (e : SafeEntry.Entry) (objects : List B3.Buffer)
    (arg : FieldWriter.Word) : Option B3.Buffer := do
  let v ← c.bounds.resolve e
  objects.find? (matchesArg c e v arg)

/-- Subtraction uses word arithmetic. A matching live object contains
the original argument at the prescribed offset without wraparound. -/
theorem lookup_iff (checked : B3.Resident.checkObjects c.layout objects = true) :
    lookup c e objects arg = some a ↔
      a ∈ objects ∧ ∃ v, Binding c e v a ∧ arg.toNat = a.base.toNat + v.offset := by
  cases view : c.bounds.resolve e with
  | none =>
    constructor
    · simp [lookup, view]
    · rintro ⟨_, v, bound, _⟩
      have := bound.view
      simp [view] at this
  | some v =>
    rw [lookup, view]
    change objects.find? (matchesArg c e v arg) = some a ↔ _
    have valid := (B3.Resident.checkObjects_iff.mp checked).1
    constructor
    · intro found
      have seen := List.mem_of_find?_eq_some found
      have matched := List.find?_some found
      simp only [matchesArg, decide_eq_true_eq] at matched
      obtain ⟨base, ty, rights, aligned, cap⟩ := matched
      obtain ⟨nonnull, _, extent, _⟩ := valid a seen
      refine ⟨seen, v, ⟨view, ty, rights, nonnull, aligned, cap, extent⟩, ?_⟩
      have addr : arg = a.base + BitVec.ofNat 64 v.offset := by
        rw [base, BitVec.sub_add_cancel]
      exact (SafeEntry.recover_base view (by omega) addr).1
    · rintro ⟨seen, u, bound, addr⟩
      have eq := Option.some.inj (view.symm.trans bound.view)
      subst u
      have base : a.base = arg - BitVec.ofNat 64 v.offset := by
        rw [argument_eq addr, BitVec.add_sub_cancel]
      generalize hit : objects.find? (matchesArg c e v arg) = result
      cases result with
      | none =>
        exfalso
        apply List.find?_eq_none.mp hit a seen
        simp only [matchesArg, decide_eq_true_eq]
        exact ⟨base, bound.typed, bound.rights, bound.aligned, bound.capacity⟩
      | some b =>
        have member := List.mem_of_find?_eq_some hit
        have matched := List.find?_some hit
        simp only [matchesArg, decide_eq_true_eq] at matched
        have same : b.base = a.base := matched.1.trans base.symm
        have positive := (valid a seen).2.1
        have other := (valid b member).2.1
        exact congrArg some (B3.Resident.overlap_unique checked member seen
          (by rw [same]; omega) (by rw [same]; omega))

/-- From the actual argument register and a checked table, any issued
store has one writable owner. Even a partial overlap with any other
listed object is excluded independently of the stored value. -/
theorem resident_instruction {s u : FieldWriter.Machine} {event : Option FieldWriter.Event}
    (ok : publish c entries program policy requests owner off = true)
    (member : e ∈ entries) (checked : B3.Resident.checkObjects c.layout objects = true)
    (found : lookup c e objects s.argument = some a)
    (valid : FieldWriter.Invariant s) (step : FieldWriter.tick program s = some (event, u)) :
    let start := s.argument.toNat + off
    a ∈ objects ∧ a.writable = true ∧
    ((event = none ∧ u.bytes = s.bytes) ∨
      ∃ id index, a.writeType = some id ∧ start = a.base.toNat + index ∧
        index + 4 ≤ a.capacity ∧ B3.Resident.Selected c.layout policy id index ∧
        (owner, ⟨id, index, 4⟩) ∈ requests ∧
        event = some (start, FieldWriter.data s.value) ∧
        Bytes.read u.bytes start = FieldWriter.data s.value ∧
        ∀ b ∈ objects, b ≠ a →
          (start + 4 ≤ b.base.toNat ∨ b.base.toNat + b.capacity ≤ start) ∧
          ∀ i, i < b.capacity → u.bytes (b.base.toNat + i) = s.bytes (b.base.toNat + i)) := by
  obtain ⟨seen, v, live, addr⟩ := (lookup_iff checked).mp found
  obtain ⟨cert, _, all⟩ := publish_iff.mp ok
  obtain ⟨_, aligned, accepted⟩ := all e member
  refine ⟨seen, live.rights, ?_⟩
  rcases instruction (relocate accepted aligned live) live.view (argument_eq addr)
    cert valid step with exit | ⟨id, _, ty, _, grant, row, inside, _, issued, read, frame⟩
  · exact .inl exit
  have cap := live.capacity
  rw [addr, Nat.add_assoc]
  refine .inr ⟨id, v.offset + off, ty, rfl, by omega, grant, row, issued, read, ?_⟩
  intro b hit different
  have disjoint : a.base.toNat + (v.offset + off) + 4 ≤ b.base.toNat ∨
      b.base.toNat + b.capacity ≤ a.base.toNat + (v.offset + off) := by
    apply Classical.byContradiction
    intro overlap
    exact different (B3.Resident.overlap_unique checked hit seen (by omega) (by omega))
  exact ⟨disjoint, fun i h => frame _ (by omega)⟩

namespace Retention

open ContextTyping

/-- The B2 resource name and the allocation identifier refer to the
same object. At each ownership transition, a held reference must be
backed by a real reference to that allocation. Its slot may change.
Record every resulting world, including steps with no visible event. -/
inductive History (p : Program)
    (native : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop)
    (body : Body) (name : String) (id : Nat) :
    Machine → Objects.World → List Objects.World → Machine → Objects.World → Prop where
  | done (m w) : History p native body name id m w [] m w
  | instruction {m n u w z worlds} :
      ContextTyping.Step p native m n →
      History p native body name id n w worlds u z →
      History p native body name id m w worlds u z
  | change {m u w next z worlds event} :
      Objects.Step body w event next →
      (B2.HasRef p m.state name → ∃ ref, w.references ref = some id) →
      History p native body name id m next worlds u z →
      History p native body name id m w (next :: worlds) u z

variable {p : Program}
  {native : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop}
  {body : Body} {name : String} {id : Nat} {m u : Machine}
  {w z : Objects.World} {worlds : List Objects.World} {d : Objects.Descriptor}

theorem History.execution (run : History p native body name id m w worlds u z) :
    ContextTyping.Execution (ContextTyping.Step p native) m u := by
  induction run with
  | done => exact .nil _
  | instruction step _ ih => exact .cons step ih
  | change _ _ _ ih => exact ih

/-- A reference at the use site suffices to protect the descriptor at
every intermediate state. Checking the two endpoints alone would allow
destruction and creation with the same layout at the same address. -/
theorem descriptor_history (checked : ContextTyping.check p = true)
    (balance : B2.balanced p = true) (effects : NativeSound native) (typed : Typed p m)
    (wf : Objects.WellFormed w) (live : w.objects id = some d)
    (run : History p native body name id m w worlds u z) (held : B2.HasRef p u.state name) :
    z.objects id = some d ∧ ∀ t ∈ worlds, t.objects id = some d := by
  induction run with
  | done => exact ⟨live, by simp⟩
  | instruction step _ ih => exact ih (checked_step checked effects typed step) wf live held
  | @change m u w next z worlds event step covers rest ih =>
    have before := B2.reference_origin checked balance effects typed rest.execution held
    obtain ⟨ref, found⟩ := covers before
    obtain ⟨_, old, kept⟩ := Objects.reference_keeps_object wf step ref id found
    have same : next.objects id = some d := kept.trans (old.symm.trans live)
    obtain ⟨last, later⟩ := ih typed (Objects.preservation wf step) same held
    exact ⟨last, List.forall_mem_cons.mpr ⟨same, later⟩⟩

/-- The allocation's descriptor fixes the buffer for this lifetime.
Other allocations, their positions in the table and their permissions
can change. Each snapshot must still describe the live allocations. -/
theorem retained_lookup (checked : ContextTyping.check p = true)
    (balance : B2.balanced p = true) {b : SafeCalls.Boundary} (safe : Admitted p b)
    (effects : NativeSound native) {fn : Nat} {f : ContextTyping.Function} {entry : Node}
    (function : p.functions[fn]? = some f) (start : p.nodes[f.entry]? = some entry)
    (owner : entry.owner = fn) (localBody : f.external = false)
    (tier : b.member fn = some .verified) (borrowed : B2.HasRef p f.before name)
    (wf : Objects.WellFormed w) (live : w.objects id = some d)
    (run : History p native body name id ⟨f.entry, f.before, []⟩ w worlds u z)
    {table : Objects.World → List B3.Buffer} {buffer : Objects.Descriptor → B3.Buffer}
    (tables : ∀ t ∈ w :: z :: worlds, B3.Resident.checkObjects c.layout (table t) = true)
    (represents : ∀ t ∈ z :: worlds, ∀ desc, t.objects id = some desc → buffer desc ∈ table t)
    (initial : lookup c e (table w) arg = some (buffer d)) :
    ∀ t ∈ z :: worlds, t.objects id = some d ∧ lookup c e (table t) arg = some (buffer d) := by
  have held := (B2.reference_objects checked balance safe effects function start owner
    localBody tier run.execution name).mpr borrowed
  have before : entry.before = f.before := by
    simpa [localBody, start] using (Bool.and_eq_true_iff.mp (checked_function checked function)).2
  have typed : Typed p ⟨f.entry, f.before, []⟩ := ⟨⟨entry, start, before.symm⟩, by simp⟩
  have kept : ∀ t ∈ z :: worlds, t.objects id = some d :=
    List.forall_mem_cons.mpr (descriptor_history checked balance effects typed wf live run held)
  obtain ⟨_, binding⟩ := (lookup_iff (tables w (by simp))).mp initial
  intro t seen
  have same := kept t seen
  exact ⟨same, (lookup_iff (tables t (List.mem_cons_of_mem _ seen))).mpr
    ⟨represents t seen d same, binding⟩⟩

end Retention

end Replacement.EBPFOS.EntryStores
