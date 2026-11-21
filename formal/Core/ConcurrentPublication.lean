import Core.TSORegions
import Core.X86Switch

namespace Replacement.ConcurrentPublication

/-- Model value encoding; the law is proved by each instance, not a compiler
axiom. Native instruction/value encoding remains a separate correspondence. -/
structure Codec (Global Local : Type) where
  encode : Local → Global
  decode : Global → Local
  decode_encode : ∀ value, decode (encode value) = value

structure State (G L V W : Type) where
  machine : X86TSO.Machine G V
  remaining : List (X86TSO.Write L W)

variable {G L V W : Type}

def view (region : TSORegions.Region G L) (codec : Codec V W) (s : State G L V W) :
    TSOPublication.State L W := ⟨TSORegions.project region codec.decode s.machine, s.remaining⟩

/-- The publisher consumes its actual code-write program. Other processors
may read, write and exchange unrelated data, and every CPU may naturally
flush. Outside-region evidence states the writer's footprint; it executes no
runtime selector or gate. Fences/exchanges retain global buffer drain. -/
inductive Step [DecidableEq G] (region : TSORegions.Region G L) (codec : Codec V W) (leader : Nat) :
    State G L V W → Option (X86TSO.Event G V) → State G L V W → Prop where
  | issue (s : State G L V W) (write : X86TSO.Write L W) (rest : List (X86TSO.Write L W))
      (head : s.remaining = write :: rest) :
      Step region codec leader s (some (.store leader (region.embed write.1) (codec.encode write.2)))
        ⟨X86TSO.enqueue s.machine leader (region.embed write.1, codec.encode write.2), rest⟩
  | dataStore (s : State G L V W) (cpu : Nat) (address : G) (value : V)
      (outside : region.select address = none) :
      Step region codec leader s (some (.store cpu address value))
        {s with machine := X86TSO.enqueue s.machine cpu (address, value)}
  | load (s : State G L V W) (cpu : Nat) (address : G) :
      Step region codec leader s (some (.load cpu address (X86TSO.read s.machine cpu address))) s
  | flush (s : State G L V W) (cpu : Nat) (write : X86TSO.Write G V) (rest : List (X86TSO.Write G V))
      (head : s.machine.buffers cpu = write :: rest) :
      Step region codec leader s none
        {s with machine := ⟨put s.machine.memory write.1 write.2, put s.machine.buffers cpu rest⟩}
  | fence (s : State G L V W) (cpu : Nat) (empty : s.machine.buffers cpu = []) :
      Step region codec leader s (some (.fence cpu)) s
  | dataExchange (s : State G L V W) (cpu : Nat) (address : G) (value : V)
      (outside : region.select address = none) (empty : s.machine.buffers cpu = []) :
      Step region codec leader s (some (.exchange cpu address (s.machine.memory address) value))
        {s with machine := {s.machine with memory := put s.machine.memory address value}}

def codeEvent (region : TSORegions.Region G L) (codec : Codec V W) :
    X86TSO.Event G V → Option (X86TSO.Event L W)
  | .fence _ => none
  | event => TSORegions.projectEvent region codec.decode event

def codeLabel (region : TSORegions.Region G L) (codec : Codec V W)
    (event : Option (X86TSO.Event G V)) : Option (X86TSO.Event L W) := event.bind (codeEvent region codec)

theorem global_step [DecidableEq G] {region : TSORegions.Region G L} {codec : Codec V W} {leader s u event}
    (actual : Step region codec leader s event u) : X86TSO.Step s.machine event u.machine := by
  cases actual with
  | issue => exact .store ..
  | dataStore => exact .store ..
  | load => exact .load ..
  | flush cpu write rest head => exact .flush _ cpu write rest head
  | fence cpu empty => exact .fence _ cpu empty
  | dataExchange cpu address value _ empty => exact .exchange _ cpu address value empty

theorem view_issue (region : TSORegions.Region G L) (codec : Codec V W) (s : State G L V W)
    (leader : Nat) (write : X86TSO.Write L W) (rest : List (X86TSO.Write L W)) :
    view region codec ⟨X86TSO.enqueue s.machine leader (region.embed write.1, codec.encode write.2), rest⟩ =
      ⟨X86TSO.enqueue (view region codec s).machine leader write, rest⟩ := by
  have same := TSORegions.enqueue_inside region codec.decode s.machine leader
    (codec.encode write.2) (TSORegions.select_embed region write.1)
  simpa only [view, codec.decode_encode, Prod.eta] using
    congrArg (fun machine => TSOPublication.State.mk machine rest) same

theorem view_data_store (region : TSORegions.Region G L) (codec : Codec V W) (s : State G L V W)
    (cpu : Nat) (address : G) (value : V) (outside : region.select address = none) :
    view region codec {s with machine := X86TSO.enqueue s.machine cpu (address, value)} = view region codec s := by
  exact congrArg (fun machine => TSOPublication.State.mk machine s.remaining)
    (TSORegions.enqueue_outside region codec.decode s.machine cpu value outside)

theorem view_flush_inside [DecidableEq G] [DecidableEq L]
    (region : TSORegions.Region G L) (codec : Codec V W) (s : State G L V W)
    (cpu : Nat) (write : X86TSO.Write G V) (rest : List (X86TSO.Write G V)) (address : L)
    (selected : region.select write.1 = some address) :
    view region codec {s with machine := ⟨put s.machine.memory write.1 write.2, put s.machine.buffers cpu rest⟩} =
      ⟨⟨put (view region codec s).machine.memory address (codec.decode write.2),
        put (view region codec s).machine.buffers cpu (TSORegions.projectWrites region codec.decode rest)⟩, s.remaining⟩ := by
  change TSOPublication.State.mk ⟨_, _⟩ _ = _
  simp only [view, TSORegions.project]
  rw [TSORegions.memory_inside region codec.decode s.machine.memory write.2 selected, TSORegions.buffers_put]

theorem view_flush_outside [DecidableEq G] (region : TSORegions.Region G L) (codec : Codec V W)
    (s : State G L V W) (cpu : Nat) (write : X86TSO.Write G V) (rest : List (X86TSO.Write G V))
    (head : s.machine.buffers cpu = write :: rest) (outside : region.select write.1 = none) :
    view region codec {s with machine := ⟨put s.machine.memory write.1 write.2, put s.machine.buffers cpu rest⟩} =
      view region codec s := by
  have buffer : TSORegions.projectWrites region codec.decode (s.machine.buffers cpu) =
      TSORegions.projectWrites region codec.decode rest := by
    simp [head, TSORegions.projectWrites, TSORegions.projectWrite, outside]
  change TSOPublication.State.mk ⟨_, _⟩ _ = _
  simp only [view, TSORegions.project]
  rw [TSORegions.memory_outside region codec.decode s.machine.memory write.2 outside, TSORegions.buffers_put]
  congr 2
  funext other
  by_cases same : other = cpu <;> simp [put, same, buffer]

theorem view_data_exchange [DecidableEq G] (region : TSORegions.Region G L) (codec : Codec V W)
    (s : State G L V W) (address : G) (value : V) (outside : region.select address = none) :
    view region codec {s with machine := {s.machine with memory := put s.machine.memory address value}} =
      view region codec s := by
  change TSOPublication.State.mk ⟨_, _⟩ _ = _
  simp only [view, TSORegions.project]
  rw [TSORegions.memory_outside region codec.decode s.machine.memory value outside]

/-- Other CPUs may have arbitrary DATA buffers; only their projected CODE
queues are empty. This is enough to identify a code flush as the publisher's. -/
theorem simulation [DecidableEq G] [DecidableEq L] (region : TSORegions.Region G L) (codec : Codec V W)
    {leader s u event} (owners : ∀ cpu, cpu ≠ leader → (view region codec s).machine.buffers cpu = [])
    (actual : Step region codec leader s event u) :
    RuleTSO.WithIdle (TSOPublication.Step leader) (view region codec s)
      (codeLabel region codec event) (view region codec u) := by
  cases actual with
  | issue write rest head =>
    rw [view_issue]
    exact Or.inr (by simpa [codeLabel, codeEvent, TSORegions.projectEvent,
      TSORegions.select_embed, codec.decode_encode] using (TSOPublication.Step.issue (view region codec s) write rest head))
  | dataStore cpu address value outside =>
    exact Or.inl ⟨by simp [codeLabel, codeEvent, TSORegions.projectEvent, outside],
      (view_data_store region codec s cpu address value outside).symm⟩
  | load cpu global =>
    cases selected : region.select global with
    | none => exact Or.inl ⟨by simp [codeLabel, codeEvent, TSORegions.projectEvent, selected], rfl⟩
    | some address =>
      have step := TSOPublication.Step.observe (leader := leader) (view region codec s) cpu address
      exact Or.inr (by simpa [codeLabel, codeEvent, TSORegions.projectEvent, selected,
        view, TSORegions.read_project, (region.selected _ _).mp selected, TSORegions.select_embed] using step)
  | flush cpu write rest head =>
    cases selected : region.select write.1 with
    | none => exact Or.inl ⟨rfl, (view_flush_outside region codec s cpu write rest head selected).symm⟩
    | some address =>
      have localHead : (view region codec s).machine.buffers cpu =
          (address, codec.decode write.2) :: TSORegions.projectWrites region codec.decode rest := by
        simp [view, TSORegions.project, head, TSORegions.projectWrites, TSORegions.projectWrite, selected]
      have same : cpu = leader := by
        by_cases equal : cpu = leader
        · exact equal
        · have empty := owners cpu equal
          rw [localHead] at empty
          cases empty
      subst cpu
      rw [view_flush_inside region codec s leader write rest address selected]
      exact Or.inr (TSOPublication.Step.flush (view region codec s)
        (address, codec.decode write.2) (TSORegions.projectWrites region codec.decode rest) localHead)
  | fence => exact Or.inl ⟨rfl, rfl⟩
  | dataExchange cpu address value outside empty =>
    exact Or.inl ⟨by simp [codeLabel, codeEvent, TSORegions.projectEvent, outside],
      (view_data_exchange region codec s address value outside).symm⟩

def Invariant [DecidableEq L] (region : TSORegions.Region G L) (codec : Codec V W)
    (leader : Nat) (initial : L → W) (full : List (X86TSO.Write L W)) (s : State G L V W) : Prop :=
  TSOPublication.Invariant leader initial full (view region codec s)

theorem initial [DecidableEq L] (region : TSORegions.Region G L) (codec : Codec V W)
    (leader : Nat) (machine : X86TSO.Machine G V) (full : List (X86TSO.Write L W))
    (drained : ∀ cpu, (TSORegions.project region codec.decode machine).buffers cpu = []) :
    Invariant region codec leader (TSORegions.project region codec.decode machine).memory full ⟨machine, full⟩ :=
  TSOPublication.initial_drained leader _ full drained

theorem preservation [DecidableEq G] [DecidableEq L] {region : TSORegions.Region G L} {codec : Codec V W}
    {leader initial full s u event} (inv : Invariant region codec leader initial full s)
    (actual : Step region codec leader s event u) : Invariant region codec leader initial full u := by
  rcases simulation region codec inv.2 actual with idle | effect
  · change TSOPublication.Invariant leader initial full (view region codec u)
    exact idle.2 ▸ inv
  · exact TSOPublication.preservation inv effect

theorem history [DecidableEq G] [DecidableEq L] {region : TSORegions.Region G L} {codec : Codec V W}
    {leader initial full s u trace} (inv : Invariant region codec leader initial full s)
    (run : Execution (Step region codec leader) s trace u) : Invariant region codec leader initial full u := by
  induction run with
  | nil => exact inv
  | cons first _ ih => exact ih (preservation inv first)

def codeTrace (region : TSORegions.Region G L) (codec : Codec V W) (trace : List (X86TSO.Event G V)) :
    List (X86TSO.Event L W) := trace.filterMap (codeEvent region codec)

theorem trace_append (region : TSORegions.Region G L) (codec : Codec V W)
    (event : Option (X86TSO.Event G V)) (trace : List (X86TSO.Event G V)) :
    codeTrace region codec (event.toList ++ trace) =
      (codeLabel region codec event).toList ++ codeTrace region codec trace := by
  cases event with
  | none => rfl
  | some event => cases selected : codeEvent region codec event <;> simp [codeTrace, codeLabel, selected]

theorem global_execution [DecidableEq G] {region : TSORegions.Region G L} {codec : Codec V W}
    {leader s u trace} (run : Execution (Step region codec leader) s trace u) :
    Execution X86TSO.Step s.machine trace u.machine := by
  induction run with
  | nil => exact .nil _
  | cons first _ ih => exact .cons (global_step first) ih

theorem code_execution [DecidableEq G] [DecidableEq L] {region : TSORegions.Region G L} {codec : Codec V W}
    {leader initial full s u trace} (inv : Invariant region codec leader initial full s)
    (run : Execution (Step region codec leader) s trace u) :
    Execution (RuleTSO.WithIdle (TSOPublication.Step leader)) (view region codec s)
      (codeTrace region codec trace) (view region codec u) := by
  induction run with
  | nil => exact .nil _
  | cons first _ ih =>
    rw [trace_append]
    exact .cons (simulation region codec inv.2 first) (ih (preservation inv first))

theorem code_execution_exact [DecidableEq G] [DecidableEq L] {region : TSORegions.Region G L} {codec : Codec V W}
    {leader initial full s u trace} (inv : Invariant region codec leader initial full s)
    (run : Execution (Step region codec leader) s trace u) :
    Execution (TSOPublication.Step leader) (view region codec s) (codeTrace region codec trace) (view region codec u) :=
  TSORegions.erase_idles _ (code_execution inv run)

theorem other_execution [DecidableEq G] {D E : Type} [DecidableEq D]
    (other : TSORegions.Region G D) (decode : V → E) {region : TSORegions.Region G L} {codec : Codec V W}
    {leader s u trace} (run : Execution (Step region codec leader) s trace u) :
    Execution X86TSO.Step (TSORegions.project other decode s.machine)
      (TSORegions.projectTrace other decode trace) (TSORegions.project other decode u.machine) :=
  TSORegions.project_execution_exact other decode (global_execution run)

theorem completion [DecidableEq G] [DecidableEq L] (region : TSORegions.Region G L) (codec : Codec V W)
    (leader : Nat) (start : X86TSO.Machine G V) (payload : List (X86TSO.Write L W)) (flag : L) (done : W)
    {u : State G L V W} {trace} (run : Execution (Step region codec leader) ⟨start, payload ++ [(flag, done)]⟩ trace u)
    (codeDrained : ∀ cpu, (TSORegions.project region codec.decode start).buffers cpu = [])
    (initialFlag : (TSORegions.project region codec.decode start).memory flag ≠ done)
    (privateFlag : ∀ write ∈ payload, write.1 ≠ flag) (reader : Nat)
    (readerDrained : (view region codec u).machine.buffers reader = [])
    (observed : X86TSO.read u.machine reader (region.embed flag) = codec.encode done) :
    u.remaining = [] ∧ (view region codec u).machine.buffers leader = [] ∧
      (view region codec u).machine.memory =
        X86TSO.applyWrites (payload ++ [(flag, done)]) (TSORegions.project region codec.decode start).memory := by
  have inv := history (initial region codec leader start _ codeDrained) run
  have seen : X86TSO.read (view region codec u).machine reader flag = done := by
    change X86TSO.read (TSORegions.project region codec.decode u.machine) reader flag = done
    rw [TSORegions.read_project, observed, codec.decode_encode]
  exact TSOPublication.completion inv initialFlag privateFlag readerDrained seen

theorem codec_injective (codec : Codec V W) {one two : W}
    (same : codec.encode one = codec.encode two) : one = two := by
  have equal := congrArg codec.decode same
  simpa only [codec.decode_encode] using equal

def sumCodec (Code Data : Type) (fallback : Code) : Codec (Sum Code Data) Code :=
  ⟨Sum.inl, (fun value => match value with | .inl code => code | .inr _ => fallback), by intro value; rfl⟩

theorem global_run [DecidableEq G] {region : TSORegions.Region G L} {codec : Codec V W} {leader}
    (states : Nat → State G L V W) (labels : Nat → Option (X86TSO.Event G V))
    (run : Run (Step region codec leader) states labels) :
    Run X86TSO.Step (fun turn => (states turn).machine) labels := fun turn => global_step (run turn)

theorem invariant_run [DecidableEq G] [DecidableEq L] {region : TSORegions.Region G L} {codec : Codec V W}
    {leader initial full} (states : Nat → State G L V W) (labels : Nat → Option (X86TSO.Event G V))
    (inv : Invariant region codec leader initial full (states 0)) (run : Run (Step region codec leader) states labels) :
    ∀ turn, Invariant region codec leader initial full (states turn) := by
  intro turn
  induction turn with
  | zero => exact inv
  | succ turn ih => exact preservation ih (run turn)

theorem code_run [DecidableEq G] [DecidableEq L] {region : TSORegions.Region G L} {codec : Codec V W}
    {leader initial full} (states : Nat → State G L V W) (labels : Nat → Option (X86TSO.Event G V))
    (inv : Invariant region codec leader initial full (states 0)) (run : Run (Step region codec leader) states labels) :
    Run (RuleTSO.WithIdle (TSOPublication.Step leader)) (fun turn => view region codec (states turn))
      (fun turn => codeLabel region codec (labels turn)) :=
  fun turn => simulation region codec (invariant_run states labels inv run turn).2 (run turn)

/-- An actual GLOBAL fence supplies the reader drain. Local code emptiness
alone is never passed off as a native full-buffer acknowledgment. -/
theorem completion_after_fence [DecidableEq G] [DecidableEq L]
    (region : TSORegions.Region G L) (codec : Codec V W) (leader : Nat) (start : X86TSO.Machine G V)
    (payload : List (X86TSO.Write L W)) (flag : L) (done : W) {u : State G L V W} {trace}
    (run : Execution (Step region codec leader) ⟨start, payload ++ [(flag, done)]⟩ trace u)
    (codeDrained : ∀ cpu, (TSORegions.project region codec.decode start).buffers cpu = [])
    (initialFlag : (TSORegions.project region codec.decode start).memory flag ≠ done)
    (privateFlag : ∀ write ∈ payload, write.1 ≠ flag) (reader : Nat)
    (fence : X86TSO.Step u.machine (some (.fence reader)) u.machine)
    (observed : X86TSO.read u.machine reader (region.embed flag) = codec.encode done) :
    u.remaining = [] ∧ (view region codec u).machine.buffers leader = [] ∧
      (view region codec u).machine.memory =
        X86TSO.applyWrites (payload ++ [(flag, done)]) (TSORegions.project region codec.decode start).memory :=
  completion region codec leader start payload flag done run codeDrained initialFlag privateFlag reader
    (TSORegions.drained_projects region codec.decode u.machine reader (X86TSO.fence_drained fence).1) observed

theorem bindings_completion [DecidableEq G] (region : TSORegions.Region G X86Switch.Location)
    (codec : Codec V X86Switch.Value) (leader : Nat) (start : X86TSO.Machine G V) (patch : Patch)
    {u : State G X86Switch.Location V X86Switch.Value} {trace}
    (run : Execution (Step region codec leader)
      ⟨start, X86Switch.writes patch ++ [(none, X86Switch.done)]⟩ trace u)
    (codeDrained : ∀ cpu, (TSORegions.project region codec.decode start).buffers cpu = [])
    (fresh : (TSORegions.project region codec.decode start).memory none = none) (reader : Nat)
    (readerDrained : (view region codec u).machine.buffers reader = [])
    (observed : X86TSO.read u.machine reader (region.embed none) = codec.encode X86Switch.done) :
    u.remaining = [] ∧ (view region codec u).machine.buffers leader = [] ∧
      X86Switch.image (view region codec u).machine.memory =
        applyPatch patch (X86Switch.image (TSORegions.project region codec.decode start).memory) := by
  obtain ⟨finished, drained, memory⟩ := completion region codec leader start (X86Switch.writes patch)
    none X86Switch.done run codeDrained (by rw [fresh]; decide)
    (by intro write member; obtain ⟨edit, _, rfl⟩ := List.mem_map.mp member; simp) reader readerDrained observed
  refine ⟨finished, drained, ?_⟩
  rw [memory, X86TSO.apply_append]
  have marker : ∀ memory : X86Switch.Location → X86Switch.Value,
      X86Switch.image (X86TSO.applyWrites [(none, X86Switch.done)] memory) = X86Switch.image memory := by
    intro memory
    funext key
    simp [X86Switch.image, X86TSO.applyWrites, put]
  rw [marker, X86Switch.apply_code]

theorem joint_execution [DecidableEq G] [DecidableEq L] {D E : Type} [DecidableEq D]
    (other : TSORegions.Region G D) (decode : V → E) {region : TSORegions.Region G L} {codec : Codec V W}
    {leader initial full s u trace} (inv : Invariant region codec leader initial full s)
    (run : Execution (Step region codec leader) s trace u) :
    Execution X86TSO.Step s.machine trace u.machine ∧
      Execution (TSOPublication.Step leader) (view region codec s) (codeTrace region codec trace) (view region codec u) ∧
      Execution X86TSO.Step (TSORegions.project other decode s.machine)
        (TSORegions.projectTrace other decode trace) (TSORegions.project other decode u.machine) ∧
      Invariant region codec leader initial full u :=
  ⟨global_execution run, code_execution_exact inv run, other_execution other decode run, history inv run⟩

end Replacement.ConcurrentPublication
