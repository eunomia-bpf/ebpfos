# CO-RE access descriptions and native argument interfaces differ

A function compiled for a different record order needs the changed record on
its preserve-access intrinsics. Its native entry still receives the running
kernel's record. Keep the original pointed-to type on both the function's
subroutine description and its parameter variables. Preserve qualifiers and
argument annotations; relocation supplies neither pointer trust nor lifetime.
The shared compiler now uses this separation for complete scalar field accesses.

The first pointer-argument KVM attempt compiled and relocated a module-defined
record, then the global-argument checker rejected it with `EOPNOTSUPP`: named
module types are unsupported in that checker. Successful CO-RE resolution alone
does not establish global-argument admission. The final case uses the actual
vmlinux `timespec64` type, with surrounding native locks, references and list
state; a separate Native boot supplies the desired source formula. This does
not implement module-defined global-argument contracts.

The entry harness must also use the native prototype's context slots. With a
pointer first and a scalar second, slot zero supplies a pointer; treating it as
the scalar produced `R2 is not a scalar`. The corrected harness takes the scalar
from slot one. The independently checked global receives the actual native
pointer when the journal publishes its entry; its wrapper is load scaffolding.

The [lane CSV](../../experiments/v-linking/l5/results.csv) retains both failures,
the final Native/verified KVM pair and the scoped compiler controls. This is
field-offset relocation, not a general population, migration or alias proof.
