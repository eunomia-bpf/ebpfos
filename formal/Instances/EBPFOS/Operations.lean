import Instances.EBPFOS.SafeFields

/-! Serialized observations of a single-entry operations map. The
native method targets and slot layout are fixed. Successful writes
carry resolved bindings and replace the entire row. -/
namespace Replacement.EBPFOS.SafeCalls.B3.Operations

/-- Program IDs exposed by lookup and resolved method targets belong
to different namespaces. -/
structure Method where
  program : Nat
  target : Nat

abbrev Row (n : Nat) := Fin n → Option Method

inductive Edit (n : Nat) where
  | put (row : Row n)
  | erase
  | failed

structure Snapshot (n : Nat) where
  ready : Bool
  user : Fin n → Nat
  method : Fin n → Nat

variable {n : Nat} (native : Fin n → Nat)

def empty : Snapshot n := ⟨false, fun _ => 0, native⟩

def ids (row : Row n) (i : Fin n) : Nat :=
  ((row i).map Method.program).getD 0

def applyEdit (s : Snapshot n) : Edit n → Snapshot n
  | .failed => s
  | .erase => empty native
  | .put row => ⟨true, ids row, fun i => ((row i).map Method.target).getD (native i)⟩

def run (log : List (Edit n)) : Snapshot n :=
  log.foldl (applyEdit native) (empty native)

/-- Specification by the most recent successful operation, with
the newest event first. Deletion ends the search. -/
def newest : List (Edit n) → Option (Row n)
  | [] | .erase :: _ => none
  | .failed :: tail => newest tail
  | .put row :: _ => some row

/-- Both lookup interfaces use this option. Absence is reported as
a missing key to the caller and a null result to the program. -/
def lookup (s : Snapshot n) (key : Nat) : Option (Fin n → Nat) :=
  if key = 0 ∧ s.ready then some s.user else none

def nextKey (s : Snapshot n) (cursor : Option Nat) : Option Nat :=
  if cursor = some 0 ∨ !s.ready then none else some 0

theorem snapshot_eq (log : List (Edit n)) :
    run native log =
      match newest log.reverse with
      | none => empty native
      | some row => applyEdit native (empty native) (.put row) := by
  suffices ∀ rev : List (Edit n), run native rev.reverse =
      (match newest rev with
       | none => empty native
       | some row => applyEdit native (empty native) (.put row)) by
    simpa using this log.reverse
  intro rev
  induction rev with
  | nil => rfl
  | cons edit tail ih =>
    cases edit <;> simp [run, List.foldl_append, applyEdit, newest] at ih ⊢
    exact ih

theorem lookup_eq (log : List (Edit n)) (key : Nat) :
    lookup (run native log) key =
      if key = 0 then (newest log.reverse).map ids else none := by
  rw [snapshot_eq]
  cases newest log.reverse <;> simp [lookup, empty, applyEdit]

/-- Enumeration restarts at an unknown key. In a fixed snapshot
the only possible key appears once, precisely when lookup succeeds. -/
theorem next_eq (log : List (Edit n)) (cursor : Option Nat) :
    nextKey (run native log) cursor =
      if cursor = some 0 then none else (lookup (run native log) 0).map (fun _ => 0) := by
  rw [lookup_eq, snapshot_eq]
  cases newest log.reverse <;> simp [nextKey, empty, applyEdit]

theorem method_eq (log : List (Edit n)) (i : Fin n) :
    (run native log).method i =
      (((newest log.reverse).bind (fun row => row i)).map Method.target).getD (native i) := by
  rw [snapshot_eq]
  cases newest log.reverse <;> rfl

/-- After deletion only the suffix matters for the current state,
even if it contains failures and reinsertions. -/
theorem erase_history (before after : List (Edit n)) :
    run native (before ++ .erase :: after) = run native after := by
  simp [run, List.foldl_append, applyEdit]

private def installed (i : Fin n) : Edit n → Option Nat
  | .put row => (row i).map Method.target
  | _ => none

/-- All targets a call could see between serialized operations,
including the native method before any update. -/
def alternatives (log : List (Edit n)) (i : Fin n) : List Nat :=
  native i :: log.filterMap (installed i)

private theorem seen (log : List (Edit n)) (i : Fin n) :
    (run native log).method i ∈ alternatives native log i := by
  rw [method_eq]
  have origin : ∀ edits : List (Edit n), ∀ row, newest edits = some row → Edit.put row ∈ edits := by
    intro edits
    induction edits with
    | nil => simp [newest]
    | cons edit tail ih =>
      cases edit <;> simp [newest]
      exact ih
  cases tag : newest log.reverse with
  | none => exact List.mem_cons_self ..
  | some row =>
    cases slot : row i with
    | none => simp [alternatives, slot]
    | some method =>
      have mem := List.mem_reverse.mp (origin _ row tag)
      apply List.mem_cons_of_mem
      exact List.mem_filterMap.mpr ⟨_, mem, by simp [installed, slot]⟩

/-- Exact even with repeated installs or a later deletion. An
earlier binding counts only because a prefix can stop at its write. -/
theorem alternatives_iff {log : List (Edit n)} {i : Fin n} {target : Nat} :
    target ∈ alternatives native log i ↔
      ∃ before after, log = before ++ after ∧ (run native before).method i = target := by
  constructor
  · intro hit
    rcases List.mem_cons.mp hit with rfl | member
    · exact ⟨[], log, rfl, rfl⟩
    obtain ⟨edit, mem, value⟩ := List.mem_filterMap.mp member
    obtain ⟨before, after, rfl⟩ := List.append_of_mem mem
    refine ⟨before ++ [edit], after, by simp, ?_⟩
    cases edit with
    | put row =>
      simp only [installed] at value
      simp [run, List.foldl_append, applyEdit, value]
    | _ => contradiction
  · rintro ⟨before, after, rfl, rfl⟩
    have hit := seen native before i
    simp only [alternatives, List.mem_cons, List.filterMap_append, List.mem_append] at hit ⊢
    exact hit.imp_right Or.inl

/-- Checking the old caller contract once against the installed
targets is equivalent to checking dispatch at every prefix, including
native fallback. No assumption about which prefix the caller sees. -/
theorem callers_iff {log : List (Edit n)} {i : Fin n}
    {old : Demand} {demand : Nat → Option Demand} :
    checkReplacement old demand (alternatives native log i) = true ↔
      ∀ arg : Argument, ∀ source, arg.accepts source old = true →
        ∀ before after, log = before ++ after →
          ∃ d, demand ((run native before).method i) = some d ∧ arg.accepts source d = true := by
  rw [replacement_iff]
  constructor
  · intro all arg source valid before after split
    exact (all arg source valid).2 _ ((alternatives_iff native).mpr ⟨before, after, split, rfl⟩)
  · intro all arg source valid
    refine ⟨by simp [alternatives], ?_⟩
    intro target member
    obtain ⟨before, after, split, rfl⟩ := (alternatives_iff native).mp member
    exact all arg source valid before after split

/-- A present row can bind no programs. Its dispatch matches an
empty map, but both lookup and enumeration still report a value. -/
theorem present_native (before : List (Edit n)) :
    let s := run native (before ++ [.put (fun _ => none)])
    s.method = native ∧ lookup s 0 = some (fun _ => 0) ∧ nextKey s none = some 0 := by
  simp [run, List.foldl_append, applyEdit, lookup, nextKey]
  rfl

-- A successful replacement clears the other method. Reinsertion
-- restores exactly the supplied ID, even if a later update fails.
example :
    let orig := fun i : Fin 2 => 10 + i.val
    let left : Row 2 := fun i => if i = 0 then some ⟨31, 20⟩ else none
    let right : Row 2 := fun i => if i = 1 then some ⟨32, 21⟩ else none
    let gone := run orig [.put left, .erase, .failed]
    let live := run orig [.put left, .erase, .put right, .failed]
    (lookup gone 0).isNone = true ∧ nextKey gone none = none ∧
    (lookup live 0).map (fun row => (row 0, row 1)) = some (0, 32) ∧
    (lookup live 1).isNone = true ∧ nextKey live (some 8) = some 0 ∧
    nextKey live (some 0) = none ∧ live.method 0 = 10 ∧ live.method 1 = 21 := by decide

end Replacement.EBPFOS.SafeCalls.B3.Operations
