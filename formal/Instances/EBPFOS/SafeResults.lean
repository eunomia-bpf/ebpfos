import Instances.EBPFOS.SafeCalls
import Instances.EBPFOS.FieldReader

/-! Read-only byte results for local functions. The analysis supplies the
possible origins at each return, including the precise producing call for
a forwarded result. The submitted result sizes do not supply storage facts. -/
namespace Replacement.EBPFOS.SafeCalls.ReadOnly

open ContextTyping

structure Span where
  size : Nat
  kernel : Bool
  deriving DecidableEq

/-- The input lists all result declarations for a pointer prototype.
Conflicting or out-of-range declarations cannot produce a usable span. -/
def summary : List Span → Option Span
  | [s] => if 0 < s.size ∧ s.size < 2^29 then some s else none
  | _ => none

theorem summary_size {claims : List Span} {s : Span} (ok : summary claims = some s) :
    claims = [s] ∧ 0 < s.size ∧ s.size < 2^29 := by
  match claims with
  | [v] =>
    by_cases bounds : 0 < v.size ∧ v.size < 2^29
    · simp [summary, bounds] at ok
      subst v
      exact ⟨rfl, bounds⟩
    · simp [summary, bounds] at ok
  | [] | _ :: _ :: _ => simp [summary] at ok

def Fits (backing : Span) (off : Nat) (view : Span) : Prop :=
  off + view.size ≤ backing.size ∧ (view.kernel = true → backing.kernel = true)

instance (a : Span) (off : Nat) (v : Span) : Decidable (Fits a off v) := by
  unfold Fits
  infer_instance

theorem Fits.trans {a b c : Span} {i j : Nat} (ab : Fits a i b) (bc : Fits b j c) :
    Fits a (i + j) c :=
  ⟨by have := ab.1; have := bc.1; omega, fun h => ab.2 (bc.2 h)⟩

/-- A scalar region is already resolved against the resident layout.
Its base and size describe only the scalar bytes of that region. -/
inductive Origin where
  | array (readOnly unmanaged readable : Bool)
  | kernelScalar
  | other

structure Storage where
  base : BitVec 64
  size : Nat
  origin : Origin

def Storage.span (a : Storage) : Option Span :=
  if 0 < a.base.toNat ∧ a.base.toNat + a.size ≤ 2^64 then
    match a.origin with
    | .array true true true => some ⟨a.size, false⟩
    | .kernelScalar => some ⟨a.size, true⟩
    | _ => none
  else none

inductive Source where
  | root (slot offset : Nat)
  | via (callPC offset : Nat)

structure Facts where
  storage : Nat → Option Storage
  claims : Nat → List Span
  sources : Nat → List Source

def accepts (p : Program) (facts : Facts) (owner : Nat) (view : Span) : Source → Bool
  | .root slot off =>
    ((facts.storage slot).bind Storage.span).any fun s => decide (Fits s off view)
  | .via pc off =>
    (p.nodes[pc]?).any fun n => n.owner == owner &&
      match n.action with
      | .call target _ => (summary (facts.claims target)).any fun s => decide (Fits s off view)
      | _ => false

/-- A missing declaration is allowed only outside the result discipline.
Each annotated return needs at least one origin, and every alternative
must justify the same declaration. -/
def checkResults (p : Program) (facts : Facts) : Bool :=
  p.nodes.zipIdx.all fun (n, pc) =>
    match n.action, facts.claims n.owner with
    | .ret, tags@(_ :: _) => (summary tags).any fun view =>
      !(facts.sources pc).isEmpty && (facts.sources pc).all (accepts p facts n.owner view)
    | _, _ => true

/-- Finite return provenance, independent of claims and storage checks.
Each hop records the producing call in the returning function. -/
inductive Returns (p : Program) (facts : Facts) : Nat → Nat → Nat → Prop where
  | root {pc n slot off} (atPC : p.nodes[pc]? = some n) (ret : n.action = .ret)
      (source : Source.root slot off ∈ facts.sources pc) :
      Returns p facts n.owner slot off
  | via {pc n site call target resume slot start off}
      (atPC : p.nodes[pc]? = some n) (ret : n.action = .ret)
      (source : Source.via site off ∈ facts.sources pc)
      (atCall : p.nodes[site]? = some call) (action : call.action = .call target resume)
      (inner : Returns p facts target slot start) :
      Returns p facts n.owner slot (start + off)

variable {p : Program} {facts : Facts} {owner slot off : Nat} {view : Span}

private theorem checked_exit (ok : checkResults p facts = true)
    {pc : Nat} {n : Node} {src : Source} (atPC : p.nodes[pc]? = some n)
    (ret : n.action = .ret) (source : src ∈ facts.sources pc)
    (claim : summary (facts.claims n.owner) = some view) :
    accepts p facts n.owner view src = true := by
  have member : (n, pc) ∈ p.nodes.zipIdx := List.mem_zipIdx_iff_getElem?.mpr atPC
  have valid := List.all_eq_true.mp ok _ member
  cases tags : facts.claims n.owner with
  | nil => simp [tags, summary] at claim
  | cons h t =>
    rw [tags] at claim
    simp [ret, tags, claim] at valid
    exact valid.2 src source

/-- Following actual return origins all the way to storage preserves
the slot, accumulated offset, byte bound and required lifetime. -/
theorem origin (ok : checkResults p facts = true)
    (result : Returns p facts owner slot off)
    (claim : summary (facts.claims owner) = some view) :
    ∃ a backing, facts.storage slot = some a ∧ a.span = some backing ∧ Fits backing off view := by
  induction result generalizing view with
  | @root pc n slot off atPC ret source =>
    have hit := checked_exit ok atPC ret source claim
    cases s : facts.storage slot with
    | none => simp [accepts, s] at hit
    | some a =>
      cases span : a.span with
      | none => simp [accepts, s, span] at hit
      | some backing => exact ⟨a, backing, rfl, span, by simpa [accepts, s, span] using hit⟩
  | @via pc n site call target resume slot start off atPC ret source atCall action inner ih =>
    have hit := checked_exit ok atPC ret source claim
    cases s : summary (facts.claims target) with
    | none => simp [accepts, atCall, action, s] at hit
    | some sub =>
      have fit : Fits sub off view := by
        simp [accepts, atCall, action, s] at hit
        exact hit.2
      obtain ⟨a, backing, storage, span, fits⟩ := ih s
      exact ⟨a, backing, storage, span, fits.trans fit⟩

private theorem span_facts {a : Storage} {backing : Span} (span : a.span = some backing) :
    0 < a.base.toNat ∧ a.base.toNat + a.size ≤ 2^64 ∧ backing.size = a.size ∧
    (backing.kernel = true → a.origin = .kernelScalar) := by
  unfold Storage.span at span
  by_cases h : 0 < a.base.toNat ∧ a.base.toNat + a.size ≤ 2^64
  · refine ⟨h.1, h.2, ?_⟩
    cases kind : a.origin with
    | array ro plain rd =>
      cases ro <;> cases plain <;> cases rd <;> simp [h, kind] at span
      subst backing; simp
    | kernelScalar => simp [h, kind] at span; subst backing; simp
    | other => simp [h, kind] at span
  · simp [h] at span

/-- At a resolved call, the actual returned slice is nonnull and fits
without machine wrap. A program array cannot supply a kernel lifetime,
including through a chain with intermediate weaker declarations. -/
theorem reached_result {b : Boundary} {m u : Machine}
    {native : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop}
    (checked : check p = true) (safe : Admitted p b) (here : Located p b m.pc m.stack)
    (run : ContextTyping.Execution (ContextTyping.Step p native) m u)
    {n : Node} {resume} (found : p.nodes[u.pc]? = some n)
    (call : n.action = .call owner resume)
    (ok : checkResults p facts = true) (result : Returns p facts owner slot off)
    (claim : summary (facts.claims owner) = some view) :
    ∃ f a, p.functions[owner]? = some f ∧ Target p b u.pc owner f ∧
      facts.storage slot = some a ∧
      (a.base + BitVec.ofNat 64 off).toNat = a.base.toNat + off ∧
      0 < a.base.toNat + off ∧ off + view.size ≤ a.size ∧ a.base.toNat + off + view.size ≤ 2^64 ∧
      (view.kernel = true → a.origin = .kernelScalar) := by
  obtain ⟨f, fn, target, _⟩ := calls_resolve checked safe here run found call
  obtain ⟨a, backing, storage, span, fits⟩ := origin ok result claim
  obtain ⟨pos, bound, size, kernel⟩ := span_facts span
  have within := fits.1
  have positive := (summary_size claim).2.1
  have small : off < 2^64 := by omega
  have nowrap : a.base.toNat + off < 2^64 := by omega
  refine ⟨f, a, fn, target, storage, ?_, by omega, by omega, by omega, fun h => kernel (fits.2 h)⟩
  simp [BitVec.toNat_add, BitVec.toNat_ofNat, Nat.mod_eq_of_lt small, Nat.mod_eq_of_lt nowrap]

/-- A returned byte range grants a borrow for exactly the advertised
size. The owner supplies liveness through the read, even after return. -/
theorem borrow {readable : Nat → Prop} {a : Storage} {field : Nat}
    (ok : checkResults p facts = true) (result : Returns p facts owner slot off)
    (claim : summary (facts.claims owner) = some view)
    (storage : facts.storage slot = some a)
    (live : ∀ i, i < a.size → readable (a.base.toNat + i))
    (inside : field + 4 ≤ view.size) (aligned : (a.base.toNat + off + field) % 4 = 0) :
    FieldReader.Borrow readable (a.base + BitVec.ofNat 64 off) view.size field := by
  obtain ⟨actual, backing, found, span, fits⟩ := origin ok result claim
  have eq := Option.some.inj (found.symm.trans storage)
  subst actual
  obtain ⟨_, bound, size, _⟩ := span_facts span
  have within := fits.1
  have addr := Bytes.address_no_wrap a.base off a.size bound (by omega)
  refine ⟨by rw [addr]; omega, inside, by rw [addr]; exact aligned, ?_⟩
  intro i lt
  rw [addr, Nat.add_assoc]
  exact live (off + i) (by omega)

/-- The certified word load reads only live bytes and leaves memory intact. -/
theorem load_frame {readable : Nat → Prop} {a : Storage} {field : Nat}
    (ok : checkResults p facts = true) (result : Returns p facts owner slot off)
    (claim : summary (facts.claims owner) = some view)
    (storage : facts.storage slot = some a)
    (live : ∀ i, i < a.size → readable (a.base.toNat + i))
    (inside : field + 4 ≤ view.size) (aligned : (a.base.toNat + off + field) % 4 = 0)
    {program s u event} (certificate : FieldReader.Certificate program field)
    (valid : FieldReader.Invariant s) (argument : s.argument = a.base + BitVec.ofNat 64 off)
    (actual : FieldReader.tick program s = some (event, u)) :
    u.bytes = s.bytes ∧
      ∀ i, i < 4 → readable ((s.argument + BitVec.ofNat 64 field).toNat + i) := by
  have read := borrow ok result claim storage live inside aligned
  have extent : s.argument.toNat + view.size ≤ 2^64 := argument.symm ▸ read.extent
  have step := FieldReader.instruction_refines certificate valid view.size extent inside actual
  rw [argument]
  exact ⟨step.2.1, FieldReader.access_readable read⟩

section

private def state : ContextTyping.State := ⟨.task, true, false, [], []⟩

private def program : Program :=
  ⟨[], [⟨state, state, 0, false, false⟩, ⟨state, state, 2, false, false⟩],
   [⟨0, state, .call 1 1⟩, ⟨0, state, .ret⟩, ⟨1, state, .ret⟩]⟩

/- The inner result starts four bytes into a twelve-byte region.
The outer result takes the last word of its eight-byte contract. -/
private def fixture (kind : Origin) (outer : List Span) (extra : List Source := []) : Facts :=
  ⟨fun i => if i = 0 then some ⟨4096, 12, kind⟩ else none,
   fun i => if i = 0 then outer else [⟨8, false⟩],
   fun pc => if pc = 1 then [.via 0 4] else .root 0 4 :: extra⟩

private def array : Origin := .array true true true
private def word : List Span := [⟨4, false⟩]

example : check program = true ∧ checkResults program (fixture array word) = true := by decide

example : Returns program (fixture array word) 0 0 8 := by
  exact .via (pc := 1) (n := ⟨0, state, .ret⟩) (site := 0)
    (call := ⟨0, state, .call 1 1⟩) (target := 1) (resume := 1) (start := 4) (off := 4)
    rfl rfl (by simp [fixture]) rfl rfl
    (.root (pc := 2) (n := ⟨1, state, .ret⟩) rfl rfl (by simp [fixture]))

example : checkResults program
    { fixture .kernelScalar word with
      claims := fun i => if i = 0 then [⟨4, true⟩] else [⟨8, true⟩] } = true := by decide

example : checkResults program (fixture array word [.root 0 5]) = false := by decide
example : checkResults program (fixture array word [.root 1 0]) = false := by decide
example : checkResults program (fixture array [⟨5, false⟩]) = false := by decide
example : checkResults program (fixture .kernelScalar [⟨4, true⟩]) = false := by decide
example : checkResults program (fixture (.array false true true) word) = false := by decide
example : checkResults program (fixture (.array true false true) word) = false := by decide
example : checkResults program (fixture (.array true true false) word) = false := by decide
example : checkResults program (fixture array (word ++ word)) = false := by decide
example : summary [⟨0, false⟩] = none ∧ summary [⟨2^29, false⟩] = none := by decide

end

end Replacement.EBPFOS.SafeCalls.ReadOnly
