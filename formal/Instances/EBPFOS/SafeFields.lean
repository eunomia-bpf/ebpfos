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

structure Demand where
  minimum : Nat
  write : Bool
  maximum : Nat := 2^64 - 1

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

/-- Demands are per target. Actuals are per instruction, including
separate nodes for each resolved indirect alternative. Missing evidence
fails a contracted call even if another call to the same target passed. -/
def checkCalls (p : Program) (demand : Nat → Option Demand)
    (args : Nat → Option Span) : Bool :=
  p.nodes.zipIdx.all fun (n, pc) =>
    match n.action with
    | .call target _ =>
      match demand target with
      | none => true
      | some d => (args pc).any fun s => s.accepts d
    | _ => true

variable {p : Program} {demand : Nat → Option Demand} {args : Nat → Option Span}
  {a : Buffer} {count : Nat} {d : Demand}

theorem site_meets (checked : checkCalls p demand args = true) {pc : Nat} {n : Node}
    {target resume} (found : p.nodes[pc]? = some n) (call : n.action = .call target resume)
    (contract : demand target = some d) : ∃ s, args pc = some s ∧ s.lo ≤ s.hi ∧
      ∀ len, s.lo ≤ len → len ≤ s.hi → Meets s.buffer len d := by
  have member : (n, pc) ∈ p.nodes.zipIdx := List.mem_zipIdx_iff_getElem?.mpr found
  have site := List.all_eq_true.mp checked _ member
  cases actual : args pc with
  | none => simp [call, contract, actual] at site
  | some s => exact ⟨s, rfl, (accepts_iff s d).mp (by simpa [call, contract, actual] using site)⟩

/-- The call resolves and its own argument satisfies the target demand,
without relying on the postcondition of a native call. -/
theorem reached_site {b : Boundary} {m u : Machine}
    {native : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop}
    (checked : check p = true) (safe : Admitted p b) (here : Located p b m.pc m.stack)
    (sites : checkCalls p demand args = true)
    (run : ContextTyping.Execution (ContextTyping.Step p native) m u)
    {n : Node} {target resume} (found : p.nodes[u.pc]? = some n)
    (call : n.action = .call target resume) (contract : demand target = some d) :
    ∃ f s, p.functions[target]? = some f ∧ Target p b u.pc target f ∧
      args u.pc = some s ∧ s.lo ≤ s.hi ∧
      ∀ len, s.lo ≤ len → len ≤ s.hi → Meets s.buffer len d := by
  obtain ⟨f, fn, allowed, _⟩ := calls_resolve checked safe here run found call
  obtain ⟨arg, actual, meets⟩ := site_meets sites found call contract
  exact ⟨f, arg, fn, allowed, actual, meets⟩

/-- An unchanged base and count may be passed on with at most the
permission received by this callee. The caller's spare capacity is hidden. -/
def forward (a : Buffer) (count : Nat) (d : Demand) : Buffer :=
  { a with capacity := count, writable := d.write }

theorem forward_sound {next : Demand} (outer : Meets a count d)
    (inner : Meets (forward a count d) count next) : Meets a count next := by
  obtain ⟨nonnull, extent, _, fits, _, permission⟩ := outer
  obtain ⟨_, _, required, _, maximum, forwarded⟩ := inner
  exact ⟨nonnull, extent, required, fits, maximum, fun h => permission (forwarded h)⟩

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
    {pc : Nat} {n : Node} {target resume} (found : p.nodes[pc]? = some n)
    (call : n.action = .call target resume) (contract : demand target = some d)
    {lo hi : Nat} (arg : args pc = some ⟨a, lo, hi⟩) (low : lo ≤ count) (high : count ≤ hi) : Meets a count d := by
  obtain ⟨s, lookup, _, all⟩ := site_meets sites found call contract
  have eq := Option.some.inj (lookup.symm.trans arg)
  subst s
  exact all count low high

/-- A certified load can use a read-only argument. Every loaded byte is
readable and the instruction leaves the entire backing memory unchanged. -/
theorem load_frame {readable : Nat → Prop} (sites : checkCalls p demand args = true)
    {pc : Nat} {n : Node} {target resume} (found : p.nodes[pc]? = some n)
    (call : n.action = .call target resume) (contract : demand target = some d)
    {lo hi : Nat} (arg : args pc = some ⟨a, lo, hi⟩) (low : lo ≤ count) (high : count ≤ hi)
    (live : ∀ i, i < a.capacity → readable (a.base.toNat + i))
    (inside : offset + 4 ≤ d.minimum) (aligned : (a.base.toNat + offset) % 4 = 0)
    {program s u event} (certificate : FieldReader.Certificate program offset)
    (valid : FieldReader.Invariant s) (argument : s.argument = a.base)
    (actual : FieldReader.tick program s = some (event, u)) :
    u.bytes = s.bytes ∧
      ∀ i, i < 4 → readable ((s.argument + BitVec.ofNat 64 offset).toNat + i) := by
  have borrow := read_borrow (actual_meets sites found call contract arg low high) live inside aligned
  have extent : s.argument.toNat + count ≤ 2^64 := argument.symm ▸ borrow.extent
  have effect := FieldReader.instruction_refines certificate valid count extent borrow.field actual
  rw [argument]
  exact ⟨effect.2.1, FieldReader.access_readable borrow⟩

/-- Even with arbitrary component requests, every byte changed by the
certified instruction is live, writable and covered by an operator grant. -/
theorem store_frame {writable : Nat → Prop} (sites : checkCalls p demand args = true)
    {pc : Nat} {n : Node} {target resume} (found : p.nodes[pc]? = some n)
    (call : n.action = .call target resume) (contract : demand target = some d)
    {lo hi : Nat} (arg : args pc = some ⟨a, lo, hi⟩) (low : lo ≤ count) (high : count ≤ hi)
    (live : a.writable = true → ∀ i, i < a.capacity → writable (a.base.toNat + i))
    (inside : offset + 4 ≤ d.minimum) (aligned : (a.base.toNat + offset) % 4 = 0)
    (ok : writeAllowed grants requests target a d offset = true)
    {program s u event} (certificate : FieldWriter.Certificate program offset)
    (valid : FieldWriter.Invariant s) (argument : s.argument = a.base)
    (actual : FieldWriter.tick program s = some (event, u)) :
    ∀ point, ¬ (writable point ∧ Authorized grants a point) → u.bytes point = s.bytes point := by
  have borrow := write_borrow (actual_meets sites found call contract arg low high) live inside aligned ok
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
  checkCalls twice (fun _ => some d) (fun pc => if pc = 0 then some ⟨buffer, 8, 8⟩ else second)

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
