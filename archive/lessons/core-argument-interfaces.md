# CO-RE access descriptions and native argument interfaces differ

The [L5 meaning-conversion CSV](../experiments/v-linking/l5/results.csv)
retains a same-type, same-hash enum conversion that structural preparation
previously treated as unchanged even with a supplied fallback epoch. BTF
layout equality establishes no semantic equality. `epoch.meaning_changes`
now requests the declared conversion explicitly; preparation retains the
unchanged structural verdict and requires the existing ownership, complete
publication and population contracts. The Native and verified conversion
arms are separate from the Native ordinary versions. The enum correspondence
is supplied meaning, not an inferred equivalence proof. A subsequent Native
scope without a selected changed type exposed a separate preparation error:
the unused BPF-only field pass returned its target-ABI error before source
selection could finish. Such scopes now retain their candidate IR, including
an opaque Native component in the same live transaction. This does not skip
classification or satisfy a missing declared meaning change.

The [L5 first-access object CSV](../experiments/v-linking/l5/results.csv)
keeps a version tag separate from payload storage. A tag is neither a lifetime
lease nor proof that old aliases drained; the Native owner establishes both
before conversion. Undo readiness must be reset before APPLY can fail: otherwise
a previous object's snapshot can overwrite its newer current state when another
object fails before prepare. The KVM owner retains the blocked kernel thread's
task reference until `kthread_stop_put`; a completion alone does not keep a task
that can exit alive. Ordinary data methods do no tag test. Native owner and
adapter contracts remain distinct from the verified one-record conversion.

The cached object-field compiler must also discard the logical record's TBAA
and alias-scope tags after splitting its accesses across two physical bases.
Retained fields still alias the original native record. Equal LLVM struct
shapes do not identify a source record: a typed local pointer selects the
requested state while another driver using the same opaque slot stays intact.
Logical pointer size/alignment facts are discarded for the smaller side view.
The kernel frontend's
zero-initialization mode emits a NULL debug value before the actual data-slot
load; that debug location is not another live state access. Accepting it adds
no pointer permission or executable instruction. The Native callback wrapper
calls the generated initialization helper directly, so the normal frontend
supplies callback instrumentation; layout preparation itself grants no native
pointer or code-lifetime proof.
Native IR input recipes use external Kbuild's `always-y` with its actual
`c_flags`; a standalone custom `.bc` target is not forwarded by the top-level
kernel makefile. Use `__noinline__` inside a GNU attribute, since the kernel's
`noinline` macro otherwise expands inside that attribute. Generated helpers
retain the source methods' target attributes and no-red-zone setting.

The ordered classifier must agree with the memory instructions supported by its
field pass. It previously sent added volatile integers to an epoch even though
the static and cached-view passes preserve volatile accesses. Volatility on a
new integer field now qualifies without weakening retained-field qualifier or
representation matching. A declared meaning change still selects migration;
its presence cannot be discharged by an owner-slot descriptor.

A function compiled for a different record order needs the changed record on
its preserve-access intrinsics. Its native entry still receives the running
kernel's record. Keep the original pointed-to type on both the function's
subroutine description and its parameter variables. Preserve qualifiers and
argument annotations; relocation supplies neither pointer trust nor lifetime.
The shared compiler now uses this separation for complete scalar field accesses.
Native field rebuilding uses direct live offsets rather than BPF preserve-access
intrinsics, retaining the original symbol binding and atomic/volatile accesses.

A Native field scope first treated passing a global to a defined typed helper
as an escape. Complete old/new source definitions allow the compiler to rebase
the helper argument together with the global, while carrying the original
writer facts. Analyze every operand derived from that record together: one
whole-record argument cannot authorize a separate interior pointer. The first
forwarding tests also exposed order dependence: a callee's debug signature was
already rebased when its caller was analyzed. Collect call bindings before
rebasing any signature. The failed preparation/host cases, corrected host
comparisons and Native KVM runs are retained under `results/v-l5-native-offsets/`
and in the [L5 CSV](../experiments/v-linking/l5/results.csv). Source closure,
exclusion, lifetime and pointer trust remain separate obligations.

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
pointer when the journal publishes its entry; its wrapper is load scaffolding. Native slots also require full-word alignment at code generation. The completed extraction transaction's frozen producer expanded an unaligned pointer slot into eight byte loads; allowing its first byte as scalar would neither admit offset one nor recover a typed pointer. The production codegen pass now retains the native slot alignment for full-word entry loads, while ordinary pointers and partial loads keep their original alignment. The first KVM fixture also tried narrowing a spilled typed pointer and failed the register-fill check; the corrected fixture compares whole pointer words and uses separate scalar values for observation. The withdrawn verifier proposal and failed fixture remain under `results/u-x4-context-scalars/` and `results/u-x4-context-slots/kvm/`; the passing run is `results/u-x4-context-slots/kvm-final/`. The old frozen producer and current entry builder differ, so these focused results establish no whole-image gain.

The [sleepable-slot extension](../archive/experiments/verifier-sleepable-context-slots/analysis.md)
retains that same full-word ABI for libbpf's `fmod_ret.s/` and `fsession.s/`
entries, which were missing from the codegen rule. Observe final load options
after builtin section preparation: the public program-flags getter alone does
not include the sleepable flag added by that preparation. On the retained
image, syscall-rooted tracing supplies a live trigger for these controls.
The older `vfs_getattr` fixture loads but observes no calls even with its prior
loader; keep its multi-argument load checks explicit and do not call them
executed observations. Neither slot preservation nor an attachable name proves
pointee lifetime, function equivalence or whole-image program-context parity.

The [component sleepability controls](../archive/experiments/verifier-sleepable-load-contexts/analysis.md)
expose a separate kernel entry-policy restriction: stock sleepable tracing loads
passed while identical component loads returned `EINVAL` with empty verifier
logs. Preserve tracing's original attach and sleepability contracts through the
ordinary stock checks, including field-metadata eligibility. The existing
program-context fixture now tests a real sleepable-only helper through clones,
bundles and AOT export, and retains missing-sleepability, partial-context-read
and malformed-metadata rejections. These tracing bodies are never attached.
The older ptview image lacks the current AOT request fields: its export
`E2BIG` is an image/API setup mismatch, not a context-verifier rejection.

The remaining [program-family filter](../archive/experiments/verifier-program-families/analysis.md)
also rejected stock-valid XDP and socket-filter components before verification.
Let the normal type-specific load/verifier checks decide original family
contracts, retaining component privileges and metadata validation. A prepared
image with `CONFIG_NET=n` cannot establish this difference: stock packet loads
reject too, and libbpf's feature probe changes the prepared XDP attach type.
Use the networking-enabled stock/component pair. Socket-filter test-run removes
the Ethernet header before invoking the body; its context length describes the
payload, while XDP sees the original frame. Valid packet execution, unsafe-access
rejection and trusted load/export are distinct evidence; unsafe bodies never run.

The [context-domain control](../archive/experiments/verifier-context-domains/analysis.md)
then finds the syscall call-frame region policy rejecting a stock-valid socket
scratch write. Bind that policy to the existing syscall context classification;
other program types keep their own stock field permissions and conversion.
Direct/helper input writes and frame overruns must still reject for syscall
components. Fixture functions sharing an ELF section are grouped during libbpf
iteration, so expected contracts must follow program identity rather than source
declaration order. The valid socket scratch write/read executes; trusted negative
bodies and AOT output do not.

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

Automatic layout intake must not infer a renamed type from two unrelated
names. The first discovery draft returned an empty changed-type list for a
same-symbol global whose record was renamed and changed representation. Its
host-only reproduction is retained under `l5-type-intake/unmatched`. Discovery
now refuses unmatched new/removed named records unless migration reports
supply their correspondence; explicit selected-type mode remains available
for versions with independent local type additions/removals. A changed named
pointee is handled separately from its holder's unchanged pointer cell, using
the existing BTF layout hashes. These rules do not establish complete input
images, source users or populations. The supplied-input CO-RE, side-field and
owned-epoch KVM cases run through the same ordered preparation. A second host
case kept identical BTF sizes/offsets while strengthening record alignment.
The generic source-type comparer tolerates missing alignment metadata for
interface matching, so it had hidden that requirement in layout intake.
Intake now checks direct source alignment/member contracts and refuses this
unsupported same-BTF change in both automatic and explicit modes. Source
allocation alignment is not proved by BTF's layout hash. Its before/after
host artifacts stay under `l5-type-intake/alignment`; no unsafe guest is claimed.

Automatic opaque-slot discovery initially counted one relocated access as enough
for its named type. A direct cast in another function had no local pointer debug
description, so its record GEP kept the candidate offset while preparation
reported success. `test_unnamed_owner_access_does_not_publish_mixed_offsets`
reproduced that acceptance (`results/v-l5-owner-discovery/unaccounted01.log`);
no unsafe guest was run. Preparation now considers remaining typed locals, record
GEPs and result interfaces after argument/global rebasing. A view must belong to
a completed rewrite, or the source scope needs the owned epoch. Existing raw
opaque users and complete source/population intake remain owner contracts. This
check protects shared layout compatibility and makes no program-tier decision.

The [workstream CSV](../experiments/v-linking/l5/results.csv) retains these failures,
the final Native/verified KVM pair and the scoped compiler controls. This is
field-offset relocation, not a general population, migration or alias proof.

The [automatic data-view composition PoC](../experiments/v-linking/l9/data-mappings/analysis.md)
also required a complete Native argument interface for its scalar syscall
probe. An integer placeholder failed ordinary global-call verification; a
forward-only `pt_regs` pointer passed that stage but failed the Native ABI
comparison. Compiling the actual register-frame definition from matching kernel
headers through the existing native-IR lowering lets the normal component API
load the probe as verified. The probe never dereferences that pointer. Linux
headers also define `noinline` as an attribute macro: the fixture spells the
attribute `__noinline__` to avoid expanding a nested attribute expression.
