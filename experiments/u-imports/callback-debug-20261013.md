# Source call locations in loop callbacks

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Create the generated caller's debug scope before inlining source calls | **28/28 WK linked preparation failures recover to objects. Three original bodies gain named scoped KVM checks; one complete object loads. Containing WK acceptance pending.** | **512 complete source-control calls match a separate native Linux KVM run, including 10,000 helper calls/stores per invocation.** |

WK's completed `084455Z` assigns 28 missing-call-location failures to U for
triage. The same selected Linux inputs reproduce the failure with the preceding
U pass and generate objects with the repair. Inlining into a callback without
a debug scope removes the callee's instruction locations. The compiler then
created the callback scope, making calls to debug-described functions invalid
LLVM IR. The C++ rule now creates the actual callback scope and call-site
location first, preserves the imported source locations and retains both
callback parameters through finalization. Global-step calls also use their
actual caller scope. Selection, source instructions, state layout, argument
contracts and verifier limits are unchanged; no function names select the fix.

The selected 28 include allocator and bitmap callers, sequence output, task
status, verifier reference tracking and early serial setup. Every before
refinement fails with the same diagnostic; every after refinement, type stage
and code generation succeeds. This is a preparation repair, not 28 admissions.
[CSV](callback-debug-20261013.csv) retains all 112 stage records and actual
later verifier failures.

One 34-object KVM group checks those 28 originals with real callees and all six
requested BusyBox controls on the unchanged `533673dfcfd0` image:

| Original | Named body result | Complete object result |
|---|---|---|
| `proc_pid_arch_status` | Admits | Loads: 13 emitted slots, 15 processed, one total/peak state. This configuration reduces the final body to its source's short path. |
| `seq_put_decimal_ull` | Admits | Later callee rejects a nullable-memory access; 1,392 emitted slots. |
| `early_serial8250_rs2_setup` | Admits | Later callback registration rejects a nonstatic function; 351 emitted slots. |
| Remaining 25 affected originals | Refused or still unchecked | Actual nullable pointers, memory ranges, write permissions, argument contracts and callback linkage remain in the CSV. |
| `_find_last_bit` | Prior admission retained | Loads at 505 processed, 242 emitted slots. |
| `_find_next_zero_bit`, `pcpu_chunk_refresh_hint`, `ktime_get_coarse_real_ts64_mg`, `strcmp`, `__lookup_mnt` | Five loop failures remain | Still infinite-loop rejections at 66, 53, 57, 37 and 117 processed respectively. |

The three before roots have `link_failure` and no own-body verdict in WK's
completed table. Named success is read from the retained verifier marker for
the original symbol; function-info membership alone is not used. Two named
successes remain incomplete loads, and no new closure or BusyBox count follows.
The scoped run never executes Linux task, allocator, verifier or serial objects.

Execution uses a representative source control for this static-callback path:
two scalar arguments, an explicit full-width pointer representation round
trip, an ordinary helper and a volatile effect counter. Scalar promotion alone
keeps the cast in the input; the loop rule therefore retains caller-context
checking. The old pass reproduces the missing-location abort, while the new
one produces the actual executed object. Each source call runs 10,000 helper
calls and stores, preserving result, inputs, the once-only prefix and guard
words. All 512 records match separate native Linux; this is source-control
evidence, not execution of the 28 kernel functions or a concurrent proof.
The final execution object checks at 133 processed, 13 total/18 peak states.

Host regressions cover sources with and without original debug information.
Both old variants fail, both repaired variants verify and retain the source
call plus index/context descriptions. After stripping debug information for
a diagnostic comparison, before/after instruction streams are identical.
Those stripped modules are never loaded and supply no argument or memory
contract. Existing finite-loop, wide-count, NULL-exit, effect and refusal
controls also pass.

Earlier fixture attempts remain compressed: unrestricted pointer inputs
retained an opaque void-pointer call contract, and a pointer-valued helper
result was unsupported by global checking. Neither executed in eBPF. The final
control uses scalar arguments/results and retains the exact cast shape through
scalar promotion. An initial full refinement simplified the cast before the
callback pass and did not exercise the repair; its diagnostics are retained.
The final test invokes the relevant callback pass directly before ordinary
type preparation. No source check, hand annotation or native provider is added
to make any original Linux body admit.

Raw: `results/u-callback-debug-20261013/`, including all before/after commands,
34 complete load diagnostics, failed controls, separate native/eBPF records
and `compiler-and-selected-inputs.tar.gz`. The 658-row CSV is below 1 MB.
[Replay](callback-debug-20261013.py): restore the archive under
`.build/u-callback-debug`; run `build --frozen`, `controls`, `prepare`,
`group_prepare`, `fixture`, `native`, `bpf`, `scope`, `readback`. Only the
archived selected driver units are recompiled. The prepared image is read in
place only if a selected driver and its linked source are absent; no canonical IR, BTF or image is
copied. No whole-image batch is run.

LLVM 18.1.3; the frozen `084455Z` products and prepared source, with the U
callback pass changed between arms. KVM verifier image SHA256
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`, approved
generic L1 contracts, unchanged stock analyses and 1,000,000-instruction limit.
Separate native image SHA256
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
WK now reports 3,185 own bodies, 2,924 closed originals and 60/1,012 BusyBox
paths for its completed older recipe; this repair's containing full run remains
pending. All-eBPF boot and BusyBox execution remain untested. Manual annotations
added **0**, existing total **1**; new KOperations **0**.
