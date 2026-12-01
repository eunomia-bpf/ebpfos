# Direct native function entries

## Question

Can the component root keep its original C argument/result ABI and be checked
under that function's BTF contract, then run through native callers, other
components and typed callx without a context-reading adapter?

## Setup

The existing production compiler, component packager, upstream BPF verifier,
x86 JIT, libbpf and entry journal are used. The fixture extends
`tools/componentizer/tests/native_abi/stack.c`, its existing module and guest
runner. The final Linux 7.1.8+ image is
`/workspaces/VERIFIER-inputs/build/arch/x86/boot/bzImage` (#9), SHA256
`74dd6eaf286fa3b0b2010aea9fd54dfdcad4f752ab21e5310480c867138e10be`.
The modified upstream LLVM 18.1.3 BPF backend is built with the existing
`tools/compiler.py whole-kernel build-native-backend` command; its final binary
SHA256 is `854a4cfd67c59ab1a7127909d70cb72e30b51cbb94d20d5ee6b47756b6027127`.
The existing C4 native encoder supplies module BTF. Native globals use the
existing `typed_kernel_globals.cpp` binder against this image's BTF.

Reusable bitcode, objects, modules, source layouts, baseline compiler/image
and guest inputs are under
`/workspaces/VERIFIER-inputs/build/call-boundary-inputs`. Raw output is retained
under `results/verifier-call-boundary/`. The canonical workstream build directory
is reused; compiler scratch is under `/var/tmp/VERIFIER/`.

The module's original native targets return zero or perform no write. The
fixture checks this before publication and after restoration. Between these
checks the existing entry journal publishes the independently verified
compiled body at the original symbol. Native C invokes that symbol; separate
compiled caller programs invoke its registered native import and the same
symbol through a prototype-typed operations-table field. These are actual
compiled-body executions in KVM, not metadata-checker executions.

## Change

* Component preparation now exposes the source function itself. Its original
  C prototype, result and instructions remain; the synthetic `int(void *)`
  load caller and volatile context-slot reads are removed from this path.
* A component with a native frame and native replacement load interface is
  checked as the function in `func_info[0]`. Entry arguments and every return
  use the existing independent global-contract checker. The checked root is
  marked verified and is eligible for the same cold ABI/argument/context
  publication checks as other globals. No resident tracing target is needed
  to establish its own function prototype. Singleton graphs retain the normal
  JIT function array so the root can be published directly.
* Libbpf resolves direct and address-taken calls across executable function
  sections. Original link inputs are preserved while each root is relocated,
  then freed with relocation scratch; no runtime code cache is added.
* Native prologues preserve the original incoming argument frame, save the
  separate local-frame register and align their outgoing call area. Kernel C
  may provide only eight-byte incoming alignment; rounding only a frame size
  does not establish sixteen-byte outgoing alignment. The existing stack-depth
  accounting includes the minimum native realignment allowance.
* The existing LLVM memory rule marks only nonvolatile byval/sret/frame
  accesses for ordinary unaligned expansion. Unknown native memory and
  volatile word operations retain their width. The verifier's alignment,
  initialized-byte and pointer-result checks remain in force.

Raw BTF annotation operands are retained without treating annotation tuples
as `DINode`s; the new direct-root shape exposed this existing packager trap.
The scalar-context diagnostic remains a separate diagnostic test and supplies
no synthetic input to the production root.

## Results

| Check | Result | Raw evidence |
| --- | --- | --- |
| Original function prototypes/bodies, packaging, entry aliases, ordinary program contexts and cross-section relocation | Pass | `unit-host-final.log` |
| Compiler entry preparation and aligned/unaligned native memory controls | Pass | `unit-compiler-final.log`, `unit-word-memory.log` |
| Full existing compiler patch sequence applies | Pass | `patch-application.log` |
| Native C, direct component and typed callx calls to the actual published root | Pass | `final/native-entry-stack/`, completion marker in `kvm-final.log` |
| Existing global-subprogram/native-call regression | Pass | `legacy-final/native-stack/`, `kvm-legacy-final.log` |
| Missing result word, pointer substituted for scalar/record word, forged NULL-contract result, invalid incoming/outgoing storage and existing argument controls | Reject as expected | Final guest `controls.csv.gz` and corresponding verifier logs |

The positive fixture covers INTEGER register arguments, stack arguments beyond
the native register prefix, register and MEMORY record arguments, register
rollback, RAX/RDX record results, hidden result buffers including packed
storage, a pointer input/output write with a void result, and a non-null
pointer result into permanent read-only kernel storage. The same published
bodies are reached on each invocation route. Actual native frame alignment is
observed by an original native callee.

The first candidate guest (`direct-first/native-entry-stack/`) already used
the corrected root contract but reproduced the packed-result alignment
rejection and bad native-call alignment. Rounding the frame alone repaired
only one caller route (`fixed-first/`); aligning the outgoing area repaired
both routes and typed callx (`callx-first/`). These are not claims that the
unmodified baseline ran every new case.

Earlier setup failures are retained: external-module preparation lacked
`Module.symvers` and `scripts/module.lds`; module preparation and the current
`vmlinux.symvers` supplied them. A first pointer fixture declared an external
without its source BTF variable, so libbpf refused it before loading. Reusing
the production native-global binder on the actual source definition fixed the
fixture. A focused diagnostic confirms that the kernel already had the real
`hex_asc` BTF VAR; no kernel-global rule was relaxed. The legacy driver initially
used system UAPI headers; it now uses the same exported kernel UAPI as the
other native-ABI drivers. `kvm-final.log` records the direct fixture passing
before that host driver failure; the separately completed legacy run is
`kvm-legacy-final.log`.

## Variadic named prefix

The same function-entry path now distinguishes the final BTF ellipsis from
named arguments. The native ABI planner and ordinary global argument checker
use only the named prefix; the original prototype remains variadic in BTF.
The fixed tracing model cannot represent such an entry. Cold publication
compares the complete logical prototype without treating the ellipsis as a
record or a pointer capability. No tail register or additional stack byte is
initialized by this rule.

The extended existing native-stack fixture runs in Linux 7.1.8+ #11,
SHA256 `31a098778bdc7581e162713e05465e1e5cfba6fdad2b1142e709d63bb471ddb7`,
with the same compiler above. Inputs remain in the single workstream build under
`call-varargs-inputs`; raw output is `results/verifier-call-varargs/`.
The earlier direct-entry and legacy receipts above used image #9.

| Check | Result | Raw evidence |
| --- | --- | --- |
| Production compiler retains named parameters, pointer types and ellipsis in actual entry BTF | Pass | `unit.log` |
| Unused variadic tail and named incoming stack parameters | Normal verification accepts | Final `variadic_unused.verifier.gz`, `entry_variadic_prefix.verifier.gz`, `entry_variadic_stack_prefix.verifier.gz` |
| Live register/overflow argument-list reads | Normal verification rejects; actual ABI executes in trusted tier | Final `variadic_gp.verifier.gz`, `variadic_stack.verifier.gz`, corresponding `.trusted.gz` and `results.csv.gz` |
| Native C, direct component and typed callx routes, including earlier argument/result controls | Pass | `kvm-final.log`, `final/native-entry-stack/` |
| Untyped tail register, unnamed stack storage and access beyond the named prefix | Reject as expected | Final `controls.csv.gz` and `entry_variadic_*.verifier.gz` |

The old image reproduces `-EOPNOTSUPP` before instruction verification for the
unused-tail entry and named-prefix controls (`before-prefix/`). The same
baseline already executes the live-tail cases in the trusted tier; this step
does not claim a new variadic machine-code rule. The initial `before.log`
failed to import pytest, and `before-valid.log` stopped earlier because the
fixture's custom load hook omitted the syscall sleepable bit. Both setup
failures are retained; `before-prefix.log` uses the corrected hook.

The unused-tail entry itself is verified. Its callers through variadic native
imports and callx still require the trusted tier because a bare ellipsis
supplies no tail contracts for an arbitrary native callee. Live-tail entries
also remain trusted: a register read fails `R2 !read_ok`, and overflow reads
fail the existing native argument/local boundary check. These rejections are
retained rather than granting capabilities to untyped values. Typed or bounded
variadic-tail contracts remain open.

## Central regression fixtures

The assigned central run `20261031T0346Z` exposed an obsolete native-alignment
expectation and a source-BTF test fixture with no BTF object. The alignment
expectation belongs to VERIFIER's `4127ab9a92`: native C pointers retain their
actual alignment instead of inheriting tracing-context slot alignment.
The lit test now checks both native section variants without strengthening
those pointer loads; real tracing slots keep their previous checks.

The retention SIGSEGV follows LINK's `cfeeb3237f`, which resolves Core/module
source identity through BTF. The focused fixture now supplies an actual FUNC
and prototype instead of passing NULL to that resolver. Obsolete accesses to
custom-handler storage are removed because the in-progress loader uses
libbpf's common section definitions. Running the entire focused retention
file also found a stale `.type` initializer after LINK's `b526e3b651` renamed
that field to `.root`; the fixture now uses the actual provider-root field.
No product check or target-binding policy is weakened.

| Check | Result | Raw evidence under `results/verifier-call-sleepable/` |
| --- | --- | --- |
| Assigned lit test, rerun alone with the central venv | Pass | `central-alignment-final.log` |
| Assigned retention test, rerun alone with the central venv | Pass | `central-retention-final-clean.log` |
| Remaining focused retention-file controls | Pass | `unit-retention-file-final.log` |
| Native C/direct component/callx ABI regression and recorded sleepable task-entry controls | Real KVM pass | `kvm-central-regression.log`, `central/native-entry-stack/` |

The KVM run uses the in-progress call-boundary image Linux 7.1.8+ #13,
SHA256 `6c90cb019197e572d9e9f6c79b54e0944b4139619251c5eb449f05512f7719b9`.
It does not turn these host fixtures into execution tests or publish the
remaining kernel/loader changes with this test-only regression repair.
`unit-retention-file.log` retains the intermediate stale-field failure.
The first locally launched retention rerun waited in shared helper preparation
and executed after the fixture repair; its `before` filename is not a claim
of another reproduced SIGSEGV. The original central log retains that failure.

## Recorded sleepable native entries

The compiler retains an existing `component.s/` function-entry context while
placing all selected functions in their final sections. Libbpf's common section
preparation owns both native entry variants and applies the standard sleepable
flag. The image and component loaders use that shared definition instead of
registering parallel handlers that can lose the flag. The original C prototype
and body remain the entry.

The kernel accepts a sleepable native function program under its own BTF entry
contract. The standard sleepable-kfunc checks still reject the same body in an
atomic load context. Cold entry publication requires a task binding; task views
establish that scope only for actual native syscall-table roots. A private
member retained with a task view can escape into an asynchronous callback, so
it receives no task-context grant merely by membership. General native entry
and tracing-trampoline publication remain unavailable for these `.s` entries.

An unused pointer at root zero was also mistaken for the default exception
callback index. Using the subprogram's actual exception-callback property
allows the existing unread-argument proof to apply. The source pointer remains
unreadable; neither a forward declaration nor a pointee name grants storage.

A named-target load reproduced another distinction: its body verified, then an
unscoped post-load publication check rejected it before the actual task caller
could supply context. Sleepable function programs now defer that caller-context
check to publication. Both bound and unbound loads pass, and all real binding
paths retain the full callable/context checks.

The final Linux 7.1.8+ #14 image is the same canonical workstream image, SHA256
`fe9a9b889d39fd264219db3bc385d3157caf265067712ddee6f892c466bd803f`.
The compiler binary above is unchanged. Reusable inputs are under
`/workspaces/VERIFIER-inputs/build/call-sleepable-inputs`, and raw results are
`results/verifier-call-sleepable/`.

| Check | Result | Raw evidence |
| --- | --- | --- |
| Compiler retains mixed recorded sleepable/non-sleepable roots and original variadic prototypes | Pass | `unit-compiler.log` |
| Image/component contexts, original source identities and retention controls | Pass | `unit-host-final.log` |
| Actual native syscall invokes the verified compiled sleeping body and restores Native afterward | Real KVM pass | `kvm-context-observed.log`, `observed/native-entry-stack/sleepable.csv.gz` |
| Native sleep callee observes task context, enabled IRQs and non-atomic state | Pass | Same KVM fixture; its result records these observations |
| Unbound and named-source normal loads | Accept | Final `sleepable.verifier.gz`, `sleepable-bound.verifier.gz` |
| Atomic load, general entry, general trampoline and escaped private member | Reject as expected | Final `atomic-sleep.verifier.gz`, `sleepable.csv.gz` |
| Earlier INTEGER/MEMORY, pointer/record/void and variadic native/direct-component/callx controls | Pass with their recorded tiers | Final `results.csv.gz`, `controls.csv.gz` |

`kvm-first.log` is a host setup failure: the fixture lacked the task-rule UAPI
include path. The #12 guest (`second/`) retains the root-pointer and early
sleepable-flag failures. The #13 guest (`central/`) passes the unbound context
controls. `bound-before/` then reproduces the named-source post-load rejection
with a successful body-verification log; #14 fixes that path. `kvm-final.log`
predates the native callee's explicit task/IRQ/preemption observations; final
execution evidence is `kvm-context-observed.log`. No unsafe negative body runs.

This step carries a recorded context; it does not infer sleepability from a
name or create new source context facts. The following shared producer step connects existing native context records
to entry production. Matching broader native caller scopes remains part of
the same call-boundary task. Typed/bounded variadic tails still need
contracts; their real normal rejections and trusted executions remain above.

## Automatic propagation from existing native records

The existing native-context computation is now shared by its producer and the
component entry compiler. It consumes the existing `EBPFOS_NATIVE_SET`
registration records, carries positive sleepability requirements through direct
compiled calls, and retains original native entry requirements and existing
export aliases. Both clients use one closure implementation; there is no
second classifier or report pipeline. Named and numeric sleepable bits are
recognized; an unknown alias is not a proof of sleepability.

Native import identity is separated from the older register-only call-summary
interface. Entry context selection therefore covers wide argument lists,
record interfaces and variadic declarations without granting them argument,
result, memory, reference or RCU facts. Existing call-witness consumers keep
their previous physical-interface checks. A registered `.ksyms` import can
require a calling context before source-call body evidence exists; the kernel
still resolves and checks the actual callee and operands.

The focused source fixture no longer marks its syscall entry `.s` by hand.
Its existing native registration record alone causes the production compiler
to emit the sleepable function entry. The same #14 image and unchanged BPF
backend above execute it through the actual syscall task binding. Inputs are
under `/workspaces/VERIFIER-inputs/build/native-context-inputs`; raw output is
`results/verifier-native-context-propagation/`.

| Check | Result | Raw evidence |
| --- | --- | --- |
| Original/native-aliased entries, nested calls, wide record interfaces and flag controls | Pass | `unit-entry-final.log` |
| Existing native-context module through its actual configured entry | Pass | `unit-native-context-module.log` |
| Existing call-witness consistency controls | Pass | `unit-call-witness.log` |
| Automatic entry selection, native task/IRQ/preemption observations and prior native/component/callx ABI controls | Real KVM pass | `kvm-final.log`, `final/native-entry-stack/` |

No new source context fact is inferred from a function's spelling or from the
absence of an effect. A sleepable registration supplies a required entry
context, not evidence that every native C caller has that context. Publication
therefore retains its actual caller-scope checks; the known task binding still
comes from a real syscall-table root, and private-member escapes still reject.
Broader caller-context evidence and untyped variadic-tail proofs remain open.


## NO_CLASS arguments and results

Can a GNU empty record keep its logical C prototype while consuming no native
argument or result register? The existing ABI classifier already returns no
INTEGER words for this case. The verifier nevertheless initialized a register
for the logical argument and rejected the non-void result type.

The existing stack fixture, module and production compiler run in KVM using
Linux 7.1.8+ #16 at the canonical build path, SHA256
`4d8ad667b44e30f57492bd86870779ed430a2b6b430394ef8ce0c1bbec2a984b`.
The LLVM BPF backend binary is unchanged from the setup above. Inputs are
`/workspaces/VERIFIER-inputs/build/empty-abi-inputs`; raw evidence is
`results/verifier-empty-abi/`. Baseline `before/` used the preceding #14 image.
An initial host probe omitted production x86 lowering and stopped at the
backend's target/data-layout check; that setup failure is not an ABI defect.
With production lowering, actual emitted BTF retains the empty argument and
empty result types.

The kernel now uses the existing native ABI plan to omit nonexistent argument
registers from initialization and call checking. A result with no ABI words
requires no return register and grants none to a caller. The native kfunc
model accepts a classified empty record while marking the model unsuitable
for fixed tracing adapters. Logical BTF types remain intact; there is no new
classifier, code generation adapter, runtime check or verifier exemption.

| Check | Result | Raw evidence |
| --- | --- | --- |
| Empty-only argument reads an absent R1 | Baseline wrongly accepts; corrected image rejects | `before/native-entry-stack/entry_empty_untyped_register.verifier.gz`, `second/native-entry-stack/entry_empty_untyped_register.verifier.gz` |
| Empty result with no R0 value | Baseline rejects; corrected image accepts | `before/native-entry-stack/entry_empty_result.verifier.gz`, `second/native-entry-stack/entry_empty_result.verifier.gz` |
| Logical BTF arguments/results and existing compiler entry controls | Pass | `unit-compiler.log` |
| Empty argument followed by an actual word, omitted empty argument at a global call, and ignored empty result | Pass | `second/native-entry-stack/controls.csv.gz` |
| Read of R0 after an empty result, or missing input register in the callee | Reject | `second/native-entry-stack/controls.csv.gz` |
| Native C, direct component and typed callx execute empty-argument/result bodies, restore native fallback, and retain earlier ABI/context controls | Real KVM pass; new bodies and both caller routes verified | `kvm-second.log`, `second/native-entry-stack/` |

The first candidate image #15 passed the direct empty-argument entry but
stopped at the native kfunc model's `malformed void argument` diagnostic before
reaching the empty-result execution. Its raw output remains in `first/` and
`kvm-first.log`; it is not final execution evidence. Invalid register-read
controls are load-only and never execute. Empty-result execution is observed
through its real output-pointer write; the native fallback performs no write.

This fixes NO_CLASS register initialization and result checking, using the
existing x86 INTEGER/MEMORY implementation. It establishes neither arbitrary
pointer-result ownership nor typed variadic-tail storage, and adds no source
lifetime or whole-image proof. The single call-boundary task remains open.


## Two-word integer scalars

Does an actual 128-bit C integer retain both native argument and return words
through normal verification and the direct native call routes? The compiler,
JIT and root verifier already handle the INTEGER register pair, but imported
and callx results used narrower scalar-only result paths.

The existing fixture now returns an `unsigned __int128` from actual 128-bit
arguments. Both halves contribute independently to the observed value. A real
native caller, a separate compiled import caller and a prototype-typed callx
caller execute the published body, and native fallback is checked before
publication and after removal. Logical BTF retains integer types of size 16,
not a replacement record or reduced prototype.

Linux 7.1.8+ #17 is built in the same workstream directory; bzImage SHA256 is
`5af5ec0c4d7d281e93db6f8ac7dde97615edc89f92e9ae18cb2a6dc3271a8bf6`.
The LLVM backend is unchanged. Inputs are
`/workspaces/VERIFIER-inputs/build/int128-inputs`, with raw output under
`results/verifier-int128/`. Baseline `before/` uses #16 above. The kernel now
routes native integer results wider than a word through the existing native
ABI-plan result checker, shared with records. That checker independently
exports unknown scalar words and retains both return registers. No new ABI
classifier, return adapter, operation, runtime check or pointer permission is
introduced.

| Check | Result | Raw evidence |
| --- | --- | --- |
| Normal direct imported 128-bit result | Baseline rejects `R3 !read_ok`; corrected image accepts | `before/native-entry-stack/caller-int128_result.verifier.gz`, `first/native-entry-stack/caller-int128_result.verifier.gz` |
| Normal typed callx 128-bit result | Baseline rejects return type; corrected image accepts | `before/native-entry-stack/callx-int128_result.verifier.gz`, `first/native-entry-stack/callx-int128_result.verifier.gz` |
| Logical integer BTF and prior entry compiler controls | Pass | `unit-compiler.log` |
| Missing or pointer-valued high argument/result word | Reject | `first/native-entry-stack/controls.csv.gz` |
| Native, separate compiled caller and callx with both result words, plus earlier ABI/context controls | Real KVM pass; new entry and caller routes verified | `kvm-first.log`, `first/native-entry-stack/` |

Baseline machine execution already matched while the two compiled callers
needed the trusted tier; its fixture assertion fails on that tier mismatch,
not on a claimed wrong native arithmetic result. Final callers load normally.
The invalid high-word controls are never executed. This result covers native
INTEGER scalars represented by register words; it establishes no SSE/x87 ABI,
new pointer-result lifetime, variadic-tail proof or universal caller context.


## Central entry-context harness regression

Central run `20261031T0538Z` found extracted-function host harnesses missing
the declarations added by native function-entry contexts. Can those harnesses
exercise the same kernel predicate and callback properties while keeping
their userspace BPF headers?

`tests.toolchain.kernel_headers` now exposes requested real internal headers
beside a harness's installed UAPI includes. The native-sequence checker,
task-view checker and unused-argument predicate all include the real
`linux/bpf_native_abi.h`. Their minimal host program/subprogram structs retain
the actual sleepability, native-frame and exception-callback fields used by
the extracted kernel functions. The task-view control also distinguishes a
sleepable syscall-table root from an escaping private callback retained by
operations. The unread native root remains distinct from an exception
callback; no replacement predicate or production kernel change is added.

The task-view and unused-argument failures reproduce in
`results/verifier-entry-context-harness/generated-before.log` and
`unused-before.log`. The native-sequence test already passes in
`native-before.log`: COMPILER's earlier `cb6282ff93` supplied its missing
header locally. This step moves that exposure to the same shared toolchain
used by the other harnesses. The central triage retains the original missing
header/declaration diagnostics at
`/workspaces/.agent-state/full-test/20261031T0538Z.triage.md`.

The isolated reruns use the central test interpreter with each complete test
ID passed alone and `--confcutdir=runtime/tests` to select its own harness
fixtures. Host compiler identity is retained in `environment.log`.
The existing call-boundary KVM runner uses the unchanged #17 image above and
production BPF backend, with inputs under
`/workspaces/VERIFIER-inputs/build/entry-context-harness-inputs`.

| Check | Result | Raw evidence under `results/verifier-entry-context-harness/` |
| --- | --- | --- |
| `test_syscall_views_keep_callback_code_independent_of_rule_storage` alone | Pass | `generated-isolated.log` |
| `test_unused_argument_predicate` alone | Pass | `unused-isolated.log` |
| `test_native_entry_context_keeps_trust_and_helper_restrictions` alone | Pass | `native-isolated.log` |
| Actual native/component/callx ABI execution and task-entry/escaping-callback restrictions | Real KVM pass | `kvm-final.log`, `final/native-entry-stack/` |

The original commands with root setup also completed successfully; their raw
outputs are `generated-final.log`, `unused-final.log` and `native-final.log`.

The extracted host checks are diagnostics of the actual kernel functions,
not independent kernel execution. The KVM companion exercises the actual
kernel and compiled bodies. No verifier rule, helper permission, context
restriction, tier, compiler or runtime call path changes. This repairs the
central regression and keeps the original call-boundary task open.


## Split integer stack placement

Can a split native 128-bit integer keep its original alignment and argument
slots after register exhaustion, including a following scalar? The existing
BPF convention assigned its legalized words separately, admitting a wrong
native execution after trusted fallback.

The existing fixture now places a scalar stack argument before a 128-bit
value, and also places a 128-bit value after a prefix leaving only the sixth
register available. It includes naturally aligned and explicitly aligned
record controls. Every active compiled body is called from native C, a
separate compiled import and typed callx, with native fallback checked before
publication and after removal. Inputs are
`/workspaces/VERIFIER-inputs/build/stack-layout-inputs`; raw output is
`results/verifier-stack-layout/`.

The final image is Linux 7.1.8+ #18 at the canonical build path, SHA256
`5d528215eeda2beaa7a8f441284c427629e6cc2fe47e61e400ec42e7f568f3a9`.
Its native compiler is Ubuntu Clang 18.1.3. The modified upstream LLVM BPF
backend was rebuilt through the existing production command and replaced in
place; its SHA256 is
`e0b5fed1bb20ecf16628d5600b9fd23b0b98ec537dedebbe239ee848ef301465`.
The earlier backend is retained as `bpf-codegen-before` under the same inputs.
The image also includes contemporaneous peer kernel edits; those are not part
of this change.

The existing BPF calling-convention table now uses the pinned native
[LLVM 18 x86 split-argument rules](https://github.com/llvm/llvm-project/blob/llvmorg-18.1.3/llvm/lib/Target/X86/X86CallingConv.td):
a split integer does not start in the last argument register, and its first
stack word retains 16-byte alignment. The 32-bit register view shadows the
same physical slots. The existing kernel ABI planner follows the original
legacy-Clang scalar-128 convention for the native compiler: when that scalar
spills, the sixth register is shadowed and a following scalar also uses the
stack. Record-by-value arguments retain their frontend convention. Normal
argument initialization, bounds, scalar/pointer checks and entry/return proofs
remain required. There is no new classifier, adapter, operation, runtime
check, executable wrapper or per-function product selection.

A first candidate used GCC-like register reuse after the spill. It fixed the
fully spilled case but disagreed with the actual native Clang caller for the
following scalar; `first/` and `kvm-first.log` retain that failure. Native
Clang and GCC assembly diagnostics and pinned LLVM 18/19/20 tables are retained
under `native-conventions/` in the inputs. The final rule uses the actual
original compiler convention. This is not a cross-compiler ABI proof.

| Check | Result | Raw evidence under `results/verifier-stack-layout/` |
| --- | --- | --- |
| Spilled integer after an earlier stack argument | Baseline native execution differs; final execution matches | `before/native-entry-stack/results.csv.gz`, `final/native-entry-stack/results.csv.gz` |
| Actual emitted incoming frame contract | Earlier backend fails the new assertion; final compiler passes | `unit-before.log`, `unit-compiler-final.log` |
| Following scalar after a partial-register spill | First candidate differs; final native/component/callx execution matches with verified entry and callers | `first/native-entry-stack/results.csv.gz`, `kvm-final.log` |
| Shadowed-register read and mismatched incoming area | Reject | `final/native-entry-stack/controls.csv.gz` |
| Stack-bound following argument at a global call | Accept | `final/native-entry-stack/controls.csv.gz` |
| Explicitly aligned record and earlier ABI/context controls | Real KVM pass | `kvm-final.log`, `final/native-entry-stack/` |

The baseline unit assertion stops at its first mismatch; it does not establish
all later unit failures. Invalid raw-register controls are load-only and never
execute. The original native compiler's convention remains a correspondence
premise; GCC and newer-Clang objects are not covered by this KVM proof.

The naturally aligned record after an earlier spilled scalar still exposes a
separate BTF layout gap: the source uses alignment 8 while the current BTF
planner expects 16 for that size. Its normal load continues to reject and its
matching execution retains the trusted tier, including its two caller routes.
The fixture records that limit explicitly; no checker rule is weakened to
make it verified. That checkpoint left exact record alignment in the existing BTF
producer/consumer path open; the record-alignment follow-up below resolves the
reproduced case.


## REVIEW-009: one context-tag decoder

Question: do shared source context annotations retain the same independent
argument contracts and reader behavior as exclusive annotations, without
turning a declaration into a proved context transfer?

The existing `source_shared_contracts` fixture now supplies actual kernel
`__acquires_shared`/`__releases_shared`/conditional and requirement annotations
to the source reader, BTF argument-role classification, the production
`ebpfos-btf-call-types` pass, read-only body import, member forwarding, atomic
region derivation and compiler/kernel cold matching. A common C-compatible
BTF decoder returns the operation, sharing flag and payload offset. Each
consumer keeps its own resource binding and supported-effect policy.
`ImageTypes` also supplies this classification to the read-only importer.
Unknown, parameter and value tags continue to withhold argument inference;
requirements and exclusions remain real contracts. Raw-spinlock regions retain
shared mode through joins and retained scopes, rejecting mixed-mode release.
No adapter, new runtime check or verifier rule is introduced.

Setup: Ubuntu Clang 18.1.3, the retained modified LLVM 18 BPF backend, and
Linux 7.1.8+ #19 at `/workspaces/VERIFIER-inputs/build/arch/x86/boot/bzImage`,
SHA256 `dc123638f2fea717940d57f03ecedc878e122b503994a5c467193f51ff34b91f`.
Reusable source, BTF, LLVM, checker and native/component inputs are under
`/workspaces/VERIFIER-inputs/build/review009-inputs`. Raw output is under
`results/verifier-shared-context-readers/`.

| Focused check | Result | Raw evidence |
| --- | --- | --- |
| Source tags, argument-role classification and actual compiler argument contracts | Pass; nonnull/read-only contracts emitted in both sharing modes | `unit-all-readers.log` |
| Read-only import, ordinary body annotation guard and member tag forwarding | Pass | `unit-all-readers.log`, `unit-readonly.log` |
| Shared region, retained region, unknown/conditional/extra tags and mixed-mode release | Supported modes retained; unsafe modes unchanged | `unit-regions-final.log` |
| Actual compiler/kernel cold matcher in KVM | Preconditions may weaken; stronger or unproved transfers reject | `kvm-context.log`, `guest-context/assertion-entry/` |
| Shared source certificate checker in KVM | Supported contracts pass; missing caller scopes reject | `kvm-context.log`, `guest-context/` |
| Native caller, separate compiled caller and typed callx regression | Pass with original ABI/context limits retained | `kvm-call-boundary.log`, `call-boundary/` |

The first fixture used extern-only BTF formals; LLVM 18 omitted their names,
and the region reader correctly refused to guess a slot. Its image input now
uses definitions to retain those names; production binding is unchanged.
`unit-first.log` retains that fixture failure. Intermediate argument tests also
retain a test-only LLVM metadata iteration assertion and an incorrect expected
role: this reader's real finite field read requires `arg:nonnull` and
`arg:readonly`. The final test asserts those actual contracts.

Limits: the context guests execute the unchanged C certificate checker and the
actual compiler/kernel cold-matcher implementations, not source lock bodies.
The separate ABI guest executes actual compiled functions through all its
existing caller routes. Source annotations do not prove the declared lock
operation; annotated body import keeps its previous refusal. Global token
spelling does not become a formal raw-spinlock argument. Conditional transfer,
unknown resource, pointer lifetime and ownership restrictions remain. At this checkpoint the naturally aligned record gap and typed variadic-tail
limitations of the ABI guest remained open; the record-alignment follow-up
below addresses the alignment case. No measurement, full test, census or coverage run
was made. The shared kernel build includes unrelated peer work, preserved in
the checkout; the image hash identifies this execution input.

Conclusion: REVIEW-009's shared-tag argument-contract loss is fixed across the
readers with one decoder. Matching declarations still cannot authorize an
unproved source transfer. The single call-boundary task remains open.


## Record alignment retained across the call boundary

Question: can a naturally aligned record and an explicitly aligned record,
with otherwise identical fields and size, retain their original C stack
positions after an earlier spilled scalar?

The baseline `before-bind/` real KVM run reproduces the natural-record normal
load rejection. Its trusted execution through the native caller, separate
compiled caller and typed callx agrees; the explicitly aligned record already
verifies. The baseline Python assertion intentionally requires the repaired
normal tier and fails after the guest completes. The earlier `before/` stops
in the existing source/native layout diagnostic because it rejected the new
ABI-only type annotation; it is not guest execution evidence.

The existing Clang source frontend records `bpf:abi-align:<bytes>` for complete
records and record typedefs, including packing and explicit typedef alignment.
The same frontend runs automatically in native/AOT builds and configured
source captures. Its `abi-types` mode emits type metadata without declaration
witness objects. A fresh source/declaration capture clears an inherited mode
before loading its own action, preserving unused extern witnesses.

The existing BTF/DI readers preserve the annotation, keep other annotations
as obligations, and validate actual byval alignment. A single C helper in the
existing layout module decodes the fact for compiler and kernel consumers.
Cold by-value prototype matching retains alignment; pointer pointee alignment
does not change the pointer's value ABI. The existing kernel ABI planner now
uses that record alignment for stack placement instead of the old
size-based heuristic. The existing x86 JIT consumes the resulting plan and
emitted frame contract; no executable adapter, new call or verifier exemption
is inserted. Existing stack capacity and all pointer/result checks remain.

Setup: Ubuntu Clang 18.1.3; unchanged modified LLVM 18 BPF backend
SHA256 `e0b5fed1bb20ecf16628d5600b9fd23b0b98ec537dedebbe239ee848ef301465`;
Linux 7.1.8+ #22 at `/workspaces/VERIFIER-inputs/build/arch/x86/boot/bzImage`,
SHA256 `b6e1065ee0e7c898262c8096045b29f9520edfbd4dabcd5907073c609d35d5d7`.
The baseline uses #19 recorded in REVIEW-009 above. Reusable source/BTF/LLVM,
Native module, loader and compiler inputs remain under
`/workspaces/VERIFIER-inputs/build/record-alignment-inputs`.
Raw output is `results/verifier-record-alignment/`.

| Focused check | Result | Raw evidence |
| --- | --- | --- |
| Real frontend natural/explicit/packed/union/typedef facts in native and BPF BTF | Pass | `unit-final-check.log` |
| BTF import and re-emission preserve ABI tags; executable bytes unchanged | Pass | `unit-final-check.log` |
| Compiler/kernel cold alignment matching, malformed tags and existing scalar-record controls | Pass | `unit-final-check.log` |
| Native build flags, unconditional configured-source capture and fresh declaration witnesses | Pass | `unit-build-final.log`, `unit-capture-final.log`, `cli-native-capture-final.log` |
| Production native frontend builder | Pass | `build-native-frontend.log` |
| Natural record after a spilled word | Baseline normal reject; final verified entry and callers execute correctly | `before-bind/native-entry-stack/results.csv.gz`, `final-check/native-entry-stack/results.csv.gz` |
| Explicit alignment, scalar/record results, memory records, extra arguments, void and earlier context controls | Real KVM pass | `kvm-final-check.log`, `final-check/` |
| Malformed/conflicting/member-scoped record alignment and wrong frame | Normal load rejects; bad programs do not execute | `final-check/native-entry-stack/controls.csv.gz` |

An intermediate host unit exposed a missing host BTF name accessor; the shared
declaration decoder removes that duplicate lookup. `unit-final.log` retains
the failure, and `unit-final-check.log` is the final pass. `kvm-final.log`
retains a reused initramfs staging-directory error before any guest launched.
The existing guest runner now retires superseded staging after preserving raw
results; `kvm-final-check.log` is the successful final execution.

Limits: old untagged BTF retains the previous planner convention; discarded C
alignment cannot be recovered from record size or members. Newly generated
Native/source metadata must remain consistent, and a one-sided or mismatched
by-value alignment does not establish cold compatibility. No whole native
kernel was rebuilt with the new frontend for a whole-image claim; the native
module and compiled functions use it in the focused KVM proof. Typedef alignment
beyond the executed layouts is checked as metadata, without a new broad
execution claim. Source/LLVM/BTF/machine correspondence remains a premise.
Live untyped variadic tails remain trusted with normal rejection, as before;
this step supplies no tail, pointer ownership or lifetime proof. Graph cost,
coverage and whole-image gains were not measured. No full test, census,
readback, audit, F8 extension or design edit was run.

Conclusion: the observed natural-record alignment failure is fixed with one
frontend fact and the existing ABI/loader/linker path. The single call-boundary
task continues with typed variadic tails and broader original caller-context
evidence.


## Central 20261031T0838Z: retained native type witnesses

Question: can a data-only declaration witness agree with its retained native
object after the frontend learns additional ABI type metadata?

The assigned isolated test reproduces `source_declaration_type_differs` for
unchanged C: the new frontend added `bpf:abi-align` only to the reconstructed
witness, while the old native object had no such annotation. The failure came
from this workstream’s alignment producer. The strict nominal and physical ABI
comparisons correctly exposed the producer disagreement.

The existing frontend now preserves the retained native job’s metadata mode
when building definition witnesses. Legacy native objects gain no synthetic
alignment tag only on their witness; fresh `abi-types` native jobs retain
those facts in both outputs. Explicit source annotations remain intact.
The native command builder replaces inherited frontend actions once and
preserves their ABI option before requesting definition witnesses. The same
frontend handles the combined job. Ordinary fresh source/ABI compilation
continues to emit alignment automatically. No type matcher, verifier check,
Native object instruction, runtime call or prototype contract is weakened.

Setup: Ubuntu Clang 18.1.3, real native C/LLVM objects and the existing
`native_type_witnesses` tool. The exact requested pytest item runs alone with
the central venv. The extended fixture checks legacy and tagged native jobs,
unchanged C, changed nominal identity and changed calling convention. Its
output object contains type data and no executable definitions. The companion
KVM run uses the retained Linux 7.1.8+ #22 image and BPF backend identified in
the record-alignment section, with the rebuilt frontend and the unchanged
native/component/callx fixture. Reusable guest inputs are in
`/workspaces/VERIFIER-inputs/build/type-witness-inputs`.

| Focused check | Result | Raw under `results/verifier-type-witness-alignment/` |
| --- | --- | --- |
| Original unchanged-C declaration witness | Baseline rejects | `before.log` |
| Requested test alone, legacy and tagged native jobs | Pass; nominal and calling-convention changes still reject | `unit-requested.log` |
| Related native C type reconstruction | Pass | `unit-source-types.log` |
| Default source/metadata frontend modes and machine-code preservation | Pass | `unit-frontend.log` |
| Actual native, separate component and typed callx ABI execution | Real KVM pass | `kvm.log`, `guest/` |

Limits: the data-only witness comparison is a host compiler diagnostic; that
object is not itself executed in the companion guest. The guest executes the
existing actual compiled ABI bodies and checks that the frontend repair
preserves their supported contracts. This is not a whole-image Native rebuild
or a new caller/lifetime proof. Live untyped variadic tails retain their prior
normal rejection and trusted execution. No full test, census, readback, audit,
coverage/ranking measurement or F8 extension was run.

Conclusion: the assigned regression is repaired by making producers agree,
while keeping the original exact type and ABI checks. The call-boundary task
continues with safe contracts for the remaining variadic/caller cases.

## Retained variadic C prototypes

Question: can retained original C declarations and homogeneous callback tables
supply a missing variadic FUNC type without changing the native instructions
or inventing anonymous-argument capabilities?

The existing data-only witness producer already compares source C types,
nominal identity, physical LLVM types and parameter/return attributes exactly.
Those comparisons include the C ellipsis and LLVM variadic bit. Its blanket
variadic refusal prevented that evidence from being retained. Remove that
refusal while preserving the comparisons. The existing table completer now
shares one decoder between its source-pointer and table paths: the unnamed
trailing BTF type-zero parameter denotes ellipsis, and never a physical input.
The table path compares the fixed parameters, return and variadic bit; used
pointer and hidden-argument restrictions remain. The source-pointer path
keeps its exact declaration association and checks the ellipsis. Existing
native symbol, live pointer and append-only BTF checks remain.

Setup: focused tests use real Clang C declarations, original native machine
objects, data-only witness objects, actual linked C function-pointer tables
and the native BTF encoder. The variadic source/table fixture invokes native C
with both register and stack tail values. Changing the C ellipsis or physical
LLVM variadic type retains its exact rejection; a fixed table cast to the
variadic body rejects. The companion existing call-boundary guest uses the
same Linux 7.1.8+ #22 image and compiler recorded in the record-alignment setup,
with reusable inputs under
`/workspaces/VERIFIER-inputs/build/variadic-prototype-inputs`.

| Focused check | Result | Raw under `results/verifier-variadic-prototypes/` |
| --- | --- | --- |
| Original variadic data-only/source/table readers | Baseline refuses unchanged declarations | `before.log` |
| Exact witness comparisons and source/table completion | Pass, including mismatched ellipsis and physical-type controls | `unit-final.log` |
| Actual native, separate component and typed callx bodies | Real KVM pass | `kvm.log`, `guest/` |

Limits: metadata reconstruction is a host compiler diagnostic. The companion
guest executes actual ABI bodies, rather than the reconstructed data-only
object. The fixed prefix and unused-tail entry still verify; the live register
and stack anonymous-tail bodies retain normal rejection and matching trusted
execution. Retaining an ellipsis supplies no anonymous value type, memory
extent, caller authority or lifetime. No verifier/JIT check, executable body,
call path, kernel or tier policy changes in this step. No whole-image result
or full call-boundary completion is claimed.

Conclusion: original variadic C prototypes can survive the existing retained
Native metadata path with exact fixed/variadic mismatch rejection. Typed live
tail contracts remain part of the same open call-boundary task.

## Shared native value matching at variadic boundaries

Question: can the existing compiler ABI matcher preserve a variadic function's
named parameters and result through both Native preparation and strict import,
including record storage attributes, without assuming any anonymous tail type?

The baseline shared entry reader rejects unchanged unused-tail and live-tail
functions with `needs_register_abi_lowering`. The shared native value matcher
now consumes the fixed prefix and requires its variadic bit to match the C/BTF
ellipsis. The existing BTF lookup header owns the ellipsis decoder, also used
by the retained-type completer and Native import reader. All ordinary fixed
parameter and return layout comparisons remain. Clang split scalar128 arguments/results use the existing occupied-word
matcher. An empty record consumes no physical argument slot, and a record
result with no occupied native words matches its actual void physical return.

Native preparation uses that same matched ABI instead of its separate narrow
register-form filter. Strict imports accept `byval` and `sret` only after the
shared record-layout proof, preserve those attributes, and compare their types
and alignment at each fixed call site. Other unmodeled convention attributes
remain rejected. Parameter annotations must name a real named parameter; the
ellipsis cannot receive an argument contract or a debug parameter variable.
The imported subroutine type still includes the original C ellipsis. These are
compiler metadata and ABI checks, with no executable adapter or call-body copy.

Setup: Clang 18.1.3, real native ELF/BTF and the existing data-only/source-type
fixtures exercise scalar and pointer prefixes, wide signatures, register and
memory record inputs, register/memory/empty record results and void. Both
strict import and preparation are exercised. Removing a call's `byval`/`sret`,
changing its record alignment, changing a fixed signature to ellipsis or trying
to attach a contract to ellipsis rejects. The existing Native import unit entry
runs its real checks. The existing KVM fixture now sends its Native direct
imports through the production import pass, then calls the published entries
from native C, independent components and typed callx. The guest and backend
are the unchanged #22 image and LLVM backend identified in the record-alignment
setup; new reusable inputs are under
`/workspaces/VERIFIER-inputs/build/variadic-prefix-inputs`.

| Focused check | Result | Raw under `results/verifier-variadic-prefix/` |
| --- | --- | --- |
| Original shared variadic ABI reader | Rejects matching named prefixes | `before.log` |
| Record ABI importer after first prefix change | Exposes preexisting blanket record-attribute refusal | `unit-import-cause.log` |
| Exact C/BTF prefix, result and call-site attribute controls | Pass | `unit-complete-final.log` |
| Existing Native import regression entry | Pass | `unit-native-set.log` |
| Production imports plus native/component/callx body execution | Real KVM pass | `kvm-complete-imports.log`, `guest-complete-imports/` |

Limits: the new aggregate variadic prefix/result comparisons are host compiler
diagnostics. The guest executes the existing fixed and variadic ABI bodies;
its supported fixed forms keep verified loading, while live anonymous-tail
entry bodies still reject normal loading and execute trusted. The earlier
`kvm-first.log` and `kvm-final.log` predate the complete fixture import setup.
`kvm-all-imports.log` stops at a producer refusal for Clang split int128 and
does not start a guest; that matcher omission is fixed before the final run.
The ellipsis supplies no anonymous value type, extent, reference lifetime or
native caller authority. No verifier rule, JIT instruction, runtime check,
kernel/gitlink, scope option or tier policy changes. No whole-image admission,
coverage, count or full call-boundary completion is claimed.

Conclusion: the shared compiler import path now carries the already supported
native value ABI, including variadic named prefixes and proved record storage
attributes, to the existing verifier/JIT decisions. Typed anonymous-tail
contracts remain open within the same call-boundary task.

## Provider-proved unused variadic tails

Question: can a compiled direct caller verify a variadic Native call whose
actual provider cannot observe the anonymous argument list, while refusing to
infer tail types from ellipsis or a caller-owned annotation?

The existing Native memory-contract inference now analyzes variadic bodies
through the same complete provider footprint and call-closure proof. It keeps
all fixed input, explicit protocol and source-type restrictions. Materializing
an argument list, raw `va_arg`, frame/register access, opaque assembly and
unsupported calls cannot earn a guarantee. A summarized variadic callee may
ignore extra actuals only because that very callee passed the same proof.
The existing Native compilation pass emits `native:variadic_tail_unused` beside
its ordinary memory-contract fact. The existing source x86 lowering uses this
same inference before retargeting, emitting only variadic facts there. No
separate classifier, body clone, function-name selector or runtime wrapper is
added. Host machine-code comparisons retain the original native instructions.

The ordinary upstream call checker may omit the ellipsis marker only when the
actual provider FUNC in its BTF carries that guarantee for this exact prototype.
Every named argument and result still uses the original checks. A callback
prototype, a caller annotation and a parameter-scoped tag cannot identify or
prove another provider. No anonymous register, stack byte, type, reference or
lifetime is initialized by this rule. Publication preserves an existing
provider guarantee even for trusted replacements. The existing cold planner
uses that same predicate. BTF fixed/ellipsis shape decoding is shared by the
compiler readers, kernel ABI planner and call checker.

Setup: the existing provider inference controls use real C/LLVM and the
production Native compilation pass, then compare machine instructions before
and after metadata inference. Host BTF controls exercise declaration ownership,
marker shape and guarantee preservation. The existing native/component/callx
KVM fixture uses Linux 7.1.8+ #25, SHA256 `5027c7efc13f22c3acd8b0b3b11a4dac423a006049d3b01932bee433ef640eb8`, with the unchanged BPF
backend recorded above. Its Native module uses the same provider inference
pass. The live-tail placeholder providers retain explicit opaque compiler
barriers, so they earn no ignored-tail promise; their native return behavior
is unchanged. Valid entries execute through original Native callers, separately
compiled direct callers and typed callx. The guest separately removes the
replacement guarantee: verified and trusted replacements must reject at the cold target binding,
whether performed during named-source loading or later publication. Neither
rejected binding executes.

| Focused check | Result | Evidence |
| --- | --- | --- |
| Previous unused-tail direct caller | Normal load rejects; trusted execution matches | `results/verifier-variadic-prefix/guest-complete-imports/native-entry-stack/` |
| Provider proof, opaque/live-tail controls and machine preservation | Pass | `results/verifier-unused-tail/unit-final.log` |
| Cold shape/ownership/guarantee controls | Pass | `results/verifier-unused-tail/unit-cold.log` |
| Final upstream kernel build | Pass | `results/verifier-unused-tail/build-kernel-encoder-final.log` |
| Native/component/callx execution and missing-guarantee publication controls | Real KVM pass | `results/verifier-unused-tail/kvm-confirmed.log`, `guest-confirmed/` |

Reusable inputs are under
`/workspaces/VERIFIER-inputs/build/unused-tail-inputs`; its `before/bzImage`
retains the previous #22 image. The preliminary `kvm.log` was interrupted at BIOS while the common-decoder
kernel inputs were rebuilt. Its partial serial output is retained as
`preliminary-serial.log.gz`; the generated staging is retired after evidence
publication. `kvm-final.log` then stopped before boot because that staging
remained. `kvm-final-retry.log` executed the new direct caller successfully,
but the complete fixture exposed a pointer-result regression: the default
v1.25 encoder omitted Native VAR metadata. Rebuilding with the production
v1.31 encoder restores those facts; the pointer lifetime check is unchanged.
The missing-guarantee control also records the actual cold target rejection,
which may occur during source-target loading before a link is attempted.
`kvm-encoder-final.log` then executes every supported form correctly; its new
negative control still expected `EOPNOTSUPP` instead of the actual cold type
contract rejection `EPROTOTYPE`. The strict expectation is corrected before
`kvm-confirmed.log`, the final execution evidence. Raw evidence is retained.

Limits: this is an earned no-use guarantee, not a typed live-tail solution.
The unused-tail entry and its direct caller verify; the callx caller still
requires trusted loading because a function-pointer prototype supplies no
provider body guarantee. Live register/stack tails retain normal rejection
and trusted execution. The metadata rule relies on faithful original-source,
compiler and Native/BTF correspondence, just like the existing provider memory
contracts. It supplies no new reference, pointer-result or caller-context
proof, and no whole-image result or full call-boundary completion.

Conclusion: the actual provider can establish that ellipsis imposes no
anonymous-argument obligations. The ordinary checker then verifies its fixed
prefix without inventing tail capabilities. Typed live tails and callback
provider guarantees remain open in the same call-boundary task.


## Exact Native function addresses at callx

Question: can an indirect call through an actual Native function address retain
its provider's unused-tail contract, without assigning that contract to every
callback sharing its prototype?

The existing verifier now retains the resolved kernel BTF FUNC ID for a
component's typed function-symbol load. The same register and stack-spill
state carries that identity; state comparison keeps different FUNC IDs distinct.
Field loads retain their FUNC_PROTO and acquire no provider identity. A shared
prototype decoder handles both representations, including function-pointer
arguments. The existing cold resident-function resolver identifies the provider in its
owning BTF image, rejecting ambiguous core names and private/nonresident
module definitions. The existing used-BTF/module-reference path retains
symbol lifetime.
Caller-owned source BTF continues through its previous trusted address path.
The function value supplies no data-memory view or dereference permission;
existing address-only arguments retain their representation check.

An exact-symbol callx requires the same actual Native provider memory contract
as an ordinary direct Native call. Registered kfuncs still require their
registered effect protocol and are rejected by this new symbol route. The
existing direct Native reference/lock/IRQ/RCU exclusions, argument/result
checker and transitive resource summary are now shared with this route.
Administrator and JIT requirements remain. The JIT, LLVM, emitted executable
call path and cold replacement-guarantee checks are unchanged. No runtime
adapter, target dispatch, symbol whitelist or prototype-wide tail assertion
is introduced.

Setup: the existing native-ABI source/module/loader guest fixture now retains
actual function addresses through volatile local storage and emits callx.
Its address-using source compile uses the existing production source-declaration
frontend and boundary pass, consuming compile-time witnesses into exact extern
FUNC debug types before optimization. ABI-only fixture compilation had omitted
these extern FUNCs; the shared declaration fixture now also covers an addressed
variadic function that has no direct source call. Its
ignored-tail provider is an ordinary exported Native function, rather than a
registered kfunc. The positive program runs against the linked compiled body
and again against the restored Native body, with distinct expected results.
Live-tail and mixed-provider function values must reject normally; their bodies
never execute in these controls. The previous field-loaded callback remains
prototype-only and requires trusted loading. Existing native C, independent
component, field-callx, ABI, sleepability and publication controls run in the
same guest.

Kernel change: `c690843ec904ef5109e98a8401d19212e36aecac`. The focused
unit and KVM checks completed before this commit. The tested source retained
the shared tree's contemporaneous LINK changes and unrelated linker-script
draft; only the owned verifier patch is committed here.

The corrected Linux 7.1.8+ #26 image is
`/workspaces/VERIFIER-inputs/build/arch/x86/boot/bzImage`, SHA-256
`85ffecf1c5aec4818f769e8d47eee976f80e70722e496679a8cac8cd21349a85`.
It uses the retained Native pahole v1.31 encoder and Clang 18.1.3. The BPF
backend is unchanged at SHA-256
`e0b5fed1bb20ecf16628d5600b9fd23b0b98ec537dedebbe239ee848ef301465`.
The baseline is the retained #25 image, SHA-256
`5027c7efc13f22c3acd8b0b3b11a4dac423a006049d3b01932bee433ef640eb8`.
Both runs use the same completed fixture and production declaration path.

| Focused check | Result | Raw evidence |
| --- | --- | --- |
| Baseline exact symbol, before/after compiled publication | Normal load rejects with address-only `rdonly_mem(sz=0)` at callx | `results/verifier-callx-symbol/before-complete.log`, `before-complete/native-entry-stack/variadic_unused_symbol.verifier.gz`, `variadic_unused_symbol.compiled.verifier.gz` |
| Actual verifier prototype decoder and shared resident-symbol/Native-footprint controls | Pass | `results/verifier-callx-symbol/unit-final.log` |
| Shared source declarations, variadic address witness and unchanged Native machine body controls | Pass | `results/verifier-callx-symbol/unit-declarations.log` |
| Exact source symbols retained as relocations and indirect calls | Pass | `results/verifier-callx-symbol/compiler-final.log` |
| Final upstream kernel build | Pass | `results/verifier-callx-symbol/build-final.log`, `identity.log` |
| Exact-symbol callx to linked compiled body and restored Native body | Verified; distinct expected results match in real KVM | `results/verifier-callx-symbol/kvm-final.log`, `final/native-entry-stack/symbol-callx-compiled.csv.gz`, `symbol-callx.csv.gz` |
| Registered live-tail and mixed-provider symbol controls | Normal load rejects the missing ordinary Native function contract; no bad body executes | `results/verifier-callx-symbol/final/native-entry-stack/variadic_live_symbol.verifier.gz`, `variadic_mixed_symbol.verifier.gz` |
| Existing Native/component/field-callx ABI, context and replacement-guarantee controls | Real KVM pass; prototype-only variadic field remains trusted | `results/verifier-callx-symbol/final/native-entry-stack/` |

The first build caught an obsolete fixed-offset field reference; the current
verifier represents that offset in `var_off`. `build-first.log` records the
compile error and the interrupted remaining build; only `build-final.log`
provides successful build evidence. An initial compiler diagnostic split a
function at a local label; the complete-function diagnostic passes. The first
guest preparation used the old fixture call to `rt_kernel_rule_link` and did
not boot: LINK `0e40214aad` added an explicit cgroup scope, so the fixture now
passes zero for its original global rule. The next baseline boot stopped at
object opening because ABI-only fixture compilation omitted addressed extern
FUNC BTF. That is not call-admission evidence. The completed baseline and final
runs use the production source-declaration frontend/boundary consumer. These
intermediates remain in `before.log`, `before-kvm.log` and their raw directories.

Reusable final source, Native module, BTF, LLVM, BPF objects and driver remain
under `/workspaces/VERIFIER-inputs/build/callx-symbol-inputs/final`; the complete
baseline inputs are under `before-complete`, and `before/bzImage` retains #25.
There is still one VERIFIER build directory. No raw results were deleted.

Conclusion: exact resident Native function values can retain their actual
provider contract across an indirect call without assigning that contract to
prototype-only callback fields. Both call routes share the existing checks;
no new live-tail or registered-effect permission is inferred.

This step does not infer callback targets from const storage or a pointee type,
verify live anonymous arguments, or transfer registered reference effects into
callx. The Native BTF/body/symbol and compiler correspondence remain premises.
The single call-boundary task remains open.


## Retain source scalar-tail types and preserve them at publication

Question: can the existing source frontend retain the scalar types required by
an original C variadic body, and can cold publication prevent a replacement
from requiring more or different anonymous inputs?

The declaration frontend now follows actual Clang `va_start`, `va_arg`,
`va_copy` and `va_end` nodes for automatic local lists through their source
CFG. States retain each list's position and the required typed prefix. A
conflicting join or back edge leaves the fact unproved, without a traversal
budget. Starts, copies and restarts preserve the original input positions;
lexical declarations clear previous positions. The proof also checks paths
that never return: a reachable cycle that can avoid reading the prefix cannot
justify requiring it from every original Native caller. Each observed prefix
must agree in signedness and precision, including nonreturning paths.

The emitted function declaration fact is
`native:variadic_scalar_tail:` followed by the actual `s32`, `u32`, `s64` or
`u64` source types. It leaves the real C prototype and its ellipsis intact.
Optional or conflicting reads, unbounded consumption, escapes, direct list
mutation, cleanup callbacks, unknown calls, assembly, pointer/record values
and unsupported integer precisions produce no fact. The function still reaches
the existing compiler, verifier and JIT decisions. No source or Native body is
changed by the producer. These source/CFG facts rely on the original AST,
CFG, compiler and Native/BTF correspondence; no new correspondence theorem
is claimed.

The existing shared cold-layout header owns the one BTF decoder. It rejects
malformed, duplicated, parameter-scoped, nonvariadic and contradictory facts;
a FUNC_PROTO or caller-owned tag cannot supply another FUNC's source evidence.
The existing fixed-argument reader recognizes this independent anonymous-input
fact without dropping real pointer-role contracts. The shared cold comparator
now requires a replacement's declared scalar prefix to fit the Native prefix
with the same types. This check precedes trusted handling. Absent legacy Native
facts cannot establish a newly declared requirement: consistent Native and
compiled producers are needed. The previous unused-tail guarantee remains
independent and preserved. An absent compiled fact is unproved, not a proof of
zero consumption: legacy/trusted behavior still relies on its existing source,
body and caller correspondence assumptions. This step checks newly declared
scalar requirements and claims no complete bound for unknown bodies.

This is a source/type and publication step. **No anonymous register or incoming
stack byte is initialized by this change.** Real live-tail bodies still fail
normal verification and execute through the existing trusted tier. The next
step must check actual callers and type the entry/save/overflow areas from
these requirements. Field-only callback types still supply no provider fact.
No runtime adapter, code cache, call dispatch, operation, limit or tool/pipeline
is added. The existing declaration producer, BTF readers, cold comparator and
native ABI fixture are extended.

Kernel change: `0c377746724d04276580d53accc591c6eb5ea8ee`. Focused unit and
KVM validation completed before committing. The tested source retained the
shared tree's unrelated linker-script draft; that draft is not in this change.

Setup: Linux 7.1.8+ #27, image
`/workspaces/VERIFIER-inputs/build/arch/x86/boot/bzImage`, SHA-256
`8e6a7fc6541db071d1f17402412ebb0b353dfb7990031aacc98b3079def0b77c`;
Native Clang 18.1.3 and the retained pahole v1.31 encoder. The BPF compiler
is unchanged at SHA-256
`e0b5fed1bb20ecf16628d5600b9fd23b0b98ec537dedebbe239ee848ef301465`.
The baseline is #26, SHA-256
`85ffecf1c5aec4818f769e8d47eee976f80e70722e496679a8cac8cd21349a85`.
Reusable inputs are under
`/workspaces/VERIFIER-inputs/build/scalar-tail-inputs`, with `before/bzImage`
and separate baseline/final guest preparations. The Native fixture's live-tail
providers now genuinely read their scalar lists into volatile private locals
while retaining their zero baseline result. Both Native and BPF BTF must retain
the actual typed prefixes. Ordinary Native C, separate components and field
callx continue to execute the existing ABI cases with their declared tiers.

| Focused check | Result | Raw under `results/verifier-scalar-tail/` |
| --- | --- | --- |
| Previous declaration frontend | Missing scalar-tail fact; stops at first positive case | `before.log` |
| Source CFG/types, positive and unknown controls; Native machine body equality | Pass | `unit-source-final.log` |
| Actual shared decoder, typed-prefix compatibility and malformed/ownership controls | Pass | `unit-decoder-final.log` |
| Fixed-pointer roles remain independent of a valid scalar-tail fact | Pass | `unit-source-final.log`, existing reader fixture |
| Retained Native type-witness regression, with actual producer tools supplied | Pass | `unit-witness-final.log` |
| Canonical kernel build | Pass | `build-kernel.log`, `identity.log` |
| Previous kernel cold binding | Accepts a longer prefix and changed scalar type in verified and trusted tiers | `before-kvm-valid/native-entry-stack/unused-tail.csv.gz` |
| Final source BTF checks and cold matching/stronger/type-change controls | Real KVM pass; matching prefix binds, incompatible declarations reject `EPROTOTYPE` in both tiers | `kvm-final.log`, `final/native-entry-stack/scalar-tail-source.csv.gz`, `unused-tail.csv.gz` |
| Existing ABI/context/unused-tail/symbol-callx controls | Real KVM pass; live tails retain trusted entry/call/callx | `final/native-entry-stack/` |

The cold-prefix controls use a synthetic constant body of the original
instruction extent, so both tiers reach publication without reading anonymous
inputs. Their matching and mismatching declarations differ only in the tested
prefix. These synthetic bodies are never called and do not establish live-tail
admission or execution. The initial baseline fixture shortened the body and
failed the BTF line-info check before publication; `before-kvm.log` retains
that diagnostic and is not contract evidence. `before-kvm-valid.log` is the
completed old-kernel control. The first witness invocation skipped because
its tool environment was absent; `unit-witness-final.log` is the actual run.
Initial count-only development diagnostics predate the final typed format and
are retained as intermediate logs, not final results.

Limits: this fact does not describe pointer/record/floating-point anonymous
inputs, optional or relational prefixes, general list forwarding, or dynamic
iteration contracts. It supplies no write authority, memory lifetime or entry
capability by itself. Existing bounds, pointer, context and result checks remain.
There was no full `make test`, measurement, ranking, coverage or F8 work. One
VERIFIER build directory and all raw results remain. Regenerating source facts
requires consistent Native and compiled producers; older Native facts are not
silently upgraded.

Conclusion: the real source can provide a typed scalar-prefix requirement, and
cold publication now preserves that requirement even for a trusted replacement.
Using it to verify live anonymous inputs remains open in the same call-boundary
task.


## Complete-word scalar variadic inputs, 2026-10-31

Question: can the source-proved scalar prefix supply normal entry and caller
verification without declaring every remaining argument register initialized?

Setup: the existing production compiler, component loader and native ABI guest
fixture use Linux 7.1.8+ #28. The retained image SHA256 is
`bbd87e0c256a117da2d2a81a22606bca7c2ea3c8294f723435dc424ed5abd688`;
the modified upstream BPF target is
`955919ccde8b07524c37d27e67a0f358c64dabc2ec1402344c567e97ce433a4c`.
Inputs are under `/workspaces/VERIFIER-inputs/build/live-tail-inputs`, raw
output under `results/verifier-live-tail`. The prior #27 image and compiler
remain in the inputs' `before` directory. This step does not rerun that image;
the preceding scalar-tail milestone retains its actual live-tail rejections.
The Native BTF encoder remains the production v1.31 tool, with configured
version 131. No JIT transport or ordinary executable call path changes here. The kernel change is
`2325bfc12d59ce2d5af5cf431334636608701f37`, pushed before the parent gitlink.

The existing shared native ABI planner continues its named register allocation
and stack extent for the declared tail, retaining sret slots, record rollback
and split-integer conventions. Only complete 64-bit scalar words receive input
permission. Caller checks require initialized scalars in every declared GP or
overflow slot, even if the particular callee body does not read them. The
independent entry state initializes only those words, leaving unproved,
out-of-prefix and narrow inputs unavailable. Existing named pointer, result,
context and Native effect checks still apply.

The existing source-to-LLVM va_list rule reads raw annotation operands and the
shared typed-tail decoder to describe the required physical extent. The
upstream BPF target saves only required remaining argument registers and records
the exact overflow area. It retains that extent even without va_start. A
source fixture proves a short live prefix and its selective save; an explicit
IR control removes the retained intrinsic to test the no-va_start branch.
Clang itself retained va_start after removing unused va_arg reads, so this is
not reported as an observed source optimizer deletion. An irrelevant patch
backup hunk was removed; applying the final production patch sequence reproduces
the exact built target source files (`patch-application-final.log`).

| Check | Result | Raw evidence |
| --- | --- | --- |
| Upstream kernel build | pass | `build-kernel.log` |
| Upstream BPF target build | pass | `build-codegen-final.log` |
| Final patch application matches built implementation | pass | `patch-application-final.log` |
| Source/compiler, record/sret tail placement, ABI tail layout and earlier fixed-form controls | pass | `unit-prefixes.log` |
| Native entry trust/helper restriction regression | pass | `unit-context.log` |
| Actual native and component execution, normal entry/caller load and negative controls | pass | `kvm-typed.log`, `kvm-typed/native-entry-stack/*.gz` |

The first attempt stopped in host lowering: a typed DINode annotation iterator
asserted on raw tuple metadata. `unit-final.log` and `kvm-final/lower.log.gz`
retain it; no guest started in that attempt. After raw-operand access was fixed,
`unit-metadata.log` and `unit-optimized.log` exposed only the test's incorrect
assumption that Clang removed va_start. The final explicit IR control corrects
that assumption. `patch-application.log` initially compared a partially applied
sequence to the fully patched target; the final log applies the complete
remaining production sequence. These diagnostic failures are not execution
evidence. The shared guest launcher honors the repository's available-memory
requirement; waiting output does not count as a KVM run.

Limits: narrow scalar facts remain metadata, with no new high-byte, extension or
padding permission. Pointer/record/unknown/dynamic anonymous values, field-only
callback provider contracts, and ordinary Native live-tail memory-footprint
closure remain open. The registered scalar Native fixture supplies its existing
effect protocol; this does not make registration optional or erase effects.
Only the declared scalar prefix is established, not general C variadic type
safety or whole-image admission. All raw outputs remain; one build directory is
retained. No full test, measurement, ranking, coverage, readback, audit or F8
work was run.

The actual compiled GP-plus-overflow and stack-tail entries load normally as
verified, and their direct compiled callers also verify. Original native callers
and linked component callers reach the compiled bodies directly and return the
expected weighted argument results. The driver first confirms the resident
Native fallback's distinct zero result, so a successful invocation alone cannot
masquerade as compiled execution. Field-only variadic callx still rejects normal
verification and executes only in the explicitly recorded trusted tier. Existing
fixed argument/result, pointer, void, empty-record, split-integer, sleepability,
symbol-provider and task-context controls remain passing in the same guest.

The new kernel controls admit the exact complete-word prefix, reject missing
register/stack words and pointer words with EACCES, reject wrong frame extents
with EINVAL, and reject narrow caller tails with EOPNOTSUPP. Independent entry
controls leave unproved, narrow and beyond-prefix inputs unavailable. These bad
programs are load-only controls and never execute. The existing synthetic cold
comparison controls use constant bodies at the original instruction extent;
matching requirements publish, while a longer or changed prefix still fails
EPROTOTYPE in both verified and trusted tiers. Their publication is not source
body execution evidence.

Conclusion: source-proved complete 64-bit scalar variadic prefixes now verify
through the original native entry and direct component boundary. Broader
anonymous types and provider contracts remain in the same call-boundary task.


## Mixed-width scalar variadic inputs, 2026-10-31

Question: can source-proved signed and unsigned 32-bit variadic values verify
without treating their unproved upper register bits or stack padding as inputs?

Setup: the existing compiler and native-entry guest fixture use Linux 7.1.8+
#31, image SHA256
`d9714312ef94aaaaa8c46a33a2fb4671c05dd04777d360664f23d74e21c8365f`,
and the modified upstream BPF target SHA256
`694eae806a6c157e7a1a9ad0825390ca7cc9dfcb1b24e2ad71f5276f457bda87`.
The retained #28 image and old compiler are under
`/workspaces/VERIFIER-inputs/build/narrow-tail-inputs/before`; final reusable
inputs are in its sibling `calls` directory. Raw output is retained under
`results/verifier-narrow-tail`. The production Native BTF encoder remains
v1.31 with configured version 131. The kernel change is
`5ec455532482366b54740988439fcbed59b0ce72`, pushed before the parent gitlink. The image retains contemporaneous peer
kernel edits; the tested image identity above is the execution reference.

The existing shared source-tail decoder still supplies actual scalar types.
The source-to-LLVM va_list module now also carries their physical widths into
the existing upstream BPF target. Required GP inputs are saved at their actual
width in the same native save-area positions; overflow slots retain their
native eight-byte stride. No JIT instructions, runtime checks, adapters or
ordinary source calls are added. The existing JIT emits the selected narrow
stores, reads, arithmetic and extensions.

The verifier records low-word-only native register inputs separately from a
complete scalar register. Its existing opcode reader permits actual low-word
operations and encoded sign extension, while full-width reads reject. Actual
ALU32, MOV32 and extension operations produce complete result values. Range
widening preserves the permission, and state comparison distinguishes it even
when scalar bounds are imprecise. Native padding has its own unavailable byte
state: privileged uninitialized-local policy does not make those argument bytes
readable. Partial spills preserve it, and liveness cleanup cannot replace it
with privileged-readable dead local bytes. Actual writes may initialize the
padding. Ordinary local uninitialized-stack policy is unchanged.

The same tail argument checker reads only each declared scalar width, rejects
pointer words and checks the complete declared prefix. A matching narrow tail
can forward its low word directly. Independently checked named arguments still
assume complete register values, so changing a prototype cannot widen a partial
input: its actual BPF normalization must happen first. This also applies to
ordinary Native/kfunc scalar checks. Source-level component callers emit their
normal width operations; there is no call-site adapter.

| Check | Result | Raw evidence |
| --- | --- | --- |
| Corrected old-image baseline | GP narrow entry and direct narrow callers reject normal verification; trusted weighted execution succeeds | `before-valid.log`, `before-valid/native-entry-stack/results.csv.gz` |
| Production upstream BPF target build | pass | `build-codegen.log` |
| Final kernel build | pass | `build-kernel-calls.log` |
| Compiler widths, fixed ABI forms, actual opcode/read helper and entry-context regression | pass | `unit-calls.log` |
| Actual native/component calls and normal entry/caller verification | pass | `kvm-calls.log`, `calls/native-entry-stack/results.csv.gz` |
| Padding, pointer, join, forwarding and cold-contract controls | pass | `calls/native-entry-stack/controls.csv.gz`, `unused-tail.csv.gz` |

The baseline GP failure is the old 64-bit register save reading an unavailable
R2. The old stack-only entry already passed under privileged uninitialized-stack
policy; its direct caller remained trusted. This is not reported as a newly
accepted stack entry. The final GP and stack-tail entries and direct callers
all verify. Their bodies return weighted combinations of signed, unsigned and
64-bit values supplied in registers and overflow storage, including negative
signed and high-bit unsigned inputs. Native and component routes reach those
compiled bodies directly. The driver first establishes a distinct zero Native
fallback result. Field-only variadic callx still rejects normal verification
and executes in its explicitly recorded trusted tier. Existing fixed argument,
record/result, pointer, empty, void, split-integer, sleepability and context
controls remain passing in the same guest.

The load-only controls accept low-word moves, arithmetic, extension, narrow
spills/loads, explicit normalization and matching narrow forwarding. Full-width
reads, high padding, a low word known zero with unproved high bits, joins that
leave a partial path, pointer words and prototype widening reject. Rejection
checks include the intended raw diagnostic, so a malformed local frame cannot
stand in for a padding test. Unsafe control programs never execute. Existing
cold matching remains exact in both verified and trusted tiers.

Diagnostics retained: `before.log` stopped at a fixture address-table omission
before the new functions were invoked; it is not the baseline gain evidence.
The corrected `before-valid` run supplies that evidence. The initial kernel
build stopped on a helper-signature edit and was corrected before execution.
`unit-widths.log` stopped because the new host test used raw kernel UAPI headers;
the corrected test uses the shared exported UAPI. The #29 guest in
`kvm-initial.log` verified and executed the new source bodies, but its spill
control lacked local frame storage and failed before exercising the spill.
The corrected #30 `kvm-padding.log` passed; #31 `kvm-calls.log` is the final
execution after the additional prototype-widening checks. The latter issue was
found by inspection, not claimed as an executed old-kernel counterexample.

Limits: the host register helper test isolates the actual kernel opcode/read
functions with a minimal environment; real state, stack and ABI evidence comes
from KVM. These scalar-prefix facts establish no anonymous pointer/record,
dynamic-tail, write-authority, reference or lifetime contract. Ordinary Native
live-tail memory-footprint closure and field-provider evidence remain open.
Named narrow-input and broader pointer-result contracts are not strengthened by
this step. No new formal producer/verifier/JIT correspondence theorem,
whole-image admission, performance or coverage claim is made. There was no full
`make test`, measurement, ranking, readback, audit or F8 work. One build directory
and all raw results remain.

Conclusion: mixed 32/64-bit scalar variadic prefixes can verify at their original
native entries and direct component boundaries while keeping unproved bits
unavailable. Broader anonymous types and provider contracts remain within the
same call-boundary task.


## Named 32-bit scalar input permissions, 2026-10-31

Question: does a function's real C/BTF 32-bit parameter authorize reads of the
upper native register word or its stack-slot padding, and can the defined low
word forward directly to another matching callee?

Setup: the existing production ABI fixture uses Linux 7.1.8+ #33, image SHA256
`668937fcad10659729191bc4536238c433712597f409cd0c39b077e1554f834d`.
The upstream BPF target is unchanged, SHA256
`694eae806a6c157e7a1a9ad0825390ca7cc9dfcb1b24e2ad71f5276f457bda87`.
Reusable inputs are under `/workspaces/VERIFIER-inputs/build/named32-inputs`;
raw output is under `results/verifier-named32`. The #31 pre-change image is
retained in `before`, and the unpublished #32 intermediate is retained in
`before-linked`. The production Native BTF encoder remains v1.31/configured 131. Kernel commit
`5a37cd9e0126afe2e97d6b9f68c786994dbe134f` was pushed before the parent gitlink.
The matching Clang18 development headers were absent from the node;
`clang-sdk.log` records restoration of the existing build dependency. That
failure stopped host preparation, not guest execution.

The existing verifier module now derives a named scalar's input width from its
actual BTF type. Exactly 32-bit integers and four-byte enums, including qualified
aliases, supply their low word. Pointers, records, smaller/bit-precise and wider
scalars retain their previous handling. Global caller checks, ordinary Native
and kfunc checks, callback prototypes and stack count operands use the same
width reader. Independent entries carry the existing low-word-only permission;
stack arguments mark their upper slot bytes unavailable. Existing explicit
full-register maximum contracts retain their current stronger handling. No new
argument role, runtime wrapper, operation, gate or limit is introduced.

The low-word abstract value is represented with its actual numeric width, while
the physical permission still rejects a full-width read until normalization.
This allows normal 32-bit value identity through compiler operations and caller
bindings. A discovered linked-value defect required a companion correction:
synchronizing bounds copied the known register's initialization permission.
It now preserves the destination's permission, for ordinary and delta-linked
registers and spills. Updating a constraint is not an executed write.

| Check | Result | Raw evidence |
| --- | --- | --- |
| Old #31 load-only controls | admits unproved full-word/padding reads and widening under a named 32-bit prototype | `baseline-valid/named32-baseline/controls.csv.gz` |
| Unpublished #32 linked-value controls | admits the alias and delta-alias padding reads | `linked-before/named32-baseline/controls.csv.gz` |
| Final kernel build | pass | `build-kernel-linked-final.log` |
| BTF-width, actual register-read/linked-value helper and entry-context units | pass | `unit-linked.log` |
| Final Native C, component and callx execution plus normal verification | pass | `kvm-linked.log`, `linked/native-entry-stack/results.csv.gz` |
| Final input, padding, widening, linked-value and earlier ABI controls | pass | `linked/native-entry-stack/controls.csv.gz` |

The baseline and intermediate controls load synthetic bodies through the
existing control producer. Unsafe controls never execute; their admissions are
not claimed as an executed leak. The final controls accept low-word moves,
explicit extension, matching forwarding and actual normalization, while rejecting
wide reads, padding, widening to a 64-bit callee and linked-value observations.
Raw diagnostic checks ensure these reject for their intended reason.

The actual source bodies mix signed/unsigned 32-bit arguments in registers and
beyond the register argument area, returning weighted values. A separate source
body forwards its int argument to an ordinary Native C int consumer. The test's
native invocation deliberately supplies unrelated upper RDI bits. The source
entry, direct component caller and callx route all verify and return the expected
values. The forwarding source's BPF body begins with the Native call itself;
there is no adapter or inserted normalization move. The resident Native fallback
is deliberately a distinct zero result, so unchanged fallback execution cannot
satisfy the compiled-result check. This is publication/ABI evidence, not a claim
that the deliberately different fallback is a same-source differential oracle.

LLVM and JIT code are unchanged: their existing 32-bit operations and native
entry transport supply the tested behavior. The verifier now uses the same
actual parameter width. Earlier record, pointer, void, split-integer, variadic,
sleepability and context controls remain passing in the same guest.

Intermediate diagnostics remain: the first kernel build used an unavailable
local BTF identifier and was corrected before testing. The temporary baseline
harness initially omitted the shared libbpf load-options header and did not
start a guest. An empty launcher produced no evidence in `kvm.log`; the explicit
`kvm-real.log` invocation then stopped on missing Clang AST headers. After SDK
restoration, `kvm-sdk.log` passed, but a synthetic control overwrote the real
forwarding entry's verifier-log filename. The control was renamed and
`kvm-final.log` passed with distinct logs. The later linked-value counterexample
was then reproduced on #32 and repaired before the final #33 run. These earlier
passes do not replace `kvm-linked.log` as final evidence.

Limits: this step covers plain exactly 32-bit named scalar contracts. It does not
change explicit maximum-contract encoding, infer subword canonical ranges,
prove non-byte-width inputs, or supply anonymous pointer/record/dynamic-tail
contracts. Native memory closure, field-specific provider evidence, general
ownership/lifetime and broader caller-context premises remain open. The host
linked-value test runs the actual copy/refinement functions with inert numeric
helpers; it establishes the permission-copy property only. Actual full verifier
state and ABI evidence comes from KVM. No formal correspondence theorem,
whole-image gain, coverage, ranking or performance claim is made. No full test,
measurement, readback, audit or F8 work was run. One build directory and all raw
results remain.

Conclusion: plain named 32-bit inputs now retain exactly their declared word at
the original Native boundary and matching calls. Value refinement cannot turn
unproved physical bits into initialized input. The single call-boundary task
continues with the remaining type and provider contracts.

## Bounded 32-bit scalar inputs, 2026-10-31

Question: can an explicit scalar maximum on a real C int initialize its
unproved upper native word, and must a matching caller initialize stack-slot
padding or constrain bits outside that C value?

Setup: the existing ABI guest uses Linux 7.1.8+ #35, image SHA256
`6a287e94ce299d20c8b505d1d638863208246a2c855ebdd9bdf60383a47e6446`,
and unchanged upstream BPF codegen SHA256
`694eae806a6c157e7a1a9ad0825390ca7cc9dfcb1b24e2ad71f5276f457bda87`.
Kernel commit `ffe3016aee4211ac2a84f990ee80087b9de4cc53` was pushed before the parent gitlink.
The configured v1.31 Native BTF producer remains in use. Reusable source,
BTF/LLVM, module, compiler outputs and loaders are under
`/workspaces/VERIFIER-inputs/build/bounded32-inputs`; raw output is under
`results/verifier-bounded32`. The baseline image is retained in `before/bzImage`
with SHA256 `668937fcad10659729191bc4536238c433712597f409cd0c39b077e1554f834d`.

The existing global argument checker now uses the shared BTF input-width
reader for bounded arguments as well as plain arguments. A 32-bit maximum
checks the unsigned low-word range, matching the existing Native kfunc rule;
64-bit and non-native global checks keep their full-width behavior. Entry
bounds still refine the abstract value, but they no longer grant initialized
upper physical register bits. Incoming bounded stack words retain unavailable
padding. Caller stack loads inspect the declared word while retaining the
full ABI slot allocation requirement. Out-of-range and unknown values still
fail, and a bounded 32-bit value cannot feed a 64-bit formal without actual
normalization. Even a zero maximum does not authorize an upper-word read.
No new classifier, runtime operation, wrapper, check, gate or budget is added.

| Check | Result | Raw evidence |
| --- | --- | --- |
| Baseline actual load-only KVM | admits upper-word and padding reads, including a zero-bound read; rejects valid unrelated upper bits and a low-word-only stack argument | `before/bounded32-baseline/controls.csv.gz` |
| Final kernel build | pass | `build-kernel-final.log` |
| Focused actual verifier helpers and entry-context host checks | pass | `unit-final.log` |
| Matched Native C, component and callx execution | pass, normal entry loads verified | `kvm-matched.log`, `matched/native-entry-stack/results.csv.gz` |
| Bound, width, padding and existing ABI controls | pass | `matched/native-entry-stack/controls.csv.gz` |

These extend the existing synthetic ABI controls and actual source functions;
no new host test item is added. The existing KVM function check is now marked
and listed in `docs/testing.md`. Its prepared inputs are recorded in the
experiment config. Source functions mix signed/unsigned inputs in registers
and on the stack; their actual declarations, Native definitions and compiled
entries carry matching 32-bit maximum contracts. The original C int forwarder
still reaches its ordinary Native consumer directly, including the existing
native invocation with unrelated upper RDI bits. The contract is checked on
the actual C value; it is not a promise about unused machine bits.

The first final-image guest (`kvm.log`, `final`) completed execution and passed
the new synthetic controls, but its assertion correctly rejected trusted
entries: source definitions carried the new maxima while the Native module's
definitions omitted them. Declaration attributes had not supplied those
parameter facts to the Native definition. Matching the actual definitions
repaired the fixture; `kvm-matched.log` is the authoritative final execution.
The earlier fallback is not credited as verified execution. All raw logs are
retained. The deliberately distinct Native fallback bodies remain a fallback
detector, not a same-source differential oracle.

Limits: exactly 32-bit named values share the existing input permission;
subword and non-byte-width contracts are unchanged. The synthetic bound-31
and zero-bound bodies are load-only controls, and unsafe controls never
execute. Executed source contracts use the full unsigned 32-bit bound;
smaller-bound enforcement is established by the load controls. This does not
infer native caller preconditions, source bounds, pointer ownership/lifetime,
anonymous non-scalar tails or missing field-provider facts. LLVM and JIT code
are unchanged. No new formal theorem, whole-image gain, coverage, ranking,
performance, full test, measurement, readback, audit or F8 claim is made.

Conclusion: explicit scalar bounds now constrain the C-width value without
inventing physical initialization. Bounded and plain 32-bit arguments use the
same entry and matching-call permissions; broader call-boundary contracts
remain open.


## Native subword argument contracts, 2026-10-31

Question: do signed/unsigned char, short and Boolean parameters retain the
same promoted C values at independent entries, matching calls and typed Native
boundaries, without granting unused upper bits or stack padding?

Setup: the existing production source/BTF/LLVM and native-entry fixture runs
Linux 7.1.8+ #37, image SHA256
`d96d6857abd064df9197affb88a85cb58116d0b869a348e018362dee4861b66d`.
The upstream BPF target is unchanged, SHA256
`694eae806a6c157e7a1a9ad0825390ca7cc9dfcb1b24e2ad71f5276f457bda87`;
Clang18 and the configured Native BTF v1.31 encoder remain the producers.
Kernel commit `52b8003020322cea78cb2bed75fc436efe24cf26` was pushed before the parent gitlink.
Inputs are under `/workspaces/VERIFIER-inputs/build/subword-inputs`; raw output
is under `results/verifier-subword`. The old #35 image is retained under
`before/bzImage` with SHA256
`6a287e94ce299d20c8b505d1d638863208246a2c855ebdd9bdf60383a47e6446`.

The existing verifier module now decodes scalar precision and signedness once
for native entry initialization, globals, ordinary Native calls, registered
kfuncs and typed callbacks. This replaces the separate Native/callback range
readers. Ordinary byte/halfword integer and enum parameters use the native C
ABI's promoted low word; Boolean values retain their logical zero/one range.
Independent entries retain signed or unsigned subword ranges while marking
the upper physical word unavailable. Incoming stack parameters retain their
canonical low word and unavailable upper slot bytes. Callers must supply that
same promoted value; initialized low-word stack arguments do not need padding.
Unknown or incorrect promotion rejects. Explicit 32-bit bounds and all prior
width/padding restrictions remain. Non-byte-width integer permissions retain
their previous handling, independently of the logical precision decoder.

| Check | Result | Raw evidence |
| --- | --- | --- |
| Baseline load-only KVM | admits unproved wide/padding reads and invalid promoted globals; misses entry ranges and rejects low-word-only stack forwarding | `before/subword-baseline/controls.csv.gz` |
| Final kernel build | pass | `build-kernel-final.log` |
| Existing BTF-width, read-permission, linked-value and context host checks | pass | `unit-final.log` |
| Actual Native C, component and callx execution | pass, subword entry and callers normally verified | `kvm.log`, `final/native-entry-stack/results.csv.gz` |
| Signed/unsigned/Boolean promotion, range, width and stack controls | pass | `final/native-entry-stack/controls.csv.gz` |

The actual source function mixes signed/unsigned char and short, Boolean and
register/stack parameters in a weighted scalar result. Its Native C invocation,
direct component caller and field-loaded callx all execute the compiled body
and match the expected C conversions. Existing record, split integer, void,
pointer, variadic, bounded-word, context and sleepability controls remain in
that same guest. The existing host width test now includes subword/Boolean,
packed-enum and non-byte precision controls; no new host test item is added.
The existing KVM function check remains listed in `docs/testing.md`.

Synthetic entry range controls use invalid scalar dereferences only on paths
that are impossible under the declared promoted type. These bodies are loaded,
never executed; the old verifier correctly refused those bodies without the
missing type facts. Separate invalid-promotion, full-word and padding bodies
also never execute. The baseline's unsafe admissions are load evidence, not an
executed leak. The source fixture's deliberately distinct zero-return Native
fallback remains a publication detector, not a same-source differential oracle.

Limits: the native C ABI and producer/type correspondence remain premises;
this does not prove arbitrary Native assembly callers obey their prototypes.
Packed-enum decoding is a host control, not a newly executed enum source body.
Non-byte integer, anonymous pointer/record/dynamic-tail, field-provider and
pointer-result lifetime contracts remain open. No source bounds, pointer
ownership or write authority is inferred from scalar bits. LLVM and JIT code
are unchanged: their existing native transport and scalar operations execute
these forms. No runtime wrapper, added operation, gate, budget, new module or
parallel checker is introduced. No formal theorem, whole-image gain, coverage,
ranking, performance, full test, measurement, readback, audit or F8 work is
claimed. Intermediate `build-kernel.log` precedes the Boolean producer-shape
follow-up; final evidence is `build-kernel-final.log` and `kvm.log`. All raw
results are retained.

Conclusion: subword named inputs now receive their real promoted C range and
only their defined low word, using the same decoder and checks at entry and
call boundaries. The broader call-boundary task remains open.


## Typed 32-bit return permissions, 2026-10-31

Question: does a real C int/enum return initialize the complete native RAX,
and can a compiled function forward the promised low word without an adapter
while wider consumers must normalize it?

Setup: the existing production Native ABI fixture uses Linux 7.1.8+ #38, image
SHA256 `cc1f2d60b88e64239784c60f50d76426cee5086df8fcf164ae93fd6ddc9ed6a5`.
The upstream BPF codegen is unchanged, SHA256
`694eae806a6c157e7a1a9ad0825390ca7cc9dfcb1b24e2ad71f5276f457bda87`.
Kernel commit `6a81a24f924efb75edfced376e9be26fd0d2d1c8` was pushed before the parent gitlink.
Clang18 and the configured v1.31 Native BTF encoder remain in use. Inputs are
under `/workspaces/VERIFIER-inputs/build/result32-inputs`; raw output is under
`results/verifier-result32`. The old #37 image is retained in `before/bzImage`,
SHA256 `d96d6857abd064df9197affb88a85cb58116d0b869a348e018362dee4861b66d`.

The existing verifier now recognizes exactly 32-bit scalar results from their
resolved BTF return types, using the existing precision decoder. Native-frame
callers of global compiled functions, ordinary Native functions, registered
kfuncs and typed callbacks retain the existing low-word-only permission on
R0. The abstract value describes that low word; it does not initialize upper
physical bits. Independent native-frame int/enum exits read only the declared
word, while still requiring an initialized scalar. A wider result or consumer
requires an actual 32-bit move or signed extension. Existing spill-padding,
state comparison and linked-value restrictions apply unchanged. Pointer,
record, void and wider scalar result checks retain their prior behavior;
non-native-frame program modes retain their prior handling.

| Check | Result | Raw evidence |
| --- | --- | --- |
| Baseline load-only KVM | admits full-word reads/copies and spill-padding reads after an int result | `before/result32-baseline/controls.csv.gz` |
| Final kernel build | pass | `build-kernel.log` |
| Existing BTF/permission/value/context host checks | pass | `unit.log` |
| Typed Native C, component and callx source execution | pass, normal entry and callers verified | `kvm.log`, `final/native-entry-stack/results.csv.gz` |
| Typed forwarding, normalization, spill and wider-read controls | pass | `final/native-entry-stack/controls.csv.gz` |

An ordinary Native C int function uses its inline-assembly output constraint
to define EAX while intentionally retaining unrelated `0x12345678` in upper
RAX. This is a valid native int return. The compiled source int function
simply forwards that Native result. Its Native test invocation also supplies
unrelated upper argument bits, checks the C int value and checks that upper
RAX is still the Native pattern. The compiled entry therefore preserves the
native return convention without a return adapter. The direct component and
field-loaded callx consumers perform their original C signed conversion and
match expected values. The existing shared guest also retains earlier ABI,
argument, context, variadic and bounds controls.

The synthetic global-callee controls load but never execute their bodies.
Their int callee happens to write a full register; the independently checked
C contract still promises only its declared result width. Wider return, copy
and spill-padding controls reject, typed forwarding and actual zero/sign
extension accept, and a 64-bit-return control keeps its full-word permission.
The baseline wide-copy label `result32_wide_target` was clarified to
`result32_wide_copy` in the final control; neither body calls a second target.
Unsafe baseline admissions are not an executed leak claim.

Limits: this step covers exactly 32-bit scalar results in native-frame call
paths. Subword/non-byte and partially occupied record result permissions are
unchanged; this is not a general return/lifetime or Native caller proof.
Enum and qualified-type classification are host controls; the executed new
source returns int. The Native inline-assembly function is a fixture consumer,
not a new product runtime operation. The deliberately zero-return fallback
remains a publication detector, not a same-source differential oracle. LLVM,
JIT and loader implementation code are unchanged. No new host test item,
module, parallel tool, wrapper, runtime check, gate or budget is introduced.
No formal theorem, whole-image gain, coverage, ranking, performance, full test,
measurement, readback, audit or F8 work is claimed. All raw results remain.

Conclusion: typed 32-bit returns now retain their actual native low-word
promise across the call boundary, including direct forwarding; wider use
requires an executed conversion. The full call-boundary task remains open.


## Byte and halfword return permissions, 2026-10-31

Question: do native char, short and Boolean results promise only AL/AX, and
can original C consumers normalize those values without granting unused bits
or accepting an invalid Boolean result contract?

Setup: the shared production C/BTF/LLVM ABI fixture uses Linux 7.1.8+ #39,
image SHA256 `33a1435fe219e1f983fe20abfbf39cbe8cf22a5472c89e07d3bab36483c3d9b8`.
The upstream codegen is unchanged, SHA256
`694eae806a6c157e7a1a9ad0825390ca7cc9dfcb1b24e2ad71f5276f457bda87`;
Kernel commit `1ad6350c20417bb650c95493a55a892bb088e4a2` was pushed before the parent gitlink.
Clang18 and the configured v1.31 Native BTF producer remain in use. Reusable
inputs are under `/workspaces/VERIFIER-inputs/build/small-results-inputs`, raw
output under `results/verifier-small-results`. The #38 baseline is retained
under `before/bzImage`, SHA256
`cc1f2d60b88e64239784c60f50d76426cee5086df8fcf164ae93fd6ddc9ed6a5`.

The existing scalar-result decoder now derives byte, halfword and word return
permissions from resolved BTF types, independently of promoted argument
conventions. Native-frame global, Native/kfunc and callback results retain
only those low bits. The existing read checker uses actual store, MOVSX,
byte-swap and explicitly typed call/exit widths. Unknown upper bits remain
unavailable even if the abstract low value is bounded. Partial spills retain
unavailable padding and actual narrow loads define their destination normally.
State comparison, widening and linked-value permission handling remain shared.

Two ordinary operations can discard all unproved bits: an immediate AND whose
mask fits the defined portion, and an immediate left shift that discards the
entire unproved portion. One predicate proves that property for the read
check and the existing ALU transfer. Permission clears only after the executed
operation's transfer, not while checking its read or refining its value.
Existing numerical/tnum evaluation is reused; no arithmetic interpreter is
added. Oversized masks, insufficient shifts, plain wider moves and wider
sign extensions still reject.

A Native Boolean result carries its C zero/one guarantee for the defined byte.
A compiled Boolean callee must independently establish that guarantee at each
exit. The checker projects a temporary value to its declared byte for that
proof without initializing unused bits of the original register. A synthetic
return of 2 rejects; a valid low byte with unrelated initialized upper bits
accepts. Pointer, record, wider and non-byte scalar results and non-native-frame
program modes retain their prior handling.

| Check | Result | Raw evidence |
| --- | --- | --- |
| Corrected baseline load-only KVM | admits wider/masked-too-wide/padding reads and an invalid Boolean result | `before-final/small-results-baseline/controls.csv.gz` |
| Kernel build | pass | `build-kernel.log` |
| Existing read/normalization, decoder, linked-permission and context host checks | pass | `unit-final.log` |
| Final Native C, component and callx source execution | pass, new entries and callers normally verified | `kvm-checked.log`, `checked/native-entry-stack/results.csv.gz` |
| Width, normalization, spill and Boolean contract controls | pass | `checked/native-entry-stack/controls.csv.gz` |

Signed/unsigned byte and halfword plus Boolean source functions forward
ordinary Native results and execute with their real C prototypes. Native
fixture providers intentionally retain unrelated upper RAX bits; separate
Native probes validate those bits, while original C consumers check only the
returned type's value. Existing compiler byte/halfword normalization remains
unchanged and visible in generated BPF. Native, direct component and field
callx consumers all match expected signed/unsigned/Boolean conversions. Earlier
argument, return, record, variadic, sleepability and context controls remain in
the same guest. The existing host items were extended; none was added.

Intermediate `kvm.log` stopped at a fixture fallback assertion because the new
independent provider probe fills a previously unused result field even before
publication. The guard now checks the probe's expected Native value while
retaining zero fallback results. `kvm-matched.log` then executed the source
forms, but one control checked a wide caller exit before reaching its intended
invalid-Boolean callee. Its caller now has the actual Boolean return type;
`before-final.log` reruns that corrected control on the retained old image,
and `kvm-checked.log` is final evidence. The product kernel is unchanged across
these fixture corrections. Unsafe synthetic bodies never execute, and baseline
admissions are not an executed leak claim. All raw results remain.

Limits: scalar byte/halfword/word results in native frames are covered. General
raw partial-register copies, arbitrary register masks, non-byte integer and
partially occupied record returns remain outside this rule. Native prototypes
and their actual C bodies remain mixed-tier premises; no pointer ownership,
lifetime, caller context or anonymous-tail facts follow from these bits.
Packed-enum classification remains a host control rather than new enum source
execution. The fixture's zero-return fallback remains a publication detector,
not a same-source differential oracle. LLVM, JIT and loader implementation code
are unchanged, and no runtime wrapper/check, gate, limit, new module or parallel
pipeline is introduced. No formal theorem, whole-image gain, coverage, ranking,
performance, full test, measurement, readback, audit or F8 work is claimed.

Conclusion: ordinary small C results now keep only their native AL/AX promise,
original value conversions establish wider initialized values, and Boolean
callee guarantees are checked rather than assumed from a declaration alone.
The broader call-boundary task remains open.


## Partially occupied INTEGER record results, 2026-10-31

Kernel implementation: `c85cbab5fc14cac8bc9a515f1ee8dea784974a94` (pushed before the parent gitlink).

Question: does a native-frame record result promise only the bytes occupied by
its complete C object, while ordinary typed C consumers and direct forwarding
still verify and execute?

Setup: extend the existing native ABI guest and host items, with inputs under
`/workspaces/VERIFIER-inputs/build/record-results-inputs` and raw output under
`results/verifier-record-results`. The final Linux 7.1.8+ #41 image has SHA256
`af49c461e0a807fecf8996c99ba1a4faa15a1a9fa43225a3b2d02d06900b2f02`;
the unchanged codegen has SHA256
`694eae806a6c157e7a1a9ad0825390ca7cc9dfcb1b24e2ad71f5276f457bda87`.
The retained #39 baseline image under `before/bzImage` has SHA256
`33a1435fe219e1f983fe20abfbf39cbe8cf22a5472c89e07d3bab36483c3d9b8`.

The existing INTEGER/MEMORY planner now supplies the byte extent of each
physical result register, skipping NO_CLASS words. Native/kfunc/callback and
compiled global calls retain that prefix for scalar record words; independent
typed callee exits check the same extent. Pointer words keep their pointer
contracts and MEMORY results keep their original hidden buffer. This uses one
ABI classifier, rather than inferring register placement from record size.

Raw register copies can carry a partial value without making its upper bits
available. Immediate right shifts preserve only the remaining low-bit prefix.
The existing numerical and KnownBits transfers remain in use; the physical
permission survives their value projections. Real fitting masks, discarding
left shifts and fully defined low-word moves still establish initialized wider
values. Explicit typed reads, wide stores, exhausted shifts and wider exits
continue to reject unproved bits. No private wide-spill exception is added.

The fixture forwards real C records of sizes 3, 4, 11 and 12 bytes from Native
providers. Those test-only providers deliberately retain unrelated upper RAX
or RDX bits, checked by a separate Native probe. Original typed Native,
component and field-callx consumers check weighted byte sums. Publication and
restoration retain zero-result native fallbacks as execution detectors; those
fallbacks are not same-source differential oracles. Existing scalar, pointer,
MEMORY/NO_CLASS, stack, variadic, sleepability and context guest controls remain.

| Check | Result | Raw evidence |
| --- | --- | --- |
| Retained baseline load-only controls | admits wide result/padding reads and unsafe widened transports | `before-final.log`, `before-final/record-results-baseline/controls.csv.gz` |
| Final kernel build | pass | `build-kernel-transport.log` |
| Requested locked host fixture rerun | pass | `unit-handoff.log` |
| Final Native C, component and field-callx execution | pass; record entries and consumers normally verified | `kvm-checked.log`, `checked/native-entry-stack/results.csv.gz` |
| Typed forwarding, normalization, spill and transport controls | pass | `checked/native-entry-stack/controls.csv.gz` |

The first #40 guest executed correct C results but its 24-bit-tail consumers
remained trusted: their ordinary MOV32 copies were rejected before subsequent
byte extraction. `kvm-first.log` and `first/` retain that intermediate result;
it is not final verification evidence. The shared copy/shift permission
transfer fixes that refusal in #41. `kvm-transport.log` passes the initial
controls, and `kvm-checked.log` reruns the final expanded controls on the same
product image. Unsafe synthetic bodies are load-only and never execute.

The requested host rerun ran alone under the Makefile lock after the central
suite released it. It passes with the current helper dependencies and fixture.
The central 20261031T192121Z handoff describes an old-collected fixture against
new kernel source, not a reproduced failure of completed commit 3b015b3dc5.

Limits: the new restriction covers bytes beyond the complete returned object,
not internal padding or general field-definedness. Sparse NO_CLASS physical
mapping is a host planner control, not a newly executed sparse-record case.
Record argument extents, non-byte scalar results, arbitrary partial arithmetic,
wide private spills, pointer ownership/lifetime and broader provider/context
contracts remain open. Native bodies and their real BTF prototypes remain
premises. LLVM, JIT and loader code are unchanged in this step; no runtime
adapter/check, parallel implementation, gate or budget change is introduced.
No whole-image result, coverage, ranking, measurement, full test, readback,
audit, F8 progress or formal theorem is claimed.

Conclusion: record forwarding retains the x86 register result extent, original
C consumers execute normally verified, and unproved upper result bits cannot
be promoted to an observable wider value by a copy or extraction shift. The
single call-boundary task remains open.


## Record argument extents and outgoing copies, 2026-10-31

Kernel implementation: `c546466bd997616815d5b6588791d4c9dd4be6ef` (pushed before the parent gitlink).

Question: can ordinary C record arguments retain their complete-object byte
extent in registers and stack slots, without granting their unused tail bytes,
and still execute directly from Native code, components and typed callx?

Setup: extend the existing Native ABI fixture and existing host test items.
Reusable inputs are under
`/workspaces/VERIFIER-inputs/build/record-arguments-inputs`. Raw diagnostics are
under `results/verifier-record-arguments`; the final requested function check
is `results/test-record-abi-rerun/native_abi/native-entry-stack/`. The final
Linux 7.1.8+ #43 image has SHA256
`945fcbc65e600cd88985d24c9e837399824135fad52307e80c0a7934973dc429`;
the repaired producer has SHA256
`088846815072c5728261029b277d91f0a6b7aa55f0cc94f496bbd87c14ca1857`.
The retained baseline image under `before/bzImage` is the preceding #41 image,
SHA256 `af49c461e0a807fecf8996c99ba1a4faa15a1a9fa43225a3b2d02d06900b2f02`.

Independent record entries now reuse the existing record-word initializer for
scalar as well as pointer-bearing records. Each scalar word keeps only the
bytes within the complete object; the final incoming stack slot marks the
remainder as unavailable native padding. Register placement still follows the
shared INTEGER/NO_CLASS mask. Pointer words retain their previous typed checks;
MEMORY classification and hidden result buffers are unchanged. This does not
classify ABI placement from size alone or grant pointer capability to bytes.

Global and Native/kfunc/callback record calls share the existing record-word
checker at the same byte extent. Scalar register records reuse that checker
instead of a second word loop; scalar memory records retain their exact byte
initialization/type check. The verifier's conceptual stack-word reader accepts
the actual object-byte extent, without issuing a synthetic wide BPF load.

The real 11-byte outgoing argument exposed a separate backend issue: its
nonvolatile copy used a four-byte store at offset 15. The existing upstream
`native-word-memory.patch` now recognizes ordinary outgoing stack pseudo
storage alongside fixed/byval/sret frame storage. Its existing target MMO flag
makes LLVM split these unaligned frame accesses and prevents their recombine.
Unknown memory and volatile/atomic accesses retain their native word behavior.
The verifier's alignment, bounds and initialization checks remain unchanged.

| Check | Result | Raw evidence |
| --- | --- | --- |
| Baseline record argument load-only controls | admits wider register, stack and spill-padding reads | `results/verifier-record-arguments/before-final/record-arguments-baseline/controls.csv.gz` |
| Original producer outgoing-copy unit | reproduces unaligned store at offset 15 | `results/verifier-record-arguments/unit-outgoing-before.log` |
| Final kernel build with native encoder | pass | `results/verifier-record-arguments/build-kernel-final.log` |
| Current pinned upstream backend patch set | builds successfully | `results/verifier-record-arguments/build-codegen-current.log`, `build-codegen-resumed.log` |
| Final frame/MMIO and actual read-width host checks | pass | `results/verifier-record-arguments/unit-current.log` |
| Operator-requested locked function check | pass, guest rc 0 | `results/verifier-record-arguments/kvm-requested.log` |
| Native C/component/callx execution and load-only controls | pass; record argument and existing int128 routes normally verified | `results/test-record-abi-rerun/native_abi/native-entry-stack/results.csv.gz`, `controls.csv.gz` |

The fixture consumes record sizes 3 and 4 in registers and sizes 11 and 12 after
stack arguments. Each compiled function reads its typed bytes and forwards the
same record to an ordinary Native C consumer; Native, component and field-callx
callers check the expected weighted result. Test-only native invocations retain
unrelated upper argument-register bits. Existing scalar, pointer, record result,
MEMORY/NO_CLASS, int128, variadic, sleepability and context controls remain in the
same guest. Unsafe synthetic wide/padding controls are load-only and never
execute. Zero native fallbacks detect publication; they are not same-source
native differential oracles. No new host or KVM test item is introduced.

Intermediate evidence is retained. `kvm.log` executes the new record cases but
its 11-byte consumers remain trusted at the unaligned outgoing store. That run
also rejected the unchanged permanent-pointer control because my kernel build
used the default encoder and omitted native BTF VAR records. Rebuilding with
the retained native encoder restores those records; no pointer rule is relaxed.
An initial encoder-only make did not relink, so `build-kernel-final.log` follows
an actual object rebuild and is the final kernel evidence.

`kvm-final.log` then passes the new records but exposes a producer integration
regression: the explicitly supplied retained LLVM source directory lacked the
already committed split-int128 calling-convention rules. Its producer hash
`77f25eb0ad1b8fca172b90c7295905dd05adc2263957b8d902cfe61a497430b3`
mismatches incoming areas and gives wrong trusted int128 results. TEST's
20261031T202213Z run independently reproduces it; that is not a failure of the
committed record-result rule. The production build with source `auto` recreates
the target from the pinned upstream files and the complete current patch set,
including the original int128 rules. A turn interruption killed that build;
`build-codegen-resumed.log` records its completion. The requested exact locked
`make kvm-test` function selection then passes, including int128 stack and
rollback entry, direct caller and field-callx verification and execution.
No per-function workaround or verifier relaxation is used.

Limits: only bytes beyond the complete record's extent become unavailable;
internal padding and general field-definedness retain their prior policy.
Sparse NO_CLASS register placement is reused, not newly proved by these dense
source fixtures. Pointer ownership/lifetime, non-byte scalar contracts,
anonymous non-scalar tails and broader provider/context facts remain open.
LLVM, Native BTF prototypes and actual Native bodies remain correspondence
premises. JIT and loader code are unchanged in this step. No runtime adapter,
check, parallel implementation, new gate/limit, whole-image claim, coverage,
ranking, performance measurement, full test, readback, audit, formal theorem
or F8 progress is claimed.

Conclusion: record input permissions and typed call requirements now agree on
the C object extent, and generic outgoing-copy lowering preserves the verifier's
alignment rules. The reported current-producer int128 regression is repaired;
the broader single call-boundary task remains open.


## Whole NO_CLASS argument words, 2026-10-31

Kernel implementation: `487cf901627410e0d97d22757706765b2d09b62e` (pushed before the parent gitlink).

Question: does an INTEGER-class record keep its whole NO_CLASS word unavailable
when register exhaustion moves the argument to the native stack, while a caller
may omit that word for an independently checked component entry?

Setup: extend the existing Native ABI function check and existing host items.
Reusable inputs are under `/workspaces/VERIFIER-inputs/build/noclass-inputs`;
raw output is under `results/verifier-noclass`. The final Linux 7.1.8+ #45 image
has SHA256 `04c6ecc67f6d6c1c54f2df3f9cfc30ed06f3c93a8ea9e6c49ca815539b7bd44b`.
The unchanged complete producer has SHA256
`088846815072c5728261029b277d91f0a6b7aa55f0cc94f496bbd87c14ca1857`.
The retained #43 baseline at `before/bzImage` has SHA256
`945fcbc65e600cd88985d24c9e837399824135fad52307e80c0a7934973dc429`.
Kernel builds use the retained native encoder at
`/workspaces/ebpfos-p-inputs/c4/native-encoder/pahole`.

Real C records with an unnamed leading or trailing integer bitfield have a
complete word of padding. Clang omits that word from register arguments;
the existing shared ABI classifier already records its NO_CLASS mask. Before
this change, stack entry initialization nevertheless marked the omitted word
initialized, and global callers were required to initialize it.

The existing record entry initializer now marks a whole NO_CLASS stack word
as unavailable native padding, with no scalar or pointer capability. Matching
calls to an independently checked global entry inspect only the existing
occupied-word mask, while still checking the complete allocated argument area
and every real value word. Pointer words retain their prior contracts. This
uses the existing classifier; it introduces no size-only ABI classification.
MEMORY-class records keep their previous whole-object treatment.

A Native body can inspect padding in an in-memory object. Native/kfunc/callback
memory calls therefore retain their complete byte-initialization requirements;
only the independently checked entry withholds that word from its callee state.
The actual scalar-record host checker exercises this distinction. Native
register calls still follow their existing register mask, since no NO_CLASS
word is supplied in a register. No verifier read or initialization rule is
relaxed, and no callback receives a body guarantee from its prototype alone.

The source importer exposed a related layout refusal before guest execution:
Clang represents unnamed bitfield padding as an integer storage element, while
the common storage matcher previously accepted only byte padding. That matcher
now accepts integer padding only after every native field has matched, the
complete size agrees and the remaining integer span is disjoint from all
native fields. Pointer padding and wrong real-field types remain rejected.
This is physical storage matching, not a new field, pointer, write or lifetime
permission. The same matcher serves the ordinary source/native ABI readers.

| Check | Result | Raw evidence, relative to `results/verifier-noclass` |
| --- | --- | --- |
| Corrected baseline load-only controls | admits padding reads; rejects valid omitted-padding forwarding | `before-matched/noclass-baseline/controls.csv.gz` |
| Final kernel build | pass | `build-kernel-final.log` |
| Existing actual-helper host checks | pass, including Native full-initialization distinction | `unit-final.log` |
| Existing configured storage compiler check | pass, integer padding accepted and pointer/wrong-field controls rejected | `unit-storage-final.log` |
| Final Native C/component/callx execution | pass; new record entries and consumers normally verified | `kvm-checked.log`, `checked/native-entry-stack/results.csv.gz` |
| Final padding/value/forwarding controls | pass | `checked/native-entry-stack/controls.csv.gz` |

The fixture supplies both leading and trailing NO_CLASS records in registers
and after ordinary stack arguments. Original typed C consumers read the real
member and forward the record to an ordinary Native register consumer. Native,
direct component and field-callx results agree with the expected calculation.
Source callers initialize their complete local representation, while separate
load-only controls prove that a checked global call may leave only the NO_CLASS
word unwritten. Missing real data still rejects. Unsafe synthetic bodies never
execute. Existing scalar, partial-record, int128, pointer, variadic, sleepability
and context controls remain in the same guest. Zero native fallback bodies are
publication detectors, not same-source native differential oracles.

Intermediate diagnostics remain. `before.log` used a synthetic record without
its real alignment tag and stopped at layout validation; it is not evidence of
a padding read. `before-matched.log` adds the actual C alignment and reproduces
the intended counterexamples. `kvm.log` stops at the importer integer-padding
refusal, before any guest. `kvm-matched.log` passes the source forms on #44,
but predates the final explicit Native-memory distinction. Only #45 and
`kvm-checked.log` support the final claims. The configured storage test was run
through `tests.compiler.run_case.configured`, which calls its actual entry.
No new host or KVM test item is added.

Limits: the mask proves only whole NO_CLASS words of otherwise INTEGER-class
records. It does not solve partial internal padding, arbitrary field-definedness,
MEMORY-record padding, non-byte scalar precision, pointer ownership/lifetime,
anonymous non-scalar variadic tails or broader provider/context contracts.
The Native-memory distinction is a host checker assertion; it is not a newly
executed Native padding-observation body. Source/BTF/native ABI correspondence
and actual Native bodies remain premises. LLVM/JIT code generation and loader
code are unchanged. No runtime adapter/check, parallel classifier, new gate or
budget, whole-image claim, coverage, ranking, cost measurement, full test,
readback, audit, new formal theorem or F8 progress is claimed.

Conclusion: register and stack entries now agree on the existing NO_CLASS word
map, with matching requirements for independently checked global callers. Real
C storage retains its native representation without granting padding access.
The single call-boundary task remains open.


## INTEGER union arguments and results, 2026-10-31

Question: do scalar-only C unions retain their logical BTF prototypes and x86
INTEGER words through Native, component and callx boundaries, including when
register exhaustion moves their arguments to the stack?

Setup: extend the existing integer-record compiler control and Native ABI
function check. Reusable inputs are under
`/workspaces/VERIFIER-inputs/build/union-inputs`, with raw output under
`results/verifier-union`. The unchanged Linux 7.1.8+ #45 image has SHA256
`04c6ecc67f6d6c1c54f2df3f9cfc30ed06f3c93a8ea9e6c49ca815539b7bd44b`;
the unchanged complete code generator has SHA256
`088846815072c5728261029b277d91f0a6b7aa55f0cc94f496bbd87c14ca1857`.
The fixture uses the existing native encoder, module, original C declaration
frontend, shared source/native ABI importer and direct entry publication.

The shared native record-word matcher rejected unions even though the existing
INTEGER record classifier already proves scalar-only union alternatives. The
matcher now reuses that classifier and its word projection, merging occupied
scalar bits across alternatives. The union's alignment and extent must fit the
same physical words. An overlapping pointer word, pointer or floating
alternative, bitfield, unknown field contract or unsupported alignment remains
unproved. No pointer capability follows from overlapping union storage.

The real source fixture also exposed an independent placement mismatch:
Clang retains a single-eightbyte record as a scalar value parameter even when
that parameter is passed on the native stack. The shared native value matcher
previously required every spilled record to have a byval pointer. It now
recognizes the single-word value shape after register exhaustion, while larger
records still require byval. Logical BTF record identity, actual word types,
fixed argument order and the existing byval alignment/storage checks remain.
The rule applies to compatible structs and unions, not selected functions.

| Check | Result | Raw evidence, relative to `results/verifier-union` |
| --- | --- | --- |
| Baseline shared word helper | rejects the first valid scalar-only union | `unit-before.log` |
| Existing integer-record/compiler ABI control | pass; pointer/floating/contract/bitfield/alignment negatives retained; wider spilled record still rejects scalar transport | `unit-value-abi.log` |
| Source import after the first repair | exposes single-word stack record refusal before guest execution | `kvm.log`, `checked/caller-import.log.gz` |
| Final Native C/component/callx function check | pass, new union entry/caller/callx routes normally verified | `kvm-matched.log`, `matched/native-entry-stack/results.csv.gz` |
| Existing guest ABI and context controls | pass | `matched/native-entry-stack/controls.csv.gz` and the same guest's context outputs |

Actual eight-byte and sixteen-byte unions have scalar alternatives covering
their complete representation. The source functions receive a union, forward
it to an ordinary Native C provider and return the same logical union. Stack
variants also consume their ordinary scalar prefix. Native, direct compiled
and field-callx callers read the actual returned members and match the expected
calculation. Both physical return registers contribute to the sixteen-byte
observation. The original C union prototypes remain in BTF; no scalar prototype
substitution or executable adapter is added. Zero native fallback bodies detect
publication and restoration; they are not same-source differential oracles.
Earlier scalar, pointer, record, NO_CLASS, int128, variadic and context cases
remain in the existing guest. No new host or KVM test item is added.

`unit-before.log` stops at the first positive assertion; it does not run every
new negative control. Intermediate `unit.log` attempted to construct a union
member at a nonzero offset, which libbpf rejects before the tested helper. That
control now uses a valid bitfield union to retain the unsupported-bitfield
restriction. `unit-final.log` passes the union word controls;
`unit-value-abi.log` additionally covers the final stack-value placement rule.
`kvm.log` stops in the compiler importer before any guest; only
`kvm-matched.log` supports the final execution and verification claims.

The TEST 20261031T204058Z helper handoff is an old-collected harness against the
NO_CLASS helper signature, not a demonstrated failure of committed 099021c185.
The published test retains the five-argument native-record stub and the
four-argument scalar-record calls, including the checked-entry distinction.
That distinction and the kernel are unchanged here. The exact fresh rerun under the requested Makefile lock passes on the
published fixture, including the explicit checked-entry/Native-memory
assertion. `results/verifier-union/unit-handoff.log` retains the result; the
stale stub was not accommodated.

Limits: this step covers the existing scalar-only INTEGER union proof and
single-eightbyte value transport. It does not add SSE/x87, pointer/mixed union
provenance, active-alternative proof, arbitrary bitfield or empty-union support,
internal padding/field-definedness, non-byte scalar precision, general pointer
ownership/lifetime, anonymous non-scalar variadic contracts or broader caller
context facts. Existing original-source/BTF/native ABI correspondence and
Native body premises remain. Kernel verifier, JIT, loader and code generator
implementation are unchanged. No runtime check/adapter, parallel classifier,
new gate/budget, full test, measurement, coverage, ranking, readback, audit,
formal theorem or F8 progress is claimed.

Conclusion: the shared compiler matcher now retains scalar-only union words
and the real single-word stack value convention, so original C union calls and
returns execute through normally verified direct entries. The single
call-boundary task remains open.


## Typed INTEGER bitfield records (2026-10-31)

Question: can the existing Native ABI matcher preserve the original C/BTF
prototype of scalar-only records with named bitfields through register and
stack arguments and record results?

Setup: the existing native ABI function fixture uses `abi_fields` with named
3/5/9/15-bit fields and `abi_wide_fields` with 37/27/41/23-bit fields. Their
complete representations occupy a 32-bit and a 128-bit INTEGER record.
Each compiled function accepts the original record, forwards it to an ordinary
Native C provider and returns that record. Stack variants consume an ordinary
scalar prefix first. Native callers, direct component callers and field callx
observe the actual returned fields, including both wide return registers.
Zero native fallback bodies detect publication/restoration; they are not
same-source differential oracles. The image remains Linux 7.1.8+ #45, kernel
`487cf901627410e0d97d22757706765b2d09b62e`, SHA256
`04c6ecc67f6d6c1c54f2df3f9cfc30ed06f3c93a8ea9e6c49ca815539b7bd44b`.
The unchanged complete producer is SHA256
`088846815072c5728261029b277d91f0a6b7aa55f0cc94f496bbd87c14ca1857`.
The retained Native BTF encoder is
`/workspaces/ebpfos-p-inputs/c4/native-encoder/pahole`. Reusable inputs are
under `/workspaces/VERIFIER-inputs/build/bitfield-inputs`; raw evidence is
under `results/verifier-bitfield-abi`.

The existing recursive INTEGER aggregate proof now recognizes a bitfield's
actual bit interval. It checks scalar integer/enum storage, declared width and
record bounds, Boolean width, structure non-overlap, union origin and existing
field/type contracts. Ordinary addressable members retain alignment checks;
actual declaration alignment supplies nested packed-record placement.
The existing word projection uses each bitfield's width instead of its
underlying scalar's whole storage width. Both the argument and result matchers
reuse these facts. Pointer/floating fields and overlapping pointer words gain
no scalar transport permission. Full logical record matching explicitly uses
the bitfield proof; the older reduced-scalar bridge keeps its previous
restrictions and C/kernel parity. This is compiler ABI metadata handling only;
no verifier, JIT, loader, kernel or runtime call adapter changes.

| Check | Result | Raw evidence relative to `results/verifier-bitfield-abi` |
| --- | --- | --- |
| Baseline compiler control | first valid bitfield record assertion rejects | `unit-before.log` |
| Final existing compiler and reduced-scalar parity controls | pass, including overlap/extent/pointer/floating/Boolean/contract negatives and packed nesting | `unit-final.log` |
| First guest | loads verify, wide arithmetic observation differs | `kvm.log`, `matched/native-entry-stack/results.csv.gz` |
| Observation diagnostic with kernel arithmetic flags | original narrow intermediate wraps; explicit word widening agrees with expected calculation | `oracle-kernel-flags.log`, retained `oracle.c` input |
| Final Native/component/callx function check | pass; bitfield register/stack entry and callers normally verified, correct results | `kvm-checked.log`, `checked/native-entry-stack/results.csv.gz` |
| Existing guest ABI and execution-context controls | pass | `checked/native-entry-stack/controls.csv.gz` and context outputs |

`unit-before.log` stops at its first positive case; it does not execute all new
negative controls. `unit.log` precedes preservation of the reduced-scalar
bridge restriction; only `unit-final.log` covers that final distinction.
The first guest exposed a fixture arithmetic issue: with kernel
`-fno-strict-overflow`, the narrow promoted field multiplication wraps before
conversion to the word-sized sum. The retained standalone diagnostic reproduces
the discrepancy. The final fixture widens each observed field before arithmetic;
it changes neither the called function nor its ABI. The final KVM run executes
that corrected observation. The initial checked-run launch also needed the
existing test Python environment and repository import path before execution.
The original checked-entry/Native-memory helper distinction remains intact;
the assigned fresh helper rerun is recorded in the union section above.

Limits: this proves the focused source/compiler/native execution controls,
not all physical layouts or an end-to-end theorem. The packed nested bitfield
case is a host metadata control; the new executed records are naturally
aligned. Mixed pointer/bitfield records, SSE/x87 alternatives, internal padding
and complete field-definedness, non-byte scalar precision, general pointer
ownership/lifetime, active union alternatives and wider native caller-context
premises remain open. Existing variadic callx limitations remain. No new test
item, runtime check, gate, wrapper, budget, pipeline, full suite, measurement,
coverage, ranking, audit, readback or F8 claim is added.

Conclusion: the shared compiler matcher now retains the declared INTEGER
bitfield shape for original typed arguments and results. Focused Native,
component and callx execution passes for register and stack placements; the
single call-boundary task remains open.


## Empty union argument and result ABI (2026-10-31)

Question: does a GNU C empty union retain its original logical C/BTF type
without consuming a native argument slot or a return register?

Setup: the existing native ABI function fixture now includes an empty union
argument followed by a scalar, an empty union result with an observable
ordinary output pointer, and an empty union between a stack scalar prefix and
a final scalar. The checked function bodies perform ordinary arithmetic and
output stores. Native, direct component and field-callx callers invoke their
original C prototypes; zero native fallback bodies detect publication and
restoration, not same-source equivalence. The image and complete producer are
unchanged from the preceding typed-bitfield check: Linux 7.1.8+ #45, kernel
`487cf901627410e0d97d22757706765b2d09b62e`, image SHA256
`04c6ecc67f6d6c1c54f2df3f9cfc30ed06f3c93a8ea9e6c49ca815539b7bd44b`,
producer SHA256
`088846815072c5728261029b277d91f0a6b7aa55f0cc94f496bbd87c14ca1857`.
The retained Native BTF encoder is used for the fixture module. Inputs remain
under `/workspaces/VERIFIER-inputs/build/empty-union-inputs` and raw output is
under `results/verifier-empty-union`.

The shared compiler word matcher now recognizes a genuinely empty union as
having no occupied word. The existing value matcher ignores that logical
argument just as it already ignores empty structs, and the record-result
matcher accepts its physical void result. The zero-byte union must have no
members and no unknown type/declaration contracts. Extra physical argument
words and invented scalar results still fail. Nonempty unions use their
existing INTEGER proof. The kernel ABI classifier already treats structures
and unions alike; its entry/call/return rules and the JIT need no change here.
The original empty union remains in logical BTF; no signature adapter or
runtime instruction is added.

| Check | Result | Evidence relative to `results/verifier-empty-union` |
| --- | --- | --- |
| Valid baseline control | rejects the first empty-union result assertion after empty-struct controls | `unit-before-valid.log` |
| Final existing compiler control | pass, including extra-word, scalar-result and unknown-contract negatives | `unit-final.log` |
| First guest fixture | stops before the new cases because the target array omitted their entries | `kvm.log`, `checked/native-entry-stack/rc.gz` |
| Final Native/component/callx function check | pass; empty-union entry and callers normally verified, correct outputs | `kvm-final.log`, `matched/native-entry-stack/results.csv.gz` |
| Existing ABI and context guest controls | pass | `matched/native-entry-stack/controls.csv.gz` and context outputs |

The initial `unit-before.log` used an unsuitable negative attribute test and
stopped in the empty-struct control, before the union assertion. It is not the
valid baseline counterexample. `unit-before-valid.log` replaces that test
with an extra physical argument word and reaches the original empty-union
refusal. Neither baseline executes every newly added negative. `unit.log`
precedes the final unknown-contract assertion; `unit-final.log` includes it.
No new host or KVM test item is added. The first guest stops with driver return
7 before reaching any new empty-union row: the fixture target array lacked
the newly listed roots. The corrected target array now has a compile-time
length assertion against the roots. Only the final guest can establish the
new execution claims.

The field-callx variadic investigation made no product change. A field load
retains only a FUNC_PROTO, while the actual provider FUNC owns its proved
anonymous-tail contract. A caller-side type annotation cannot supply that
missing provider proof. The existing normal rejection and trusted execution
remain explicit; no tail permission or provider identity is invented from
matching prototypes.

Limits: this step covers GNU C zero-byte unions, their ordinary typed
arguments/results and focused execution routes. It does not add C++ object
ABI, nonempty SSE/x87 or pointer-union rules, general padding/field-definedness,
non-byte scalar precision, pointer ownership/lifetime, variadic field-provider
contracts or full native caller-context derivation. Existing original-source,
BTF and Native body correspondence remain premises. No kernel/verifier/JIT
check is relaxed, no new pipeline/module/check/wrapper/gate/budget is added,
and no full suite, measurement, ranking, coverage, census, audit, readback,
formal theorem or F8 progress is claimed.

Conclusion: the compiler preserves the empty union's logical prototype and
its existing native NO_CLASS placement. Focused Native/component/callx execution
passes with normal entry and caller verification. The single call-boundary
task remains open.

The assigned TEST 20261031T213017Z receipt retained an in-flight driver with
new roots but missing matching target literals. That is not an isolated
completed-commit semantic regression. The requested exact `make kvm-test`
rerun was executed under the Makefile lock with the coherent committed
`96f1abbe8663c1114d396ed6fed13ccf2fc41650` fixture, including the target-array
assertion and every empty-union entry. Later callx drafts were saved separately
and restored only after the command completed. The command exited **0**;
`results/verifier-callx-context/assigned-empty-union-rerun.rc` retains its
terminal status, the same directory's `assigned-empty-union-rerun.log` retains
stdout/stderr, and the real KVM receipt is
`results/test-empty-union-abi-rerun/native_abi/native-entry-stack/`. This run
used the retained #45 image and did not exercise the later callx drafts.


## Preserve checked Native callx context at publication (2026-10-31)

Question: can an independently verified component containing an indirect
call to a resolved ordinary Native provider retain that already checked
provider contract when the component is published at its original C entry?

The verifier already distinguishes a function field's FUNC_PROTO from a
resolved Native symbol's FUNC declaration. The latter route checks the
ordinary provider memory/argument/result and resource contract; registered
kfunc protocols still require their normal invocation path. Cold publication
previously rejected every verified callx as having no Native context summary,
discarding this distinction. A trusted source body was the only accepted
indirect-call route at that boundary.

The existing verifier instruction metadata now records a monotone fact:
unseen, every visit checked a provider, or some visit had only a prototype.
A later provider visit cannot erase an earlier unproved visit. Existing JIT
preparation examines each function's final retained callx instructions and
retains the positive fact only if every instruction has that provider proof.
Rewrites carry the same instruction metadata. The existing cold context walk
uses each reachable function's retained fact, with its ordinary Native-call
premises. An unseen/field-only call remains restricted; a safe sibling or
caller cannot supply its summary. Pure bindings still reject these calls.
No verifier state, argument, result, resource permission or runtime machine
instruction changes. This carries an existing checked fact to publication;
it creates neither a target set nor a caller-owned provider promise.

Setup: the existing native ABI fixture adds a direct C entry which loads a
known function address through volatile source storage and calls it, and a
second entry choosing between ordinary Native providers. Native, direct
component and field-callx callers consume their results. The providers have
actual scalar C prototypes and no registered kfunc effect protocol. Existing
registered providers remain registered and retain their restrictions.
Cold negative entries load a field-only target or choose between such a target
and a known provider at the same callx instruction. Their source bodies are
not executed when publication rejects them. The mixed case exercises an
unproved visit followed by a provider visit. The existing host control also
checks pure bindings, trusted-source handling and reachable local callees.
Final execution uses Linux 7.1.8+ #46, kernel `8b0fcfaa62f59d34c2bf885edf1981defd8d1b92`,
image SHA256 `8189aeaefb9f6149862d0ef9c652296a5b6ab4da12144d878d493f4ac66b43be`. The unchanged complete producer is
SHA256 `088846815072c5728261029b277d91f0a6b7aa55f0cc94f496bbd87c14ca1857`;
the module uses `/workspaces/ebpfos-p-inputs/c4/native-encoder/pahole`.
The tested kernel also retains the pre-existing unrelated linker-script draft;
it is not an isolated clean-worktree revision. Inputs are retained under
`/workspaces/VERIFIER-inputs/build/callx-context-inputs`, raw output under
`results/verifier-callx-context`. The existing complete producer and Native
BTF encoder remain in use.

| Check | Result | Raw evidence relative to `results/verifier-callx-context` |
| --- | --- | --- |
| Existing cold-context host control before the repair | fails at checked-provider publication | `unit-before-direct.log` |
| Final host control, including reachable-function closure | pass through the existing pytest node and actual control body | `unit-pytest-final.log`, `unit-final-transitive.log` |
| Assigned coherent empty-union function check | command exit 0 on #45, all selected cases retained | `assigned-empty-union-rerun.log`, `assigned-empty-union-rerun.rc` |
| Final rebuilt kernel | pass, #46 | `build-kernel-final.log`, `identities.log` |
| Native/component/callx execution | pass; symbol entries and callers normally verified, published and correct | `kvm-final.log`, `checked/native-entry-stack/results.csv.gz` |
| Field-only and mixed-target cold negatives | load normally, publication still rejects | `checked/native-entry-stack/callx-context.csv.gz` |
| Existing ABI and context guest controls | pass | `checked/native-entry-stack/controls.csv.gz` and context outputs |

The first fixture draft omitted address-only provider declarations in its
ABI-only frontend. Its guest stopped while opening the object, before any
program verification (`kvm-before.log`). The existing fixture now uses the
full declaration/source-boundary frontend for source, direct-caller and callx
compilations; its compile-time witnesses are consumed through that existing
path, adding no executable witness objects. The next draft incorrectly used
a registered kfunc as an ordinary Native symbol. Normal verification correctly
rejected it (`kvm-baseline.log`), and trusted execution of those draft rows is
not a normally verified publication counterexample. The fixture roles are now
separate. Only `unit-before-direct.log` is the causal before-repair cold-context
counterexample. The asynchronously started `unit-before.log` read the repaired
header and passed; it is not baseline evidence. The first kernel build was
interrupted before linking; the resumed final build is identified separately.
No failed or intermediate run supports a completed execution claim.

Limits: an exact provider declaration retains the existing ordinary Native
body and context premises. This is not a complete source context, lifetime or
whole-image proof. A field-only prototype still cannot establish a provider's
anonymous-tail demand or implicit execution context. Registered destructive
protocols and pure-binding requirements are unchanged. Unsupported field-only
variadic calls keep normal rejection and trusted execution. No runtime check,
adapter, extra ordinary call, classifier, module, pipeline, limit or verifier
rule relaxation is added. No full suite, coverage, measurement, ranking,
census, audit, readback, new formal theorem or F8 progress is claimed.

Conclusion: verified Native callx provider facts survive the existing
publication context walk and actual Native/component/callx execution passes.
A field-only path still retains its publication obligation. The single
call-boundary task remains open.


## Packed MEMORY arguments and the Native encoder (2026-10-31)

Question: can a real packed C record containing an unaligned ordinary scalar
retain its MEMORY argument class, logical BTF prototype and direct native
entry, including after earlier arguments have used the registers and stack?

The existing shared record-word matcher treated the unaligned integer member
as register words. The value-ABI matcher then rejected Clang's actual byval
argument. The existing matcher now applies natural scalar alignment before
projecting ordinary integer/enum members. Its separate bitfield interval rule
is unchanged. The existing source storage/value ABI machinery handles the
resulting MEMORY class; no alternate matcher, adapter or executable check is
added. The existing C++ control accepts the real packed byval prototype and
rejects fabricated register transport.

A second defect appeared when the extended fixture was encoded as a Native
module. The maintained pahole INTEGER/MEMORY classifier already places the
record on the stack, but a later upstream heuristic rejects packed arguments
by their logical position. The same classifier now records a complete x86
layout on the existing function type. The heuristic uses that fact; unknown
types and other architectures retain the old fallback. Register-convention,
optimized-parameter, conflicting-prototype and symbol checks remain active.
The existing encoder test retains packed records before and after register
exhaustion, including an unused packed parameter, while wrong-register and
wrong-hidden-result conventions still lose their FUNC descriptions.

The existing `scripts/build-pahole-globals.sh` now applies the maintained
storage, native-ABI and linkage-name patches in that order, and builds the
standalone encoder with its dwarves libraries embedded. It checks reverse
patch applicability with `--force`: without it GNU patch can ignore `-R` and
silently validate forward application instead. No patch classifier or second
encoder pipeline is introduced. Clean v1.31 patch composition reproduces the
built sources. The encoder source release archive is retained with the inputs.

Setup: the existing native ABI function check is extended with packed record
inputs and a scalar after the record, both before register exhaustion and
after preceding register/stack arguments. It calls registered Native providers,
publishes the original compiled entries, and invokes them from native C,
other components and field callx. All existing row and missing-program checks
remain. Kernel diagnostics are retained after module insertion. Image and SDK
are the unchanged Linux 7.1.8+ #46, kernel
`8b0fcfaa62f59d34c2bf885edf1981defd8d1b92`, image SHA256
`8189aeaefb9f6149862d0ef9c652296a5b6ab4da12144d878d493f4ac66b43be`.
The unchanged complete BPF producer is SHA256
`088846815072c5728261029b277d91f0a6b7aa55f0cc94f496bbd87c14ca1857`.
The final declared encoder is
`/workspaces/ebpfos-p-inputs/c4/native-encoder/pahole`, SHA256
`a2814176d205806b5797d0af9569d57ecf0f808b43d20444d3ff0ca7bcbc1bc4`;
the earlier encoder is retained as `before-pahole`, SHA256
`f27ee61dfc927e3a981d5af5730a725683d3af7268c4db7911c2a5d041f809f5`.
Inputs are under `/workspaces/VERIFIER-inputs/build/packed-argument-inputs`.
Raw output is under `results/verifier-packed-arguments`.
The shared image still includes the earlier unrelated linker-script draft;
no isolated clean kernel revision is claimed.

| Check | Result | Raw evidence relative to `results/verifier-packed-arguments` |
| --- | --- | --- |
| Shared matcher before alignment repair | first valid packed byval assertion fails | `unit-before.log` |
| Final actual C++ control body | pass, real byval accepted and fake registers rejected | `unit-final-restored.log` |
| Old and pre-repair maintained Native encoder | packed stack FUNC omitted | `encoder-before.log`, `encoder-complete.log`, `encoder-diagnostic.log` |
| Final extended Native encoder and distinct-symbol controls | pass, wrong calling conventions still excluded | `encoder-layout.log` |
| Maintained patch composition and build | pass | `encoder-patch-order.log`, `build-encoder-layout.log` |
| Assigned committed-step callx rerun | exact requested command exit 0, later fixture drafts temporarily separated | `assigned-callx-rerun.log`, `assigned-callx-rerun.rc` |
| Final module insertion and driver | both exit 0; kernel diagnostics retained | `matched/native-entry-stack/module.rc.gz`, `rc.gz`, `module.dmesg.gz` |
| Packed Native/component/callx execution | normal load/link succeeds, entry/caller/callx verified and output correct | `kvm-final.log`, `kvm-final.rc`, `matched/native-entry-stack/results.csv.gz` |
| Existing int128, ABI and context controls | pass with assertions unchanged | same guest results, `controls.csv.gz` and context outputs |

The assigned coherent rerun used the exact published `cd1cda92294509b22151146a277d1e902fba06b9`
fixture with its later packed edits saved outside the checkout until completion.
Its real guest is `results/test-callx-abi-rerun/native_abi/native-entry-stack`.
The existing TEST guest configuration now supplies the declared Native encoder.
The requested terminal status is preserved separately. This clears the assigned
committed-step setup rerun; it does not retroactively identify the exact cause
of TEST's earlier generic insmod error.

The first packed draft stopped at module insertion (`kvm.log`, `checked/`),
with no BPF body execution. Its build warning and a retained BTF diagnostic
show the missing packed-stack FUNC; the final run uses the repaired encoder.
Initial encoder build attempts used incomplete patch application or a partial
older source export and are intermediate failures, not final producer evidence.
`encoder-forced.log` passed the earlier, unextended control but did not exercise
the packed stack defect; the extended `encoder-complete.log` exposes it.
No intermediate result supports a successful execution claim.

Limits: this step covers the existing scalar-only INTEGER/MEMORY ABI, not SSE,
x87, vector or general mixed pointer/bitfield records. The Native encoder
retains its existing DWARF/body correspondence premises. No verifier, JIT,
kernel, ordinary call path, budget or scope rule changes in this step. Pointer
result ownership, broader caller context and provider-less variadic callx
remain open within the single call-boundary task. No new host test item,
measurement, ranking, census, coverage, full suite, F8 work or formal theorem
is claimed.

Conclusion: packed MEMORY arguments retain their actual logical prototype and
native placement through compilation, module metadata and normally verified
native/component/callx execution. The single call-boundary task remains open.


## Variadic records and one collected fixture (2026-10-31)

Question: does the existing native ABI retain the anonymous-list placement
when a named by-value record occupies memory, or when a record result supplies
a hidden first pointer? Can the function check keep its source, driver and
module on the same fixture while shared edits continue?

The existing function check now covers a variadic entry with a named MEMORY
record followed by a scalar and a consumed scalar tail, and a variadic entry
returning a MEMORY record. The first tail follows the named record's incoming
stack area while using the available argument registers. The second accounts
for the hidden result pointer before saving anonymous arguments and locating
the overflow area. Original C prototypes, the ellipsis and source-derived
provider tail facts remain intact. The native oracle bodies read the same
prefix and return zero, distinct from the published compiled bodies. Native C
callers observe the actual result fields; independent component and field-callx
callers consume the original prototypes. No compiler/JIT/verifier repair was
needed for these combinations: the existing ABI already passes them.

The test itself had a real input-lifetime defect. It compiled BPF from live
source first, then compiled a live driver and copied live module/header files
later. TEST's retained selected-program failure in
`results/test-20261031T213017Z/` demonstrates the source/controller mismatch;
its later setup failure is not treated as a BPF output failure. The existing
Python module now captures its C/header/Makefile fixture when it is collected,
then writes that same byte set into the run's existing work directory. Source,
direct-caller, callx, driver and module compilation all consume it. The driver
also uses the captured shared function-layout header rather than a path back
into the checkout. Existing module/program/missing-target/output/tier checks
are unchanged. There is no extra runner, product gate, identity binding or
runtime check.

Setup: unchanged Linux 7.1.8+ #46, kernel
`8b0fcfaa62f59d34c2bf885edf1981defd8d1b92`, image SHA256
`8189aeaefb9f6149862d0ef9c652296a5b6ab4da12144d878d493f4ac66b43be`;
unchanged complete producer SHA256
`088846815072c5728261029b277d91f0a6b7aa55f0cc94f496bbd87c14ca1857`.
The matching SDK and declared Native encoder
`/workspaces/ebpfos-p-inputs/c4/native-encoder/pahole`, SHA256
`a2814176d205806b5797d0af9569d57ecf0f808b43d20444d3ff0ca7bcbc1bc4`,
remain in use. The tested image retains the earlier foreign linker-script
draft; this is not an isolated clean kernel revision. Inputs are retained
under `/workspaces/VERIFIER-inputs/build/variadic-record-inputs`, raw output
under `results/verifier-variadic-record`.

| Check | Result | Raw evidence relative to `results/verifier-variadic-record` |
| --- | --- | --- |
| Extended actual C++ ABI matcher control | pass for fixed and variadic MEMORY record prototypes; fabricated register transport still rejected | `unit-final.log` |
| New variadic combinations before fixture capture repair | pass; not a compiler counterexample | `kvm-before.log`, `matched/native-entry-stack/results.csv.gz` |
| Final complete function check with post-collection live-fixture byte reads forbidden in the host diagnostic | exit 0, 37.89s including preparation and execution | `kvm-final.log`, `kvm-final.rc`, `kvm-final.seconds` |
| Final Native module insertion and driver | both exit 0 | `final/native-entry-stack/module.rc.gz`, `rc.gz` |
| Named MEMORY argument plus scalar tail | normal entry load and publication, correct native/component/callx execution; entry/direct caller verified | `final/native-entry-stack/results.csv.gz`, `variadic_byval.verifier.gz` |
| Hidden MEMORY result pointer plus scalar tail | normal entry load and publication, correct native/component/callx execution; entry/direct caller verified | same results, `variadic_result.verifier.gz` |
| Existing ABI/context/negative controls | pass with their assertions retained | `final/native-entry-stack/controls.csv.gz` and context outputs |

The final host diagnostic imports the existing test normally, then makes
`Path.read_bytes` reject subsequent reads from the original fixture directory
and original shared layout header. It invokes the same complete function
check; no fixture mutation, skip or synthetic program replaces the execution.
This tests closure of the repaired reads while retaining the real KVM
observations. The earlier `kvm-before.log` already passes the new ABI cases and
is expressly not baseline evidence of a compiler defect.

Limits: field-loaded variadic callx has only a prototype, not the actual
provider's tail proof, so its normal verification still rejects and the existing
trusted tier executes it. This step does not clear that remaining obligation.
Fixture capture prevents later reads from mixing a collected test with later
source edits; it is not an atomic snapshot of an arbitrarily mutating checkout,
SDK, tools or kernel image, and cannot repair an already collected older test
process. Matching tool/image inputs remain a setup premise. No production
call path, ABI classifier, linker, verifier rule, JIT, budget or scope option
changes. No new host test item, full suite, measurement, coverage, ranking,
census, readback, audit, formal theorem or F8 progress is claimed.

Conclusion: the existing generic ABI supports the checked variadic MEMORY
argument/result combinations. The existing function check now retains one
collected fixture through its build stages, while preserving every negative
and trusted-tier distinction. The call-boundary task remains open.


## Native providers with private scalar storage (2026-10-31)

Question: can an ordinary typed Native provider retain its memory-interface
contract when an observed scalar input passes through private automatic
storage, including a volatile cell, without granting caller writes or allowing
that storage to escape?

The existing `inferNativeMemoryContracts` accepted bounded scalar reads from
input objects but rejected the scalar provider's ordinary private stores and
loads. The existing shared Native footprint proof now recognizes static,
address-space-zero allocas of a checked finite extent. It uses LLVM's capture
traversal, cached per allocation, and constant-offset bounds for every accepted
access. Scalar loads remain bounded to inputs or private allocations; scalar
stores are accepted only within private allocations. Known source-call summaries
can read those same bounded private cells. Lifetime intrinsics may describe
those cells; they grant no caller-memory permission or lifetime theorem.

LLVM conservatively reports volatile load/store address operands as captured.
The proof's capture callback treats only those non-atomic address uses as
accesses; the existing complete instruction walk still checks their actual
scalar width and bounds. Stored pointer values, publication, address conversion,
unknown calls and unproved uses remain captures or fail the footprint. Dynamic
indices, out-of-range accesses, pointer loads, atomics and caller writes retain
their rejection. Explicit provider protocols and the existing recursive/opaque
closure restrictions remain unchanged. No copied capture interpreter or second
Native classifier is introduced: the existing LLVM traversal and existing body
proof share the work. Missing facts still withhold metadata rather than stop
compilation.

The existing host test is extended with private scalar/array and readonly-input
forwarding cases, plus escape, publication, address-conversion, pointer-slot,
unknown-index, actual out-of-range and caller-write controls. The latter's
`optnone` attribute retains its unsafe load as a proof control; it is never
executed. The same test checks inference idempotence, the production Native
retention path without a selected-function list, unchanged allocated Native
instructions, and the existing no-debug/BPF-target restrictions.

For real execution, the existing ABI fixture's ordinary unregistered
`native_symbol_echo` now returns through its original volatile local. No new
program row or provider registration replaces that body. Existing compiled
symbol callers reach it directly or through an actual loaded function address,
and native C/independent component/callx callers invoke their published compiled
entries. Existing tier, mixed-target and field-only negative assertions remain.

Setup: Linux 7.1.8+ #46, kernel
`8b0fcfaa62f59d34c2bf885edf1981defd8d1b92`, unchanged image SHA256
`8189aeaefb9f6149862d0ef9c652296a5b6ab4da12144d878d493f4ac66b43be`;
unchanged complete BPF producer SHA256
`088846815072c5728261029b277d91f0a6b7aa55f0cc94f496bbd87c14ca1857`;
declared Native encoder `/workspaces/ebpfos-p-inputs/c4/native-encoder/pahole`,
SHA256 `a2814176d205806b5797d0af9569d57ecf0f808b43d20444d3ff0ca7bcbc1bc4`.
Final Native memory-contract plugin SHA256
`34398c7fcd79b2ae714cf7635d3a4759d7f10206aaaecf25dd13d59bc71243b0`;
Native retention plugin SHA256
`ee2966355478cb03051ac249e5b7887efc9b110b54c73a49ae867bffbef27232`.
Inputs and final unit IR/objects are retained under
`/workspaces/VERIFIER-inputs/build/private-native-inputs`; raw output is under
`results/verifier-private-native`. The earlier foreign linker-script draft
remains in the tested shared image and is not part of this commit.

| Check | Result | Raw evidence relative to `results/verifier-private-native` |
| --- | --- | --- |
| Existing proof before repair, corrected focused fixture | misses private scalar/array/forwarding contracts | `unit-before-valid.log` |
| Complete host and production retention control | pass, with negative cases and unchanged Native instruction checks | `unit-final.log` |
| Assigned published-step rerun with later provider draft separated | requested command exit 0 | `assigned-coherent-rerun.log`, `assigned-coherent-rerun.rc` |
| Final actual KVM function check with volatile-local provider | exit 0, 38.79s including preparation | `kvm-final.log`, `kvm-final.rc`, `kvm-final.seconds` |
| Existing symbol entries and Native/component/callx callers | normal load/link, verified tiers and correct results | `matched/native-entry-stack/results.csv.gz` |
| Mixed and field-only publication negatives | normal load, publication rejects with -95 | `matched/native-entry-stack/callx-context.csv.gz` |
| Existing ABI/context/argument/result controls | pass with assertions unchanged | `matched/native-entry-stack/controls.csv.gz` and context outputs |

TEST run `20261031T224034Z` captured this step's volatile-local provider draft
before its producer repair was ready. Its Native body lacked the memory contract;
`symbol_call`/`symbol_choice` fell to trusted handling and the mixed publication
control rejected at load instead of its intended link obligation. That actual
failure remains in `results/test-20261031T224034Z/`; it is not attributed to the
published fixture-capture change. To clear the assigned committed step, this
workstream saved all its later provider/header/unit edits outside the checkout,
restored their exact baseline bytes, and ran the requested locked
`make kvm-test` with `RUN_ID=test-coherent-fixture-rerun`, matching #46 image/SDK
and the declared C4 encoder. Its terminal status is retained separately and its
real guest is `results/test-coherent-fixture-rerun/native_abi/native-entry-stack`.
Only after completion were the provider drafts restored. The final new-provider
run then passes the original normal-tier and publication assertions.

Intermediate diagnostics are not final evidence. `unit-before.log` included an
incorrect expectation for an optimized unused-input address-valued scalar;
the corrected fixture keeps its scalar input observed, without granting pointer
authority. `unit-first.log` and `capture-diagnostic.log` show LLVM's conservative
volatile-address capture. `unit-capture.log` exposed a negative fixture whose
C undefined access had already been folded to a poison return, leaving no bad
load to test; `optnone` now preserves the actual out-of-range instruction.
The earlier poison return is not reported as a memory-proof safety failure.
A separate Native-only host int128 variadic-rollback diagnostic failed and is
retained as `native-vararg128-diagnostic.log`; no tail contract was added from
it and no KVM execution or general Native compiler conclusion is claimed.

Limits: this is a provider footprint fact, not a proof of the Native body's
full functional behavior, implicit execution context, object lifetime or C/IR
correspondence. The existing C/D and Native-code premises remain explicit.
Caller pointer extent/type/ownership checks and resource state checks are
unchanged. Pointer publications, opaque calls, memory intrinsics, variable or
unsupported private accesses and live variadic-list reads do not acquire this
fact. Registered kfunc and field-only variadic callx obligations are unchanged.
No kernel/JIT/verifier rule, scope option, budget, runtime instruction, adapter,
ordinary call, new host test item, full suite, coverage, measurement, ranking,
census, readback, audit, formal theorem or F8 change is introduced.

Conclusion: a proved bounded private scalar cell no longer discards the
ordinary Native provider's call-boundary contract. Actual Native/component/callx
execution verifies normally again, while the original publication and unsafe
footprint controls remain enforced. The single call-boundary task continues.


## Pointer words beside named bitfields (2026-10-31)

Question: can a real C record containing both a pointer and named integer
bitfields retain its logical BTF prototype and typed x86 argument carriers,
in registers and on the stack?

The existing `nativeRecordWords` delegated every bitfield-bearing record to
its scalar-only proof. That correctly prevented pointer bits from becoming
integer capabilities, but also rejected a valid record with a separate typed
pointer word. The shared `integerRecordAlignment` now has an explicit typed
pointer-field alignment mode, used only by the typed word projector. Its
scalar-result and legacy reduced-scalar callers keep the existing default
that excludes pointers. Bounds, member overlap, scalar qualifiers, Boolean
width, field/record contracts and floating-class restrictions remain in the
same existing layout proof.

After that proof, `nativeRecordWords` retains ordinary members through its
existing recursive typed projection. A pointer keeps its BTF pointer ID and
LLVM pointer carrier. Named bitfields use the same interval projection as
integer record results; that interval helper is extracted from the existing
implementation, not copied. A bitfield cannot merge with a pointer word.
Unions retain their existing scalar-only alternative proof. No pointer result,
nonnull, extent, write authority or lifetime fact is inferred from INTEGER
classification.

The existing C++ control now covers the mixed logical record in both pointer
word positions, matching argument/result physical carriers and rejecting
fabricated integer carriers. Pointer/floating/qualified/overlapping/invalid
Boolean bitfields and protected records remain rejected. The existing legacy
scalar ABI control also passes. No new host test item is added.

Setup: the existing native ABI function check adds a record with a const,
explicitly non-NULL scalar pointer and a full scalar word of named bitfields.
It invokes a compiled C entry with that record in registers and after earlier
register/stack arguments, followed by a scalar. Original Native stubs return
zero, distinguishable from the compiled bodies. Native C, independent
component and field-callx callers consume the original C prototype. Additional
callx source controls pass a scalar address or NULL in the pointer field;
these unsafe bodies are never executed. Existing missing-program, row, tier,
publication, ABI and context assertions remain.

The unchanged image/SDK is Linux 7.1.8+ #46, kernel
`8b0fcfaa62f59d34c2bf885edf1981defd8d1b92`, image SHA256
`8189aeaefb9f6149862d0ef9c652296a5b6ab4da12144d878d493f4ac66b43be`.
The complete BPF producer remains SHA256
`088846815072c5728261029b277d91f0a6b7aa55f0cc94f496bbd87c14ca1857`;
the declared encoder `/workspaces/ebpfos-p-inputs/c4/native-encoder/pahole`
remains SHA256 `a2814176d205806b5797d0af9569d57ecf0f808b43d20444d3ff0ca7bcbc1bc4`.
The earlier unrelated linker-script draft remains in the tested shared image;
this is not a clean isolated kernel revision. Inputs are retained under
`/workspaces/VERIFIER-inputs/build/mixed-record-inputs`, raw output under
`results/verifier-mixed-record`.

| Check | Result | Raw evidence relative to `results/verifier-mixed-record` |
| --- | --- | --- |
| Shared matcher before repair | first valid mixed record assertion fails | `unit-before-valid.log` |
| Final actual C++ typed and legacy ABI control bodies | pass, pointer carriers retained and forged scalar carriers rejected | `unit-final.log` |
| Production host preparation | source/caller/callx, entry ABI extraction, driver and module build pass; no guest executed | `host-prepare.log`, `host/` |
| Real focused KVM function check | exit 0, 48.91s including preparation | `kvm-final.log`, `kvm-final.rc`, `kvm-final.seconds` |
| Register and stack mixed record entries | normal load/link and verified entry/caller/callx tiers; results correct | `final/native-entry-stack/results.csv.gz` |
| Scalar-address and NULL pointer fields | normal verification rejects with -13, no unsafe execution | `final/native-entry-stack/symbol-callx.csv.gz`, `ptr_fields_scalar.verifier.gz`, `ptr_fields_null.verifier.gz` |
| Existing argument/result/context/publication controls | pass | `final/native-entry-stack/controls.csv.gz` and context outputs |

The host entry ABI output marks the real C record prototypes compatible with
their physical register/byval forms. Actual publication and execution then
exercise those same forms in KVM. The scalar-address negative reaches the
callx argument check with a scalar in the pointer carrier and reports
`R1 type=scalar expected=fp`; the NULL negative reaches that same call with
zero. They are not missing-provider or compiler-preparation failures.

`unit-before.log` is an initial C++ fixture declaration error, not a compiler
counterexample; `unit-before-valid.log` is the corrected causal baseline and
stops at the first valid positive. `unit-first.log` exposed a test BTF builder
ordering mistake when a negative leaf type was added after its record;
that fixture is corrected before final checks. The originally queued KVM
invocation was cancelled while still waiting behind the central host/lit suite,
with no test child started (`kvm-first.rc` is -15,
`queued-cancelled.log`). The workstream's authorized focused guest then ran directly
with workstream-owned inputs and sufficient available memory. The central suite and
its lock were left intact. No cancelled or host-only invocation supports an
execution claim.

Limits: guest pointer-word placement is first in the record; the reversed
placement is a host ABI control. The guest bitfield word is fully occupied;
this does not establish new internal padding/field-definedness permissions.
Pointer results have no new execution claim or ownership rule, and unaligned
pointer storage, pointer unions and unsupported qualifiers/contracts are not
broadened. The existing non-NULL, extent, address-space, readonly and lifetime
checks remain the authority. Source/BTF/C-ABI/codegen correspondence remains a
premise. No kernel/JIT/verifier rule, budget, scope option, runtime instruction,
adapter, ordinary call, new module/pipeline, full suite, measurement, ranking,
coverage, census, audit, readback, formal theorem or F8 work is introduced.

Conclusion: the shared compiler-side ABI proof now preserves a typed pointer
word beside named integer bitfields. Native/component/callx execution verifies
normally for register and stack forms while forged and NULL pointer carriers
remain rejected. The single call-boundary task continues.


## Limits

This is a completed direct-entry/INTEGER-MEMORY ABI step within the maintainer's
single call-boundary task. Typed variadic-tail contracts and broader native caller-context evidence
remain open. Recorded native sleepability now propagates automatically; actual
sleepable task entries are supported. Pointer results retain existing
NULL/permanent-read-only contracts; there is no general ownership, writable
result or lifetime inference. Unsupported source/machine contracts still
reach the existing compiler/verifier/JIT decisions. No checks are weakened.

The kernel was built in the shared source tree, retaining contemporaneous
SECTION changes and unrelated linker-script edits; the exact tested image is
identified above. No whole-image admission, coverage, ranking, performance or
new formal correspondence theorem is claimed. No full `make test`, census or
F8 work was run for this step.

## Conclusion

The original C function can be the checked and directly published component
entry. The focused executions establish the tested argument/result forms and
call routes while preserving rejection of unproved return and storage facts.
The same call-boundary task continues with broader actual native caller-context
evidence, pointer-result contracts and typed variadic-tail contracts.


2026-11-01 native-frame assembly addresses

Question: can ordinary and packed local memory operands retain the native
entry's actual frame base through carried inline assembly?

The matching Native49 full-source compile, preparation, binding and complete
KVM load/export passed. Its production AOT link also passed, producing #50,
but that image stopped before a Linux banner. IMAGE's real KVM hardware
breakpoint before the first compiled startup helper's LGDT found a valid
10-byte descriptor at R12-20 and zero bytes at the actual operand RBP-20.
Raw registers and memory are in
`results/rung1-minimal/native49-early-boot/gdt-break/`. This is separate from
the retained Native32 bad-self-call boot panic.

The JIT's existing native-entry policy realigns every native frame, including
ordinary alignment. The maintained upstream LLVM `native-sequences.patch`
previously materialized frame-index assembly operands only above eight-byte
alignment. It now follows the existing BTF native-frame eligibility as well;
untyped raw fragments retain the stock frame binding. The shared address
protection helper uses LLVM KILL liveness to keep address carriers available
for hidden output captures. It emits no runtime instruction. Fixed source
inputs and outputs may still overlap deliberately. No verifier/JIT rule,
kernel image, runtime adapter, check, operation or budget changes.

The existing stack-contract unit now covers packed, ordinary and over-aligned
locals inside the same test item. The existing complete native-sequence
fixture checks actual distinct allocated address/output registers instead of
requiring a particular early-clobber encoding. No host test item is added.

| Check | Result | Raw |
|---|---|---|
| Original producer, packed local frame operand | Retains BPF frame binding; focused assertion fails | `results/verifier-native-frame-asm/unit-before.log` |
| Final existing source/frame/native-sequence controls | Pass, 4.88s | `results/verifier-native-frame-asm/unit-final-contract.log` |
| Actual retained startup source, final producer, fresh Native49 KVM | Normal -13 retained; trusted load/export 0, 6.42s | `results/verifier-native-frame-asm/startup-final-kvm/` |
| Actual final exported LGDT/LIDT operands | Allocated RDI addresses computed from R12; mismatched RBP operands absent | `results/verifier-native-frame-asm/startup-final-assertions.json` |

Inputs and the candidate producer are under
`/workspaces/VERIFIER-inputs/rung1-current/`; exact before/final producer
identities and commands are in `results/verifier-native-frame-asm/`. The
original Native49 source and failed #50 image remain retained. The focused
export does not invoke the startup body or establish a repaired boot.

An initial candidate applied output early-clobber protection too broadly;
the existing fixed-high-register fixture failed register allocation. An
intermediate liveness candidate still materialized legacy untyped fragments,
which exposed their register pressure. Those failures and original-producer
passing control remain raw. One intermediate unit invocation overlapped the
producer copy and hit ETXTBSY; it is not final evidence. The incomplete first
all-body re-emission was intentionally stopped before load/boot, with an
explicit interruption receipt. No rejected or interrupted result is reported
as a passing compilation or guest.

The final generic rule repairs the observed frame operand mismatch. IMAGE's existing A/B continuation can now bind every retained lowered input
through the final immutable backend, then export, link and boot using
Native49. It reuses its completed preparation and source work without
selecting a production population. The final backend handoff is retained in
`results/verifier-native-frame-asm/final-backend-handoff.json`.
Whole-rung acceptance remains pending; register-pressure and other unsupported
source shapes still reach the ordinary backend decision.

A redundant VERIFIER preparation was also stopped after IMAGE's ownership
handoff showed its existing preparation was reusable. Both own interruption
receipts remain raw; no additional full-rung job remains active from this
workstream. The immutable final producer is
`/workspaces/VERIFIER-inputs/rung1-current/bpf-codegen-frame-asm-63ca7ad53abe0021`,
SHA256 `63ca7ad53abe0021100cdb7c743a397ec2398297e7e30bffd6e8c601a8d66f1e`.
The existing atomic producer publication repair preserves that inode across
future builds. IMAGE owns the retained full-rung continuation and next link.


Production-packaged qualification correction, 2026-11-01

The backend retained as `63ca7ad53abe0021` repairs the actual startup memory
operand, but it is not qualified for the full population. COMPILER and TEST
packaged the existing `fixed_high_registers` fixture through the production
census unit, supplying DI/BTF and the native-frame contract. The retained
Native49 producer compiles that exact input; `63ca` returns backend status 8
with register-allocation diagnostics. The earlier passing untyped fixture did
not expose this regression. Independent raw commands and outcomes are in
`results/test-20261101T033201Z/` and
`results/asm/native-local-base-typed-high-unit.log`. The existing unit's new
packaged-contract draft reproduces the same failure in
`results/verifier-native-frame-asm/typed-transfer-before.log`.

The focused startup KVM load/export result remains valid within its stated
scope; it is not evidence that this typed fixed-register body compiles or
executes. No native exception is inferred from the introduced regression.
COMPILER owns the shared transfer-storage repair and its existing C6 execution
control. IMAGE owns the sole stopped binding/export/B continuation and will
resume only with the tested replacement producer. VERIFIER starts no second
backend edit, build, Source, preparation or B run. The previously labelled
final backend handoff now explicitly records failed production qualification.


Matching rung-one acceptance, 2026-11-01

The existing complete Native49 continuation now passes both required checks.
The sole IMAGE owner reused the retained Source and preparation, re-emitted
all bodies with published V6, completed the production KVM load/export and
linked the exact final aggregate through ordinary Kbuild. The resulting
Linux 7.1.8+ AOT #51 then completed the same Native/AOT workload comparison.
The existing test function and both guest completion records passed; BusyBox,
virtio block/checksum/size and virtio-console bytes match the Native49 oracle.

| Completed check | Result | Wall time | Raw |
|---|---|---:|---|
| Full V6 binding | Pass | 550.20s | `results/rung1-minimal/native49-frame-memory/bind-status.json` |
| Complete production KVM load/export | Pass | 900.93s | Same directory, `export-status.json` and `verification-kvm-line-info/` |
| Production AOT link | Pass | 167.07s | Same directory, `function-check/link-01-minimal/0-status.json` |
| Existing AOT function, link and paired boot/workloads | Pass | 181.22s | Same directory, `aot-status.json` and `function-check/boot-01-minimal/comparison.csv` |

The Native49 oracle remains unchanged. The final image is
`/workspaces/VERIFIER-inputs/rung1-current/aot-inputs/aot.bzImage`, SHA256
`64ce8d565d17dce54e9efa2fe0c3e20b2eac866be53a8ea8ad0ed9f147547764`.
`results/verifier-native-frame-asm/rung1-completion.json` retains the exact
images, banner and comparison. The original failed #50 image is separately
pinned under `/workspaces/TEST-inputs/rung1-native49-boot-failure/`; the earlier
Native32 bad-self-call boot and V5 metadata failure also remain retained.
Successful replacement does not rewrite those failed receipts.

This completes the matching rung-one load/boot milestone for the generic call
and frame repairs. It does not prove all instruction behavior, whole-image
semantic equivalence, all verified tiers, live publication/rollback or later
rungs. Rung two is next, using the same UNITS/cache and one coordinated input
set; no second Source or full-image job is started by this report. IMAGE owns
canonical future recipe integration now that actual B passed. F8 and other
unassigned work remain paused.

At the maintainer's node-storage request, VERIFIER removed 4.28 GB of its own
superseded scratch without moving it into the workspace. The small ledger
`results/verifier-node-cleanup-20261101/cleanup.json` accounts for exclusive
physical blocks and outside hardlinks. Active Source/preparation/export,
cited inputs/results and the shared source cache remain untouched.


## Current-main function replay, 2026-11-06

The question is whether ordinary C native/component/callx calls and their
rollback work when the core has no ftrace sites and a later module supplies
the first sites. The existing function configuration is rebuilt from kernel
8752fd5b818cd94165a4feae23d3c6a9118397f4 with standard Kbuild
CC_FLAGS_FTRACE= for built-ins; the fixture uses normal module instrumentation.
This is a diagnostic Native image, not an accepted rung or a whole-image AOT
result. The SDK and image are under results/function-ftrace-empty-core.

The current replay uses the shared CMake tools and the existing marked KVM
test. The exact generated result is the Native call boundary row in
[the function table](../../../docs/function-status.md); raw execution and receipts
are under results/function-ftrace-empty-core/kvm-verified-callx. The CSV
entry below is copied from that generated verdict.

The repairs keep empty-core ftrace initialization and module record ownership
usable, extend the existing direct-call journal to core text, preserve the
image release during SDK preparation, initialize only incoming stack bytes
that exist, and restore syscall selection marks lost with a removed refusal.
The guest observes compiled C results through native/component/callx callers,
then original results after rollback; the scoped syscall observer also checks
its selected result and restoration.

Deferred native-contract rejection controls are disconnected. The receipt
keeps the actual load tiers, including verified callx admissions. This function
execution does not prove the deferred contract checks, whole-image semantics,
or the accepted campaign's A/B result.
