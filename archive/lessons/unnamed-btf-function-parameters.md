# The generated global’s unnamed parameter invalidated program BTF

The [October15 publication caller control](../archive/experiments/u-imports/pointer-publication-20261015/analysis.md)
recurs with a new independently verified global: creating a parameter variable
alone emitted neither its name nor its untrusted tag. The first rejection
was BTF `Invalid arg#1`, not the intended pointer-contract rejection. A debug
value and subprogram finalization retain both; the corrected KVM control
reaches the global call and rejects the actual untrusted pointer at5. The
initial BTF receipt stays separate from the six final caller controls in
`results/u-pointer-publication-20261015/`. No invalid caller executes.

The V grouped-population epoch repeats this prerequisite: the synthesized
`int(unsigned int)` export had its argument type but no named parameter
metadata. The Native control passed; the verified run rejected BTF with
`Invalid arg#1` and then refused the epoch callback. The LLVM composer now
retains named parameter variables and debug values for its export and context
root. Debug values belong before block terminators; LLVM module verification
caught an after-terminator insertion during this repair, before any guest.
The failed runs remain in `results/v-l5-group/guest02/` and `prepare05.log`;
the workstream CSV records the corrected KVM result. This repairs the generated interface and
supplies no general population ownership or layout-safety proof.

## Joined source callbacks, 2026-10-17

The [scheduler linkage check/CSVs](../archive/experiments/sch-file-link/callback-linkage-20261017/analysis.md)
finds the same static-FUNC requirement after separately compiled roots are
joined. Those roots were made global for independent admission. Non-entry
functions whose addresses are actually used must become internal, with their
BTF locality normalized by the existing finalizer; explicit entries and direct
callees retain their interfaces. Seven compiler controls preserve executable
IR and entry linkage. Twenty paired KVM loads remove all ten selected first
stops, but admit none: nine immediately reject code-pointer stores and one
rejects its callee's FUNC_PROTO argument. All source bodies and field-authority
tables remain exact. Scheduler linked in place stays240/827. A valid function
address supplies no data-pointer store authority, callback lifetime or global
argument contract. Raw records are in `results/sch-callback-linkage-20261017-15/`.
Review then reproduces a missing manifest-export guard: the first rule
protected command-line entries only. Protect the existing manifest exports
too, without requiring an export list or treating another component's export
as this component's entry. Eleven compiler controls pass after correction.
Two replay attempts still differ from the tested ELF; the first omits the
native type-image environment, but restoring it does not finish reproduction.
Both failures remain raw; the correction has no new KVM or admission claim.

## Synchronous loop callbacks, 2026-10-13

The [bounded-loop rule and CSV](../archive/experiments/u-imports/bounded-loop-callbacks-20261013.md)
reproduces `Invalid arg#1` for a generated callback. Its debug-value instructions
named the parameters, but the retained list was empty after finalization with
an existing compile unit. Install the retained list after `DIBuilder::finalize`
and preserve the original wrapper annotations. A second load accepted BTF but
rejected `callback function not static`: internal LLVM linkage also needs
`DISPFlagLocalToUnit` in its BTF description. The final real KVM execution
matches all 560 separate-native records. Both failures remain under
`results/u-bounded-callbacks-20261013/`; discarded BTF supplies no admission.

## Builder-order recurrence, 2026-10-12

`btf__add_func_param` extends the last FUNC_PROTO. Creating its pointer type
inside the argument expression inserted a PTR first, so the parameter was
never appended. KVM rejected `arg:nonnull` with `Invalid component_idx`; the
prototype had zero arguments. Creating parameter types before the prototype
repairs construction. [Fixed-memory analysis/CSV](../archive/experiments/sc-static-calls/FIXED-MEMORY-AUTHORITY-20261012.md)
retains the failed BTF dump in
`results/sc-fixed-memory-20261012/calibration.serial.log.gz` and corrected
controls. That failed prerequisite supplies no program-admission verdict.

A generated global entry can have usable LLVM argument types yet fail program-BTF validation when the required parameter description is missing. Successful fallback loading then tests a different verification mode.

## What happened

On 2026-10-10 [84fbdb97](https://github.com/eunomia-bpf/ebpfos/commit/84fbdb97) records typed-memory global wrappers without a named BTF parameter failing BTF load. Libbpf retried without BTF. Naming the parameter `ctx` in [LLVM debug metadata](../../tests/typed-kernel-memory/prepare.cpp) fixed the description; the corrected diagnostic rejects any load with discarded BTF. Evidence: failed/corrected logs in `results/u-typed-memory-20261010.tar.gz` and [the report](../../tests/typed-kernel-memory/README.md). The independently checked globals are distinct from the earlier fallback loads.

The earlier 2026-10-05 [f1c022ab private-continuation record](https://github.com/eunomia-bpf/ebpfos/blob/f1c022ab/experiments/v-verifier/BTF-STEP-SCOPES.md) retains an initial unnamed-argument trial whose BTF libbpf discarded. Its changed rejection was not successful type propagation. The corrected continuation parameter had a valid identifier and whole-value debug description; retained source parameters were installed after DIBuilder finalization, which otherwise overwrote them. Both actual mutex cuts then loaded BTF, passed typed pointers into private two-argument implementations, and still failed atomic compare-exchange. Full newer stock loading stayed 747 emitted/19 admitted; no new source function ran. Raw: `results/v-btf-intrinsic-params-20261005.tar.gz`. This supplies era evidence for the same missing-parameter prerequisite and its fallback trap.

The recovered October 5 [C++ scalar-slot integration](../history/data/lk-cpp-slots-20261005.tar.gz.md) retains another occurrence: the cloned global entry `ebpfos_entry_2a44c3a98004` had `Invalid arg#1`, and libbpf discarded optional BTF. The first attempt later failed function-info querying with errno 14; the next diagnostic explicitly refused missing kernel-accepted BTF with errno 22. Those are successive stages, not independent-global successes. The [license/debug repair at dfd06b02](https://github.com/eunomia-bpf/ebpfos/commit/dfd06b022c189518e4fbbc8c24b8036a0418e85a) retained cloned entry parameter names. Completed reload execution accepted BTF and reported three global scalar members on unchanged S #43, two active/six cumulative programs; it still supplied no resumable or full-Linux admission. [Failed diagnostics](../history/data/lk-cpp-slots-20261005.tar.gz.diagnostics.csv), [completed scope](../history/data/lk-cpp-slots-20261005.tar.gz.measured-scope.csv).

## Root cause

The wrapper emitted the function prototype without the parameter metadata needed for this global definition. Optional BTF fallback concealed that prerequisite if only the final load status was inspected.

## Options and trade-offs

Emitting the actual named parameter through LLVM APIs is small compiler-API work and preserves the wrapper’s semantics. Removing BTF can support ordinary caller-context programs but changes the independent-global question. Requiring intact BTF in this diagnostic catches the observed bug without granting authority or adding a product admission policy. It fits P2/P3/P4; no speedup follows.

## Decision and rule location

The [diagnostic preparer](../../tests/typed-kernel-memory/prepare.cpp) owns complete wrapper metadata. [Design Verification](../../docs/design.md) owns typed contracts; the [fallback lesson](px2-optional-program-btf.md) owns interpretation of fallback evidence.

## Notice it early

Validate the emitted FUNC/FUNC_PROTO argument names and inspect libbpf’s original BTF error before counting global admission.

## Related lessons

[px2 optional program btf](px2-optional-program-btf.md), [global verification attribution](global-verification-attribution.md), [debug type recovery](debug-type-recovery.md).

The recovered [October 4 import-ABI archive](../history/data/i-import-abi-20261004.tar.gz.md) retains the same optional-BTF distinction. Initial fixture loading fails; several later controls execute with rejected object BTF and a negative BTF fd, while corrected attempts keep valid BTF. Parameter names alone also expose stale GLOBAL descriptions on ELF-local helpers: names plus actual linkage restore the affected loads, with unchanged executable instructions checked in caller context. The adjacent diagnostics and decision CSVs preserve these different verification modes and the names-only losses. This is historical evidence from a retired native/eBPF route; accepted metadata does not supply current component or whole-kernel authority.


The [parameter-debug control](../history/data/lk-parameter-debug-20261005.tar.gz.md) supplies another before-load fallback: stale private `lk_scope_use` reports `Invalid arg#2`, optional BTF is discarded, both ordinary programs load, and the harness then fails function-info allocation. The corrected callable descriptions retain a named result pointer and accurate private arity; positive canonical admission and separate development-image execution keep valid inventory. This fixes the description, without claiming that the earlier fallback established independent-global admission or that correct BTF itself grants preemption/RCU authority.

The [refresh collection](../history/data/lk-refresh-20261005.tar.gz.md) retains this fallback for both `mm_free_global_asid` and `special_mapping_close`: Linux #15 rejects the unnamed fault-result parameter as `Invalid arg#2`, libbpf discards optional BTF, and the ordinary program load succeeds before the component loader refuses the missing member description. The named failure extract preserves complete-object refusal separately from the successful individual-provider loads. A zero load return alone does not establish global-member admission.

## Generated main entry recurrence (2026-10-11)

The [halving control/CSV](../archive/experiments/u-imports/halving-loops-20261011.md)
also generated a main wrapper without its own debug subprogram. Libbpf
reported missing `.BTF.ext` function information for the main program and
skipped the function information before the load failed. Attaching an
accurate wrapper subprogram and naming its context parameter restored the
description. Subsequent context-address and scalar-argument refusals were
real verifier results and remained refusals until the execution adapter
supplied the source numeric-address ABI. The final unchanged canonical body
passes independent global verification and 1,632 separate-native lookups.
The missing-BTF attempt establishes neither result. Raw first attempts and
the final wrapper source are retained in `results/u-halving-search-20261011/`.

The October 12 [allocator-hint prototype](../../experiments/proto/archive/loops/percpu-hint-verified-steps/analysis.md)
cleared debug subprograms from every linked definition, including its C
diagnostic readers. Native comparisons passed, but libbpf reported
`probe_read: missing .BTF.ext function info` and returned -ENOENT while
relocating both attempted objects. Their verifier logs are empty; neither
is a verifier refusal or admission. Limiting cleanup to the three extracted
kernel functions preserves the readers' existing C parameter and function
descriptions. Raw
`results/proto-percpu-hint-verified-steps-20261012-02/compiled/control.log.gz`
retains the failure; the prototype's attempt CSV keeps this load failure
separate from the subsequent corrected recipe.

## Generated scalar popcount helper recurrence (2026-10-11)

The [bitmap prototype](../../experiments/proto/archive/loops/bitmap-popcount-boundary/analysis.md)
hit the same missing-parameter prerequisite. Its generated `word_popcount`
helper initially had a correct LLVM scalar prototype but no retained named
parameter. All five outlined stock program-load controls discarded optional
BTF, then the unchanged read helper failed a scalar memory access after
23 or 24 processed instructions. Those are earlier caller-context failures,
not reduced loop work or successful independent checks.

Adding the argument name `word` and a retained LLVM parameter debug variable
fixed the description. BPF root and helper instruction bytes were unchanged
in all five corrected objects. Direct BTF loads in stock Linux 7.1.8 #10 KVM
confirmed old parameter-name offset 0 with `Invalid arg#1` / rc -22 and corrected
name `word` at offset 533 with rc 0. The corrected bounded global helpers then
had named independent successes, while unrestricted roots still exhausted
the unchanged instruction-work limit. Raw:
`results/proto-bitmap-popcount-boundary-20261011/`; adjacent initial-loads,
BTF-metadata and metadata-code CSVs retain the failed mode, exact correction
and unchanged executable bodies. Naming metadata restored the intended
verification mode; it did not add pointer authority or make the unrestricted
loop admissible.

## Outlined fixture-store recurrence, 2026-10-13

The [UTF16 conversion prototype](../../experiments/proto/archive/loops/utf16-conversion-verified-steps/analysis.md)
adds an ordinary C outlined byte store to keep a checked relative index in its
map address. Its debug cleanup preserved readers and writers but omitted the
new `write_byte` function, stripping its existing C function description. In
`results/proto-utf16-conversion-20261013-04/`, native passes; libbpf returns
`-ENOENT` while relocating both objects with `missing .BTF.ext function info`.
Verifier logs are empty and no BPF entry executes. Preserving that C helper's
original description in `-05/` completes both loads and all 3,952 comparisons
against separate native KVM. No BTF is dropped or fabricated, and source loop
cuts/encoding remain unchanged. The [attempts CSV](../../experiments/proto/archive/loops/utf16-conversion-verified-steps/attempts.csv)
keeps the relocation failure distinct from the preceding private-writer
verifier refusals and the final named global checks.


## Guarded object representative recurrence, 2026-10-14

The [guarded-object pair/CSV](../archive/experiments/u-imports/guarded-object-inputs-20261014/analysis.md)
initially described the helper but omitted the generated main context parameter
name. BTF returned `Invalid arg#1`, libbpf discarded optional BTF and authority
preparation failed. That attempt checked no independent helper and executed no
BPF. Retaining the main parameter's debug variable restored the intended mode;
a later context-output restriction was fixed in the diagnostic return transport,
without changing the helper body. The final named helper admits and matches
2,048 separate-native records. Initial units and receipts remain compressed
alongside the final receipts; neither earlier failure receives admission credit.

The [scheduler-set binding prototype](../experiments/proto/archive/native-abi/sched-set-binding/README.md)
recurs on64 generated scalar globals: all256 parameter names are absent and
libbpf discards program BTF. The diagnostic stops before publication when
callable function records are missing; that ordinary fallback load is not an
independent-global success. Naming retained parameters repairs BTF while the
entire `.text` and root BPF instruction bytes remain identical. Two final
KVM loads retain65 function records and64 explicit global validations each;
all238896 compiled-arm timing windows use that corrected mode. The adjacent metadata CSV
and compressed failed objects keep the256→0 missing-name count explicit.

The October16 [wide-division prototype/attempts](../experiments/proto/archive/performance/sched-wide-digit-division/analysis.md) repeats this prerequisite in a C++ fixture: an unnamed context parameter emits `Invalid arg#1` and optional BTF fallback. Naming the parameter repairs BTF; an anonymous namespace-scope map type separately has static linkage, so the corrected fixture uses a named map type with external C linkage. These preparation failures execute no arithmetic. The later configured syscall fixture uses a named parameter and matches65,536 separate-native quotient/remainder records; initial receipts remain under results/proto-sched-wide-digit-division-20261016-01/.

The October16 [scheduler word-extraction prototype](../../experiments/proto/archive/performance/sched-word-extraction-width/analysis.md) repeats both C++ fixture prerequisites. An anonymous map type first refuses at libbpf with `unsupported map linkage static`, before verification. A named external-C map then exposes an unnamed context argument: optional BTF is rejected while ordinary scalar bytecode still loads. The final fixture names the context, records a nonzero program BTF ID and matches8,192 separate-native records/65,536 output words per form. Executable sections are identical across the context-name repair; the superseded optional-BTF runs remain distinct from the final evidence. Its real scheduler objects keep their complete BTF/native replacement contracts throughout. Raw: `results/proto-sched-word-extraction-width-20261016-01/`.

## PP extracted-source root, October 16

The [private mapping source step](../archive/experiments/pp-process-versions/source-analysis.md)
repeats the missing-name trap on an LLVM-created load root. Runs10/11 lose
optional BTF; the cold RT contract refuses the loaded program, so no callback
is published and no independent global verification is claimed. Trimming
unrelated compile-unit metadata alone does not repair a nameless argument.
A named context parameter, debug value and retained variable after finalization
accept BTF in run12. That run still refuses because the original static Linux
function keeps local debug linkage. The compiler's existing debug-linkage
normalizer makes the deliberately exported function an independently checked
global in run13, preserving types/source locations and all checks. The source
before/after unused-pointer lowering remains one return of-22; the actual KVM
VMA callbacks and separate native comparisons then pass. Keep these two
successive preparation prerequisites distinct from verifier semantics.

The October16 [RT independent-export control](../../experiments/rt-live/export-symbol-analysis.md) repeats this trap while adding a deliberately incompatible unused scalar formal. The full-set negative input and the first debug-value correction both fail BTF with Invalid arg#1; neither tests the intended cold ABI check. Preserve the parameter variable in retainedNodes after DIBuilder finalization. The corrected focused KVM loads both graphs, reaches L1 and refuses the real prototype mismatch with EPROTOTYPE while retaining the independently eligible original. All failed source/receipts remain under results/rt-export-symbol-20261016-01/; no malformed candidate executes.

The October17 [independent WK callback-linkage readback/CSV](../history/wk-runs/wk-sched-compiler-refresh-20261016T234507Z/callback-linkage-readback.md) checks the boundary directly:20 actual triplets,416 nonempty real provider definition occurrences and13 address-target global→local bindings. Entries remain global and field-authority tables remain identical. All10 named roots advance past static linkage but remain rejected:9 code-pointer stores and1 FUNC_PROTO extent. Fixing function locality grants neither a data-pointer type nor callback-storage/argument authority;linked scheduler functions remain240. Raw paired KVM logs/objects are results/sch-callback-linkage-20261017-15/, with the independent compressed reader/checks under results/wk-sched-compiler-refresh-20261016T234507Z/sched/callback-linkage-readback/.

The October18 [record-register family/CSVs](../experiments/p-asm-files/record-registers-20261018/analysis.md) repeats the builder-order trap in a host control: adding a PTR inside `btf__add_func_param` ends the active prototype and the assertion fails. Build all referenced types first. The initial C++ parity build also requires explicit typed casts from the kernel C header's raw BTF payload. Both failed host receipts remain under `results/p-record-registers-20261018/`;neither is a verifier result.32 corrected host checks include refusal of reordered, swapped, shortened and late argument descriptions.
