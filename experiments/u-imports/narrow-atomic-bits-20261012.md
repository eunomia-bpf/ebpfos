# Exact-width source atomic bit updates

The compiler now lowers an unused byte/halfword LLVM atomic AND, OR or XOR
through the existing exact-width locked instruction. This addresses a real
unsupported-opcode example in WK's seven-function U cluster after inspecting
the priority CPU functions and leading loop examples. It is a generic C++
rule, with no function-name case, kernel change or source check. Annotations
added **0**, U total **1**. WK containing acceptance remains pending;
**zero original admission gains** are claimed.

Only system-scope, sequentially consistent operations qualify. The original
pointer and mask reach the matching-image descriptor; its checked access is
one or two bytes. The operation remains one LOCK memory instruction with full
ordering. It preserves volatile effects and neighboring bytes. No wider
memory access, retry loop, observed-old-value substitution or pointer fact is
introduced. Used old values, other operations/widths, weaker ordering, other
scopes/address spaces and missing descriptors retain the original instruction.
The existing field, stored-value, lifetime, nullability and caller checks stay
in force.

[CSV extract](narrow-atomic-bits-20261012.csv): **54 host cases** (12 lower,
42 refuse), each checking LLVM validity, exact pointer/span/mask ABI, retained
refused operations and repeat-pass stability. All **34** existing assembly
locked-bit controls pass. The selected original
`bpf_ebpfos_effect_atomic_and8` changes from unsupported LLVM opcode at code
generation to compiled. Its real KVM load is **not checked**: the `void *`
argument still has an unsized BTF contract, rejected at the call before body
verification, six processed instructions. No original execution or admission
is credited. The selected fetch-add16 and compare-exchange8 bodies retain
unsupported-opcode stops: they require different instruction contracts.
The prior and current compiler artifacts are recorded; these compilation
checks do not isolate an admission delta across complete compiler snapshots.

The representative C source uses all six width/operation combinations on
private writable data and retains its source NULL check. It previously stopped
at unsupported atomics; it now independently admits as a global source body,
**110 processed instructions**. Separate four-vCPU Linux KVM guests execute
that compiled body and the same C body natively: **1,024/1,024** records match,
all **64 bytes** and returns, with zero errors. The original fixture ELF is
`653af071ea35237fb3658aa006880928608cf92b714456a7e956c9de31678499`.
This is a sequential instruction-family comparison, not a concurrent ordering,
interrupt or whole-kernel execution result. The first run used the older
assembly fixture's expected-value calculation and returned test errors; its
outputs remain recorded. Correcting the test's calculation leaves the compiled
source object unchanged. A fresh compiled run and separate-native run then
pass. Earlier host build diagnostics are also retained.

Raw: `results/u-narrow-ir-bits-20261012/`, compressed sources, compiler snapshot,
plugins, selected IR/ELFs, commands, refusals, verifier/JIT output, both guest
consoles and differential records. LLVM **18.1.3**; actual private L1 image
`b08eed32ca0aa060e493d988fca405cb66a1c320ebdf7f27a6d34f61ee82a236`,
BTF/vmlinux `80371effedd7c55f22b3ae026076da3b7a857081b7ad083fe4a52e5d97d10608`;
separate native image
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Actual bytes identify the private candidate; no fixture-free kernel revision
is asserted. `identities.json.gz` records the loader inputs and executors.
Canonical IR/BTF/images stayed in place. Only selected source units were
compiled; no whole-image batch ran in U.

The preceding scoped priority investigation is retained in
`results/u-cpu-core-followup-20261012/` and
`results/u-loop-priority-20261012/`, with its rows in the same CSV. These are
host source/compilation diagnostics, not new KVM results. The two scoped CPU
compilations use the frozen preceding compiler products: ringbuf reserve
stops at real assembly callee transport, and trampoline entry stops at a GS
increment through `percpu_ref.percpu_count_ptr`. That field is an integer
with source tag checks; neither the tag check nor `inttoptr` supplies a live
per-CPU allocation. The leading local-storage cache function already has the
[indexed-store repair](indexed-gs-stores-20261012.md); this investigation
extracts its source without repeating that admission claim.

Three selected source write-table queries confirm the preceding producer
repair reaches more field-authority examples: both string helpers declare the
four-byte task fault-disable counter, and LSM entry declares the task context
pointer and saved run-context pointer slots. Their pointer value obligations
remain `maybe_null` / `unproved_pointer_origin`; effective facts remain
nullable. These declarations do not establish safe publication or lifetime.
No new KVM load of these three bodies is claimed.

The three leading loop/complexity source queries retain original source work.
The ZSTD loops consume a size reloaded from a real callee output; the memory
range loop compares a sign-extended 32-bit index with a mutable region count.
These inputs supply no new constant bound suitable for this compiler step;
no cap or termination assumption was added. The retired completed WK archive
has compact function verdict rows, and the current preparation checkpoint has
no verifier diagnostic columns. Empty filtered diagnostic projections from
those lookups do **not** mean that the 196/183 clusters disappeared.

Priority cores remain as recorded by
[WK's containing check](../../archive/history/wk-runs/wk-hubs-20261012T102613202936Z.md):
zone compiles and rejects nullable formal memory at instruction 14; ring
compiles and rejects arithmetic on a nullable untrusted descriptor at 35.
Their source does not check those pointers for NULL. Writer/construction and
publication proofs remain required. Current-task's existing annotation remains
the sole U annotation; no field was promoted by this step.
