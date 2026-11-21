import Core.Separation

namespace Replacement.TypedFields

/-- Word-cell types. Pointer validity is supplied by a live typed-target relation;
it is not inferred from an integer's bits or from a verifier tier label. -/
inductive Kind where
  | scalar
  | pointer (tag : Nat)
  deriving DecidableEq

def Accepts (live : Nat → Nat → Prop) : Kind → Nat → Prop
  | .scalar, _ => True
  | .pointer tag, value => live value tag

abbrev Schema := Address → Kind
abbrev RegisterTypes := Nat → Kind

def HeapTyped (schema : Schema) (live : Nat → Nat → Prop) (heap : Heap) : Prop :=
  ∀ address, Accepts live (schema address) (heap address)

def RegistersTyped (types : RegisterTypes) (live : Nat → Nat → Prop)
    (registers : Nat → Nat) : Prop :=
  ∀ register, Accepts live (types register) (registers register)

structure Machine where
  heap : Heap
  registers : Nat → Nat

inductive Instruction where
  | load (destination : Nat) (address : Address)
  | store (address : Address) (source : Nat)

/-- Authority is proof evidence only. tick executes no authority predicate. -/
structure Authority where
  readable : Address → Prop
  writable : Address → Prop

def Certificate (schema : Schema) (authority : Authority) (types : RegisterTypes) :
    Instruction → Prop
  | .load _ address => authority.readable address
  | .store address source => authority.writable address ∧ types source = schema address

def nextTypes (schema : Schema) (types : RegisterTypes) : Instruction → RegisterTypes
  | .load destination address => put types destination (schema address)
  | .store _ _ => types

def tick : Instruction → Machine → Machine
  | .load destination address, s =>
      { s with registers := put s.registers destination (s.heap address) }
  | .store address source, s =>
      { s with heap := put s.heap address (s.registers source) }

def command (s : Machine) : Instruction → Command
  | .load _ address => .read address
  | .store address source => .write address (s.registers source)

theorem step_typed (schema : Schema) (live : Nat → Nat → Prop)
    (authority : Authority) (types : RegisterTypes) (instruction : Instruction) (s : Machine)
    (certificate : Certificate schema authority types instruction)
    (heap : HeapTyped schema live s.heap)
    (registers : RegistersTyped types live s.registers) :
    HeapTyped schema live (tick instruction s).heap ∧
      RegistersTyped (nextTypes schema types instruction) live (tick instruction s).registers := by
  cases instruction with
  | load destination address =>
    refine ⟨heap, ?_⟩
    intro register
    by_cases same : register = destination
    · subst register
      simpa [tick, nextTypes, put] using heap address
    · simpa [tick, nextTypes, put, same] using registers register
  | store address source =>
    refine ⟨?_, registers⟩
    intro target
    by_cases same : target = address
    · subst target
      simpa [tick, put, certificate.2] using registers source
    · simpa [tick, put, same] using heap target

theorem pointer_load (schema : Schema) (live : Nat → Nat → Prop)
    (s : Machine) (destination address tag : Nat)
    (heap : HeapTyped schema live s.heap) (field : schema address = .pointer tag) :
    live ((tick (.load destination address) s).registers destination) tag := by
  simpa [tick, put, field, Accepts] using heap address

theorem store_value_typed (schema : Schema) (live : Nat → Nat → Prop)
    (authority : Authority) (types : RegisterTypes) (s : Machine) (address source : Nat)
    (certificate : Certificate schema authority types (.store address source))
    (registers : RegistersTyped types live s.registers) : Accepts live (schema address) (s.registers source) := by
  rw [← certificate.2]
  exact registers source

theorem pointer_store (schema : Schema) (live : Nat → Nat → Prop)
    (authority : Authority) (types : RegisterTypes) (s : Machine) (address source tag : Nat)
    (certificate : Certificate schema authority types (.store address source))
    (registers : RegistersTyped types live s.registers) (field : schema address = .pointer tag) :
    authority.writable address ∧ live ((tick (.store address source) s).heap address) tag := by
  refine ⟨certificate.1, ?_⟩
  simpa [tick, put, field, Accepts] using store_value_typed schema live authority types s address source certificate registers

theorem write_frame (instruction : Instruction) (s : Machine) (address : Address)
    (outside : ∀ target source, instruction = .store target source → address ≠ target) :
    (tick instruction s).heap address = s.heap address := by
  cases instruction with
  | load _ _ => rfl
  | store target source => simp [tick, put, outside target source rfl]

theorem scoped_access (schema : Schema) (authority : Authority) (types : RegisterTypes)
    (instruction : Instruction) (s : Machine) (regions : Regions) (scope : Scope)
    (certificate : Certificate schema authority types instruction)
    (reads : ∀ address, authority.readable address → Visible regions scope address)
    (writes : ∀ address, authority.writable address → Visible regions scope address) :
    Access regions scope (command s instruction) := by
  cases instruction with
  | load _ address => exact reads address certificate
  | store address _ => exact writes address certificate.1

def finalTypes (schema : Schema) : RegisterTypes → List Instruction → RegisterTypes
  | types, [] => types
  | types, instruction :: rest => finalTypes schema (nextTypes schema types instruction) rest

def ProgramCertificate (schema : Schema) (authority : Authority) :
    RegisterTypes → List Instruction → Prop
  | _, [] => True
  | types, instruction :: rest => Certificate schema authority types instruction ∧
      ProgramCertificate schema authority (nextTypes schema types instruction) rest

def run : List Instruction → Machine → Machine
  | [], s => s
  | instruction :: rest, s => run rest (tick instruction s)

theorem program_typed (schema : Schema) (live : Nat → Nat → Prop)
    (authority : Authority) (code : List Instruction) (types : RegisterTypes) (s : Machine)
    (certificate : ProgramCertificate schema authority types code)
    (heap : HeapTyped schema live s.heap) (registers : RegistersTyped types live s.registers) :
    HeapTyped schema live (run code s).heap ∧
      RegistersTyped (finalTypes schema types code) live (run code s).registers := by
  induction code generalizing types s with
  | nil => exact ⟨heap, registers⟩
  | cons instruction rest ih =>
    obtain ⟨nextHeap, nextRegisters⟩ := step_typed schema live authority types instruction s certificate.1 heap registers
    exact ih _ _ certificate.2 nextHeap nextRegisters

/-- The whole finite component body has an explicit write footprint. -/
def Writes (code : List Instruction) (address : Address) : Prop :=
  ∃ source, Instruction.store address source ∈ code

theorem program_frame (code : List Instruction) (s : Machine) (address : Address)
    (outside : ¬ Writes code address) : (run code s).heap address = s.heap address := by
  induction code generalizing s with
  | nil => rfl
  | cons instruction rest ih =>
    have tail : ¬ Writes rest address := by
      intro found
      obtain ⟨source, member⟩ := found
      exact outside ⟨source, List.mem_cons_of_mem _ member⟩
    refine (ih (tick instruction s) tail).trans ?_
    apply write_frame
    intro target source same equal
    subst target
    exact outside ⟨source, by simp [same]⟩

abbrev Components := Nat → Option (List Instruction)

/-- Resolved direct calls execute an actual certified component body. The
hardware call/return ABI is a separate refinement obligation. -/
def call (components : Components) (callee : Nat) (s : Machine) : Option Machine :=
  (components callee).map (fun code => run code s)

structure CallCertificate (schema : Schema) (authority : Authority)
    (components : Components) (callee : Nat) (input output : RegisterTypes) where
  code : List Instruction
  resolved : components callee = some code
  body : ProgramCertificate schema authority input code
  resultTypes : finalTypes schema input code = output

theorem call_exists (schema : Schema) (authority : Authority) (components : Components)
    (callee : Nat) (input output : RegisterTypes) (s : Machine)
    (certificate : CallCertificate schema authority components callee input output) :
    ∃ result, call components callee s = some result := by
  exact ⟨run certificate.code s, by simp [call, certificate.resolved]⟩

theorem call_typed (schema : Schema) (live : Nat → Nat → Prop) (authority : Authority)
    (components : Components) (callee : Nat) (input output : RegisterTypes) (s result : Machine)
    (certificate : CallCertificate schema authority components callee input output)
    (heap : HeapTyped schema live s.heap) (registers : RegistersTyped input live s.registers)
    (actual : call components callee s = some result) :
    HeapTyped schema live result.heap ∧ RegistersTyped output live result.registers := by
  have equal : run certificate.code s = result := by
    simpa [call, certificate.resolved] using actual
  have typed := program_typed schema live authority certificate.code input s certificate.body heap registers
  simpa [equal, certificate.resultTypes] using typed

theorem call_frame (components : Components) (callee : Nat) (code : List Instruction)
    (s result : Machine) (address : Address) (resolved : components callee = some code)
    (actual : call components callee s = some result) (outside : ¬ Writes code address) :
    result.heap address = s.heap address := by
  have equal : run code s = result := by simpa [call, resolved] using actual
  simpa [equal] using program_frame code s address outside

theorem call_then_continue (schema : Schema) (live : Nat → Nat → Prop) (authority : Authority)
    (components : Components) (callee : Nat) (input output : RegisterTypes)
    (s returned : Machine) (continuation : List Instruction)
    (certificate : CallCertificate schema authority components callee input output)
    (caller : ProgramCertificate schema authority output continuation)
    (heap : HeapTyped schema live s.heap) (registers : RegistersTyped input live s.registers)
    (actual : call components callee s = some returned) :
    HeapTyped schema live (run continuation returned).heap ∧
      RegistersTyped (finalTypes schema output continuation) live (run continuation returned).registers := by
  obtain ⟨returnedHeap, returnedRegisters⟩ := call_typed schema live authority components callee input output s returned certificate heap registers actual
  exact program_typed schema live authority continuation output returned caller returnedHeap returnedRegisters

end Replacement.TypedFields
