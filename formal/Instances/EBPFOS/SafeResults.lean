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

/-- This proof discharges results using local bodies. A permission to
call a resident function does not certify its return storage. -/
def localBody (p : Program) (id : Nat) : Bool :=
  (p.functions[id]?).any fun f => !f.external

def accepts (p : Program) (facts : Facts) (owner : Nat) (view : Span) : Source → Bool
  | .root slot off =>
    ((facts.storage slot).bind Storage.span).any fun s => decide (Fits s off view)
  | .via pc off =>
    (p.nodes[pc]?).any fun n => n.owner == owner &&
      match n.action with
      | .call target _ => localBody p target &&
        (summary (facts.claims target)).any fun s => decide (Fits s off view)
      | _ => false

/-- A missing declaration is allowed only outside the result discipline.
Each annotated return needs at least one origin, and every alternative
must justify the same declaration. -/
def checkResults (p : Program) (facts : Facts) : Bool :=
  p.nodes.zipIdx.all fun (n, pc) =>
    match n.action, facts.claims n.owner with
    | .ret, tags@(_ :: _) => (summary tags).any fun view =>
      localBody p n.owner && (!(facts.sources pc).isEmpty &&
        (facts.sources pc).all (accepts p facts n.owner view))
    | _, _ => true

/-- Finite return provenance, independent of claims and storage checks.
The list records the successive callees, starting with the first
forwarded call and ending at the function that supplies storage. -/
inductive Returns (p : Program) (facts : Facts) : Nat → Nat → Nat → List Nat → Prop where
  | root {pc n slot off} (atPC : p.nodes[pc]? = some n) (ret : n.action = .ret)
      (source : Source.root slot off ∈ facts.sources pc) :
      Returns p facts n.owner slot off []
  | via {pc n site call target resume slot start off rest}
      (atPC : p.nodes[pc]? = some n) (ret : n.action = .ret)
      (source : Source.via site off ∈ facts.sources pc)
      (atCall : p.nodes[site]? = some call) (action : call.action = .call target resume)
      (inner : Returns p facts target slot start rest) :
      Returns p facts n.owner slot (start + off) (target :: rest)

variable {p : Program} {facts : Facts} {owner slot off : Nat} {view : Span} {providers : List Nat}

private theorem checked_exit (ok : checkResults p facts = true)
    {pc : Nat} {n : Node} {src : Source} (atPC : p.nodes[pc]? = some n)
    (ret : n.action = .ret) (source : src ∈ facts.sources pc)
    (claim : summary (facts.claims n.owner) = some view) :
    localBody p n.owner = true ∧ accepts p facts n.owner view src = true := by
  have member : (n, pc) ∈ p.nodes.zipIdx := List.mem_zipIdx_iff_getElem?.mpr atPC
  have valid := List.all_eq_true.mp ok _ member
  cases tags : facts.claims n.owner with
  | nil => simp [tags, summary] at claim
  | cons h t =>
    rw [tags] at claim
    simp [ret, tags, claim] at valid
    exact ⟨valid.1, valid.2.2 src source⟩

private theorem local_verified {b : Boundary} {site target : Nat} {f : ContextTyping.Function}
    (body : localBody p target = true) (fn : p.functions[target]? = some f)
    (allowed : Target p b site target f) : b.member target = some .verified := by
  have internal : f.external = false := by simpa [localBody, fn] using body
  simp [Target, internal] at allowed
  exact allowed.1

/-- This applies to every forwarding alternative, even without a completed
return chain. Permission to call an external function is insufficient. -/
theorem forward_provider (ok : checkResults p facts = true)
    {pc site target resume : Nat} {n call : Node}
    (atPC : p.nodes[pc]? = some n) (ret : n.action = .ret)
    (source : Source.via site off ∈ facts.sources pc)
    (atCall : p.nodes[site]? = some call) (action : call.action = .call target resume)
    (claim : summary (facts.claims n.owner) = some view) :
    localBody p n.owner = true ∧ localBody p target = true ∧
    (∃ sub, summary (facts.claims target) = some sub ∧ Fits sub off view) ∧
    ∀ b, Admitted p b → b.member n.owner = some .verified → b.member target = some .verified := by
  obtain ⟨caller, hit⟩ := checked_exit ok atPC ret source claim
  cases s : summary (facts.claims target) with
  | none => simp [accepts, atCall, action, s] at hit
  | some sub =>
    simp [accepts, atCall, action, s] at hit
    obtain ⟨same, body, fit⟩ := hit
    refine ⟨caller, body, ⟨sub, rfl, fit⟩, ?_⟩
    intro b safe verified
    cases fn : p.functions[target]? with
    | none => simp [localBody, fn] at body
    | some f =>
      exact local_verified body fn (safe atCall (same.symm ▸ verified) action fn)

/-- Each producing call is checked at its own site. A verified caller
cannot forward a trusted result even through several wrappers. -/
theorem verified_providers {b : Boundary} (safe : Admitted p b)
    (ok : checkResults p facts = true) (result : Returns p facts owner slot off providers)
    (claim : summary (facts.claims owner) = some view) :
    localBody p owner = true ∧ (b.member owner = some .verified →
      ∀ id ∈ providers, b.member id = some .verified) := by
  induction result generalizing view with
  | root atPC ret source =>
    exact ⟨(checked_exit ok atPC ret source claim).1, by simp⟩
  | via atPC ret source atCall action _ ih =>
    obtain ⟨body, _, ⟨_, subClaim, _⟩, step⟩ :=
      forward_provider ok atPC ret source atCall action claim
    refine ⟨body, ?_⟩
    intro caller id member
    have verified := step b safe caller
    rcases List.mem_cons.mp member with rfl | tail
    · exact verified
    · exact (ih subClaim).2 verified id tail

/-- Following actual return origins all the way to storage preserves
the slot, accumulated offset, byte bound and required lifetime. -/
theorem origin (ok : checkResults p facts = true)
    (result : Returns p facts owner slot off providers)
    (claim : summary (facts.claims owner) = some view) :
    ∃ a backing, facts.storage slot = some a ∧ a.span = some backing ∧ Fits backing off view := by
  induction result generalizing view with
  | @root pc n slot off atPC ret source =>
    have hit := (checked_exit ok atPC ret source claim).2
    cases s : facts.storage slot with
    | none => simp [accepts, s] at hit
    | some a =>
      cases span : a.span with
      | none => simp [accepts, s, span] at hit
      | some backing => exact ⟨a, backing, rfl, span, by simpa [accepts, s, span] using hit⟩
  | @via pc n site call target resume slot start off rest atPC ret source atCall action inner ih =>
    obtain ⟨_, _, ⟨_, subClaim, fit⟩, _⟩ :=
      forward_provider ok atPC ret source atCall action claim
    obtain ⟨a, backing, storage, span, fits⟩ := ih subClaim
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
    (ok : checkResults p facts = true) (result : Returns p facts owner slot off providers)
    (claim : summary (facts.claims owner) = some view) :
    (∀ id ∈ owner :: providers, b.member id = some .verified) ∧
    ∃ f a, p.functions[owner]? = some f ∧ Target p b u.pc owner f ∧
      facts.storage slot = some a ∧
      (a.base + BitVec.ofNat 64 off).toNat = a.base.toNat + off ∧
      0 < a.base.toNat + off ∧ off + view.size ≤ a.size ∧ a.base.toNat + off + view.size ≤ 2^64 ∧
      (view.kernel = true → a.origin = .kernelScalar) := by
  obtain ⟨f, fn, target, _⟩ := calls_resolve checked safe here run found call
  obtain ⟨body, chain⟩ := verified_providers safe ok result claim
  have verified := local_verified body fn target
  refine ⟨List.forall_mem_cons.mpr ⟨verified, chain verified⟩, ?_⟩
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
    (ok : checkResults p facts = true) (result : Returns p facts owner slot off providers)
    (claim : summary (facts.claims owner) = some view)
    (storage : facts.storage slot = some a)
    (live : ∀ i, i < a.size → readable (a.base.toNat + i))
    (inside : field + 4 ≤ view.size) (aligned : (a.base.toNat + off + field) % 4 = 0) :
    0 < a.base.toNat ∧ (a.base + BitVec.ofNat 64 off).toNat = a.base.toNat + off ∧
      FieldReader.Borrow readable (a.base + BitVec.ofNat 64 off) view.size field := by
  obtain ⟨actual, backing, found, span, fits⟩ := origin ok result claim
  have eq := Option.some.inj (found.symm.trans storage)
  subst actual
  obtain ⟨pos, bound, size, _⟩ := span_facts span
  have within := fits.1
  have addr := Bytes.address_no_wrap a.base off a.size bound (by omega)
  refine ⟨pos, addr, by rw [addr]; omega, inside, by rw [addr]; exact aligned, ?_⟩
  intro i lt
  rw [addr, Nat.add_assoc]
  exact live (off + i) (by omega)

/-- The certified word load reads only live bytes and leaves memory intact. -/
theorem load_frame {readable : Nat → Prop} {a : Storage} {field : Nat}
    (ok : checkResults p facts = true) (result : Returns p facts owner slot off providers)
    (claim : summary (facts.claims owner) = some view)
    (storage : facts.storage slot = some a)
    (live : ∀ i, i < a.size → readable (a.base.toNat + i))
    (inside : field + 4 ≤ view.size) (aligned : (a.base.toNat + off + field) % 4 = 0)
    {program s u event} (certificate : FieldReader.Certificate program field)
    (valid : FieldReader.Invariant s) (argument : s.argument = a.base + BitVec.ofNat 64 off)
    (actual : FieldReader.tick program s = some (event, u)) :
    u.bytes = s.bytes ∧
      ∀ i, i < 4 → readable ((s.argument + BitVec.ofNat 64 field).toNat + i) := by
  obtain ⟨_, _, read⟩ := borrow ok result claim storage live inside aligned
  have extent : s.argument.toNat + view.size ≤ 2^64 := argument.symm ▸ read.extent
  have step := FieldReader.instruction_refines certificate valid view.size extent inside actual
  rw [argument]
  exact ⟨step.2.1, FieldReader.access_readable read⟩

namespace Relative

/-- A pointer result may be null or may refer to exactly one argument
at a fixed byte displacement. Equal addresses do not identify arguments. -/
structure Claim where
  index : Nat
  delta : Nat
  nullable : Bool
  deriving DecidableEq

inductive Expr where
  | null
  | input (index : Nat)
  | advance (body : Expr) (bytes : Nat)
  | branch (left right : Expr)

/-- Concrete pointer arithmetic, independent of the declaration. Keep
the original argument number through additions and either branch. -/
inductive Produces (args : Nat → BitVec 64) : Expr → Option Nat → BitVec 64 → Prop where
  | null : Produces args .null none 0
  | input (i) : Produces args (.input i) (some i) (args i)
  | advance {e src addr} (bytes) : Produces args e src addr →
      Produces args (.advance e bytes) src (addr + BitVec.ofNat 64 bytes)
  | left {e src addr} (other) : Produces args e src addr →
      Produces args (.branch e other) src addr
  | right {e src addr} (other) : Produces args e src addr →
      Produces args (.branch other e) src addr

/-- Accumulate displacements without modular reduction. Every branch
must match. Null cannot justify a nonzero displacement. -/
private def matchesAt (c : Claim) (pending : Nat) : Expr → Bool
  | .null => c.nullable && pending == 0
  | .input i => i == c.index && pending == c.delta
  | .advance e n => matchesAt c (n + pending) e
  | .branch l r => matchesAt c pending l && matchesAt c pending r

def validate (arity : Nat) (body : Expr) : List Claim → Option Claim
  | [c] => if c.index < arity ∧ matchesAt c 0 body = true then some c else none
  | _ => none

variable {args : Nat → BitVec 64} {body : Expr} {src : Option Nat} {addr : BitVec 64}
  {c : Claim} {claims : List Claim} {arity : Nat}

private theorem matches_sound (actual : Produces args body src addr) {pending : Nat}
    (ok : matchesAt c pending body = true) :
    (src = none ∧ addr = 0 ∧ c.nullable = true ∧ pending = 0) ∨
    (src = some c.index ∧
      addr + BitVec.ofNat 64 pending = args c.index + BitVec.ofNat 64 c.delta) := by
  induction actual generalizing pending with
  | null => exact .inl ⟨rfl, rfl, by simpa [matchesAt] using ok⟩
  | input i =>
    simp [matchesAt] at ok
    exact .inr (by simp [ok.1, ok.2])
  | advance bytes _ ih =>
    rcases ih (pending := bytes + pending) ok with ⟨none, zero, nullable, sum⟩ | ⟨idx, eq⟩
    · have h : bytes = 0 := by omega
      exact .inl ⟨none, by simp [zero, h], nullable, by omega⟩
    · exact .inr ⟨idx, by simpa [BitVec.add_assoc, BitVec.ofNat_add] using eq⟩
  | left _ _ ih => exact ih (Bool.and_eq_true_iff.mp ok).1
  | right _ _ ih => exact ih (Bool.and_eq_true_iff.mp ok).2

theorem exact_result (valid : validate arity body claims = some c)
    (actual : Produces args body src addr) :
    claims = [c] ∧ c.index < arity ∧ ((src = none ∧ addr = 0 ∧ c.nullable = true) ∨
      (src = some c.index ∧ addr = args c.index + BitVec.ofNat 64 c.delta)) := by
  match claims with
  | [tag] =>
    by_cases h : tag.index < arity ∧ matchesAt tag 0 body = true
    · simp only [validate, if_pos h, Option.some.injEq] at valid
      subst tag
      exact ⟨rfl, h.1, by simpa using matches_sound actual h.2⟩
    · simp only [validate, if_neg h, reduceCtorEq] at valid
  | [] | _ :: _ :: _ => simp [validate] at valid

/-- A read requires a caller borrow at the combined displacement and a
null check for optional results. No byte before the result or beyond the
caller extent is included in the new borrow. -/
theorem result_borrow {readable : Nat → Prop} {size field : Nat}
    (valid : validate arity body claims = some c) (actual : Produces args body src addr)
    (nonnull : 0 < (args c.index).toNat) (guarded : c.nullable = false ∨ addr ≠ 0)
    (caller : FieldReader.Borrow readable (args c.index) size (c.delta + field)) :
    src = some c.index ∧ addr.toNat = (args c.index).toNat + c.delta ∧
      0 < addr.toNat ∧ FieldReader.Borrow readable addr (size - c.delta) field := by
  rcases (exact_result valid actual).2.2 with ⟨_, zero, optional⟩ | ⟨idx, eq⟩
  · simp [optional, zero] at guarded
  have limit := caller.extent
  have inside := caller.field
  have base : addr.toNat = (args c.index).toNat + c.delta := by
    rw [eq, Bytes.address_no_wrap _ _ size limit (by omega)]
  refine ⟨idx, base, by omega, by omega, by omega, ?_, ?_⟩
  · rw [base, Nat.add_assoc]
    exact caller.aligned
  · intro i lt
    rw [base, Nat.add_assoc]
    exact caller.owned (c.delta + i) (by omega)

/-- The input can itself come from a chain of checked read-only results.
The final read must fit the immediate view, even if the backing storage
is larger. The returned pointer retains the caller's argument identity. -/
theorem forwarded_read {readable : Nat → Prop} {a : Storage} {field : Nat}
    (ok : checkResults p facts = true) (result : Returns p facts owner slot off providers)
    (claim : summary (facts.claims owner) = some view)
    (storage : facts.storage slot = some a)
    (live : ∀ i, i < a.size → readable (a.base.toNat + i))
    (valid : validate arity body claims = some c) (actual : Produces args body src addr)
    (input : args c.index = a.base + BitVec.ofNat 64 off)
    (guarded : c.nullable = false ∨ addr ≠ 0)
    (inside : c.delta + field + 4 ≤ view.size)
    (aligned : (a.base.toNat + off + (c.delta + field)) % 4 = 0) :
    src = some c.index ∧ addr.toNat = a.base.toNat + off + c.delta ∧
      ∀ i, i < 4 → readable ((addr + BitVec.ofNat 64 field).toNat + i) := by
  obtain ⟨pos, raw, caller⟩ := borrow ok result claim storage live inside aligned
  rw [← input] at caller raw
  obtain ⟨idx, exactAddr, _, read⟩ := result_borrow valid actual (by omega) guarded caller
  exact ⟨idx, exactAddr.trans (by rw [raw]), FieldReader.access_readable read⟩

/- Equal byte addresses cannot substitute for the declared argument.
Both arms matter, including a null arm the current caller never selects. -/
private def optional : Claim := ⟨1, 0, true⟩

example : validate 3 (.branch (.input 1) .null) [optional] = some optional ∧
    validate 3 (.branch (.input 2) .null) [optional] = none ∧
    validate 3 (.branch (.advance (.input 1) 4) .null) [optional] = none ∧
    validate 3 (.branch (.input 1) .null) [optional, ⟨1, 0, false⟩] = none := by decide

example : validate 1 (.advance (.advance (.input 0) 3) 1) [⟨0, 4, false⟩] =
      some ⟨0, 4, false⟩ ∧
    validate 1 (.branch (.input 0) .null) [⟨0, 0, false⟩] = none ∧
    validate 1 (.advance (.input 0) (2^64 + 4)) [⟨0, 4, false⟩] = none ∧
    validate 1 .null [optional] = none := by decide

end Relative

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

example : Returns program (fixture array word) 0 0 8 [1] := by
  exact .via (pc := 1) (n := ⟨0, state, .ret⟩) (site := 0)
    (call := ⟨0, state, .call 1 1⟩) (target := 1) (resume := 1) (start := 4) (off := 4)
    rfl rfl (by simp [fixture]) rfl rfl
    (.root (pc := 2) (n := ⟨1, state, .ret⟩) rfl rfl (by simp [fixture]))

example : checkResults program
    { fixture .kernelScalar word with
      claims := fun i => if i = 0 then [⟨4, true⟩] else [⟨8, true⟩] } = true := by decide

/- Keep the call and both spans valid, but remove the supplying body.
The context check permits this external call. Its declaration alone
cannot underwrite a local result, even when another source fits. -/
private def external : Program :=
  ⟨[], [⟨state, state, 0, false, false⟩, ⟨state, state, 0, true, false⟩],
   [⟨0, state, .call 1 1⟩, ⟨0, state, .ret⟩]⟩

example : check external = true ∧
    checkResults external ⟨fun _ => none, fun _ => word, fun _ => [.via 0 0]⟩ = false ∧
    checkResults external { fixture array word with sources := fun _ => [.root 0 0, .via 0 4] }
      = false := by decide

/- A spurious return node cannot manufacture a body for an external. -/
example : checkResults { program with functions := external.functions }
    { fixture array word with sources := fun _ => [.root 0 0] } = false := by decide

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
