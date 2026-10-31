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
under `results/verifier-call-boundary/`. The canonical lane build directory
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
with the same compiler above. Inputs remain in the single lane build under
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

## Limits

This is a completed direct-entry/INTEGER-MEMORY ABI step within the operator's
single call-boundary task. Variadic tail contracts and selection of original
sleepable function contexts remain open. Pointer results retain existing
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
The same call-boundary task continues with variadic tails and sleepability.
