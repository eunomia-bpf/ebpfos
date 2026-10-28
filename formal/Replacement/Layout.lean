import Replacement.Soundness

namespace Replacement

/-- A representation change that can move fields, including within individual
objects. Bijection excludes dropping information; general schema migrations
need separate abstraction/inverse certificates. -/
structure Layout where
  address : Address → Address
  logical : Address → Address
  leftInverse : ∀ a, logical (address a) = a
  rightInverse : ∀ a, address (logical a) = a

def Layout.decode (l : Layout) (h : Heap) : Heap := fun a => h (l.address a)
def Layout.encode (l : Layout) (h : Heap) : Heap := fun a => h (l.logical a)

@[simp] theorem decode_encode (l : Layout) (h : Heap) : l.decode (l.encode h) = h := by
  funext a
  simp [Layout.decode, Layout.encode, l.leftInverse]

@[simp] theorem encode_decode (l : Layout) (h : Heap) : l.encode (l.decode h) = h := by
  funext a
  simp [Layout.decode, Layout.encode, l.rightInverse]

def relocate (l : Layout) : Command → Command
  | .read a => .read (l.address a)
  | .write a v => .write (l.address a) v
  | .emit v => .emit v
  | .pure => .pure

/-- Relocation is a direct physical load/store. The semantic heap transport
used below inserts no accessor and copies no memory on ordinary calls. -/
theorem direct_memory (l : Layout) (c : Command) (h : Heap) :
    l.decode (execute (relocate l c) h).1 = (execute c (l.decode h)).1 ∧
    (execute (relocate l c) h).2 = (execute c (l.decode h)).2 := by
  cases c with
  | read a => exact ⟨rfl, rfl⟩
  | emit v => exact ⟨rfl, rfl⟩
  | pure => exact ⟨rfl, rfl⟩
  | write a v =>
    refine ⟨?_, rfl⟩
    funext b
    have injective : l.address b = l.address a ↔ b = a := by
      constructor
      · intro eq
        have := congrArg l.logical eq
        simpa [l.leftInverse] using this
      · exact congrArg l.address
    simp [relocate, execute, Layout.decode, put, injective]

structure PhysicalState where
  layout : Layout
  machine : State

def project (s : PhysicalState) : State :=
  { s.machine with heap := s.layout.decode s.machine.heap }

/-- Re-encode a semantic state in the currently installed field layout. This
is an extensional description: direct_memory proves each ordinary memory
update is exactly the corresponding physical instruction. -/
def represented (l : Layout) (s : State) : PhysicalState :=
  ⟨l, { s with heap := l.encode s.heap }⟩

@[simp] theorem project_represented (l : Layout) (s : State) :
    project (represented l s) = s := by
  simp [project, represented]

def migrate (s : PhysicalState) (next : Layout) : PhysicalState :=
  represented next (project s)

@[simp] theorem migration_preserves_state (s : PhysicalState) (next : Layout) :
    project (migrate s next) = project s := project_represented _ _

theorem migration_exact_inverse (s : PhysicalState) (next : Layout) :
    migrate (migrate s next) s.layout = s := by
  simp only [migrate, project_represented]
  cases s with
  | mk l machine => simp [represented, project]

/-- A layout epoch quiesces all users, migrates, and installs the newly
relocated bodies at once. More selective per-type quiescence is not modeled. -/
inductive PhysicalStep (body : Body) :
    PhysicalState → Option Event → PhysicalState → Prop where
  | ordinary (s : PhysicalState) (a : Option Event) (u : State)
      (step : AdmissibleStep body (project s) a u) :
      PhysicalStep body s a (represented s.layout u)
  | epoch (s : PhysicalState) (next : Layout)
      (quiet : ∀ t, s.machine.threads t = none) :
      PhysicalStep body s none (migrate s next)

/-- Layout epochs are silent stutters at the abstract memory. No migration
correctness theorem is assumed: the address-bijection result is proved above. -/
theorem layout_simulation {body : Body} {s u : PhysicalState} {tr : List Event}
    (wf : WellFormed (project s)) (run : Execution (PhysicalStep body) s tr u) :
    Execution (Step body .fixed) (project s) tr (project u) ∧
      WellFormed (project u) := by
  induction run with
  | nil s => exact ⟨.nil _, wf⟩
  | @cons s u v a tr step rest ih =>
    cases step with
    | ordinary a u h =>
      have hu : WellFormed (project (represented s.layout u)) := by
        simpa using preservation wf h
      have tail := ih hu
      exact ⟨.cons (fixed_step wf h) (by simpa using tail.1), tail.2⟩
    | epoch next quiet =>
      have tail := ih (by simpa using wf)
      simpa using tail

theorem layout_soundness {body : Body} {s u : PhysicalState} {tr : List Event}
    (wf : WellFormed (project s)) (run : Execution (PhysicalStep body) s tr u) :
    VersionConsistent body (project s) tr :=
  ⟨tr, ⟨project u, (layout_simulation wf run).1⟩, rfl⟩

end Replacement
