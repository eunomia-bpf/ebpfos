# Guarded optional callback owners

## Source requirement and repair

The preceding nullable-owner rule retains the exact callback field type,
but still requires every returning non-NULL path to access the owner.
A polling function can return early based on a different input, leaving
its optional poll-table argument unused. That does not justify erasing
the callback prototype on the paths that use the guarded object.

Extend the existing source/BTF predicate only for nullable typed owners.
Keep the complete ordinary mutable source struct and exact callback
prototype. Every bounded owner access must retain its original dominating
owner non-NULL guard, and every recognized callback load used as a target
must retain its exact loaded-value non-NULL guard. A returning nullable
path may leave the owner unused; nonnullable entries still require an
actual bounded owner access on every normal returning path. CFG traversal
remains finite without loop truncation or a work cap.

Emit the existing checked arg:trusted plus arg:nullable input interface.
The entry requirement is a typed object or literal NULL even when a
particular early return does not use the argument. It is an explicit
source-B interface requirement, not trust inferred from arbitrary address
bits, a non-NULL field invariant, or a claim of object use on every path.
The ordinary call boundary checks it; scalar 1 is rejected. Valid NULL
inputs and both original source guards remain.

Existing explicit untrusted, readonly, nonnull, bounds, address-space and
context roles remain authoritative. Existing LLVM nonnull/dereferenceable
promises are not waived; no LLVM nonnull attribute is added. No new
lifetime, extent beyond the exact source object, write authority, target
enumeration, provider effect, runtime check, dispatcher or wrapper is
introduced. Typed-store and Native-publication checks remain unchanged.
The predicate applies to all qualifying source formals and binding
points, with no production function/type name or manual annotation.
It examines own-body callbacks, without following deeper target chains.
VERIFY Native effects and VPOINTER global/provenance work are untouched.

## E9 before the whole cohort

E9 finishes first with both actual load arms: sample verified
3 ->
3 / 250, and deciding callback-target
refusals 7 -> 7. All 271 configured
attempts per arm have receipts. The sample retains 211 trusted and 36
pipeline/binding failures; the extra 25 controls contain 21 trusted and
four absent targets. Every emitted E9 object is byte-identical.

After E9 and the focused checks pass, re-emit and replay the entire fixed
310-root callback cohort, comprising the original 212 unsized callback
arguments and 98 callback-target roots. Both arms retain all preceding
repairs, identical original Native49 inputs, one kernel, providers and
the verified-then-trusted load route. All 620 attempts, including pipeline
failures, have receipts. Diagnostic retries are not extra admissions.

| Fixed 310-root outcome | Before | After |
| --- | ---: | ---: |
| Deciding callback-target refusal | 74 | 73 |
| verified | 7 | 7 |
| trusted | 268 | 268 |
| pipeline_bug | 35 | 35 |
| native | 0 | 0 |

Newly verified: 0; lost verified:
0. Target progress and complete admissions
are separate, scoped results, not a new whole-image M2 measurement.

| Root clearing its target refusal | Next category | Deciding diagnostic |
| --- | --- | --- |
| ring_buffer_poll_wait | ownership | R1 must be referenced or trusted |

| First remaining category | Before | After |
| --- | ---: | ---: |
| btf_metadata | 74 | 73 |
| btf_prototype | 9 | 9 |
| field_authority | 2 | 2 |
| loop_bound | 1 | 1 |
| memory_bounds | 3 | 3 |
| native_argument_width | 1 | 1 |
| native_call_contract | 120 | 120 |
| no_diagnostic | 1 | 1 |
| ownership | 6 | 7 |
| pipeline_bug | 35 | 35 |
| pointer_provenance | 49 | 49 |
| program_context | 1 | 1 |
| register_initialization | 1 | 1 |
| verified | 7 | 7 |

These are first remaining barriers; clearing one does not establish full
closure. The descriptor changes 1 root object(s), recorded
with exact argument indexes and source-B reliance in config.json. All
310 executable section sets are
identical; 309 whole objects are identical.
No rejected function is moved to Native.

## Focused tests and execution

The existing C++ unit harness passes 49 controls. The nullable independent
early-return case now retains its descriptor. A new negative observes
NULL without guarding the owner access and must still decline inference.
Prior explicit-role, LLVM-promise, source-layout, field-prototype, module
validity, instruction-preservation and idempotence checks pass. No new
host pytest item is added.

The final KVM function check passes 16 control loads: 12 Native-entry
regressions and four ordinary compiled-call loads. The Native-entry
controls retain their prior EOPNOTSUPP or negative diagnostics; they do
not demonstrate successful publication or Native callback execution.

The ordinary callee has an independently controlled early return before
the original owner and callback guards. Its NULL caller changes from
callback-target rejection to successful verified load. Scalar address 1
remains rejected in both arms; the candidate reports typed pointer
requires a pointer or literal NULL. Explicit roles and data-field casts
stay negative.

One additional load executes only the accepted NULL fixture through
BPF_PROG_TEST_RUN for 256 inputs. Its volatile 64-bit BSS selector is
updated by the existing driver: input zero follows the guarded NULL path
and returns zero, while 255 nonzero inputs take the independent early
return and return 17. Distinct observed results establish both paths ran.
Refused controls are never executed or attached. These fixture admissions
and executions are not added to the canonical 310-root verified count.
Earlier completed constant-result checks remain separately in the raw
directory and earn no additional canonical credit. No T production work.

## Identity, cleanup and remaining C work

Both compiler arms share one current production preprocessing capture,
the retained modified LLVM backend and a committed-main SDK snapshot.
Only the owner predicate/descriptor differs. The baseline retains
d9529bfe75's nullable repair. Exact compiler, kernel/custom-BTF provenance,
recipes, selection and raw receipts are retained in config.json. The
kernel is the established common E9 image, not a freshly rebuilt latest-main
kernel. Composition with all later kernel changes is not claimed.
No whole-kernel build, design edit or tools.eval measure is run.

At turn start no VABI scratch or running job remained, so there was no
safe old scratch to reclaim. Named durable inputs and other workstreams'
scratch were preserved. After this turn's jobs finish, remove only its
completed rebuildable scratch, after checking process references.
Reclaimed this turn: **39956480 allocated bytes**,
including completed scratch and an unused archive copied from the preceding step.
Previous deletions and other workstreams' storage are not counted.

Continue C for direct calls only. The seven E9 erased void-pointer
tracepoint slots still require a source-derived producer/registration
protocol covering their writers; a consumer cast is not provenance.
Other remaining protocols include callback arguments and immutable ops
bindings. Stay on C; T is finished and variadic work remains stopped.
