import Instances.EBPFOS.SafeFrames

/-! B1 on the resolved call graph of a fixed component. Each possible
target has its own call node, as in SafeCalls. Resident contracts and explicit
blocking operations seed the analysis independently of local declarations. -/
namespace Replacement.EBPFOS.SafeCalls

open ContextTyping

/-- A finite path to a blocking kernel target or an explicit blocking operation. -/
inductive Blocks (p : Program) (b : Boundary) : Nat → Prop
  | resident {id c} : b.member id = none → b.resident id = some c →
      c.blocking = true → Blocks p b id
  | sleep {n next} : n ∈ p.nodes → n.action = .primitive .sleep next → Blocks p b n.owner
  | mutex {n token next} : n ∈ p.nodes → n.action = .primitive (.acquire token) next →
      resourceIs p.resources token .mutex = true → Blocks p b n.owner
  | caller {n target resume} : n ∈ p.nodes → n.action = .call target resume →
      Blocks p b target → Blocks p b n.owner

namespace B1

variable {p : Program} {b : Boundary}

private def marked (b : Boundary) (seen : List Nat) (id : Nat) : Bool :=
  seen.contains id || ((b.member id).isNone && (b.resident id).any (·.blocking))

private def hits (b : Boundary) (seen : List Nat) (n : Node) : Bool :=
  match n.action with
  | .call target _ => marked b seen target
  | _ => false

/-- Consume every edge whose target is marked. Each productive round
removes at least one node, including when a leaf has multiple callers. -/
private def propagate (b : Boundary) : Nat → List Node → List Nat → List Nat
  | 0, _, seen => seen
  | fuel + 1, pending, seen =>
    let rest := pending.filter (fun n => !hits b seen n)
    if rest.length < pending.length then
      propagate b fuel rest (((pending.filter (hits b seen)).map Node.owner) ++ seen)
    else seen

/-- The same two primitive cases that require permission to sleep in
the context machine. The resource table determines the lock kind. -/
private def primitiveBlocks (p : Program) : Action → Bool
  | .primitive .sleep _ => true
  | .primitive (.acquire token) _ => resourceIs p.resources token .mutex
  | _ => false

private def seeds (p : Program) : List Nat :=
  (p.nodes.filter fun n => primitiveBlocks p n.action).map Node.owner

private theorem seeds_sound : ∀ i ∈ seeds p, Blocks p b i := by
  intro i hit
  obtain ⟨n, member, rfl⟩ := List.mem_map.mp hit
  obtain ⟨present, op⟩ := List.mem_filter.mp member
  unfold primitiveBlocks at op
  split at op
  · exact .sleep present (by assumption)
  · exact .mutex present (by assumption) op
  · contradiction

/-- Local marks from a full propagation with the fixed resident boundary. -/
def initial (p : Program) (b : Boundary) : List Nat :=
  propagate b p.nodes.length p.nodes (seeds p)

def blocking (p : Program) (b : Boundary) : Nat → Bool :=
  marked b (initial p b)

private theorem marked_sound {seen : List Nat} {id}
    (sound : ∀ i ∈ seen, Blocks p b i) (h : marked b seen id = true) : Blocks p b id := by
  simp [marked] at h
  rcases h with known | ⟨outside, hit⟩
  · exact sound _ known
  · cases found : b.resident id with
    | none => simp [found] at hit
    | some c => exact .resident outside found (by simpa [found] using hit)

private theorem propagate_sound {fuel : Nat} {pending : List Node} {seen : List Nat}
    (nodes : pending ⊆ p.nodes) (sound : ∀ i ∈ seen, Blocks p b i) :
    ∀ i ∈ propagate b fuel pending seen, Blocks p b i := by
  induction fuel generalizing pending seen with
  | zero => exact sound
  | succ fuel ih =>
    rw [propagate]
    split
    · apply ih (fun _ h => nodes (List.mem_filter.mp h).1)
      intro i member
      rcases List.mem_append.mp member with fresh | old
      · obtain ⟨n, edge, rfl⟩ := List.mem_map.mp fresh
        obtain ⟨present, hit⟩ := List.mem_filter.mp edge
        unfold hits at hit
        split at hit
        · exact .caller (nodes present) (by assumption) (marked_sound sound hit)
        · contradiction
      · exact sound _ old
    · exact sound

/-- All initial marks survive and every pending edge is closed under the
final marks. No ordering or acyclicity premise is needed. -/
private theorem propagate_closed (b : Boundary) (fuel : Nat) (pending : List Node)
    (seen : List Nat) (bound : pending.length ≤ fuel) :
    let result := propagate b fuel pending seen
    seen ⊆ result ∧ ∀ n ∈ pending, hits b result n = true → n.owner ∈ result := by
  induction fuel generalizing pending seen with
  | zero =>
    have empty : pending = [] := List.length_eq_zero_iff.mp (by omega)
    simp [empty, propagate]
  | succ fuel ih =>
    rw [propagate]
    let rest := pending.filter (fun n => !hits b seen n)
    let fresh := (pending.filter (hits b seen)).map Node.owner
    by_cases shorter : rest.length < pending.length
    · rw [if_pos shorter]
      obtain ⟨keep, closed⟩ := ih rest (fresh ++ seen) (by omega)
      refine ⟨fun _ h => keep (List.mem_append_right _ h), ?_⟩
      intro n member hit
      by_cases old : hits b seen n = true
      · exact keep (List.mem_append_left _ (List.mem_map.mpr
          ⟨n, List.mem_filter.mpr ⟨member, old⟩, rfl⟩))
      · exact closed n (List.mem_filter.mpr ⟨member, by simp [old]⟩) hit
    · rw [if_neg shorter]
      have le : rest.length ≤ pending.length := List.length_filter_le _ _
      have all := List.length_filter_eq_length_iff.mp
        (show rest.length = pending.length by omega)
      refine ⟨List.Subset.refl _, ?_⟩
      intro n member hit
      have miss := all n member
      simp [hit] at miss

/-- Exactly the least backwards closure of both kinds of blocking facts. -/
theorem blocking_iff {id} : blocking p b id = true ↔ Blocks p b id := by
  constructor
  · exact marked_sound (propagate_sound (List.Subset.refl _) seeds_sound)
  · intro path
    obtain ⟨keep, closed⟩ :=
      propagate_closed b p.nodes.length p.nodes (seeds p) (Nat.le_refl _)
    induction path with
    | resident outside found blocks => simp [blocking, marked, outside, found, blocks]
    | sleep member action =>
      have known := keep (List.mem_map.mpr
        ⟨_, List.mem_filter.mpr ⟨member, by simp [primitiveBlocks, action]⟩, rfl⟩)
      simp [blocking, initial, marked, known]
    | mutex member action mutex =>
      have known := keep (List.mem_map.mpr
        ⟨_, List.mem_filter.mpr ⟨member, by simp [primitiveBlocks, action, mutex]⟩, rfl⟩)
      simp [blocking, initial, marked, known]
    | caller member action _ ih =>
      have known := closed _ member (by simpa [hits, action] using ih)
      simp [blocking, initial, marked, known]

namespace Incremental

/-- Only resolved caller-target pairs affect propagation. A change to
a continuation or call context still needs a fresh site check below. -/
private def edges (p : Program) : List (Nat × Nat) :=
  p.nodes.filterMap fun n =>
    match n.action with
    | .call target _ => some (n.owner, target)
    | _ => none

private theorem edge_iff {owner target : Nat} :
    (owner, target) ∈ edges p ↔
      ∃ n ∈ p.nodes, n.owner = owner ∧ ∃ resume, n.action = .call target resume := by
  rw [edges, List.mem_filterMap]
  constructor
  · rintro ⟨n, member, hit⟩
    split at hit
    · obtain ⟨same, rfl⟩ := Prod.mk.inj (Option.some.inj hit)
      exact ⟨n, member, same, _, by assumption⟩
    · contradiction
  · rintro ⟨n, member, rfl, resume, call⟩
    exact ⟨n, member, by rw [call]⟩

private def removed (p q : Program) : List Nat :=
  let keptSeeds := seeds q
  let keptEdges := edges q
  ((seeds p).filter fun i => decide (i ∉ keptSeeds)) ++
    ((edges p).filter fun e => decide (e ∉ keptEdges)).map Prod.fst

/-- A resident blocker alone is not a change. The invalidation walk
uses no resident marks. -/
private def emptyBoundary : Boundary :=
  ⟨fun _ => none, fun _ => none, fun _ => false⟩

/-- Walk backwards in the replacement from owners with an added or
deleted blocking seed or call edge. The resident boundary stays fixed. -/
def affected (p q : Program) : List Nat :=
  propagate emptyBoundary q.nodes.length q.nodes (removed p q ++ removed q p)

variable {q : Program} {i j : Nat}

private theorem callers (edge : (i, j) ∈ edges q) (hit : j ∈ affected p q) :
    i ∈ affected p q := by
  obtain ⟨n, member, rfl, resume, act⟩ := edge_iff.mp edge
  apply (propagate_closed emptyBoundary q.nodes.length q.nodes
    (removed p q ++ removed q p) (Nat.le_refl _)).2 n member
  simpa [hits, act, marked, emptyBoundary, affected] using hit

private theorem changes (p q : Program) :
    removed p q ++ removed q p ⊆ affected p q :=
  (propagate_closed emptyBoundary q.nodes.length q.nodes _ (Nat.le_refl _)).1

private theorem keep_seed {src dst : Program} {a : Nat}
    (outside : a ∉ removed src dst) (hit : a ∈ seeds src) : a ∈ seeds dst := by
  apply Classical.byContradiction
  intro lost
  exact outside (List.mem_append.mpr (.inl (List.mem_filter.mpr ⟨hit, decide_eq_true lost⟩)))

private theorem keep_edge {src dst : Program} {a t : Nat}
    (outside : a ∉ removed src dst) (edge : (a, t) ∈ edges src) :
    (a, t) ∈ edges dst := by
  apply Classical.byContradiction
  intro lost
  exact outside (List.mem_append.mpr (.inr (List.mem_map.mpr
    ⟨_, List.mem_filter.mpr ⟨edge, decide_eq_true lost⟩, rfl⟩)))

private theorem transfer {src dst : Program} {dirty : List Nat}
    (gone : removed src dst ⊆ dirty)
    (back : ∀ {a t}, (a, t) ∈ edges src → (a, t) ∈ edges dst → t ∈ dirty → a ∈ dirty)
    (path : Blocks src b i) (stable : i ∉ dirty) : Blocks dst b i := by
  have keep {a} (hit : a ∈ seeds src) (ok : a ∉ dirty) : Blocks dst b a := by
    exact seeds_sound _ (keep_seed (fun h => ok (gone h)) hit)
  induction path with
  | resident outside found blocks => exact .resident outside found blocks
  | sleep member act =>
    exact keep (List.mem_map.mpr ⟨_, List.mem_filter.mpr
      ⟨member, by simp [primitiveBlocks, act]⟩, rfl⟩) stable
  | mutex member act kind =>
    exact keep (List.mem_map.mpr ⟨_, List.mem_filter.mpr
      ⟨member, by simp [primitiveBlocks, act, kind]⟩, rfl⟩) stable
  | @caller n target resume member act _ ih =>
    have edge : (n.owner, target) ∈ edges src :=
      edge_iff.mpr ⟨_, member, rfl, _, act⟩
    have kept : (n.owner, target) ∈ edges dst :=
      keep_edge (fun h => stable (gone h)) edge
    have same := ih (fun hit => stable (back edge kept hit))
    obtain ⟨node, present, owner, _, action⟩ := edge_iff.mp kept
    rw [← owner]
    exact .caller present action same

/-- Outside the reverse closure, additions and deletions preserve
blocking in both directions, even when a removed edge broke a cycle. -/
theorem unchanged (stable : i ∉ affected p q) :
    blocking p b i = blocking q b i := by
  rw [Bool.eq_iff_iff, blocking_iff, blocking_iff]
  exact ⟨fun path => transfer (fun _ h => changes p q (List.mem_append.mpr (.inl h)))
      (fun _ edge => callers edge) path stable,
    fun path => transfer (fun _ h => changes p q (List.mem_append.mpr (.inr h)))
      (fun edge _ => callers edge) path stable⟩

/-- Cache the local marks, keeping resident lookups separate. A valid
cache can come from a full pass or a previous successful refresh. -/
def Valid (p : Program) (b : Boundary) (cache : List Nat) : Prop :=
  marked b cache = blocking p b

theorem valid_initial (p : Program) (b : Boundary) : Valid p b (initial p b) := rfl

private def restart (q : Program) (dirty cache : List Nat) : List Nat :=
  (seeds q).filter (fun i => decide (i ∈ dirty)) ++
    cache.filter (fun i => decide (i ∉ dirty))

/-- Drop all affected marks before propagation. Retaining even one
old mark in a disconnected cycle could keep the entire cycle marked. -/
def refresh (p q : Program) (b : Boundary) (cache : List Nat) : List Nat :=
  let dirty := affected p q
  let pending := q.nodes.filter fun n => decide (n.owner ∈ dirty)
  propagate b pending.length pending (restart q dirty cache)

variable {cache : List Nat}

/-- The new cache answers every query exactly as a fresh closure.
This invariant composes across arbitrarily many replacements. -/
theorem valid_refresh (valid : Valid p b cache) : Valid q b (refresh p q b cache) := by
  let dirty := affected p q
  let pending := q.nodes.filter fun n => decide (n.owner ∈ dirty)
  let start := restart q dirty cache
  let result := propagate b pending.length pending start
  have stable {a : Nat} (ok : a ∉ dirty) : marked b cache a = blocking q b a :=
    (congrFun valid a).trans (unchanged ok)
  have sound : ∀ a ∈ start, Blocks q b a := by
    intro a h
    rcases List.mem_append.mp h with fresh | reused
    · exact seeds_sound _ (List.mem_filter.mp fresh).1
    · obtain ⟨old, outside⟩ := List.mem_filter.mp reused
      rw [← blocking_iff, ← stable (of_decide_eq_true outside)]
      simp [marked, old]
  obtain ⟨keep, closed⟩ := propagate_closed b pending.length pending start (Nat.le_refl _)
  have retained {a : Nat} (ok : a ∉ dirty) (path : Blocks q b a) :
      marked b result a = true := by
    have cached := (stable ok).trans (blocking_iff.mpr path)
    simp only [marked, Bool.or_eq_true, List.contains_iff_mem] at cached ⊢
    exact cached.imp_left fun h => keep (List.mem_append.mpr
      (.inr (List.mem_filter.mpr ⟨h, decide_eq_true ok⟩)))
  have seed {a : Nat} (h : a ∈ seeds q) : marked b result a = true := by
    by_cases hit : a ∈ dirty
    · have mem : a ∈ result := keep (List.mem_append.mpr
        (.inl (List.mem_filter.mpr ⟨h, decide_eq_true hit⟩)))
      simp [marked, mem]
    · exact retained hit (seeds_sound _ h)
  change marked b result = blocking q b
  funext a
  rw [Bool.eq_iff_iff, blocking_iff]
  constructor
  · exact marked_sound (propagate_sound (fun _ h => (List.mem_filter.mp h).1) sound)
  · intro path
    induction path with
    | resident outside found blocks => simp [marked, outside, found, blocks]
    | sleep member act =>
      exact seed (List.mem_map.mpr ⟨_, List.mem_filter.mpr
        ⟨member, by simp [primitiveBlocks, act]⟩, rfl⟩)
    | mutex member act kind =>
      exact seed (List.mem_map.mpr ⟨_, List.mem_filter.mpr
        ⟨member, by simp [primitiveBlocks, act, kind]⟩, rfl⟩)
    | @caller n target resume member act path ih =>
      by_cases hit : n.owner ∈ dirty
      · have mem : n.owner ∈ result := closed n
          (List.mem_filter.mpr ⟨member, decide_eq_true hit⟩) (by simpa [hits, act] using ih)
        simp [marked, mem]
      · exact retained hit (.caller member act path)

/-- A mark must have a local cause or an edge to a target already
justified by the tail or by the resident boundary. A cycle without a
blocking exit cannot justify its own marks. -/
private def supports (p : Program) (b : Boundary) (tail : List Nat) (i : Nat) : Bool :=
  (seeds p).contains i ||
    (edges p).any fun e => decide (e.1 = i) && marked b tail e.2

private def ordered (p : Program) (b : Boundary) : List Nat → Bool
  | [] => true
  | i :: rest => supports p b rest i && ordered p b rest

private theorem supports_iff :
    supports p b cache i = true ↔ i ∈ seeds p ∨
      ∃ t, (i, t) ∈ edges p ∧ marked b cache t = true := by
  simp only [supports, Bool.or_eq_true, List.contains_iff_mem, List.any_eq_true,
    Bool.and_eq_true, decide_eq_true_eq]
  apply or_congr_right
  constructor
  · rintro ⟨⟨a, t⟩, edge, eq, hit⟩
    change a = i at eq
    subst a
    exact ⟨t, edge, hit⟩
  · rintro ⟨t, edge, hit⟩
    exact ⟨(i, t), edge, rfl, hit⟩

private theorem ordered_sound (ok : ordered p b cache = true) :
    ∀ a ∈ cache, Blocks p b a := by
  induction cache with
  | nil => simp
  | cons a rest ih =>
    obtain ⟨head, tail⟩ := Bool.and_eq_true_iff.mp ok
    have prior := ih tail
    rw [List.forall_mem_cons]
    refine ⟨?_, prior⟩
    rcases supports_iff.mp head with seed | ⟨t, edge, hit⟩
    · exact seeds_sound _ seed
    · obtain ⟨n, member, rfl, _, act⟩ := edge_iff.mp edge
      exact .caller member act (marked_sound prior hit)

/-- Check both directions against the supplied graph. Support excludes
invented marks. Closure catches omitted primitives and callers. -/
def certify (p : Program) (b : Boundary) (cache : List Nat) : Bool :=
  ordered p b cache && (seeds p).all (marked b cache) &&
    (edges p).all fun e => !marked b cache e.2 || marked b cache e.1

private theorem certify_iff :
    certify p b cache = true ↔ ordered p b cache = true ∧ Valid p b cache := by
  simp only [certify, Bool.and_eq_true, List.all_eq_true]
  constructor
  · rintro ⟨⟨order, seed⟩, closed⟩
    refine ⟨order, ?_⟩
    change marked b cache = blocking p b
    funext a
    rw [Bool.eq_iff_iff, blocking_iff]
    constructor
    · exact marked_sound (ordered_sound order)
    · intro path
      induction path with
      | resident outside found blocks => simp [marked, outside, found, blocks]
      | sleep member act =>
        exact seed _ (List.mem_map.mpr ⟨_, List.mem_filter.mpr
          ⟨member, by simp [primitiveBlocks, act]⟩, rfl⟩)
      | mutex member act kind =>
        exact seed _ (List.mem_map.mpr ⟨_, List.mem_filter.mpr
          ⟨member, by simp [primitiveBlocks, act, kind]⟩, rfl⟩)
      | @caller n target resume member act _ ih =>
        have edge : (n.owner, target) ∈ edges p := edge_iff.mpr ⟨_, member, rfl, _, act⟩
        simpa [ih] using closed _ edge
  · rintro ⟨order, valid⟩
    unfold Valid at valid
    rw [valid]
    refine ⟨⟨order, fun a h => blocking_iff.mpr (seeds_sound a h)⟩, ?_⟩
    rintro ⟨a, t⟩ edge
    obtain ⟨n, member, rfl, _, act⟩ := edge_iff.mp edge
    by_cases hit : blocking p b t = true
    · have owner := blocking_iff.mpr (Blocks.caller member act (blocking_iff.mp hit))
      simp [owner]
    · simp [hit]

theorem certified (ok : certify p b cache = true) : Valid p b cache :=
  (certify_iff.mp ok).2

private theorem prepend {fresh : List Nat} (ok : ordered p b cache = true)
    (all : ∀ i ∈ fresh, supports p b cache i = true) :
    ordered p b (fresh ++ cache) = true := by
  induction fresh with
  | nil => exact ok
  | cons a rest ih =>
    rw [List.forall_mem_cons] at all
    refine Bool.and_eq_true_iff.mpr ⟨supports_iff.mpr ?_, ih all.2⟩
    rcases supports_iff.mp all.1 with seed | ⟨t, edge, hit⟩
    · exact .inl seed
    · refine .inr ⟨t, edge, ?_⟩
      simp only [marked, Bool.or_eq_true, List.contains_iff_mem] at hit ⊢
      exact hit.imp_left (List.mem_append_right _)

private theorem ordered_propagate {fuel : Nat} {pending : List Node}
    (sub : pending ⊆ p.nodes) (ok : ordered p b cache = true) :
    ordered p b (propagate b fuel pending cache) = true := by
  induction fuel generalizing pending cache with
  | zero => exact ok
  | succ fuel ih =>
    rw [propagate]
    split
    · apply ih (fun _ h => sub (List.mem_filter.mp h).1)
      apply prepend ok
      intro i h
      obtain ⟨n, member, rfl⟩ := List.mem_map.mp h
      obtain ⟨node, hit⟩ := List.mem_filter.mp member
      unfold hits at hit
      split at hit
      · exact supports_iff.mpr (.inr ⟨_, edge_iff.mpr ⟨n, sub node, rfl, _, by assumption⟩, hit⟩)
      · contradiction
    · exact ok

/-- Full propagation puts callers before the targets that justified
them, so a fresh result always supplies its own certificate. -/
theorem certify_initial (p : Program) (b : Boundary) :
    certify p b (initial p b) = true := by
  refine certify_iff.mpr ⟨ordered_propagate (List.Subset.refl _) ?_, valid_initial p b⟩
  simpa using prepend (p := p) (b := b) (cache := []) (fresh := seeds p) rfl
    (fun _ h => supports_iff.mpr (.inl h))

private theorem kept_order (ok : ordered p b cache = true) :
    ordered q b (cache.filter fun i => decide (i ∉ affected p q)) = true := by
  induction cache with
  | nil => rfl
  | cons a rest ih =>
    obtain ⟨head, tail⟩ := Bool.and_eq_true_iff.mp ok
    rw [List.filter_cons]
    split
    · rename_i kept
      have stable := of_decide_eq_true kept
      have outside (h : a ∈ removed p q) : False :=
        stable (changes p q (List.mem_append.mpr (.inl h)))
      refine Bool.and_eq_true_iff.mpr ⟨supports_iff.mpr ?_, ih tail⟩
      rcases supports_iff.mp head with seed | ⟨t, edge, hit⟩
      · exact .inl (keep_seed outside seed)
      · have next := keep_edge outside edge
        refine .inr ⟨t, next, ?_⟩
        simp only [marked, Bool.or_eq_true, List.contains_iff_mem] at hit ⊢
        exact hit.imp_left fun h => List.mem_filter.mpr
          ⟨h, decide_eq_true (fun bad => stable (callers next bad))⟩
    · exact ih tail

/-- Filtering retains each surviving witness edge and its supporting
tail. Fresh propagation then restores the certificate for the next update. -/
theorem certify_refresh (ok : certify p b cache = true) :
    certify q b (refresh p q b cache) = true := by
  refine certify_iff.mpr ⟨?_, valid_refresh (certified ok)⟩
  unfold refresh
  apply ordered_propagate (fun _ h => (List.mem_filter.mp h).1)
  apply prepend (kept_order (certify_iff.mp ok).1)
  exact fun _ h => supports_iff.mpr (.inl (List.mem_filter.mp h).1)

end Incremental

private def checkSites (p : Program) (b : Boundary) (blocks : Nat → Bool) : Bool :=
  p.nodes.all fun n =>
    match b.member n.owner, n.action with
    | some .verified, .call target _ => !blocks target || sleepAllowed p.resources n.before
    | _, _ => true

/-- Check each verified call in its own context, including calls to
independently checked local bodies. -/
def checkCalls (p : Program) (b : Boundary) : Bool :=
  checkSites p b (blocking p b)

/-- The closure can be reused but the calling contexts can change
independently. Always check the new sites against the refreshed marks. -/
def Incremental.recheck (p q : Program) (b : Boundary) (cache : List Nat) : Bool :=
  checkSites q b (marked b (Incremental.refresh p q b cache))

theorem Incremental.recheck_eq {q : Program} {cache : List Nat}
    (valid : Incremental.Valid p b cache) :
    Incremental.recheck p q b cache = checkCalls q b :=
  congrArg (checkSites q b) (Incremental.valid_refresh valid)

namespace Incremental

/-- An untrusted list may supply an ordered cache for the previous
snapshot. If it fails validation, start over on the replacement. -/
def fromHint (p q : Program) (b : Boundary) (hint : List Nat) : List Nat :=
  if certify p b hint then refresh p q b hint else initial q b

theorem certify_fromHint (p q : Program) (b : Boundary) (hint : List Nat) :
    certify q b (fromHint p q b hint) = true := by
  unfold fromHint
  split
  · exact certify_refresh (by assumption)
  · exact certify_initial q b

def checkHint (p q : Program) (b : Boundary) (hint : List Nat) : Bool :=
  checkSites q b (marked b (fromHint p q b hint))

/-- Arbitrary hints, including stale caches from other graphs, cannot
change the decision at any call site in the replacement. -/
theorem checkHint_eq (p q : Program) (b : Boundary) (hint : List Nat) :
    checkHint p q b hint = checkCalls q b :=
  congrArg (checkSites q b) (certified (certify_fromHint p q b hint))

end Incremental

theorem call_allowed (ok : checkCalls p b = true) {n : Node} {target resume}
    (member : n ∈ p.nodes) (verified : b.member n.owner = some .verified)
    (call : n.action = .call target resume) (path : Blocks p b target) :
    sleepAllowed p.resources n.before = true := by
  unfold checkCalls checkSites at ok
  have site := List.all_eq_true.mp ok n member
  simpa [verified, call, blocking_iff.mpr path] using site

namespace Compatibility

/-- Vary only the resident contracts. Both graphs use the same resolved
indices for resident functions. The other admission checks are separate. -/
abbrev Table := Nat → Option Contract

def run (p : Program) (b : Boundary) (rows : Table) : Bool :=
  checkCalls p {b with resident := rows}

private def blocker : Contract := ⟨false, false, false, false, true⟩

/-- A trial marks either no resident or just one. No permission or ABI
fact is inferred from this synthetic contract. -/
def trial (id : Option Nat) : Table := fun i =>
  if id = some i then some blocker else none

private def trials (p : Program) : List (Option Nat) :=
  none :: (Incremental.edges p).map (fun e => some e.2)

private theorem tested {n : Node} {t j} (mem : n ∈ p.nodes) (act : n.action = .call t j) :
    some t ∈ trials p :=
  List.mem_cons_of_mem _ (List.mem_map.mpr
    ⟨(n.owner, t), Incremental.edge_iff.mpr ⟨n, mem, rfl, j, act⟩, rfl⟩)

private def Included (small rows : Table) : Prop :=
  ∀ i c, small i = some c → c.blocking = true → ∃ d, rows i = some d ∧ d.blocking = true

private theorem empty (rows : Table) : Included (trial none) rows := by
  intro i c hit
  simp [trial] at hit

variable {rows small : Table}

private theorem lift_path (inc : Included small rows) {i}
    (path : Blocks p {b with resident := small} i) :
    Blocks p {b with resident := rows} i := by
  induction path with
  | @resident i c outside hit blocks =>
    obtain ⟨d, found, yes⟩ := inc i c hit blocks
    exact .resident outside found yes
  | sleep mem op => exact .sleep mem op
  | mutex mem op kind => exact .mutex mem op kind
  | caller mem act _ ih => exact .caller mem act ih

/-- Follow one finite blocking path. An intrinsic operation needs no
resident assumptions. Otherwise its terminal call supplies the sole mark. -/
private theorem shrink {i} (path : Blocks p {b with resident := rows} i)
    (hit : some i ∈ trials p) :
    ∃ id ∈ trials p, Included (trial id) rows ∧ Blocks p {b with resident := trial id} i := by
  induction path with
  | @resident i c outside found blocks =>
    refine ⟨some i, hit, ?_, .resident (c := blocker) outside (by simp [trial]) rfl⟩
    intro j d entry _
    by_cases eq : i = j
    · subst j
      exact ⟨c, found, blocks⟩
    · simp [trial, eq] at entry
  | sleep mem op => exact ⟨none, by simp [trials], empty _, .sleep mem op⟩
  | mutex mem op kind => exact ⟨none, by simp [trials], empty _, .mutex mem op kind⟩
  | caller mem act _ ih =>
    obtain ⟨id, testedId, inc, leaf⟩ := ih (tested mem act)
    exact ⟨id, testedId, inc, .caller mem act leaf⟩

private theorem run_iff : run p b rows = true ↔
    ∀ n ∈ p.nodes, b.member n.owner = some .verified →
      ∀ t j, n.action = .call t j → Blocks p {b with resident := rows} t →
        sleepAllowed p.resources n.before = true := by
  constructor
  · exact fun ok _ mem tier _ _ act path => call_allowed ok mem tier act path
  intro safe
  unfold run checkCalls checkSites
  apply List.all_eq_true.mpr
  intro n mem
  split
  · next t j tier act =>
      cases block : blocking p {b with resident := rows} t with
      | false => rfl
      | true => exact safe n mem tier t j act (blocking_iff.mp block)
  · rfl

private theorem restrict (inc : Included small rows) (ok : run p b rows = true) :
    run p b small = true :=
  run_iff.mpr fun n mem tier t j act path =>
    run_iff.mp ok n mem tier t j act (lift_path inc path)

/-- Return a distinguishing table, if any. Only the new graph supplies
targets because we shrink a path rejected by the new check. -/
def counterexample (p : Program) (b : Boundary) (q : Program) (next : Boundary) :
    Option (Option Nat) :=
  (trials q).find? fun id => run p b (trial id) && !run q next (trial id)

variable {q : Program} {next : Boundary}

theorem witness {id} (found : counterexample p b q next = some id) :
    run p b (trial id) = true ∧ run q next (trial id) = false := by
  simpa using List.find?_some (show (trials q).find?
    (fun i => run p b (trial i) && !run q next (trial i)) = some id from found)

/-- Passing the finite trials is necessary and sufficient for preserving
B1 call admission across all common resident tables, even with cycles. -/
theorem counterexample_eq_none : counterexample p b q next = none ↔
    ∀ table, run p b table = true → run q next table = true := by
  constructor
  · intro pass table ok
    unfold counterexample at pass
    apply run_iff.mpr
    intro n mem tier t j act path
    obtain ⟨id, testedId, inc, why⟩ := shrink path (tested mem act)
    have trialOK : run q next (trial id) = true := by
      have h := List.find?_eq_none.mp pass id testedId
      simpa [restrict inc ok] using h
    exact run_iff.mp trialOK n mem tier t j act why
  · intro preserves
    cases found : counterexample p b q next with
    | none => rfl
    | some id =>
      obtain ⟨old, bad⟩ := witness found
      have good := preserves _ old
      simp [bad] at good

end Compatibility

/-- At any execution depth the current state permits sleep before entering
a transitive blocker, even if all local maySleep bits are false. -/
theorem reached_blocking_call {m u : Machine}
    {native : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop}
    (checked : check p = true) (safe : Admitted p b) (ok : checkCalls p b = true)
    (effects : NativeSound native) (scope : InScope p b m) (typed : Typed p m)
    (run : ContextTyping.Execution (ContextTyping.Step p native) m u)
    {n : Node} {target resume} (found : p.nodes[u.pc]? = some n)
    (call : n.action = .call target resume) (path : Blocks p b target) :
    sleepAllowed p.resources u.state = true := by
  obtain ⟨⟨current, atPC, state⟩, _⟩ := checked_execution checked effects typed run
  have same := Option.some.inj (atPC.symm.trans found)
  rw [state, same]
  exact call_allowed ok (lookup_member found)
    ((execution_in_scope checked safe scope run).1 _ found) call path

/-- The machine saves the return PC, not the call PC. Recover the
original call and its input state from each actual push. A continuation
can have a different state after a call that transfers resources. -/
private def Pushed (p : Program) (b : Boundary) (stack : List Frame) : Prop :=
  ∀ frame ∈ stack, ∃ n ∈ p.nodes, b.member n.owner = some .verified ∧
    n.action = .call frame.callee frame.resume ∧
    (∃ f, p.functions[frame.callee]? = some f ∧ n.before = f.before) ∧
    ∀ ret, p.nodes[frame.resume]? = some ret → ret.owner = n.owner

private theorem pushes {m u : Machine}
    {native : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop}
    (checked : check p = true) (safe : Admitted p b)
    (scope : InScope p b m) (saved : Pushed p b m.stack)
    (run : ContextTyping.Execution (ContextTyping.Step p native) m u) :
    Pushed p b u.stack := by
  induction run with
  | nil => exact saved
  | cons step _ ih =>
    apply ih (step_in_scope checked safe scope step)
    cases step with
    | primitive | branch | nativeCall => exact saved
    | ret => exact fun fr mem => saved fr (List.mem_cons_of_mem _ mem)
    | @call m n target resume f found action callee _ =>
      intro fr mem
      rcases List.mem_cons.mp mem with rfl | tail
      · obtain ⟨before, cont⟩ := call_facts (checked_node checked found) action callee
        refine ⟨n, lookup_member found, scope.1 _ found, action, ⟨f, callee, before⟩, ?_⟩
        intro ret lookup
        change p.nodes[resume]? = some ret at lookup
        have eq : ret.owner = n.owner ∧ ret.before = f.after := by
          simpa [continues, lookup] using cont
        exact eq.1
      · exact saved _ tail

private theorem chain_allowed (ok : checkCalls p b = true) {owner stack}
    (saved : Pushed p b stack) (chain : Matched p b owner stack) (path : Blocks p b owner) :
    ∀ frame ∈ stack, Blocks p b frame.callee ∧
      ∃ f, p.functions[frame.callee]? = some f ∧ sleepAllowed p.resources f.before = true := by
  induction stack generalizing owner with
  | nil => simp
  | cons fr rest ih =>
    obtain ⟨eq, ret, lookup, _, tail⟩ := chain
    obtain ⟨n, member, verified, call, ⟨f, fn, before⟩, caller⟩ := saved fr (by simp)
    have blocks : Blocks p b fr.callee := eq ▸ path
    intro frame mem
    rcases List.mem_cons.mp mem with rfl | older
    · exact ⟨blocks, f, fn, before ▸ call_allowed ok member verified call blocks⟩
    · have parent : Blocks p b ret.owner := by
        rw [caller ret lookup]
        exact .caller member call blocks
      exact ih (fun x h => saved x (List.mem_cons_of_mem _ h)) tail parent frame older

/-- In a blocking body every suspended local call entered a blocking
callee in a sleepable context. This uses only the call graph and control
flow. Sound native effects are needed separately for actual state typing. -/
theorem blocking_stack {pc st} {entry n : Node} {u : Machine}
    {native : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop}
    (checked : check p = true) (safe : Admitted p b) (ok : checkCalls p b = true)
    (start : p.nodes[pc]? = some entry) (verified : b.member entry.owner = some .verified)
    (run : ContextTyping.Execution (ContextTyping.Step p native) ⟨pc, st, []⟩ u)
    (found : p.nodes[u.pc]? = some n) (path : Blocks p b n.owner) :
    ∀ frame ∈ u.stack, Blocks p b frame.callee ∧
      ∃ f, p.functions[frame.callee]? = some f ∧ sleepAllowed p.resources f.before = true := by
  have scope : InScope p b ⟨pc, st, []⟩ := by
    refine ⟨?_, by simp⟩
    intro current atPC
    exact Option.some.inj (start.symm.trans atPC) ▸ verified
  have saved := pushes checked safe scope (by simp [Pushed]) run
  obtain ⟨current, atPC, _, chain⟩ := from_entry checked safe start verified run
  have same := Option.some.inj (atPC.symm.trans found)
  subst current
  exact chain_allowed ok saved chain path

private theorem sleep_depth_zero {p : Program} {s : ContextTyping.State}
    (allowed : sleepAllowed p.resources s = true) {k : ResourceKind}
    (atomic : k = .spin ∨ k = .spinIRQ ∨ k = .rcu) : B2.depth p s k = 0 := by
  apply List.countP_eq_zero.mpr
  intro i member hit
  obtain ⟨kind, held⟩ := Bool.and_eq_true_iff.mp hit
  have bound := List.mem_range.mp member
  have same : p.resources[i].kind = k := by
    simpa [resourceIs, List.getElem?_eq_getElem bound] using kind
  have bit : s.held[i]? = some true := by
    cases h : s.held[i]? with
    | none => simp [owns, h] at held
    | some v => exact congrArg some (by simpa [owns, h] using held)
  obtain ⟨lt, on⟩ := List.getElem?_eq_some_iff.mp bit
  have inside : i < (p.resources.zip s.held).length := by
    rw [List.length_zip]
    omega
  have clear := (Bool.and_eq_true_iff.mp allowed).2
  simp only [Bool.not_eq_true', List.any_eq_false] at clear
  have free := clear _ (List.getElem_mem inside)
  rcases atomic with rfl | rfl | rfl <;> simp [List.getElem_zip, on, same] at free

/-- Only the specific blocking instruction requires sleep permission.
Other instructions in a marked function may still hold atomic tokens. -/
def requiresSleep (p : Program) (b : Boundary) : Action → Bool
  | .call target _ => blocking p b target
  | action => primitiveBlocks p action

private theorem site_marks_owner {n : Node} (member : n ∈ p.nodes)
    (hit : requiresSleep p b n.action = true) : Blocks p b n.owner := by
  unfold requiresSleep at hit
  split at hit
  · exact .caller member (by assumption) (blocking_iff.mp hit)
  · exact seeds_sound _ (List.mem_map.mpr ⟨n, List.mem_filter.mpr ⟨member, hit⟩, rfl⟩)

/-- Restrict the verifier's scope to unmarked members for the control-flow
proof. All blocking queries still use the original boundary. -/
private def unmarked (p : Program) (b : Boundary) : Boundary :=
  {b with member := fun id => if blocking p b id then none else b.member id}

private theorem unmarked_iff {id : Nat} :
    (unmarked p b).member id = some .verified ↔
      b.member id = some .verified ∧ blocking p b id = false := by
  cases h : blocking p b id <;> simp [unmarked, h]

/-- The restriction keeps every call from a retained member. In
particular a removed member cannot become a new external target. -/
private theorem unmarked_admitted (safe : Admitted p b) : Admitted p (unmarked p b) := by
  intro pc n target resume f found tier action fn
  obtain ⟨verified, clear⟩ := unmarked_iff.mp tier
  have allowed := safe found verified action fn
  have targetClear : blocking p b target = false := by
    apply Bool.eq_false_iff.mpr
    intro hit
    have path : Blocks p b n.owner :=
      .caller (lookup_member found) action (blocking_iff.mp hit)
    simp [blocking_iff.mpr path] at clear
  simpa [Target, unmarked, targetClear] using allowed

/-- The instruction exists in a verified, unmarked body and is neither
a blocking primitive nor a call to a marked target. -/
def ClearAt (p : Program) (b : Boundary) (pc : Nat) : Prop :=
  ∃ n, p.nodes[pc]? = some n ∧ b.member n.owner = some .verified ∧
    blocking p b n.owner = false ∧ requiresSleep p b n.action = false

private theorem clear_at {pc : Nat} {n : Node} (found : p.nodes[pc]? = some n)
    (tier : (unmarked p b).member n.owner = some .verified) : ClearAt p b pc := by
  obtain ⟨verified, clear⟩ := unmarked_iff.mp tier
  refine ⟨n, found, verified, clear, Bool.eq_false_iff.mpr ?_⟩
  intro hit
  have path := site_marks_owner (lookup_member found) hit
  simp [blocking_iff.mpr path] at clear

private theorem clear_stack {owner stack}
    (tier : (unmarked p b).member owner = some .verified)
    (chain : Matched p (unmarked p b) owner stack) :
    ∀ frame ∈ stack, blocking p b frame.callee = false ∧ ClearAt p b frame.resume := by
  induction stack generalizing owner with
  | nil => simp
  | cons fr rest ih =>
    obtain ⟨same, caller, atPC, verified, tail⟩ := chain
    intro frame member
    rcases List.mem_cons.mp member with rfl | older
    · exact ⟨same ▸ (unmarked_iff.mp tier).2, clear_at atPC verified⟩
    · exact ih verified tail frame older

/-- A negative closure result at the verified entry excludes blocking
instructions throughout every finite execution, including saved returns.
This uses neither a per-call sleep check nor a native state postcondition. -/
theorem nonblocking_entry {pc st} {entry : Node} {u : Machine}
    {native : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop}
    (checked : check p = true) (safe : Admitted p b)
    (start : p.nodes[pc]? = some entry) (verified : b.member entry.owner = some .verified)
    (clear : blocking p b entry.owner = false)
    (run : ContextTyping.Execution (ContextTyping.Step p native) ⟨pc, st, []⟩ u) :
    ClearAt p b u.pc ∧
      ∀ frame ∈ u.stack, blocking p b frame.callee = false ∧ ClearAt p b frame.resume := by
  have tier := (unmarked_iff (p := p) (b := b)).mpr ⟨verified, clear⟩
  obtain ⟨n, found, current, chain⟩ :=
    from_entry checked (unmarked_admitted safe) start tier run
  exact ⟨clear_at found current, clear_stack current chain⟩

private theorem site_facts {u : Machine} {n : Node}
    (checked : check p = true) (ok : checkCalls p b = true)
    (typed : Typed p u) (found : p.nodes[u.pc]? = some n)
    (verified : b.member n.owner = some .verified)
    (hit : requiresSleep p b n.action = true) :
    Blocks p b n.owner ∧ sleepAllowed p.resources u.state = true := by
  have member := lookup_member found
  refine ⟨site_marks_owner member hit, ?_⟩
  unfold requiresSleep at hit
  split at hit
  · rename_i target resume call
    have path := blocking_iff.mp hit
    obtain ⟨⟨current, atPC, state⟩, _⟩ := typed
    rw [state, Option.some.inj (atPC.symm.trans found)]
    exact call_allowed ok member verified call path
  · unfold primitiveBlocks at hit
    split at hit
    · rename_i next sleep
      exact (Bool.and_eq_true_iff.mp (checked_primitive_obligations checked typed found sleep)).1
    · rename_i token next acquire
      have allowed := (Bool.and_eq_true_iff.mp
        (checked_primitive_obligations checked typed found acquire)).1
      obtain ⟨r, lookup, kind⟩ : ∃ r, p.resources[token]? = some r ∧ r.kind = .mutex := by
        cases h : p.resources[token]? with
        | none => simp [resourceIs, h] at hit
        | some r => exact ⟨r, rfl, by simpa [resourceIs, h] using hit⟩
      simpa [basicPermitted, resourceIs, lookup, kind] using (Bool.and_eq_true_iff.mp allowed).2
    · contradiction

/-- B1 checks the original inputs to suspended calls. B2 relates each
saved continuation to the running state. Only held tokens are preserved
across a balanced call, so the continuation need not permit sleep. -/
theorem blocking_frames_clear {pc st} {entry n : Node} {u : Machine}
    {native : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop}
    (checked : check p = true) (safe : Admitted p b)
    (ok : checkCalls p b = true) (balance : B2.balanced p = true)
    (effects : NativeSound native) (start : p.nodes[pc]? = some entry)
    (verified : b.member entry.owner = some .verified) (typed : Typed p ⟨pc, st, []⟩)
    (run : ContextTyping.Execution (ContextTyping.Step p native) ⟨pc, st, []⟩ u)
    (found : p.nodes[u.pc]? = some n) (hit : requiresSleep p b n.action = true)
    {k : ResourceKind} (atomic : k = .spin ∨ k = .spinIRQ ∨ k = .rcu) :
    sleepAllowed p.resources u.state = true ∧ B2.depth p u.state k = 0 ∧
    ∀ frame ∈ u.stack, Blocks p b frame.callee ∧
      ∃ f caller, p.functions[frame.callee]? = some f ∧ p.nodes[frame.resume]? = some caller ∧
        sleepAllowed p.resources f.before = true ∧ B2.depth p caller.before k = 0 := by
  obtain ⟨current, atPC, tier, _⟩ := from_entry checked safe start verified run
  have same := Option.some.inj (atPC.symm.trans found)
  subst current
  obtain ⟨path, allowed⟩ :=
    site_facts checked ok (checked_execution checked effects typed run) found tier hit
  have zero := sleep_depth_zero (p := p) allowed atomic
  refine ⟨allowed, zero, ?_⟩
  intro frame member
  obtain ⟨blocks, f, fn, before⟩ :=
    blocking_stack checked safe ok start verified run found path frame member
  have here : Located p b pc [] := ⟨entry, start, verified, trivial⟩
  obtain ⟨_, caller, _, lookup, _, _, lower⟩ :=
    B2.reached_frames checked balance safe effects typed here run frame member
  exact ⟨blocks, f, caller, fn, lookup, before, Nat.eq_zero_of_le_zero (zero ▸ lower k)⟩

/-- Changing any submitted function declarations, including stripping
every sleepability tag, leaves the check on the same resolved graph intact. -/
theorem declarations_irrelevant (p : Program) (b : Boundary)
    (fs : List ContextTyping.Function) :
    checkCalls {p with functions := fs} b = checkCalls p b := rfl

/- A clean sibling precedes an untagged wrapper. The wrapper and its
caller share a leaf. Only the resident target is declared sleepable.
Moving the RCU release across the call changes the wrapper's entry
context but leaves the final native call in a sleepable state. -/
private def task (held : Bool) : ContextTyping.State :=
  ⟨.task, true, false, [held], []⟩

private def boundary : Boundary :=
  ⟨fun id => if id < 4 then some .verified else none,
   fun id => if id = 4 then some ⟨false, false, false, true, true⟩ else none,
   fun _ => false⟩

private def shared (late : Bool) : Program :=
  let held := task true
  let free := task false
  let entry := task late
  ⟨[⟨"rcu", .rcu⟩],
   [⟨held, free, 0, false, false⟩, ⟨held, held, 5, false, false⟩,
    ⟨entry, free, 6, false, false⟩, ⟨free, free, 9, false, false⟩,
    ⟨free, free, 0, true, true⟩],
   [⟨0, held, .call 1 1⟩,
    ⟨0, held, if late then .branch [2] else .primitive (.release 0) 2⟩,
    ⟨0, entry, .call 2 3⟩, ⟨0, free, .call 3 4⟩, ⟨0, free, .ret⟩,
    ⟨1, held, .ret⟩,
    ⟨2, entry, if late then .primitive (.release 0) 7 else .branch [7]⟩,
    ⟨2, free, .call 3 8⟩, ⟨2, free, .ret⟩,
    ⟨3, free, .call 4 10⟩, ⟨3, free, .ret⟩]⟩

example : check (shared true) = true ∧ checkCalls (shared true) boundary = false := by decide
example : check (shared false) = true ∧ checkCalls (shared false) boundary = true := by decide
example : blocking (shared true) boundary 1 = false ∧
    blocking (shared true) boundary 2 = true := by decide

/- A recursive pair is unmarked until one of its members can call
the blocking leaf. The leaf alone cannot mark a disconnected cycle. -/
private def cycle (linked : Bool) : Program :=
  let s := task false
  ⟨[⟨"rcu", .rcu⟩],
   [0, 2, 6].map (fun pc => ⟨s, s, pc, false, false⟩),
   [⟨0, s, .call 1 1⟩, ⟨0, s, .ret⟩,
    ⟨1, s, .branch [3, 4, 5]⟩, ⟨1, s, .call 0 5⟩,
    ⟨1, s, if linked then .call 2 5 else .branch [5]⟩, ⟨1, s, .ret⟩,
    ⟨2, s, .primitive .sleep 7⟩, ⟨2, s, .ret⟩]⟩

example : check (cycle false) = true ∧ check (cycle true) = true ∧
    blocking (cycle false) boundary 0 = false ∧ blocking (cycle false) boundary 1 = false ∧
    blocking (cycle false) boundary 2 = true ∧ blocking (cycle true) boundary 0 = true ∧
    blocking (cycle true) boundary 1 = true := by decide

-- Removing the only outgoing edge to a blocker clears both callers.
-- The unmodified leaf stays marked and can seed a later reconnection.
example :
    let old := initial (cycle true) boundary
    let cut := Incremental.refresh (cycle true) (cycle false) boundary old
    let restored := Incremental.refresh (cycle false) (cycle true) boundary cut
    marked boundary cut 0 = false ∧ marked boundary cut 1 = false ∧
    marked boundary cut 2 = true ∧ marked boundary restored 0 = true := by decide

-- Moving the release does not change a single edge or blocking seed.
-- Reusing the call decision itself would miss the newly held reader.
example :
    Incremental.affected (shared false) (shared true) = [] ∧
    Incremental.recheck (shared false) (shared true) boundary
      (initial (shared false) boundary) = false := by decide

-- The unlinked cycle is closed under its own marks, but cannot
-- supply an ordered witness. Dropping the marked leaf also fails.
example :
    Incremental.certify (cycle false) boundary [0, 1, 2] = false ∧
    Incremental.certify (cycle false) boundary [] = false ∧
    Incremental.certify (cycle false) boundary [2] = true ∧
    Incremental.certify (cycle true) boundary [2, 1, 0] = false ∧
    Incremental.certify (cycle true) boundary [0, 1, 2] = true := by decide

/- A mark need not describe an executable path. The entry immediately
returns, but its owner also has an unreachable sleep instruction. -/
private def deadSleep : Program :=
  let s := task false
  ⟨[⟨"rcu", .rcu⟩], [⟨s, s, 0, false, false⟩],
    [⟨0, s, .ret⟩, ⟨0, s, .primitive .sleep 0⟩]⟩

example : check deadSleep = true ∧ blocking deadSleep boundary 0 = true ∧
    ∀ (native : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop)
      (u : Machine), ¬ ContextTyping.Step deadSleep native ⟨0, task false, []⟩ u := by
  refine ⟨by decide, by decide, ?_⟩
  intro native u step
  cases step <;> simp [deadSleep] at * <;> subst_vars <;> contradiction

/- Replace the only resident call with a primitive sleep. Its local
precondition holds even when the outer call was made under RCU. -/
private def explicitSleep (late : Bool) : Program :=
  let p := shared late
  {p with functions := p.functions.take 4
          nodes := p.nodes.set 9 ⟨3, task false, .primitive .sleep 10⟩}

example : check (explicitSleep true) = true ∧
    checkCalls (explicitSleep true) boundary = false ∧
    checkCalls (explicitSleep false) boundary = true := by decide

/- Delaying the release exposes target 4. Inserting an explicit sleep
instead fails even with an empty table. Moving the release earlier is
safe for all resident assignments. -/
example : Compatibility.counterexample (shared false) boundary (shared true) boundary =
    some (some 4) := by decide

example : Compatibility.counterexample (shared true) boundary (explicitSleep true) boundary =
    some none := by decide

example : Compatibility.counterexample (shared true) boundary (shared false) boundary =
    none := by decide

/- The wrapper enables interrupts before acquiring the lock. Both bodies
pass the context check. Only the mutex blocks at the caller's boundary. -/
private def acquireAfterEnable (kind : ResourceKind) : Program :=
  let free := task false
  let off := {free with irqOff := true}
  ⟨[⟨"lock", kind⟩],
   [⟨off, free, 0, false, false⟩, ⟨off, free, 2, false, false⟩],
   [⟨0, off, .call 1 1⟩, ⟨0, free, .ret⟩,
    ⟨1, off, .primitive .enableIRQ 3⟩, ⟨1, free, .primitive (.acquire 0) 4⟩,
    ⟨1, task true, .primitive (.release 0) 5⟩, ⟨1, free, .ret⟩]⟩

example : check (acquireAfterEnable .mutex) = true ∧
    checkCalls (acquireAfterEnable .mutex) boundary = false ∧
    check (acquireAfterEnable .spin) = true ∧
    checkCalls (acquireAfterEnable .spin) boundary = true := by decide

/- The callee sleeps, disables interrupts and returns. The suspended
call's input allows sleep while its continuation does not. -/
private def irqReturn : Program :=
  let on := task false
  let off := {on with irqOff := true}
  ⟨[⟨"rcu", .rcu⟩],
   [⟨on, off, 0, false, false⟩, ⟨on, off, 2, false, false⟩],
   [⟨0, on, .call 1 1⟩, ⟨0, off, .ret⟩, ⟨1, on, .primitive .sleep 3⟩,
    ⟨1, on, .primitive .disableIRQ 4⟩, ⟨1, off, .ret⟩]⟩

example (native : ContextTyping.Function → ContextTyping.State → ContextTyping.State → Prop)
    (effects : NativeSound native) :
    let u : Machine := ⟨2, task false, [⟨1, 1⟩]⟩
    ContextTyping.Step irqReturn native ⟨0, task false, []⟩ u ∧
    sleepAllowed irqReturn.resources u.state = true ∧
    ∃ caller, irqReturn.nodes[1]? = some caller ∧
      B2.depth irqReturn caller.before .rcu = 0 ∧
      sleepAllowed irqReturn.resources caller.before = false := by
  let first : Node := ⟨0, task false, .call 1 1⟩
  let sleep : Node := ⟨1, task false, .primitive .sleep 3⟩
  let off := {task false with irqOff := true}
  let inner : ContextTyping.Function := ⟨task false, off, 2, false, false⟩
  have safe : Admitted irqReturn boundary := by
    intro pc n target resume f lookup _ action called
    have node := lookup_member lookup
    simp only [irqReturn, List.mem_cons, List.not_mem_nil, or_false] at node
    rcases node with rfl | rfl | rfl | rfl | rfl <;> cases action
    have eq : f = inner := Option.some.inj (called.symm.trans rfl)
    subst f
    exact ⟨rfl, sleep, rfl, rfl⟩
  have step : ContextTyping.Step irqReturn native
      ⟨0, task false, []⟩ ⟨2, task false, [⟨1, 1⟩]⟩ :=
    .call (n := first) (f := inner) (target := 1) (resume := 1) rfl rfl rfl rfl
  obtain ⟨allowed, _, stack⟩ := blocking_frames_clear
    (entry := first) (n := sleep) (k := .rcu) (by decide) safe (by decide) (by decide)
    effects rfl rfl ⟨⟨first, rfl, rfl⟩, by simp⟩ (.cons step (.nil _)) rfl rfl (by simp)
  obtain ⟨_, _, caller, _, found, _, zero⟩ := stack ⟨1, 1⟩ (by simp)
  have eq : caller = ⟨0, off, .ret⟩ := Option.some.inj (found.symm.trans rfl)
  subst caller
  exact ⟨step, allowed, _, found, zero, rfl⟩

end B1
end Replacement.EBPFOS.SafeCalls
