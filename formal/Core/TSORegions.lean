import Core.RuleTSO

namespace Replacement.TSORegions
open X86TSO

/-- A mathematical address-region lens, not a native lookup or permission
check. Its exact selector excludes cross-region aliases. -/
structure Region (Global Local : Type) where
  embed : Local → Global
  select : Global → Option Local
  selected : ∀ global localAddress, select global = some localAddress ↔ global = embed localAddress

variable {G L V W : Type}

theorem select_embed (region : Region G L) (address : L) :
    region.select (region.embed address) = some address := (region.selected _ _).mpr rfl

theorem embed_injective (region : Region G L) {one two : L}
    (same : region.embed one = region.embed two) : one = two := by
  have equal := congrArg region.select same
  exact Option.some.inj (by simpa only [select_embed] using equal)

theorem embed_eq (region : Region G L) (one two : L) :
    region.embed one = region.embed two ↔ one = two :=
  ⟨embed_injective region, congrArg region.embed⟩

theorem outside_address (region : Region G L) {global : G}
    (outside : region.select global = none) (address : L) : region.embed address ≠ global := by
  intro same
  have inside := select_embed region address
  rw [same, outside] at inside
  cases inside

def projectMemory (region : Region G L) (decode : V → W) (memory : G → V) : L → W :=
  fun address => decode (memory (region.embed address))

def projectWrite (region : Region G L) (decode : V → W) (write : Write G V) : Option (Write L W) :=
  (region.select write.1).map (fun address => (address, decode write.2))

def projectWrites (region : Region G L) (decode : V → W) (writes : List (Write G V)) : List (Write L W) :=
  writes.filterMap (projectWrite region decode)

def project (region : Region G L) (decode : V → W) (s : Machine G V) : Machine L W :=
  ⟨projectMemory region decode s.memory, fun cpu => projectWrites region decode (s.buffers cpu)⟩

theorem writes_append (region : Region G L) (decode : V → W) (first second : List (Write G V)) :
    projectWrites region decode (first ++ second) =
      projectWrites region decode first ++ projectWrites region decode second := by
  simp [projectWrites]

theorem memory_inside [DecidableEq G] [DecidableEq L] (region : Region G L) (decode : V → W) (memory : G → V)
    {global : G} {address : L} (value : V) (selected : region.select global = some address) :
    projectMemory region decode (put memory global value) =
      put (projectMemory region decode memory) address (decode value) := by
  have equal := (region.selected _ _).mp selected
  subst global
  funext target
  by_cases same : target = address <;> simp [projectMemory, put, embed_eq, same]

theorem memory_outside [DecidableEq G] (region : Region G L) (decode : V → W) (memory : G → V)
    {global : G} (value : V) (outside : region.select global = none) :
    projectMemory region decode (put memory global value) = projectMemory region decode memory := by
  funext target
  simp [projectMemory, put, outside_address region outside target]

/-- Filtering unrelated writes preserves the newest matching buffered value,
not just membership of a matching write somewhere in the queue. -/
theorem pending_project [DecidableEq G] [DecidableEq L] (region : Region G L) (decode : V → W)
    (writes : List (Write G V)) (address : L) :
    pending (projectWrites region decode writes) address =
      (pending writes (region.embed address)).map decode := by
  induction writes with
  | nil => rfl
  | cons write rest ih =>
    cases selected : region.select write.1 with
    | none =>
      have different := Ne.symm (outside_address region selected address)
      have projected : projectWrites region decode (write :: rest) = projectWrites region decode rest := by
        simp [projectWrites, projectWrite, selected]
      rw [projected, ih]
      cases previous : pending rest (region.embed address) <;>
        simp [pending, previous, different]
    | some target =>
      have equal := (region.selected _ _).mp selected
      have projected : projectWrites region decode (write :: rest) =
          (target, decode write.2) :: projectWrites region decode rest := by
        simp [projectWrites, projectWrite, selected]
      rw [projected]
      simp only [pending]
      rw [ih]
      cases previous : pending rest (region.embed address) <;>
        simp [previous, equal, embed_eq]

theorem read_project [DecidableEq G] [DecidableEq L] (region : Region G L) (decode : V → W) (s : Machine G V)
    (cpu : Nat) (address : L) :
    X86TSO.read (project region decode s) cpu address = decode (X86TSO.read s cpu (region.embed address)) := by
  simp only [X86TSO.read, project]
  rw [pending_project]
  cases pending (s.buffers cpu) (region.embed address) <;> rfl

theorem buffers_put (region : Region G L) (decode : V → W)
    (buffers : Nat → List (Write G V)) (cpu : Nat) (rest : List (Write G V)) :
    (fun other => projectWrites region decode (put buffers cpu rest other)) =
      put (fun other => projectWrites region decode (buffers other)) cpu (projectWrites region decode rest) := by
  funext other
  by_cases same : other = cpu <;> simp [put, same]

theorem enqueue_inside (region : Region G L) (decode : V → W) (s : Machine G V) (cpu : Nat)
    {global : G} {address : L} (value : V) (selected : region.select global = some address) :
    project region decode (enqueue s cpu (global, value)) =
      enqueue (project region decode s) cpu (address, decode value) := by
  apply congrArg (Machine.mk (projectMemory region decode s.memory))
  funext other
  by_cases same : other = cpu <;>
    simp [enqueue, project, put, same, writes_append, projectWrites, projectWrite, selected]

theorem enqueue_outside (region : Region G L) (decode : V → W) (s : Machine G V) (cpu : Nat)
    {global : G} (value : V) (outside : region.select global = none) :
    project region decode (enqueue s cpu (global, value)) = project region decode s := by
  apply congrArg (Machine.mk (projectMemory region decode s.memory))
  funext other
  by_cases same : other = cpu <;>
    simp [enqueue, project, put, same, writes_append, projectWrites, projectWrite, outside]

def projectEvent (region : Region G L) (decode : V → W) : X86TSO.Event G V → Option (X86TSO.Event L W)
  | .load cpu address value => (region.select address).map (fun target => .load cpu target (decode value))
  | .store cpu address value => (region.select address).map (fun target => .store cpu target (decode value))
  | .exchange cpu address before after =>
      (region.select address).map (fun target => .exchange cpu target (decode before) (decode after))
  | .fence cpu => some (.fence cpu)

def projectLabel (region : Region G L) (decode : V → W) (event : Option (X86TSO.Event G V)) : Option (X86TSO.Event L W) :=
  event.bind (projectEvent region decode)

/-- Every projected transition is an actual original TSO transition, or a
silent unchanged state caused by an unrelated-region access/flush. -/
theorem project_step [DecidableEq G] [DecidableEq L] (region : Region G L) (decode : V → W) {s u : Machine G V} {event}
    (actual : X86TSO.Step s event u) :
    RuleTSO.WithIdle X86TSO.Step (project region decode s) (projectLabel region decode event) (project region decode u) := by
  cases actual with
  | load cpu global =>
    cases selected : region.select global with
    | none => exact Or.inl ⟨by simp [projectLabel, projectEvent, selected], rfl⟩
    | some address =>
      have equal := (region.selected _ _).mp selected
      have step := X86TSO.Step.load (project region decode s) cpu address
      exact Or.inr (by simpa [projectLabel, projectEvent, selected, read_project, equal, select_embed] using step)
  | store cpu global value =>
    cases selected : region.select global with
    | none => exact Or.inl ⟨by simp [projectLabel, projectEvent, selected], (enqueue_outside region decode s cpu value selected).symm⟩
    | some address =>
      rw [enqueue_inside region decode s cpu value selected]
      exact Or.inr (by simpa [projectLabel, projectEvent, selected] using (X86TSO.Step.store (project region decode s) cpu address (decode value)))
  | flush cpu write rest head =>
    cases selected : region.select write.1 with
    | none =>
      refine Or.inl ⟨rfl, ?_⟩
      have buffers : projectWrites region decode (s.buffers cpu) = projectWrites region decode rest := by
        simp [head, projectWrites, projectWrite, selected]
      change project region decode s = ⟨projectMemory region decode (put s.memory write.1 write.2),
        fun other => projectWrites region decode (put s.buffers cpu rest other)⟩
      rw [memory_outside region decode s.memory write.2 selected, buffers_put]
      apply congrArg (Machine.mk (projectMemory region decode s.memory))
      funext other
      by_cases same : other = cpu <;> simp [put, same, ← buffers]
    | some address =>
      have localHead : (project region decode s).buffers cpu =
          (address, decode write.2) :: projectWrites region decode rest := by
        simp [project, head, projectWrites, projectWrite, selected]
      have step := X86TSO.Step.flush (project region decode s) cpu (address, decode write.2)
        (projectWrites region decode rest) localHead
      change RuleTSO.WithIdle X86TSO.Step (project region decode s) none
        ⟨projectMemory region decode (put s.memory write.1 write.2),
          fun other => projectWrites region decode (put s.buffers cpu rest other)⟩
      rw [memory_inside region decode s.memory write.2 selected, buffers_put]
      exact Or.inr step
  | fence cpu empty =>
    have drained : (project region decode s).buffers cpu = [] := by simp [project, empty, projectWrites]
    exact Or.inr (by simpa [projectLabel, projectEvent] using (X86TSO.Step.fence (project region decode s) cpu drained))
  | exchange cpu global value empty =>
    cases selected : region.select global with
    | none =>
      refine Or.inl ⟨by simp [projectLabel, projectEvent, selected], ?_⟩
      change project region decode s = ⟨projectMemory region decode (put s.memory global value), _⟩
      rw [memory_outside region decode s.memory value selected]
      rfl
    | some address =>
      have step := X86TSO.Step.exchange (project region decode s) cpu address (decode value)
        (by simp [project, empty, projectWrites])
      change RuleTSO.WithIdle X86TSO.Step (project region decode s) _
        ⟨projectMemory region decode (put s.memory global value), _⟩
      rw [memory_inside region decode s.memory value selected]
      exact Or.inr (by simpa [projectLabel, projectEvent, selected, project, projectMemory,
        (region.selected _ _).mp selected, select_embed] using step)

def projectTrace (region : Region G L) (decode : V → W) (trace : List (X86TSO.Event G V)) :
    List (X86TSO.Event L W) := trace.filterMap (projectEvent region decode)

theorem trace_append (region : Region G L) (decode : V → W)
    (event : Option (X86TSO.Event G V)) (trace : List (X86TSO.Event G V)) :
    projectTrace region decode (event.toList ++ trace) =
      (projectLabel region decode event).toList ++ projectTrace region decode trace := by
  cases event with
  | none => rfl
  | some event =>
    cases selected : projectEvent region decode event <;>
      simp [projectTrace, projectLabel, selected]

theorem project_execution [DecidableEq G] [DecidableEq L] (region : Region G L) (decode : V → W)
    {s u : Machine G V} {trace} (run : Execution X86TSO.Step s trace u) :
    Execution (RuleTSO.WithIdle X86TSO.Step) (project region decode s)
      (projectTrace region decode trace) (project region decode u) := by
  induction run with
  | nil => exact .nil _
  | cons first _ ih =>
    rw [trace_append]
    exact .cons (project_step region decode first) ih

/-- Finite silent idles can be erased. Infinite idle runs are deliberately
not promoted to infinite local progress. -/
theorem erase_idles {S E : Type} (step : S → Option E → S → Prop) {s u trace}
    (run : Execution (RuleTSO.WithIdle step) s trace u) : Execution step s trace u := by
  induction run with
  | nil => exact .nil _
  | cons first _ ih =>
    rcases first with ⟨rfl, rfl⟩ | actual
    · exact ih
    · exact .cons actual ih

theorem project_execution_exact [DecidableEq G] [DecidableEq L] (region : Region G L) (decode : V → W)
    {s u : Machine G V} {trace} (run : Execution X86TSO.Step s trace u) :
    Execution X86TSO.Step (project region decode s) (projectTrace region decode trace) (project region decode u) :=
  erase_idles X86TSO.Step (project_execution region decode run)

theorem project_run [DecidableEq G] [DecidableEq L] (region : Region G L) (decode : V → W)
    (states : Nat → Machine G V) (labels : Nat → Option (X86TSO.Event G V))
    (run : Run X86TSO.Step states labels) :
    Run (RuleTSO.WithIdle X86TSO.Step) (fun turn => project region decode (states turn))
      (fun turn => projectLabel region decode (labels turn)) :=
  fun turn => project_step region decode (run turn)

theorem drained_projects (region : Region G L) (decode : V → W) (s : Machine G V) (cpu : Nat)
    (empty : s.buffers cpu = []) : (project region decode s).buffers cpu = [] := by
  simp [project, empty, projectWrites]

def left (A B : Type) : Region (Sum A B) A :=
  ⟨Sum.inl, (fun address => match address with | .inl a => some a | .inr _ => none),
    by intro address target; cases address <;> simp⟩

def right (A B : Type) : Region (Sum A B) B :=
  ⟨Sum.inr, (fun address => match address with | .inr b => some b | .inl _ => none),
    by intro address target; cases address <;> simp⟩

/-- Both projections come from the SAME global interleaving. No converse
claim discards cross-region FIFO ordering or invents a merge of local runs. -/
theorem simultaneous_regions {A B C D : Type} [DecidableEq A] [DecidableEq B]
    (decodeLeft : V → C) (decodeRight : V → D) (states : Nat → Machine (Sum A B) V)
    (labels : Nat → Option (X86TSO.Event (Sum A B) V)) (run : Run X86TSO.Step states labels) :
    Run (RuleTSO.WithIdle X86TSO.Step) (fun turn => project (left A B) decodeLeft (states turn))
      (fun turn => projectLabel (left A B) decodeLeft (labels turn)) ∧
    Run (RuleTSO.WithIdle X86TSO.Step) (fun turn => project (right A B) decodeRight (states turn))
      (fun turn => projectLabel (right A B) decodeRight (labels turn)) :=
  ⟨project_run _ _ _ _ run, project_run _ _ _ _ run⟩

theorem both_regions_drained {A B C D : Type} (decodeLeft : V → C) (decodeRight : V → D)
    (s : Machine (Sum A B) V) (cpu : Nat)
    (first : (project (left A B) decodeLeft s).buffers cpu = [])
    (second : (project (right A B) decodeRight s).buffers cpu = []) : s.buffers cpu = [] := by
  cases queue : s.buffers cpu with
  | nil => rfl
  | cons write rest =>
    cases address : write.1 with
    | inl a => simp [project, queue, projectWrites, projectWrite, left, address] at first
    | inr b => simp [project, queue, projectWrites, projectWrite, right, address] at second

/-- Code-region completion alone cannot establish a globally drained CPU. -/
theorem one_region_is_not_global_drain :
    let s : Machine (Sum Nat Nat) Nat := ⟨fun _ => 0, fun _ => [(Sum.inr 0, 1)]⟩
    (project (left Nat Nat) id s).buffers 0 = [] ∧ s.buffers 0 ≠ [] := by decide

end Replacement.TSORegions
