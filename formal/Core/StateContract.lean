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
  a.fields.map Field.shape = b.fields.map Field.shape ∧
  (∀ f ∈ a.fields, ValidField f) ∧ (∀ f ∈ b.fields, ValidField f)

instance (a b : Contract) : Decidable (Compatible a b) := by unfold Compatible; infer_instance

def check (a b : Contract) : Bool := decide (Compatible a b)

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
  exact (accepted_same pair.2.2.2.1 _).mpr
    (stores_preserve pair.2.2.2.2.2 source ((accepted_same pair.2.2.2.1 _).mp initial))

def envelope (base : Contract) (members : Provider → Prop) : Envelope :=
  ⟨Accepted base, members⟩

/-- Every installed version is checked against the common original envelope;
adjacent-release compatibility is never presumed transitive. -/
theorem checked_family_covers {body : Body} (base : Contract)
    (contracts : Provider → Contract) (members : Provider → Prop)
    (checked : ∀ p, members p → check base (contracts p) = true)
    (source : ∀ p, members p → ∀ e l c r n, body p e l c r n → Describes (contracts p) c) :
    Covered body (envelope base members) := by
  intro p member e l c r n h run initial
  exact checked_peer_preservation (checked p member) (source p member e l c r n run) initial

/-- Guarantee 3: foreign private memory is invisible, and shared writes
preserve the checked envelope. The projection permits only declared shared
writes; the invariant theorem restricts their values. Separation comes from
the verified tier, or is explicitly assumed for Native/trusted tiers. -/
theorem checked_cross_scope_noninterference {body : Body}
    (scope : ScopeCertificate body) (base : Contract)
    (contracts : Provider → Contract) (members : Provider → Prop)
    (checked : ∀ p, members p → check base (contracts p) = true)
    (source : ∀ p, members p → ∀ e l c r n, body p e l c r n → Describes (contracts p) c)
    {s u : State} {trace : List Event} (wf : WellFormed s) (initial : Accepted base s.heap)
    (run : Execution (CertifiedRunningStep scope (envelope base members)) s trace u) :
    Accepted base u.heap ∧
    (∀ sc, Execution (IsolatedStep body scope.regions sc) (scopeView scope.regions sc s)
      (trace.filter (fun e => eventScope e == sc)) (scopeView scope.regions sc u)) := by
  exact ⟨system_invariant (checked_family_covers base contracts members checked source) initial
    (execution_weaken (fun _ _ _ h => h.2) run),
    fun sc => per_scope_refinement scope sc wf (execution_weaken (fun _ _ _ h => h.1) run)⟩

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
    (checked : ∀ p, members p → check base (contracts p) = true)
    (source : ∀ p, members p → ∀ e l c r n, body p e l c r n → Describes (contracts p) c)
    (states : Nat → State) (labels : Nat → Option Event)
    (wf : WellFormed (states 0)) (initial : Accepted base (states 0).heap)
    (run : Run (CertifiedRunningStep scope (envelope base members)) states labels) :
    (∀ n, Accepted base (states n).heap) ∧
    ∀ sc, Run (IsolatedStep body scope.regions sc)
      (fun n => scopeView scope.regions sc (states n)) (fun n => scopeLabel sc (labels n)) := by
  have formed : ∀ n, WellFormed (states n) := by
    intro n
    induction n with
    | zero => exact wf
    | succ n ih => exact preservation ih (run n).1.1
  constructor
  · intro n
    induction n with
    | zero => exact initial
    | succ n ih =>
      exact invariant_step (checked_family_covers base contracts members checked source)
        (run n).2.2.1 ih (run n).2.1
  · intro sc n
    exact scope_step scope sc (formed n) (run n).1.2.1 (run n).1.1

def counter (accepted maximum : Nat) : Contract :=
  ⟨"shared-inode", "native-BTF-layout", "inode_lock; live reference",
    [⟨⟨0, 0, 32, "i_generation", "ext4 inode generation", ⟨0, accepted⟩⟩, some ⟨0, maximum⟩⟩]⟩

example : check (counter 7 7) (counter 7 3) = true := by decide
example : check (counter 15 15) (counter 15 15) = true := by decide
example : check (counter 7 7) (counter 15 15) = false := by decide

end Replacement.StateContract
