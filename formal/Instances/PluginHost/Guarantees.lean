import Core
import Instances.PluginHost.Model

namespace Replacement.Plugin

/-- A bound plugin includes its tenant's captured private pointer. Different
bindings may share the same code. The component number identifies that closure. -/
def privateSlot (p : Provider) : Address := if p.component = 10 then 100 else 200

def regions (a : Address) : Option Scope :=
  if a = 100 then some (.process 10) else if a = 200 then some (.process 20) else none

def tenantBody (p : Provider) (_e : Entry) (l : Nat) (c : Command) (r n : Nat) : Prop :=
  (c = .write 7 1 ∧ r = 1 ∧ n = l + 1) ∨
  (c = .emit p.version ∧ r = p.version ∧ n = l + 1) ∨
  (c = .read (privateSlot p) ∧ n = l + r)

def tenantScope : ScopeCertificate tenantBody where
  regions := regions
  admitted := fun sc p => (p.component = 10 ∧ sc = .process 10) ∨
    (p.component = 20 ∧ sc = .process 20)
  footprint := by
    intro sc p e l c r n admitted run
    rcases admitted with ⟨tenant, rfl⟩ | ⟨tenant, rfl⟩ <;>
      rcases run with ⟨rfl, _, _⟩ | ⟨rfl, _, _⟩ | ⟨rfl, _⟩ <;>
      simp [Access, Visible, regions, privateSlot, tenant]

def members (p : Provider) : Prop :=
  (p.component = 10 ∨ p.component = 20) ∧ (p.version = 1 ∨ p.version = 2)

def representation (_ : Provider) (h : Heap) : Prop := h 7 ≤ 1

theorem tenant_preserves (p : Provider) : PreservesOwn tenantBody representation p := by
  intro e l c r n h run accepted
  rcases run with ⟨rfl, _, _⟩ | ⟨rfl, _, _⟩ | ⟨rfl, _⟩
  · simp [representation, execute, put]
  · exact accepted
  · exact accepted

theorem read_write (a b v : Nat) (different : a ≠ b) : Independent (.read a) (.write b v) := by
  intro h
  exact ⟨rfl, by simp [execute, put, different], rfl⟩

theorem private_not_shared (p : Provider) : privateSlot p ≠ 7 := by
  unfold privateSlot
  split <;> decide

theorem tenant_independent (p q : Provider)
    {e f l m c d r s n k} (first : tenantBody p e l c r n) (second : tenantBody q f m d s k) :
    Independent c d := by
  rcases first with ⟨rfl, _, _⟩ | ⟨rfl, _, _⟩ | ⟨rfl, _⟩ <;>
    rcases second with ⟨rfl, _, _⟩ | ⟨rfl, _, _⟩ | ⟨rfl, _⟩
  all_goals first
    | exact same_value_writes _ _ _
    | exact read_write _ _ _ (private_not_shared _)
    | exact independent_symmetry (read_write _ _ _ (private_not_shared _))
    | exact fun _ => ⟨rfl, rfl, rfl⟩

def localCertificates : LocalCertificates tenantBody representation members where
  own := fun p _ => tenant_preserves p
  peers := by
    intro p q hp hq different
    exact ⟨tenant_preserves p, tenant_preserves q,
      (by intro e l c r n h run accepted peer; exact tenant_preserves p e l c r n h run accepted),
      (by intro e l c r n h run accepted peer; exact tenant_preserves q e l c r n h run accepted),
      Or.inr (by intro e f l m c d r s n k first second; exact tenant_independent p q first second)⟩

/-- Any admitted history, with either version in either tenant, satisfies the
local-to-global theorem. Captured private pointers stay with their scope. -/
theorem tenant_guarantees {s u : State} {trace : List Event}
    (wf : WellFormed s) (initial : s.heap 7 ≤ 1)
    (run : Execution (CertifiedRunningStep tenantScope (representationEnvelope members representation)) s trace u) :
    VersionConsistent tenantBody s trace ∧ allRepresentations members representation u.heap ∧
    ∀ sc, Execution (IsolatedStep tenantBody regions sc) (scopeView regions sc s)
      (trace.filter (fun e => eventScope e == sc)) (scopeView regions sc u) :=
  two_version_composition tenantScope representation members localCertificates wf (fun _ _ => initial) run

theorem private_read_is_direct (h : Heap) : (execute (.read 100) h).2 = h 100 := rfl

theorem cross_tenant_read_rejected : ¬ Access regions (.process 20) (.read 100) := by
  simp [Access, Visible, regions]

theorem both_versions_in_tenant10 (version : Nat) : tenantScope.admitted (.process 10) ⟨10, version⟩ :=
  Or.inl ⟨rfl, rfl⟩

end Replacement.Plugin
