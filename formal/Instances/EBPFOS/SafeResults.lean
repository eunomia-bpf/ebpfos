import Core.NativeCells
import Instances.EBPFOS.SafeFields
import Instances.EBPFOS.FieldReader
import Core.RootDiscovery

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

structure ResultFacts (Claim Value : Type) where
  storage : Nat → Option Value
  claims : Nat → List Claim
  sources : Nat → List Source

abbrev Facts := ResultFacts Span Storage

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
private def checkExits {α β : Type} (p : Program) (facts : ResultFacts α β)
    (decode : List α → Option α) (accept : Nat → α → Source → Bool) : Bool :=
  p.nodes.zipIdx.all fun (n, pc) =>
    match n.action, facts.claims n.owner with
    | .ret, tags@(_ :: _) => (decode tags).any fun view =>
      localBody p n.owner && (!(facts.sources pc).isEmpty &&
        (facts.sources pc).all (accept n.owner view))
    | _, _ => true

def checkResults (p : Program) (facts : Facts) : Bool :=
  checkExits p facts summary (accepts p facts)

/-- Finite return provenance, independent of claims and storage checks.
The list records the successive callees, starting with the first
forwarded call and ending at the function that supplies storage. -/
inductive Returns {α β : Type} (p : Program) (facts : ResultFacts α β) :
    Nat → Nat → Nat → List Nat → Prop where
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

private theorem exit_source {α β : Type} {inputs : ResultFacts α β}
    {decode : List α → Option α} {accept : Nat → α → Source → Bool} {result : α}
    (empty : decode [] = none) (ok : checkExits p inputs decode accept = true)
    {pc : Nat} {n : Node} {src : Source} (atPC : p.nodes[pc]? = some n)
    (ret : n.action = .ret) (source : src ∈ inputs.sources pc)
    (claim : decode (inputs.claims n.owner) = some result) :
    localBody p n.owner = true ∧ accept n.owner result src = true := by
  have member : (n, pc) ∈ p.nodes.zipIdx := List.mem_zipIdx_iff_getElem?.mpr atPC
  have valid := List.all_eq_true.mp ok _ member
  cases tags : inputs.claims n.owner with
  | nil => simp [tags, empty] at claim
  | cons h t =>
    rw [tags] at claim
    simp [ret, tags, claim] at valid
    exact ⟨valid.1, valid.2.2 src source⟩

private theorem checked_exit (ok : checkResults p facts = true)
    {pc : Nat} {n : Node} {src : Source} (atPC : p.nodes[pc]? = some n)
    (ret : n.action = .ret) (source : src ∈ facts.sources pc)
    (claim : summary (facts.claims n.owner) = some view) :
    localBody p n.owner = true ∧ accepts p facts n.owner view src = true :=
  exit_source rfl ok atPC ret source claim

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

namespace RecordResult

/-- Physical result slots for a native record. A hidden result buffer
does not also supply a register result. -/
inductive Register where
  | r0 | r3
  deriving DecidableEq

inductive Shape where
  | hidden | single | pair
  deriving DecidableEq

def present : Shape → Register → Bool
  | .hidden, _ | .single, .r3 => false
  | _, _ => true

structure RecordFacts where
  shape : Nat → Shape
  storage : Nat → Option Storage
  sizes : Nat → Register → List Nat
  sources : Nat → Register → List Source

/-- Keep the physical word fixed through forwarding. Each register has
its own exit alternatives. Only kernel lifetime suffices for a record. -/
def column (r : RecordFacts) (reg : Register) : Facts :=
  ⟨r.storage, fun id => (r.sizes id reg).map fun n => ⟨n, true⟩, fun pc => r.sources pc reg⟩

def checkWord (p : Program) (r : RecordFacts) (reg : Register) : Bool :=
  checkResults p (column r reg) && p.nodes.all fun n =>
    match n.action with
    | .ret => (r.sizes n.owner reg).isEmpty || present (r.shape n.owner) reg
    | _ => true

def checkRecord (p : Program) (r : RecordFacts) : Bool :=
  checkWord p r .r0 && checkWord p r .r3

variable {r : RecordFacts} {reg : Register}

private theorem available (ok : checkWord p r reg = true)
    (result : Returns p (column r reg) owner slot off providers)
    (claim : summary ((column r reg).claims owner) = some view) :
    ∀ id ∈ owner :: providers, present (r.shape id) reg = true := by
  obtain ⟨valid, shapes⟩ := Bool.and_eq_true_iff.mp ok
  have here {pc : Nat} {n : Node} (atPC : p.nodes[pc]? = some n) (ret : n.action = .ret)
      {s} (h : summary ((column r reg).claims n.owner) = some s) :
      present (r.shape n.owner) reg = true := by
    have test := List.all_eq_true.mp shapes n (lookup_member atPC)
    cases sizes : r.sizes n.owner reg with
    | nil => simp [column, sizes, summary] at h
    | cons => simpa [ret, sizes] using test
  induction result generalizing view with
  | root atPC ret _ => exact List.forall_mem_cons.mpr ⟨here atPC ret claim, by simp⟩
  | via atPC ret source atCall act _ ih =>
    obtain ⟨_, _, ⟨_, sub, _⟩, _⟩ := forward_provider valid atPC ret source atCall act claim
    exact List.forall_mem_cons.mpr ⟨here atPC ret claim, ih sub⟩

/-- Every provider must actually return this register. The promised
range fits permanent storage even when the other register has a larger
range or a different origin. -/
theorem word_origin (ok : checkRecord p r = true)
    (result : Returns p (column r reg) owner slot off providers)
    {size : Nat} (claim : r.sizes owner reg = [size]) :
    (∀ id ∈ owner :: providers, present (r.shape id) reg = true) ∧
    0 < size ∧ size < 2^29 ∧
    ∃ a, r.storage slot = some a ∧ a.origin = .kernelScalar ∧
      0 < a.base.toNat ∧ off + size ≤ a.size ∧ a.base.toNat + off + size ≤ 2^64 := by
  have word : checkWord p r reg = true := by
    cases reg
    · exact (Bool.and_eq_true_iff.mp ok).1
    · exact (Bool.and_eq_true_iff.mp ok).2
  have valid := (Bool.and_eq_true_iff.mp word).1
  have tag : summary ((column r reg).claims owner) = some ⟨size, true⟩ := by
    have existsTag {pc : Nat} {n : Node} (atPC : p.nodes[pc]? = some n) (ret : n.action = .ret)
        (decl : r.sizes n.owner reg = [size]) :
        summary ((column r reg).claims n.owner) = some ⟨size, true⟩ := by
      have hit := List.all_eq_true.mp valid (n, pc) (List.mem_zipIdx_iff_getElem?.mpr atPC)
      by_cases h : 0 < size ∧ size < 2^29
      · simp [column, decl, summary, h]
      · simp [column, decl, summary, ret, h] at hit
    cases result with
    | root atPC ret _ | via atPC ret _ _ _ _ => exact existsTag atPC ret claim
  obtain ⟨a, backing, storage, span, fit⟩ := origin valid result tag
  obtain ⟨nonzero, bound, bytes, stable⟩ := span_facts span
  have within : off + size ≤ a.size := bytes ▸ fit.1
  have limits := (summary_size tag).2
  exact ⟨available word result tag, limits.1, limits.2, a, storage,
    stable (fit.2 rfl), nonzero, within, by omega⟩

/-- Project only this physical word into a caller's buffer argument.
An absent register or missing summary supplies no pointer evidence.
The base is the returned address and the count interval belongs to
the caller. The projection itself does not validate the producer. -/
def callerSpan (r : RecordFacts) (owner : Nat) (reg : Register) (addr : BitVec 64)
    (lo hi : Nat) : Option B3.Span := do
  guard (present (r.shape owner) reg)
  let view ← summary ((column r reg).claims owner)
  return ⟨⟨addr, view.size, false, none⟩, lo, hi⟩

/-- For a checked word, the exact caller test only needs its own size
and the scalar bounds. Extra backing bytes or a larger sibling result
cannot expand the interval. No write demand can pass. -/
theorem caller_accepts_iff (ok : checkRecord p r = true)
    (result : Returns p (column r reg) owner slot off providers)
    {size : Nat} (claim : r.sizes owner reg = [size])
    {a : Storage} (storage : r.storage slot = some a)
    (lo hi : Nat) (d : B3.Demand) :
    (callerSpan r owner reg (a.base + BitVec.ofNat 64 off) lo hi).any
      (fun s => s.accepts d) = true ↔
      lo ≤ hi ∧ d.minimum ≤ lo ∧ hi ≤ size ∧ hi ≤ d.maximum ∧ d.write = false := by
  obtain ⟨here, positive, small, actual, found, _, nonzero, _, extent⟩ :=
    word_origin ok result claim
  have eq := Option.some.inj (storage.symm.trans found)
  subst actual
  have availableHere := here owner (by simp)
  have offBound : off < 2^64 := by omega
  have sumBound : a.base.toNat + off < 2^64 := by omega
  have addr : (a.base + BitVec.ofNat 64 off).toNat = a.base.toNat + off := by
    simp [BitVec.toNat_add, BitVec.toNat_ofNat, Nat.mod_eq_of_lt offBound,
      Nat.mod_eq_of_lt sumBound]
  simp [callerSpan, guard, availableHere, column, claim, summary, positive, small,
    B3.Span.accepts, B3.Meets, addr, extent]
  intro ordered lower
  simp [Nat.ne_of_gt nonzero, Nat.le_trans lower ordered]

end RecordResult

namespace Nullable

/-- A core type index is resolved against the resident table. Only
a unique declaration on a pointer prototype can supply a summary. -/
inductive Claim where
  | nullOnly
  | core (id : Nat)
  deriving DecidableEq

def decode : List Claim → Option Claim
  | [.nullOnly] => some .nullOnly
  | [.core (id + 1)] => some (.core (id + 1))
  | _ => none

/-- The producer supplies the value independently of its declaration.
A scalar must be exactly zero. Only the base of a permanent core
object can justify the nonnull arm. -/
inductive Value where
  | scalar (bits : BitVec 64)
  | object (id : Nat) (base : BitVec 64) (permanent : Bool)
  deriving DecidableEq

def Value.address : Value → BitVec 64
  | .scalar bits => bits
  | .object _ base _ => base

def Supports (c : Claim) : Value → Prop
  | .scalar bits => bits = 0
  | .object id base permanent => c = .core id ∧ base ≠ 0 ∧ permanent = true

instance (c : Claim) (v : Value) : Decidable (Supports c v) := by
  cases v <;> unfold Supports <;> infer_instance

abbrev Inputs := ResultFacts Claim Value

def accepts (p : Program) (inputs : Inputs) (owner : Nat) (c : Claim) : Source → Bool
  | .root slot off => off == 0 && (inputs.storage slot).any fun v => decide (Supports c v)
  | .via pc off =>
    off == 0 && (p.nodes[pc]?).any fun n => n.owner == owner &&
      match n.action with
      | .call target _ => localBody p target &&
        (decode (inputs.claims target)).any fun sub => decide (sub = .nullOnly ∨ sub = c)
      | _ => false

def checkResults (p : Program) (inputs : Inputs) : Bool :=
  checkExits p inputs decode (accepts p inputs)

variable {inputs : Inputs} {c : Claim} {b : Boundary}

/-- No wrapper may change a nonnull type, add an interior displacement
or turn a callee that may return a pointer into a constant null. -/
theorem origin (ok : checkResults p inputs = true)
    (result : Returns p inputs owner slot off providers)
    (claim : decode (inputs.claims owner) = some c)
    (safe : Admitted p b) (verified : b.member owner = some .verified) :
    off = 0 ∧ (∀ id ∈ providers, b.member id = some .verified) ∧
      ∃ v, inputs.storage slot = some v ∧ Supports c v := by
  induction result generalizing c with
  | @root pc n slot off atPC ret source =>
    have hit := (exit_source rfl ok atPC ret source claim).2
    cases row : inputs.storage slot with
    | none => simp [accepts, row] at hit
    | some v =>
      simp [accepts, row] at hit
      exact ⟨hit.1, by simp, v, rfl, hit.2⟩
  | @via pc n site call target resume slot start off rest atPC ret source atCall action _ ih =>
    have hit := (exit_source rfl ok atPC ret source claim).2
    cases tag : decode (inputs.claims target) with
    | none => simp [accepts, atCall, action, tag] at hit
    | some sub =>
      simp [accepts, atCall, action, tag] at hit
      obtain ⟨zero, same, body, refines⟩ := hit
      have tier : b.member target = some .verified := by
        cases fn : p.functions[target]? with
        | none => simp [localBody, fn] at body
        | some f => exact local_verified body fn (safe atCall (same.symm ▸ verified) action fn)
      obtain ⟨base, chain, v, row, value⟩ := ih tag tier
      refine ⟨by simp [base, zero], List.forall_mem_cons.mpr ⟨tier, chain⟩, v, row, ?_⟩
      rcases refines with rfl | rfl
      · cases v <;> simp_all only [Supports, reduceCtorEq, false_and]
      · exact value

/-- After a null test the exact object is known. Projecting it to a
read-only buffer cannot meet a writer's demand or grant a shared store.
The extent of any readable scalar region still needs independent proof. -/
theorem guarded {v : Value} (ok : checkResults p inputs = true)
    (result : Returns p inputs owner slot off providers)
    (claim : decode (inputs.claims owner) = some c)
    (safe : Admitted p b) (verified : b.member owner = some .verified)
    (row : inputs.storage slot = some v) (nonnull : v.address ≠ 0) :
    off = 0 ∧ ∃ id base, c = .core id ∧ v = .object id base true ∧ base ≠ 0 ∧
      ∀ size, let arg : B3.Buffer := ⟨base, size, false, none⟩
        (∀ count d, B3.Meets arg count d → d.write = false) ∧
        ∀ grants requests writer d field,
          B3.writeAllowed grants requests writer arg d field = false := by
  obtain ⟨zero, _, actual, storage, value⟩ := origin ok result claim safe verified
  have same := Option.some.inj (storage.symm.trans row)
  subst actual
  cases v with
  | scalar bits =>
    have eq : bits = 0 := value
    exact False.elim (nonnull eq)
  | object id base permanent =>
    obtain ⟨ty, pos, stable⟩ := value
    refine ⟨zero, id, base, ty, by rw [stable], pos, ?_⟩
    intro size
    refine ⟨?_, by intros; rfl⟩
    intro count d meets
    cases write : d.write with
    | false => rfl
    | true => exact (Bool.noConfusion (meets.2.2.2.2.2 write))

end Nullable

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

namespace AddressTest

/-- A comparison may have the constant on either side. Other uses of
the integer word, including stores, cannot serve as null tests. -/
inductive Use (width : Nat) where
  | compare (equal : Bool) (constant : BitVec width)
  | other

variable {width : Nat} {uses : List (Use width)} {integral : Bool} {u : Use width}

def check (integral : Bool) (uses : List (Use width)) : Bool :=
  integral && decide (width = 64) && !uses.isEmpty && uses.all fun
    | .compare _ k => k == 0
    | .other => false

/-- Evaluate the actual comparison on the converted address. -/
def observe (addr : BitVec 64) : Use width → Option Bool
  | .compare equal k => some ((BitVec.ofNat width addr.toNat == k) == equal)
  | .other => none

def onNull : Use width → Bool
  | .compare equal _ => equal
  | .other => false

theorem observes (ok : check integral uses = true) (mem : u ∈ uses) (addr : BitVec 64) :
    observe addr u = some (if addr = 0 then onNull u else !onNull u) := by
  simp only [check, Bool.and_eq_true, decide_eq_true_eq] at ok
  obtain ⟨⟨⟨_, rfl⟩, _⟩, every⟩ := ok
  have test := List.all_eq_true.mp every u mem
  cases u with
  | other => contradiction
  | compare equal k =>
    have zero : k = 0 := beq_iff_eq.mp test
    subst k
    rw [observe, BitVec.ofNat_toNat, BitVec.setWidth_eq]
    by_cases h : addr = 0
    · simp [h, onNull]
    · have ne : (addr == 0) = false := beq_eq_false_iff_ne.mpr h
      rw [ne, if_neg h]
      cases equal <;> rfl

/-- For integral pointers and nonempty lists, the check is exact among
conversions no wider than the source. A narrower word cannot distinguish
zero from the first address above its range. Widening is outside the rule. -/
theorem check_iff (narrow : width ≤ 64) (used : uses ≠ []) :
    check true uses = true ↔
      ∀ u ∈ uses, ∀ addr, observe addr u =
        some (if addr = 0 then onNull u else !onNull u) := by
  constructor
  · exact fun ok _ mem addr => observes ok mem addr
  · intro exactTest
    have full : width = 64 := by
      apply Classical.byContradiction
      intro ne
      obtain ⟨use, mem⟩ := List.exists_mem_of_ne_nil uses used
      have bound : 2^width < (2:Nat)^64 := Nat.pow_lt_pow_of_lt (by decide) (by omega)
      let high := BitVec.ofNat 64 (2^width)
      have val : high.toNat = 2^width := by
        simp [high, BitVec.toNat_ofNat, Nat.mod_eq_of_lt bound]
      have pos : high ≠ 0 := by
        intro eq
        have nz : 0 < (2:Nat)^width := Nat.pow_pos (by decide)
        rw [eq] at val
        change 0 = 2^width at val
        omega
      have same : observe high use = observe 0 use := by
        have trunc : BitVec.ofNat width high.toNat = BitVec.ofNat width (0 : BitVec 64).toNat := by
          apply BitVec.eq_of_toNat_eq
          rw [BitVec.toNat_ofNat, val, Nat.mod_self, BitVec.toNat_ofNat]
          exact (Nat.zero_mod _).symm
        cases use <;> simp only [observe, trunc]
      rw [exactTest use mem, exactTest use mem, if_neg pos, if_pos rfl] at same
      cases h : onNull use <;> simp [h] at same
    subst width
    simp only [check, decide_true, Bool.true_and, Bool.and_eq_true]
    refine ⟨by simpa using used, List.all_eq_true.mpr ?_⟩
    intro use mem
    have h := exactTest use mem 0
    cases use with
    | other => contradiction
    | compare equal k =>
      have zero : (0 : BitVec 64) = k := by
        cases equal <;> simpa [observe, onNull] using h
      exact beq_iff_eq.mpr zero.symm

/-- Both integral addresses are converted before an ordinary bitwise
OR. Only the comparison observes the combined word. -/
def paired (x y : BitVec 64) : Use width → Option Bool
  | .compare equal k =>
    some (((BitVec.ofNat width x.toNat ||| BitVec.ofNat width y.toNat) == k) == equal)
  | .other => none

private theorem paired_eq (x y : BitVec 64) (use : Use width) :
    paired x y use = observe (x ||| y) use := by
  cases use <;> simp only [paired, observe, BitVec.toNat_or, BitVec.ofNat_or]

private theorem or_null (x y : BitVec 64) : x ||| y = 0 ↔ x = 0 ∧ y = 0 :=
  BitVec.or_eq_zero_iff

private theorem or_nil (x : BitVec 64) : x ||| 0 = x := BitVec.or_zero

private theorem paired_observes (ok : check integral [u] = true) (x y : BitVec 64) :
    paired x y u = some (if x = 0 ∧ y = 0 then onNull u else !onNull u) := by
  simp only [paired_eq, observes ok (List.mem_singleton_self u), or_null]

/-- Checking the final comparison is exact for the pair too. Fixing
the other input at zero recovers the single-address necessity result. -/
theorem paired_iff (narrow : width ≤ 64) :
    check true [u] = true ↔
      ∀ x y, paired x y u = some (if x = 0 ∧ y = 0 then onNull u else !onNull u) := by
  constructor
  · exact paired_observes
  · intro exactPair
    apply (check_iff narrow (by simp)).mpr
    intro v mem x
    obtain rfl := List.mem_singleton.mp mem
    simpa only [paired_eq, or_nil, and_true, eq_self] using exactPair x 0

/-- After both operands have been evaluated, equality splits into
two tests joined by AND and inequality into two tests joined by OR. -/
theorem split_pair (ok : check integral [u] = true) (x y : BitVec 64) :
    paired x y u = (do
      let a ← observe x u
      let b ← observe y u
      return if onNull u then a && b else a || b) := by
  have test := observes ok (List.mem_singleton_self u)
  rw [paired_observes ok, test, test]
  by_cases hx : x = 0 <;> by_cases hy : y = 0 <;> cases h : onNull u <;>
    simp [hx, hy, h]

/-- Exact information about either input when its sibling is unknown.
On the nonzero branch every left address remains possible, including
zero. The right witness need not come from any particular program. -/
theorem possible_iff (ok : check integral [u] = true) (x : BitVec 64) (bit : Bool) :
    (∃ y, paired x y u = some bit) ↔ (bit = onNull u → x = 0) := by
  constructor
  · rintro ⟨y, pair⟩ rfl
    rw [paired_observes ok] at pair
    split at pair
    · exact ‹x = 0 ∧ y = 0›.1
    · cases h : onNull u <;> simp [h] at pair
  · intro valid
    by_cases zero : bit = onNull u
    · exact ⟨0, by rw [paired_observes ok, if_pos (And.intro (valid zero) (rfl : (0 : BitVec 64) = 0)), zero]⟩
    · refine ⟨1, ?_⟩
      rw [paired_observes ok, if_neg (fun h => (by decide : (1 : BitVec 64) ≠ 0) h.2)]
      cases bit <;> cases h : onNull u <;> simp [h] at zero ⊢

/-- Recover the premise for classification or borrowing. A nonzero
pair requires an independent null fact about the other address. -/
theorem recover_test {x y : BitVec 64} {bit : Bool} (ok : check integral [u] = true)
    (pair : paired x y u = some bit) (guard : bit ≠ onNull u → y = 0) :
    observe x u = some bit := by
  by_cases zero : bit = onNull u
  · have hx := (possible_iff ok x bit).mp ⟨y, pair⟩ zero
    rw [observes ok (List.mem_singleton_self u), if_pos hx, zero]
  · simpa only [paired_eq, guard zero, or_nil] using pair

/-- Recover the selected source of a nullable result, including
forwarded choices. A comparison alone cannot supply a core type. -/
theorem classify {inputs : Nullable.Inputs} {c : Nullable.Claim} {b : Boundary}
    {v : Nullable.Value} {bit : Bool}
    (ok : check integral uses = true) (mem : u ∈ uses)
    (tested : observe v.address u = some bit)
    (valid : Nullable.checkResults p inputs = true)
    (result : Returns p inputs owner slot off providers)
    (claim : Nullable.decode (inputs.claims owner) = some c)
    (safe : Admitted p b) (verified : b.member owner = some .verified)
    (row : inputs.storage slot = some v) :
    off = 0 ∧ (∀ id ∈ providers, b.member id = some .verified) ∧
      if bit = onNull u then v = .scalar 0 else
        ∃ id base, c = .core id ∧ v = .object id base true ∧ base ≠ 0 := by
  obtain ⟨zero, chain, actual, stored, supported⟩ :=
    Nullable.origin valid result claim safe verified
  have same := Option.some.inj (stored.symm.trans row)
  subst actual
  refine ⟨zero, chain, ?_⟩
  rw [observes ok mem] at tested
  cases v with
  | scalar bits =>
    have eq : bits = 0 := supported
    simp [Nullable.Value.address, eq] at tested
    simp [eq, tested]
  | object id base permanent =>
    obtain ⟨ty, pos, stable⟩ := supported
    rw [Nullable.Value.address, if_neg pos, Option.some.injEq] at tested
    have different : bit ≠ onNull u := by
      rw [← tested]
      cases onNull u <;> decide
    rw [if_neg different]
    exact ⟨id, base, ty, by rw [stable], pos⟩

/-- A comparison on the returned word can discharge the null guard.
The argument index and extent still come from the checked expression
and the caller's borrow, even if other inputs have the same address. -/
theorem borrow {args : Nat → BitVec 64} {body : Relative.Expr} {src : Option Nat}
    {addr : BitVec 64} {claims : List Relative.Claim} {c : Relative.Claim}
    {readable : Nat → Prop} {arity size field : Nat}
    (ok : check integral uses = true) (mem : u ∈ uses)
    (nonzero : observe addr u = some (!onNull u))
    (valid : Relative.validate arity body claims = some c)
    (actual : Relative.Produces args body src addr)
    (base : 0 < (args c.index).toNat)
    (caller : FieldReader.Borrow readable (args c.index) size (c.delta + field)) :
    src = some c.index ∧ addr.toNat = (args c.index).toNat + c.delta ∧
      0 < addr.toNat ∧ FieldReader.Borrow readable addr (size - c.delta) field := by
  apply Relative.result_borrow valid actual base (.inr ?_) caller
  intro eq
  rw [observes ok mem, if_pos eq] at nonzero
  cases h : onNull u <;> simp [h] at nonzero

/-- A pointer choice preserves the selected value unchanged. Follow
edges from the tested pointer back to the return that supplied it. -/
inductive Choice (n : Nat) where
  | source (owner : Nat)
  | join (first : Fin n) (rest : List (Fin n))

variable {n : Nat} {graph : Fin n → Choice n} {root : Fin n}

/-- A finite selection can visit a join repeatedly. It must end at
an actual producer, regardless of whether other paths terminate. -/
inductive Selects (graph : Fin n → Choice n) : Fin n → Nat → Prop where
  | source {i id} : graph i = .source id → Selects graph i id
  | join {i j id first rest} : graph i = .join first rest → j ∈ first :: rest →
      Selects graph j id → Selects graph i id

private def incoming (graph : Fin n → Choice n) (i j : Fin n) : Bool :=
  match graph i with
  | .source _ => false
  | .join first rest => (first :: rest).contains j

def owners (graph : Fin n → Choice n) (root : Fin n) : List Nat :=
  (RootDiscovery.discover [root] (incoming graph)).filterMap fun i =>
    match graph i with
    | .source id => some id
    | .join .. => none

/-- Enumerating the finite graph preserves exactly the possible
producer identities, including choices with cycles and shared inputs. -/
theorem owners_exact : owner ∈ owners graph root ↔ Selects graph root owner := by
  constructor
  · intro mem
    obtain ⟨i, found, value⟩ := List.mem_filterMap.mp mem
    have selected : Selects graph i owner := by
      cases h : graph i with
      | source id =>
        simp [h] at value
        exact .source (value ▸ h)
      | join => simp [h] at value
    have reach := (RootDiscovery.discovery_exact ..).mp found
    clear value found
    induction reach with
    | root mem =>
      simp at mem
      exact mem ▸ selected
    | @next before after _ edge ih =>
      cases h : graph before with
      | source => simp [incoming, h] at edge
      | join first rest => exact ih (.join h (by simpa [incoming, h] using edge) selected)
  · intro path
    apply List.mem_filterMap.mpr
    suffices ∀ i, Selects graph i owner → RootDiscovery.Reached [root] (incoming graph) i →
        ∃ j, RootDiscovery.Reached [root] (incoming graph) j ∧ graph j = .source owner by
      obtain ⟨j, reached, src⟩ := this root path (.root (by simp))
      exact ⟨j, (RootDiscovery.discovery_exact ..).mpr reached, by simp [src]⟩
    clear path
    intro i sel
    induction sel with
    | source h => exact fun reach => ⟨_, reach, h⟩
    | join h mem _ ih =>
      intro reach
      exact ih (.next reach (by simpa [incoming, h] using mem))

variable {inputs : Nullable.Inputs} {b : Boundary} {c : Nullable.Claim}

/-- Combine the producers of one pointer choice. A failed decoding
persists even when another producer always returns null. -/
private def combine : Option Nullable.Claim → Option Nullable.Claim → Option Nullable.Claim
  | none, _ | _, none => none
  | some .nullOnly, x | x, some .nullOnly => x
  | some (.core i), some (.core j) => if i = j then some (.core i) else none

private def allows (result : Option Nullable.Claim) (target : Nullable.Claim) : Prop :=
  ∃ sub, result = some sub ∧ (sub = .nullOnly ∨ sub = target)

private theorem combine_iff (x y : Option Nullable.Claim) :
    allows (combine x y) c ↔ allows x c ∧ allows y c := by
  match x, y with
  | none, _ | some _, none => simp [combine, allows]
  | some .nullOnly, some _ | some (.core _), some .nullOnly => simp [combine, allows]
  | some (.core i), some (.core j) =>
    by_cases h : i = j
    · simp [combine, h, allows]
    · simp [combine, h, allows]
      rintro rfl
      exact fun eq => h (by cases eq; rfl)

private def gather (b : Boundary) (inputs : Nullable.Inputs) : List Nat → Option Nullable.Claim
  | [] => some .nullOnly
  | id :: ids =>
    if b.member id = some .verified then
      combine (Nullable.decode (inputs.claims id)) (gather b inputs ids)
    else none

private theorem gather_iff (ids : List Nat) :
    allows (gather b inputs ids) c ↔
      ∀ id ∈ ids, b.member id = some .verified ∧ allows (Nullable.decode (inputs.claims id)) c := by
  induction ids with
  | nil => simp [gather, allows]
  | cons id ids ih =>
    rw [gather, List.forall_mem_cons]
    split
    · rename_i tier
      simp [combine_iff, ih, tier]
    · rename_i tier
      simp [allows, tier]

/-- Infer the strongest common declaration without a requested type.
An empty set has no producer and cannot establish a null result. -/
def inferChoice (graph : Fin n → Choice n) (root : Fin n)
    (b : Boundary) (inputs : Nullable.Inputs) : Option Nullable.Claim :=
  let ids := owners graph root
  if ids.isEmpty then none else gather b inputs ids

private theorem infer_allows : allows (inferChoice graph root b inputs) c ↔
    (∃ id, Selects graph root id) ∧
    ∀ id, Selects graph root id → b.member id = some .verified ∧
      allows (Nullable.decode (inputs.claims id)) c := by
  simp only [inferChoice, ← owners_exact]
  cases owners graph root with
  | nil => simp [allows]
  | cons => simp [gather_iff]

def checkChoice (graph : Fin n → Choice n) (root : Fin n)
    (b : Boundary) (inputs : Nullable.Inputs) (c : Nullable.Claim) : Bool :=
  decide (Nullable.decode [c] = some c) &&
    (inferChoice graph root b inputs).any fun sub => decide (sub = .nullOnly ∨ sub = c)

theorem choice_iff : checkChoice graph root b inputs c = true ↔
    Nullable.decode [c] = some c ∧ (∃ id, Selects graph root id) ∧
    ∀ id, Selects graph root id → b.member id = some .verified ∧
      ∃ sub, Nullable.decode (inputs.claims id) = some sub ∧ (sub = .nullOnly ∨ sub = c) := by
  simp only [checkChoice, Bool.and_eq_true, decide_eq_true_eq]
  apply and_congr_right
  intro _
  apply Iff.trans _ (infer_allows (graph := graph) (root := root) (b := b) (inputs := inputs) (c := c))
  cases inferChoice graph root b inputs <;> simp [allows]

/-- The inferred declaration is itself supplied by a reachable
producer. It accepts exactly the callers justified by all producers.
In particular, an all-null choice cannot invent a core type. -/
theorem infer_exact : inferChoice graph root b inputs = some c ↔
    checkChoice graph root b inputs c = true ∧
    ∃ id, Selects graph root id ∧ Nullable.decode (inputs.claims id) = some c := by
  constructor
  · intro inferred
    have accepted : allows (inferChoice graph root b inputs) c := ⟨c, inferred, .inr rfl⟩
    obtain ⟨nonempty, every⟩ := infer_allows.mp accepted
    have witness : ∃ id, Selects graph root id ∧ Nullable.decode (inputs.claims id) = some c := by
      apply Classical.byContradiction
      intro missing
      have only : allows (inferChoice graph root b inputs) .nullOnly := by
        apply infer_allows.mpr
        refine ⟨nonempty, ?_⟩
        intro id path
        obtain ⟨tier, sub, tag, subOK⟩ := every id path
        refine ⟨tier, sub, tag, .inl ?_⟩
        exact subOK.resolve_right fun eq => missing ⟨id, path, eq ▸ tag⟩
      have null : c = .nullOnly := by simpa [allows, inferred] using only
      obtain ⟨id, path⟩ := nonempty
      obtain ⟨_, sub, tag, subOK⟩ := every id path
      have eq : sub = c := subOK.elim (fun h => h.trans null.symm) (fun h => h)
      exact missing ⟨id, path, eq ▸ tag⟩
    refine ⟨choice_iff.mpr ⟨?_, nonempty, every⟩, witness⟩
    obtain ⟨id, _, tag⟩ := witness
    generalize inputs.claims id = tags at tag
    match tags with
    | [.nullOnly] | [.core (_+1)] => simp [Nullable.decode] at tag; subst c; rfl
    | [] | [.core 0] | _ :: _ :: _ => simp [Nullable.decode] at tag
  · rintro ⟨checked, id, path, tag⟩
    obtain ⟨_, nonempty, every⟩ := choice_iff.mp checked
    have accepts : allows (inferChoice graph root b inputs) c := infer_allows.mpr ⟨nonempty, every⟩
    obtain ⟨best, inferred, refines⟩ := accepts
    have self : allows (inferChoice graph root b inputs) best := ⟨best, inferred, .inr rfl⟩
    obtain ⟨_, sub, same, subOK⟩ := (infer_allows.mp self).2 id path
    have eq := Option.some.inj (same.symm.trans tag)
    subst sub
    rcases refines with rfl | rfl
    · rw [show c = .nullOnly by simpa using subOK]
      exact inferred
    · exact inferred

/-- Duplicating or reordering a join, or changing an unreachable
declaration, preserves inference. Only the reachable producers and
their verified status and decoded claims need to agree. -/
theorem infer_congr {m : Nat} {next : Fin m → Choice m} {start : Fin m}
    {after : Boundary} {updated : Nullable.Inputs}
    (same : ∀ id, Selects graph root id ↔ Selects next start id)
    (tiers : ∀ id, Selects graph root id →
      (b.member id = some .verified ↔ after.member id = some .verified))
    (tags : ∀ id, Selects graph root id →
      Nullable.decode (inputs.claims id) = Nullable.decode (updated.claims id)) :
    inferChoice graph root b inputs = inferChoice next start after updated := by
  apply Option.ext
  intro target
  change inferChoice graph root b inputs = some target ↔
    inferChoice next start after updated = some target
  simp only [infer_exact, choice_iff, ← same]
  apply and_congr
  · apply and_congr_right
    intro _
    apply and_congr_right
    intro _
    apply forall_congr'
    intro id
    apply forall_congr'
    intro path
    rw [tags id path, tiers id path]
  · apply exists_congr
    intro id
    apply and_congr_right
    intro path
    rw [tags id path]

/-- Classify the actual selected return, retaining the provider chain
of that return. A zero comparison on a sibling is insufficient. -/
theorem classify_choice {v : Nullable.Value} {bit : Bool}
    (ok : check integral uses = true) (mem : u ∈ uses)
    (tested : observe v.address u = some bit)
    (common : checkChoice graph root b inputs c = true)
    (selected : Selects graph root owner)
    (valid : Nullable.checkResults p inputs = true)
    (result : Returns p inputs owner slot off providers)
    (safe : Admitted p b) (row : inputs.storage slot = some v) :
    off = 0 ∧ (∀ id ∈ owner :: providers, b.member id = some .verified) ∧
      if bit = onNull u then v = .scalar 0 else
        ∃ id base, c = .core id ∧ v = .object id base true ∧ base ≠ 0 := by
  obtain ⟨tier, sub, tag, refines⟩ := (choice_iff.mp common).2.2 owner selected
  obtain ⟨zero, chain, value⟩ := classify ok mem tested valid result tag safe tier row
  refine ⟨zero, List.forall_mem_cons.mpr ⟨tier, chain⟩, ?_⟩
  by_cases isNull : bit = onNull u
  · simpa only [if_pos isNull] using value
  · rw [if_neg isNull] at value ⊢
    obtain ⟨id, base, ty, actual, pos⟩ := value
    rcases refines with rfl | rfl
    · contradiction
    · exact ⟨id, base, ty, actual, pos⟩

namespace OrderingGuard

/-- Compare two runtime pointers directly. The identifiers denote
evaluated values, so another load has a separate identifier. -/
inductive Predicate where
  | ult | ule | ugt | uge | slt | sle | sgt | sge

structure Edge where
  op : Predicate
  left : Nat
  right : Nat
  taken : Bool

def compare (x y : BitVec 64) : Predicate → Bool
  | .ult => decide (x.toNat < y.toNat)
  | .ule => decide (x.toNat ≤ y.toNat)
  | .ugt => decide (x.toNat > y.toNat)
  | .uge => decide (x.toNat ≥ y.toNat)
  | .slt => decide (x.toInt < y.toInt)
  | .sle => decide (x.toInt ≤ y.toInt)
  | .sgt => decide (x.toInt > y.toInt)
  | .sge => decide (x.toInt ≥ y.toInt)

def Follows (e : Edge) (values : Nat → BitVec 64) : Prop :=
  compare (values e.left) (values e.right) e.op = e.taken

/-- A false non-strict comparison puts the operands in strict order. -/
def larger (e : Edge) (id : Nat) : Bool :=
  match e.op, e.taken with
  | .ult, true | .uge, false => id == e.right
  | .ugt, true | .ule, false => id == e.left
  | _, _ => false

theorem nonzero {e : Edge} {id : Nat} {values : Nat → BitVec 64}
    (ok : larger e id = true) (path : Follows e values) : values id ≠ 0 := by
  obtain ⟨op, left, right, taken⟩ := e
  cases op <;> cases taken <;> simp [larger] at ok <;>
    subst id <;> intro zero <;> simp [Follows, compare, zero] at path

/-- For distinct operand identifiers this is all the nonzero information
in the edge alone. The operands can still have equal addresses. Signed
comparisons admit zero even as the strictly larger address. -/
theorem larger_iff (e : Edge) (id : Nat) (distinct : e.left ≠ e.right) :
    larger e id = true ↔ ∀ values, Follows e values → values id ≠ 0 := by
  refine ⟨fun ok _ path => nonzero ok path, ?_⟩
  intro always
  obtain ⟨op, left, right, taken⟩ := e
  change left ≠ right at distinct
  have probe (x y : BitVec 64) (edge : compare x y op = taken) :
      (if id = left then x else if id = right then y else 0) ≠ 0 :=
    always (fun i => if i = left then x else if i = right then y else 0)
      (by simpa [Follows, Ne.symm distinct] using edge)
  by_cases l : id = left
  · subst id
    simp only [if_pos rfl] at probe
    cases op <;> cases taken <;>
      first | exact beq_iff_eq.mpr rfl
            | exact False.elim (probe 0 0 (by decide) rfl)
            | exact False.elim (probe 0 1 (by decide) rfl)
            | exact False.elim (probe 0 (-1) (by decide) rfl)
  · simp only [if_neg l] at probe
    by_cases r : id = right
    · subst id
      simp only [if_pos rfl] at probe
      cases op <;> cases taken <;>
        first | exact beq_iff_eq.mpr rfl
              | exact False.elim (probe 0 0 (by decide) rfl)
              | exact False.elim (probe 1 0 (by decide) rfl)
              | exact False.elim (probe (-1) 0 (by decide) rfl)
    · simp only [if_neg r] at probe
      cases op <;> cases taken <;>
        first | exact False.elim (probe 0 0 (by decide) rfl)
              | exact False.elim (probe 0 1 (by decide) rfl)
              | exact False.elim (probe 1 0 (by decide) rfl)

/-- Eligibility requires a nonconstant integral pointer in the default
address space. It must be established separately for both operands. -/
def checkEdge (eligible : Nat → Bool) (e : Edge) (id : Nat) : Bool :=
  eligible e.left && eligible e.right && larger e id

variable {eligible : Nat → Bool} {e : Edge} {id : Nat} {values : Nat → BitVec 64}

/-- The strict edge supplies the same observation as testing the
selected value against zero. It gives no information about its extent. -/
theorem test (ok : checkEdge eligible e id = true) (path : Follows e values) :
    observe (values id) (Use.compare (width := 64) false 0) = some true := by
  have ne := nonzero (Bool.and_eq_true_iff.mp ok).2 path
  rw [observes (integral := true) (uses := [.compare false 0]) (by decide)
    (List.mem_singleton_self _), if_neg ne]
  rfl

/-- Each alternative pairs the comparison edge with the value selected
on that edge. The caller supplies all feasible alternatives. -/
def checkArms (eligible : Nat → Bool) (arms : List (Edge × Nat)) : Bool :=
  !arms.isEmpty && arms.all fun arm => checkEdge eligible arm.1 arm.2

/-- Independent paths may select different operands. One alternative
that still permits zero prevents a common nonzero conclusion. -/
theorem arms_iff (arms : List (Edge × Nat))
    (distinct : ∀ arm ∈ arms, arm.1.left ≠ arm.1.right) :
    checkArms eligible arms = true ↔ arms ≠ [] ∧
      ∀ arm ∈ arms, eligible arm.1.left = true ∧ eligible arm.1.right = true ∧
        ∀ env, Follows arm.1 env → env arm.2 ≠ 0 := by
  simp only [checkArms, Bool.and_eq_true, Bool.not_eq_true', List.all_eq_true, checkEdge]
  apply and_congr (by simp)
  apply forall_congr'
  intro arm
  apply forall_congr'
  intro mem
  rw [larger_iff _ _ (distinct arm mem), and_assoc]

/-- Bind the observation to the very value selected on this path.
All return sources still need a common checked declaration. -/
theorem selected_result {arms : List (Edge × Nat)} {v : Nullable.Value}
    (ok : checkArms eligible arms = true) (arm : (e, id) ∈ arms)
    (path : Follows e values) (same : values id = v.address)
    (common : checkChoice graph root b inputs c = true)
    (selected : Selects graph root owner)
    (valid : Nullable.checkResults p inputs = true)
    (result : Returns p inputs owner slot off providers)
    (safe : Admitted p b) (row : inputs.storage slot = some v) :
    off = 0 ∧ (∀ i ∈ owner :: providers, b.member i = some .verified) ∧
      ∃ ty base, c = .core ty ∧ v = .object ty base true ∧ base ≠ 0 := by
  have guard : checkEdge eligible e id = true :=
    List.all_eq_true.mp (Bool.and_eq_true_iff.mp ok).2 _ arm
  have observed := test guard path
  rw [same] at observed
  exact classify_choice (integral := true) (uses := [.compare false 0]) (by decide)
    (List.mem_singleton_self _) observed common selected valid result safe row

-- A strict comparison and the inverse of a non-strict comparison
-- select different larger operands. A reload or a literal is excluded.
example :
    let a : Edge := ⟨.ult, 0, 1, true⟩
    let b : Edge := ⟨.ule, 0, 1, false⟩
    let both := fun _ : Nat => true
    checkArms both [(a, 1), (b, 0)] = true ∧
    checkArms both [(a, 1), (b, 1)] = false ∧
    checkArms both [(a, 2)] = false ∧
    checkArms (fun i => i != 0) [(a, 1)] = false ∧
    checkArms both [] = false ∧
    compare (-1) 0 .slt = true ∧ larger ⟨.slt, 0, 1, true⟩ 1 = false := by decide

end OrderingGuard

-- A loop can choose the null arm or either occurrence of the same
-- typed return. A different reachable type invalidates the join.
private def diamond (i : Fin 4) : Choice 4 :=
  match i.val with
  | 0 => .join 1 [2]
  | 1 => .join 0 [2, 3]
  | 2 => .source 7
  | _ => .source 8

example :
    let b : Boundary := ⟨fun _ => some .verified, fun _ => none, fun _ => false⟩
    let facts := fun alt : Nullable.Claim =>
      (⟨fun _ => none, fun i => if i = 7 then [.core 3] else [alt], fun _ => []⟩ : Nullable.Inputs)
    checkChoice diamond 0 b (facts .nullOnly) (.core 3) = true ∧
    inferChoice diamond 0 b (facts .nullOnly) = some (.core 3) ∧
    inferChoice diamond 3 b (facts .nullOnly) = some .nullOnly ∧
    inferChoice diamond 0 b (facts (.core 4)) = none ∧
    checkChoice diamond 0 b (facts (.core 4)) (.core 3) = false ∧
    checkChoice diamond 2 b (facts (.core 4)) (.core 3) = true ∧
    checkChoice (fun i : Fin 1 => .join i []) 0 b (facts .nullOnly) (.core 3) = false := by decide

example :
    check true [Use.compare (width := 64) true 0, .compare false 0] = true ∧
    check true [Use.compare (width := 64) true 0, .compare false 1] = false ∧
    check true [Use.compare (width := 64) true 0, .other] = false ∧
    check false [Use.compare (width := 64) true 0] = false ∧
    check true ([] : List (Use 64)) = false ∧
    check true [Use.compare (width := 32) true 0] = false ∧
    observe (BitVec.ofNat 64 (2^32)) (Use.compare (width := 32) true 0) = some true ∧
    observe (BitVec.ofNat 64 (2^32)) (Use.compare (width := 64) true 0) = some false := by decide

end AddressTest

namespace Stack

/-- Only ordinary stack pointers with known constant offsets are represented.
Frame numbers count from the oldest live caller. Offsets are relative to
the high end of that frame, before any machine address arithmetic. -/
structure Pointer where
  frame : Nat
  offset : Int
  deriving DecidableEq

/-- An absent slot gives no pointer evidence. This includes a partial
spill. The slots come from the actual arguments, independently of the
declaration selecting one of them. -/
structure Call where
  slots : List (Option Pointer)
  index : Nat
  delta : Int
  localSize : Nat

def expected (limit : Nat) (sizes : List Nat) (call : Call) : Option Pointer := do
  let input ← call.slots[call.index]?.join
  let size ← sizes[input.frame]?
  let off := input.offset + call.delta
  if -(limit : Int) ≤ input.offset ∧ input.offset ≤ 0 ∧ -(size : Int) ≤ off ∧ off < 0
  then some ⟨input.frame, off⟩ else none

/-- Outer call first. Each wrapper forwards the actual inner result
unchanged. Its own frame is live for the inner call but not at its exit. -/
def checkPath (limit : Nat) (sizes : List Nat) (actual : Pointer) : List Call → Bool
  | [] => true
  | call :: rest =>
    expected limit sizes call == some actual &&
    checkPath limit (sizes ++ [call.localSize]) actual rest

def Matches (limit : Nat) (actual : Pointer) (call : Call) : Prop :=
  ∃ off : Int, call.slots[call.index]? = some (some ⟨actual.frame, off⟩) ∧
    -(limit : Int) ≤ off ∧ off ≤ 0 ∧ off + call.delta = actual.offset

variable {limit : Nat} {sizes : List Nat} {actual : Pointer} {first : Call} {rest : List Call}

private theorem expected_iff :
    expected limit sizes first = some actual ↔
      (∃ size, sizes[actual.frame]? = some size ∧ -(size : Int) ≤ actual.offset ∧
        actual.offset < 0) ∧ Matches limit actual first := by
  rcases actual with ⟨frame, pos⟩
  cases slot : first.slots[first.index]? with
  | none => simp [expected, Matches, slot]
  | some arg =>
    cases arg with
    | none => simp [expected, Matches, slot]
    | some ptr =>
      rcases ptr with ⟨src, off⟩
      by_cases same : src = frame
      · subst src
        cases h : sizes[frame]? with
        | none => simp [expected, Matches, slot, h]
        | some size =>
          simp [expected, Matches, slot, h]
          omega
      · cases h : sizes[src]? <;> simp [expected, Matches, slot, h, same]

/-- The result survives every pop precisely when its byte belongs to a
frame that predates the outer call and every declared input agrees.
Newer locals cannot extend the original frame, even at equal offsets. -/
theorem path_iff :
    checkPath limit sizes actual (first :: rest) = true ↔
      (∃ size, sizes[actual.frame]? = some size ∧ -(size : Int) ≤ actual.offset ∧
        actual.offset < 0) ∧ ∀ call ∈ first :: rest, Matches limit actual call := by
  induction rest generalizing sizes first with
  | nil => simp [checkPath, expected_iff]
  | cons next tail ih =>
    rw [checkPath, Bool.and_eq_true, beq_iff_eq, expected_iff, ih]
    constructor
    · rintro ⟨⟨live, matchFirst⟩, _, more⟩
      exact ⟨live, List.forall_mem_cons.mpr ⟨matchFirst, more⟩⟩
    · rintro ⟨⟨size, found, low, high⟩, all⟩
      obtain ⟨matchFirst, more⟩ := List.forall_mem_cons.mp all
      have bound := (List.getElem?_eq_some_iff.mp found).choose
      exact ⟨⟨⟨size, found, low, high⟩, matchFirst⟩,
        ⟨size, by rwa [List.getElem?_append_left bound], low, high⟩, more⟩

/-- With the returned pointer and argument slots fixed, a declaration
at any depth has exactly one possible signed displacement. -/
theorem displacement_iff {pre post : List Call} {call : Call} (delta : Int)
    (ok : checkPath limit sizes actual (pre ++ call :: post) = true) :
    checkPath limit sizes actual (pre ++ {call with delta := delta} :: post) = true ↔
      delta = call.delta := by
  induction pre generalizing sizes with
  | nil =>
    simp only [List.nil_append] at ok ⊢
    constructor
    · intro changed
      obtain ⟨x, origSlot, _, _, orig⟩ := (path_iff.mp ok).2 call (by simp)
      obtain ⟨y, nextSlot, _, _, newEq⟩ :=
        (path_iff.mp changed).2 {call with delta := delta} (by simp)
      change call.slots[call.index]? = some (some ⟨actual.frame, y⟩) at nextSlot
      have same : x = y := by simpa using origSlot.symm.trans nextSlot
      change y + delta = actual.offset at newEq
      omega
    · rintro rfl
      exact ok
  | cons head tail ih =>
    simp only [List.cons_append, checkPath, Bool.and_eq_true] at ok ⊢
    rw [ih ok.2, and_iff_right ok.1]

/-- The caller supplies byte tags and the saved pointer for each
outgoing slot. Offsets start at the argument area, not the frame top. -/
structure Area where
  outgoing : Nat
  incoming : Nat
  spilled : Nat → Bool
  saved : Nat → Option Pointer

def recover (area : Area) (pos : Nat) : Option Pointer :=
  if pos % 8 = 0 ∧ pos + 8 ≤ min area.outgoing area.incoming ∧
      (List.range 8).all (fun i => area.spilled (pos + i)) = true
  then area.saved pos else none

/-- A stack-passed input used anywhere along the return chain has
a complete pointer spill covering both argument areas. The signed
adjustment applies to the saved pointer, not the argument slot. -/
theorem spill_source (ok : checkPath limit sizes actual (first :: rest) = true)
    {call : Call} (member : call ∈ first :: rest) {area : Area} {pos : Nat}
    (slot : call.slots[call.index]? = some (recover area pos)) :
    pos % 8 = 0 ∧ pos + 8 ≤ area.outgoing ∧ pos + 8 ≤ area.incoming ∧
    (∀ i, i < 8 → area.spilled (pos + i) = true) ∧
    ∃ off, area.saved pos = some ⟨actual.frame, off⟩ ∧
      off + call.delta = actual.offset := by
  obtain ⟨off, found, _, _, delta⟩ := (path_iff.mp ok).2 call member
  have ptr := Option.some.inj (slot.symm.trans found)
  unfold recover at ptr
  split at ptr
  · rename_i h
    obtain ⟨aligned, fits, tags⟩ := h
    have outgoing := Nat.le_trans fits (Nat.min_le_left _ _)
    have incoming := Nat.le_trans fits (Nat.min_le_right _ _)
    exact ⟨aligned, outgoing, incoming,
      fun i small => List.all_eq_true.mp tags i (List.mem_range.mpr small), off, ptr, delta⟩
  · contradiction

/-- A decoded store into the outgoing argument area. A pointer is
known only for a classified pointer store. A zero width has no effect. -/
structure Store where
  start : Nat
  bytes : Nat
  value : Option Pointer
  deriving DecidableEq

def Store.touches (w : Store) (pos : Nat) : Bool :=
  decide (0 < w.bytes ∧ w.start < pos + 8 ∧ pos < w.start + w.bytes)

/-- Each written byte loses its spill tag unless it belongs to a
complete aligned pointer store. Old saved values can remain at other
offsets, but recovering one still requires all eight tags. -/
def Area.write (a : Area) (w : Store) : Area :=
  let full := decide (w.start % 8 = 0 ∧ w.bytes = 8) && w.value.isSome
  { a with
    spilled := fun i =>
      if w.start ≤ i ∧ i < w.start + w.bytes then full else a.spilled i
    saved := fun i =>
      if i = w.start ∧ 0 < w.bytes then w.value else a.saved i }

def Area.record (outgoing incoming : Nat) (writes : List Store) : Area :=
  writes.foldl Area.write ⟨outgoing, incoming, fun _ => false, fun _ => none⟩

private theorem recover_iff {a : Area} {pos : Nat} {p : Pointer} :
    recover a pos = some p ↔
      pos % 8 = 0 ∧ pos + 8 ≤ a.outgoing ∧ pos + 8 ≤ a.incoming ∧
      (∀ i, i < 8 → a.spilled (pos + i) = true) ∧ a.saved pos = some p := by
  simp [recover, List.all_eq_true, Nat.le_min, and_assoc]

/-- On overlap, even one changed byte suffices to invalidate the old
pointer. Two aligned eight-byte slots cannot partially overlap. -/
theorem recover_write {a : Area} {pos : Nat} {p : Pointer} {w : Store}
    (aligned : pos % 8 = 0) (out : pos + 8 ≤ a.outgoing) (inc : pos + 8 ≤ a.incoming) :
    recover (a.write w) pos = some p ↔
      if w.touches pos then w = ⟨pos, 8, some p⟩ else recover a pos = some p := by
  rw [recover_iff, recover_iff]
  simp only [Area.write, aligned, out, inc, true_and]
  by_cases hit : w.touches pos = true
  · rw [if_pos hit]
    simp only [Store.touches, decide_eq_true_eq] at hit
    constructor
    · rintro ⟨tags, saved⟩
      let i := w.start - pos
      have tag := tags i (by unfold i; omega)
      rw [if_pos (by unfold i; omega)] at tag
      obtain ⟨⟨base, width⟩, _⟩ := (show (w.start % 8 = 0 ∧ w.bytes = 8) ∧
        w.value.isSome = true by simpa only [Bool.and_eq_true, decide_eq_true_eq] using tag)
      have same : pos = w.start := by omega
      rw [if_pos ⟨same, hit.1⟩] at saved
      cases w
      simp_all
    · rintro rfl
      refine ⟨fun i small => ?_, ?_⟩
      · simp [aligned, small]
      · simp
  · rw [if_neg hit]
    simp only [Store.touches, decide_eq_true_eq] at hit
    rw [if_neg (show ¬ (pos = w.start ∧ 0 < w.bytes) by omega)]
    apply and_congr_left
    intro _
    apply forall_congr'
    intro i
    apply forall_congr'
    intro small
    rw [if_neg (by omega)]

private theorem write_sizes (ws : List Store) (a : Area) :
    (ws.foldl Area.write a).outgoing = a.outgoing ∧
    (ws.foldl Area.write a).incoming = a.incoming := by
  induction ws generalizing a with
  | nil => exact ⟨rfl, rfl⟩
  | cons w ws ih => exact ih (a.write w)

/-- A later overlapping write decides the result independently of
earlier tags. Without one, even a saved pointer from before the trace
survives unchanged. -/
private theorem recover_suffix {a : Area} {pos : Nat} {p : Pointer} (writes : List Store) :
    recover (writes.foldl Area.write a) pos = some p ↔
      match writes.reverse.find? (fun w => w.touches pos) with
      | none => recover a pos = some p
      | some w => pos % 8 = 0 ∧ pos + 8 ≤ a.outgoing ∧ pos + 8 ≤ a.incoming ∧
          w = ⟨pos, 8, some p⟩ := by
  rw [← List.reverse_reverse writes, List.reverse_reverse writes.reverse]
  generalize writes.reverse = stores
  induction stores with
  | nil => rfl
  | cons w ws ih =>
    rw [List.reverse_cons, List.foldl_append, List.foldl_cons, List.foldl_nil, List.find?_cons]
    obtain ⟨out, inc⟩ := write_sizes ws.reverse a
    by_cases ok : pos % 8 = 0 ∧ pos + 8 ≤ a.outgoing ∧ pos + 8 ≤ a.incoming
    · obtain ⟨aligned, fitsOut, fitsIn⟩ := ok
      rw [recover_write aligned (by rwa [out]) (by rwa [inc])]
      cases w.touches pos
      · exact ih
      · simp only [if_true, aligned, fitsOut, fitsIn, true_and]
    · have invalid (extra : Prop) :
          ¬ (pos % 8 = 0 ∧ pos + 8 ≤ a.outgoing ∧ pos + 8 ≤ a.incoming ∧ extra) :=
        fun h => ok ⟨h.1, h.2.1, h.2.2.1⟩
      cases w.touches pos <;> cases ws.find? (fun x => x.touches pos) <;>
        simp only [recover_iff, Area.write, out, inc, invalid, iff_self]

/-- Forward byte tracking from an empty area agrees with an independent
backwards search for the last store touching the slot. -/
theorem last_spill_iff {outgoing incoming pos : Nat} {writes : List Store} {p : Pointer} :
    recover (Area.record outgoing incoming writes) pos = some p ↔
      pos % 8 = 0 ∧ pos + 8 ≤ outgoing ∧ pos + 8 ≤ incoming ∧
      writes.reverse.find? (fun w => w.touches pos) = some ⟨pos, 8, some p⟩ := by
  rw [Area.record, recover_suffix]
  cases writes.reverse.find? (fun w => w.touches pos) <;> simp [recover_iff]

/-- At a control-flow join keep only the common extent, common byte
tags and pointers whose frame and offset agree on both paths. -/
def Area.merge (a b : Area) : Area :=
  ⟨min a.outgoing b.outgoing, min a.incoming b.incoming,
   fun i => a.spilled i && b.spilled i,
   fun pos => if a.saved pos = b.saved pos then a.saved pos else none⟩

theorem recover_merge_iff {a b : Area} {pos : Nat} {p : Pointer} :
    recover (a.merge b) pos = some p ↔ recover a pos = some p ∧ recover b pos = some p := by
  simp only [recover_iff, Area.merge, Nat.le_min, Bool.and_eq_true]
  constructor
  · rintro ⟨aligned, ⟨left, right⟩, ⟨inA, inB⟩, tags, saved⟩
    split at saved
    · rename_i same
      exact ⟨⟨aligned, left, inA, fun i lt => (tags i lt).1, saved⟩,
        aligned, right, inB, fun i lt => (tags i lt).2, same.symm.trans saved⟩
    · contradiction
  · rintro ⟨⟨aligned, left, inA, tagsA, savedA⟩, _, right, inB, tagsB, savedB⟩
    exact ⟨aligned, ⟨left, right⟩, ⟨inA, inB⟩, fun i lt => ⟨tagsA i lt, tagsB i lt⟩,
      by simp [savedA, savedB]⟩

/-- A common suffix can be checked once, including when the two
predecessors are themselves joins with different argument bounds. -/
theorem merge_suffix_iff {pos : Nat} {p : Pointer} (a b : Area) (suffix : List Store) :
    recover (suffix.foldl Area.write (a.merge b)) pos = some p ↔
      recover (suffix.foldl Area.write a) pos = some p ∧
      recover (suffix.foldl Area.write b) pos = some p := by
  simp only [recover_suffix suffix]
  cases suffix.reverse.find? (fun w => w.touches pos) with
  | none => exact recover_merge_iff
  | some w =>
    simp only [Area.merge, Nat.le_min]
    constructor
    · rintro ⟨aligned, ⟨outA, outB⟩, ⟨inA, inB⟩, saved⟩
      exact ⟨⟨aligned, outA, inA, saved⟩, aligned, outB, inB, saved⟩
    · rintro ⟨⟨aligned, outA, inA, saved⟩, _, outB, inB, _⟩
      exact ⟨aligned, ⟨outA, outB⟩, ⟨inA, inB⟩, saved⟩

/-- Finite control flow up to a call. A join processes the common
stores after either predecessor. A leaf may have no stores, so a path
that omits the spill remains represented. -/
inductive Flow where
  | block (writes : List Store)
  | join (left right : Flow) (suffix : List Store)

def Flow.run (outgoing incoming : Nat) : Flow → Area
  | .block ws => Area.record outgoing incoming ws
  | .join a b ws =>
    ws.foldl Area.write ((a.run outgoing incoming).merge (b.run outgoing incoming))

/-- Independent path expansion for the specification only. -/
def Flow.paths : Flow → List (List Store)
  | .block ws => [ws]
  | .join a b ws => (a.paths ++ b.paths).map (· ++ ws)

/-- Joining at every branch loses no recoverable pointer common to
all paths. Carrying the remaining stores through the induction allows
a later complete spill to repair disagreement at any earlier join. -/
theorem Flow.replay_iff {pos outgoing incoming : Nat} {p : Pointer}
    (flow : Flow) (after : List Store) :
    recover (after.foldl Area.write (flow.run outgoing incoming)) pos = some p ↔
      ∀ ws ∈ flow.paths, recover (Area.record outgoing incoming (ws ++ after)) pos = some p := by
  induction flow generalizing after with
  | block ws => simp [run, paths, Area.record, List.foldl_append]
  | join a b ws left right =>
    rw [run, ← List.foldl_append, merge_suffix_iff, left, right]
    simp [paths, List.append_assoc, or_imp, forall_and]

/-- For any finite nesting of joins, each path's last overlapping
store must save exactly the same pointer at the selected slot. -/
theorem Flow.recover_iff {pos outgoing incoming : Nat} {p : Pointer} (flow : Flow) :
    recover (flow.run outgoing incoming) pos = some p ↔
      ∀ ws ∈ flow.paths, pos % 8 = 0 ∧ pos + 8 ≤ outgoing ∧ pos + 8 ≤ incoming ∧
        ws.reverse.find? (fun w => w.touches pos) = some ⟨pos, 8, some p⟩ := by
  simpa only [List.foldl_nil, List.append_nil, last_spill_iff] using
    flow.replay_iff (pos := pos) (outgoing := outgoing) (incoming := incoming) (p := p) []

/-- Every failed recovery has a concrete explanation. Either one
path has no usable spill or two paths recover different pointers. -/
theorem Flow.failure_iff {pos outgoing incoming : Nat} (flow : Flow) :
    recover (flow.run outgoing incoming) pos = none ↔
      (∃ ws ∈ flow.paths, recover (Area.record outgoing incoming ws) pos = none) ∨
      (∃ a ∈ flow.paths, ∃ b ∈ flow.paths,
        recover (Area.record outgoing incoming a) pos ≠
        recover (Area.record outgoing incoming b) pos) := by
  have all (p : Pointer) :
      recover (flow.run outgoing incoming) pos = some p ↔
        ∀ ws ∈ flow.paths, recover (Area.record outgoing incoming ws) pos = some p := by
    simpa using flow.replay_iff (pos := pos) (outgoing := outgoing) (incoming := incoming)
      (p := p) []
  constructor
  · intro failed
    have path : ∃ ws, ws ∈ flow.paths := by
      clear failed all
      induction flow with
      | block ws => exact ⟨ws, by simp [paths]⟩
      | join a b suffix left _ =>
        obtain ⟨ws, member⟩ := left
        exact ⟨ws ++ suffix, by rw [paths]; exact List.mem_map.mpr ⟨ws, List.mem_append.mpr (.inl member), rfl⟩⟩
    obtain ⟨a, ha⟩ := path
    cases found : recover (Area.record outgoing incoming a) pos with
    | none => exact Or.inl ⟨a, ha, found⟩
    | some p =>
      right
      apply Classical.byContradiction
      intro same
      have result := (all p).mpr fun b hb => by
        apply Classical.byContradiction
        intro different
        exact same ⟨a, ha, b, hb, by rw [found]; exact Ne.symm different⟩
      rw [failed] at result
      contradiction
  · intro reason
    cases found : recover (flow.run outgoing incoming) pos with
    | none => rfl
    | some p =>
      have every := (all p).mp found
      rcases reason with ⟨ws, hw, bad⟩ | ⟨a, ha, b, hb, different⟩
      · rw [every ws hw] at bad
        contradiction
      · exact (different ((every a ha).trans (every b hb).symm)).elim

/-- The selected argument of any wrapper in a checked return chain
comes from an intact spill on every path to that call. -/
theorem merged_spill_source (ok : checkPath limit sizes actual (first :: rest) = true)
    {call : Call} (member : call ∈ first :: rest) {pos outgoing incoming : Nat}
    {flow : Flow}
    (slot : call.slots[call.index]? = some (recover (flow.run outgoing incoming) pos)) :
    ∃ off, off + call.delta = actual.offset ∧
      ∀ ws ∈ flow.paths, ws.reverse.find? (fun w => w.touches pos) =
        some ⟨pos, 8, some ⟨actual.frame, off⟩⟩ := by
  obtain ⟨off, found, _, _, delta⟩ := (path_iff.mp ok).2 call member
  have recovered := Option.some.inj (slot.symm.trans found)
  exact ⟨off, delta, fun ws path => (flow.recover_iff.mp recovered ws path).2.2.2⟩

/-- After a successful return, a read at a nonnegative displacement
fits precisely when its end stays at or below the original frame top. -/
theorem result_extent {base : BitVec 64} {size : Nat}
    (ok : checkPath limit sizes actual (first :: rest) = true)
    (frame : sizes[actual.frame]? = some size) (extent : base.toNat + size ≤ 2^64) :
    let pos := (size + actual.offset).toNat
    let addr := base + BitVec.ofNat 64 size + BitVec.ofInt 64 actual.offset
    addr.toNat = base.toNat + pos ∧
      ∀ skip width : Nat, pos + skip + width ≤ size ↔ actual.offset + skip + width ≤ 0 := by
  obtain ⟨other, found, low, high⟩ := (path_iff.mp ok).1
  have same := Option.some.inj (frame.symm.trans found)
  subst other
  have bound : (size + actual.offset).toNat + 1 ≤ size := by omega
  have shift : BitVec.ofNat 64 size + BitVec.ofInt 64 actual.offset =
      BitVec.ofNat 64 (size + actual.offset).toNat := by
    have eq : (size : Int) + actual.offset = ↑(size + actual.offset).toNat := by omega
    calc
      _ = BitVec.ofInt 64 (size + actual.offset) := by simp [BitVec.ofInt_add]
      _ = _ := by simpa only [BitVec.ofInt_natCast] using congrArg (BitVec.ofInt 64) eq
  have addr : (base + BitVec.ofNat 64 size + BitVec.ofInt 64 actual.offset).toNat =
      base.toNat + (size + actual.offset).toNat := by
    rw [BitVec.add_assoc, shift]
    rw [BitVec.toNat_add, BitVec.toNat_ofNat, Nat.mod_eq_of_lt (show
      (size + actual.offset).toNat < 2^64 by omega), Nat.mod_eq_of_lt (by omega)]
  exact ⟨addr, fun _ _ => by omega⟩

/-- An exit places the first byte inside the frame. A subsequent load needs its entire
view inside the original allocation and independent evidence that the
bytes are readable. The allocation base is its lowest byte address. -/
theorem result_borrow {base : BitVec 64} {size view field : Nat} {readable : Nat → Prop}
    (ok : checkPath limit sizes actual (first :: rest) = true)
    (frame : sizes[actual.frame]? = some size) (extent : base.toNat + size ≤ 2^64)
    (fits : actual.offset + view ≤ 0) (inside : field + 4 ≤ view)
    (aligned : (base.toNat + (size + actual.offset).toNat + field) % 4 = 0)
    (live : ∀ i, i < view → readable (base.toNat + (size + actual.offset).toNat + i)) :
    let pos := (size + actual.offset).toNat
    let addr := base + BitVec.ofNat 64 size + BitVec.ofInt 64 actual.offset
    pos + view ≤ size ∧ addr.toNat = base.toNat + pos ∧
      FieldReader.Borrow readable addr view field := by
  obtain ⟨addr, within⟩ := result_extent ok frame extent
  have bound : (size + actual.offset).toNat + view ≤ size := by
    simpa using (within 0 view).mpr (by simpa using fits)
  exact ⟨bound, addr, by rw [addr]; omega, inside, by rwa [addr], by rwa [addr]⟩

/-- Store payloads are independent of the spill classification. The
bytes of a scalar or partial write can have arbitrary values. -/
structure Write where
  store : Store
  data : Bytes.Memory

def Write.apply (base : Nat) (mem : Bytes.Memory) (w : Write) : Bytes.Memory :=
  fun addr =>
    let start := base + w.store.start
    if start ≤ addr ∧ addr < start + w.store.bytes then w.data (addr - start)
    else mem addr

/-- A decoded full pointer store writes the actual address bits for
its frame. Equal bytes alone do not confer pointer provenance. -/
def Write.Faithful (top : Nat → BitVec 64) (w : Write) : Prop :=
  ∀ p, w.store.value = some p → w.store.bytes = 8 →
    ∀ i, i < 8 → w.data i = Bytes.byte (top p.frame + BitVec.ofInt 64 p.offset) i

private theorem last_bytes {top : Nat → BitVec 64} {writes : List Write}
    {pos : Nat} {p : Pointer} (base : Nat) (mem : Bytes.Memory)
    (faithful : ∀ w ∈ writes, w.Faithful top)
    (last : (writes.map Write.store).reverse.find? (fun w => w.touches pos) =
      some ⟨pos, 8, some p⟩) :
    ∀ i, i < 8 → writes.foldl (Write.apply base) mem (base + pos + i) =
      Bytes.byte (top p.frame + BitVec.ofInt 64 p.offset) i := by
  rw [← List.map_reverse] at last
  rw [← List.reverse_reverse writes]
  rw [← List.reverse_reverse writes] at faithful
  generalize writes.reverse = ws at *
  induction ws with
  | nil => contradiction
  | cons w ws ih =>
    rw [List.reverse_cons, List.foldl_append, List.foldl_cons, List.foldl_nil]
    rw [List.map_cons, List.find?_cons] at last
    intro i small
    rw [List.reverse_cons] at faithful
    by_cases hit : w.store.touches pos = true
    · rw [hit] at last
      have saved := Option.some.inj last
      have bytes := faithful w (by simp) p (by rw [saved]) (by rw [saved]) i small
      simp [Write.apply, saved, small, show base + pos + i - (base + pos) = i by omega, bytes]
    · rw [Bool.eq_false_iff.mpr hit] at last
      have prior := ih (fun v hv => faithful v (List.mem_append.mpr (.inl hv))) last i small
      simp only [Store.touches, decide_eq_true_eq] at hit
      simp only [Write.apply]
      rw [if_neg (by omega)]
      exact prior

/-- Read the selected eight bytes from the resulting memory using the
native little-endian reader. The whole slot must fit without wrap. -/
theorem Flow.read_spill {flow : Flow} {pos outgoing incoming : Nat} {p : Pointer}
    {top : Nat → BitVec 64} {writes : List Write} {base : BitVec 64} (mem : Bytes.Memory)
    (ok : recover (flow.run outgoing incoming) pos = some p)
    (path : writes.map Write.store ∈ flow.paths)
    (faithful : ∀ w ∈ writes, w.Faithful top) (room : base.toNat + outgoing ≤ 2^64) :
    X86Control.readWord (writes.foldl (Write.apply base.toNat) mem)
      (base + BitVec.ofNat 64 pos) = top p.frame + BitVec.ofInt 64 p.offset := by
  obtain ⟨_, fits, _, last⟩ := flow.recover_iff.mp ok _ path
  apply NativeCells.read_word_of_bytes
  intro i small
  have addr : (base + BitVec.ofNat 64 pos + BitVec.ofNat 64 i).toNat =
      base.toNat + pos + i := by
    rw [BitVec.toNat_add, BitVec.toNat_add, BitVec.toNat_ofNat, BitVec.toNat_ofNat,
      Nat.mod_eq_of_lt (show pos < 2^64 by omega),
      Nat.mod_eq_of_lt (show base.toNat + pos < 2^64 by omega),
      Nat.mod_eq_of_lt (show i < 2^64 by omega), Nat.mod_eq_of_lt (by omega)]
  rw [addr]
  exact last_bytes _ mem faithful last i small

/-- The actual word loaded from the argument slot, adjusted by the
wrapper's signed displacement, yields the bounded caller borrow. -/
theorem loaded_borrow {flow : Flow} {pos outgoing incoming : Nat}
    {top : Nat → BitVec 64} {writes : List Write} {argBase base : BitVec 64}
    {size view field : Nat} {readable : Nat → Prop} (mem : Bytes.Memory)
    (ok : checkPath limit sizes actual (first :: rest) = true)
    {call : Call} (member : call ∈ first :: rest)
    (slot : call.slots[call.index]? = some (recover (flow.run outgoing incoming) pos))
    (path : writes.map Write.store ∈ flow.paths)
    (faithful : ∀ w ∈ writes, w.Faithful top) (room : argBase.toNat + outgoing ≤ 2^64)
    (frame : sizes[actual.frame]? = some size) (extent : base.toNat + size ≤ 2^64)
    (layout : top actual.frame = base + BitVec.ofNat 64 size)
    (fits : actual.offset + view ≤ 0) (inside : field + 4 ≤ view)
    (aligned : (base.toNat + (size + actual.offset).toNat + field) % 4 = 0)
    (live : ∀ i, i < view → readable (base.toNat + (size + actual.offset).toNat + i)) :
    let word := X86Control.readWord (writes.foldl (Write.apply argBase.toNat) mem)
      (argBase + BitVec.ofNat 64 pos)
    let addr := word + BitVec.ofInt 64 call.delta
    addr.toNat = base.toNat + (size + actual.offset).toNat ∧
      FieldReader.Borrow readable addr view field := by
  obtain ⟨off, found, _, _, delta⟩ := (path_iff.mp ok).2 call member
  have load := Flow.read_spill mem (Option.some.inj (slot.symm.trans found)) path faithful room
  dsimp only at load ⊢
  rw [load, BitVec.add_assoc _ (BitVec.ofInt 64 off), ← BitVec.ofInt_add, delta, layout]
  exact (result_borrow ok frame extent fits inside aligned live).2

/-- The address and borrow from `loaded_borrow` describe the read after
the argument stores. If every store misses the selected field, the
certified reader sees the original value. Other frame bytes may change. -/
theorem load_after_spills {writes : List Write} {argBase target view field : Nat}
    {addr : BitVec 64} {readable : Nat → Prop} {program : FieldReader.Program}
    (mem : Bytes.Memory) (result : FieldReader.Word)
    (resolved : addr.toNat = target ∧ FieldReader.Borrow readable addr view field)
    (cert : FieldReader.Certificate program field)
    (apart : ∀ w ∈ writes, argBase + w.store.start + w.store.bytes ≤ target + field ∨
      target + field + 4 ≤ argBase + w.store.start) :
    let bytes := writes.foldl (Write.apply argBase) mem
    let value := Bytes.readNat mem (target + field)
    Replacement.Execution (FieldReader.Step program) ⟨0, result, addr, bytes, false⟩ [value]
      ⟨2, BitVec.ofNat 64 value, addr, bytes, true⟩ ∧
    ∀ i, i < 4 → readable (target + field + i) := by
  obtain ⟨eq, borrow⟩ := resolved
  have same : Bytes.read (writes.foldl (Write.apply argBase) mem) (target + field) =
      Bytes.read mem (target + field) := by
    apply Bytes.read_frame
    intro i small
    induction writes generalizing mem with
    | nil => rfl
    | cons w tail ih =>
      obtain ⟨miss, rest⟩ := List.forall_mem_cons.mp apart
      rw [List.foldl_cons, ih _ rest]
      unfold Write.apply
      rw [if_neg (by omega)]
  have run := FieldReader.field_execution cert (writes.foldl (Write.apply argBase) mem)
    addr result view borrow.extent borrow.field
  rw [eq, ← Bytes.read_toNat, same, Bytes.read_toNat] at run
  refine ⟨run, ?_⟩
  intro i small
  have live := FieldReader.access_readable borrow i small
  rwa [Bytes.address_no_wrap addr field view borrow.extent borrow.field, eq] at live

/- The seventh slot supplies an interior pointer. Both wrappers return
the same byte, one by moving backwards and the other forwards. -/
private def outer : Call :=
  ⟨List.replicate 6 none ++ [some ⟨0, -4⟩], 6, -4, 32⟩
private def inner : Call := ⟨[some ⟨0, -12⟩], 0, 4, 16⟩

example : checkPath 512 [16] ⟨0, -8⟩ [outer, inner] = true ∧
    checkPath 512 [16] ⟨0, -8⟩ [{outer with index := 5}, inner] = false ∧
    checkPath 512 [16] ⟨0, -8⟩ [outer, {inner with delta := 8}] = false ∧
    checkPath 512 [16] ⟨0, -8⟩ [outer, {inner with slots := [some ⟨1, -12⟩]}] =
      false := by decide

private def outgoing : Area :=
  ⟨16, 16, fun _ => true, fun pos => if pos = 8 then some ⟨0, -4⟩ else none⟩

private def seventh (area : Area) : Call :=
  {outer with slots := List.replicate 6 none ++ [recover area 8]}

example : checkPath 512 [16] ⟨0, -8⟩ [seventh outgoing, inner] = true ∧
    checkPath 512 [16] ⟨0, -8⟩
      [seventh {outgoing with spilled := fun i => i != 15}, inner] = false ∧
    checkPath 512 [16] ⟨0, -8⟩
      [seventh {outgoing with incoming := 15}, inner] = false ∧
    checkPath 512 [16] ⟨0, -8⟩
      [seventh {outgoing with outgoing := 15}, inner] = false := by decide

-- Crossing the slot boundary changes just one byte of the argument.
-- A complete store after the join can supply a fresh pointer again.
private def saveArg : Store := ⟨8, 8, some ⟨0, -4⟩⟩
-- Even a one-byte scalar overwrite that leaves the word unchanged
-- removes the spill evidence for that slot.
example :
    let ptr : BitVec 64 := 0x1122334455667788
    let save : Write := ⟨saveArg, Bytes.byte ptr⟩
    let same : Write := ⟨⟨15, 1, none⟩, fun _ => 0x11⟩
    let writes := [save, same]
    X86Control.readWord (writes.foldl (Write.apply 0) (fun _ => 0)) 8 = ptr ∧
      recover (Area.record 16 16 (writes.map Write.store)) 8 = none := by decide

private def damaged := Area.record 16 16 [saveArg, ⟨7, 2, none⟩]
private def intact := Area.record 16 16 [saveArg, ⟨0, 8, none⟩]
private def joined := intact.merge damaged

example : checkPath 512 [16] ⟨0, -8⟩ [seventh intact, inner] = true ∧
    checkPath 512 [16] ⟨0, -8⟩ [seventh joined, inner] = false ∧
    checkPath 512 [16] ⟨0, -8⟩ [seventh (joined.write saveArg), inner] = true ∧
    recover (intact.merge (Area.record 16 16 [⟨8, 8, some ⟨1, -4⟩⟩])) 8 = none := by decide

/- A wrapper's local survives the inner return only. A matching offset
in another live frame cannot discharge the outer obligation. -/
private def localResult : Call := ⟨[some ⟨1, -8⟩], 0, 0, 16⟩
example : checkPath 512 [16, 32] ⟨1, -8⟩ [localResult] = true ∧
    checkPath 512 [16] ⟨1, -8⟩ [outer, localResult] = false ∧
    checkPath 512 [16, 32] ⟨1, -8⟩ [outer] = false := by decide

/- A valid last byte does not suffice for a four-byte read. -/
example : checkPath 512 [16] ⟨0, -1⟩ [{outer with delta := 3}] = true ∧
    (∀ view field : Nat, (-1 : Int) + view ≤ 0 → field + 4 > view) := by
  exact ⟨by decide, by intros; omega⟩

example : checkPath 512 [16] ⟨0, 0⟩ [{outer with delta := 4}] = false ∧
    checkPath 512 [16] ⟨0, -16⟩ [{outer with delta := -12}] = true ∧
    checkPath 512 [16] ⟨0, -17⟩ [{outer with delta := -13}] = false := by decide

end Stack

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
private def record (shape : RecordResult.Shape) (second : List Source) : RecordResult.RecordFacts :=
  ⟨fun id => if id = 0 then .pair else shape,
   fun i => if i = 0 then some ⟨4096, 12, .kernelScalar⟩ else some ⟨8192, 12, array⟩,
   fun id reg => if reg = .r0 then [8] else if id = 0 then [4] else [8],
   fun pc reg => if reg = .r0 then [.root 0 0] else if pc = 1 then [.via 0 4] else second⟩

/- The same valid R0 cannot supply a missing, short or program-backed R3.
The nested provider must return two words to forward the second. -/
example : RecordResult.checkRecord program (record .pair [.root 0 4]) = true ∧
    RecordResult.checkRecord program (record .pair []) = false ∧
    RecordResult.checkRecord program (record .pair [.root 0 5]) = false ∧
    RecordResult.checkRecord program (record .pair [.root 0 4, .root 1 4]) = false ∧
    RecordResult.checkRecord program (record .single [.root 0 4]) = false ∧
    RecordResult.checkRecord program (record .hidden [.root 0 4]) = false := by decide

/- The second word promises four bytes when both registers
refer to one storage region. Only the first can supply eight. -/
example :
    let r := record .pair [.root 0 4]
    let accepts := fun reg count write =>
      let addr := if reg = RecordResult.Register.r0 then (4096 : BitVec 64) else 4104
      (RecordResult.callerSpan r 0 reg addr count count).any fun s =>
        s.accepts { minimum := 0, write := write }
    accepts .r0 8 false = true ∧ accepts .r3 8 false = false ∧
      accepts .r3 4 false = true ∧ accepts .r0 1 true = false := by decide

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

/- A wrapper forwards a choice between zero and a permanent object.
A matching null arm cannot compensate for an invalid second arm. -/
private def typedInputs (other : Nullable.Value) (outer : List Nullable.Claim)
    (shift : Nat := 0) : Nullable.Inputs :=
  ⟨fun slot => [Nullable.Value.scalar 0, other][slot]?,
   fun id => if id = 0 then outer else [.core 7],
   fun pc => if pc = 1 then [.via 0 shift] else [.root 0 0, .root 1 0]⟩

private def symbol : Nullable.Value := .object 7 4096 true

example : Nullable.checkResults program (typedInputs symbol [.core 7]) = true ∧
    Nullable.checkResults program (typedInputs symbol [.core 7] 4) = false ∧
    Nullable.checkResults program (typedInputs symbol [.core 8]) = false ∧
    Nullable.checkResults program (typedInputs symbol [.nullOnly]) = false ∧
    Nullable.checkResults program (typedInputs symbol [.core 7, .nullOnly]) = false ∧
    Nullable.checkResults external (typedInputs symbol [.core 7]) = false := by decide

example : Nullable.checkResults program (typedInputs (.scalar 4096) [.core 7]) = false ∧
    Nullable.checkResults program (typedInputs (.object 7 4096 false) [.core 7]) = false ∧
    Nullable.checkResults program (typedInputs (.object 8 4096 true) [.core 7]) = false ∧
    Nullable.checkResults program (typedInputs (.object 7 0 true) [.core 7]) = false ∧
    Nullable.decode [.core 0] = none := by decide

example : Nullable.checkResults program
    {typedInputs (.scalar 0) [.core 7] with
      claims := fun id => if id = 0 then [.core 7] else [.nullOnly]} = true ∧
    Nullable.checkResults program
    {typedInputs symbol [.core 7] with
      claims := fun id => if id = 0 then [.core 7] else [.nullOnly]} = false := by decide

end

end Replacement.EBPFOS.SafeCalls.ReadOnly
