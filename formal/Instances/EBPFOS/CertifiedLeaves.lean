import Instances.EBPFOS.Entry
import Instances.EBPFOS.Generated.PgidOld
import Instances.EBPFOS.Generated.PgidNew
import Instances.EBPFOS.Generated.SidOld
import Instances.EBPFOS.Generated.SidNew

namespace Replacement.EBPFOS.CertifiedLeaves

/-- The two-entry, two-generation family deployed through the entry-link ABI.
These values and code are compiler exports, not independently typed samples. -/
def result (p : Provider) (entry : Entry) : Nat :=
  if p.version = 2 then
    if entry = 0 then Generated.PgidNew.sourceResult else Generated.SidNew.sourceResult
  else if entry = 0 then Generated.PgidOld.sourceResult else Generated.SidOld.sourceResult

def code (p : Provider) (entry : Entry) : Scalar.Program :=
  if p.version = 2 then
    if entry = 0 then Generated.PgidNew.code else Generated.SidNew.code
  else if entry = 0 then Generated.PgidOld.code else Generated.SidOld.code

theorem deployed_certificate (p : Provider) (entry : Entry) :
    Scalar.Certificate (code p entry) (result p entry) := by
  by_cases generation : p.version = 2 <;> by_cases target : entry = 0 <;>
    simp only [code, result, generation, target, if_true, if_false]
  · exact Generated.PgidNew.certificate
  · exact Generated.SidNew.certificate
  · exact Generated.PgidOld.certificate
  · exact Generated.SidOld.certificate

/-- Every loaded leaf's own/peer obligations hold for arbitrary accepted data,
not merely the finite samples exercised by the guest. -/
theorem deployed_local_contracts (invariants : RepresentationInvariants) (members : Provider → Prop) :
    LocalCertificates (leafBody result) invariants members := leafCertificates result invariants members

end Replacement.EBPFOS.CertifiedLeaves
