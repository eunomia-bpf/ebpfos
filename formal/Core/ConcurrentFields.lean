import Core.TypedFields
import Core.X86TSO
import Core.Composition

namespace Replacement.ConcurrentFields
open TypedFields

abbrev Shared := X86TSO.Machine Address Nat
abbrev Observation := X86TSO.Event Address Nat

def Buffered (accept : Address → Nat → Prop) (s : Shared) : Prop :=
  ∀ cpu write, write ∈ s.buffers cpu → accept write.1 write.2

def Written (accept : Address → Nat → Prop) : Option Observation → Prop
  | some (.store _ address value) => accept address value
  | some (.exchange _ address _ value) => accept address value
  | _ => True

theorem enqueue_buffered (accept : Address → Nat → Prop) (s : Shared)
    (cpu address value : Nat) (buffered : Buffered accept s) (new : accept address value) :
    Buffered accept (X86TSO.enqueue s cpu (address, value)) := by
  intro other write member
  by_cases same : other = cpu
  · subst other
    have buffer : (X86TSO.enqueue s cpu (address, value)).buffers cpu =
        s.buffers cpu ++ [(address, value)] := by simp [X86TSO.enqueue, put]
    rw [buffer] at member
    rcases List.mem_append.mp member with previous | equal
    · exact buffered cpu write previous
    · have same : write = (address, value) := List.mem_singleton.mp equal
      simpa only [same] using new
  · exact buffered other write (by simpa [X86TSO.enqueue, put, same] using member)

theorem flush_buffered (accept : Address → Nat → Prop) (s : Shared) (cpu : Nat)
    (write : Address × Nat) (rest : List (Address × Nat))
    (buffered : Buffered accept s) (head : s.buffers cpu = write :: rest) :
    Buffered accept ⟨put s.memory write.1 write.2, put s.buffers cpu rest⟩ := by
  intro other item member
  by_cases same : other = cpu
  · subst other
    apply buffered cpu item
    rw [head]
    exact List.mem_cons_of_mem _ (by simpa [put] using member)
  · exact buffered other item (by simpa [put, same] using member)

/-- A delayed write must preserve the invariant of the memory it eventually
encounters, not merely the memory at issue time. All writers are quantified. -/
def Preserves (invariant : Heap → Prop) (address value : Nat) : Prop :=
  ∀ heap, invariant heap → invariant (put heap address value)

/-- Reuse the existing component envelope certificate to discharge the
 delayed-write guarantee, when its actual source command is known. -/
theorem covered_write_stable (body : Body) (envelope : Envelope) (provider : Provider)
    (entry localState address value result next : Nat) (covered : Covered body envelope)
    (member : envelope.members provider)
    (declared : body provider entry localState (.write address value) result next) :
    Preserves envelope.invariant address value := by
  intro heap valid
  exact covered provider member entry localState (.write address value) result next heap declared valid

theorem shared_step (invariant : Heap → Prop) (accept : Address → Nat → Prop)
    (closed : ∀ address value, accept address value → Preserves invariant address value)
    {s u : Shared} {event : Option Observation}
    (actual : X86TSO.Step s event u) (memory : invariant s.memory)
    (buffered : Buffered accept s) (written : Written accept event) :
    invariant u.memory ∧ Buffered accept u := by
  cases actual with
  | load => exact ⟨memory, buffered⟩
  | store cpu address value =>
    exact ⟨memory, enqueue_buffered accept s cpu address value buffered written⟩
  | flush cpu write rest head =>
    have allowed := buffered cpu write (by rw [head]; simp)
    exact ⟨closed write.1 write.2 allowed s.memory memory,
      flush_buffered accept s cpu write rest buffered head⟩
  | fence => exact ⟨memory, buffered⟩
  | exchange cpu address value _ =>
    exact ⟨closed address value written s.memory memory, buffered⟩

theorem typed_write (schema : Schema) (live : Nat → Nat → Prop) (address value : Nat)
    (typed : Accepts live (schema address) value) :
    Preserves (HeapTyped schema live) address value := by
  intro heap typedHeap target
  by_cases same : target = address
  · simpa [put, same] using typed
  · simpa [put, same] using typedHeap target

def SharedTyped (schema : Schema) (live : Nat → Nat → Prop) (s : Shared) : Prop :=
  HeapTyped schema live s.memory ∧ Buffered (fun address => Accepts live (schema address)) s

theorem typed_shared_step (schema : Schema) (live : Nat → Nat → Prop)
    {s u : Shared} {event : Option Observation} (actual : X86TSO.Step s event u)
    (typed : SharedTyped schema live s)
    (written : Written (fun address => Accepts live (schema address)) event) :
    SharedTyped schema live u :=
  shared_step _ _ (typed_write schema live) actual typed.1 typed.2 written

theorem pending_typed (schema : Schema) (live : Nat → Nat → Prop)
    (writes : List (Address × Nat)) (address value : Nat)
    (typed : ∀ write ∈ writes, Accepts live (schema write.1) write.2)
    (found : X86TSO.pending writes address = some value) :
    Accepts live (schema address) value := by
  induction writes with
  | nil => simp [X86TSO.pending] at found
  | cons write rest ih =>
    cases later : X86TSO.pending rest address with
    | some previous =>
      have equal : previous = value := by simpa [X86TSO.pending, later] using found
      subst previous
      exact ih (fun item member => typed item (List.mem_cons_of_mem _ member)) later
    | none =>
      by_cases same : write.1 = address
      · have equal : write.2 = value := by simpa [X86TSO.pending, later, same] using found
        simpa [same, equal] using typed write (by simp)
      · simp [X86TSO.pending, later, same] at found

theorem read_typed (schema : Schema) (live : Nat → Nat → Prop)
    (s : Shared) (cpu address : Nat) (typed : SharedTyped schema live s) :
    Accepts live (schema address) (X86TSO.read s cpu address) := by
  cases found : X86TSO.pending (s.buffers cpu) address with
  | none => simpa [X86TSO.read, found] using typed.1 address
  | some value =>
    simpa [X86TSO.read, found] using
      pending_typed schema live (s.buffers cpu) address value (typed.2 cpu) found

structure Machine where
  shared : Shared
  registers : Nat → Nat → Nat
  types : Nat → RegisterTypes
  code : Nat → List Instruction

def observation (s : Machine) (cpu : Nat) : Instruction → Observation
  | .load _ address => .load cpu address (X86TSO.read s.shared cpu address)
  | .store address source => .store cpu address (s.registers cpu source)

/-- Instruction control/register effects only. Memory primitives are precisely
the existing TSO load/enqueue; flush/fence/exchange use its Step below. -/
def issue (schema : Schema) (s : Machine) (cpu : Nat) (instruction : Instruction)
    (rest : List Instruction) : Machine :=
  { shared := match instruction with
      | .load _ _ => s.shared
      | .store address source => X86TSO.enqueue s.shared cpu (address, s.registers cpu source)
    registers := match instruction with
      | .load destination address =>
          put s.registers cpu (put (s.registers cpu) destination (X86TSO.read s.shared cpu address))
      | .store _ _ => s.registers
    types := put s.types cpu (nextTypes schema (s.types cpu) instruction)
    code := put s.code cpu rest }

inductive Step (schema : Schema) (live : Nat → Nat → Prop) :
    Machine → Option Observation → Machine → Prop where
  | instruction (s : Machine) (cpu : Nat) (instruction : Instruction) (rest : List Instruction)
      (head : s.code cpu = instruction :: rest) :
      Step schema live s (some (observation s cpu instruction)) (issue schema s cpu instruction rest)
  | environment (s : Machine) (event : Option Observation) (next : Shared)
      (actual : X86TSO.Step s.shared event next)
      (rely : Written (fun address => Accepts live (schema address)) event) :
      Step schema live s event {s with shared := next}

def WellTyped (schema : Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Authority) (s : Machine) : Prop :=
  SharedTyped schema live s.shared ∧
  (∀ cpu, RegistersTyped (s.types cpu) live (s.registers cpu)) ∧
  (∀ cpu, ProgramCertificate schema (authority cpu) (s.types cpu) (s.code cpu))

theorem issue_memory_step (schema : Schema) (s : Machine) (cpu : Nat)
    (instruction : Instruction) (rest : List Instruction) :
    X86TSO.Step s.shared (some (observation s cpu instruction))
      (issue schema s cpu instruction rest).shared := by
  cases instruction with
  | load => exact .load ..
  | store => exact .store ..

theorem step_memory {schema live s u event} (actual : Step schema live s event u) :
    X86TSO.Step s.shared event u.shared := by
  cases actual with
  | instruction cpu instruction rest _ => exact issue_memory_step schema s cpu instruction rest
  | environment _ _ actual _ => exact actual

theorem issued_write_typed (schema : Schema) (live : Nat → Nat → Prop)
    (authority : Authority) (s : Machine) (cpu : Nat) (instruction : Instruction)
    (certificate : Certificate schema authority (s.types cpu) instruction)
    (registers : RegistersTyped (s.types cpu) live (s.registers cpu)) :
    Written (fun address => Accepts live (schema address)) (some (observation s cpu instruction)) := by
  cases instruction with
  | load => trivial
  | store address source =>
    simpa only [observation, Written, ← certificate.2] using registers source

theorem issue_typed (schema : Schema) (live : Nat → Nat → Prop) (authority : Nat → Authority)
    (s : Machine) (cpu : Nat) (instruction : Instruction) (rest : List Instruction)
    (head : s.code cpu = instruction :: rest) (typed : WellTyped schema live authority s) :
    WellTyped schema live authority (issue schema s cpu instruction rest) := by
  have certificate : Certificate schema (authority cpu) (s.types cpu) instruction ∧
      ProgramCertificate schema (authority cpu) (nextTypes schema (s.types cpu) instruction) rest := by
    simpa only [head, ProgramCertificate] using typed.2.2 cpu
  refine ⟨typed_shared_step schema live (issue_memory_step schema s cpu instruction rest)
    typed.1 (issued_write_typed schema live (authority cpu) s cpu instruction certificate.1 (typed.2.1 cpu)), ?_, ?_⟩
  · intro other register
    by_cases same : other = cpu
    · subst other
      cases instruction with
      | load destination address =>
        by_cases target : register = destination
        · simpa [issue, put, nextTypes, target] using read_typed schema live s.shared cpu address typed.1
        · simpa [issue, put, nextTypes, target] using typed.2.1 cpu register
      | store address source => simpa [issue, put, nextTypes] using typed.2.1 cpu register
    · cases instruction <;> simpa [issue, put, same] using typed.2.1 other register
  · intro other
    by_cases same : other = cpu
    · subst other
      simpa only [issue, put, if_pos rfl] using certificate.2
    · simpa [issue, put, same] using typed.2.2 other

theorem step_typed {schema live authority s u event} (typed : WellTyped schema live authority s)
    (actual : Step schema live s event u) : WellTyped schema live authority u := by
  cases actual with
  | instruction cpu instruction rest head => exact issue_typed schema live authority s cpu instruction rest head typed
  | environment event next actual rely =>
    exact ⟨typed_shared_step schema live actual typed.1 rely, typed.2⟩

theorem execution_typed {schema live authority s u trace} (typed : WellTyped schema live authority s)
    (run : Execution (Step schema live) s trace u) : WellTyped schema live authority u := by
  induction run with
  | nil => exact typed
  | cons actual _ ih => exact ih (step_typed typed actual)

theorem run_typed {schema live authority} (states : Nat → Machine) (labels : Nat → Option Observation)
    (initial : WellTyped schema live authority (states 0)) (run : Run (Step schema live) states labels) :
    ∀ turn, WellTyped schema live authority (states turn) := by
  intro turn
  induction turn with
  | zero => exact initial
  | succ turn ih => exact step_typed ih (run turn)

theorem execution_memory {schema live s u trace} (run : Execution (Step schema live) s trace u) :
    Execution X86TSO.Step s.shared trace u.shared := by
  induction run with
  | nil => exact .nil _
  | cons actual _ ih => exact .cons (step_memory actual) ih

theorem run_memory {schema live} (states : Nat → Machine) (labels : Nat → Option Observation)
    (run : Run (Step schema live) states labels) :
    Run X86TSO.Step (fun turn => (states turn).shared) labels :=
  fun turn => step_memory (run turn)

theorem instruction_access (schema : Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Authority) (s : Machine) (cpu : Nat) (instruction : Instruction)
    (rest : List Instruction) (head : s.code cpu = instruction :: rest)
    (typed : WellTyped schema live authority s) (regions : Regions) (scope : Scope)
    (reads : ∀ address, (authority cpu).readable address → Visible regions scope address)
    (writes : ∀ address, (authority cpu).writable address → Visible regions scope address) :
    Access regions scope (command ⟨s.shared.memory, s.registers cpu⟩ instruction) := by
  have certificate := typed.2.2 cpu
  rw [head] at certificate
  exact scoped_access schema (authority cpu) (s.types cpu) instruction _ regions scope certificate.1 reads writes

theorem issue_other_thread (schema : Schema) (s : Machine) (cpu other : Nat)
    (instruction : Instruction) (rest : List Instruction) (different : other ≠ cpu) :
    (issue schema s cpu instruction rest).registers other = s.registers other ∧
    (issue schema s cpu instruction rest).types other = s.types other ∧
    (issue schema s cpu instruction rest).code other = s.code other := by
  cases instruction <;> simp [issue, put, different]

theorem shared_pointer_read (schema : Schema) (live : Nat → Nat → Prop)
    (s : Shared) (cpu address tag : Nat) (typed : SharedTyped schema live s)
    (field : schema address = .pointer tag) : live (X86TSO.read s cpu address) tag := by
  simpa [field, Accepts] using read_typed schema live s cpu address typed

def Committed (invariant : Heap → Prop) (s : Machine) : Prop :=
  invariant s.shared.memory ∧ Buffered (Preserves invariant) s.shared

/-- Semantic rely/guarantee evidence for EVERY issued store or exchange,
including environment writers. This is not a runtime admission predicate. -/
def StableStep (schema : Schema) (live : Nat → Nat → Prop) (invariant : Heap → Prop)
    (s : Machine) (event : Option Observation) (u : Machine) : Prop :=
  Step schema live s event u ∧ Written (Preserves invariant) event

theorem invariant_step {schema live invariant s u event} (valid : Committed invariant s)
    (actual : StableStep schema live invariant s event u) : Committed invariant u :=
  shared_step invariant (Preserves invariant) (fun _ _ allowed => allowed)
    (step_memory actual.1) valid.1 valid.2 actual.2

theorem invariant_execution {schema live invariant s u trace} (valid : Committed invariant s)
    (run : Execution (StableStep schema live invariant) s trace u) : Committed invariant u := by
  induction run with
  | nil => exact valid
  | cons actual _ ih => exact ih (invariant_step valid actual)

theorem invariant_run {schema live invariant} (states : Nat → Machine)
    (labels : Nat → Option Observation) (initial : Committed invariant (states 0))
    (run : Run (StableStep schema live invariant) states labels) :
    ∀ turn, Committed invariant (states turn) := by
  intro turn
  induction turn with
  | zero => exact initial
  | succ turn ih => exact invariant_step ih (run turn)

theorem apply_buffer_invariant (invariant : Heap → Prop) (writes : List (Address × Nat))
    (heap : Heap) (valid : invariant heap)
    (buffered : ∀ write ∈ writes, Preserves invariant write.1 write.2) :
    invariant (X86TSO.applyWrites writes heap) := by
  induction writes generalizing heap with
  | nil => exact valid
  | cons write rest ih =>
    exact ih _ (buffered write (by simp) heap valid)
      (fun item member => buffered item (List.mem_cons_of_mem _ member))

/-- This is a single local buffered view, not a snapshot across several
loads interleaved with other writers. No serializability claim follows. -/
theorem buffered_view_invariant (invariant : Heap → Prop) (s : Machine) (cpu : Nat)
    (valid : Committed invariant s) :
    invariant (X86TSO.applyWrites (s.shared.buffers cpu) s.shared.memory) :=
  apply_buffer_invariant invariant _ _ valid.1 (valid.2 cpu)

theorem protected_cell_step {s u : Shared} {event : Option Observation} (address : Address)
    (actual : X86TSO.Step s event u)
    (buffered : Buffered (fun target _ => target ≠ address) s)
    (written : Written (fun target _ => target ≠ address) event) :
    u.memory address = s.memory address := by
  have closed : ∀ target value, target ≠ address →
      Preserves (fun heap => heap address = s.memory address) target value := by
    intro target value different heap valid
    simpa [put, Ne.symm different] using valid
  exact (shared_step _ _ closed actual rfl buffered written).1

theorem buffered_mono (accept allow : Address → Nat → Prop) (s : Shared)
    (implies : ∀ address value, accept address value → allow address value)
    (buffered : Buffered accept s) : Buffered allow s :=
  fun cpu write member => implies write.1 write.2 (buffered cpu write member)

theorem written_mono (accept allow : Address → Nat → Prop) (event : Option Observation)
    (implies : ∀ address value, accept address value → allow address value)
    (written : Written accept event) : Written allow event := by
  cases event with
  | none => trivial
  | some event =>
    cases event with
    | store cpu address value => exact implies address value written
    | exchange cpu address before after => exact implies address after written
    | load | fence => trivial

end Replacement.ConcurrentFields
