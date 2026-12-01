# Kernel checks removed under the 2026-11-20 operator order

The question is which checks, refusals, gates and limits eBPFOS added beyond
Linux v7.1.8, and which have an approving operator sentence. The instruction is
the maintainer's 2026-11-20 sentence, recorded in `docs/user-instruction.md`:
“改成我没说的都禁止加, 去把所有我没批准的都删掉”. A design document,
case study or audit is not approval.

The starting kernel is `7538567c23`; the upstream tag resolves to
`25c76bea853d0db65b51fb4697a47cbfd9e35e76`. Their diff touches 262 files.
The CSV records locations at `source_commit`, so subsequent deletions do not
make its line numbers ambiguous. `none` means no approving operator sentence
was found. Removed entries remain in the inventory as the removal record.
Upstream checks and eBPFOS relaxations remain. Moved upstream functions are
compared with their original bodies before an added diff line is classified.

| Kernel change | Result | Verification |
| --- | --- | --- |
| `7e6e7e8a9` | Removed four component-frame compilation assertions, component-specific context admission and owner-based syscall write exclusion | Focused objects PASS1032; matching-kernel guest pending |
| `8c8269b7e` | Deleted map exclusivity gates, counters and release warnings; restored upstream map-in-map deferred freeing | Focused objects PASS1032; matching-kernel guest pending |
| `8a748c17e` | Removed transaction parameter/encoding/count/preflight restrictions and project transaction lockdep assertions | Focused objects PASS1032; matching-kernel guest pending |
| `a6aac1673` | Removed linked-register compile assertion and added native-argument register write exclusion | Focused objects PASS1032; matching-kernel guest pending |
| `bd94d027c` | Removed rule helper/context/eligibility restrictions; replaced 32 fixed slots with request-sized storage | Focused objects PASS1033; matching-kernel guest pending |
| `2803cb811` | Removed callback layout and descriptor prechecks and callable-metadata refusal; deleted unused checked-value allocation | Focused objects PASS1033; matching-kernel guest pending |

The November20 09:00UTC cut is kernel
`d7eaa641dce97edca5fe3d2649ed9a9c2659511c`, pushed before the cut, with100
kernel commits after the starting pin. The inventory records373 original
source sites:339 removed,27 retained KOperation instruction-semantic
recognizers,4 retained protections,2 upstream relaxations and1 explicitly
`remaining in final image` item without approval. It does not claim that every
added refusal was eliminated. All58 job observations1031–1088, including failed
attempts, remain in results.csv. Focused object and host controls are distinct
from the matching-kernel boot and definition census, which have yet to run.
CORE owns the parent kernel pin and the subsequent single isolation image
build after the cut kernel's protected boot passes. Measurement definitions
and census settings are unchanged. The per-step entries below are historical
progress records at their stated source revisions.

The will census reuses `/workspaces/store/trees/edit-loop-native/units`.
Its existing `compilation.json` rows contain id, stage, object, error and
function fields; they do not supply a kernel source revision. The retained
stage recipes name their inputs and passes, not a source commit. They are not
evidence that this corpus was regenerated at the cut. The census will label
that retained lowered corpus with the cut checker; it does not establish that
old generated code lost every removed producer check or that CORE's new
isolation image contains these exact definitions. The corresponding new
isolation publication is the input for the next C5 result. Current mutable
Native files do not fill the missing historical source observation.

Map admission acquisitions had already been removed in the starting source,
while mmap and iterator/map-in-map release bookkeeping remained. Removing this
policy includes removing those unmatched release paths. The inner-map reference
still uses upstream's `free_after_mult_rcu_gp`/`free_after_rcu_gp` selection and
`bpf_map_put`; map lifetime is not replaced by an immediate free.

Object confirmation uses `kops-proof-objects` in the existing KOPS make include,
with `KOPS_KERNEL_OBJECTS` selecting the affected source objects/directories.
The temporary `kops-kernel-objects` recipe used by job 1032 was folded into that
existing target. It uses the retained Native compiler flags and sole build tree;
there is no second object-build implementation.

Initial object job 1031 stopped before compilation because `MAKEFILES=...` was
passed as a step rather than through the environment. Its raw output is retained
at `raw/steps-kernel-check-removal-20261120`. The corrected job passes the make
include through the environment. The wrapper's `image` target receives only
`IMAGE_TARGETS=kops-kernel-objects`; it selects no image build or image boot.

The upstream `__text_poke` byte-comparison `BUG_ON` was moved to the Native
backing by the project. Its two-page form was a relocation of upstream behavior,
not an added eBPFOS refusal. The later `b0019be04` removal is therefore recorded
as an upstream relaxation under the maintainer's November14 sentence, rather than
as deletion of an unapproved added check. Similarly, changing
`BPF_REG_FP + 1 != MAX_BPF_REG` to `BPF_REG_FP >= MAX_BPF_REG` relaxes an upstream
compile assertion and stays.

Job 1032 succeeded on `a6aac1673` in 12.39 seconds: parallel Kbuild of
`kernel/bpf/`, `kernel/ebpfos/`, `arch/x86/kernel/alternative.o` and
`arch/x86/kernel/text-poke-epoch.o`, 16 workers and a 12 GiB queue budget.
It linked no kernel, base or image and ran no guest. This is compilation
evidence for the first four kernel commits, not a verifier verdict.

Further pushed changes: `2ea32d4b9` and `d7cc29618` remove native publication
eligibility checks; `c66b19d34` removes generated PLT context gates and CFI/PLT
configuration exclusions; `7331432a0` removes per-CPU alias preflight, option
combination admission and duplicate alias-tag refusal. The upstream kallsyms
ambiguity check and malformed-input parser failures stay: both exist in
v7.1.8, although the project moved their implementations.

Job 1033 succeeded on parent `278faabd6d`, kernel `d7cc29618`, in 33.49 seconds,
including the x86 JIT and resolve_btfids/libbpf with the retained Native compile
flags. Submission requested `509eb6daef`, which was rebased before execution;
the worker recorded that it built HEAD. These actual worker-log identities
correct the preliminary attribution and appear in results.csv.

The later changes remove optional native-contract generation as a kernel-BTF
admission gate (`0407beb06`), the unnecessary post-verification resource-check
traversal (`4b8adca55`), project field obligations and per-CPU layout preflights
(`d779779a6`), and unused contract checkers (`5d8800e0b`). Native pointers with
unknown extent retain a zero-byte descriptor (`a4262d7f7`); their later accesses
still enter the ordinary verifier. Final object confirmation and census remain
pending for these later commits.

`23cff3f50` removes format/offset admission from the trusted native-record
accessor and predicted-ID equality gates in per-CPU BTF generation. KOperation
semantic matchers retain their own approved proof preconditions. The ordinary
BTF constructors still report their own operation failures.

`00ee4b2ef` removes the additional pointer-register warning, the two-generation
admission predicate and an unused variadic compatibility checker. `3a91bbd61`
removes native/syscall kfunc domain filters and operations-storage eligibility.
Ordinary function registration and actual symbol lookup remain.

The CSV also records open items with `pending review`. In particular the
operations map's unimplemented helper-update/delete methods and the custom
branch encoders still need resolution. This is not the complete 262-file
inventory or a final handoff. No approval is inferred for those open entries.
The next confirmation first compiles the latest BPF/JIT/BTF source in the shared
build; the verify-only census follows the complete sweep. No image is built.

Job 1034 reached the BTF tool compile and stopped on a const-qualification
mismatch in the new absent-DATASEC clone. Kernel `d98cc5055` corrects the call
to libbpf's borrowed-base API. The original failure remains in results.csv and
raw output; the same object range is retried before a census or handoff.

Retry 1035 succeeded on parent `b620c8192b`, kernel `d98cc5055`, in 22.33 seconds
with 16 workers and a 12 GiB budget. This confirms compilation of the latest
changes in the BPF/eBPFOS directories, x86 JIT, modified text-patching objects
and BTF tools. It ran no guest and provides no new definition-level verdict.

The present guest base predates this sweep. A census on that base would not
validate the new verifier. The final verify-only confirmation must name a guest
kernel actually built from the completed sweep; it must not substitute an old
base's labels for that evidence. KOPS has requested no base or image build.

Kernel `13fb13ae9` removes the operations map's unsupported update/delete
methods. Helper updates and syscall updates use the same existing implementation.
An empty update restores original callbacks, while deletion also removes the
queryable entry. Replacement releases the old map references and retains previous
code journals until the map's final release; cached older bindings can still name
those programs. The existing code-retirement mechanism owns their eventual release.
Kernel `47c7bab4c` admits the operations map to the existing sleepable map path.
No additional context or permission gate is introduced.

The existing operations fixture has a `--map-methods` mode for real helper
update/delete effects, reinsertion and old-program retention after closing its
original descriptor. The existing KVM test accepts `methods_only=True`; it does
not run the historical publication-refusal matrix in that mode. The additional
object target compiles the product objects and checks the controller's syntax;
the real KVM run still requires the new guest kernel.

KOperation descriptor null guards, the size-coercion early return, and compiled
instruction preservation remain. The inventory quotes the maintainer's November13
inline-assembly instruction for those protections. At the starting kernel,
`bpf_validate_kop_proof_seq` already returns zero; this sweep makes no additional
claim that this separate helper validates a proof sequence.

Rule version storage now follows the requested count at create and update;
removing the fixed 32-element arrays does not replace them with another cap.
Callback binding retains a loaded program's ordinary entry as its default and
uses a named compiled export when available, rather than rejecting missing
project callable metadata. The complete audit and verify-only census remain
pending; CORE's image build is not ready for handoff.

Job 1036 compiled kernel `47c7bab4c` on parent `e7ec3e800a` and checked the
operations controller syntax successfully in 9.37 seconds, with 16 workers and
a 12 GiB budget. The new map-method behavior still needs an actual guest run.

`9de9c2943` removes the whole extra storage VAR/DATASEC filtering pass, including
its ELF extent, overlap, flexible-tail, depth and reconstructed-ID admission
conditions. Ordinary BTF construction and per-CPU layout generation remain.
`162729012` removes the added operations-map capability classification and the
kernel-pointer refusal on kernel-rule link creation. `b0019be04` removes the
Native text-backing comparison BUG_ONs and the new native-call trampoline
position warning/refusal. These checks had no approving operator sentence.
The custom fixed-width branch encoders and remaining source scope are still
under review; the inventory is incremental and CORE has no final build handoff.

The PLT no longer rejects a destination outside rel32 range. Kernel
`9b38a2924` reuses the entry encoder for near jumps and emits a 15-byte
RIP-relative absolute jump otherwise. The latter preserves registers and flags;
its NOTRACK prefix keeps the replaced direct branch's landing-pad behavior.
Allocated stub capacity includes the larger leaf. This removes the PLT's
`-ERANGE` admission path rather than truncating a destination. The existing
host entry-slot fixture now includes both forms and actual host execution;
its queued confirmation is pending and is not a guest result. Original caller
slots still retain two open displacement constraints because their existing
instruction has a fixed width; changes must preserve its opcode and neighbors.

Job 1037 succeeded on parent `bf6d73d34f`, kernel `9b38a2924`, in 25.34 seconds,
with the same 16-worker/12 GiB budget. It compiled the changed objects/BTF tool,
checked the operations controller, and ran 44 entry-slot host controls including
near and absolute jump execution. No guest or image ran.

`2a298e208` removes the additional native aggregate scalar-depth and by-value
storage-size cutoffs. `b3974209c` gives AOT relocation records owned complete
symbol strings and frees those strings on request cleanup, removing the fixed
record-name refusal. The existing export control now exercises actual record
functions with 1,024-byte names, growth beyond 32 records and a failed string
allocation, alongside its existing cleanup checks. Confirmation is pending.

Job 1038 compiled kernel `b3974209c` and passed the 44 entry controls, then
stopped before host-test collection because `/usr/bin/python3` lacks pytest.
The existing full-test interpreter has pytest/xdist; the retry selects that
interpreter explicitly. This failure is infrastructure, not a kernel verdict.
A subsequent source review also removed the last entry-preparation FUNC-kind
admission predicate; that source change needs object confirmation as well.

Retry 1039 compiled kernel `b47c02e95` and checked the controller successfully.
The focused host test then reached its C fixture and failed because the fixture
lacked the `u64` typedef used by the actual record implementation. The fixture
now declares that kernel integer type. The next job retries only this host test;
the already successful kernel object confirmation is not repeated.

Job 1040 passed the existing export host-test node on parent `a087d55d0a`,
kernel `b47c02e95`, in 43.42 seconds. Its actual record code retained 1,024-byte
names across vector growth, owned a copy independent of caller storage, and
released names and the vector after normal completion and a string-allocation
failure. The same node's existing worker/transport controls passed. These are
host diagnostics; all guest and definition-verdict columns remain zero.

`0e4565b79` deletes unused native byte-range and input-relative-result contract
checkers, including their depth, extent and qualifier restrictions. The native
ABI planner now reads the BTF argument prefix directly rather than adding a
separate prototype/ellipsis-shape refusal. Upstream BTF parsing and normal
verifier operand checks still supply their original errors. The final focused
object confirmation follows these last source changes.

`3caaa9ee6` removes mandatory BTF naming for AOT export: BTF function names
remain preferred, with the existing registered program name or object name
as the fallback. Address binding passes borrowed complete BTF strings directly
to the owned relocation record; kallsyms retains its upstream name interface.
The constant-pool lookup key is allocated at its actual length. A map without
a BTF binding allows the existing address namespaces to try resolution. No
function is relabeled by these export changes. The existing host control also
covers name selection with and without BTF and with long BTF names.

Job 1041 caught two immediate-binding resolver calls left at the prior signature
in kernel `3caaa9ee6`; `6ad3fcf1a` updates both and carries their BTF symbol
strings without a fixed intermediate copy. Fixed-width request fields retain
all their bytes in a terminated local view. The failure is retained.

`44c822150` removes the operations helper's unconditional NULL result by
sharing the existing value lookup; the standard helper representation of an
absent key remains NULL. The existing `--map-methods` control now checks lookup
presence before deletion and absence afterward. Its real guest execution is
still pending the completed-sweep kernel artifact.

Job 1042 passed on parent `554d035a65`, kernel `44c822150`, in 52.45
seconds, with 16 workers and a 12 GiB budget. It compiled the BPF/eBPFOS and
x86 JIT/text-patching objects plus BTF tools, checked the operations controller
syntax, and passed the existing focused export host-test node. This includes
the actual optional-name chooser and complete-name allocation/cleanup code.
No kernel link, image/base replacement, guest run or new verifier label occurred.
The duplicate summary row for job 1036 was consolidated; its raw is retained.
Job 1041 wall time is corrected from the queue receipt to 16.30 seconds.

Kernel `d4d5191a8` removes the separate AOT twenty-pass ceiling and final
positive-length equality refusal. Sizing runs until the JIT reports a fixed
point; export records the positive length the final JIT actually returns.
Real JIT failure returns still propagate. The existing host control exercises
the actual sizing loop with convergence after 25 calls, a real negative sizing
return, a changed positive final length, and zero/negative final returns. These
controlled JIT responses are diagnostics of the export wrapper, not kernel
execution or instruction-semantics proofs. Confirmation is queued next.

Job 1043 passed x86 JIT object compilation and the extended export control on
parent `61702ebd84`, kernel `d4d5191a8`, in 41.31 seconds (16 workers,
12 GiB budget). Both late convergence and actual negative JIT responses were
exercised. No guest ran.

The existing operations KVM node now also consumes the shared `--guest-config`
argument mapping: its argument list takes `--inputs <prepared-directory>` and
`--methods-only`. The emitted run config records that mode. This makes the
prepared method check runnable through the existing pytest command when its
new-kernel inputs are available; it does not build those inputs or an image.

The result table also includes the original runner-argument failure1031 before
compilation. Its actual parent/kernel identities come from the worker log.
Job1036 had two descriptions of the same observation; the summary now retains
one row using its existing job/revision/raw-path identity. Both summaries'
history and all raw remain available.

The current inventory remains incremental. Its two explicit open entries are
the fixed-size entry jump and original caller displacement encoders; a short
conditional branch cannot be widened by overwriting its following instruction.
The PLT path has allocated space for its absolute form and has already been
fixed. Further review must distinguish actual upstream operation failures and
positive ABI/type classification from extra project admission predicates; an
observed safety property is not an approving operator sentence. No final
upstream-diff-completeness claim or new-kernel census is made here.

Source-attribution correction, November20 04:15 UTC: comparison against the
complete upstream `__text_poke` body confirms that the two Native-backing
comparisons removed by `b0019be04` replaced upstream's `memcmp(addr, src, len)`
assertion. They were previously described as added checks in a later progress
paragraph. Their source remains relaxed; the CSV now distinguishes those two
upstream relaxations from unapproved additions. This changes the audit
classification, not a measurement definition, source instruction or verdict.

Kernel `f3533b8a3` removes the entry and caller rel32 fit refusals. The actual
x86-64 core text, module text, ftrace and BPF execmem ranges all lie in the
existing kernel text window (`arch/x86/mm/init.c`, `pgtable_64_types.h`, and
`kernel/bpf/core.c`). The fixed entry encoder uses the same rel32 encoding
as upstream `__text_gen_insn`, which has no rel32 admission test. Allocated
PLT stubs still select their near or complete absolute form without refusing
a destination. The existing host fixture covers both directions at kernel
window extremes and still executes both PLT forms. The original one-byte
caller case remains explicitly open; neighboring bytes and its opcode stay
unchanged. These source facts do not replace a new-kernel guest run.

Job1044 passed on parent `841f04be62`, kernel `f3533b8a3`, in 7.27
seconds: eBPFOS objects, operations controller syntax and48 entry host controls.
The four added controls reconstruct both entry and caller destinations at the
kernel executable window extremes. The existing near/absolute and conditional
branch controls also passed. No guest or new definition verdict occurred.

`379aa912b` removes the residual hidden-result exit traversal, which could still
fail on a project record-layout query even though its stable-storage validator
had already become a success stub before this sweep. It also deletes that
stub and inactive origin/provenance comparisons whose two arms both returned
success. Ordinary register-read checks, nullable precision propagation, upstream
return handling and KOperation protections retain their current behavior.
The CSV distinguishes the traversal's actual failure path from inactive code.

`4a981ccab` removes additional native pointer-word layout refusals on unresolved
or zero-stride array elements and unresolved embedded member extents. Such a
query supplies no pointer-word descriptor for the unknown span; it grants no
pointer capability and no fabricated memory extent. The enclosing ordinary
BTF/ABI operations and verifier still report their own results. This is the
same conservative descriptor treatment used for unknown native pointee sizes,
not an extra ordinary-code admission rule. Focused object confirmation follows.

`55452a544` removes the separate operations-anchor VAR-kind preflight. The
existing source storage lookup and ordinary record-size operation remain.
Unknown or zero-stride array-element layouts now contribute no callback-field
descriptors instead of refusing the whole map; other known fields and the
original table remain. The normal BTF resolver's ERR_PTR result is treated as
unknown metadata in that enumeration, so an unresolved size is not used as a
stride. No new admission predicate or call-path check is added.

Job1045 confirms the result-metadata removals through55452a544: actual parent
c7b559dfec, BPF/eBPFOS objects and operations-controller syntax,9.37 seconds,
16 workers and12GiB. No guest or image/base build was performed.

Kernel eab6ab21d removes the instruction-service program-domain filters and
the shared component/sleepability/program-type predicate. Five wrappers had
already become inert after removal of their common filter; the other filters
still denied services based on component status, attach/program type or
sleepability. The approved KOperation instruction semantics do not approve
these separate domain-admission policies. BTF registration and exact semantic
descriptors remain; opcode/payload checks, proof expansion, faithful native
emission and its architecture requirements are unchanged. This also removes
the stale header comment claiming deleted native-closure checks were mandatory.
The full upstream-diff inventory is still in progress.

Job1046 PASS: actual parent55b9b282f8/kernel eab6ab21d,5.45 seconds,
16 workers/12GiB, eBPFOS objects and controller syntax. This confirms the
domain-filter deletions without a kernel/image/base link or guest.

Kernel a7eb33391 removes a separate tracing-context denial for a formal marked
unused by the target verifier. It restores the ordinary BTF-context path.
Unknown/zero-stride native array metadata now yields WALK_SCALAR rather than
refusing verification; it supplies no pointer identity or capability.

Kernel8d0d97c22 removes the module-noinstr section policy that bypassed an
available existing entry reservation and forced caller rewriting. All sections
now use the same reservation lookup, with the existing caller mechanism when
no reservation exists. Kernel161e4baee deletes an inactive two-register return
admission traversal, including writer-presence, branch-bypass and instruction
shape conditions; it had no caller. Instruction-semantic descriptors stay.

Additional scope reviewed here includes the non-x86 text-poke signature
adapters; ordinary subsystem owner/lifetime hooks in fs, socket, scheduler,
fork/exit/namespace/cgroup and io_uring; module-section allocation/finalization;
and script section/exception relocation handling. Operation allocation errors
and errors returned by existing module/BTF APIs are not independent admission
policies. Upstream btf_populate_kfunc_set already contains the count-overflow,
filter-count and duplicate module-hook conditions; their moved forms are not
project additions. The overall262-file source review is still in progress.

Job1047 PASS: actual parent6d3aa55b39/kernel161e4baee,7.26 seconds,
16 workers/12GiB, BTF/eBPFOS objects and operations-controller syntax.

Kernels5e9575fbe and cac9143af remove inactive record-value and scalar-stack
validation traversals, plus optional argument-metadata admission: extra
global buffer-span/count traversal, literal-NULL global-memory predicate,
optional native arg:sz memory-span refusal, and inactive scalar maximum,
alignment/address validators and negative-metadata-reader adapters. Writable
arguments still invalidate stale caller stack facts. The standard upstream
kfunc memory/length path and native operand transport remain. Removing these
optional declaration checks is not a proof of those declaration preconditions.

Kernel65e0ecf34 removes the inactive field-authority validator and its callers;
the former pointer-value-store validator is reduced to the field-kind query
that its callers actually consume. Kernel2d25f123b removes the separate
component-marker precondition for native instruction matching and the added
KOperation opcode's participation in the ordinary-call capability gate.
Architecture/opcode/ELF/recovery semantics and the original ordinary-call
capability check remain. No compiled instruction or native call path changes.
Confirmation for these latest verifier-only changes follows.

Job1048 PASS: actual parent17d2aa17e8/kernel2d25f123b,9.37 seconds,
16 workers/12GiB. This compiled the changed verifier object, with no guest.

Kernel fd662c107 removes the extra call-exception metadata preflight before
JIT emission and its two inactive instruction/subprogram traversals. The CFG
annotation remains a non-refusing note; actual JIT emission still uses the
existing recovery decoder. The inactive loop-contract error adapter is also
replaced by its metadata note. Kernel cceb99587 removes unused field-authority
load metadata: its copy/allocation failure could still reject a program even
though no authority checker consumes the bytes. The auxiliary list and cleanup
are removed; the UAPI fields remain accepted for existing producers. Empty
trusted-load and native-attribute checking remnants are removed too.

Job1049 PASS: actual parent7b94f3a719/kernel cceb99587,16.61 seconds,
16 workers/12GiB. BPF/eBPFOS/x86 JIT objects and operations syntax confirm
the annotation and public auxiliary-header changes without linking an image.

Kernel06de098cb removes the remaining text-reservation policy plumbing from
ftrace/kprobes, direct-entry publication, PLT preparation and task views.
The policy's conflict checks were already absent at7538567c23; its unused
records/address lists still allocated and could fail, and the no-dynamic-ftrace
stub still refused nonempty reservations. All policy declarations, stubs,
allocations, list bookkeeping and consumers are removed. Existing stock
ftrace_text_reserved, tracing/probe registration, source-module ownership and
actual text publication remain. Confirmation for this deletion follows.

Job1050 failed at11.49 seconds on actual parent43e51282e2/kernel06de098cb.
The requested direct ftrace.o target is inapplicable to the retained config:
CONFIG_FUNCTION_TRACER is unset. Its first errors are undeclared ftrace_stub,
FTRACE_OPS_FL_STUB and incomplete ftrace_ops. CONFIG_KPROBES is enabled.
The product BPF/eBPFOS/JIT objects compiled in the same run, but the overall
result is a failure, not a completed confirmation. Retry keeps the actual
configuration and selects its related objects plus kprobes.o. The enabled
dynamic-ftrace source path is not claimed compiled; no config/image build or
configuration switch is performed to conceal that limit. Raw failure stays.

The inventory now explicitly names the27 native instruction-proof recognition
predicates as retained KOperation semantics, alongside the four earlier
protection rows. Their approval is the maintainer's November13 instruction
about inline assembly, not a design/case-study citation. These predicates
recognize bytes, operand effects, control flow and actual exception/alternative
semantics for a proof; unsupported forms keep the existing trusted route.
They do not impose a program-domain or publication policy on ordinary code.
This records the scope retained by the deletion campaign; it reports no newly
proved definition and does not assert the complete source audit is finished.

Job1051 PASS on actual parent15376d992f/kernel06de098cb,3.34 seconds,
16 workers/12GiB. The selected BPF/eBPFOS/x86 JIT/kprobes objects and controller
syntax pass in the retained configuration. CONFIG_EBPFOS_KOPERATION,
CONFIG_EBPFOS_ENTRY_LINK, CONFIG_EBPFOS_PTVIEW and CONFIG_KPROBES are enabled;
CONFIG_FUNCTION_TRACER and CONFIG_EBPFOS_PLT are disabled. This is explicit
conditional-path scope, not a claim that the ftrace-enabled or PLT bodies were
compiled. Their outstanding confirmation cannot be hidden behind this result.

Kernel5fd555687 removes a remaining refusal from optional permanent-readonly
result metadata. Failure of its extra BTF target query leaves that result
unclassified instead of failing function preparation. No missing type identity
is invented. The ordinary verifier can still decide the actual instructions.

Job1052 PASS: actual parent e075ab1aa1/kernel5fd555687,6.35 seconds,
16 workers/12GiB, changed BTF object.

Dormant-branch controls reuse one response file derived from the retained
kprobes.o compiler command, removing dependency/output options and using
-fsyntax-only. Separate parallel compiler invocations activate only the ftrace
or PLT branch being inspected. They write no object and change neither the
retained configuration nor an image/base. Job1053 stopped before parsing:
KERNEL was relative to the repository, while the syntax recipe changes to
the build directory. The recipe now expands the source path to an absolute
path before changing directories. The1.24-second failure is retained.

Job1054 stopped at the enabled x86 ftrace header: the retained disabled-tracer
command omits Kbuild's -DCC_USING_FENTRY/-mfentry pair. The ftrace control now
uses that actual compiler feature pair, as kernel/Makefile1044-1047 does.
The grouped syntax target runs its three compilers with parallel make inside
one pipeline step, preserving the pipeline's serial stage ordering. The
1.24-second setup failure remains recorded; no product source was changed.

Job1055 ran all three syntax controls in parallel. The PLT entry and view
translation units passed; ftrace.c reached its body and lacked the declaration
for synchronize_rcu_tasks_rude. FUNCTION_TRACER selects TASKS_RUDE_RCU in
kernel/trace/Kconfig235-243, so the ftrace control now includes that standard
feature dependency. The3.34-second aggregate failure stays. Only the ftrace
control needs retry; the passing PLT controls are not repeated. Job1054 actual
parent is corrected to cb317e4551 from its worker log after the shared rebase.

Job1056 PASS: actual parent2ee78fdc3e/kernel5fd555687,2.44 seconds,
enabled dynamic-ftrace syntax with its stock fentry and task-RCU dependencies.
Together with the successful PLT entry/view syntax in1055, the changed dormant
source branches now have compiler syntax confirmation. This is not an enabled
configuration object/link or a KVM execution result. The retained .config mtime
is2026-11-18 12:16:45 UTC; Native bzImage/vmlinux remain at November18 11:58 UTC.
No configuration, base or image was rebuilt, copied or switched in this turn.

Current intermediate tip is5fd555687 (50 kernel commits after7538567c23).
The255-row inventory has221 removals,27 retained instruction-semantic
recognizers,4 retained protections,2 explicitly identified upstream relaxations
and1 pending original rel8 caller-displacement case. An unavailable short
displacement is not silently truncated, nor is an unperformed publication
reported successful. Full upstream-diff completeness and the matching-kernel
verify-only census remain unfinished; this is not CORE's final build handoff.
The measurement definitions and frozen census settings remain unchanged.

The remaining ordinary-code review found a live RCU scope restriction.
Kernel fe61c4b5a restores in_rcu_cs to the upstream expression: explicit RCU
locks, active locks or a non-sleepable state. The project had added a component
marker exclusion, which changed pointer qualification and could cause ordinary
access refusals. Its native-RCU obligation propagation pass, fields and copies
have no remaining consumer after the earlier native binding-gate deletions and
are removed too. Kernel239360001 removes their stale field comments. This
restores the upstream verifier answer; it does not prove a separate native
caller's RCU discipline. No extra protection is inferred approved.

Kernel2decaef1f deletes the inactive component context-range validator and its
two caller adapters; the helper already returned success at7538567c23.
The normal upstream context access and register/memory routines remain.
Configured object and enabled-branch syntax confirmation follow this batch.

Job1057 passed in18.40 seconds on actual parent73fb18d2cb/kernel2decaef1f:
configured BPF/eBPFOS/x86 JIT objects, controller syntax, and enabled ftrace
and PLT syntax controls. Kernelad53b40c8 then removes the unused per-call RCU
bits and assignments left by the deleted propagation pass. Kernelc5225f180
replaces the fixed256-byte generated native prototype name with an allocated
full name; names beyond the old cutoff can participate in optional BTF
metadata generation. Allocation failure keeps the existing optional-metadata
behavior. These last two source steps need focused compilation confirmation.

Job1058 passed in16.30 seconds on actual parented39318596/kernelc5225f180,
including the BTF tool and configured objects plus dormant feature syntax.
Further review removed the libbpf entry-options zero-tail admission gate,
expanded objtool noinstr validation, unused module export exclusion helper,
and an extra same-named module section refusal. The init-subsection
retpoline exemption is an existing relaxation and remains (98d5cd84a).

Native padding remains an unavailable-byte fact for the approved KOperation
instruction semantics. Ordinary direct/helper stack reads now have the same
privileged uninitialized-stack permission as upstream, instead of rejecting
solely because the new padding state bypassed that permission. The inactive
ordinary input-width calculation and an unused input-derived result witness
comparison are deleted. Other state comparisons model still-live register
facts; a failed pruning comparison explores another state rather than directly
refusing a definition. Focused compilation follows these changes. Definitions
and census settings remain unchanged; no guest load or image build occurred.

Job1059 passed in25.34 seconds on actual parent30dfb81e88/kernel0d345a1ad,
including module objects, libbpf, objtool and the enabled feature syntax controls.
The next metadata step removes seven project traversal cutoffs and the extra
scalar-context domain policy. Actual BTF/type interpretation remains; a record
comparison does not invent a layout or a field extent. The existing BTF host
fixture now exercises96 qualifiers,40 array dimensions and24 scalar wrappers.

The starting kernel7538567c23 already has an unassigned trusted stack depth
for a non-native-frame subprogram: the November4 refusal deletion also removed
the legacy size-array copy. Kernel0c8dd75b9 restores optional successful copies
and uses each subprogram's own existing depth otherwise. Native compiler frame
metadata takes precedence. Missing, partial or unreadable optional legacy input
does not refuse a load; it retains that existing fallback. This adds no size cap
or frame admission gate. The existing export host-test node executes the actual
assignment region with native/legacy/missing/unreadable inputs and multiple
subprograms. This diagnostic does not execute a complete verifier or guest.

Job1060 passed in64.51 seconds on actual parentff5f97bd9d/kernel0c8dd75b9:
configured objects and BTF tools;247 real BTF metadata controls; the existing
export test node passed in40.60 seconds, including the trusted-frame assignment
region. No new pytest node was added. The actual guest/census remains pending.

Kernel74de41310 removes the extra replacement-only noreturn target policy;
4e3d58de8 removes three further native BTF query recursion ceilings. Kernels
e73cd13f5/fa8559bb1 remove inactive retirement/stopped-code/ownership scan
interfaces, callbacks and unreachable refusal/retry branches. At7538567c23
these scan adapters already returned success; the code-address predicates
therefore did not execute. Retirement's existing RCU and Tasks RCU grace
periods, program/module references, real publication errors and their retry
handling remain. The compatibility range entry remains non-refusing. These
deletions do not establish sleeping-frame or escaped-pointer lifetime proofs.
Configured objects and enabled PLT syntax need confirmation after this batch.

Job1061 passed in11.48 seconds on actual parent6340deb21a/kernelfa8559bb1:
configured verifier/BTF/eBPFOS objects, controller syntax, and enabled-feature
syntax controls. Kernela54d02aad then deletes the unused arch_prepare_bpf_call
marshaller, its declaration and weak fallback: its generated callback-result
test/fallback branch has no active caller. Kernel2c77a83f1 removes unused native
call-context obligation bits and the borrowed-RCU invocation adapters left
after their publication consumer was deleted. The ordinary upstream recursion,
RCU, run-context and statistics paths remain. Kernela9df9abec removes stale
contract/stack-scan comments; these source steps need compilation.

The current CSV consolidates three duplicate padding/witness descriptions and
one two-stage name-buffer removal into one row per original source location.
The name-buffer row retains both steps:0407 removed whole-BTF refusal, c522
removed the remaining optional-metadata cutoff. Earlier commits and every raw
job observation remain available. Current inventory is298 unique locations.

Job1062 passed in18.42 seconds on actual parentb482e73ae6/kernela9df9abec:
configured BPF/eBPFOS/x86 JIT objects and enabled-feature syntax controls.
Further invocation review found that the new BPF_TRACE_REPLACE path inherited
the stock tracing runtime skip-test bytes. Its dedicated __bpf_prog_enter_body
sets the run context and returns bpf_prog_start_time, which is always nonzero;
it has no recursion-skip outcome. Kernel9639e9de4 omits that test/conditional
branch when emitting a body replacement. Ordinary upstream observation paths
retain their guard; run-context setup/restore and statistics pairing stay.
The CSV cites the added replacement call at original4279, rather than calling
the pre-existing upstream emitter a project-added check. Current inventory is
299 unique locations; the latest x86 change needs focused compilation.

Job1063 passed in5.45 seconds on actual parentfb050fee74/kernel9639e9de4,
confirming the changed x86 JIT objects. Kernel049112935 deletes the unused
publication nullable-argument query and its extra module-namespace refusal;
the verifier still acquires its actual BTF/module reference during argument
preparation. The orphan publication-only unused-argument predicate is removed
next. No pointer identity is invented to replace a failed real type lookup.

Job1064 passed in16.31 seconds on actual parentd5ed02a5e0/kernela722dceaf,
confirming configured BPF/eBPFOS/x86 JIT objects after the readback deletion.
Kernel66bc070c2 restores upstream modpost section-check classification: the
project had broadened mismatch checks to suffixed special-text sections.
This removes the added checker scope while retaining actual linker placement
support in the linker script. The modpost source now matches upstream in this
file; its host-tool compilation is the next focused confirmation. Current
inventory is304 unique original locations, with the rel8 case still open.

Job1065 passed in3.34 seconds on actual parent29c344dcd7/kernel66bc070c2,
compiling and linking the host modpost tool in the retained build tree. This
does not link a kernel, base or image. Kernel9a5e3c7fa removes an inactive
pointer-view admission traversal whose page-table lookup results were unused;
the complete pointer update still goes to the same publication visitor.
The orphan publication-only predicate at originalbtf.c:8504 is now separately
indexed undera722dceaf. The inventory has306 unique source locations. The final
pointer-view source step needs its focused object confirmation.

Job1066 passed in6.36 seconds on actual parentc2fe091a8a/kernel9a5e3c7fa,
compiling the configured BTF and pointer-view objects. All ten focused jobs
1057–1066 in this turn passed, and all36 observations1031–1066, including the
earlier failures, remain in results.csv. The kernel source tip9a5e3c7fa is
pushed (76 commits after7538567c23); the parent pin remains753 for CORE.
The306-location inventory has272 removals,27 retained KOperation semantic
recognizers,4 retained protections,2 identified upstream relaxations and1 open
original rel8 caller encoder. Duplicate original locations have been merged.
Full upstream-diff completeness remains under review. This is an intermediate
source report, not the final CORE build handoff or a guest/census result.

The rel8 entry is an actual one-byte encoding failure at publication, with
no approving operator sentence recorded. An arbitrary replacement address
does not fit that field. Silently truncating it, overwriting following live
instructions, replacing it with a kernel BUG or reporting successful
publication without the update would change the operation. The inventory
keeps this unresolved rather than calling a safety argument maintainer approval.
No Native, base, kernel image or configuration was built or switched. A
labels-only census still needs a matching produced guest kernel; the retained
November18 image cannot confirm these source removals. Census definitions and
settings stay as they are. New guest loads and newly verified definitions:0.

The descriptor-header review found two more inactive admission traversals in
koperation_native_arguments.h. They scanned the full program for capture
ordering and branch reentry, but neither their capture index nor their branch
displacement had a remaining consumer at7538567c23. Kernel1ace35d4d removes
both scans; proof instantiation, descriptor bindings and emitted native bytes
stay as before. A stale frame-address comment that still claimed excluded
tail-call/exception contexts is corrected. The current inventory has308
unique original source locations; focused koperation.o compilation follows.

The retained-binding review found three remaining context vetoes. The
ordinary task-decision query ignored an existing binding outside task context;
the PLT query also ignored it on a kernel thread. Operations owner preparation
added another in_task/user-mm condition before querying. Kernel65dadb522
removes those vetoes. A captured PLT request still owns its existing binding
through the same enter/leave and reference operations; an unbound query still
returns NULL. Allocation-mode selection and actual binding transport remain.
The existing syntax-control targets gain the PLT task branch with its Kconfig
Tasks RCU dependency, without changing the retained config or building an image.

Jobs1067 and1068 passed on the committed sources above, in4.25 and5.45seconds
respectively. Job1067 compiled koperation.o;1068 compiled rule_tasks.o and
operations.o and syntax-checked the enabled PLT task branch. These are host
compilation diagnostics. New guest loads and newly verified definitions:0.

Kernel0fcee0025 removes three remaining fixed native metadata name buffers.
The implicit-argument prototype lookup now constructs its complete _impl name.
Source function and symbol lookups copy the complete selected name into sized
storage; their November4 length refusals had already gone at7538567c23, leaving
unbounded copies into fixed arrays. Optional alias-tag query errors now use
the existing default symbol-name path, just as absent optional tags do. Actual
allocation and final symbol lookup failures remain operation errors; no new
name eligibility rule or cutoff is introduced. Focused BTF/verifier object
compilation follows, with the retained configuration and image unchanged.

Job1069 passed that compilation in9.38seconds. Kernela98d6182b then restores
the upstream nonpointer argument refusal condition to its original tag bits;
project callback/count/readonly/address/offset annotations no longer expand
that condition. Upstream pointer-tag validation remains as written.

The maintainer's06:18 decision sets the sweep cut at09:00UTC onNovember20.
The cut is the last kernel commit pushed by then; open CSV entries at the cut
will be marked `remaining in final image`. Right after the cut, KOPS builds
the sole verify-only kernel at that pin on will and performs protected boot,
then records its result in coordination.md. CORE moves the parent pin and
submits the single04-isolation image build after boot passes. The label-only
census follows at the cut pin. Until the cut, changes are deletions and only
the lowering needed by those deletions. This supersedes the earlier order in
which a matching guest artifact would first have to come from CORE.

The remaining short-displacement item is the original
`entry_slot_instruction.h:52` inventory row. Current
`function_entry_calls.h` records the decoded instruction's actual immediate
width; `function_entry_slots.h` publishes that width and propagates the
encoder's failure as `-ERANGE`. The one-byte case therefore still refuses an
unrepresentable replacement destination. It is not approved. Truncating its
destination, overwriting adjacent live instructions or claiming a skipped
caller was updated would not implement the requested deletion. Implementation
follow-up is recorded for after the three builds; the cut records the item as
remaining rather than claiming the sweep eliminated every added refusal.

Kernelccaeeb113 removes leftover inactive entry preflight storage/parameters,
unused task-view root eligibility accounting and an unreachable task-view slot
refusal. It also removes comments that still claimed absent context/ABI/shared-mm
policy. Entry decoding, actual displacement publication, bound leases and
retirement behavior stay as before. The original rel8 field remains open.

Job1070 passed the changed BTF/entry/view object compilation and enabled PLT
entry/view syntax in9.37seconds, on kernelccaeeb113. The latest source has81
small kernel commits after7538567c23. The inventory has319 rows:285 removed,
27 retained KOperation semantic recognizers,4 retained KOperation protections,
2 identified upstream relaxations and1 pending rel8 encoder. This is an
intermediate source result before the09:00 cut, not a guest result.

Kernel8952ff4ba deletes the expected-old-program and expected-old-operations
materialization in entry updates. At7538567c23 those comparisons were already
absent: the old lists and references were consumed only by final cleanup, but
copy/allocation/descriptor failures could still refuse the update. The new
program list, real publication and reference lifetime remain. The unused
poisoned state had no writer at the starting source; its inactive retirement
and cleanup conditions, dead error assignments and old-generation readback
are deleted as well. Kernel11b0d80e5 removes the uncalled operations target-set
and cross-rule overlap admission predicates and their declarations. The
operations set equality fast path used during composition remains.

Job1071 passed configured eBPFOS compilation and the parallel enabled ftrace,
PLT entry/view/task syntax paths on11b0d80e5 in6.36seconds. No guest ran.
The experiment config now supplies the post-cut boot launch to the existing
tools.kvm_guest command; kops-native-boot delegates to that command without
building an artifact or supplying protection-disabling kernel arguments.
After09:00, the canonical tree job can run the existing native target and
then kops-native-boot. It must use the actual cut source; this preparation
does not submit or execute that build before the cut.

The native-plus-boot dry-run passes and selects exactly the existing Native
build followed by the shared guest launcher; it selects no config, unit,
export or AOT image target. Kernel931bc20fe deletes two binding metadata
queries whose results no longer feed admission, and the unused trampoline
update callback-kind classification and stale policy comment. The actual
entry/export lookup and trampoline preparation/publication/grace periods
remain. Focused compilation follows.

Job1072 passed the trampoline/entry objects and PLT entry syntax on931bc20fe;
job1073 passed configured eBPFOS objects and the parallel enabled ftrace/PLT
syntax paths on3f628f8af. Both took6.36seconds. The1072 raw path in results.csv
is corrected to the request's actual binding-query-remnants directory; its
source and outcome are unchanged. No guest or new definition verdict ran.

Kernel3f628f8af removes unused pointer-view/task-view overlap predicates and
the inactive task/operations conflict adapter, whose callback only walked an
empty syscall-slot loop. The real operations-to-mapping visitor runs once as
before. The syscall selection bitmap still supplies actual table copying and
is retained. Current inventory:336 original locations,302 removed,27 retained
KOperation semantic recognizers,4 retained protections,2 identified upstream
relaxations and1 pending rel8 field. Source review continues until09:00UTC.

Kernel1de2715d9 deletes unused argument/result type and duplicate-tag queries
left after earlier metadata admission removals, an empty registration preflight
block and unused indirect-call provider metadata. Actual argument/result facts,
native symbol resolution, upstream argument checks and KOperation registration
remain. Kconfig help stops claiming an administrator-only Native admission
that the current implementation no longer imposes; no configuration symbol
or default changes. Focused BTF/verifier object compilation follows.

Job1074 passed those objects in9.37seconds on1de2715d9. All eight focused
jobs1067–1074 in this turn passed; their actual worker revisions, raw paths and
zero guest-load counts are in results.csv. The inventory is344 original source
locations:310 removed,27 retained KOperation semantic recognizers,4 retained
protections,2 identified upstream relaxations and1 pending rel8 encoder. The
source is86 small commits after7538567c23 and is still intermediate before the
09:00 cut. No new definition-level proof or guest execution is claimed.

The post-cut existing verified-census recipe reuses the retained lowered
corpus and refreshes Native-dependent preparation and bindings; it never
requests the Source units target. Its result must state the cut guest kernel
and the retained corpus it actually loaded, separately from CORE's subsequent
isolation image result. Census defaults and measurement definitions stay as
they are. The boot recipe's dry-run selects native then kops-native-boot only;
no such build or guest has yet been submitted.

Kernel1e2ffc4e2 removes the leftover negative-width refusal propagation from
optional field-range metadata. The metadata helper now only returns a width
or zero, after its earlier validation refusals were removed; converting a
large width to signed int must not introduce another load refusal. Existing
value facts and upstream access checks remain. Stale comments claiming an
enforced write contract are removed. Focused verifier compilation follows.

Job1075 passed verifier.o in9.37seconds. This turn's nine focused jobs1067–1075
all passed on their recorded sources. Current source is1e2ffc4e2,87 small
kernel commits after7538567c23. Inventory345 original sites:311 removed,
27 retained KOperation semantic recognizers,4 retained protections,2 identified
upstream relaxations and1 pending rel8 encoder. The cut is still09:00UTC;
this source is intermediate and has no new guest/verdict result yet.

Kernel4509829e2 removes two redundant hidden-result preflights. The ordinary
native call invoked the result-write checker with its return discarded, then
native_call_clobbers_stack invalidated the same output range. It now keeps
that existing clobber without the earlier checker traversal. Native kfunc
preparation also discarded an extra stack-bounds preflight before its real
result transfer; the transfer still performs its existing state updates.
No generated instruction or actual caller stack clobber changes.

Two further sites coupled synthetic pointer-field/scalar-byte access checks
to registered-kfunc result state updates. Kernelfb30f3264 removes those access
checks. The existing clobber invalidates the output range, and declared pointer
words transfer directly into existing complete tracked stack slots. A variable,
unaligned or out-of-model destination adds no pointer fact and does not refuse
the call. No source-memory bound, runtime instruction or ordinary opcode check
is added. Register-return handling and actual type-resolution errors remain.
The slots are model storage, not a new caller eligibility rule.

Job1076 passed verifier.o on4509829e2 in9.36seconds. The attempted companion
60387e3a4 assumed the old separate reg->off representation. Job1077 failed
compilation before its host fixture ran: this kernel keeps the complete offset
in var_off/bounds and has no such member. Its step rc2 and wrapper rc1 remain
recorded. Kerneld4cb19e55 corrects the source to the current representation,
retaining the original clobber semantics. The host shim is corrected too.
The existing export test node now executes actual C clobber/result-transfer
code with constant/variable addresses, an outer frame, nested pointers, exact
pointer-word storage and non-stack/unaligned/out-of-model destinations. It adds
no test node or kernel copy. Focused confirmation follows; these host models
do not establish a whole-definition proof or guest execution.

Job1078 passed verifier.o and that existing host node on d4cb19e55 in46.43seconds
(pytest:1 passed in36.25seconds). The actual C routines cover six clobber and
six result-transfer scenarios; the type/ABI helper shims do not stand in for
real BTF resolution. Register-return behavior is included. The failed1077
source assumption remains explicit in results.csv. The inventory now has349
original sites:315 removed,27 retained KOperation semantic recognizers,
4 retained protections,2 identified upstream relaxations and1 pending rel8
encoder. No Native/base/image build, guest load or new definition verdict ran.
Measurement definitions and census defaults remain unchanged.

Kerneld4b63248f applies the same removal to the global-subprogram summary's
hidden result. Its synthetic pointer/scalar write checks, unused bounds
preflight and residual optional-metadata refusal propagation are removed.
Both global summaries and native prototypes now use one stack-word state
transfer after the existing clobber. The global result retains the declared
read-only extent/stability facts in tracked pointer slots; missing metadata
leaves the bytes unknown. No ordinary store opcode is manufactured or checked.
The existing host node gains actual global-summary transfer controls, including
an unavailable optional metadata result, reusing the same shims and stack model.

Job1072 passed trampoline/entry object compilation and enabled PLT entry syntax
on931bc20fe in6.36seconds. Kernel3f628f8af deletes uncalled pointer-view/task-view
overlap predicates, the empty task/operations conflict callback and its repeated
operations traversal. The actual change collector still visits each operation
and task mapping, and the syscall selection bitmap remains live in task-table
copying. This removes inactive policy, without changing mapping composition or
turning a host compilation result into a guest verdict.

Job1079 passed verifier.o and the existing host node on d4b63248f in44.32seconds
(pytest:1 passed in34.62seconds), including sixteen state-transfer scenarios.

Kernel16e97161f removes obsolete scalar-width, nullable-callback and callback-count
precision traversals. The corresponding value/admission checks were already
removed, leaving only unnecessary precision/read failures. Declared independent
entry facts and ordinary upstream argument checks remain. Scalar maximum
metadata no longer forces an extra stack argument read just for that removed
obligation. This adds no generated code or runtime check. Focused verifier
object compilation follows; boot and definition-level verdicts remain pending
the09:00UTC cut. Measurement definitions and census defaults are unchanged.

Job1080 passed verifier.o on16e97161f in8.47seconds.
Kernel2ea0b11ad deletes the matching residual precision obligations on nullable
global arguments and result contracts. It keeps the upstream NULL argument
acceptance and existing return-register reads. The unused Boolean projection
only fed a deleted value check and is removed with its precision traversal.
The common model state and generated definition are unchanged.

Job1081 passed verifier.o on2ea0b11ad in9.37seconds. The inventory now records
363 original locations:329 removed,27 retained KOperation semantic recognizers,
4 retained protections,2 identified upstream relaxations and1 pending rel8
encoder. No guest load or new definition-level verdict was run.

Kerneld10eadd83 removes two inactive eligibility preflights from optional native
BTF metadata production: code-symbol section/type/size/duplicate policy and
prototype-member duplicate/bitfield policy. Callers had already stopped
propagating those errors. Symbol presence and actual function-pointer type
resolution still supply the metadata; parser/allocation errors remain actual
operations. This deletes unused policy and does not change measurement settings.

Job1082 passed the existing resolve_btfids build on d10eadd83 in2.44seconds.
Inventory365 original locations:331 removed,27 retained KOperation semantic
recognizers,4 retained protections,2 identified upstream relaxations and1
pending original rel8 encoder. All52 job observations1031–1082 remain in
results.csv, including failures. This turn ran seven focused jobs1076–1082:
six passed;1077 failed on the offset member assumption and its correction
passed1078. No Native/base/image/config target, guest or new verified definition
ran. The source sweep remains intermediate until the09:00UTC cut.

Read-only handoff review confirms that tree sync points to the sole current
kernel source without checking out the parent gitlink. The native target uses
that source and the retained configuration, then kops-native-boot delegates to
the shared guest launcher with four CPUs and its normal boot arguments. Those
arguments do not disable protections. verified-census reuses the retained
lowered corpus and refreshes its Native bindings, with6144MiB/4loads/60CPU-seconds
unchanged. This is preparation, not a build/boot/census execution claim.

Kernelca635894e deletes two missed pre-kernel admission checks from the added
bpf_program__set_ebpfos_field_accesses API: object load state and a pointer/count
consistency refusal. The setter keeps the supplied fields/count exactly as
before; ordinary upstream libbpf setters and kernel operations remain unchanged.
These added policy checks had no approving operator sentence. Focused compilation
uses the existing resolve_btfids/libbpf build in the sole retained tree; no image
or guest is selected. Measurement definitions and census defaults stay unchanged.

Job1083 passed onca635894e in6.37seconds: the log records a fresh libbpf.o
compile, its archive link and resolve_btfids link. The inventory has367 original
locations,333 removed; the other dispositions remain27 KOperation semantic
recognizers,4 protections,2 upstream relaxations and1 pending rel8 encoder.
All53 job observations remain recorded, including earlier failed attempts.
No guest or definition-level verdict was run, and the sole Native is unchanged.

Kernelb5151adef removes an inactive replacement-load binding preflight from
bpf_prog_load. Its callable admission checks were already deleted and its
computed address was discarded. Actual publication continues to select and
retain its program address. This removes a useless metadata traversal and
its now-inactive refusal adapter, with no new gate or runtime code. Focused
syscall.o compilation follows. Definitions/defaults are unchanged.

Job1084 passed syscall.o onb5151adef in5.45seconds. Inventory368 original
locations:334 removed,27 KOperation semantic recognizers,4 protections,2
identified upstream relaxations and1 pending rel8 encoder. All54 job
observations1031–1084 are retained. No guest or new definition verdict ran.

Peripheral review distinguishes upstream behavior from extra policy: the arena
writecnt close balances the upstream writable-mmap increment after arena
replaces default vm_ops; it is not the removed eBPFOS exclusivity counter.
The kallsyms ambiguity/parser failures exist upstream, while the project moved
their implementation. Native ABI register/memory classification chooses a real
calling convention. These remain actual operations or upstream behavior; no
new maintainer approval is inferred. Existing context BTF tags retain metadata
and do not enable another source diagnostic in this deletion step.

Kernel5b6c74a6e deletes a missed ordinary-code runtime guard and its metadata
producer. A scalar address-word read set probe_load during normal verification;
fixups converted that compiled load to BPF_PROBE_MEM/BPF_PROBE_MEMSX and added
an exception entry. Trusted preparation never established that flag, so the
labeling load could change instructions relative to the trusted image. The
conversion adds a runtime address-range check and recovery absent from the
original plain load. Both the producer and consumer are removed, together with
the unused auxiliary bit. Address-word facts still model the read result; actual
KOperation and upstream explicit probe instruction semantics stay unchanged.
This preserves the approved compiled-definition protection and deletes extra
ordinary-code runtime checking. Focused BPF/eBPFOS/JIT compilation follows.
Measurement definitions/defaults are unchanged; guest evidence awaits the cut.

Job1085 passed the BPF/eBPFOS/x86 JIT object set on5b6c74a6e in9.38seconds.
Its process-tree RSS peak was2823852KiB, with at least27812MiB host memory
available. Current tools.jobs records the declared12GiB budget as observation
only, so this report does not claim cgroup enforcement. Earlier raw observations
retain their original memory mechanism. The inventory is370 original sites:
336 removed,27 retained KOperation semantic recognizers,4 retained protections,
2 identified upstream relaxations and1 pending rel8 encoder. All55 job
observations1031–1085 remain. No new image, boot, census or definition verdict
is claimed before the09:00UTC cut.

Kernelecf4b52e3 removes two added internal warning/zero-clamp checks after
proof-region metadata relocation. The existing bounded program indices and
nonoverlapping regions determine the same arithmetic shift; these checks
are internal assertions rather than instruction-semantic recognition. The
actual calculated offsets and approved semantic validation remain. No runtime
instruction, admission rule or extra proof obligation is introduced. Focused
verifier compilation follows, with measurement definitions unchanged.

Job1086 passed verifier.o onecf4b52e3 in9.37seconds.
Kerneld7eaa641d deletes the added readiness refusal on operations-map key-zero
lookup. The existing allocated user buffer can be queried before update and
after deletion, including its initial zero values. Key selection still returns
not-found for keys outside this one-element map. The existing acquire load is
retained for publication ordering; it no longer gates lookup. Actual update,
code leases and retirement operations are unchanged. The analogous upstream
struct_ops syscall lookup returns a zero value for its initial state. This
adds no lookup rule, runtime guard or helper. Focused operations.o compilation
follows; measurement definitions/defaults remain unchanged.

Job1087 passed operations.o ond7eaa641d in4.25seconds. The current inventory
records373 original locations:339 removed,27 retained KOperation semantic
recognizers,4 protections,2 identified upstream relaxations and1 pending rel8
encoder. This turn's jobs1083–1087 all passed; all57 observations1031–1087,
including previous failures, remain recorded. The cut is09:00UTC and source
review is still intermediate. No guest or definition-level verdict was run.

CONFIGS'07:55 report concerns the parent's still-pinned7538567c23 on phobos-vt.
The export fixture consumes the current kernel header here;1078 and1079 passed
on the recorded cleanup kernels with their matching named-string AOT structures.
That host evidence does not assert a pass at the old pin. CORE's post-boot
cut-pin update resolves this temporary cross-checkout test/API mismatch; no
second old-kernel implementation or second kernel tree is introduced here.

Post-cut census preparation exposed a tool defect: RETAINED_ONLY suppressed
the top-level Source target, while ProviderLowering.require could still invoke
units.mk for imported providers. A changed Native can invalidate those stages,
so earlier readiness notes overstated the no-Source guarantee. The existing
packager now accepts --reuse-providers, selected by retained make readers. It
imports the same retained lowered.bc through the existing dependency protocol
without invoking its producer. Normal image production keeps its current
provider builds. Actual file/compilation failures remain actual failures; no
new admission check, pipeline, hash, unit copy or measurement definition is
introduced. The existing provider-import fixture now keeps lowered x*17 beside
a newer Source x*19 and must package x*17 without a make, preserving lowered
bytes/mtime. The existing make-graph test covers retained and normal arguments.
Focused queued host confirmation follows; no production unit or image ran.

The retained-census dry-run completed successfully and passes --reuse-providers
to preparation, with no Source unit producer command. Two existing host nodes
are queued in1088 at parent4632a8bda8, kernel d7eaa641d; their result is pending.
Current guest-capacity calculation yields three6144MiB guests. The queue now
observes declared memory instead of enforcing RLIMIT_AS, so the later census
will declare24GiB to cover those guests plus packaging/host work; guest/load/CPU
settings stay6144MiB/4loads/60seconds. No production Source, Native or image was
rebuilt by this dry-run or the host-fixture submission.

Job1088 passed both existing host nodes at4632a8bda8, kerneld7eaa641d,
in138.02seconds (pytest2 passed in135.55seconds). Actual retained provider
packaging kept x*17 despite newer Source x*19, preserving the lowered input
bytes/mtime and invoking no provider make. Existing normal production and
concurrent discovery/failure controls also passed. The make graph selects
reuse only for retained readers. No test node was added. These are host
integration controls; no production unit, Native, image or guest was built.
All58 completed job observations1031–1088 are recorded. Kernel inventory and
frozen measurement definitions/defaults are unchanged.


## 2026-11-20T08:56:53Z: USECASE tools source checkpoint before the 09:00 cut

The maintainer's deletion sweep asks which local preconditions refuse compilation, metadata, saved observations or measurement reporting without an approving operator sentence. This checkpoint covers the shared source and canonical host toolchain only: kernel7538567c23 stays pinned, and no image/kernel build or KVM guest ran. tools.csv records 841 deleted sites, 70 known pending rows and 3 retained operator-approved KOperation protections. The list remains partial; newly found report and historical-tool gates account for26 additional pending rows beyond the44 remaining migration rows. The 09:00 cut and final-image labels are recorded separately at the actual cut.

| Host evidence | Result | Limit |
| --- | --- | --- |
| Jobs1770–1793 | 24 jobs; 18 return zero, 6 return nonzero | Every failed output remains beside its correction; no guest result |
| Latest1793 | 1 passed in2.49s | Real LLVM BPF object decoding and synthetic exception metadata; no BPF load |
| Final isolation readers, preview at08:56:01Z | 24 make -n commands return0 with8 parallel preview workers | No compiler, image wrapper, guest, queue submission or persistent-tree write |
| Cumulative tools-results.csv | 168 receipts | Host diagnostics, not official six-number or performance results |

The changes retain native COMMON and omitted-section linker behavior, infer patch-table widths from actual relocation geometry, and leave removed-record references to ordinary linker errors. Historical context tools observe saved preparation and archive data instead of rebuilding source or copying tools. The retired snapshot garbage collector performs no queue export or filesystem deletion. Migration controls execute typed float/pointer fields and defaults, original TLS storage, independent source allocations and dynamic source pointer tests; static population metadata supports observed output-name collisions and32-bit target object emission. These bounded Native controls establish neither arbitrary migration correctness nor kernel admission.

Saved context/body/argument records, source dependencies, compiler checkpoints, transport logs and closure metadata retain available observations, changed names, unmatched IDs, missing rows and actual return codes. Unobserved outcomes stay unknown. Projection differences stay visible. Ordinary parser, compiler, linker, libbpf and I/O failures remain real errors. No independent equivalence, closure or lifetime proof is claimed; measurement definitions are unchanged.

The six failed attempts are1775 (empty ranking CSV lacked a schema, fixed by48e828811f and passed1777),1779 (stale loader-refusal assertion),1780 (test called the tool getter again while inspecting its mocked command; corrected1781),1783/1784 (original TLS intrinsic was not yet followed, corrected59832022f5 and passed1785/1786), and1791 (fixture used an unsupported ELF editor keyword, correctedc3e6531468 and passed1792). Raw data stays. The final transport metadata control1793 passes after these corrections.

Current isolation preparation drops the stale1622 producer dependency. CORE's actual post-cut producer and its wait.json commit/kernel will be recorded when handed over. Submission order is existing userspace helpers, real-time cyclictest/ros2_control and attribution, large-application switch preparations and four switch consumers, ten alternating own-Native pairs, then fork/file-stat profiles and existing mapped-page controls. Counts, commands, durations, CPU pinning, benchmark settings, paper, story and design stay fixed. Timing uses the idle pinned host coordinated locally, and every observation is retained. PREEMPT_RT remains published comparison only.

CONFIGS's remaining red export control is a source/harness mismatch at the old pin: the fixture expects dynamic record names, aot_records_free_names and fallback function names, while7538567c23 has a fixed name array and no such cleanup helper. The post-cut kernel pin must be tested with its actual source; a successful old-pin compilation cannot be fabricated by substituting another kernel implementation. Follow this item after the cut handoff.


## 2026-11-20T09:00:30Z: USECASE 09:00 tools cut, KOPS/CORE handoff

Fetched origin/main and observed tools cut `d92532eb09bb59472e3006121202a639c2aa7f98` at `2026-11-20T09:00:30Z`. Last tools source change is a05aeeb7a3; subsequent USECASE commits are records and consumer configurations. tools.csv now records 841 deleted sites, 70 rows marked exactly `remaining in final image`, and 3 retained operator-approved KOperation protections. Inventory remains partial; this is the source cut, not a completed deletion sweep or a prediction that every metadata gate is exercised by census. config.json records the observed cut separately from this later publication tip. All24 host jobs1770–1793 ended:18 return zero,6 corrected failed attempts retained;168 cumulative receipts. No image/kernel build, guest, official coverage or new Native ratio.

All remaining listed tool guards carry the mandated final-image label. Their individual runtime effects remain unmeasured.

Job1089 failed before protected boot. The Native step returned2 after426s;
queue wrapper returned1. The raw native.log reports modpost exception-table
references to .init.text.<function> as unauthorized targets. Removing shared
section-pattern expansion in66bc070c2 deleted both the extra from-section
checking and the existing allowed-target relaxation. The latter should have
stayed. This is an actual build failure at cutd7eaa641d, not a guest failure or
a definition verdict. No replacement Native was installed by this attempt.
The follow-up will separate the relaxation from the extra checker scope and
record any build-tool repair revision separately from the09:00 cut.

## 2026-11-20 17:55Z, CORE: the 70 remaining tools rows judged against the native-fallback rule

`tools.csv`'s 70 rows marked `remaining in final image` (all at `source_revision=51a54a96bb`) are classified one by
one in [tools-rows-native-fallback.md](tools-rows-native-fallback.md). The result, so this file is not read as
leaving them unexamined:

- **none of the 70 qualifies** for deletion under "removal leaves the construct to the existing whole-function
  native fallback";
- the 44 `tools/componentizer/migrate/` refusals fall to the migration **epoch** (a BPF conversion emitted by
  `link-migration`) when the earlier strategies decline, not to native, and that whole family is unconnected today
  because `prepare_layout_update` has no caller in the repository;
- the 4 `tools/aot/` rows are a build abort (`build.py:206`), a link-configuration precondition (`build.py:248`),
  and two differential-test verdicts (`native_sequence_probe.py:242,352`) which are removable but whose removal
  makes a test unfalsifiable;
- the 22 `tools/eval/whole_image/` rows are measurement-integrity checks on the census, live and resume paths,
  where no execution tier is chosen at all, so the fallback rule does not reach them.

The only honest deletion candidates are the unconnected `append_layout.cpp` and `value_relayout.cpp` files (15 rows
between them), which have no production `tool()` target and no Python test reference; that is removing dead code
rather than relaxing a check, and it needs the code map updated in the same commit. No deletion was made.
