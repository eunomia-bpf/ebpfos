import Core.WordGuarantees
import Instances.PluginHost.Guarantees

namespace Replacement.Plugin.Words

theorem source_widths : WordRunning.Widths tenantBody := by
  intro p e l c r next source
  rcases source with ⟨rfl, _, _⟩ | ⟨rfl, _, _⟩ | ⟨rfl, _⟩ <;> simp [WordMemory.Fits]

/-- The existing tenant body and local pairs now run on actual byte words,
including private read scope and the shared flag's accepted representation. -/
theorem tenant_byte_guarantees {s u : WordRunning.State} {trace}
    (formed : WellFormed (WordRunning.project s)) (initial : WordMemory.view s.bytes 7 ≤ 1)
    (run : Execution (WordRunning.CertifiedStep tenantScope (representationEnvelope members representation)) s trace u) :
    Execution (WordRunning.Step tenantBody .fixed) s trace u ∧
    VersionConsistent tenantBody (WordRunning.project s) trace ∧
    allRepresentations members representation (WordMemory.view u.bytes) ∧
    ∀ scope, Execution (IsolatedStep tenantBody regions scope) (scopeView regions scope (WordRunning.project s))
      (trace.filter (fun event => eventScope event == scope)) (scopeView regions scope (WordRunning.project u)) :=
  WordRunning.local_pair_guarantees tenantScope representation members localCertificates formed (fun _ _ => initial) run

theorem cross_tenant_byte_rejected (index : Nat) (small : index < 4) :
    ¬ Visible (WordMemory.byteRegions regions) (.process 20) (WordMemory.address 100 + index) := by
  intro visible
  exact cross_tenant_read_rejected ((WordMemory.cell_visible regions (.process 20) 100 index small).mp visible)

end Replacement.Plugin.Words
