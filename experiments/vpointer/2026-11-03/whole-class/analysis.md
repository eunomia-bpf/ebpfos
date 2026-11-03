# Whole passing pointer-provenance class replay

## Question and setup

Do the generic retained-global provenance retry (`3d8d3d550f`) and source-less
scalar linker-alias read profile (`91a2950c71`, guarded by `1520973413`) produce
newly verified functions, rather than merely changing their first rejection?

All **3,471** original pointer_provenance C definitions come from the passing
Native49/AOT51 cohort in `experiments/verifier/2026-11-02/results.csv` and its
retained NUMS identity join. Each has a distinct matching source root and original
entry section. None is filtered. The recorded passing cohort has zero verified
and 3,471 trusted functions in this class. This experiment does not change the
six whole-image numbers or project a new image-wide total.

Extract the same roots from the retained linked IR with the existing census
compiler, replay their retained compiler recipes, and share each root's prepared
source across all three arms. The existing common ABI/type work is held fixed;
47 roots reuse earlier common checkpoints, and the others replay the recorded
Native49 stages. The common preparation alone already verifies 14 functions,
so those are not credited to the two global-binding repairs.

The before arm omits the retained-source retry. The second arm adds that retry.
The third adds the closed integer-read alias profile. Captured preprocessed C++
SDKs and compiler-command receipts identify the actual implementations. The
second-arm binder is **byte-identical** to the matched before-alias binder rebuilt
after the shared Workspace restart. The alias SDK changes only the owned header
bodies in that same captured SDK. The final origin guard produces byte-identical
LLVM output for all 29 admitted alias modules; the other 3,442 modules acquire no
alias binding under either guard. The real production guard also passed its
negative source-witness control and the separate 47-root KVM replay.

Use VERIFY's replay method: shared constant-pool preparation and original-verdict
exporter, the retained native object, Native49 kernel/config and codegen. Each arm
loads all 3,471 roots in 55 batches of at most 64, using real 2048-MiB KVM guests.
The original verified load owns the verdict; level-5 retries only retain detailed
rejections. Root identities come from actual load rows. Compiler-created helper
rows receive no extra C-definition credit. Exact inputs, raw receipts and SDKs
are in `config.json`.

## Verified gain

| Same 3,471 functions | Verified | Trusted | Native |
| --- | ---: | ---: | ---: |
| Recorded passing cohort | 0 | 3471 | 0 |
| Controlled before | 14 | 3457 | 0 |
| Retained-global retry | 119 | 3352 | 0 |
| Scalar-alias read profile | 126 | 3345 | 0 |

The retained-global repair contributes **105 newly verified functions**. The
alias read repair contributes **7** more. Both have **zero verified losses**:
the combined controlled gain is **112**, while the recorded-cohort-to-final
version transition is 0 to 126. All 3,471 source roots compile successfully in
both compilation arms; no compiler failure is hidden as a native function.

The seven alias gains are `jiffies_read`, `bpf_jiffies64`, `calc_global_load`,
`printk_timed_ratelimit`, `__round_jiffies_relative`,
`__round_jiffies_up_relative` and `acpi_os_get_timer`. The rule recognizes no
function name. It proves a linker alias's native storage address and a closed
full-width integer-read graph. Existing source/native contracts, physical layout,
persistent allocation and typed-store checks remain. No ordinary-path operation
or runtime check is added.

A separate nominal mandatory-read nonnull candidate gave 14 to 14 verified on
the fixed 47-root set and was withheld. The global provenance mechanism supplies
the measured admission gain; the zero-gain candidate is not in the code.

## What the functions fail on next

The controlled pointer_provenance count falls **3159 to 2122 to 2109**. The
retained-global step clears 1,037 first pointer rejections, but only 105 become
verified. The alias step clears 13, of which seven become verified; three next
fail field_authority and three native_call_contract. First-rejection movement
therefore substantially exceeds admission gain.

Among the 3,159 controlled-before pointer rejections, the final outcomes are
2,109 still pointer_provenance, 112 verified and 938 successor rejections:
332 btf_metadata, 319 native_call_contract, 138 field_authority, 54 offset_bounds,
33 memory_bounds, 30 memory_write_authority, 10 no_diagnostic_store,
7 no_diagnostic, 7 loop_bound, 6 return_abi and 2 other. `transitions.csv` records
every transition, including unchanged prior barriers.

Across all 3,471 original class members, the final trusted causes are:

| First remaining class | Functions |
| --- | ---: |
| pointer_provenance | 2109 |
| native_call_contract | 380 |
| btf_metadata | 335 |
| field_authority | 277 |
| memory_write_authority | 88 |
| offset_bounds | 57 |
| memory_bounds | 51 |
| no_diagnostic | 15 |
| return_abi | 12 |
| no_diagnostic_store | 10 |
| loop_bound | 7 |
| other | 2 |
| pointer_member_access | 1 |
| program_context | 1 |

The btf_metadata label needs its actual cause: **334** are
`callx requires a non-NULL trusted BTF function pointer`, and one is a missing
native struct field. These are not 335 malformed BTF objects. The callback
contracts remain unresolved; no trusted function pointer is invented to clear
them. Native-call contracts remain with VERIFY. Each arm's rejection CSV retains
the terminal cause, original errno and instruction where available; missing
positions/diagnostics stay unknown.

## Validation, interruptions and limits

The focused relocation suite has nine existing parameterized cases; all pass,
including source-less/fallback aliases, volatile reads, pointer/partial/store/
escape/atomic exclusions, unchanged IR, idempotence and the authored-descriptor
negative control. The prior focused matched KVM replay was 14 to 15 verified on
47 roots. The final guard replay is 15 to 15, with all 47 verdicts, terminal causes
and exported executable sections unchanged. See the linked focused reports in
config.json for commands and raw logs. The complete three-arm replay supplies
the class-wide load evidence missing from the small samples.

The shared container's automatic OOM restart interrupted preparation after 189
complete checkpoints. Inputs and those checkpoints survived; interrupted roots
were rebuilt and no interrupted job receives a compiler/verifier verdict. An
initial private-copy preparation omitted its retained load.bc and failed before
any load; restoring that required input fixed the setup. Neither is counted as
a source-function refusal or a native fallback. The complete final receipts cover
all roots and all arms. Compilation used two workers and an additional pair on
disjoint tail batches while resources were available. Private alias replay
objects prevent overlapping preparation from rewriting another arm's objects.
Rebuildable LLVM copies from completed baseline exports are removed; extracted
source, compressed common checkpoints, SDKs and raw verdicts are retained.

This is a class replay, not a whole-image build, workload equivalence test or
NUMS update. It measures static admission on the passing image's identities.
Other compiler/kernel versions and the original image's verified functions are
outside the comparison.

## Next mechanism

Pointer provenance remains the largest barrier. A concrete remaining scalar
case is optimized split storage: the source witness for `amd_nb_num` retains
fragment bits 0..15 of its C struct, while native DWARF describes a 2-byte piece
and ELF has the corresponding separate 2-byte allocation, followed by two
pointer allocations. The existing whole-object binding cannot treat that as one
contiguous source object. Extend the existing native debug/allocation machinery
to prove scalar fragments generically, preserving source constraints and pointer
exclusions. This is a diagnostic direction only; no fragment repair or extra gain
is claimed here. Bounds work remains visible (51 memory_bounds and 57
offset_bounds) after the higher-gain provenance mechanism.
