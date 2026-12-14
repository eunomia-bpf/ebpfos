import Instances.EBPFOS.SafeCalls
import Instances.EBPFOS.FieldWriter

/-! Call-site contracts and B3 authority for certified word accesses.
The verifier supplies a live span for each resolved call node. Only a
trusted, owned base pointing into a resident type carries a write type.
The operator's integer fields are resolved against the fixed base layout. -/
namespace Replacement.EBPFOS.SafeCalls.B3

open ContextTyping

structure Argument where
  base : BitVec 64
  capacity : Nat
  count : Nat
  writable : Bool
  writeType : Option Nat

structure Demand where
  minimum : Nat
  write : Bool

/-- A nonnull buffer may have length zero. The caller proves the actual
length fits the backing span. The body must fit its declared minimum. -/
def Meets (a : Argument) (d : Demand) : Prop :=
  a.base.toNat ≠ 0 ∧ a.base.toNat + a.capacity ≤ 2^64 ∧
  d.minimum ≤ a.count ∧ a.count ≤ a.capacity ∧ (d.write = true → a.writable = true)

instance (a : Argument) (d : Demand) : Decidable (Meets a d) := by
  unfold Meets
  infer_instance

/-- Demands are per target. Actuals are per instruction, including
separate nodes for each resolved indirect alternative. Missing evidence
fails a contracted call even if another call to the same target passed. -/
def checkCalls (p : Program) (demand : Nat → Option Demand)
    (args : Nat → Option Argument) : Bool :=
  p.nodes.zipIdx.all fun (n, pc) =>
    match n.action with
    | .call target _ =>
      match demand target with
      | none => true
      | some d => (args pc).any fun a => decide (Meets a d)
    | _ => true

variable {p : Program} {demand : Nat → Option Demand} {args : Nat → Option Argument}
  {a : Argument} {d : Demand}

theorem site_meets (checked : checkCalls p demand args = true) {pc : Nat} {n : Node}
    {target resume} (found : p.nodes[pc]? = some n) (call : n.action = .call target resume)
    (contract : demand target = some d) : ∃ arg, args pc = some arg ∧ Meets arg d := by
  have member : (n, pc) ∈ p.nodes.zipIdx := List.mem_zipIdx_iff_getElem?.mpr found
  have site := List.all_eq_true.mp checked _ member
  cases actual : args pc with
  | none => simp [call, contract, actual] at site
  | some arg => exact ⟨arg, rfl, by simpa [call, contract, actual] using site⟩

/-- The call resolves and its own argument satisfies the target demand,
without relying on the postcondition of a native call. -/
theorem reached_site {b : Boundary} {m u : Machine}
    {native : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop}
    (checked : check p = true) (safe : Admitted p b) (here : Located p b m.pc m.stack)
    (sites : checkCalls p demand args = true)
    (run : ContextTyping.Execution (ContextTyping.Step p native) m u)
    {n : Node} {target resume} (found : p.nodes[u.pc]? = some n)
    (call : n.action = .call target resume) (contract : demand target = some d) :
    ∃ f arg, p.functions[target]? = some f ∧ Target p b u.pc target f ∧
      args u.pc = some arg ∧ Meets arg d := by
  obtain ⟨f, fn, allowed, _⟩ := calls_resolve checked safe here run found call
  obtain ⟨arg, actual, meets⟩ := site_meets sites found call contract
  exact ⟨f, arg, fn, allowed, actual, meets⟩

/-- An unchanged base and count may be passed on with at most the
permission received by this callee. The caller's spare capacity is hidden. -/
def forward (a : Argument) (d : Demand) : Argument :=
  { a with capacity := a.count, writable := d.write }

theorem forward_sound {next : Demand} (outer : Meets a d)
    (inner : Meets (forward a d) next) : Meets a next := by
  obtain ⟨nonnull, extent, _, fits, permission⟩ := outer
  obtain ⟨_, _, required, _, forwarded⟩ := inner
  exact ⟨nonnull, extent, required, fits, fun h => permission (forwarded h)⟩

structure Field where
  typeId : Nat
  offset : Nat
  size : Nat
  deriving DecidableEq

/-- The component requests an exact field for one subprogram. Requests
never populate the operator's grant table. -/
def writeAllowed (grants : List Field) (requests : List (Nat × Field))
    (owner : Nat) (a : Argument) (d : Demand) (offset : Nat) : Bool :=
  match a.writeType with
  | none => false
  | some id =>
    let field : Field := ⟨id, offset, 4⟩
    d.write && decide (field ∈ grants) && decide ((owner, field) ∈ requests)

/-- Byte authority depends only on the resident type, object base and
operator grants. A different component request cannot enlarge it. -/
def Authorized (grants : List Field) (a : Argument) (point : Nat) : Prop :=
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
theorem read_borrow {readable : Nat → Prop} (meets : Meets a d)
    (live : ∀ i, i < a.capacity → readable (a.base.toNat + i))
    (inside : offset + 4 ≤ d.minimum) (aligned : (a.base.toNat + offset) % 4 = 0) :
    FieldReader.Borrow readable a.base a.count offset := by
  obtain ⟨_, extent, lo, hi, _⟩ := meets
  exact ⟨by omega, by omega, aligned, fun i h => live i (by omega)⟩

theorem write_borrow {writable : Nat → Prop} (meets : Meets a d)
    (live : a.writable = true → ∀ i, i < a.capacity → writable (a.base.toNat + i))
    (inside : offset + 4 ≤ d.minimum) (aligned : (a.base.toNat + offset) % 4 = 0)
    (ok : writeAllowed grants requests owner a d offset = true) :
    FieldWriter.Borrow writable (Authorized grants a) a.base a.count offset := by
  obtain ⟨write, id, ty, grant, _⟩ := exact_grant ok
  obtain ⟨_, extent, lo, hi, permission⟩ := meets
  exact ⟨by omega, by omega, aligned, fun i h => live (permission write) i (by omega),
    fun i h => ⟨id, offset, i, ty, grant, h, rfl⟩⟩

private theorem actual_meets (sites : checkCalls p demand args = true)
    {pc : Nat} {n : Node} {target resume} (found : p.nodes[pc]? = some n)
    (call : n.action = .call target resume) (contract : demand target = some d)
    (arg : args pc = some a) : Meets a d := by
  obtain ⟨value, lookup, meets⟩ := site_meets sites found call contract
  exact Option.some.inj (lookup.symm.trans arg) ▸ meets

/-- A certified load can use a read-only argument. Every loaded byte is
readable and the instruction leaves the entire backing memory unchanged. -/
theorem load_frame {readable : Nat → Prop} (sites : checkCalls p demand args = true)
    {pc : Nat} {n : Node} {target resume} (found : p.nodes[pc]? = some n)
    (call : n.action = .call target resume) (contract : demand target = some d)
    (arg : args pc = some a)
    (live : ∀ i, i < a.capacity → readable (a.base.toNat + i))
    (inside : offset + 4 ≤ d.minimum) (aligned : (a.base.toNat + offset) % 4 = 0)
    {program s u event} (certificate : FieldReader.Certificate program offset)
    (valid : FieldReader.Invariant s) (argument : s.argument = a.base)
    (actual : FieldReader.tick program s = some (event, u)) :
    u.bytes = s.bytes ∧
      ∀ i, i < 4 → readable ((s.argument + BitVec.ofNat 64 offset).toNat + i) := by
  have borrow := read_borrow (actual_meets sites found call contract arg) live inside aligned
  have extent : s.argument.toNat + a.count ≤ 2^64 := argument.symm ▸ borrow.extent
  have effect := FieldReader.instruction_refines certificate valid a.count extent borrow.field actual
  rw [argument]
  exact ⟨effect.2.1, FieldReader.access_readable borrow⟩

/-- Even with arbitrary component requests, every byte changed by the
certified instruction is live, writable and covered by an operator grant. -/
theorem store_frame {writable : Nat → Prop} (sites : checkCalls p demand args = true)
    {pc : Nat} {n : Node} {target resume} (found : p.nodes[pc]? = some n)
    (call : n.action = .call target resume) (contract : demand target = some d)
    (arg : args pc = some a)
    (live : a.writable = true → ∀ i, i < a.capacity → writable (a.base.toNat + i))
    (inside : offset + 4 ≤ d.minimum) (aligned : (a.base.toNat + offset) % 4 = 0)
    (ok : writeAllowed grants requests target a d offset = true)
    {program s u event} (certificate : FieldWriter.Certificate program offset)
    (valid : FieldWriter.Invariant s) (argument : s.argument = a.base)
    (actual : FieldWriter.tick program s = some (event, u)) :
    ∀ point, ¬ (writable point ∧ Authorized grants a point) → u.bytes point = s.bytes point := by
  have borrow := write_borrow (actual_meets sites found call contract arg) live inside aligned ok
  have both : FieldWriter.Borrow writable (fun i => writable i ∧ Authorized grants a i)
      s.argument a.count offset := by
    rw [argument]
    refine ⟨borrow.extent, borrow.field, borrow.aligned, borrow.live, ?_⟩
    intro i small
    have pair := FieldWriter.access_authorized borrow i small
    rwa [Bytes.address_no_wrap a.base offset a.count borrow.extent borrow.field] at pair
  exact FieldWriter.instruction_scope_frame certificate valid _ _ both
    (fun _ h deny => deny h) actual

/- The same global function is called twice with separately checked
counts. A nonnull empty span is allowed for a body requiring no bytes. -/
private def task : ContextTyping.State := ⟨.task, true, false, [], []⟩
private def twice : Program :=
  ⟨[], [⟨task, task, 0, false, false⟩, ⟨task, task, 3, false, false⟩],
    [⟨0, task, .call 1 1⟩, ⟨0, task, .call 1 2⟩, ⟨0, task, .ret⟩, ⟨1, task, .ret⟩]⟩

private def buffer : Argument := ⟨4096, 8, 8, true, some 7⟩
private def reader : Demand := ⟨0, false⟩
private def writer : Demand := ⟨8, true⟩
private def accepts (d : Demand) (second : Option Argument) : Bool :=
  checkCalls twice (fun _ => some d) (fun pc => if pc = 0 then some buffer else second)

example : check twice = true ∧ accepts writer (some buffer) = true := by decide
example : accepts reader (some {buffer with count := 0}) = true := by decide
example : accepts reader (some {buffer with base := 0, count := 0}) = false := by decide
example : accepts reader (some {buffer with count := 9}) = false := by decide
example : accepts writer (some {buffer with count := 7}) = false := by decide
example : accepts writer none = false := by decide
example : accepts writer (some (forward buffer reader)) = false := by decide
example : accepts reader (some {buffer with base := BitVec.ofNat 64 (2^64 - 4)}) = false := by decide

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
