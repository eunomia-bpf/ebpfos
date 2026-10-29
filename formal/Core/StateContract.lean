import Core.Composition

namespace Replacement.StateContract

structure Interval where
  lower : Nat
  upper : Nat
  deriving DecidableEq

def Contains (i : Interval) (v : Nat) : Prop := i.lower ≤ v ∧ v ≤ i.upper

def Within (i j : Interval) : Prop := j.lower ≤ i.lower ∧ i.upper ≤ j.upper

structure Shape where
  address : Address
  offset : Nat
  bits : Nat
  name : String
  meaning : String
  accepted : Interval
  deriving DecidableEq

structure Field where
  shape : Shape
  written : Option Interval
  deriving DecidableEq

structure Contract where
  object : String
  layout : String
  protocol : String
  fields : List Field

/-- Pair fields by their canonical storage order, without equating inputs. -/
inductive Aligned (R : Field → Field → Prop) : List Field → List Field → Prop where
  | nil : Aligned R [] []
  | cons {a b xs ys} : R a b → Aligned R xs ys → Aligned R (a :: xs) (b :: ys)

def alignedDecidable (R : Field → Field → Prop) [DecidableRel R] :
    (xs ys : List Field) → Decidable (Aligned R xs ys)
  | [], [] => isTrue .nil
  | [], _ :: _ => isFalse (by intro h; cases h)
  | _ :: _, [] => isFalse (by intro h; cases h)
  | a :: xs, b :: ys =>
    match inferInstanceAs (Decidable (R a b)), alignedDecidable R xs ys with
    | isTrue h, isTrue t => isTrue (.cons h t)
    | isFalse h, _ => isFalse (by intro pair; cases pair with | cons first _ => exact h first)
    | _, isFalse t => isFalse (by intro pair; cases pair with | cons _ rest => exact t rest)

instance (R : Field → Field → Prop) [DecidableRel R] (xs ys : List Field) :
    Decidable (Aligned R xs ys) := alignedDecidable R xs ys

/-- Storage and meaning agree even when the two input invariants differ. -/
def representation (s : Shape) : Address × Nat × Nat × String × String :=
  (s.address, s.offset, s.bits, s.name, s.meaning)

def FieldPair (a b : Field) : Prop :=
  representation a.shape = representation b.shape ∧
  (∀ i ∈ a.written.toList, Within i b.shape.accepted) ∧
  (∀ i ∈ b.written.toList, Within i a.shape.accepted)

instance (a b : Field) : Decidable (FieldPair a b) := by unfold FieldPair Within; infer_instance

/-- Executed at link time. Extraction supplies all stores; meanings and entry
protocols are declarations. No live data is read to admit a new peer. -/
def ValidField (f : Field) : Prop :=
  0 < f.shape.bits ∧ f.shape.bits ≤ 64 ∧
  f.shape.accepted.lower ≤ f.shape.accepted.upper ∧
  f.shape.accepted.upper < 2 ^ f.shape.bits ∧
  ∀ i ∈ f.written.toList, i.lower ≤ i.upper ∧ Within i f.shape.accepted

instance (f : Field) : Decidable (ValidField f) := by unfold ValidField Within; infer_instance

def Compatible (a b : Contract) : Prop :=
  a.object = b.object ∧ a.layout = b.layout ∧ a.protocol = b.protocol ∧
  Aligned FieldPair a.fields b.fields ∧
  (∀ f ∈ a.fields, ValidField f) ∧ (∀ f ∈ b.fields, ValidField f)

instance (a b : Contract) : Decidable (Compatible a b) := by unfold Compatible; infer_instance

theorem field_pairs_symm {xs ys : List Field} (pair : Aligned FieldPair xs ys) :
    Aligned FieldPair ys xs := by
  induction pair with
  | nil => exact .nil
  | cons related rest ih =>
    exact .cons ⟨related.1.symm, related.2.2, related.2.1⟩ ih

theorem compatible_symm {a b : Contract} (pair : Compatible a b) : Compatible b a := by
  rcases pair with ⟨object, layout, protocol, fields, validA, validB⟩
  exact ⟨object.symm, layout.symm, protocol.symm, field_pairs_symm fields, validB, validA⟩

def check (a b : Contract) : Bool := decide (Compatible a b)

/-- Static admission of existing data is separate from future writes. -/
def InitialField (original peer : Field) : Prop :=
  representation original.shape = representation peer.shape ∧
  Within original.shape.accepted peer.shape.accepted

instance (a b : Field) : Decidable (InitialField a b) := by unfold InitialField Within; infer_instance

def Initial (original peer : Contract) : Prop :=
  Aligned InitialField original.fields peer.fields

instance (a b : Contract) : Decidable (Initial a b) := by unfold Initial; infer_instance

def checkAdmission (original peer : Contract) : Bool :=
  decide (Compatible original peer ∧ Initial original peer)

def Accepted (c : Contract) (h : Heap) : Prop :=
  ∀ f ∈ c.fields, Contains f.shape.accepted (h f.shape.address)

/-- Obligation on real code, never a run-time test. The source reader covers
every memory effect of its scalar class. Its connection to instructions is
an explicit compiler assumption, including for Native/trusted code. -/
def Describes (c : Contract) : Command → Prop
  | .write a v => ∀ f ∈ c.fields, a = f.shape.address →
      ∃ i, f.written = some i ∧ Contains i v
  | _ => True

theorem accepted_same {a b : Contract}
    (same : a.fields.map Field.shape = b.fields.map Field.shape) (h : Heap) :
    Accepted a h ↔ Accepted b h := by
  have characterize (c : Contract) : Accepted c h ↔
      ∀ s ∈ c.fields.map Field.shape, Contains s.accepted (h s.address) := by
    simp only [Accepted, List.mem_map, forall_exists_index, and_imp]
    constructor
    · intro accepted s f member equal
      subst s
      exact accepted f member
    · intro accepted f member
      exact accepted f.shape f member rfl
  rw [characterize a, characterize b, same]

theorem paired_left {R : Field → Field → Prop} {xs ys : List Field}
    (pair : Aligned R xs ys) {x : Field} (member : x ∈ xs) :
    ∃ y ∈ ys, R x y := by
  induction pair with
  | nil => simp at member
  | @cons a b xs ys related rest ih =>
    rcases List.mem_cons.mp member with rfl | tail
    · exact ⟨b, by simp, related⟩
    · obtain ⟨y, hy, hr⟩ := ih tail
      exact ⟨y, List.mem_cons_of_mem b hy, hr⟩

theorem paired_right {R : Field → Field → Prop} {xs ys : List Field}
    (pair : Aligned R xs ys) {y : Field} (member : y ∈ ys) :
    ∃ x ∈ xs, R x y := by
  induction pair with
  | nil => simp at member
  | @cons a b xs ys related rest ih =>
    rcases List.mem_cons.mp member with rfl | tail
    · exact ⟨a, by simp, related⟩
    · obtain ⟨x, hx, hr⟩ := ih tail
      exact ⟨x, List.mem_cons_of_mem a hx, hr⟩

theorem checked_initial_acceptance {a b : Contract} (checked : checkAdmission a b = true)
    {h : Heap} (initial : Accepted a h) : Accepted b h := by
  have pair : Compatible a b ∧ Initial a b := of_decide_eq_true checked
  intro g member
  obtain ⟨f, hf, sameRepresentation, lower, upper⟩ := paired_right pair.2 member
  have address : f.shape.address = g.shape.address := congrArg Prod.fst sameRepresentation
  obtain ⟨lo, hi⟩ := initial f hf
  exact ⟨Nat.le_trans lower (address ▸ lo), Nat.le_trans (address ▸ hi) upper⟩

theorem stores_preserve {c : Contract} (valid : ∀ f ∈ c.fields, ValidField f)
    {command : Command} (source : Describes c command) {h : Heap}
    (initial : Accepted c h) : Accepted c (execute command h).1 := by
  cases command with
  | read => exact initial
  | emit => exact initial
  | pure => exact initial
  | write a v =>
    intro f member
    by_cases same : f.shape.address = a
    · obtain ⟨i, written, lo, hi⟩ := source f member same.symm
      have bounds := (valid f member).2.2.2.2 i (by simp [written])
      change Contains f.shape.accepted (put h a v f.shape.address)
      rw [same]
      simp only [put, ite_true]
      exact ⟨Nat.le_trans bounds.2.1 lo, Nat.le_trans hi bounds.2.2⟩
    · simpa [execute, put, same] using initial f member

/-- Both peers accept every state either leaves, including after rollback.
This ranges over arbitrary commands and unbounded values, not test traces. -/
theorem checked_peer_preservation {a b : Contract} (checked : check a b = true)
    {command : Command} (source : Describes b command) {h : Heap}
    (initial : Accepted a h) : Accepted a (execute command h).1 := by
  have pair : Compatible a b := of_decide_eq_true checked
  cases command with
  | read => exact initial
  | emit => exact initial
  | pure => exact initial
  | write address value =>
    intro f member
    by_cases same : f.shape.address = address
    · obtain ⟨g, hg, sameRepresentation, _, cross⟩ := paired_left pair.2.2.2.1 member
      have addresses : f.shape.address = g.shape.address := congrArg Prod.fst sameRepresentation
      obtain ⟨i, written, lo, hi⟩ := source g hg (same.symm.trans addresses)
      obtain ⟨lower, upper⟩ := cross i (by simp [written])
      change Contains f.shape.accepted (put h address value f.shape.address)
      rw [same]
      simp only [put, ite_true]
      exact ⟨Nat.le_trans lower lo, Nat.le_trans hi upper⟩
    · simpa [execute, put, same] using initial f member

theorem checked_mutual_preservation {a b : Contract} (checked : check a b = true)
    {ca cb : Command} (sourceA : Describes a ca) (sourceB : Describes b cb)
    {h : Heap} (initialA : Accepted a h) (initialB : Accepted b h) :
    Accepted a (execute cb h).1 ∧ Accepted b (execute ca h).1 := by
  have pair : Compatible a b := of_decide_eq_true checked
  exact ⟨checked_peer_preservation checked sourceB initialA,
    checked_peer_preservation (decide_eq_true (compatible_symm pair)) sourceA initialB⟩

def envelope (base : Contract) (members : Provider → Prop) : Envelope :=
  ⟨Accepted base, members⟩

/-- Every installed version is checked against the common original envelope;
adjacent-release compatibility is never presumed transitive. -/
theorem checked_family_covers {body : Body} (base : Contract)
    (contracts : Provider → Contract) (members : Provider → Prop)
    (checked : ∀ p, members p → checkAdmission base (contracts p) = true)
    (source : ∀ p, members p → ∀ e l c r n, body p e l c r n → Describes (contracts p) c) :
    Covered body (envelope base members) := by
  intro p member e l c r n h run initial
  have pair : Compatible base (contracts p) ∧ Initial base (contracts p) :=
    of_decide_eq_true (checked p member)
  exact checked_peer_preservation (by exact decide_eq_true pair.1)
    (source p member e l c r n run) initial

/-- Components can provide separate fragments for one live object domain.
The first original for the domain is supplied as base. Check every member
across the fragments, rather than checking each fragment in isolation. -/
def checkDomain (base : Contract) (groups : List (List Contract)) : Bool :=
  groups.all fun group => group.all fun peer =>
    if peer.object == base.object then checkAdmission base peer else true

theorem checked_domain_member {base peer : Contract} {groups : List (List Contract)}
    (checked : checkDomain base groups = true) {group : List Contract}
    (fragment : group ∈ groups) (member : peer ∈ group)
    (domain : peer.object = base.object) : checkAdmission base peer = true := by
  have fragmentChecked := List.all_eq_true.mp checked group fragment
  have peerChecked := List.all_eq_true.mp fragmentChecked peer member
  simpa [domain] using peerChecked

/-- The source-user set may span components. Every member of every fragment
in the same object domain contributes to the common invariant certificate. -/
theorem checked_grouped_family_covers {body : Body} (base : Contract)
    (groups : List (List Contract)) (contracts : Provider → Contract) (members : Provider → Prop)
    (checked : checkDomain base groups = true)
    (coverage : ∀ p, members p → ∃ group ∈ groups,
      contracts p ∈ group ∧ (contracts p).object = base.object)
    (source : ∀ p, members p → ∀ e l c r n, body p e l c r n → Describes (contracts p) c) :
    Covered body (envelope base members) := by
  apply checked_family_covers base contracts members _ source
  intro p hp
  obtain ⟨group, fragment, member, domain⟩ := coverage p hp
  exact checked_domain_member checked fragment member domain

/-- Guarantee 3: foreign private memory is invisible, and shared writes
preserve the checked envelope. The projection permits only declared shared
writes; the invariant theorem restricts their values. Separation comes from
the verified tier, or is explicitly assumed for Native/trusted tiers. -/
theorem checked_cross_scope_noninterference {body : Body}
    (scope : ScopeCertificate body) (base : Contract)
    (contracts : Provider → Contract) (members : Provider → Prop)
    (checked : ∀ p, members p → checkAdmission base (contracts p) = true)
    (source : ∀ p, members p → ∀ e l c r n, body p e l c r n → Describes (contracts p) c)
    {s u : State} {trace : List Event} (wf : WellFormed s) (initial : Accepted base s.heap)
    (run : Execution (CertifiedRunningStep scope (envelope base members)) s trace u) :
    Accepted base u.heap ∧ (∀ p, members p → Accepted (contracts p) u.heap) ∧
    (∀ sc, Execution (IsolatedStep body scope.regions sc) (scopeView scope.regions sc s)
      (trace.filter (fun e => eventScope e == sc)) (scopeView scope.regions sc u)) := by
  have accepted := system_invariant (checked_family_covers base contracts members checked source) initial
    (execution_weaken (fun _ _ _ h => h.2) run)
  exact ⟨accepted, (fun p hp => checked_initial_acceptance (checked p hp) accepted),
    fun sc => per_scope_refinement scope sc wf (execution_weaken (fun _ _ _ h => h.1) run)⟩

/-- A finite domain check over separately supplied component fragments gives
guarantee 3 for their combined source-user set, without a run-time check. -/
theorem checked_grouped_cross_scope_noninterference {body : Body}
    (scope : ScopeCertificate body) (base : Contract)
    (groups : List (List Contract)) (contracts : Provider → Contract) (members : Provider → Prop)
    (checked : checkDomain base groups = true)
    (coverage : ∀ p, members p → ∃ group ∈ groups,
      contracts p ∈ group ∧ (contracts p).object = base.object)
    (source : ∀ p, members p → ∀ e l c r n, body p e l c r n → Describes (contracts p) c)
    {s u : State} {trace : List Event} (wf : WellFormed s) (initial : Accepted base s.heap)
    (run : Execution (CertifiedRunningStep scope (envelope base members)) s trace u) :
    Accepted base u.heap ∧ (∀ p, members p → Accepted (contracts p) u.heap) ∧
    (∀ sc, Execution (IsolatedStep body scope.regions sc) (scopeView scope.regions sc s)
      (trace.filter (fun e => eventScope e == sc)) (scopeView scope.regions sc u)) := by
  apply checked_cross_scope_noninterference scope base contracts members _ source wf initial run
  intro p hp
  obtain ⟨group, fragment, member, domain⟩ := coverage p hp
  exact checked_domain_member checked fragment member domain

/-- Relational form: arbitrary foreign private changes cannot affect an own
step's observation or its resulting visible memory. -/
theorem private_memory_unobservable (regions : Regions) (sc : Scope) (h k : Heap)
    (c : Command) (access : Access regions sc c)
    (same : heapView regions sc h = heapView regions sc k) :
    (execute c h).2 = (execute c k).2 ∧
    heapView regions sc (execute c h).1 = heapView regions sc (execute c k).1 :=
  local_noninterference regions sc h k c access same

/-- The same contract holds at every point of an infinite interleaving. -/
theorem checked_infinite_noninterference {body : Body}
    (scope : ScopeCertificate body) (base : Contract)
    (contracts : Provider → Contract) (members : Provider → Prop)
    (checked : ∀ p, members p → checkAdmission base (contracts p) = true)
    (source : ∀ p, members p → ∀ e l c r n, body p e l c r n → Describes (contracts p) c)
    (states : Nat → State) (labels : Nat → Option Event)
    (wf : WellFormed (states 0)) (initial : Accepted base (states 0).heap)
    (run : Run (CertifiedRunningStep scope (envelope base members)) states labels) :
    (∀ n, Accepted base (states n).heap) ∧
    (∀ n p, members p → Accepted (contracts p) (states n).heap) ∧
    ∀ sc, Run (IsolatedStep body scope.regions sc)
      (fun n => scopeView scope.regions sc (states n)) (fun n => scopeLabel sc (labels n)) := by
  have formed : ∀ n, WellFormed (states n) := by
    intro n
    induction n with
    | zero => exact wf
    | succ n ih => exact preservation ih (run n).1.1
  have accepted : ∀ n, Accepted base (states n).heap := by
    intro n
    induction n with
    | zero => exact initial
    | succ n ih =>
      exact invariant_step (checked_family_covers base contracts members checked source)
        (run n).2.2.1 ih (run n).2.1
  refine ⟨accepted, (fun n p hp => checked_initial_acceptance (checked p hp) (accepted n)), ?_⟩
  · intro sc n
    exact scope_step scope sc (formed n) (run n).1.2.1 (run n).1.1

def counter (accepted maximum : Nat) : Contract :=
  ⟨"shared-inode", "native-BTF-layout", "inode_lock; live reference",
    [⟨⟨0, 0, 32, "i_generation", "ext4 inode generation", ⟨0, accepted⟩⟩, some ⟨0, maximum⟩⟩]⟩

example : check (counter 7 7) (counter 7 3) = true := by decide
example : check (counter 15 15) (counter 15 15) = true := by decide
example : check (counter 7 7) (counter 15 15) = false := by decide
example : checkAdmission (counter 7 7) (counter 15 3) = true := by decide
example : check (counter 15 3) (counter 7 7) = true := by decide
example : checkAdmission (counter 15 3) (counter 7 7) = false := by decide
-- Each singleton is safe alone, but their union over the same object is not.
example : checkAdmission (counter 7 7) (counter 7 7) = true := by decide
example : checkAdmission (counter 15 15) (counter 15 15) = true := by decide
example : checkDomain (counter 7 7) [[counter 7 7], [counter 15 15]] = false := by decide
example : checkDomain (counter 7 7) [[counter 7 7], [counter 15 3]] = true := by decide

end Replacement.StateContract
