# Independently checked scalar loop steps

**Original `_find_last_bit` now admits at505 processed instructions** in a
six-function scoped KVM run, with its real read helper, independent state
step and both scalar calculations checked. The synthetic entry also checks;
three helper callbacks check in caller context. **Five other group functions
remain rejected. Containing WK acceptance and BusyBox closure gain pending.**
Both prior delay admissions remain. Representative execution matches1,219
records/five scalar functions and148 complete loop calls against separate
native Linux guests; no original kernel object was replaced or executed.

The generic compiler now keeps a scalar-only returning step as an ordinary
global function. Its extra pointer describes the exact bounded state record;
original arguments remain separate and preserve their source types and checked
annotations. Each call must satisfy the actual BTF prototype, with stock
memory, stack, reference and context checking. The source step is acyclic.
The wrapper still runs synchronous stock callbacks for a source-proved maximum
and returns only the saved source result. Private state is initialized once,
not exposed to source callees, and retains the original progress. No phase or
source-work cap is substituted for completion.

Pointer-containing state remains in the static callback's typed context.
Bodies with pointer/integer casts, or integer address arguments, also keep
that treatment: integer spelling is insufficient to establish scalar-only
state. A control preserves an address-bearing state in caller context.
The common debug/prototype description now lives once in
[returning_step_debug.h](../../tools/componentizer/idioms/returning_step_debug.h),
shared with the existing returning-step tool. Its original tests still pass.

The existing [scalar arithmetic pass](../../../tools/componentizer/idioms/scalar_shift_counts.h)
now supports large calculations used as results, as well as shift counts.
It outlines at least ten pure nodes in one block with one32/64-bit scalar
input and scalar output. All loads/stores, pointer operations and ordinary
calls stay outside. Every helper is an ordinary verified function; no scalar
return grants a pointee, lifetime, nullability or field permission. The
original calculation stays exact for defined source inputs; context-only
flags/metadata are removed from the isolated body. This is LLVM function
outlining, with unchanged verifier/JIT and limits. The pipeline applies it
after selecting the source loop bounds.

The initial six-function group, using only nested callbacks, recovers the
previously missing last-bit verdict:1,000,001-instruction rejection,78,757
total/115,551 peak states. Arithmetic outlining alone changes that to an8,193-
jump rejection at477,862 processed,46,444 total/79,211 peak states. Its8-MiB
level-one fallback log remains full, but contains the complete rejection.
Keeping the scalar state step independent clears that remaining repetition.
No incomplete log or failed load contributes admission.

Final four-CPU/4,096-MiB group on the same registered-L1 image:

| Original | Emitted slots | Final own-body result |
|---|---:|---|
| `_find_last_bit` |242| Admit:505 processed,56 total/55 peak states; all real globals checked. Source maximum2^58 visits, three synchronous callback levels,48-byte private record/32-byte scalar state. |
| `_find_next_zero_bit` |147| Infinite loop,66 processed; no finite source maximum recovered. |
| `pcpu_chunk_refresh_hint` |341| Infinite loop,53 processed; both actual child bodies included. |
| `ktime_get_coarse_real_ts64_mg` |56| Infinite loop,57 processed; retry count unproved. |
| `strcmp` |37| Infinite loop,37 processed; source termination/extent unproved. |
| `__lookup_mnt` |70| Infinite loop,117 processed; source chain progress unproved. |

An initial allocator-parent scope stopped at a missing extern. Joining its
real prepared `pcpu_next_md_free_region` and `pcpu_block_update` source bodies
repairs that diagnostic preparation and exposes the parent loop. The child
still rejects nullable `md_blocks`; no field promotion is made. The parent
input differs across that repair, so its results are not a byte-identical
causal pair. The other five original inputs use the same frozen stages.
All six share one final guest run; no whole-image batch was started.

The previous `i8042_wait_write` and `acpi_os_stall` successes remain on the
same image with the independent state rule:87/77 slots,96 processed each,
11 total/peak states. Their real native delay calls remain; these are load-only
regression checks. No new KOperation, native-set entry or kernel change.

Execution: the pure arithmetic fixture runs1,219 inputs across five functions,
6,095 result comparisons, including every bit boundary, zero, UINT64_MAX,
random32/64-bit inputs, volatile reads and a wrapping five-operation effect
counter. Full input/guard words stay unchanged; all records match the separate
native guest and an independent scalar expectation. Its checks occur in
entry context,2,107 processed/232 total/173 peak states. The independent
state fixture separately executes148 ordinary complete calls (76 live/72 NULL),
including8,388,608/8,388,609 source steps and huge limits with early exits.
It admits at434 processed/45 total/56 peak states, with four named global
source/state bodies checked. Prefixes, final read counts, sums and guards match
native exactly. These are representative executions, not live bitmap storage.

Host:18,285 arithmetic comparisons,108 previous bounded-loop comparisons plus
two NULL cases, seven unchanged unproved/refused bodies, two large source-bound
controls and one address-bearing-state control pass. Shared returning-step
controls complete1,200 cases; call/recursion/escaping-output, pointer identity,
alignment and nullable-caller controls pass. A generated callback exposed a
missing direct-call debug location; fallback to its actual caller scope repairs
it, and a location-stripped control passes. Failed attempts remain in raw.

During this work WK completed its frozen `025513Z` run:18,438 compiled,
3,202 own-body/2,876 closed; BusyBox53/1,012. Its88 own-body losses are all
assigned to V's prototype/pointer triage, with no isolated U commit attribution.
This rule is absent from that frozen recipe. The completed cohort has199
infinite-loop/178 jump-limit failures for U. Next containing acceptance is
pending; overlapping846-path reach of the last-bit function predicts no
additive closure gain while the common other blockers remain.

Raw: `results/u-busybox-next-group-20261013/` for the first grouped feedback,
and `results/u-scalar-computations-20261013/` for all subsequent groups,
regression checks, host diagnostics and separate-native execution. Both have
compressed commands, complete serials/logs and selected inputs/products.
The [CSV](scalar-loop-steps-20261013.csv) extracts verdicts, identities and every
paired record. The [runner](scalar-loop-steps-20261013.py) restores/reuses only
scoped tools and inputs. Headers freeze`c6925b715` plus this rule's changed files;
34 retired compiler tools are recovered from their compressed WK snapshots,
not rebuilt from other workstreams' live changes. An SDK retirement required linking
the loop executor against the retained canonical libbpf archive; source ABI
and actual tests remain unchanged. Final re-preparation reproduces every one
of the six actually measured objects byte for byte. A wired-recipe control
first exposed a shared C++ symbol between the old shift-count class and the
new mode: loading the archived plugin first selected its old method, omitting
the new outlining. Distinct compile-time pass types remove that collision;
the full wired refinement now matches the separately checked IR exactly.

Image SHA256 `11d33b167c3eff45a75a9aaeae7329227c53f093c60fb1d7ebb2984477d41ab2`;
separate native `b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
LLVM/Clang18.1.3. Execution fixtures/regression guests use four CPUs/1,024 MiB;
all six-function groups use four CPUs/4,096 MiB. Annotations added **0**, total
**1**; every-writer pointer-field facts and publication obligations unchanged.
