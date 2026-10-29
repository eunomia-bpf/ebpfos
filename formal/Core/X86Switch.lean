import Core.TSOPublication
import Core.X86Stop

namespace Replacement.X86Switch
open X86TSO

abbrev Location := Option Key
abbrev Value := Option Provider

def done : Value := some ⟨0, 1⟩
def image (memory : Location → Value) : Bindings := fun key => memory (some key)
def writes (patch : Patch) : List (Write Location Value) := patch.map (fun edit => (some edit.key, edit.value))

theorem apply_code (patch : Patch) (memory : Location → Value) :
    image (applyWrites (writes patch) memory) = applyPatch patch (image memory) := by
  induction patch generalizing memory with
  | nil => rfl
  | cons edit rest ih =>
    have code : image (put memory (some edit.key) edit.value) = put (image memory) edit.key edit.value := by
      funext key
      simp [image, put]
    change image (applyWrites (writes rest) (put memory (some edit.key) edit.value)) =
      applyPatch rest (put (image memory) edit.key edit.value)
    rw [ih, code]

/-- The witness records real stores, flushes and completion observation.
It does not assume the final bindings equal the requested patch. -/
structure Publication (before : Bindings) (patch : Patch) where
  initial : Location → Value
  code : image initial = before
  flag : initial none = none
  leader : Nat
  reader : Nat
  final : TSOPublication.State Location Value
  drained : final.machine.buffers reader = []
  trace : List (X86TSO.Event Location Value)
  run : Execution (TSOPublication.Step leader)
    ⟨⟨initial, fun _ => []⟩, writes patch ++ [(none, done)]⟩ trace final
  observed : read final.machine reader none = done

def published {before patch} (publication : Publication before patch) : Bindings := image publication.final.machine.memory

theorem publication_exact {before patch} (publication : Publication before patch) :
    published publication = applyPatch patch before := by
  have inv := TSOPublication.history (TSOPublication.initial publication.leader publication.initial _) publication.run
  obtain ⟨finished, empty, memory⟩ := TSOPublication.completion inv
    (by rw [publication.flag]; decide) (by intro write included; obtain ⟨edit, member, rfl⟩ := List.mem_map.mp included; simp)
    publication.drained publication.observed
  unfold published
  rw [memory, apply_append]
  have marker : image (applyWrites [(none, done)] (applyWrites (writes patch) publication.initial)) =
      image (applyWrites (writes patch) publication.initial) := by funext key; simp [image, applyWrites, put]
  rw [marker, apply_code, publication.code]

/-- A core-serializing instruction refreshes its instruction view only after
completion is globally observed. This is the architectural sync_core action,
not a compiler/JIT or instruction-encoding theorem. -/
def synchronize (cpus : List Nat) (code : Bindings) (views : Nat → Bindings) : Nat → Bindings :=
  match cpus with
  | [] => views
  | cpu :: rest => synchronize rest code (put views cpu code)

theorem synchronize_frame (cpus : List Nat) (code : Bindings) (views : Nat → Bindings) (cpu : Nat) (absent : cpu ∉ cpus) :
    synchronize cpus code views cpu = views cpu := by
  induction cpus generalizing views with
  | nil => rfl
  | cons head tail ih =>
    rw [synchronize, ih _ (by intro included; exact absent (List.mem_cons_of_mem head included))]
    have different : cpu ≠ head := by intro same; exact absent (by simp [same])
    simp [put, different]

theorem synchronized (cpus : List Nat) (code : Bindings) (views : Nat → Bindings) (cpu : Nat) (included : cpu ∈ cpus) :
    synchronize cpus code views cpu = code := by
  induction cpus generalizing views with
  | nil => cases included
  | cons first rest ih =>
    by_cases later : cpu ∈ rest
    · exact ih _ later
    · have same : cpu = first := (List.mem_cons.mp included).resolve_right later
      subst first
      rw [synchronize, synchronize_frame _ _ _ _ later]
      simp [put]

structure Machine where
  control : SwitchMachine
  views : Nat → Bindings
  operations : Nat → Option Bindings
  cpus : List Nat

def WellFormed (s : Machine) : Prop :=
  (∀ cpu ∈ s.cpus, s.views cpu = s.control.bindings) ∧
  (∀ cpu snapshot, s.operations cpu = some snapshot → snapshot = s.control.bindings)

inductive Observation where
  | switching (event : SwitchObservation)
  | enter (cpu : Nat)
  | call (cpu : Nat) (key : Key) (provider : Provider)
  | exit (cpu : Nat)

inductive Step : Machine → Option Observation → Machine → Prop where
  | metadata (s : Machine) (next : SwitchMachine) (event : Option SwitchObservation)
      (actual : SwitchStep s.control event next) (same : next.bindings = s.control.bindings) :
      Step s (event.map Observation.switching) {s with control := next}
  | commit (s : Machine) (id : Nat) (request : SwitchRequest)
      (found : s.control.requests id = some request) (pending : request.outcome = none) (ready : request.remaining = [])
      (quiet : ∀ cpu, s.operations cpu = none) (publication : Publication s.control.bindings request.patch) :
      Step s none
        {control := ⟨published publication, put s.control.requests id (some {request with outcome := some true})⟩
         views := synchronize s.cpus (published publication) s.views
         operations := s.operations
         cpus := s.cpus}
  | enter (s : Machine) (cpu : Nat) (member : cpu ∈ s.cpus) (boundary : s.operations cpu = none) :
      Step s (some (.enter cpu)) {s with operations := put s.operations cpu (some (s.views cpu))}
  | call (s : Machine) (cpu : Nat) (snapshot : Bindings) (key : Key) (provider : Provider)
      (active : s.operations cpu = some snapshot) (member : cpu ∈ s.cpus) (actual : s.views cpu key = some provider) :
      Step s (some (.call cpu key provider)) s
  | exit (s : Machine) (cpu : Nat) : Step s (some (.exit cpu)) {s with operations := put s.operations cpu none}

theorem preservation {s u event} (wf : WellFormed s) (step : Step s event u) : WellFormed u := by
  cases step with
  | metadata next event actual same => simpa only [WellFormed, same] using wf
  | commit id request found pending ready quiet publication =>
    refine ⟨fun cpu included => synchronized _ _ _ cpu included, ?_⟩
    intro cpu snapshot active
    rw [quiet cpu] at active
    cases active
  | enter cpu member boundary =>
    refine ⟨wf.1, ?_⟩
    intro other snapshot active
    by_cases same : other = cpu
    · subst other
      have eq := Option.some.inj (by simpa [put] using active : some (s.views cpu) = some snapshot)
      exact eq.symm.trans (wf.1 cpu member)
    · exact wf.2 other snapshot (by simpa [put, same] using active)
  | call => exact wf
  | exit cpu =>
    refine ⟨wf.1, ?_⟩
    intro other snapshot active
    by_cases same : other = cpu
    · subst other; simp [put] at active
    · exact wf.2 other snapshot (by simpa [put, same] using active)

structure Specification where
  control : AtomicMachine
  operations : Nat → Option Bindings

def project (s : Machine) : Specification := ⟨atomicView s.control, s.operations⟩

inductive SpecStep : Specification → Option Observation → Specification → Prop where
  | control (s : Specification) (next : AtomicMachine) (event : Option SwitchObservation)
      (actual : AtomicStep s.control event next)
      (boundary : next.bindings ≠ s.control.bindings → ∀ cpu, s.operations cpu = none) :
      SpecStep s (event.map Observation.switching) {s with control := next}
  | enter (s : Specification) (cpu : Nat) (boundary : s.operations cpu = none) :
      SpecStep s (some (.enter cpu)) {s with operations := put s.operations cpu (some s.control.bindings)}
  | call (s : Specification) (cpu : Nat) (snapshot : Bindings) (key : Key) (provider : Provider)
      (active : s.operations cpu = some snapshot) (chosen : snapshot key = some provider) :
      SpecStep s (some (.call cpu key provider)) s
  | exit (s : Specification) (cpu : Nat) : SpecStep s (some (.exit cpu)) {s with operations := put s.operations cpu none}

theorem simulation {s u event} (wf : WellFormed s) (step : Step s event u) : SpecStep (project s) event (project u) := by
  cases step with
  | metadata next event actual same =>
    exact .control (project s) (atomicView next) event (switch_simulation actual) (fun different => False.elim (different same))
  | commit id request found pending ready quiet publication =>
    have actual := SwitchStep.commit s.control id request found pending ready
    have equal := publication_exact publication
    have logical : SwitchStep s.control none
        ⟨published publication, put s.control.requests id (some {request with outcome := some true})⟩ := by rw [equal]; exact actual
    exact .control (project s) _ none (switch_simulation logical) (fun _ => quiet)
  | enter cpu member boundary =>
    have equal := wf.1 cpu member
    simpa only [project, atomicView, equal] using SpecStep.enter (project s) cpu boundary
  | call cpu snapshot key provider active member actual =>
    exact .call (project s) cpu snapshot key provider active (by rw [wf.2 cpu snapshot active, ← wf.1 cpu member]; exact actual)
  | exit cpu => exact .exit (project s) cpu

/-- Preserves switch invocation/response order and every ordinary call. The
only version change is the stopped publication between its invocation and
response, after FIFO completion and instruction-view synchronization. -/
theorem switch_linearizability {s u trace} (wf : WellFormed s) (run : Execution Step s trace u) :
    WellFormed u ∧ Execution SpecStep (project s) trace (project u) := by
  induction run with
  | nil => exact ⟨wf, .nil _⟩
  | cons first rest ih =>
    obtain ⟨final, tail⟩ := ih (preservation wf first)
    exact ⟨final, .cons (simulation wf first) tail⟩

/-- Join the existing locked stop acknowledgments to publication: initially
pending native stores are not silently discarded. A distinct observer stays
parked; the leader must drain its own queue before observing its marker. -/
theorem stopped_publication (start parked : X86Stop.State Location Value)
    (participants : List Nat) (stopTrace : List Unit)
    (initialInvariant : X86Stop.Invariant start)
    (stopped : Execution X86Stop.Step start stopTrace parked)
    (acknowledged : ∀ cpu ∈ participants, parked.acknowledged cpu = true)
    (outside : ∀ cpu, cpu ∉ participants → parked.machine.buffers cpu = [])
    (leader reader : Nat) (patch : Patch) (final : TSOPublication.State Location Value)
    (publicationTrace : List (X86TSO.Event Location Value))
    (run : Execution (TSOPublication.Step leader)
      ⟨parked.machine, writes patch ++ [(none, done)]⟩ publicationTrace final)
    (fresh : parked.machine.memory none = none)
    (leaderDrain : reader = leader → final.machine.buffers reader = [])
    (observed : read final.machine reader none = done) :
    image final.machine.memory = applyPatch patch (image parked.machine.memory) := by
  have drained := X86Stop.all_drained parked participants
    (X86Stop.history initialInvariant stopped) acknowledged outside
  have inv := TSOPublication.history
    (TSOPublication.initial_drained leader parked.machine _ drained) run
  have readerDrain : final.machine.buffers reader = [] := by
    by_cases same : reader = leader
    · exact leaderDrain same
    · exact inv.2 reader same
  obtain ⟨_, _, memory⟩ := TSOPublication.completion inv
    (by rw [fresh]; decide)
    (by intro write included; obtain ⟨edit, _, rfl⟩ := List.mem_map.mp included; simp)
    readerDrain observed
  rw [memory, apply_append]
  have marker : image (applyWrites [(none, done)] (applyWrites (writes patch) parked.machine.memory)) =
      image (applyWrites (writes patch) parked.machine.memory) := by
    funext key; simp [image, applyWrites, put]
  rw [marker, apply_code]

end Replacement.X86Switch
