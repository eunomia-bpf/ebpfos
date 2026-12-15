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

/-- Inputs and outcomes for one update. A missing value requests
deletion. A zero descriptor selects the native method. Resolution
is specific to the slot and the descriptor at the time of the call. -/
structure Attempt (n : Nat) where
  value : Option (Fin n → Nat)
  allocated : Bool
  readable : Fin n → Bool
  resolve : Fin n → Nat → Option Method
  codeReady : Bool

namespace Attempt

variable (a : Attempt n)

def fd (i : Fin n) : Nat := (a.value.map (fun f => f i)).getD 0

def binding (i : Fin n) : Option Method :=
  if a.fd i = 0 then none else a.resolve i (a.fd i)

/-- Even an unbound slot needs a successful native read. -/
def Valid (i : Fin n) : Prop :=
  a.readable i = true ∧ (a.fd i ≠ 0 → (a.resolve i (a.fd i)).isSome = true)

instance (i : Fin n) : Decidable (a.Valid i) := by unfold Valid; infer_instance

def Ready : Prop := a.allocated = true ∧ (∀ i, a.Valid i) ∧ a.codeReady = true

instance : Decidable a.Ready := by unfold Ready; infer_instance

/-- Stage method fields in private storage. A failed read or a
missing method stops the scan before it can publish a partial row. -/
def stage : List (Fin n) → Row n → Option (Row n)
  | [], row => some row
  | i :: rest, row =>
    if a.readable i && (a.fd i == 0 || (a.resolve i (a.fd i)).isSome) then
      stage rest (fun j => if j = i then a.binding i else row j)
    else none

private theorem stage_eq (slots : List (Fin n)) (row : Row n) :
    a.stage slots row =
      if ∀ i ∈ slots, a.Valid i then
        some (fun j => if j ∈ slots then a.binding j else row j)
      else none := by
  induction slots generalizing row with
  | nil => simp [stage]
  | cons i rest ih =>
    have step : (a.readable i && (a.fd i == 0 || (a.resolve i (a.fd i)).isSome)) = true ↔
        a.Valid i := by
      by_cases zero : a.fd i = 0 <;> simp [Valid, zero]
    rw [stage, ih]
    simp only [step, List.forall_mem_cons]
    by_cases hi : a.Valid i
    · simp only [hi, true_and, if_true]
      split
      · congr 1
        funext j
        by_cases same : j = i <;> simp [List.mem_cons, same]
      · rfl
    · simp [hi]

def commit : Edit n :=
  if a.allocated then
    match a.stage (List.finRange n) (fun _ => none) with
    | none => .failed
    | some row =>
      if a.codeReady then
        if a.value.isSome then .put row else .erase
      else .failed
  else .failed

theorem commit_eq :
    a.commit = if a.Ready then
      (if a.value.isSome then .put a.binding else .erase)
    else .failed := by
  rw [commit, stage_eq]
  have all (i : Fin n) : i ∈ List.finRange n := by
    exact List.mem_iff_getElem.mpr ⟨i.val, by simp, by simp⟩
  simp only [all, forall_const, if_true, Ready]
  by_cases allocated : a.allocated = true <;> by_cases slots : ∀ i, a.Valid i <;>
    by_cases code : a.codeReady = true <;> simp [allocated, slots, code]

/-- A failed attempt can be dropped anywhere in the history. This
also covers a failed deletion, which must retain the existing row. -/
theorem failure (bad : ¬a.Ready) (before after : List (Edit n)) :
    run native (before ++ a.commit :: after) = run native (before ++ after) := by
  simp [commit_eq, bad, run, List.foldl_append, applyEdit]

private theorem installed_iff (i : Fin n) (target : Nat) :
    installed i a.commit = some target ↔
      a.Ready ∧ a.fd i ≠ 0 ∧
        ∃ m, a.resolve i (a.fd i) = some m ∧ m.target = target := by
  rw [commit_eq]
  by_cases ready : a.Ready
  · rw [if_pos ready]
    cases val : a.value with
    | none => simp [fd, val, installed]
    | some f =>
      by_cases zero : a.fd i = 0
      · simp [installed, binding, zero]
      · simp [installed, binding, zero, ready]
  · simp [ready, installed]

end Attempt

/-- Dispatch at a prefix can see only the native method or the
result of a fully successful attempt. A method resolved before a
later field failed contributes no target. -/
theorem attempt_targets_iff (attempts : List (Attempt n)) (i : Fin n) (target : Nat) :
    (∃ before after, attempts = before ++ after ∧
      (run native (before.map Attempt.commit)).method i = target) ↔
    native i = target ∨ ∃ a ∈ attempts, a.Ready ∧ a.fd i ≠ 0 ∧
      ∃ m, a.resolve i (a.fd i) = some m ∧ m.target = target := by
  have reachable : target ∈ alternatives native (attempts.map Attempt.commit) i ↔
      ∃ before after, attempts = before ++ after ∧
        (run native (before.map Attempt.commit)).method i = target := by
    rw [alternatives_iff]
    constructor
    · rintro ⟨_, _, split, hit⟩
      obtain ⟨before, after, eq, rfl, rfl⟩ := List.map_eq_append_iff.mp split
      exact ⟨before, after, eq, hit⟩
    · rintro ⟨before, after, rfl, hit⟩
      exact ⟨_, _, List.map_append, hit⟩
  rw [← reachable, alternatives, List.mem_cons, eq_comm, List.mem_filterMap]
  apply or_congr Iff.rfl
  constructor
  · rintro ⟨edit, member, value⟩
    obtain ⟨a, belongs, rfl⟩ := List.mem_map.mp member
    exact ⟨a, belongs, (a.installed_iff i target).mp value⟩
  · rintro ⟨a, member, valid⟩
    exact ⟨_, List.mem_map.mpr ⟨a, member, rfl⟩, (a.installed_iff i target).mpr valid⟩

/-- The caller starts observing a slot in an already populated map.
Index zero is the current binding. Every subsequent edit occupies one
position, including failed requests and repeated installations. -/
def dispatchTrace (i : Fin n) (start : Snapshot n) : List (Edit n) → List Nat
  | [] => [start.method i]
  | e :: rest => start.method i :: dispatchTrace i (applyEdit native start e) rest

theorem trace_at (i : Fin n) (start : Snapshot n) (edits : List (Edit n)) (k : Nat) :
    (dispatchTrace native i start edits)[k]? =
      if k ≤ edits.length then
        some (((edits.take k).foldl (applyEdit native) start).method i)
      else none := by
  induction edits generalizing start k with
  | nil => cases k <;> simp [dispatchTrace]
  | cons e rest ih =>
    cases k with
    | zero => simp [dispatchTrace]
    | succ k => simp [dispatchTrace, ih]

theorem trace_member {i : Fin n} {prior edits : List (Edit n)} {target : Nat} :
    target ∈ dispatchTrace native i (run native prior) edits ↔
      ∃ k ≤ edits.length, (run native (prior ++ edits.take k)).method i = target := by
  rw [List.mem_iff_getElem?]
  apply exists_congr
  intro k
  rw [trace_at]
  simp [run, List.foldl_append]

open ContextTyping

/-- Every arm is justified by an observation time, and every time
has an arm with the same argument and continuation. Neither a retired
target nor an absent native fallback is required by the check. -/
theorem trace_arms_iff {p : Program} {b : Boundary} {args : Nat → Option Argument}
    {arg : Argument} {resume : Nat} {arms : List Nat}
    (i : Fin n) (prior edits : List (Edit n)) :
    checkDispatch p b args arg resume arms
        (dispatchTrace native i (run native prior) edits) = true ↔
      (∀ pc ∈ arms, ∃ k ≤ edits.length, Arm p b args arg resume pc
        ((run native (prior ++ edits.take k)).method i)) ∧
      ∀ k ≤ edits.length, ∃ pc ∈ arms, Arm p b args arg resume pc
        ((run native (prior ++ edits.take k)).method i) := by
  rw [dispatch_iff]
  constructor
  · rintro ⟨_, sound, complete⟩
    constructor
    · intro pc arm
      obtain ⟨target, mem, found⟩ := sound pc arm
      obtain ⟨k, le, rfl⟩ := (trace_member native).mp mem
      exact ⟨k, le, found⟩
    · intro k le
      exact complete _ ((trace_member native).mpr ⟨k, le, rfl⟩)
  · rintro ⟨sound, complete⟩
    refine ⟨by cases edits <;> simp [dispatchTrace], ?_, ?_⟩
    · intro pc arm
      obtain ⟨k, le, found⟩ := sound pc arm
      exact ⟨_, (trace_member native).mpr ⟨k, le, rfl⟩, found⟩
    · intro target mem
      obtain ⟨k, le, rfl⟩ := (trace_member native).mp mem
      exact complete k le

variable {p : Program} {b : Boundary} {args : Nat → Option Argument}
  {resume : Nat} {arms : List Nat} {demand : Nat → Option Demand}
  {s : Span} {i : Fin n} {prior edits : List (Edit n)}

/-- A rejected span has a witness at an actual edit count. Even a
method removed before the last observation can explain the refusal. -/
theorem trace_rejected_iff (ordered : s.lo ≤ s.hi)
    (slot : checkDispatch p b args (.span s) resume arms
      (dispatchTrace native i (run native prior) edits) = true) :
    (¬ ∃ d, slotDemand demand (dispatchTrace native i (run native prior) edits) = some d ∧
      s.accepts d = true) ↔
      ∃ k ≤ edits.length,
        let target := (run native (prior ++ edits.take k)).method i
        demand target = none ∨ ∃ d, demand target = some d ∧
          (¬ Meets s.buffer s.lo d ∨ ¬ Meets s.buffer s.hi d) := by
  rw [rejected_slot_iff ordered slot]
  constructor
  · rintro ⟨id, mem, _, _, _, reason⟩
    obtain ⟨k, le, rfl⟩ := (trace_member native).mp mem
    exact ⟨k, le, reason⟩
  · rintro ⟨k, le, reason⟩
    obtain ⟨pc, edge, arm⟩ := ((trace_arms_iff native i prior edits).mp slot).2 k le
    exact ⟨_, (trace_member native).mpr ⟨k, le, rfl⟩, pc, edge, arm, reason⟩

/-- At a reached branch in a fixed checked program, every observed
method has an admitted indirect arm. The terminal demand holds for
the whole span even if more map updates follow the observation. -/
theorem reached_dispatch {m u : Machine}
    {effects : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop}
    (checked : check p = true) (safe : Admitted p b) (here : Located p b m.pc m.stack)
    (sites : checkCalls p demand args = true)
    (exec : ContextTyping.Execution (ContextTyping.Step p effects) m u)
    {node : Node} (found : p.nodes[u.pc]? = some node) (branch : node.action = .branch arms)
    (slot : checkDispatch p b args (.span s) resume arms
      (dispatchTrace native i (run native prior) edits) = true)
    {k last : Nat} (time : k ≤ edits.length)
    (path : Relays p args ((run native (prior ++ edits.take k)).method i) last) :
    let target := (run native (prior ++ edits.take k)).method i
    b.member target ≠ some .trusted ∧
      ∃ pc ∈ arms, Arm p b args (.span s) resume pc target ∧
        ∃ f final, p.functions[target]? = some f ∧ Target p b pc target f ∧
          demand last = some final ∧ s.lo ≤ s.hi ∧
          ∀ len, s.lo ≤ len → len ≤ s.hi → Meets s.buffer len final := by
  have mem : (run native (prior ++ edits.take k)).method i ∈
      dispatchTrace native i (run native prior) edits :=
    (trace_member native).mpr ⟨k, time, rfl⟩
  obtain ⟨pc, edge, arm, f, final, fn, allowed, rest⟩ :=
    reached_method checked safe here sites exec found branch slot mem path
  refine ⟨?_, pc, edge, arm, f, final, fn, allowed, rest⟩
  unfold Target at allowed
  split at allowed <;> simp [allowed.1]

-- The caller arrives after a replacement. A failed write leaves the
-- new binding in place. Only deletion brings back the native method.
example :
    let orig := fun _ : Fin 1 => 10
    let start := run orig [.put (fun _ => some ⟨31, 20⟩), .put (fun _ => some ⟨32, 21⟩)]
    dispatchTrace orig 0 start [.failed, .erase, .put (fun _ => some ⟨33, 22⟩)] =
      [21, 21, 10, 22] := by decide

/-- A present row can bind no programs. Its dispatch matches an
empty map, but both lookup and enumeration still report a value. -/
theorem present_native (before : List (Edit n)) :
    let s := run native (before ++ [.put (fun _ => none)])
    s.method = native ∧ lookup s 0 = some (fun _ => 0) ∧ nextKey s none = some 0 := by
  simp [run, List.foldl_append, applyEdit, lookup, nextKey]
  rfl

-- The first slot resolves, but the second descriptor is invalid.
-- Deletion also fails if a native field cannot be read.
example :
    let orig := fun i : Fin 2 => 10 + i.val
    let first : Attempt 2 := ⟨some (fun i => if i = 0 then 1 else 0), true,
      fun _ => true, fun _ fd => if fd = 1 then some ⟨31, 20⟩ else none, true⟩
    let second := { first with
      value := some (fun i => i.val + 1)
      resolve := fun _ fd => if fd = 1 then some ⟨32, 21⟩ else none }
    let erase := { first with value := none, readable := fun i => i == 0 }
    let log := [first.commit, second.commit, erase.commit]
    (lookup (run orig log) 0).map (fun row => row 0) = some 31 ∧
    alternatives orig log 0 = [10, 20] := by decide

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
