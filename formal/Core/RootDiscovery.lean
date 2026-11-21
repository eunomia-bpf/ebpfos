import Core.PointerTransfer

namespace Replacement.RootDiscovery

/-- Finite graph reachability, including cycles and repeated edges. -/
inductive Reached {nodes : Nat} (roots : List (Fin nodes))
    (edge : Fin nodes → Fin nodes → Bool) : Fin nodes → Prop where
  | root {node} : node ∈ roots → Reached roots edge node
  | next {before after} : Reached roots edge before → edge before after = true →
      Reached roots edge after

def enabled {nodes} (roots : List (Fin nodes)) (edge : Fin nodes → Fin nodes → Bool)
    (seen : List (Fin nodes)) (node : Fin nodes) : Bool :=
  roots.contains node || seen.any (fun before => edge before node)

theorem enabled_iff {nodes} (roots : List (Fin nodes)) (edge : Fin nodes → Fin nodes → Bool)
    (seen : List (Fin nodes)) (node : Fin nodes) :
    enabled roots edge seen node = true ↔
      node ∈ roots ∨ ∃ before ∈ seen, edge before node = true := by
  simp [enabled]

/-- Each successful scan removes a node from the finite inventory. Fuel is
the inventory size, not a bound on path length or on the number of cycles.
This is an executable model algorithm, not a production admission check. -/
def walk {nodes} (roots : List (Fin nodes)) (edge : Fin nodes → Fin nodes → Bool) :
    Nat → List (Fin nodes) → List (Fin nodes) → List (Fin nodes)
  | 0, _, seen => seen
  | fuel + 1, unseen, seen =>
    match unseen.find? (enabled roots edge seen) with
    | none => seen
    | some node => walk roots edge fuel (unseen.erase node) (node :: seen)

theorem walk_exact {nodes} (roots : List (Fin nodes)) (edge : Fin nodes → Fin nodes → Bool)
    (fuel : Nat) (unseen seen : List (Fin nodes))
    (enough : unseen.length ≤ fuel)
    (covered : ∀ node, node ∈ unseen ∨ node ∈ seen)
    (sound : ∀ node ∈ seen, Reached roots edge node) :
    ∀ node, node ∈ walk roots edge fuel unseen seen ↔ Reached roots edge node := by
  induction fuel generalizing unseen seen with
  | zero =>
    have empty : unseen = [] := List.eq_nil_of_length_eq_zero (by omega)
    intro node
    constructor
    · exact sound node
    · intro _
      exact (covered node).resolve_left (by simp [empty])
  | succ fuel ih =>
    cases found : unseen.find? (enabled roots edge seen) with
    | none =>
      have stopped := List.find?_eq_none.mp found
      have closed : ∀ node, Reached roots edge node → node ∈ seen := by
        intro node reachable
        induction reachable with
        | root member =>
          rcases covered _ with outside | inside
          · exact False.elim (stopped _ outside ((enabled_iff ..).mpr (Or.inl member)))
          · exact inside
        | next _ link previous =>
          rcases covered _ with outside | inside
          · exact False.elim (stopped _ outside
              ((enabled_iff ..).mpr (Or.inr ⟨_, previous, link⟩)))
          · exact inside
      simpa only [walk, found] using (fun node => Iff.intro (sound node) (closed node))
    | some selected =>
      have member := List.mem_of_find?_eq_some found
      have ready := (enabled_iff roots edge seen selected).mp (List.find?_some found)
      have selectedSound : Reached roots edge selected := by
        rcases ready with root | ⟨before, inside, link⟩
        · exact .root root
        · exact .next (sound before inside) link
      have smaller : (unseen.erase selected).length ≤ fuel := by
        have length := List.length_erase_of_mem member
        have positive : 0 < unseen.length := List.length_pos_of_mem member
        omega
      have nextCovered : ∀ node, node ∈ unseen.erase selected ∨ node ∈ selected :: seen := by
        intro node
        by_cases same : node = selected
        · exact Or.inr (by simp [same])
        · rcases covered node with outside | inside
          · exact Or.inl ((List.mem_erase_of_ne same).mpr outside)
          · exact Or.inr (List.mem_cons_of_mem _ inside)
      have nextSound : ∀ node ∈ selected :: seen, Reached roots edge node := by
        intro node member
        rcases List.mem_cons.mp member with same | inside
        · exact same ▸ selectedSound
        · exact sound node inside
      simpa only [walk, found] using ih (unseen.erase selected) (selected :: seen)
        smaller nextCovered nextSound

def discover {nodes} (roots : List (Fin nodes)) (edge : Fin nodes → Fin nodes → Bool) :
    List (Fin nodes) := walk roots edge nodes (List.finRange nodes) []

/-- Completeness is derived from Fin enumeration, not supplied as a root
closure premise. No acyclicity or unique-parent assumption is used. -/
theorem discovery_exact {nodes} (roots : List (Fin nodes)) (edge : Fin nodes → Fin nodes → Bool)
    (node : Fin nodes) : node ∈ discover roots edge ↔ Reached roots edge node := by
  apply walk_exact roots edge nodes _ []
  · simp
  · intro current
    exact Or.inl (List.mem_ofFn.mpr ⟨current, rfl⟩)
  · simp

theorem discovered_root {nodes} (roots : List (Fin nodes)) (edge : Fin nodes → Fin nodes → Bool)
    {node} (root : node ∈ roots) : node ∈ discover roots edge :=
  (discovery_exact roots edge node).mpr (.root root)

theorem discovered_successor {nodes} (roots : List (Fin nodes)) (edge : Fin nodes → Fin nodes → Bool)
    {before after} (member : before ∈ discover roots edge) (link : edge before after = true) :
    after ∈ discover roots edge :=
  (discovery_exact roots edge after).mpr (.next ((discovery_exact ..).mp member) link)

open NativeArena NativePointer PointerTransfer

/-- Every allocator-owned root slot is enumerated. The finite slot inventory
and its typed contents model allocator metadata; discovering that inventory
in Linux, and accounting for roots outside it, remain native premises. -/
def allocatorRoots {owners rootFields objects fields}
    (slots : Index owners rootFields → Reference objects fields) : List (Reference objects fields) :=
  (indices owners rootFields).map slots

theorem allocator_root_enumerated {owners rootFields objects fields}
    (slots : Index owners rootFields → Reference objects fields) (slot : Index owners rootFields) :
    slots slot ∈ allocatorRoots slots :=
  List.mem_map.mpr ⟨slot, index_included slot, rfl⟩

def objectRoots {objects fields} (roots : List (Reference objects fields)) : List (Fin objects) :=
  roots.filterMap (fun reference => reference.map Prod.fst)

def fieldTargets {objects fields} (graph : Index objects fields → Value objects fields)
    (object : Fin objects) : List (Fin objects) :=
  (List.finRange fields).filterMap fun field =>
    match graph (object, field) with
    | .scalar _ => none
    | .pointer reference => reference.map Prod.fst

def graphEdge {objects fields} (graph : Index objects fields → Value objects fields)
    (before after : Fin objects) : Bool := (fieldTargets graph before).contains after

def ownedDiscovery {owners rootFields objects fields}
    (slots : Index owners rootFields → Reference objects fields)
    (graph : Index objects fields → Value objects fields) : List (Fin objects) :=
  discover (objectRoots (allocatorRoots slots)) (graphEdge graph)

/-- Object retention follows interior and one-past references too; this
does not grant permission to dereference a one-past address. -/
theorem allocator_root_discovered {owners rootFields objects fields}
    (slots : Index owners rootFields → Reference objects fields)
    (graph : Index objects fields → Value objects fields) (slot : Index owners rootFields)
    (point : Point objects fields) (actual : slots slot = some point) :
    point.1 ∈ ownedDiscovery slots graph := by
  apply discovered_root
  apply List.mem_filterMap.mpr
  exact ⟨slots slot, allocator_root_enumerated slots slot, by rw [actual]; rfl⟩

theorem pointer_field_edge {objects fields} (graph : Index objects fields → Value objects fields)
    (object : Fin objects) (field : Fin fields) (point : Point objects fields)
    (actual : graph (object, field) = .pointer (some point)) :
    graphEdge graph object point.1 = true := by
  apply List.contains_iff.mpr
  apply List.mem_filterMap.mpr
  exact ⟨field, List.mem_ofFn.mpr ⟨field, rfl⟩, by rw [actual]; rfl⟩

theorem graph_edge_exact {objects fields} (graph : Index objects fields → Value objects fields)
    (before after : Fin objects) : graphEdge graph before after = true ↔
      ∃ field point, graph (before, field) = .pointer (some point) ∧ point.1 = after := by
  constructor
  · intro link
    obtain ⟨field, _, value⟩ := List.mem_filterMap.mp (List.contains_iff.mp link)
    cases actual : graph (before, field) with
    | scalar word => simp [actual] at value
    | pointer reference =>
      cases reference with
      | none => simp [actual] at value
      | some point =>
        exact ⟨field, point, actual, by simpa [actual] using value⟩
  · rintro ⟨field, point, actual, same⟩
    rw [← same]
    exact pointer_field_edge graph before field point actual

theorem pointer_target_discovered {owners rootFields objects fields}
    (slots : Index owners rootFields → Reference objects fields)
    (graph : Index objects fields → Value objects fields) (object : Fin objects)
    (field : Fin fields) (point : Point objects fields)
    (member : object ∈ ownedDiscovery slots graph)
    (actual : graph (object, field) = .pointer (some point)) :
    point.1 ∈ ownedDiscovery slots graph :=
  discovered_successor _ _ member (pointer_field_edge graph object field point actual)

theorem owned_discovery_exact {owners rootFields objects fields}
    (slots : Index owners rootFields → Reference objects fields)
    (graph : Index objects fields → Value objects fields) (object : Fin objects) :
    object ∈ ownedDiscovery slots graph ↔
      Reached (objectRoots (allocatorRoots slots)) (graphEdge graph) object :=
  discovery_exact _ _ object

def reachablePlan {owners rootFields objects fields}
    (slots : Index owners rootFields → Reference objects fields)
    (graph : Index objects fields → Value objects fields) : List (Index objects fields) :=
  (indices objects fields).filter (fun index => (ownedDiscovery slots graph).contains index.1)

theorem reachable_plan_exact {owners rootFields objects fields}
    (slots : Index owners rootFields → Reference objects fields)
    (graph : Index objects fields → Value objects fields) (index : Index objects fields) :
    index ∈ reachablePlan slots graph ↔ index.1 ∈ ownedDiscovery slots graph := by
  simp only [reachablePlan, List.mem_filter, List.contains_iff]
  exact ⟨And.right, fun member => ⟨index_included index, member⟩⟩

/-- The ordinary transfer primitive now takes the derived reachable plan.
No complete-plan hypothesis is passed to this theorem. -/
theorem reachable_copy {owners rootFields objects fields}
    (slots : Index owners rootFields → Reference objects fields)
    (old next : Placement objects fields) (kind : Index objects fields → Kind)
    (graph : Index objects fields → Value objects fields) (memory : Memory)
    (separate : Separated old next) (types : ∀ index, (graph index).kind = kind index)
    (represented : Represents old graph memory) (index : Index objects fields)
    (reachable : Reached (objectRoots (allocatorRoots slots)) (graphEdge graph) index.1) :
    copy old next kind (reachablePlan slots graph) memory (cell next index) =
      encoded next (graph index) := by
  have included := (reachable_plan_exact slots graph index).mpr
    ((owned_discovery_exact slots graph index.1).mpr reachable)
  rw [current_inputs old next kind separate _ memory index included,
    represented index, ← types index]
  exact converted old next (graph index)

theorem unreachable_field_unchanged {owners rootFields objects fields}
    (slots : Index owners rootFields → Reference objects fields)
    (old next : Placement objects fields) (kind : Index objects fields → Kind)
    (graph : Index objects fields → Value objects fields) (memory : Memory)
    (index : Index objects fields) (unreachable : index.1 ∉ ownedDiscovery slots graph) :
    copy old next kind (reachablePlan slots graph) memory (cell next index) =
      memory (cell next index) := by
  apply copy_frame
  intro other member same
  have equal := cell_injective next index other same
  have reached := (reachable_plan_exact slots graph other).mp member
  exact unreachable (equal ▸ reached)

/-- Existing allocation and transfer are reused unchanged. The discovered
closure has a correctly represented field at every index, and every owned
root bit-pattern is rewritten, including NULL and aliases. Native allocator
inventory completeness, typed root storage and quiescence are not inferred. -/
theorem allocated_reachable_transfer {owners rootFields objects fields}
    (slots : Index owners rootFields → Reference objects fields)
    (old : Placement objects fields) (arena : Arena) (valid : Valid arena)
    (layout : Layout fields) {next after}
    (success : @reserve objects fields arena valid layout = some (next, after))
    (older : old.base + (old.layout.capacity + 1) * objects ≤ arena.next)
    (kind : Index objects fields → Kind) (graph : Index objects fields → Value objects fields)
    (memory : Memory) (types : ∀ index, (graph index).kind = kind index)
    (represented : Represents old graph memory) :
    Valid after ∧
    (∀ object ∈ ownedDiscovery slots graph, ∀ field,
      let initialized := fill next.base ((layout.capacity + 1) * objects) 0 memory
      let final := copy old next kind (reachablePlan slots graph) initialized
      final (cell next (object, field)) = encoded next (graph (object, field))) ∧
    ((allocatorRoots slots).map (encode old)).map (rewrite (table old next)) =
      (allocatorRoots slots).map (encode next) := by
  obtain ⟨shape, actual⟩ := reserve_facts arena valid layout success
  have start := (allocated actual).1
  have separation : Separated old next := Or.inl (by omega)
  have initialized : Represents old graph
      (fill next.base ((layout.capacity + 1) * objects) 0 memory) := by
    intro index
    have bound := (cell_bounds old index).2
    rw [fill_at, if_neg (by omega)]
    exact represented index
  refine ⟨allocation_valid valid actual, ?_, roots_transfer old next _⟩
  intro object member field
  exact reachable_copy slots old next kind graph _ separation types initialized (object, field)
    ((owned_discovery_exact slots graph object).mp member)

end Replacement.RootDiscovery
