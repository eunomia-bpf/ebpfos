The census emitted eBPF for **5,199 catalog functions**. In real
KVM guests running the retained W2 image, **104 functions
were verified**, **4,099 were trusted**, and
**18,475 stayed native**. The catalog contains
22,678 distinct functions in 21,389 components.

| Tier | Components | Functions |
| --- | --- | --- |
| verified | 111 | 104 |
| trusted | 4924 | 4099 |
| native | 16354 | 18475 |

Compilation and loading use the componentizer catalog and shared component
packaging: one BPF object per component, one program per entry, and private
members inside that object. A component with a failed member stays native as a
whole. Verified and trusted tiers each require a successful load in the W2
guest. Where a function occurs in several components, its reported tier is the
weakest copy. This includes private members that were inlined; there is no
separate symbol-residency gate. 5,061 compiled component objects
were measured. The host dependency screen and its admission tests are removed.

`native_import_abi` means a native import still needs lowering for its original
C calling convention. `program_context` means the entry does not meet the
kernel’s required context shape. The storage class means an allocation could
not be bound to its real kernel storage. These are component failures, so their
private members and entries share the fallback.

The table below ranks every observed failure class by affected components.
Discovery exclusions are shown separately from compiler and load failures.
A member is named only when the tool's diagnostic identifies it; other failures
retain an unknown member. A failed verified attempt remains visible when the
trusted attempt succeeds. If both attempts fail, both classes remain visible.
Consequently, components and affected functions can occur in several rows and
these rows must not be summed into a native-function total.

| Stage | Failure class | Components | Functions |
| --- | --- | --- | --- |
| extract | native_import_abi | 7439 | 9881 |
| verified_load | program_context | 3910 | 4089 |
| discovery | unbound_entry | 2737 | 3734 |
| storage | storage: LLVM ERROR: live Linux allocation lacks real kernel storage | 2336 | 2874 |
| discovery | boot_only | 1764 | 1764 |
| codegen | codegen: x86 inline assembly reached BPF backend | 1005 | 1301 |
| extract | native_entry_abi | 873 | 1614 |
| verified_load | return_abi | 516 | 574 |
| verified_load | other | 405 | 434 |
| codegen | codegen: unimplemented opcode | 161 | 258 |
| verifier | native_call_permission | 30 | 36 |
| measurement | verified_load_kernel_fault | 29 | 45 |
| verified_load | unresolved_symbol | 15 | 23 |
| verifier | memory_write_authority | 11 | 12 |
| verifier | pointer_provenance | 10 | 12 |
| trusted_load | call_structure | 9 | 17 |
| verified_load | call_structure | 8 | 16 |
| codegen | codegen: unsupported LLVM opcode | 7 | 18 |
| trusted_load | unresolved_symbol | 7 | 15 |
| verifier | no_diagnostic | 7 | 7 |
| codegen | codegen: A call to built-in function '&lt;symbol&gt;' is not supported. | 4 | 6 |
| trusted_load | other | 4 | 7 |
| verified_load | attachment | 3 | 3 |
| measurement | trusted_load_timeout | 3 | 6 |
| verifier | offset_bounds | 3 | 3 |
| measurement | trusted_load_kernel_fault | 3 | 14 |
| codegen | codegen: A call to built-in function '&lt;symbol&gt;' is not supported.  bpf_natural_spills add_range_wit | 1 | 2 |
| verifier | ownership | 1 | 1 |
| verifier | field_authority | 1 | 1 |
| verifier | loop_bound | 1 | 1 |
| discovery | native_only_holder | 1 | 2 |

The retained W2 recipe uses LLVM 18.1.3 and the source-image tools recorded in
the raw [identity](../../../results/screen-census-components-20261029/identity.json)
and per-stage commands. It is not a claim about the current P or U compiler
pipeline. The image SHA-256 is `91e37ebdd188e52cd9e37bc48eab2d7063be68e7ffe6111b4f454eed18f84def`; source IR SHA-256 is
`41526a0d81b2b70169143b7b339f4a974614a8f8ee8ec2fb288dd58cb9b17289`; catalog SHA-256 is `b308b1c8a21071f79e9a32c5fa3b61f59546093dfd258908c84a0c9f2c37feab`. The catalog was
copied from COMPFIX's `l2/catalog-final.json`; SCREEN did not edit the
componentizer. The [config](config.json) records the recipe, image, catalog,
and commands. Options relied on by each function are unrecorded for these
loads. The count satisfying the original fully proven headline is unmeasured.
These component results are not a compiler-gain comparison with the older
entry-based census or its dependency-screen count.

The KVM work initially used the new component controller directly, preserving
the older WK census's late-read evaluation helpers. WK’s controller later exited during load preparation with `OSError: [Errno 28] No space left on device`; its raw output is preserved in
`results/wk-w2-current-build/milestone-census-recovery-03.log`. No replacement
controller was active when SCREEN applied the switch; this is not a successful
WK census claim. The central command `python3 -m tools.eval run --resume-components
results/screen-census-components-20261029 --jobs 4 --batch-size 32` reused the
completed compile groups and KVM records to publish the final reports. No
component was credited with an unexecuted load. `make -j2 test LIT_JOBS=4` passed after the switch: the host suite passed 1,707 tests with 15 skipped and 123 deselected; the compiler suite passed 356 tests with 198 unsupported. Its raw output is `results/screen-development/make-test-06.log`.

The initial unbounded extractor was stopped before memory exhaustion because
its retained LLVM context grew across components. Groups of 256 components
release that context without splitting any component. Completed groups were
retained across explicit same-run recovery. Controller interruptions and their
reasons are in the raw `controller-attempts.json`; they are not compiler
refusals. The recorded elapsed time is 11036.4 seconds across
resumed controllers, including retries and concurrent-workstream contention. It
excludes the initial separate unbounded extraction diagnostic and is not an
isolated performance measurement.

W2 also produced incomplete verdicts. A CPU sample found a slow load in
`check_max_stack_depth_subprog`; this locates the sample and does not establish
nontermination. A later guest reported `BUG: TASK stack guard page was hit`
with recursive `analyze_subprog` frames. This is a kernel fault, not a semantic
verifier rejection. A 120-second host load deadline and serial progress markers
retain timeout or kernel-fault outcomes without inventing an errno, retry the
other tier in a fresh KVM guest, and continue other components. The raw serial
logs and the original loader versions remain under the run directory. An
optional post-load symbol diagnostic was removed during recovery; it does not
govern reported tiers. The measurements loaded objects without publishing links
or executing the source functions, so they establish no differential behavior
or source-equivalence result.

The small [CSV](results.csv) contains the tier counts and ranked classes.
Raw output, per-function tiers, per-component records, failed member details,
compile diagnostics, guest serial logs, and controller commands remain under
`results/screen-census-components-20261029/`.
