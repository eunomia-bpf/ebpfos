# Scratch argument arrays inside verified loop steps

| Group | Newly admitted | Differential |
|---|---|---|
| Five remaining U regressions | **Two named bodies**, zero complete loads | **2,048** complete calls match separate native Linux |

`btf_ctx_arg_idx` and `trace_probe_compare_arg_type` pass their independent
body checks. Their complete loads still reject loops in
`btf_type_skip_modifiers` and `strcmp`, respectively. `hash`, `htab_map_hash`
and `trace_probe_match_command_args` stop before instruction analysis, with
zero processed instructions and no terminal diagnostic. Their verbose logs
reach nested callback depth seven. Callback depth is an observed candidate
cause, not a diagnosed verifier error or an admission claim.

Raw: `results/u-step-packets-20261014/`. [2,108-row extract](data.csv) includes
all 42 completed paired loads, named-body readback, 15 host controls and every
native comparison. The group also includes the ten recovered bitmap scans,
`parameqn` and five V controls; all sixteen retain complete admission.

The generic rule is in `prefix_local_storage.h`. A static scalar scratch
array can stay on the step's stack when every cell is initialized between a
full-object lifetime start and one direct call, and the lifetime ends in the
same basic block. Every caller use is checked. The callee must have the exact
readonly/nocapture interface and a real non-interposable body; its argument
can only feed bounded constant-offset integer reads and a NULL comparison.
Address observation, capture, writes, volatile/atomic reads, incomplete or
overlapping initialization, opaque calls and lifetimes crossing a block
boundary refuse. The 32-cell storage selection limit leaves larger objects
unchanged; it never limits source work.

The existing loop-cut rule places the fixed allocation at the physical entry
so it dominates every resumed path. It retains initialization, the original
call and both lifetime operations in their original block. No scratch value
or address crosses a cut. Source effects and complete loop counts are
unchanged. Ordinary source locals still need the existing prefix-object or
persistent-state proof. No pointer capability, field nullability, ownership,
kernel rule, KOperation or verifier budget changes.

Both compiler arms use one committed source snapshot,
`dc73a3b928b1dbac078d765ae7e061b3c6dc1740`, with only these three header
changes in the candidate. WK `221458Z` supplies the matching prepared source,
other frozen compiler stages, real callees and BTF. Six of 21 objects change:
the five regressions and the already-admitted battery-table caller. All 21
authority tables remain byte-identical. LLVM is 18.1.3; KVM uses four CPUs and
1 GiB, unchanged L1 image SHA256
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`.
Original kernel entries are loaded for verification and never executed.

The representative C loop calls a seven-scalar helper and records every
call, its accumulated value, a prefix effect and adjacent words. The physical
argument array is introduced by the real scalar-argument pass before loop
lowering. Before rejects at the unchanged instruction limit and executes
zero cases. After completes all 2,048 cases, including 8,193 and 16,384 source
iterations, matching a separate native Linux KVM guest, image
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
The 15 host controls include actual cut/dominance verification and address,
initialization, extent, effect and lifetime counterexamples. The existing
callback suite retains 108 ordinary and two NULL matches, four nested-effect
matches, 256 branching-effect matches and its refusal controls.

Earlier comparisons mixed old frozen headers with current committed headers;
they are retained in `initial-layout-comparison/` and
`mixed-header-comparison/` and provide no causal credit. An unnecessary new
diagnostic field in the shared C++ plan was also removed before final builds.
The final snapshot preserves its layout. Initial fixture loads reject a
nullable argument; the final fixture contains its own source NULL check,
applied identically to both arms and the native run. Earlier fixture receipts
remain in separate raw folders. Source archives, commands and receipts are
compressed; no raw result is deleted here.

Containing WK acceptance remains pending. The allocator closures still stop
on nullable metadata arithmetic: `pcpu_next_md_free_region` at 63/60
processed, and the real callee in `pcpu_chunk_refresh_hint` at 682/877,432.
Annotations added: zero; U total: one.
