# CO-RE access descriptions and native argument interfaces differ

A function compiled for a different record order needs the changed record on
its preserve-access intrinsics. Its native entry still receives the running
kernel's record. Keep the original pointed-to type on both the function's
subroutine description and its parameter variables. Preserve qualifiers and
argument annotations; relocation supplies neither pointer trust nor lifetime.
The shared compiler now uses this separation for complete scalar field accesses.

The first pointer-argument KVM attempt compiled and relocated a module-defined
record, then the global-argument checker rejected it with `EOPNOTSUPP`.
The later module-argument change retains the matched BTF object with its type ID
for direct global arguments, including caller matching and independent entry
state. The existing used-BTF references hold the provider module through program
retirement; failed loads release their references. An unattached syscall program
checks that lifetime, so an entry attachment cannot mask a missing type-provider
reference. Wrong module pointees still reject. Pointer words inside native
by-value records keep their earlier vmlinux-only contract. Successful CO-RE
resolution alone still establishes neither object lifetime nor pointer trust.
The earlier `timespec64` case and the later module record case both use separate
Native oracle boots and surrounding native protocol state.

The entry harness must also use the native prototype's context slots. With a
pointer first and a scalar second, slot zero supplies a pointer; treating it as
the scalar produced `R2 is not a scalar`. The corrected harness takes the scalar
from slot one. The independently checked global receives the actual native
pointer when the journal publishes its entry; its wrapper is load scaffolding.

The collection callback also exposed a prepared-image distinction: the older
frozen epoch image rejected a later `R6` read after the Native prepare call.
The same BPF objects passed on the newer prepared image after rebuilding the
Native provider with its matching SDK and BTF base. The old refusal and verbose
trace stay in `results/v-l5-capture/`; the successful run uses the frozen
`l5-module-args` image. No source, verifier or JIT workaround is inferred from
this image/SDK comparison, and it is not evidence about the current shared
kernel checkout.

Retained pointer loads can now follow the same relocation as scalar accesses.
The source pointee graph, qualifiers and IR pointer type must remain intact;
relocating the cell grants no new pointer trust or lifetime. The first atomic
pointer host case was not such a load: Clang 18 optimized
`__atomic_load_n(pointer)!=NULL` to an integer atomic load. That form still
refuses. The subsequent tests use actual ordinary and volatile pointer loads,
retain the atomic refusal, and exercise NULL and non-NULL Native cells in
CO-RE and static side-field KVM runs. Scalar additions remain the only new
side storage; the retained pointer stays in its original Native object.
`results/v-l5-pointer-loads/` retains the host failure, the corrected scoped
cases and the matched-image runs. This does not prove pointer origin, object
lifetime or arbitrary alias closure.

The [lane CSV](../../experiments/v-linking/l5/results.csv) retains these failures,
the final Native/verified KVM pair and the scoped compiler controls. This is
field-offset relocation, not a general population, migration or alias proof.
