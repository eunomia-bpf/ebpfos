# Unified BusyBox rounds and compiler checkpoints

## 03e2677bdb19

**End-to-end running: not yet measured.** Compiler checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| link | LLVM ERROR: indirect fault entry must return integer status (220) | 220 |
| codegen | LLVM ERROR: Not supported instr: <MCInst 26> (162); error: couldn't allocate output register for constraint '{cx}' at line 5089044 (8); error: couldn't allocate output register for constraint '{@cce}' at line 2148234315 (2); … | 201 |
| entry | native_btf_function_count_0 (11); native_argument_count (8); native_parameter_type (1); … | 22 |
| Pending build | No compiler outcome yet | 588 |

Compiler checkpoint `03e2677bdb19`; raw `results/m2-unified-checkpoint-20261005/report`. No completed KVM BusyBox oracle; admission and execution are unmeasured.
Full classes and per-function outcomes: `results/m2-unified-checkpoint-20261005/report/summary.json`, `results/m2-unified-checkpoint-20261005/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

## ce362c672ea3

**End-to-end running: not yet measured.** Compiler checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| link | LLVM ERROR: indirect fault entry must return integer status (524) | 524 |
| codegen | LLVM ERROR: Not supported instr: <MCInst 26> (386); error: couldn't allocate output register for constraint '{cx}' at line 5089044 (11); error: couldn't allocate output register for constraint '{ax}' at line 2151299292 (3); … | 464 |
| entry | native_btf_function_count_0 (18); native_argument_count (16); native_parameter_type (4); … | 42 |
| Pending guest | Compiler candidate; no guest outcome | 1 |

Compiler checkpoint `ce362c672ea3`; raw `results/m2-unified-restoration-20261005/report`. No completed KVM BusyBox oracle; admission and execution are unmeasured.
Full classes and per-function outcomes: `results/m2-unified-restoration-20261005/report/summary.json`, `results/m2-unified-restoration-20261005/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

## Reporting update to ce362c672ea3

Same frozen full compiler table, regrouped into 22 classes from 72 raw diagnostics. No new compiler or execution gain.

**End-to-end running: not yet measured.** Compiler checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| link | LLVM ERROR: indirect fault entry must return integer status (524) | 524 |
| codegen | LLVM ERROR: Not supported instr: <MCInst 26> (386); call_argument_limit (27); register_constraint_output:{cx} (13); … | 464 |
| entry | native_btf_function_count_0 (18); native_argument_count (16); native_parameter_type (4); … | 42 |
| Pending guest | Compiler candidate; no guest outcome | 1 |

Compiler checkpoint `ce362c672ea3`; raw `results/m2-unified-followup-20261005/report`. No completed KVM BusyBox oracle; admission and execution are unmeasured.
Full classes and per-function outcomes: `results/m2-unified-followup-20261005/report/summary.json`, `results/m2-unified-followup-20261005/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

## Restoration reporting update to ce362c672ea3

Same frozen compiler table; restored-path flags now accompany every report. No new compiler or execution result.

**End-to-end running: not yet measured.** Compiler checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| link | LLVM ERROR: indirect fault entry must return integer status (524) | 524 |
| codegen | LLVM ERROR: Not supported instr: <MCInst 26> (386); call_argument_limit (27); register_constraint_output:{cx} (13); … | 464 |
| entry | native_btf_function_count_0 (18); native_argument_count (16); native_parameter_type (4); … | 42 |
| Pending guest | Compiler candidate; no guest outcome | 1 |

Compiler checkpoint `ce362c672ea3`; raw `results/m2-unified-next-20261005/report`. No completed KVM BusyBox oracle; admission and execution are unmeasured.

**Python restoration flag:** 82/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-next-20261005/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-unified-next-20261005/report/summary.json`, `results/m2-unified-next-20261005/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

## 876825d79f0f

**End-to-end running: not yet measured.** Compiler checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| codegen | LLVM ERROR: Not supported instr: <MCInst 26> (840); call_argument_limit (36); bpf_stack_limit (17); … | 986 |
| entry | native_btf_function_count_0 (18); native_argument_count (16); native_parameter_type (4); … | 42 |
| lower | LLVM ERROR: Broken module found, compilation aborted! (2) | 2 |
| Pending guest | Compiler candidate; no guest outcome | 1 |

Compiler checkpoint `876825d79f0f`; raw `results/m2-unified-current-20261005/report`. No completed KVM BusyBox oracle; admission and execution are unmeasured.

Compared with `results/m2-unified-next-20261005/report`: compiler candidates 1 → 1; running not comparable; execution unmeasured in at least one report. Changed first outcomes 524; raw `results/m2-unified-current-20261005/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-current-20261005/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-unified-current-20261005/report/summary.json`, `results/m2-unified-current-20261005/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

## 6310802d821b

**End-to-end running: not yet measured.** Compiler checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| codegen | LLVM ERROR: Not supported instr: <MCInst 26> (832); call_argument_limit (25); unsupported_builtin:memcpy (17); … | 988 |
| entry | native_btf_function_count_0 (18); native_argument_count (16); native_parameter_type (4); … | 42 |
| Pending guest | Compiler candidate; no guest outcome | 1 |

Compiler checkpoint `6310802d821b`; raw `results/m2-unified-round-next-20261005/i-entry-preserved/report`. No completed KVM BusyBox oracle; admission and execution are unmeasured.

Compared with `results/m2-unified-current-20261005/report`: compiler candidates 1 → 1 (gained 0, lost 0); running not comparable; execution unmeasured in at least one report. Changed first outcomes 28; raw `results/m2-unified-round-next-20261005/i-entry-preserved/report/changes.tsv`.

**Python restoration flag:** 82/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-round-next-20261005/i-entry-preserved/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-unified-round-next-20261005/i-entry-preserved/report/summary.json`, `results/m2-unified-round-next-20261005/i-entry-preserved/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

## 6310802d821b

**End-to-end running: not yet measured.** Compiler checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| link | LLVM ERROR: indirect fault entry must return integer status (523) | 523 |
| codegen | call_argument_limit (28); <inline asm>:1:2: error: invalid register/token name (16); register_constraint_output:{cx} (14); … | 95 |
| entry | native_btf_function_count_0 (18); native_argument_count (16); native_parameter_type (4); … | 42 |
| lower | LLVM ERROR: Broken module found, compilation aborted! (2) | 2 |
| Pending guest | Compiler candidate; no guest outcome | 369 |

Compiler checkpoint `6310802d821b`; raw `results/m2-unified-round-next-20261005/r-fentry/report`. No completed KVM BusyBox oracle; admission and execution are unmeasured.

Compared with `results/m2-unified-next-20261005/report`: compiler candidates 1 → 369 (gained 368, lost 0); running not comparable; execution unmeasured in at least one report. Changed first outcomes 394; raw `results/m2-unified-round-next-20261005/r-fentry/report/changes.tsv`.

**Python restoration flag:** 82/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-round-next-20261005/r-fentry/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-unified-round-next-20261005/r-fentry/report/summary.json`, `results/m2-unified-round-next-20261005/r-fentry/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

## 20556063ed76 — incomplete combined checkpoint

The producer was still running when this snapshot was frozen. It is not
a complete full-set result and does not replace the completed 369-object
comparison in STATUS.md. The launched orchestration snapshot predates the
new final `entry_abi` stage; reporting now accepts that stage.

**End-to-end running: not yet measured.** Compiler checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| codegen | unsupported_builtin:memset (5); error: invalid operand in inline asm: 'shrl $$12,${0:k} (4); LLVM ERROR: unimplemented opcode: 22 (3); … | 27 |
| entry | native_btf_function_count_0 (4); native_argument_count (3); native_parameter_type (1); … | 9 |
| Pending build | No compiler outcome yet | 930 |
| Pending guest | Compiler candidate; no guest outcome | 65 |

Compiler checkpoint `20556063ed76`; raw `results/m2-unified-combined-20261005/combined-partial/report`. No completed KVM BusyBox oracle; admission and execution are unmeasured.

Compared with `results/m2-unified-round-next-20261005/r-fentry/report`: compiler candidates incomplete; running not comparable; execution unmeasured in at least one report. Changed known first outcomes 60; roots pending comparison 930; raw `results/m2-unified-combined-20261005/combined-partial/report/changes.tsv`.

**Python restoration flag:** 82/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-combined-20261005/combined-partial/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-unified-combined-20261005/combined-partial/report/summary.json`, `results/m2-unified-combined-20261005/combined-partial/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

Reporting correction: pending build roots in either arm are excluded from
first-outcome movement. The frozen comparison therefore reports 60 known
changes across 101 completed roots, rather than 990 changes including the
930 unknown roots. All 1,031 canonical rows remain in end-to-end.tsv; both
compiler totals and running deltas stay unknown for this partial comparison.
18 host reporting tests pass; raw `results/m2-unified-combined-20261005/report-tests.log`.

## 3064b589e095

**End-to-end running: not yet measured.** Compiler checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| codegen | <inline asm>:1:2: error: invalid register/token name (38); call_argument_limit (29); native_entry_stack_arguments (23); … | 209 |
| entry | native_btf_function_count_0 (18); native_argument_count (16); native_parameter_type (4); … | 42 |
| lower | LLVM ERROR: Broken module found, compilation aborted! (2) | 2 |
| Pending guest | Compiler candidate; no guest outcome | 778 |

Compiler checkpoint `3064b589e095`; raw `results/m2-unified-removal-followup-20261005/r-preserved/report`. No completed KVM BusyBox oracle; admission and execution are unmeasured.

Compared with `results/m2-unified-round-next-20261005/r-fentry/report`: compiler candidates 369 → 778 (gained 416, lost 7); running not comparable; execution unmeasured in at least one report. Changed known first outcomes 542; roots pending comparison 0; raw `results/m2-unified-removal-followup-20261005/r-preserved/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-removal-followup-20261005/r-preserved/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-unified-removal-followup-20261005/r-preserved/report/summary.json`, `results/m2-unified-removal-followup-20261005/r-preserved/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

Compiler recipe for the completed combined arm: `20556063`, frozen in
`results/m2-unified-removal-followup-20261005/r-preserved/compiler-revision.txt`
and `compiler-config.json`. The reporting snapshot revision above is not
a claim that later P/U landings were included. Every comparison consumes
recorded tables; no removed generator is restored, copied or invoked.

Seven former compiler candidates are lost at native entry codegen:

| Function | First failure |
| --- | --- |
| `__filename_parentat` | Native entry stack arguments unsupported |
| `__get_user_pages` | Native entry stack arguments unsupported |
| `__zone_watermark_ok` | Native entry stack arguments unsupported |
| `do_splice_direct_actor` | Native entry stack arguments unsupported |
| `do_vmi_align_munmap` | Native entry stack arguments unsupported |
| `free_frozen_page_commit` | Native entry stack arguments unsupported |
| `timestamp_truncate` | Native entry aggregate return unsupported |

The full backend residue has 23 stack-argument and four aggregate-return
entry failures. The reporter now groups these diagnostics without changing
the retained raw signatures or removing losses. All 778 emitted objects
remain pending guest checks. Actual admission, running, exercised functions,
compiled-call share and divergence remain unmeasured.

19 host reporting tests pass; raw
`results/m2-unified-removal-followup-20261005/report-tests.log`.
Comparison assertions: `results/m2-unified-removal-followup-20261005/comparison.log`.

## a7184ead9666

**End-to-end running: not yet measured.** Compiler checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| codegen | <inline asm>:1:2: error: invalid register/token name (38); call_argument_limit (29); native_entry_stack_arguments (23); … | 209 |
| entry | native_btf_function_count_0 (18); native_argument_count (16); native_parameter_type (4); … | 42 |
| lower | LLVM ERROR: Broken module found, compilation aborted! (2) | 2 |
| Pending guest | Compiler candidate; no guest outcome | 778 |

Compiler checkpoint `a7184ead9666`; raw `results/m2-unified-loop-followup-20261005/i-combined/report`. No completed KVM BusyBox oracle; admission and execution are unmeasured.

Compared with `results/m2-unified-removal-followup-20261005/r-preserved/report`: compiler candidates 778 → 778 (gained 0, lost 0); running not comparable; execution unmeasured in at least one report. Changed known first outcomes 0; roots pending comparison 0; raw `results/m2-unified-loop-followup-20261005/i-combined/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-loop-followup-20261005/i-combined/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-unified-loop-followup-20261005/i-combined/report/summary.json`, `results/m2-unified-loop-followup-20261005/i-combined/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

This completed I arm is a replication of the R combined result, not a
measurement of the later P/U changes. All 1,031 canonical rows have known
compiler outcomes; there are zero candidate gains/losses and zero changed
normalized first outcomes. No guest runner was configured. Comparison
assertions: `results/m2-unified-loop-followup-20261005/comparison.log`.

## 249018edc513

**End-to-end running: not yet measured.** Compiler checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| codegen | <inline asm>:1:2: error: invalid register/token name (38); call_argument_limit (30); native_entry_stack_arguments (23); … | 209 |
| entry | native_btf_function_count_0 (18); native_argument_count (16); native_parameter_type (4); … | 42 |
| lower | LLVM ERROR: Broken module found, compilation aborted! (4) | 4 |
| Pending guest | Compiler candidate; no guest outcome | 776 |

Compiler checkpoint `249018edc513`; raw `results/m2-unified-numeric-loops-20261005/p-loops/report`. No completed KVM BusyBox oracle; admission and execution are unmeasured.

Compared with `results/m2-unified-loop-followup-20261005/i-combined/report`: compiler candidates 778 → 776 (gained 0, lost 2); running not comparable; execution unmeasured in at least one report. Changed known first outcomes 3; roots pending comparison 0; raw `results/m2-unified-numeric-loops-20261005/p-loops/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-numeric-loops-20261005/p-loops/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-unified-numeric-loops-20261005/p-loops/report/summary.json`, `results/m2-unified-numeric-loops-20261005/p-loops/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

Paired P arm: the R combined compiler inputs are frozen and numeric loop
passes run after MC lowering, before indirect dispatch. No later fixes or
slot-bridge/import/MC landings are included. Large IR/objects stay in the
reused producer work directory; small recipe files are frozen at
`results/m2-unified-numeric-loops-20261005/p-loops/`.

Lost compiler candidates: `folio_batch_move_lru` and `folios_put_refs`.
Their loop lowering diagnostics report PHI nodes without an entry for each
predecessor after the iterator rewrite. The raw failures remain in
`results/p-unified-loops-20261005/11113-4.log` and `11107-4.log`.
The third changed outcome is `vfs_parse_fs_param`: codegen stack limit to
call argument limit, with no emitted object in either arm.

Comparison rows now label the pre-guest candidate phase `pending_load`
rather than `load`; this separates unknown guest outcomes from actual stock
load failures. It changes no candidate or running count.
19 host reporting tests pass, with the pending/failed distinction covered:
`results/m2-unified-numeric-loops-20261005/report-tests.log`.
Full-table assertions: `results/m2-unified-numeric-loops-20261005/comparison.log`.

## 0bd89b747730

**End-to-end running: not yet measured.** Compiler checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| slot | slot_argument_not_scalar (669); slot_result_not_u32_or_void (224); slot_native_argument_count (2); … | 896 |
| entry | native_btf_function_count_0 (18); native_argument_count (16); native_parameter_type (4); … | 42 |
| codegen | <inline asm>:1:2: error: invalid register/token name (17); call_argument_limit (5); register_constraint_output:{rsp} (3); … | 32 |
| lower | LLVM ERROR: Broken module found, compilation aborted! (1) | 1 |
| Pending guest | Compiler candidate; no guest outcome | 60 |

Compiler checkpoint `0bd89b747730`; raw `results/m2-unified-slot-form-20261005/i-scalar-slot/report`. No completed KVM BusyBox oracle; admission and execution are unmeasured.

Compared with `results/m2-unified-numeric-loops-20261005/p-loops/report`: compiler candidates 776 → 60 (gained 0, lost 716); running not comparable; execution unmeasured in at least one report. Changed known first outcomes 896; roots pending comparison 0; raw `results/m2-unified-slot-form-20261005/i-scalar-slot/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-slot-form-20261005/i-scalar-slot/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-unified-slot-form-20261005/i-scalar-slot/report/summary.json`, `results/m2-unified-slot-form-20261005/i-scalar-slot/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

This round changes the entry interface from native LLVM exports to the
scalar context/u32 slot form. It covers every canonical root but explicitly
rejects unsupported signatures. The 776 → 60 transition is a profile change,
not an isolated compiler-rule regression or a reduction of measured running
functions. Raw recipe: `results/m2-unified-slot-form-20261005/i-scalar-slot/RECIPE.md`.

The largest slot failures are 669 non-scalar/pointer arguments, 224 results
outside u32/void, two native argument counts and one BTF result type.
The recipe uses the older native validator and predates R's slot-specific
final export validator and P numeric-loop integration. All 60 emitted
objects remain pending those integration steps and real guest outcomes.
No guest, admission, running count or divergence is inferred.

20 host reporting tests pass, including retention of the real slot stage
and grouping by diagnostic code across different roots. Raw:
`results/m2-unified-slot-form-20261005/report-tests.log`.
Full-table assertions: `results/m2-unified-slot-form-20261005/comparison.log`.

## fc320532ced5

**End-to-end running: not yet measured.** Compiler checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| entry | slot_argument_not_scalar (669); slot_result_not_u32_or_void (224); native_btf_function_count_0 (18); … | 938 |
| codegen | <inline asm>:1:2: error: invalid register/token name (17); call_argument_limit (5); register_constraint_output:{rsp} (3); … | 32 |
| lower | LLVM ERROR: Broken module found, compilation aborted! (1) | 1 |
| Pending guest | Compiler candidate; no guest outcome | 60 |

Compiler checkpoint `fc320532ced5`; raw `results/m2-unified-validated-slot-20261005/r-slot/report`. No completed KVM BusyBox oracle; admission and execution are unmeasured.

Compared with `results/m2-unified-slot-form-20261005/i-scalar-slot/report`: compiler candidates 60 → 60 (gained 0, lost 0); running not comparable; execution unmeasured in at least one report. Changed known first outcomes 896; roots pending comparison 0; raw `results/m2-unified-validated-slot-20261005/r-slot/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-validated-slot-20261005/r-slot/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-unified-validated-slot-20261005/r-slot/report/summary.json`, `results/m2-unified-validated-slot-20261005/r-slot/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.


The integrated R scalar-slot recipe uses the actual final context-export
validator and numeric-loop pass. Compiler source revision is
`35d8dc9d09c5258a56f54e181cfab8de4fd71db6`; the reporting snapshot above is
separate. The count stays **60 → 60, zero gained / zero lost**. All 896 changed
first outcomes are `slot` → `entry` stage labels with identical diagnostic
classes. This records where the integrated driver performs conversion, not
an interface improvement or an execution gain.
Raw recipe and assertions: `results/m2-unified-validated-slot-20261005/r-slot/RECIPE.md`
and `results/m2-unified-validated-slot-20261005/comparison.log`.

### Repaired native-entry comparison (diagnostic only)

**End-to-end running: not yet measured.** Compiler checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| codegen | <inline asm>:1:2: error: invalid register/token name (38); call_argument_limit (29); native_entry_stack_arguments (23); … | 208 |
| entry | native_btf_function_count_0 (18); native_argument_count (16); native_parameter_type (4); … | 42 |
| lower | LLVM ERROR: Broken module found, compilation aborted! (2) | 2 |
| Pending guest | Compiler candidate; no guest outcome | 779 |

Compiler checkpoint `fc320532ced5`; raw `results/m2-unified-validated-slot-20261005/p-native-fixed/report`. No completed KVM BusyBox oracle; admission and execution are unmeasured.

Compared with `results/m2-unified-numeric-loops-20261005/p-loops/report`: compiler candidates 776 → 779 (gained 3, lost 0); running not comparable; execution unmeasured in at least one report. Changed known first outcomes 4; roots pending comparison 0; raw `results/m2-unified-validated-slot-20261005/p-native-fixed/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-validated-slot-20261005/p-native-fixed/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-unified-validated-slot-20261005/p-native-fixed/report/summary.json`, `results/m2-unified-validated-slot-20261005/p-native-fixed/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

The repaired P native-entry arm emits **779** objects, **three gained / zero
lost** against its previous 776-object numeric-loop arm: `cputime_adjust`,
`folio_batch_move_lru` and `folios_put_refs`. `vfs_parse_fs_param` changes
first backend failure from call argument limit to stack limit and still
emits no object. The producer's recipe names `loops-lcssa.so` and
`lifter-div-slot.so`; it does not provide one immutable compiler revision.
That limitation is retained, rather than attributing this combined result
to the reporting HEAD. The full 1,031-root table is frozen in
`results/m2-unified-validated-slot-20261005/p-native-fixed/`.

This native LLVM entry arm is a host diagnostic, not the context/u32 entry
accepted by the runtime. It supplies no admission or running count and does
not replace the slot-form canonical headline. No images, IR or removed
Python generators were copied for either comparison.
## fc320532ced5

**End-to-end running: not yet measured.** Compiler checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| extract | unavailable_native_import (843) | 843 |
| entry | slot_argument_not_scalar (126); slot_result_not_u32_or_void (26); native_btf_function_count_0 (7); … | 168 |
| codegen | <inline asm>:1:2: error: invalid register/token name (3); register_constraint_output:{rsp} (3) | 6 |
| lower | LLVM ERROR: Broken module found, compilation aborted! (1) | 1 |
| Pending guest | Compiler candidate; no guest outcome | 13 |

Compiler checkpoint `fc320532ced5`; raw `results/m2-unified-validated-slot-20261005/current-slot/report`. No completed KVM BusyBox oracle; admission and execution are unmeasured.

Compared with `results/m2-unified-validated-slot-20261005/r-slot/report`: compiler candidates 60 → 13 (gained 0, lost 47); running not comparable; execution unmeasured in at least one report. Changed known first outcomes 844; roots pending comparison 0; raw `results/m2-unified-validated-slot-20261005/current-slot/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-validated-slot-20261005/current-slot/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-unified-validated-slot-20261005/current-slot/report/summary.json`, `results/m2-unified-validated-slot-20261005/current-slot/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.


This rerun pins compiler/plugin/cut-authority source to `fc320532`, including
shared MC control-register bindings and the authoritative RAW_TRACEPOINT
native import cut. It covers all 1,031 matching-image roots. Python invokes
C++ passes only; the shared orchestration difference and full JSON recipe
are retained in `results/m2-unified-validated-slot-20261005/current-slot/`.
No images or IR were duplicated into results; one M2 work directory remains
under `.build/m2-unified/`. Later U `e56bbea8`/`de54d32a`, S `1a764eed` and
P `d3a07292` landings are outside this compiler-source snapshot.

The earlier slot recipe had no generated cut authority configured. The new
cut reports **5,612 import symbols / zero typed registrations**; the most
common authority statuses are mutable-pointer effects 2,621, unsupported
return 2,096, pointer-result lifetime 415, program-type registration 277,
pointer size/type 135, wide ABI 34, foreign pointer 27 and unsupported
argument 7. These are import-symbol counts, not first-failure root counts.
The recipe's per-function result is **843 extraction / 168 entry / six
backend / one lowering / 13 candidates**. Admission and running remain null.

Against R's previous 60-object slot recipe, **zero gained / 47 lost**:
46 now stop at authoritative extraction, while `kernel_fpu_end` stops at
`register_constraint_output:{rsp}`. The total changed first outcomes are
844: 843 extraction and one backend. This is a combined recipe transition,
not an isolated opcode gain or an execution regression. The initial
one-off assertion assumed all losses were extraction; it was corrected to
46 extraction / one backend. The reporter's published counts were correct.
Full-table assertions and retained correction are in the raw round directory.

| First unavailable callee | Canonical roots blocked | Form class |
| --- | ---: | --- |
| arch_bpf_timed_may_goto | 808 | unavailable_native_import |
| write_ibpb | 31 | unavailable_native_import |
| asm_load_gs_index | 2 | unavailable_native_import |
| blake2s_compress_avx512 | 2 | unavailable_native_import |

Each root occurs once in this table, joined by the canonical inventory ID
to the C++ cut's recorded `unavailable_native_import` binding. These are the
first unavailable callees reported during extraction, not proof that the
root directly calls that symbol. Denied native cuts can retain a much larger
transitive closure. Raw: `first-unavailable-hubs.tsv`, `cut-bindings.tsv`,
`cut-functions.tsv` and `native-authority.tsv` in the current slot raw path.
The hub sum is exactly 843. The next measurement needs the newer void-import
classification; this snapshot includes its older `unsupported_return` form.

All four round filesystem snapshots find **0/82** removed Python paths.
No removed generator was restored, copied or invoked, including comparisons.
No matching native bridge image or canonical four-vCPU KVM BusyBox command
is configured; the 13 emitted objects do not establish acceptance or running.
## 1b27a3d00433

**End-to-end running: not yet measured.** Compiler checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| extract | unavailable_native_import (843) | 843 |
| entry | slot_argument_not_scalar (126); slot_result_not_u32_or_void (26); native_btf_function_count_0 (7); … | 168 |
| codegen | <inline asm>:1:2: error: invalid register/token name (3); register_constraint_output:{rsp} (3) | 6 |
| lower | LLVM ERROR: Broken module found, compilation aborted! (1) | 1 |
| Pending guest | Compiler candidate; no guest outcome | 13 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| arch_bpf_timed_may_goto | 808 | unavailable_native_import |
| write_ibpb | 31 | unavailable_native_import |
| asm_load_gs_index | 2 | unavailable_native_import |
| blake2s_compress_avx512 | 2 | unavailable_native_import |

Unavailable-import hubs can overlap and lie in transitive closures; full table `results/m2-unified-post-authority-20261005/report/import-hubs.tsv`.

Compiler checkpoint `1b27a3d00433`; raw `results/m2-unified-post-authority-20261005/report`. No completed KVM BusyBox oracle; admission and execution are unmeasured.

Compared with `results/m2-unified-validated-slot-20261005/current-slot/report`: compiler candidates 13 → 13 (gained 0, lost 0); running not comparable; execution unmeasured in at least one report. Changed known first outcomes 0; roots pending comparison 0; raw `results/m2-unified-post-authority-20261005/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-post-authority-20261005/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-unified-post-authority-20261005/report/summary.json`, `results/m2-unified-post-authority-20261005/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.


All 1,031 canonical roots were rebuilt at C++ source revision `1b27a3d0`,
including U void-import classification, I emitted BTF parameter names and
P INVLPG/loop integration. The current slot recipe's orchestration-only
working difference is retained separately. Later `aa84791d`, `15cd3010` and
`d4f47877` landings are outside this compiler-source snapshot.

**13 → 13 compiler objects, zero gains / zero losses / zero changed first
outcomes.** The full-stage split is 843 extraction, 168 entry, six backend,
one lowering and 13 pending guest. Admission, canonical running, compiled
call share and their changes remain unmeasured, not zero.
Raw recipe, compiler versions, outcomes and assertions are under
`results/m2-unified-post-authority-20261005/`.

The reporter now joins C++ `functions.tsv` and `bindings.tsv` itself and
writes `import-hubs.tsv`. It filters to canonical roots whose first failure
is unavailable-native-import extraction, counts distinct roots rather than
sites, and permits overlapping transitive closures. The 21 host reporting
tests include duplicated sites, overlapping hubs, other cohorts and retained
denied definitions. It reproduces the previous 808/31/2/2 hub table exactly;
these hub counts and the first failure classes are unchanged in this rerun.
Raw tests/control: `report-tests.log` and `hub-control.log` in the round path.

The authority classification changes among the same 5,612 import symbols:
`unsupported_return` 2,096 → 13, `mutable_pointer_needs_effect` 2,621 → 4,550,
and new `void_return_needs_effect` 131. These are import-symbol statuses,
not first-failure root counts. The raw hook still has zero typed
registrations; diagnosis improved without an availability or execution gain.
Full statuses: `authority-classes.json` and `native-authority.tsv`.

I's separately scoped compiler-native PELT KVM result (`6006faf0`) has one
admitted, composed and exercised function, 12,000 bounded comparisons with
zero mismatches, 44 ordinary compiled calls and zero fallbacks in its
BusyBox DD/checksum window, and equal output after clearing the binding.
Its source is the actual frozen-cohort provider. This is neither a rebuilt
M2 provider nor the canonical all-accepted-functions workload round.
The producer explicitly leaves `cohort_running` null. Its 44-call window
cannot use the canonical 109,968-call trace as a denominator. The summary
and scope are retained at `supporting-i-slot/`; the full raw guest remains
`results/i-entry-bridge-20261005/slot-kvm/console.log`. No canonical headline
or call-share gain is inferred from that separately selected workload.

Both current filesystem snapshots find 0/82 removed Python paths present.
No removed generator is restored, copied or called, including comparisons.
M2 keeps one compiler/work directory, and no image or linked IR in results.
The next canonical execution round still needs matching native Kbuild
bridges and all accepted providers loaded/published together in one KVM guest.
## b41c913a1cb7

**End-to-end running: not yet measured.** Compiler checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| extract | unavailable_native_import (843) | 843 |
| entry | slot_argument_not_scalar (126); slot_result_not_u32_or_void (26); native_btf_function_count_0 (7); … | 168 |
| codegen | <inline asm>:1:2: error: invalid register/token name (3); register_constraint_output:{rsp} (3) | 6 |
| lower | LLVM ERROR: Broken module found, compilation aborted! (1) | 1 |
| Pending guest | Compiler candidate; no guest outcome | 13 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| arch_bpf_timed_may_goto | 808 | unavailable_native_import |
| write_ibpb | 31 | unavailable_native_import |
| asm_load_gs_index | 2 | unavailable_native_import |
| blake2s_compress_avx512 | 2 | unavailable_native_import |

Unavailable-import hubs can overlap and lie in transitive closures; full table `results/m2-unified-mc-round-20261005/report/import-hubs.tsv`.

Compiler checkpoint `b41c913a1cb7`; raw `results/m2-unified-mc-round-20261005/report`. No completed KVM BusyBox oracle; admission and execution are unmeasured.

Compared with `results/m2-unified-post-authority-20261005/report`: compiler candidates 13 → 13 (gained 0, lost 0); running not comparable; execution unmeasured in at least one report. Changed known first outcomes 0; roots pending comparison 0; raw `results/m2-unified-mc-round-20261005/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-mc-round-20261005/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-unified-mc-round-20261005/report/summary.json`, `results/m2-unified-mc-round-20261005/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.


Full canonical rerun at C++ source `b41c913a`: **13 → 13 objects, zero gained /
zero lost / zero changed first outcomes**. Stage totals and all four hub
counts are unchanged. Balanced RFLAGS (`d4f47877`) and RDSEED (`fd02ba17`)
are in this source snapshot but move no first failure in the authoritative
scalar-slot recipe. The remaining backend stops are three `{rsp}` constraints
and three invalid register/token forms; the same invalid-PHI lowering remains.

The runtime preparation default changed to a native ABI compiler diagnostic.
This measurement explicitly requests scalar slot form and RAW_TRACEPOINT
import authority. Native diagnostic objects are not promoted to L1 context
programs, admission or the running headline. V's type-recovery pass is still
optional and absent from this recipe, so its effect is not claimed here.
The later section selection, callback, CR3, source-BTF and runtime handoff
landings are outside this snapshot; `f2e5abd4` now provides pre-entry steps
and program-entry reports for the next integration round.

U's active callback extraction referenced `.build/m2-unified/compiler`.
M2 left those plugins unchanged and used `compiler-mc` for this snapshot,
while reusing its single IR/object work directory. This avoids changing an
active comparison's compiler inputs. No image or large IR enters results.

Initial and final restoration snapshots find **0/82** deleted paths present.
No deleted generator is restored, copied or invoked. The current scripts
launch C++/LLVM and consume their reports; the inspected program-report
handoff adds JSON metadata, not Python code production. Raw recipe, compiler
versions, complete tables and assertions: `results/m2-unified-mc-round-20261005/`.
Stock admission, canonical composed count and execution delta remain null;
matching all-function native bridges and the guest command are not configured.

## 2026-10-05: completed callback-cut comparison

U's completed `results/u-callback-cut-20261005/final-build/` table was frozen
with its cut inventory, bindings and producer configuration under
`results/m2-unified-btf-callback-20261005/u-callback/`. The callback candidate
pass landed in `60259237`; this comparison consumes recorded tables only.
It contains all 1,031 canonical roots: **13 candidates, 843 extraction,
168 entry, six codegen and one lower failure**, identical to the preceding
M2 scalar recipe. The gained and lost candidate sets are empty; normalized
first outcomes are unchanged for all roots. No admission or execution is inferred.

The callee inventory changes: `arch_bpf_timed_may_goto` **808 → 0** and
`write_ibpb` **31 → 839**; `asm_load_gs_index` and
`blake2s_compress_avx512` remain two roots each. This exposes the next import
blocker without unblocking a root. Full table assertions and the hub join
are recorded in `u-callback/comparison.log` and `u-callback/report/`.

## 43b8d6082beb

**End-to-end running: not yet measured.** Compiler checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| extract | unavailable_native_import (843) | 843 |
| entry | slot_argument_not_scalar (126); slot_result_not_u32_or_void (26); native_btf_function_count_0 (7); … | 168 |
| codegen | register_constraint_output:{rsp} (4); <inline asm>:1:2: error: invalid register/token name (3) | 7 |
| Pending guest | Compiler candidate; no guest outcome | 13 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| write_ibpb | 839 | unavailable_native_import |
| asm_load_gs_index | 2 | unavailable_native_import |
| blake2s_compress_avx512 | 2 | unavailable_native_import |

Unavailable-import hubs can overlap and lie in transitive closures; full table `results/m2-unified-btf-callback-20261005/report/import-hubs.tsv`.

Compiler checkpoint `43b8d6082beb`; raw `results/m2-unified-btf-callback-20261005/report`. No completed KVM BusyBox oracle; admission and execution are unmeasured.

Compared with `results/m2-unified-mc-round-20261005/report`: compiler candidates 13 → 13 (gained 0, lost 0); running not comparable; execution unmeasured in at least one report. Changed known first outcomes 1; roots pending comparison 0; raw `results/m2-unified-btf-callback-20261005/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-btf-callback-20261005/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-unified-btf-callback-20261005/report/summary.json`, `results/m2-unified-btf-callback-20261005/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

## 5d4bf5c6edb3

**End-to-end running: not yet measured.** Compiler checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| extract | unavailable_native_import (843) | 843 |
| entry | slot_argument_not_scalar (126); slot_result_not_u32_or_void (26); native_btf_function_count_0 (7); … | 168 |
| codegen | register_constraint_output:{rsp} (4); <inline asm>:1:2: error: invalid register/token name (3) | 7 |
| Pending guest | Compiler candidate; no guest outcome | 13 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| write_ibpb | 839 | unavailable_native_import |
| asm_load_gs_index | 2 | unavailable_native_import |
| blake2s_compress_avx512 | 2 | unavailable_native_import |

Unavailable-import hubs can overlap and lie in transitive closures; full table `results/m2-unified-btf-callback-20261005/p-loops/report/import-hubs.tsv`.

Compiler checkpoint `5d4bf5c6edb3`; raw `results/m2-unified-btf-callback-20261005/p-loops/report`. No completed KVM BusyBox oracle; admission and execution are unmeasured.

Compared with `results/m2-unified-btf-callback-20261005/report`: compiler candidates 13 → 13 (gained 0, lost 0); running not comparable; execution unmeasured in at least one report. Changed known first outcomes 0; roots pending comparison 0; raw `results/m2-unified-btf-callback-20261005/p-loops/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-btf-callback-20261005/p-loops/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-unified-btf-callback-20261005/p-loops/report/summary.json`, `results/m2-unified-btf-callback-20261005/p-loops/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.


### Recipe and scope for these two rounds

The first full extraction/build uses committed C++ and orchestration source
`43b8d608`, explicitly selects the scalar RAW_TRACEPOINT slot entry, and runs
V's matching-BTF recovery before entry and after dispatch. Compiler versions,
configuration, cut records, 13 candidate objects and comparison assertions are
under `results/m2-unified-btf-callback-20261005/`. Relative to `b41c913a`,
`fpu_flush_thread` moves from a broken-PHI lowering failure to a `{rsp}`
codegen failure. The candidate set is unchanged. The combined recipe includes
new section/callback/machine and BTF changes; this is not an isolated BTF effect.

The second full build reuses that extraction and changes only the loop pass
and its header to `5d4bf5c6`. All other passes remain at `43b8d608`.
It again has all 1,031 roots, 13 candidates and identical first outcomes.
There is no count gain from this P update on the current scalar recipe.
The C++ program-entry reports survive for exactly the 13 emitted objects
in both arms. The 4,880 native authority rows contain zero registered typed
imports for this program type; they are compiler authority diagnostics,
not a verifier rejection count.

The actual guest handoff fails before execution with
`direct-entry guest runner not configured`; raw `guest-unavailable.log`.
Admission, running, exercised calls, output equality and execution deltas
remain unmeasured. I's generalized typed-export/native-binding landing
`7e2fd63b` occurred while these runs were active; its full build is still in
progress and its documented L1 lease API is pending. It is not included in
these scalar recipes and is the next measurement input.
## 17c6aa9a4af1

**End-to-end running: not yet measured.** Stock-load checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| extract | unavailable_native_import (843) | 843 |
| entry | slot_argument_not_scalar (126); slot_result_not_u32_or_void (26); native_btf_function_count_0 (7); … | 168 |
| codegen | register_constraint_output:{rsp} (4); <inline asm>:1:2: error: invalid register/token name (3) | 7 |
| load | native_readonly_access (4); native_kfunc_permission (2); missing_extern_btf (1) | 7 |
| Pending substitution | Stock loaded; not yet substituted | 6 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| write_ibpb | 839 | unavailable_native_import |
| asm_load_gs_index | 2 | unavailable_native_import |
| blake2s_compress_avx512 | 2 | unavailable_native_import |

Unavailable-import hubs can overlap and lie in transitive closures; full table `results/m2-unified-typed-measurement-20261005/report/import-hubs.tsv`.

Stock-load checkpoint `17c6aa9a4af1`; raw `results/m2-unified-typed-measurement-20261005/report`. No completed KVM BusyBox oracle. Stock loads measured; substitution and execution are unmeasured.

Compared with `results/m2-unified-typed-measurement-20261005/v-recorded/report`: compiler candidates 13 → 13 (gained 0, lost 0); running not comparable; execution unmeasured in at least one report. Changed known first outcomes 0; roots pending comparison 0; raw `results/m2-unified-typed-measurement-20261005/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-typed-measurement-20261005/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-unified-typed-measurement-20261005/report/summary.json`, `results/m2-unified-typed-measurement-20261005/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.


### Stock-load checkpoint support and actual matching-image run

The reporter now joins per-function stock verdicts to a unified compiler
build. An admitted object is pending substitution, never running; untested
objects remain pending load. It requires the completed four-vCPU guest
markers and rejects duplicate verdicts and loads of failed compiler roots.
Two new host regressions cover the missing-execution distinction, candidate
counts and incomplete/mixed evidence. All 23 reporter tests pass. Python
consumes TSV and logs only; no source/IR parser or producer is added.

All compiler passes in this fresh scalar build are at `17c6aa9a`, including
the retained license (`f0c2ba5e`) and CPUID catalog (`00ed18d9`). Committed
orchestration is at `52837c62`. It reuses the same canonical authoritative cut
from `43b8d608`; provider coverage is not enabled. All 1,031 first compiler
outcomes remain equal: 13 objects, 843 extract, 168 entry and seven codegen.
A real four-vCPU KVM guest loads those exact 13 objects with the unchanged
stock checker of the pinned canonical image (SHA-256
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`),
LLVM 18.1.3 and pinned libbpf `cc0b`. No component flag, object rewrite or
second provider compilation is used. All accepted objects are closed after
checking; they are not published or substituted.

The guest admits six and rejects seven: readonly memory four, native kfunc
permission two, missing extern BTF (`jiffies`) one. The recorded V final load
is frozen separately from its archive, without executing its scripts;
**13 → 13 compiled / 6 → 6 stock loaded**, zero changed first outcomes.
The V paired license fix already measured 5 → 6 admissions; this fresh run
replicates its final result and does not claim another gain.

The guest emits all 13 terminal results and its end marker. Poweroff does not
terminate this minimal guest; the monitor terminates only this QEMU afterwards.
Actual QEMU and harness statuses are zero and are preserved alongside
`shutdown-note.txt`. This is a completed load checkpoint, not a completed
BusyBox composition oracle. Raw byte-for-byte objects, both wire and decoded
logs, full-stage table and assertions are under
`results/m2-unified-typed-measurement-20261005/`; rootfs and initramfs remain
under `.build/m2-unified/stock17c`, and no image or IR is copied into results.
End-to-end running and its delta remain null; six objects await substitution.

I's completed generalized typed-export compiler table is also frozen under
`i-typed-export/`: 778 objects, 209 codegen, 42 entry and two lower failures,
identical first outcomes to its previous native baseline. This producer
recipe has no cut authority, so 778 versus this scalar recipe's 13 is not an
isolated entry-form comparison. There is no load or composition result for
those 778 objects. The committed cut authority rejects TRACING with exit 2
(`tracing-authority-status.json`); the documented L1 lease API is pending.
The native binding/authority integration must land before an all-accepted
canonical composition can be measured.
## 9c2be1e39124

**End-to-end running: not yet measured.** Stock-load checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| extract | unavailable_native_import (843) | 843 |
| entry | slot_argument_not_scalar (126); slot_result_not_u32_or_void (26); native_btf_function_count_0 (7); … | 168 |
| codegen | register_constraint_output:{rsp} (4); <inline asm>:1:2: error: invalid register/token name (3) | 7 |
| load | native_readonly_access (4); native_kfunc_permission (2); missing_extern_btf (1) | 7 |
| Pending substitution | Stock loaded; not yet substituted | 6 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| write_ibpb | 839 | unavailable_native_import |
| asm_load_gs_index | 2 | unavailable_native_import |
| blake2s_compress_avx512 | 2 | unavailable_native_import |

Unavailable-import hubs can overlap and lie in transitive closures; full table `results/m2-unified-iterator-timestamp-20261005/report/import-hubs.tsv`.

Stock-load checkpoint `9c2be1e39124`; raw `results/m2-unified-iterator-timestamp-20261005/report`. No completed KVM BusyBox oracle. Stock loads measured; substitution and execution are unmeasured.

Compared with `results/m2-unified-typed-measurement-20261005/report`: compiler candidates 13 → 13 (gained 0, lost 0); stock loads 6 → 6 (+0); running not comparable; execution unmeasured in at least one report. Changed known first outcomes 0; roots pending comparison 0; raw `results/m2-unified-iterator-timestamp-20261005/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-iterator-timestamp-20261005/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-unified-iterator-timestamp-20261005/report/summary.json`, `results/m2-unified-iterator-timestamp-20261005/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.


### Iterator/timestamp round and complete stock-load deltas

This full scalar recipe uses committed compiler and orchestration source
`9c2be1e3`, including numeric iterator changes `a6bdb3e6` / `232a16cd`
and timestamp catalog lowering `e5288d4b`. It reuses the same authoritative
cut from `43b8d608`; provider coverage is disabled, so no provider-cut gain
is attributed to this arm. All 1,031 compiler outcomes are unchanged:
13 objects, 843 extract, 168 entry and seven codegen failures.

All 13 emitted objects are checked in a real four-vCPU KVM guest with the
same persistent canonical image and libbpf as the preceding round, LLVM
18.1.3 and unchanged stock verifier. The six stock loads and seven load
failures are unchanged: readonly memory four, native kfunc permission two,
missing extern BTF one. No component flag, bytecode rewriting or second
provider build is used. The retained diagnostic classifier is report-only;
its shared-checkout diff is recorded in `classification.diff`. Wire and
decoded guest logs, 13 objects, actual image digest, harness status and
full-table assertions are in `results/m2-unified-iterator-timestamp-20261005/`.
The rootfs/initramfs directory is reused; no large image or IR is copied to results.
The guest completes every case and its end marker; the monitor terminates
only this guest afterwards because pinned poweroff does not exit QEMU.
Actual harness and QEMU statuses are zero and retained.

The reporter now derives **complete** stock-load movement automatically:
**13 → 13 compiled, 6 → 6 stock loaded (+0)**. A partial compiler or load
checkpoint produces an unknown stock delta. An admission gain cannot become
an execution gain: the new host regression checks this distinction, and all
24 reporter tests pass. Every normalized first outcome stays equal in the
actual round; end-to-end running and its delta remain null. Six objects
remain pending substitution, not counted as running.

During the round, S landed `9f6d7363`: its implemented BTF marshalling path
and KVM correctness checks are distinct from I's native typed-export lease
proposal, which is still unfinished. Its 862/1,031 signature-model acceptance
is not a compiler, stock-admission or composed count. The later typed-export
section fix (`fbf1d53a`) and raw-hook atomic authority (`fe667406`) are not
included in this compiler/image snapshot. These are next integration inputs;
this result does not claim an effect from those landings or use their new
kernel as though it were the pinned image. Compiler result transport and
entries must match the implemented marshaller before the full-cohort oracle.
## 5ad7828e0f00

**End-to-end running: not yet measured.** Host-open checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| codegen | <inline asm>:1:2: error: invalid register/token name (40); call_argument_limit (29); native_entry_stack_arguments (23); … | 205 |
| entry | native_btf_function_count_0 (18); native_argument_count (16); native_parameter_type (4); … | 40 |
| lower | opt: /workspaces/repository/.build/r-f696-route/unified/units/units/11112.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1); opt: /workspaces/repository/.build/r-f696-route/unified/units/units/11120.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1) | 2 |
| Pending guest | Compiler candidate; no guest outcome | 784 |

Host-open checkpoint `5ad7828e0f00`; raw `results/m2-unified-export-open-20261005/report`. No completed KVM BusyBox oracle. Host open is not stock-verifier admission or execution.

Compared with `results/m2-unified-export-open-20261005/before/report`: compiler candidates 784 → 784 (gained 0, lost 0); host opens 0 → 784 (+784); running not comparable; execution unmeasured in at least one report. Changed known first outcomes 784; roots pending comparison 0; raw `results/m2-unified-export-open-20261005/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-export-open-20261005/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-unified-export-open-20261005/report/summary.json`, `results/m2-unified-export-open-20261005/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.
## 46662a6d0f20

**End-to-end running: not yet measured.** Host-open checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| codegen | <inline asm>:1:2: error: invalid register/token name (40); call_argument_limit (29); native_entry_stack_arguments (23); … | 205 |
| entry | native_btf_function_count_0 (18); native_argument_count (16); native_parameter_type (4); … | 40 |
| lower | opt: /workspaces/repository/.build/r-f696-route/unified/units/units/11112.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1); opt: /workspaces/repository/.build/r-f696-route/unified/units/units/11120.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1) | 2 |
| Pending guest | Compiler candidate; no guest outcome | 784 |

Host-open checkpoint `46662a6d0f20`; raw `results/m2-unified-export-open-20261005/r-current/report`. No completed KVM BusyBox oracle. Host open is not stock-verifier admission or execution.

Compared with `results/m2-unified-export-open-20261005/report`: compiler candidates 784 → 784 (gained 0, lost 0); host opens 784 → 784 (+0); running not comparable; execution unmeasured in at least one report. Changed known first outcomes 0; roots pending comparison 0; raw `results/m2-unified-export-open-20261005/r-current/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-export-open-20261005/r-current/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-unified-export-open-20261005/r-current/report/summary.json`, `results/m2-unified-export-open-20261005/r-current/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.
## 46662a6d0f20

**End-to-end running: not yet measured.** Stock-load checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| resolve | missing_extern_function_btf (549); missing_extern_variable_btf (158); extern_btf_type_mismatch (4) | 711 |
| codegen | <inline asm>:1:2: error: invalid register/token name (40); call_argument_limit (29); native_entry_stack_arguments (23); … | 205 |
| load | typed_container_offset (42); native_readonly_access (5); btf_argument_type_incomplete (4); … | 67 |
| entry | native_btf_function_count_0 (18); native_argument_count (16); native_parameter_type (4); … | 40 |
| lower | opt: /workspaces/repository/.build/r-f696-route/unified/units/units/11112.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1); opt: /workspaces/repository/.build/r-f696-route/unified/units/units/11120.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1) | 2 |
| Pending substitution | Stock loaded; not yet substituted | 6 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| bpf_ebpfos_component_fault | 546 | missing_extern_function_btf |
| __fentry__ | 3 | missing_extern_function_btf |
| bpf_ebpfos_effect_atomic_and8 | 1 | native_kfunc_permission |
| bpf_ebpfos_effect_time_real_ts64 | 1 | native_kfunc_permission |

Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `results/m2-unified-typed-load-20261005/report/import-hubs.tsv`.

Native kfunc permission rejections: 2 load cases.

Stock-load checkpoint `46662a6d0f20`; raw `results/m2-unified-typed-load-20261005/report`. No completed KVM BusyBox oracle. Stock loads measured; substitution and execution are unmeasured.

Compared with `results/m2-unified-export-open-20261005/r-current/report`: compiler candidates 784 → 784 (gained 0, lost 0); running not comparable; execution unmeasured in at least one report. Changed known first outcomes 784; roots pending comparison 0; raw `results/m2-unified-typed-load-20261005/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-typed-load-20261005/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-unified-typed-load-20261005/report/summary.json`, `results/m2-unified-typed-load-20261005/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

## Console decoder, 2026-10-05

The retained four-vCPU log was reparsed directly with the report-only decoder.
Two concatenated gzip frames with a missing separator were recovered by their
separate payloads and CRCs; all 784 verdicts matched the previous report.
Compiled 784 → 784, stock loads 6 → 6, running remains unmeasured.
No new execution or compiler gain is claimed. 35 reporter tests pass.
Raw `results/m2-unified-console-20261005/report/`; input
`results/m2-unified-typed-load-20261005/guest-wire.log`.

## Current L1 re-pin and compatibility reload, 2026-10-05

New canonical input `/workspaces/canonical/20261005-de109b8a1/`: **1,015**
exact-joined executed functions, **106,990** calls, zero loss across four vCPUs;
kernel de109b8a1, LLVM 18.1.3. Image, linked IR, linker map, BTF and unchanged
trace/LTO config are retained on the PVC. Fault and typed lease services are
present. Old 1,031-function cohort archived at `cohorts/1031-f696333e3/`.

Full exact 784-object compatibility reload, old source IR and new image with
intended component flags: **7 stock admissions / 362 BTF-resolution failures /
414 verifier rejections / 1 call-link failure**. Compiled **784 → 784**,
admitted **6 → 7**, resolution **711 → 362**; all 546 missing-fault stops are
gone. Largest failures: missing extern variables 335, denied native kfuncs 210,
broad verifier class 69, typed container offset 61. No substitution or compiled
BusyBox call is claimed; running and its delta are unmeasured. Among the new
cohort's 773 matching object roots: 6 loads, 356 resolve, 410 verifier, 1 link;
242 roots pending fresh build. The new admission `special_mapping_close` was
not exercised in the new trace. Counts between cohorts are not comparable.

The first reload rebooted before draining its final console frame; that raw
incomplete attempt is retained separately. A five-second console-drain pause
produced all 784 case ends and F_GUEST_END in the complete repeat. Generic C
loader emits the non-sleepable component flag; object bytes are unchanged.
The report indexes case boundaries once, retaining interrupted-object handling;
all 1,031 prior outcomes remain identical. 37 reporter tests pass. Raw
`results/m2-repin-de109-20261005/`; new-cohort first-stage table follows.

**End-to-end running: not yet measured.** Stock-load checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| load | native_kfunc_permission (209); other_verifier_or_interleaved (69); typed_container_offset (58); … | 410 |
| resolve | missing_extern_variable_btf (329); missing_extern_function_btf (15); extern_btf_type_mismatch (12) | 356 |
| link | libbpf_call_relocation (1) | 1 |
| Pending build | No compiler outcome yet | 242 |
| Pending substitution | Stock loaded; not yet substituted | 6 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| __per_cpu_offset | 27 | missing_extern_variable_btf |
| _raw_spin_lock | 22 | native_kfunc_permission |
| init_user_ns | 15 | missing_extern_variable_btf |
| contig_page_data | 14 | missing_extern_variable_btf |
| page_offset_base | 13 | missing_extern_variable_btf |

Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `results/m2-repin-de109-20261005/report/import-hubs.tsv`.

Native kfunc permission rejections: 209 load cases.

Stock-load checkpoint `c3cbc63f3aec`; raw `results/m2-repin-de109-20261005/report`. No completed KVM BusyBox oracle. Stock loads measured; substitution and execution are unmeasured.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-repin-de109-20261005/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-repin-de109-20261005/report/summary.json`, `results/m2-repin-de109-20261005/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

## Symbol inventory and emission accounting, 2026-10-05

The C++ native-symbol inventory from the new pin's System.map is persisted as
`native-symbols.tsv`, and canonical.json now selects it. The original raw nm
list aborts the splitter with `ambiguous native address for _XFER`; the corrected
inventory excludes ambiguous targets and assembly constants, has 33,353 unique
symbols, matches R's table byte-for-byte, and parses all 20,943 IR definitions.
The old raw symbol table remains available; image, IR and 1,015-root trace are
unchanged. Same-cohort metadata publishing no longer creates a cohort archive.

The reporter carries compiler emission through runtime link failures. Reparse
of the completed actual KVM reload preserves **784 emitted / 7 admitted /
362 resolve / 414 verifier / 1 runtime link**; emitted and admitted movement
**+0 / +0**, running and its delta unmeasured. A libbpf call-relocation failure
cannot make an emitted object a compiler loss. 38 reporter tests pass; no deleted
Python path has reappeared (0/82). Code generation remains in C++.

R's new matching-image build has a partial snapshot of **177/1,015** final
compiler outcomes, with **117 emitted / 48 codegen / 11 entry / 1 lower** and
838 pending build. There is no new admission or composition result. Raw
`results/m2-measurement-handoff-20261005/`; partial first-stage table follows.

**End-to-end running: not yet measured.** Compiler checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| codegen | <inline asm>:1:2: error: invalid register/token name (8); call_argument_limit (7); native_entry_stack_arguments (7); … | 48 |
| entry | native_btf_function_count_0 (6); native_argument_count (4); native_parameter_type (1) | 11 |
| lower | opt: /workspaces/repository/.build/r-de109-route/unified/units/units/11160.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1) | 1 |
| Pending build | No compiler outcome yet | 838 |
| Pending guest | Compiler candidate; no guest outcome | 117 |

Compiler checkpoint `b4dfa9495a67`; raw `results/m2-measurement-handoff-20261005/fresh-build`. No completed KVM BusyBox oracle. Admission and execution are unmeasured.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-measurement-handoff-20261005/fresh-build/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-measurement-handoff-20261005/fresh-build/summary.json`, `results/m2-measurement-handoff-20261005/fresh-build/end-to-end.tsv`.
Arena compat provides isolation, not verification.

## Current-L1 4a73 pin and existing-object loads

**End-to-end running: not yet measured.** Stock-load checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| load | native_kfunc_permission (215); other_verifier_or_interleaved (74); typed_container_offset (60); … | 410 |
| resolve | missing_extern_variable_btf (310); missing_extern_function_btf (17); extern_btf_type_mismatch (11) | 338 |
| codegen | <inline asm>:1:2: error: invalid register/token name (33); call_argument_limit (28); native_entry_stack_arguments (23); … | 191 |
| entry | native_btf_function_count_0 (16); native_argument_count (15); native_parameter_type (4); … | 37 |
| lower | opt: /workspaces/repository/.build/r-de109-route/unified/units/units/11160.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1); opt: /workspaces/repository/.build/r-de109-route/unified/units/units/11168.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1) | 2 |
| link | libbpf_call_relocation (1) | 1 |
| Pending build | No compiler outcome yet | 6 |
| Pending substitution | Stock loaded; not yet substituted | 7 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| _raw_spin_lock | 24 | native_kfunc_permission |
| init_user_ns | 15 | missing_extern_variable_btf |
| contig_page_data | 14 | missing_extern_variable_btf |
| page_offset_base | 13 | missing_extern_variable_btf |
| __supported_pte_mask | 9 | missing_extern_variable_btf |

Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `results/m2-repin-4a73-20261005/projection-r-de109/report/import-hubs.tsv`.

Native kfunc permission rejections: 215 load cases.

Stock-load checkpoint `b4dfa9495a67`; raw `results/m2-repin-4a73-20261005/projection-r-de109/report`. No completed KVM BusyBox oracle. Stock loads measured; substitution and execution are unmeasured.

Compared with `results/m2-repin-4a73-20261005/projection-frozen/report`: compiler candidates incomplete; running not comparable; execution unmeasured in at least one report. Changed known first outcomes 35; roots pending comparison 6; raw `results/m2-repin-4a73-20261005/projection-r-de109/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-repin-4a73-20261005/projection-r-de109/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-repin-4a73-20261005/projection-r-de109/report/summary.json`, `results/m2-repin-4a73-20261005/projection-r-de109/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

Scope: 992 current traced roots; objects remain from R's completed de109 recipe. Six current roots have no build result. Frozen 784-object control: 7 admitted / 362 BTF / 414 verifier / 1 link, unchanged from de109. Full R batch: 779 objects / 7 admitted / 350 BTF / 421 verifier / 1 link. No substitution or compiled BusyBox execution occurred. Inputs and recipe: `results/m2-repin-4a73-20261005/`.

## c58 current-L1 pin and native-control reporting

**End-to-end running: not yet measured.** Stock-load checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| load | native_kfunc_permission (209); other_verifier_or_interleaved (70); typed_container_offset (59); … | 415 |
| resolve | missing_extern_variable_btf (313); missing_extern_function_btf (16); extern_btf_type_mismatch (11) | 340 |
| codegen | <inline asm>:1:2: error: invalid register/token name (33); call_argument_limit (29); native_entry_stack_arguments (23); … | 193 |
| entry | native_btf_function_count_0 (16); native_argument_count (15); native_parameter_type (4); … | 37 |
| lower | opt: /workspaces/repository/.build/r-de109-route/unified/units/units/11160.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1); opt: /workspaces/repository/.build/r-de109-route/unified/units/units/11168.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1) | 2 |
| link | libbpf_call_relocation (1) | 1 |
| Pending build | No compiler outcome yet | 21 |
| Pending substitution | Stock loaded; not yet substituted | 7 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| _raw_spin_lock | 22 | native_kfunc_permission |
| init_user_ns | 15 | missing_extern_variable_btf |
| contig_page_data | 14 | missing_extern_variable_btf |
| page_offset_base | 13 | missing_extern_variable_btf |
| __supported_pte_mask | 9 | missing_extern_variable_btf |

Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `results/m2-repin-c58c-20261005/projection-r-de109/report/import-hubs.tsv`.

Native kfunc permission rejections: 209 load cases.

Stock-load checkpoint `aa8713b04e36`; raw `results/m2-repin-c58c-20261005/projection-r-de109/report`. No completed KVM BusyBox oracle. Stock loads measured; substitution and execution are unmeasured.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-repin-c58c-20261005/projection-r-de109/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-repin-c58c-20261005/projection-r-de109/report/summary.json`, `results/m2-repin-c58c-20261005/projection-r-de109/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

Full unchanged 779-object batch: seven admitted / 350 BTF-resolution / 421 verifier / one link; compiled/admitted +0/+0 compared with 4a73, 15 changed first classes. No binding or source execution occurred. Objects retain de109 IR/BTF; current-cohort projection has 21 pending roots. R native control returns before=0 after=0 equality=0 bound=0: cmp exit zero means matched output, without compiled execution credit. The new reporter preserves the actual exit statuses; 39 host report tests pass. Kernel 6506dee40 landed after the c58 snapshot and is excluded.

## 6506 minimal canonical re-pin and paired R/P compatibility loads

**End-to-end running: not yet measured.** Stock-load checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| load | native_kfunc_permission (209); other_verifier_or_interleaved (70); typed_container_offset (58); … | 411 |
| resolve | missing_extern_variable_btf (310); missing_extern_function_btf (17); extern_btf_type_mismatch (11) | 338 |
| codegen | <inline asm>:1:2: error: invalid register/token name (32); call_argument_limit (28); native_entry_stack_arguments (23); … | 190 |
| entry | native_btf_function_count_0 (16); native_argument_count (15); native_parameter_type (4); … | 37 |
| lower | opt: /workspaces/repository/.build/r-de109-route/unified/units/units/11160.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1); opt: /workspaces/repository/.build/r-de109-route/unified/units/units/11168.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1) | 2 |
| link | libbpf_call_relocation (1) | 1 |
| Pending build | No compiler outcome yet | 4 |
| Pending substitution | Stock loaded; not yet substituted | 7 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| _raw_spin_lock | 22 | native_kfunc_permission |
| init_user_ns | 15 | missing_extern_variable_btf |
| contig_page_data | 14 | missing_extern_variable_btf |
| page_offset_base | 13 | missing_extern_variable_btf |
| __supported_pte_mask | 9 | missing_extern_variable_btf |

Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `results/m2-repin-6506-20261005/projection-p/report/import-hubs.tsv`.

Native kfunc permission rejections: 209 load cases.

Pipeline blocker in `prior de109 1015-function composed native image`: `guest_boot/exit_before_guest_begin`; raw `/workspaces/repository/results/m2-repin-6506-20261005/pipeline-failure.json`. No function cause or composed execution count is inferred from this failure.

Stock-load checkpoint `3c6aaa1ae108`; raw `results/m2-repin-6506-20261005/projection-p/report`. No completed KVM BusyBox oracle. Stock loads measured; substitution and execution are unmeasured.

Compared with `results/m2-repin-6506-20261005/projection-r-de109/report`: compiler candidates incomplete; running not comparable; execution unmeasured in at least one report. Changed known first outcomes 1; roots pending comparison 4; raw `results/m2-repin-6506-20261005/projection-p/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-repin-6506-20261005/projection-p/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-repin-6506-20261005/projection-p/report/summary.json`, `results/m2-repin-6506-20261005/projection-p/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

Canonical image/IR/BTF/config/map persists at /workspaces/canonical/20261005-6506dee40/;
990 lossless exact names / 105,900 calls. The prior 1,016-function c58 denominator
is archived. Full unchanged 779-object image control has seven admissions,
350 resolve, 421 verifier, one link; compiled/admitted +0/+0, zero first-class
changes versus c58. P's same-image 780-object batch gives seven admissions,
350 resolve, 422 verifier, one link; +1 emitted/+0 admitted, no compiler loss.
__default_send_IPI_dest_field newly compiles but fails KOperation permission.
The 990-root projection has 757 emitted/seven admitted/four absent compiler
roots; old de109 source inputs are retained explicitly and no fresh matching
build is claimed. 6506 tracing support has no generated native authority table.
Raw results/m2-repin-6506-20261005/{RECIPE.md,r-de109/load/,p/load/,cohort/}.
Trace retry adds five-second serial drain after tracing stops, fixing observed
lost gzip tail; first incomplete wire remains in trace-incomplete/. Forty report
regressions pass; scoped prior R native-image boot failure remains unknown running,
not attributed to any function or the successfully booting 6506 minimal pin.
0/82 removed generators present, none restored/copied/invoked. Large completed
own rootfs/initrds removed; shared compiler outputs and canonical inputs retained.

## d93 current-L1 canonical re-pin and explicit retained-table projections

**End-to-end running: not yet measured.** Stock-load checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| extract | unavailable_native_import (815) | 815 |
| load | typed_container_offset (44); other_verifier_or_interleaved (9); scalar_for_pointer_argument (9); … | 83 |
| resolve | missing_extern_variable_btf (44) | 44 |
| codegen | <inline asm>:1:2: error: invalid register/token name (5); register_constraint_output:{rsp} (3); call_argument_limit (2); … | 21 |
| entry | native_btf_function_count_0 (7); native_argument_count (5); LLVM ERROR: publish_entry_nonstruct_pointer_result (1); … | 15 |
| open | missing_object_btf (9) | 9 |
| lower | LLVM ERROR: Instruction Combining did not reach a fixpoint after 1 iterations (1) | 1 |
| Pending build | No compiler outcome yet | 30 |
| Pending substitution | Stock loaded; not yet substituted | 10 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| write_ibpb | 811 | unavailable_native_import |
| clocksource_read_inlined | 3 | missing_extern_variable_btf |
| contig_page_data | 3 | missing_extern_variable_btf |
| pcpu_chunk_lists | 3 | missing_extern_variable_btf |
| __per_cpu_offset | 2 | missing_extern_variable_btf |

Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `results/m2-repin-d93-20261005/r-c58/report/import-hubs.tsv`.

Native kfunc permission rejections: 4 load cases.

Retained compiler table: 998 of 1016 rows join this cohort; 18 outside it, 30 missing. This projection does not establish a fresh matching-image build.

Pipeline blocker in `prior de109 1015-function composed native image`: `guest_boot/exit_before_guest_begin`; raw `/workspaces/repository/results/m2-repin-d93-20261005/pipeline-failure.json`. No function cause or composed execution count is inferred from this failure.

Stock-load checkpoint `514f47c165b7`; raw `results/m2-repin-d93-20261005/r-c58/report`. No completed KVM BusyBox oracle. Stock loads measured; substitution and execution are unmeasured.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-repin-d93-20261005/r-c58/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-repin-d93-20261005/r-c58/report/summary.json`, `results/m2-repin-d93-20261005/r-c58/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

Persistent current image/IR/map/BTF/config: /workspaces/canonical/20261005-d93da09c4/.
Lossless exact KVM join: 1028 functions / 109254 calls; prior 990 cohort archived.
Full R c58 cut: 150 emitted / ten admitted / 48 resolve / 83 verifier / nine open.
Native-import fallback grows closures: write_ibpb blocks 825 of 1016 producer
roots, 811 in the new canonical projection. Full frozen P control: 780 emitted /
seven admitted / 350 resolve / 422 verifier / one link, +0/+0 and no first-class
changes versus same bytes on 6506. R/P recipes/cohorts differ, so this is not
an isolated compiler or admission gain. No generated tracing-import authority
is embedded. Raw cases/recipes/scope: results/m2-repin-d93-20261005/.
Reporter --project-build exposes original input stages and every excluded or
missing root; no projection is relabelled as a fresh matching-source build.
Nine observed OPEN_FAIL cases move from pending to open/missing_object_btf,
without admission/execution credit. 42 reporter tests pass; old 6506 result
replay retains identical clusters/counts. Composed/running and delta remain
unmeasured due R's separate native boot blocker; minimal d93 boots successfully.
0/82 removed generators present, none restored/copied/invoked. Completed own
large guest outputs removed; matching canonical inputs and shared objects retained.

## bf607796 fresh matching d93 full cohort

**End-to-end running: not yet measured.** Stock-load checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| extract | unavailable_native_import (844) | 844 |
| load | typed_container_offset (35); other_verifier_or_interleaved (19); scalar_for_pointer_argument (9); … | 86 |
| resolve | missing_extern_variable_btf (49) | 49 |
| codegen | <inline asm>:1:2: error: invalid register/token name (5); register_constraint_output:{rsp} (3); call_argument_limit (2); … | 21 |
| entry | native_btf_function_count_0 (7); native_argument_count (5); LLVM ERROR: publish_entry_nonstruct_pointer_result (1); … | 15 |
| lower | LLVM ERROR: Instruction Combining did not reach a fixpoint after 1 iterations (1) | 1 |
| Pending substitution | Stock loaded; not yet substituted | 12 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| write_ibpb | 840 | unavailable_native_import |
| clocksource_read_inlined | 3 | missing_extern_variable_btf |
| contig_page_data | 3 | missing_extern_variable_btf |
| pcpu_chunk_lists | 3 | missing_extern_variable_btf |
| __per_cpu_offset | 2 | missing_extern_variable_btf |

Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `results/m2-fresh-d93-bf607-20261005/report/import-hubs.tsv`.

Native kfunc permission rejections: 4 load cases.

Pipeline blocker in `prior de109 1015-function composed native image`: `guest_boot/exit_before_guest_begin`; raw `/workspaces/repository/results/m2-repin-d93-20261005/pipeline-failure.json`. No function cause or composed execution count is inferred from this failure.

Stock-load checkpoint `bf607796c4e7`; raw `results/m2-fresh-d93-bf607-20261005/report`. No completed KVM BusyBox oracle. Stock loads measured; substitution and execution are unmeasured.

Compared with `results/m2-repin-d93-20261005/r-c58/report`: compiler candidates incomplete; running not comparable; execution unmeasured in at least one report. Changed known first outcomes 21; roots pending comparison 30; raw `results/m2-fresh-d93-bf607-20261005/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-fresh-d93-bf607-20261005/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-fresh-d93-bf607-20261005/report/summary.json`, `results/m2-fresh-d93-bf607-20261005/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

First fresh matching-IR d93 round: 1028 roots / 147 emitted / twelve stock
admissions / 49 resolve / 86 verifier, zero open and no pending build/load.
844 roots remain unavailable_import failures, write_ibpb blocks 840. Compared
with the prior c58-source projection, 998 shared measured roots keep 146
emissions; admissions ten to twelve, with no compiler loss. 30 unknown roots
are now measured, i8042_wait_write alone emits/rejects. 21 known first-stage
changes. Different source/compiler recipes mean no isolated-rule gain. Nine
old object-BTF open failures now reach resolve/load; configured -ENOSYS rseq
and empty sigaction bodies newly admit, no field access or composed claim.
Raw results/m2-fresh-d93-bf607-20261005/; actual objects/native ABI/recipe are
retained in .build/m2-unified/current-canonical/ for R's composition. Reporter
--canonical-manifest selects the frozen matching-image table, independent of
later publications; 43 tests pass, no removed generator invoked/restored.
Kernel 5ed9fab6 landed during the frozen round and remains outside this pin.

## 33cb32e2: 5ed9fab6c minimal pin refresh

993 matching-image roots / 106,551 calls; persistent pin
/workspaces/canonical/20261005-5ed9fab6c/. Same 147 d93-source objects
retain 12 admissions, 49 resolve and 86 verifier failures: compiled/admitted
+0/+0, zero first-class changes; running and delta unmeasured.
No generated tracing-import table is embedded.

### Frozen producer cohort control

**End-to-end running: not yet measured.** Stock-load checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| extract | unavailable_native_import (844) | 844 |
| load | typed_container_offset (35); other_verifier_or_interleaved (19); scalar_for_pointer_argument (9); … | 86 |
| resolve | missing_extern_variable_btf (49) | 49 |
| codegen | <inline asm>:1:2: error: invalid register/token name (5); register_constraint_output:{rsp} (3); call_argument_limit (2); … | 21 |
| entry | native_btf_function_count_0 (7); native_argument_count (5); LLVM ERROR: publish_entry_nonstruct_pointer_result (1); … | 15 |
| lower | LLVM ERROR: Instruction Combining did not reach a fixpoint after 1 iterations (1) | 1 |
| Pending substitution | Stock loaded; not yet substituted | 12 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| write_ibpb | 840 | unavailable_native_import |
| clocksource_read_inlined | 3 | missing_extern_variable_btf |
| contig_page_data | 3 | missing_extern_variable_btf |
| pcpu_chunk_lists | 3 | missing_extern_variable_btf |
| __per_cpu_offset | 2 | missing_extern_variable_btf |

Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `results/m2-repin-5ed-20261005/current/report/import-hubs.tsv`.

Native kfunc permission rejections: 4 load cases.

Pipeline blocker in `prior de109 1015-function composed native image`: `guest_boot/exit_before_guest_begin`; raw `/workspaces/repository/results/m2-repin-5ed-20261005/pipeline-failure.json`. No function cause or composed execution count is inferred from this failure.

Stock-load checkpoint `33cb32e20364`; raw `results/m2-repin-5ed-20261005/current/report`. No completed KVM BusyBox oracle. Stock loads measured; substitution and execution are unmeasured.

Compared with `results/m2-fresh-d93-bf607-20261005/report`: compiler candidates 147 → 147 (gained 0, lost 0); stock loads 12 → 12 (+0); running not comparable; execution unmeasured in at least one report. Changed known first outcomes 0; roots pending comparison 0; raw `results/m2-repin-5ed-20261005/current/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-repin-5ed-20261005/current/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-repin-5ed-20261005/current/report/summary.json`, `results/m2-repin-5ed-20261005/current/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

### New canonical cohort projection

**End-to-end running: not yet measured.** Stock-load checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| extract | unavailable_native_import (808) | 808 |
| load | typed_container_offset (34); other_verifier_or_interleaved (19); scalar_for_pointer_argument (7); … | 83 |
| resolve | missing_extern_variable_btf (47) | 47 |
| codegen | <inline asm>:1:2: error: invalid register/token name (5); register_constraint_output:{rsp} (3); call_argument_limit (2); … | 21 |
| entry | native_btf_function_count_0 (7); native_argument_count (5); LLVM ERROR: publish_entry_nonstruct_pointer_result (1); … | 15 |
| lower | LLVM ERROR: Instruction Combining did not reach a fixpoint after 1 iterations (1) | 1 |
| Pending build | No compiler outcome yet | 6 |
| Pending substitution | Stock loaded; not yet substituted | 12 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| write_ibpb | 804 | unavailable_native_import |
| clocksource_read_inlined | 3 | missing_extern_variable_btf |
| contig_page_data | 3 | missing_extern_variable_btf |
| pcpu_chunk_lists | 3 | missing_extern_variable_btf |
| __per_cpu_offset | 2 | missing_extern_variable_btf |

Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `results/m2-repin-5ed-20261005/projection/report/import-hubs.tsv`.

Native kfunc permission rejections: 4 load cases.

Retained compiler table: 987 of 1028 rows join this cohort; 41 outside it, 6 missing. This projection does not establish a fresh matching-image build.

Pipeline blocker in `prior de109 1015-function composed native image`: `guest_boot/exit_before_guest_begin`; raw `/workspaces/repository/results/m2-repin-5ed-20261005/pipeline-failure.json`. No function cause or composed execution count is inferred from this failure.

Stock-load checkpoint `33cb32e20364`; raw `results/m2-repin-5ed-20261005/projection/report`. No completed KVM BusyBox oracle. Stock loads measured; substitution and execution are unmeasured.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-repin-5ed-20261005/projection/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-repin-5ed-20261005/projection/report/summary.json`, `results/m2-repin-5ed-20261005/projection/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

## 2182814c: first completed native unified oracle (prior c58 cohort)

The 1,016-root source cohort and its native instrumented runtime stay explicit.
R reports 743 emissions / ten admissions; all ten run. The prior failed guest
had unknown running/call totals, so no numerical paired running delta follows.
M2 reporter now leaves absent executed-call denominators unmeasured and
retains composed native permission rejection counts. This reporting change
moves no compiled, admitted or running count.

**End-to-end running: 10/1016**

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| load | native_kfunc_permission (181); other_verifier_or_interleaved (72); typed_container_offset (57); … | 371 |
| resolve | missing_extern_variable_btf (268); extern_btf_type_mismatch (8) | 276 |
| codegen | <inline asm>:1:2: error: invalid register/token name (32); call_argument_limit (26); native_entry_stack_arguments (21); … | 151 |
| open | missing_object_btf (79); bad_native_data_relocation (6) | 85 |
| entry | LLVM ERROR: publish_entry_nonstruct_pointer_result (26); native_btf_function_count_0 (18); native_argument_count (15); … | 65 |
| link | LLVM ERROR: missing native address for indirect target: device_create_release.22623 (16); LLVM ERROR: missing native address for indirect target: btf_id_cmp_func.10397 (14); LLVM ERROR: missing native address for indirect target: event_function.11303 (8); … | 45 |
| extract | unavailable_native_import (11) | 11 |
| lower | opt: /workspaces/repository/.build/r-c58-route/unified/units/units/11168.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1); opt: /workspaces/repository/.build/r-c58-route/unified/units/units/11176.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1) | 2 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| __static_call_return | 5 | unavailable_native_import |
| asm_load_gs_index | 3 | unavailable_native_import |
| copy_mc_enhanced_fast_string | 2 | unavailable_native_import |
| blake2s_compress_avx512 | 1 | unavailable_native_import |

Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `results/m2-repin-5ed-20261005/prior-c58-composed/report/import-hubs.tsv`.

Native kfunc permission rejections: 181 load cases.

Round `2182814c59ef`; raw `results/m2-repin-5ed-20261005/prior-c58-composed/report`. Substituted 10, exercised 10, compiled calls 977; executed-call share unmeasured (no trace denominator); first divergence -1. Workload oracle passed.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-repin-5ed-20261005/prior-c58-composed/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-repin-5ed-20261005/prior-c58-composed/report/summary.json`, `results/m2-repin-5ed-20261005/prior-c58-composed/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

## ebe3be1d: 6566 matching pin and stock compatibility reload

Persistent /workspaces/canonical/20261005-6566d5b6e/ exact-joins 1,020 roots /
106,873 calls to 20,953 definitions. Same 147 d93 objects: raw admissions
12→13, BTF-resolution 49, verifier 86→85; zero pending cases. The extra
flush_tlb_one_user admission is stale INVLPG ID 29797 aliasing compiler_barrier,
not a semantic gain. No binding or provider execution occurs; current
cohort running delta stays unmeasured. See KOPERATION-ID-DRIFT.md.

**End-to-end running: not yet measured.** Stock-load checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| extract | unavailable_native_import (844) | 844 |
| load | typed_container_offset (34); other_verifier_or_interleaved (19); scalar_for_pointer_argument (9); … | 85 |
| resolve | missing_extern_variable_btf (49) | 49 |
| codegen | <inline asm>:1:2: error: invalid register/token name (5); register_constraint_output:{rsp} (3); call_argument_limit (2); … | 21 |
| entry | native_btf_function_count_0 (7); native_argument_count (5); LLVM ERROR: publish_entry_nonstruct_pointer_result (1); … | 15 |
| lower | LLVM ERROR: Instruction Combining did not reach a fixpoint after 1 iterations (1) | 1 |
| Pending substitution | Stock loaded; not yet substituted | 13 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| write_ibpb | 840 | unavailable_native_import |
| clocksource_read_inlined | 3 | missing_extern_variable_btf |
| contig_page_data | 3 | missing_extern_variable_btf |
| pcpu_chunk_lists | 3 | missing_extern_variable_btf |
| __per_cpu_offset | 2 | missing_extern_variable_btf |

Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `results/m2-repin-6566-20261005/current/report/import-hubs.tsv`.

Native kfunc permission rejections: 4 load cases.

Stock-load checkpoint `ebe3be1de64a`; raw `results/m2-repin-6566-20261005/current/report`. No completed KVM BusyBox oracle. Stock loads measured; substitution and execution are unmeasured.

Compared with `results/m2-repin-5ed-20261005/current/report`: compiler candidates 147 → 147 (gained 0, lost 0); stock loads 12 → 13 (+1); running not comparable; execution unmeasured in at least one report. Changed known first outcomes 3; roots pending comparison 0; raw `results/m2-repin-6566-20261005/current/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-repin-6566-20261005/current/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-repin-6566-20261005/current/report/summary.json`, `results/m2-repin-6566-20261005/current/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

### Current cohort projection

**End-to-end running: not yet measured.** Stock-load checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| extract | unavailable_native_import (825) | 825 |
| load | typed_container_offset (34); other_verifier_or_interleaved (19); scalar_for_pointer_argument (9); … | 85 |
| resolve | missing_extern_variable_btf (48) | 48 |
| codegen | <inline asm>:1:2: error: invalid register/token name (5); register_constraint_output:{rsp} (3); call_argument_limit (2); … | 21 |
| entry | native_btf_function_count_0 (7); native_argument_count (5); LLVM ERROR: publish_entry_nonstruct_pointer_result (1); … | 15 |
| lower | LLVM ERROR: Instruction Combining did not reach a fixpoint after 1 iterations (1) | 1 |
| Pending build | No compiler outcome yet | 12 |
| Pending substitution | Stock loaded; not yet substituted | 13 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| write_ibpb | 821 | unavailable_native_import |
| clocksource_read_inlined | 3 | missing_extern_variable_btf |
| contig_page_data | 3 | missing_extern_variable_btf |
| pcpu_chunk_lists | 3 | missing_extern_variable_btf |
| __per_cpu_offset | 2 | missing_extern_variable_btf |

Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `results/m2-repin-6566-20261005/projection/report/import-hubs.tsv`.

Native kfunc permission rejections: 4 load cases.

Retained compiler table: 1008 of 1028 rows join this cohort; 20 outside it, 12 missing. This projection does not establish a fresh matching-image build.

Stock-load checkpoint `ebe3be1de64a`; raw `results/m2-repin-6566-20261005/projection/report`. No completed KVM BusyBox oracle. Stock loads measured; substitution and execution are unmeasured.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-repin-6566-20261005/projection/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-repin-6566-20261005/projection/report/summary.json`, `results/m2-repin-6566-20261005/projection/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

## 893822ab/edf8f346: paired prior c58 native identity landing

**End-to-end running: 10/1016**

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| load | native_kfunc_permission (181); other_verifier_or_interleaved (72); typed_container_offset (57); … | 371 |
| resolve | missing_extern_variable_btf (276); missing_extern_function_btf (11); extern_btf_type_mismatch (9) | 296 |
| codegen | <inline asm>:1:2: error: invalid register/token name (33); call_argument_limit (27); native_entry_stack_arguments (22); … | 172 |
| open | missing_object_btf (81); bad_native_data_relocation (6); missing_extern_btf (1) | 88 |
| entry | LLVM ERROR: publish_entry_nonstruct_pointer_result (26); native_btf_function_count_0 (18); native_argument_count (15); … | 65 |
| extract | unavailable_native_import (11) | 11 |
| lower | opt: /workspaces/repository/.build/r-c58-route/unified/units/units/11168.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1); opt: /workspaces/repository/.build/r-c58-route/unified/units/units/11176.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1) | 2 |
| link | libbpf_call_relocation (1) | 1 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| __static_call_return | 5 | unavailable_native_import |
| asm_load_gs_index | 3 | unavailable_native_import |
| copy_mc_enhanced_fast_string | 2 | unavailable_native_import |
| blake2s_compress_avx512 | 1 | unavailable_native_import |

Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `results/m2-repin-6566-20261005/i-composed/report/import-hubs.tsv`.

Native kfunc permission rejections: 181 load cases.

Round `893822abed3e`; raw `results/m2-repin-6566-20261005/i-composed/report`. Substituted 10, exercised 10, compiled calls 637; executed-call share unmeasured (no trace denominator); first divergence -1. Workload oracle passed.

Compared with `results/m2-repin-5ed-20261005/prior-c58-composed/report`: compiler candidates 743 → 766 (gained 23, lost 0); running 10 → 10 (+0). Changed known first outcomes 44; roots pending comparison 0; raw `results/m2-repin-6566-20261005/i-composed/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-repin-6566-20261005/i-composed/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-repin-6566-20261005/i-composed/report/summary.json`, `results/m2-repin-6566-20261005/i-composed/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

## a3053ba9: a306 matching pin and unchanged-object load

Persistent /workspaces/canonical/20261005-a306306fe/ joins 1,020 roots /
108,363 calls to 20,953 definitions. The same 147 d93 objects emit +0,
raw admissions 13→12, BTF-resolution 49, verifier 85→86; no pending cases.
Only flush_tlb_one_user changes: old INVLPG ID now aliases cmp_mask, rejects
EINVAL before instruction verification. No semantic or composed delta is
inferred. Current cohort needs matching-source native execution.

**End-to-end running: not yet measured.** Stock-load checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| extract | unavailable_native_import (844) | 844 |
| load | typed_container_offset (34); other_verifier_or_interleaved (20); scalar_for_pointer_argument (9); … | 86 |
| resolve | missing_extern_variable_btf (49) | 49 |
| codegen | <inline asm>:1:2: error: invalid register/token name (5); register_constraint_output:{rsp} (3); call_argument_limit (2); … | 21 |
| entry | native_btf_function_count_0 (7); native_argument_count (5); LLVM ERROR: publish_entry_nonstruct_pointer_result (1); … | 15 |
| lower | LLVM ERROR: Instruction Combining did not reach a fixpoint after 1 iterations (1) | 1 |
| Pending substitution | Stock loaded; not yet substituted | 12 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| write_ibpb | 840 | unavailable_native_import |
| clocksource_read_inlined | 3 | missing_extern_variable_btf |
| contig_page_data | 3 | missing_extern_variable_btf |
| pcpu_chunk_lists | 3 | missing_extern_variable_btf |
| __per_cpu_offset | 2 | missing_extern_variable_btf |

Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `results/m2-repin-a306-20261005/current/report/import-hubs.tsv`.

Native kfunc permission rejections: 4 load cases.

Stock-load checkpoint `a3053ba9d3f5`; raw `results/m2-repin-a306-20261005/current/report`. No completed KVM BusyBox oracle. Stock loads measured; substitution and execution are unmeasured.

Compared with `results/m2-repin-6566-20261005/current/report`: compiler candidates 147 → 147 (gained 0, lost 0); stock loads 13 → 12 (-1); running not comparable; execution unmeasured in at least one report. Changed known first outcomes 1; roots pending comparison 0; raw `results/m2-repin-a306-20261005/current/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-repin-a306-20261005/current/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-repin-a306-20261005/current/report/summary.json`, `results/m2-repin-a306-20261005/current/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

### Current canonical projection

**End-to-end running: not yet measured.** Stock-load checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| extract | unavailable_native_import (823) | 823 |
| load | typed_container_offset (34); other_verifier_or_interleaved (20); scalar_for_pointer_argument (9); … | 86 |
| resolve | missing_extern_variable_btf (48) | 48 |
| codegen | <inline asm>:1:2: error: invalid register/token name (5); register_constraint_output:{rsp} (3); call_argument_limit (2); … | 20 |
| entry | native_btf_function_count_0 (6); native_argument_count (5); LLVM ERROR: publish_entry_nonstruct_pointer_result (1); … | 14 |
| lower | LLVM ERROR: Instruction Combining did not reach a fixpoint after 1 iterations (1) | 1 |
| Pending build | No compiler outcome yet | 16 |
| Pending substitution | Stock loaded; not yet substituted | 12 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| write_ibpb | 819 | unavailable_native_import |
| clocksource_read_inlined | 3 | missing_extern_variable_btf |
| contig_page_data | 3 | missing_extern_variable_btf |
| pcpu_chunk_lists | 3 | missing_extern_variable_btf |
| __per_cpu_offset | 2 | missing_extern_variable_btf |

Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `results/m2-repin-a306-20261005/projection/report/import-hubs.tsv`.

Native kfunc permission rejections: 4 load cases.

Retained compiler table: 1004 of 1028 rows join this cohort; 24 outside it, 16 missing. This projection does not establish a fresh matching-image build.

Stock-load checkpoint `a3053ba9d3f5`; raw `results/m2-repin-a306-20261005/projection/report`. No completed KVM BusyBox oracle. Stock loads measured; substitution and execution are unmeasured.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-repin-a306-20261005/projection/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-repin-a306-20261005/projection/report/summary.json`, `results/m2-repin-a306-20261005/projection/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

## 82dea67e: completed frozen 5ed native round

730 compiled / twelve admitted and substituted / eleven without fallback.
sigaction_compat_abi falls back 17 times and is excluded from running.
Observed prior c58/I 766/10/10 versus 5ed/R 730/12/11 changes cohort/runtime;
no paired gain/loss is inferred. Main headline is eleven, not twelve.

**End-to-end running: 11/993**

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| load | native_kfunc_permission (216); other_verifier_or_interleaved (85); typed_container_offset (46); … | 409 |
| resolve | missing_extern_variable_btf (297); extern_btf_type_mismatch (11) | 308 |
| codegen | call_argument_limit (38); <inline asm>:1:2: error: invalid register/token name (30); unsupported_builtin:memcpy (14); … | 141 |
| entry | LLVM ERROR: publish_entry_nonstruct_pointer_result (26); native_btf_function_count_0 (18); native_argument_count (15); … | 65 |
| link | LLVM ERROR: missing native address for indirect target: device_create_release.22623 (16); LLVM ERROR: missing native address for indirect target: btf_id_cmp_func.10397 (14); LLVM ERROR: missing native address for indirect target: event_function.11303 (8); … | 45 |
| extract | unavailable_native_import (11) | 11 |
| lower | opt: /workspaces/repository/.build/r-5ed-route/unified/units/units/11168.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1); opt: /workspaces/repository/.build/r-5ed-route/unified/units/units/11176.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1) | 2 |
| workload | native_fallback (1) | 1 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| __static_call_return | 5 | unavailable_native_import |
| asm_load_gs_index | 3 | unavailable_native_import |
| copy_mc_enhanced_fast_string | 2 | unavailable_native_import |
| blake2s_compress_avx512 | 1 | unavailable_native_import |

Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `results/m2-repin-a306-20261005/r-5ed-composed/report/import-hubs.tsv`.

Native kfunc permission rejections: 216 load cases.

Round `82dea67e993e`; raw `results/m2-repin-a306-20261005/r-5ed-composed/report`. Substituted 12, exercised 12, compiled calls 1241; executed-call share unmeasured (no trace denominator); first divergence -1. Workload oracle passed.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-repin-a306-20261005/r-5ed-composed/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-repin-a306-20261005/r-5ed-composed/report/summary.json`, `results/m2-repin-a306-20261005/r-5ed-composed/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

## 2026-10-05: 4bce matching pin and unchanged 730-object control

Kernel 4bce8dbbba5c37543c062673c4881aa7a3d56a5a, upstream stock Linux 7.1.8,
LLVM 18.1.3; /workspaces/canonical/20261005-4bce8dbbb/ retains the full inputs
and raw trace. Four-vCPU KVM trace: 997 exact functions / 108,117 calls,
CPU counts 8017/78484/11823/9793, zero overrun/drop/unmatched, 20,953 IR defs.
The first relative-path trace invocation failed initrd packaging before any
VM; absolute-path retry completed with QEMU 0. Fault/lease/context/reference
services present. No tracing native-import registration generated.

The latest 730 real-entry objects from R 5ed/82dea67e all reload unchanged:
12 admitted, 308 resolve (296 variable BTF / 12 type mismatch), 409 load;
no open/pending cases, complete guest end and QEMU 0. Whole producer stages:
load409/resolve308/codegen141/entry65/link45/extract11/lower2. Compared recorded
5ed: compiled+0/admitted+0, 30 first outcomes changed, no composed delta.
Native permission210; KOperation permission19 includes stale descriptor IDs.
No execution, semantic gain or source proof is inferred across images.
Projection to 997 roots: 989 compiler rows / 728 emitted / 12 raw admissions;
four excluded / eight pending build. Stages load408/resolve307/codegen141/
entry63/link45/extract11/lower2. Hubs _raw_spin_lock22 (permission), init_user_ns15,
contig_page_data13, page_offset_base13, __supported_pte_mask9 (variable BTF).
Every-root evidence and frozen recipe: results/m2-repin-4bce-20261005/.
Latest completed main count remains 11/993 on the frozen 5ed native image.

I's global-variable BTF wrapper landed during this measurement; the next pin
at 12cafedb2 uses it. Repin now copies the exact trace onto the PVC after a
successful join: observed raw-result compression previously broke the trace
path in the manifest. Verified by this real join and matching hashes. Forty-eight
reporting tests pass; deleted production Python paths present0/82, no calls or
restoration. Reused two-job private Kbuild; removed completed own load/trace
rootfs/initrd/LTO temporary outputs. No shared source/kernel gitlink staged.

## 2026-10-05: 12cafe native-variable BTF pin and 730-object load

While the 4bce control ran, I 3be0319b enabled its pahole v1.31 global_var
encoder (generic native ELF-storage/duplicate-placement fix) in the canonical
builder; kernel 12cafedb2a102bee1fe478a29bc226a4dee42718 registered nonsleeping
L1 effects for tracing. Refreshed the same private two-job Kbuild once more.
All inputs are /workspaces/canonical/20261005-12cafedb2/. Native BTF has
8,815 VARs / ten DATASECs. Four-vCPU KVM trace exact-joins 1,004 functions /
110,667 calls to 20,953 IR defs; CPUs8501/49957/18318/33891, zero losses.
The actual booted-image hash equals the pin. Raw trace persists on PVC.

The same 730 emitted 5ed/82dea67e objects, never patched/rebuilt/attached,
all reach stock-load outcomes: admitted14, resolve96, verifier619, late
libbpf link-relocation1 (cputime_adjust), ELF-open0, pending0, QEMU0/guest end.
Against 4bce: compiled+0, admissions+2, resolve-212, verifier+210; 271 first
outcomes move. New admissions io_serial_in/io_serial_out previously stopped
at denied I/O effects; new L1 tracing registration removes that boundary.
BTF encoder/registrations/runtime IDs all changed, so the two admissions are
not attributed solely to BTF. Missing variable first failures296->43, mismatch
12->44, newly exposed missing functions9; permission210->294. No missing
fault-service failure remains. No native provider is bound or executed;
operation descriptor IDs changed again, INVLPG32940/compiler_barrier32937.
No source proof, semantic gain or composed delta follows from this control.

Full frozen-producer stages: load619/resolve96/codegen141/entry65/link45/
extract11/lower2, fourteen pending substitution. Load classes: native permission
294, other/interleaved162, container offsets65, KOperation permission18,
call ABI15, readonly12, scalar dereference11, incomplete BTF9, pointer/int9,
bounds7, unknown effect pointers6, scalar/pointer5, global ABI3, nullable RCU2,
nullable pointer1. Hubs _raw_spin_lock29, _raw_spin_lock_irqsave9 (permission),
jiffies15, phys_base7 (variable BTF). Full current/report preserves each case.
Projection onto the new 1,004 roots: 990 producer rows/730 emitted/14 raw
admissions; three excluded roots, fourteen missing new roots. First stages:
load619/resolve96/codegen140/entry63/link45/extract11/lower2. Original source
ABI/native addresses/descriptor IDs remain 5ed; no fresh source build claimed.

Latest completed end-to-end count remains 11/993 on R's instrumented 5ed
runtime: 730 compiled/12 stock admitted/substituted/exercised, one of twelve
has 17 native fallbacks and is excluded. Stdout identical, first divergence-1,
1,241 compiled calls; call share/native-import count unknown. 12cafe running
is unmeasured. A later LK 26081f95a export-tag kernel commit is outside this
frozen round. R's already active a306 native round retains its inputs.
Raw results/m2-repin-12cafe-20261005/ and PVC services/metadata identify the
new inputs for the next matching-source native round. Forty-eight reporter
tests pass; 0/82 removed Python generators present, none restored/copied/called.
Python only orchestrates C/C++/Kbuild and consumes structured metadata/logs.
Completed own rootfs/initrd/LTO outputs removed; no shared kernel edit copied
or gitlink staged. This step publishes measurement, not a compiler gain.

## 2026-10-05: disk cleanup, 260 pin and unchanged 730-object round

Before building, removed obsolete owned .build/m2-unified (1.2 GiB including
old stock17c rootfs and retired compiler/IR copies), m2-busybox-canonical
(142 MiB) and m2-boot-features-20261004. The retired cache image/IR duplicated
retained f696 PVC inputs; no 999-cohort matching claim follows from that
reused cache. Compressed completed 4bce/12cafe results and this round.
About 1.3 GiB reclaimed; 19 GiB free before building. One active M2 build
and R's exact 730 objects remain. Trace/load runners now remove successful
rootfs/initrd outputs; verified by this real trace and 730-case KVM load.

Frozen kernel 26081f95a6968db2e97d83665eb1436755f3baf5 (LK export-tag lookup),
LLVM 18.1.3, stock Linux 7.1.8, pahole 1.31/global_var: persistent inputs
/workspaces/canonical/20261005-26081f95a/. BTF has 8,815 VARs/ten DATASECs.
Four-vCPU KVM trace: 991 functions / 106,078 calls, exact against 20,953 IR
records; CPU counts 57171/7462/24809/16636, zero overrun/drop/unmatched.
Booted image hash equals the pin. Only committed source is archived; no
shared kernel source, gitlink or verifier edit is staged by M2.

All 730 unchanged 5ed/82dea67e real-entry objects reach stock outcomes:
14 admitted, 96 resolve, 619 verifier/load failures, one libbpf relocation
(cputime_adjust), zero ELF opens/pending, QEMU 0 and complete guest end.
Versus 12cafe: compiled +0 / admitted +0 / resolve +0 / load +0. First classes
swap for __default_send_IPI_dest_field (other -> KOperation permission) and
flush_tlb_one_user (permission -> other). Current IDs: INVLPG 32941,
compiler_barrier 32938, current_task 32940. Native permission 294; missing
fault service zero. No provider binds/executes, no semantic/source-proof gain.

Canonical 991 projection: 988 rows / 727 emitted / 14 raw admissions,
five excluded, three pending roots (init_once.15491, rcu_accelerate_cbs_unlocked,
set_root.14220). Stages: load 617, resolve 95, codegen 141, entry 63, link 45,
extract 11, lower two. Native permission 292. Hubs: _raw_spin_lock 29 and
_raw_spin_lock_irqsave nine permission; jiffies 15 and phys_base seven missing
VAR BTF. Frozen-producer stages: 619/96/141/65/45/11/2, 14 pending substitution.
Case originals, clusters, changes and cleanup paths:
results/m2-repin-260-20261005.tar.gz. No fresh source rebuild is claimed.
Latest completed main count remains 11/993 on R's 5ed native runtime:
730 compiled / 12 admitted/substituted/exercised, 1,241 compiled calls,
17 fallbacks from one excluded provider, identical stdout. This pin's
running/share/imports are unmeasured. R's active a306 native round and later
P/V/S landings retain separate inputs; S 983303c45 is outside this round.

The initial concurrent 49-test reporting suite had one NameError in a new
R test; that lane fixed it before final validation. Final 49 tests pass.
M2 did not edit/stage R's reporter/test work. Snapshot: 0/82 deleted generators
present; none restored/copied/called. Python only orchestrates/reports/tests;
code production is C++/C/Kbuild. No new composed execution is claimed.

## 2026-10-05: 983 pin and completed a306 running result

Persistent `/workspaces/canonical/20261005-983303c45/`, committed kernel
983303c45a757f0092d86ffeca2f884251e661e0, LLVM 18.1.3, stock Linux 7.1.8.
One existing private build refreshed with two jobs. Image, optimized IR,
matching linker map, BTF and config retained, plus native metadata and raw
trace. Four-vCPU KVM BusyBox: 1,013 exact functions / 106,635 calls, zero
loss/unjoined roots, 20,959 IR definitions. CPU entries25133/7604/16034/57864.
Fault/typed lease/context/reference services present. 8,815 global VARs /
ten DATASECs through I3be0319b/pahole v1.31; no generated native tracing-import
registration. Prior 991-root 260 cohort archived; no shared kernel edits staged.

M2 independently decoded R's complete a306/0a66e466 native round, frozen
1,020 roots / 108,363 source events: 758 emitted, 17 admitted and bound,
15 exercised, 14 clean running. 989 compiled calls; 17 sigaction_compat_abi
fallbacks exclude that provider, two uncalled bindings also excluded.
BusyBox stdout identical, first divergence-1, exit0; every binding drained.
Trace share/native imports remain unknown. First stages: load658/resolve82/
codegen179/entry70/link1/extract11/lower2/workload3/running14, total1,020.
Native permission332 leads. Both interrupted gzip frames recover with CRC
validation and RCU warnings retained; all758 original cases accounted for.
Versus the completed 5ed observation: emitted+28/admitted+5/running+3, changed
source/runtime/compiler. This is not a paired compiler gain or general proof.

Same758 exact objects reload against the new minimal pin: admitted19,
resolve83, verifier/load655, libbpf call relocation1 (cputime_adjust),
zero open/pending, QEMU0 and complete guest end. Versus actual a306 runtime:
compiled+0/admitted+2/resolve+1/load-3. Gains io_serial_in/out; no admission
losses. Resolution53 missing variables/29 type mismatch/1missing function
(pcpu_block_refresh_hint). Native permission307, broad verifier183,
container offsets46, operation permission26. Missing fault service0.
Descriptor IDs differ; no source binding/execution or effect proof here.

New canonical projection: 1,008 old rows /752 emitted /19 admissions,
12 excluded roots, five missing roots (init_once.15495, lapic_next_deadline,
migrate_task_rq_fair, set_root.14224, set_task_cpu). First stages load651,
resolve81, codegen175, entry68, link1, extract11, lower2, pendingbuild5,
pendingsubstitution19. Native permission305. Frozen-load hubs _raw_spin_lock29
permission/jiffies18missingVAR/_raw_spin_lock_irqsave10permission/phys_base10
missingVAR; projected counts instead jiffies17 and irqsave9.

Exact current object filenames are supported by reload-pinned.sh after R
compresses its emitted directory; all758 stock cases verify this fix. Auto
cleanup removes successful trace/features/load rootfs+initrd. Owned extracted
object copies retired; R's compressed758-object archive remains intact.
Only one active M2 build; obsolete directories removed and previous completed
results compressed before building. Images/IR remain on PVC. Raw complete
retention/commands/table/cases/reports/changes/hubs/cleanup/testlog:
results/m2-repin-983-20261005.tar.gz. 49 report tests pass,0/82 deleted
generators present, none restored/copied/called; Python only orchestrates/reports.
Main headline14onR's completed a306, newcanonical composition unmeasured.

U kernel c775e673d (TSC registration), I dc2288d2 (scoped static VAR BTF)
and S0b8743a6 (caller service widths) landed while this round was running;
they are outside the frozen 983 image and 0a66e466 compiler objects. Next
round must measure their own matching-image/producer inputs.

## 2026-10-05: c775 TSC / scoped-static-storage pin

Persistent /workspaces/canonical/20261005-c775e673d/, kernel
c775e673d54f00c2f58ebe32889e535c8271d96c, LLVM18.1.3, stock Linux7.1.8.
One existing private native build, two jobs; only committed services.c changed
in the kernel snapshot. I dc2288d2's native pahole(v1.31) encoder emits9,446
VARs/ten DATASECs (+631). Image, optimized IR, matching linker map, BTF,
config, System.map, raw trace and actual metadata remain on PVC. Four-vCPU
lossless BusyBox trace:1,009 functions/109,951 calls, exact20,959-definition
IR join; CPU entries8154/4322/63635/33840, zero dropped/overrun/unjoined.
Prior1,013-root983 cohort archived. L1 fault/lease/context/reference services
and nonsleeping TSC registration present; no native tracing-import table.

Same758 completed a306/0a66e466 objects:19 stock admissions/72 BTF-resolution/
666 verifier-load/one libbpf call relocation(cputime_adjust), zero ELF-open
failures/pending, all758 parsed, four-vCPU/3GiB KVM/QEMU0/endmarker. Compared
with the exact batch on983: compiled+0/admitted+0/resolve-11/load+11,37 first
outcome changes; no admission gains/losses and no missing fault service.
Resolve42missingVAR/29type-mismatch/one missingFUNC(pcpu_block_refresh_hint).
Leading load classes nativepermission310, other/interleaved211, container46,
unsupportedABI20. Eleven exact scoped-static VAR roots progress from resolution
to verifier rejection; full names/diagnostics in resolution-movement.json.
All26 prior operation-permission cases now fail because encoded BTF IDs are
nonfunctions, included in other/interleaved. Actual INVLPG/compiler_barrier/
current_task33032/33029/33031 versus old33675/33672/33674. No semantic/proof gain
or source replacement is inferred. Full descriptor membership retained.

New1,009-root projection:998 existing compiler rows/740 emitted/19 raw
admissions,22 excluded/11 missing roots. First stages load652/resolve68/
codegen176/entry69/link1/extract11/lower2/pendingbuild11/substitution19.
Nativepermission306. Hubs _raw_spin_lock29permission/jiffies19missingVAR/
_raw_spin_lock_irqsave11permission/phys_base10missingVAR; projected jiffies18.
This is a retained-table projection, not a new source build.
Main stays14/1,020 running from completed R a306:758/17 admitted-bound/
15 exercised/14clean,989 compiled calls,17fallbacks, two uncalled bindings,
matching stdout/first divergence-1, unknown share/native import count.
Current-pin composition is unmeasured; source cohort/runtime inputs differ.
R's next260 source/native authority-enabled round remains in progress.

New measure-pin.py consolidates tracing, features, C++ inventories, C BTF
metadata, publication, unchanged reload and scoped reports. Reader diagnostics
are separated from operation-ID TSV (prior temporary-driver bug). Real KVM
trace/features/all758 loads and both reports verify the generic driver;49
report regressions pass. Restored generators0/82, none restored/copied/called;
Python only orchestrates/reports. Before building: only one active M2 build,
all completed results compressed, no obsolete owned variant. Temporary object
copies and successful guest directories retired after reports; images/IR on
PVC. All raw commands/tables/patch/cases/changes/hubs/testlog/cleanup:
results/m2-repin-c775-20261005.tar.gz. No shared kernel/gitlink edits staged.

### Late completed R260 round: headline18, current143-object reload

R completed while M2 finalized c775. Independent report: frozen991-root260
source cohort/C++17f92ccf,179 cut units,143 emitted, all143 stock attempts,
22 admitted/exact-reloaded/bound,19 exercised,18 clean running. Compiled calls
6,629/native fallbacks17; sigaction_compat_abi fallback and three uncalled
bindings excluded. Stdout matches, first divergence-1, guest/QEMU0. Native
imports and trace share remain unknown. Actual image SHA256
2c04bcab871fb53b8f7239be0351d7d769e3aca05d0d52c0e5628ce6db01cbc9,
27 native imports. First stages extract812/load118/codegen18/entry17/resolve3/
lower1/workload4/running18. Biggest hub write_ibpb808 unavailable native
imports; asm_load_gs_index2/blake2s_compress_avx5122. Other/interleaved51,
container offsets21, bounds9; native permission3, variable resolution3.
Versus a306: compiled758->143(-615), admitted17->22(+5), running14->18(+4).
Authority cut/source cohort/runtime/compiler changed; not a paired gain.
All excluded roots remain counted at extraction; no source-body probe count.

M2 then reloads the now-current143 exact objects on c775, real four-vCPU/
3GiB stock KVM:22 admitted/three resolution/118 verifier, zero open/link/pending,
all143 cases, QEMU0/endmarker. Against R's matching native pair: compiled+0/
admitted+0/resolve+0/load+0; no admission gains/losses, eleven failure-class
changes and22 previous composition rows become pending substitution. Native
permission1, other/interleaved47, container20, operation permission12.
Current minimal image has no generated import table; source descriptor IDs
33743/33740/33742 differ from33032/33029/33031. No c775 source execution or
semantic/effect gain is inferred from loading. Missing fault service0.

Canonical1,009 projection:988 retained compiler rows/143 emitted/22 admissions,
three excluded roots/21 missing roots. First stages extract810(write_ibpb806),
load118/codegen18/entry16/resolve3/lower1/pendingbuild21/substitution22.
Full root lists and import hubs retained; not a matching-source rebuild.
New main headline18/991 supersedes the earlier14 checkpoint. Entire prior758
control remains separate in results/m2-repin-c775-20261005.tar.gz; full current
composition/load/projection in results/m2-current-260-20261005.tar.gz.
Removed generators0/82; none restored/copied/called. R's source/image remain
frozen, and next round uses current canonical inputs and actual runtime IDs.
## 17f92ccf5cd6

**End-to-end running: 18/991**

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| extract | unavailable_native_import (812) | 812 |
| load | other_verifier_or_interleaved (51); typed_container_offset (21); bounds_or_loop (9); … | 118 |
| codegen | <inline asm>:1:2: error: invalid register/token name (5); register_constraint_output:{rsp} (3); call_argument_limit (2); … | 18 |
| entry | native_btf_function_count_0 (7); native_argument_count (5); LLVM ERROR: publish_entry_context_result_abi (2); … | 17 |
| workload | not_exercised (3); native_fallback (1) | 4 |
| resolve | missing_extern_variable_btf (3) | 3 |
| lower | LLVM ERROR: Instruction Combining did not reach a fixpoint after 1 iterations (1) | 1 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| write_ibpb | 808 | unavailable_native_import |
| asm_load_gs_index | 2 | unavailable_native_import |
| blake2s_compress_avx512 | 2 | unavailable_native_import |

Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `results/m2-status-publication-20261005.tar.gz/completed-report/import-hubs.tsv`.

Native kfunc permission rejections: 3 load cases.

Round `17f92ccf5cd6`; raw `results/m2-status-publication-20261005.tar.gz/completed-report`. Substituted 22, exercised 19, compiled calls 6629; executed-call share unmeasured (no trace denominator); first divergence -1. Workload oracle passed.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-status-publication-20261005.tar.gz/completed-report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-status-publication-20261005.tar.gz/completed-report/summary.json`, `results/m2-status-publication-20261005.tar.gz/completed-report/end-to-end.tsv`.
Arena compat provides isolation, not verification.


Publication repair: completed summary retains emitted count143; compact STATUS and checkpoint headline retention verified with recorded 260 KVM and current c775 control. Compiled/admitted/running +0/+0/+0;51 tests. New c775 full composition remains unmeasured.

## M2 6dff canonical refresh


R, I, S, P, U, Q, V and LK: use canonical.json selecting
`/workspaces/canonical/20261005-6dffecb30/`, committed kernel
`6dffecb3079054ffbb5fdc1e00c6edbb8cd602f0`, LLVM18.1.3, stock Linux7.1.8.
Real four-vCPU KVM BusyBox: **994 exact functions /106,494 calls**, zero loss,
20,959 IR definitions. Image, linked IR, full native map, BTF, config,
System.map, raw trace, features, symbols, service and operation IDs stay on PVC.
The previous1,009-root c775 cohort is archived in cohorts/1009-c775e673d/.
Every runner should select the current published manifest, or name its frozen
previous cohort explicitly. Do not pool counts across trace cohorts.

This freeze includes S's concurrent-publication binding-acquisition fix and
all prior L1 fault/lease/context/reference/nonsleeping TSC services. BTF has
9,446 VARs/ten DATASECs. Paholev1.31 uses committed b1b4e906 storage encoder,
private source/binary; native ld.lld. Later I5f847271 LTO scalar metadata and
Vcb8b6a7c pointer-import recovery are excluded from this pin and retained
17f92ccf object producer. No generated native tracing-import table is
embedded in this minimal pin; the native composition variant supplies it.
Read actual services.tsv and koperation-ids.tsv; do not borrow other images' IDs.
Fault32957; typed enter/exit38703/38708; context export/free38687/38688;
pointer result32958. Missing fault resolution is zero in the recorded stock loads; no service
execution is inferred from the compatibility control.

**Current unchanged-object compatibility control:** all143 retained R260
real-entry objects attempted in a four-vCPU/3GiB stock guest: **22 admitted,
three missing-variable BTF failures,118 verifier/load rejections**. No ELF
open/link/pending cases; QEMU0/complete guest end. Same exact objects versus
c775: compiled143->143,admitted22->22,resolve3->3,load118->118;
zero first-outcome changes. Native permission one; missing fault zero.
No component is bound/executed in this control; composed delta unmeasured.
Full split/hubs/case console: results/m2-repin-6dff-20261005.tar.gz.

New994-root projection retains985/991 prior producer rows, all143 objects
and22 admissions; six old roots excluded,nine missing current roots.
First stages: extract807/load118/codegen18/entry16/resolve3/lower1,
pending build9/substitution22. Hub write_ibpb803 unavailable imports;
asm_load_gs_index2/blake2s_compress_avx5122;jiffies2/phys_base1 missingVAR.
This is not a matching-source rebuild. The full per-root names remain raw.

The sole running headline remains **18/991 from the completed260 native
round**:143 emitted,22 bound,19 exercised,6,629 compiled calls,17 native
fallbacks excluded from sigaction_compat_abi; three uncalled bindings excluded.
Stdout matches,divergence-1,guest0; share/import counts unknown. Reporting
changes count +0/+0/+0. R's c775 source round is frozen to its1,009 cohort;
it must remain named separately even after this new994 pin is published.
Arena compat isolates,not verifies; no general equivalence/fault-replay proof.

Two setup failures are retained: git apply skipped private archived source
inside the parent checkout, leaving unpatched pahole and duplicate init_uts_ns
DATASEC allocations; guest rejected native BTF with Invalid offset. After
applying the whole committed patch with patch, deleting stripped vmlinux only
recopied cached BTF. --force-native-link now removes vmlinux.unstripped and
regenerates upstream native BTF. The repaired guest captures features and
loads all143 objects; neither failed image/cohort was published or counted.
The failed image/BTF is quarantined under invalid-btf-* on PVC.

measure-pin.py freezes compiler/cut/cohort tables before boot, so concurrent
producer updates cannot change report rows. Inputs snapshots/raw failures,
actual encoder patch/native commands and51 passing reporter tests retained.
Completed raw results are compressed; successful guest copies and retained
object hardlinks retired; one active M2 native build. No shared kernel or
gitlink changed by M2;0/82 removed generators present,none restored/called.

## 2026-10-05: e89 composed round and 6d/I scalar-VAR pin

# Current canonical input handoff: 6dffecb30 with I scalar VAR metadata

R, I, S, P, U, Q, V and LK: canonical.json now selects
`/workspaces/canonical/20261005-6dffecb30-5f847271/`.
Kernel `6dffecb3079054ffbb5fdc1e00c6edbb8cd602f0`, stock Linux7.1.8,
LLVM18.1.3, native toolchain frozen at `c442667a`. Image, optimized linked IR,
full matching linker map, vmlinux, BTF, config, System.map, raw trace, actual
features, native symbols, KOperation IDs, services and libbpf stay on PVC.
Real four-vCPU BusyBox retrace: **994 exact roots /107,116 events**, zero loss,
20,959 IR definitions. Previous same-kernel994/106,494 cohort archived at
cohorts/994-6dffecb30/. Equal sizes do not imply equal sets. Every runner must
select the published manifest or name its frozen previous cohort explicitly.

Includes fault/lease/context/reference services, S's binding-acquisition fix,
and I `5f847271` scalar-VAR metadata/dedup through the committed C++ LLVM
native link pass and private paholev1.31. BTF **9,451 VARs /ten DATASECs**,
five more than the preceding6d pin. Applied encoder patch/native commands raw.
Actual fault32960; typed enter/exit38707/38712; context export/free38691/38692;
pointer result32961. Read services.tsv/koperation-ids.tsv from this image.
Kernel39fdd90f aggregate marshaling landed after freeze and is excluded.
Vcb8b6a7c/Pc26d7795 object-generation changes are not evaluated by retained
producer e89cec60. This minimal pin has no generated native tracing-import
authority table; the native composition variant supplies its own.

## Unchanged real-entry reload

All **747 R c775/e89cec60 objects** finished a four-vCPU/3GiB stock guest:
**19 admitted /41 BTF-resolution /686 verifier-load /one libbpf relocation**,
zero ELF-open/pending; QEMU0/complete guest end. No binding/execution here.
Same objects versus R's matching native image: compiled747→747,
admitted19→19 (identical names), resolve67→41, load660→686; missing fault0.
Missing VAR38→10, type mismatch29→30, missing FUNC0→1. Twenty-seven former
missing-VAR roots reach verifier failures; one reaches BTF type mismatch.
Full diagnostics/transitions: resolution-movement.json/current/report/changes.tsv.
Leading load classes: native permission320, other/interleaved174,
typed container offset47, KOperation permission45, unsupported call ABI24.
Literal operation IDs differ between the retained objects and this image;
input drift is not an operation/effect proof improvement. Hubs _raw_spin_lock31,
_raw_spin_lock_irqsave11 (permission), init_mm5 (missing VAR).

Canonical994 projection:992/1009 prior rows, **736 emitted /19 raw admissions**,
17 old roots excluded/two missing (init_once.15495,thread_stack_free_rcu).
First stages:load676/codegen174/entry69/resolve40/extract11/lower2/link1,
pending build2/substitution19. Native permission314. This is a retained-table
projection, not a matching-source rebuild. Rebuild using this manifest and its
actual IDs before the new-pin composed oracle; new-pin running unmeasured.

## Latest completed composed result: frozen c775

Sole headline **16 clean running /1,009 roots**, R `cabdff8f`, C++e89cec60:
747 emitted,19 stock admitted/reloaded/bound,17 exercised,3,881 compiled calls,
17 sigaction_compat_abi fallbacks excluded; kernfs_active/tracefs_d_revalidate
uncalled and excluded. Native/composed BusyBox stdout identical, divergence-1,
guest/QEMU0. Share/import counts unknown; separate trace windows cannot supply
the denominator. Arena compat isolates, not verifies; no general equivalence proof.
First stages:load660/codegen178/entry71/resolve67/extract11/lower2/link1/
workload3/running16. Largest classes:permission322,other/interleaved182,
invalid assembly registers53,container offset49,call argument limit39,
missing VAR38/type mismatch29. Hubs _raw_spin_lock31,jiffies18,
_raw_spin_lock_irqsave14,phys_base10. M2 independently redecodes R's actual
stock/composed logs in producer/report/; original R raw is
results/r-unified-c775-20261005.tar.gz.
Versus prior260:143→747 emitted,22→19 admitted,18→16 running. Source/compiler/
cut policy/cohort/runtime changed; not a paired causal gain.

Reporter repair preserves load/resolve import hubs after completed composition
replaces the checkpoint.52 tests and the completed guest validate counts
**+0 compiled /+0 admitted /+0 running**. Paired pin control **+0/+0**;
composed delta unmeasured. Removed Python paths present0/82; none restored/called.
One owned incremental kernel build reused with two jobs, shared kernel/gitlink
untouched, stock verifier unchanged. Guest copies/retained hardlinks retired;
completed results compressed; large IR/images on PVC only.
Raw: results/m2-repin-global-vars-20261005.tar.gz.


### producer measured report

**End-to-end running: 16/1009**

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| load | native_kfunc_permission (322); other_verifier_or_interleaved (182); typed_container_offset (49); … | 660 |
| codegen | <inline asm>:1:2: error: invalid register/token name (53); call_argument_limit (39); bpf_stack_limit (21); … | 178 |
| entry | LLVM ERROR: publish_entry_nonstruct_pointer_result (26); native_btf_function_count_0 (18); native_argument_count (17); … | 71 |
| resolve | missing_extern_variable_btf (38); extern_btf_type_mismatch (29) | 67 |
| extract | unavailable_native_import (11) | 11 |
| workload | not_exercised (2); native_fallback (1) | 3 |
| lower | opt: /workspaces/repository/.build/r-c775-route/unified/units/units/11176.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1); opt: /workspaces/repository/.build/r-c775-route/unified/units/units/11184.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1) | 2 |
| link | libbpf_call_relocation (1) | 1 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| _raw_spin_lock | 31 | native_kfunc_permission |
| jiffies | 18 | missing_extern_variable_btf |
| _raw_spin_lock_irqsave | 14 | native_kfunc_permission |
| phys_base | 10 | missing_extern_variable_btf |
| __static_call_return | 5 | unavailable_native_import |

Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `results/m2-repin-global-vars-20261005/producer/report/import-hubs.tsv`.

Native kfunc permission rejections: 322 load cases.

Round `e89cec600f66`; raw `results/m2-repin-global-vars-20261005/producer/report`. Substituted 19, exercised 17, compiled calls 3881; executed-call share unmeasured (no trace denominator); first divergence -1. Workload oracle passed.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-repin-global-vars-20261005/producer/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-repin-global-vars-20261005/producer/report/summary.json`, `results/m2-repin-global-vars-20261005/producer/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

### current measured report

**End-to-end running: not yet measured.** Stock-load checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| load | native_kfunc_permission (320); other_verifier_or_interleaved (174); typed_container_offset (47); … | 686 |
| codegen | <inline asm>:1:2: error: invalid register/token name (53); call_argument_limit (39); bpf_stack_limit (21); … | 178 |
| entry | LLVM ERROR: publish_entry_nonstruct_pointer_result (26); native_btf_function_count_0 (18); native_argument_count (17); … | 71 |
| resolve | extern_btf_type_mismatch (30); missing_extern_variable_btf (10); missing_extern_function_btf (1) | 41 |
| extract | unavailable_native_import (11) | 11 |
| lower | opt: /workspaces/repository/.build/r-c775-route/unified/units/units/11176.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1); opt: /workspaces/repository/.build/r-c775-route/unified/units/units/11184.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1) | 2 |
| link | libbpf_call_relocation (1) | 1 |
| Pending substitution | Stock loaded; not yet substituted | 19 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| _raw_spin_lock | 31 | native_kfunc_permission |
| _raw_spin_lock_irqsave | 11 | native_kfunc_permission |
| __static_call_return | 5 | unavailable_native_import |
| do_getname | 5 | native_kfunc_permission |
| init_mm | 5 | missing_extern_variable_btf |

Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `results/m2-repin-global-vars-20261005.tar.gz/current/report/import-hubs.tsv`.

Native kfunc permission rejections: 320 load cases.

Stock-load checkpoint `e89cec600f66`; raw `results/m2-repin-global-vars-20261005.tar.gz/current/report`. No completed KVM BusyBox oracle. Stock loads measured; substitution and execution are unmeasured.

Compared with `results/m2-repin-global-vars-20261005.tar.gz/producer/report`: compiler candidates 747 → 747 (gained 0, lost 0); stock loads 19 → 19 (+0); running not comparable; execution unmeasured in at least one report. Changed known first outcomes 93; roots pending comparison 0; raw `results/m2-repin-global-vars-20261005.tar.gz/current/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-repin-global-vars-20261005.tar.gz/current/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-repin-global-vars-20261005.tar.gz/current/report/summary.json`, `results/m2-repin-global-vars-20261005.tar.gz/current/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

### projection measured report

**End-to-end running: not yet measured.** Stock-load checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| load | native_kfunc_permission (314); other_verifier_or_interleaved (173); typed_container_offset (47); … | 676 |
| codegen | <inline asm>:1:2: error: invalid register/token name (51); call_argument_limit (38); bpf_stack_limit (21); … | 174 |
| entry | LLVM ERROR: publish_entry_nonstruct_pointer_result (26); native_btf_function_count_0 (18); native_argument_count (15); … | 69 |
| resolve | extern_btf_type_mismatch (30); missing_extern_variable_btf (9); missing_extern_function_btf (1) | 40 |
| extract | unavailable_native_import (11) | 11 |
| lower | opt: /workspaces/repository/.build/r-c775-route/unified/units/units/11176.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1); opt: /workspaces/repository/.build/r-c775-route/unified/units/units/11184.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1) | 2 |
| link | libbpf_call_relocation (1) | 1 |
| Pending build | No compiler outcome yet | 2 |
| Pending substitution | Stock loaded; not yet substituted | 19 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| _raw_spin_lock | 31 | native_kfunc_permission |
| _raw_spin_lock_irqsave | 10 | native_kfunc_permission |
| __static_call_return | 5 | unavailable_native_import |
| do_getname | 5 | native_kfunc_permission |
| init_mm | 5 | missing_extern_variable_btf |

Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `results/m2-repin-global-vars-20261005.tar.gz/projection/report/import-hubs.tsv`.

Native kfunc permission rejections: 314 load cases.

Retained compiler table: 992 of 1009 rows join this cohort; 17 outside it, 2 missing. This projection does not establish a fresh matching-image build.

Stock-load checkpoint `e89cec600f66`; raw `results/m2-repin-global-vars-20261005.tar.gz/projection/report`. No completed KVM BusyBox oracle. Stock loads measured; substitution and execution are unmeasured.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-repin-global-vars-20261005.tar.gz/projection/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-repin-global-vars-20261005.tar.gz/projection/report/summary.json`, `results/m2-repin-global-vars-20261005.tar.gz/projection/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

## 2026-10-05: current39fdd pin and archive collision repair

# Current canonical input handoff: 39fdd90f8

R, I, S, P, U, Q, V and LK: canonical.json now selects
`/workspaces/canonical/20261005-39fdd90f8/`, committed kernel
`39fdd90f8a0aaa2008278e513fd6e43bc585cb33`, stock Linux7.1.8, LLVM18.1.3.
Four-vCPU KVM BusyBox trace: **981 exact roots /106,423 events**, zero loss,
20,960 matching IR definitions. Image, optimized linked IR, full matching
linker map, vmlinux/BTF, config, System.map, raw trace, feature bits, native
symbols, services, actual KOperation IDs and cc0b libbpf persist on the PVC.
Native toolchain1663a9f6 includes I5f847271 LLVM C++ scalar metadata emission;
private patched paholev1.31 yields9,451 VARs/ten DATASECs. This includes
current-at-freeze L1 fault/lease services and S39fdd's aggregate stack marshaling.
Native provider code is still produced by upstream Kbuild, not Python.

Actual fault32961; typed enter/exit38708/38713; context export/free38692/38693;
pointer result32962. Use services.tsv/koperation-ids.tsv from this pin;
compiler_barrier33033/current_task33035/INVLPG33036. No generated native
tracing-import authority table is embedded in this minimal pin; composition
supplies its instrumented variant. No authority or verification is weakened.

Previous994/107,116 cohort is archived separately at
cohorts/994-20261005-6dffecb30-5f847271/. The archive publisher now keys by
cohort name, preventing the observed same-count/same-kernel collision with
the older994/106,494 cohort in cohorts/994-6dffecb30/. Regression and actual
publication preserve both. All fresh runners should select canonical.json;
frozen producers must explicitly retain their original cohort.

## Unchanged current real-entry object control

All747 completed c775/e89cec60 objects stock-loaded in a four-vCPU/3GiB guest:
**19 admitted /41 BTF-resolution /686 verifier-load /one libbpf relocation**,
zero ELF-open/pending cases; QEMU0/complete guest end. No bindings/execution.
Same exact objects versus the preceding6d/I pin: compiled747→747,admitted19→19
(identical names),resolve41→41,load686→686,link1→1; missing fault0. Nine first
outcomes change: eight KOperation-permission→other/interleaved, one reverse.
Literal BTF operation IDs shifted; this is input drift, not a semantic gain.
Resolution split: extern type mismatch30/missing VAR10/missing FUNC1.
Leading verifier classes: denied native kfunc320,other/interleaved181,
typed container offsets47,KOperation permission38,unsupported call ABI24.
Hubs _raw_spin_lock31 and _raw_spin_lock_irqsave11 permission; init_mm5 missingVAR.
All original failures and names remain in current/report/end-to-end.tsv;
full hubs and paired changes are in import-hubs.tsv/changes.tsv.

New981 cohort projection:980/1009 producer rows join, **727 emitted /19 admitted**;
29 prior roots excluded, one current root missing (init_once.15495).
First stages:load670/codegen172/entry68/resolve37/extract11/lower2/link1,
pending build1/substitution19. Permission311; other/interleaved179;
container45; KOperation permission35; extern type mismatch27.
This is not a matching-source build. Rebuild once using this manifest and
its actual IDs, check those real entries and compose every accepted entry.
The new pin's end-to-end count remains unmeasured.

## Latest completed composed result and movement

Sole running headline **16/1,009 on frozen c775/e89cec60**, Rcabdff8f:
747 emitted,19 admitted/reloaded/bound,17 exercised,3,881 compiled calls,
17 sigaction_compat_abi fallbacks excluded and two uncalled providers excluded.
Native/composed stdout identical,divergence-1,guest/QEMU0. Share/import counts
unknown; do not divide by the separate trace window. Arena compat isolates,
not verifies; no general equivalence or arbitrary replay proof is claimed.
Full completed first-stage clusters stay in producer/report/, independently
redecoded by M2 last round; original results/r-unified-c775-20261005.tar.gz.
Later compiler840a1be8 caller-observation changes are excluded from e89 objects.

This round's paired stock control changes compiled/admitted **+0/+0**;
composed delta unmeasured. The archive repair itself changes all counts
**+0/+0/+0**, protects distinct measured inputs, and passes53 host reporting
regressions (fixtures are not execution evidence). Removed Python paths0/82,
none restored/copied/called. No shared kernel/gitlink edits by M2.
Before build: only one owned active Kbuild, completed M2 results compressed.
Build reused it with two jobs; completed guest copies/object hardlinks retired;
large image/IR only on PVC. Raw results/m2-repin-39fdd-20261005.tar.gz.


### current measured report

**End-to-end running: not yet measured.** Stock-load checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| load | native_kfunc_permission (320); other_verifier_or_interleaved (181); typed_container_offset (47); … | 686 |
| codegen | <inline asm>:1:2: error: invalid register/token name (53); call_argument_limit (39); bpf_stack_limit (21); … | 178 |
| entry | LLVM ERROR: publish_entry_nonstruct_pointer_result (26); native_btf_function_count_0 (18); native_argument_count (17); … | 71 |
| resolve | extern_btf_type_mismatch (30); missing_extern_variable_btf (10); missing_extern_function_btf (1) | 41 |
| extract | unavailable_native_import (11) | 11 |
| lower | opt: /workspaces/repository/.build/r-c775-route/unified/units/units/11176.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1); opt: /workspaces/repository/.build/r-c775-route/unified/units/units/11184.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1) | 2 |
| link | libbpf_call_relocation (1) | 1 |
| Pending substitution | Stock loaded; not yet substituted | 19 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| _raw_spin_lock | 31 | native_kfunc_permission |
| _raw_spin_lock_irqsave | 11 | native_kfunc_permission |
| __static_call_return | 5 | unavailable_native_import |
| do_getname | 5 | native_kfunc_permission |
| init_mm | 5 | missing_extern_variable_btf |

Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `results/m2-repin-39fdd-20261005.tar.gz/current/report/import-hubs.tsv`.

Native kfunc permission rejections: 320 load cases.

Stock-load checkpoint `e89cec600f66`; raw `results/m2-repin-39fdd-20261005.tar.gz/current/report`. No completed KVM BusyBox oracle. Stock loads measured; substitution and execution are unmeasured.

Compared with `results/m2-repin-39fdd-20261005.tar.gz/previous/current/report`: compiler candidates 747 → 747 (gained 0, lost 0); stock loads 19 → 19 (+0); running not comparable; execution unmeasured in at least one report. Changed known first outcomes 9; roots pending comparison 0; raw `results/m2-repin-39fdd-20261005.tar.gz/current/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-repin-39fdd-20261005.tar.gz/current/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-repin-39fdd-20261005.tar.gz/current/report/summary.json`, `results/m2-repin-39fdd-20261005.tar.gz/current/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

### projection measured report

**End-to-end running: not yet measured.** Stock-load checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| load | native_kfunc_permission (311); other_verifier_or_interleaved (179); typed_container_offset (45); … | 670 |
| codegen | <inline asm>:1:2: error: invalid register/token name (49); call_argument_limit (38); bpf_stack_limit (21); … | 172 |
| entry | LLVM ERROR: publish_entry_nonstruct_pointer_result (26); native_btf_function_count_0 (17); native_argument_count (15); … | 68 |
| resolve | extern_btf_type_mismatch (27); missing_extern_variable_btf (9); missing_extern_function_btf (1) | 37 |
| extract | unavailable_native_import (11) | 11 |
| lower | opt: /workspaces/repository/.build/r-c775-route/unified/units/units/11176.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1); opt: /workspaces/repository/.build/r-c775-route/unified/units/units/11184.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1) | 2 |
| link | libbpf_call_relocation (1) | 1 |
| Pending build | No compiler outcome yet | 1 |
| Pending substitution | Stock loaded; not yet substituted | 19 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| _raw_spin_lock | 31 | native_kfunc_permission |
| _raw_spin_lock_irqsave | 10 | native_kfunc_permission |
| __static_call_return | 5 | unavailable_native_import |
| do_getname | 5 | native_kfunc_permission |
| init_mm | 5 | missing_extern_variable_btf |

Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `results/m2-repin-39fdd-20261005.tar.gz/projection/report/import-hubs.tsv`.

Native kfunc permission rejections: 311 load cases.

Retained compiler table: 980 of 1009 rows join this cohort; 29 outside it, 1 missing. This projection does not establish a fresh matching-image build.

Stock-load checkpoint `e89cec600f66`; raw `results/m2-repin-39fdd-20261005.tar.gz/projection/report`. No completed KVM BusyBox oracle. Stock loads measured; substitution and execution are unmeasured.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-repin-39fdd-20261005.tar.gz/projection/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-repin-39fdd-20261005.tar.gz/projection/report/summary.json`, `results/m2-repin-39fdd-20261005.tar.gz/projection/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

## 2026-10-05: dc7 pin, frozen native toolchain, and current6d composed round

# Current canonical input handoff: dc7d3232d

R, I, S, P, U, Q, V and LK: canonical.json now selects
`/workspaces/canonical/20261005-dc7d3232d/`, kernel
`dc7d3232d82fe19324a9d2057a6edd13ba373ae6`, stock Linux7.1.8, LLVM18.1.3.
Four-vCPU KVM BusyBox: **992 exact roots /106,797 events**, zero loss,
20,960 matching IR definitions. Image, optimized linked IR, full matching
linker map, vmlinux/BTF, config, System.map, trace, actual features, native
symbols, services, operation IDs and cc0b libbpf stay on PVC.
Previous981/106,423 cohort:cohorts/981-20261005-39fdd90f8/.
Every fresh runner should use this manifest; name frozen cohorts explicitly.

Includes current-at-start L1 fault/lease/context/reference services, aggregate
stack marshaling and dc7d's typed-pointer return channel. Private committed
0cb378f0 LLVM plugin and patched paholev1.31 emit **9,454 VARs /ten DATASECs**.
Real prefix/allocation bytes: init_mm1216/1224,init_struct_pid128/144,
bpf_empty_prog_array16/40. These three initialized flexible-array VARs are
now embedded in the booted native BTF; no detached metadata substitutes for it.
Actual fault32961; typed enter/exit38709/38714; context export/free38693/38694;
pointer result32962. Use image services.tsv/koperation-ids.tsv, not other IDs.
Later kerneldd9ff6c42 and the shared uncommitted scalar-narrowing pass are
excluded. This minimal pin has no generated native tracing-import authority
include; composition uses its instrumented native variant.

## Repaired native build and retained attempt

The first, unpublished attempt linked the image with scalar_declarations10
but replayed IR after the shared native LLVM plugin changed to add58 narrowed
scalar definitions. Raw native-unfrozen/ retains the differing logs. It was
never published or booted as the canonical image. The corrected refresh uses
one private plugin compiled from committed0cb378f0 source for both links;
both report scalar_declarations10. The private encoder contains I0cb's patch.

refresh-pin.py now accepts --pahole, regenerating native BTF when an encoder
is explicitly selected, and --native-var-plugin, using the same frozen binary
for image and IR links. The latter also invalidates the cached full-LTO object;
removing final BTF alone cannot update native debug metadata. This addresses
the observed shared-plugin race and earlier cached-BTF failure. It emits no
source/IR/ELF; LLVM/upstream Kbuild/pahole still produce those artifacts.
One owned Kbuild variant reused with two jobs; no shared kernel/gitlink edits.

## Latest current-object compatibility load

R's newer full994-root compiler round completed during this refresh. All
**751 exact objects**, C++cabdff8f, were frozen and stock-loaded in four-vCPU/
3GiB KVM: **19 admitted /seven BTF-resolution /724 verifier-load /one libbpf
relocation**, zero ELF-open/pending; QEMU0/complete guest end. No bindings or
source execution in this control. Admission names are identical to R's image.
Paired same objects:compiled751→751,admitted19→19,resolve6→7,load725→724,link1.
Six resolution failures are missing VARs; the added one is missing FUNC
pcpu_block_refresh_hint. Missing fault0 and BTF type-mismatch0.
Leading verifier classes:denied native kfunc306,other/interleaved185,
scalar dereference76,container offset44,KOperation permission33.
Permission321→306 is not a grant: operation IDs/image authority differ and
first failures move.66 first outcomes change including composition records
becoming pending substitution. Actual failures/names stay in current/report/.
Hubs _raw_spin_lock26,_raw_spin_lock_irqsave10,kmem_cache_alloc_noprof10.
Cross-image admission is compatibility evidence, not an intended-effect proof.

Current992 projection:986/994 source rows, **748 emitted /19 admitted**,
eight prior roots excluded/six missing. First stages:load722/codegen158/
entry67/resolve6/extract11/lower2/link1,pending build6/substitution19.
Native permission305. Missing names are explicit in summary.json. This is
not a matching-source rebuild. Rebuild once against this pin and its actual
operation IDs before composition; new-pin running remains unmeasured.

## Latest independently decoded composed oracle

R's completed6d/cabd round is **16 clean running /994 roots**:751 emitted,
19 stock admitted/reloaded/bound,17 exercised,3,818 compiled calls,
17 sigaction_compat_abi fallback calls excluded; kernfs_active and
tracefs_d_revalidate uncalled/excluded. Native/composed stdout identical,
first divergence-1,guest/QEMU0. Call share/import totals unknown. Arena compat
isolates,not verifies; no general equivalence or arbitrary replay proof.
Actual instrumented native image SHA256
fe1c96e094658c523ae17f3883a434447fa567cd4a10b4c72145873c7e09fbd1;
source cohort20261005-6dffecb30, kernel6dffecb30. Frozen compiler config,
raw stock/composed wire logs, commands and independently decoded report are
retained in producer-current/. Do not relabel it as the new992 cohort.
Completed stages:load725/codegen160/entry70/resolve6/extract11/lower2/link1/
workload3/running16. Largest classes:native permission321,other180,
scalar dereference83,invalid assembly register54,container47. Hubs
_raw_spin_lock28,_raw_spin_lock_irqsave13,kmem_cache_alloc_noprof11.
Versus previousc775:747→751 compiled,19→19 admitted,16→16 clean running.
Cohort/recipe/runtime changed; this is not an isolated compiler-rule gain.

Reporting/refresh repair alone:+0 compiled/+0 admitted/+0 running.
New-pin same-object control:+0/+0; composed unmeasured.53 reporting tests pass;
0/82 removed Python paths present, none restored/copied/called. Completed raw
compressed; owned guest copies and object hardlinks retired; large image/IR
only on PVC. Raw results/m2-repin-dc7d-20261005.tar.gz.


### producer-current measured report

**End-to-end running: 16/994**

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| load | native_kfunc_permission (321); other_verifier_or_interleaved (180); scalar_dereference (83); … | 725 |
| codegen | <inline asm>:1:2: error: invalid register/token name (54); call_argument_limit (39); bpf_stack_limit (21); … | 160 |
| entry | LLVM ERROR: publish_entry_nonstruct_pointer_result (26); native_btf_function_count_0 (18); native_argument_count (16); … | 70 |
| extract | unavailable_native_import (11) | 11 |
| resolve | missing_extern_variable_btf (6) | 6 |
| workload | not_exercised (2); native_fallback (1) | 3 |
| lower | opt: /workspaces/repository/.build/r-6dff-route/unified/units/units/11176.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1); opt: /workspaces/repository/.build/r-6dff-route/unified/units/units/11184.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1) | 2 |
| link | libbpf_call_relocation (1) | 1 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| _raw_spin_lock | 28 | native_kfunc_permission |
| _raw_spin_lock_irqsave | 13 | native_kfunc_permission |
| kmem_cache_alloc_noprof | 11 | native_kfunc_permission |
| __static_call_return | 5 | unavailable_native_import |
| do_getname | 5 | native_kfunc_permission |

Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `results/m2-repin-dc7d-20261005.tar.gz/producer-current/report/import-hubs.tsv`.

Native kfunc permission rejections: 321 load cases.

Round `cabdff8f5a6e`; raw `results/m2-repin-dc7d-20261005.tar.gz/producer-current/report`. Substituted 19, exercised 17, compiled calls 3818; executed-call share unmeasured (no trace denominator); first divergence -1. Workload oracle passed.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-repin-dc7d-20261005.tar.gz/producer-current/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-repin-dc7d-20261005.tar.gz/producer-current/report/summary.json`, `results/m2-repin-dc7d-20261005.tar.gz/producer-current/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

### current measured report

**End-to-end running: not yet measured.** Stock-load checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| load | native_kfunc_permission (306); other_verifier_or_interleaved (185); scalar_dereference (76); … | 724 |
| codegen | <inline asm>:1:2: error: invalid register/token name (54); call_argument_limit (39); bpf_stack_limit (21); … | 160 |
| entry | LLVM ERROR: publish_entry_nonstruct_pointer_result (26); native_btf_function_count_0 (18); native_argument_count (16); … | 70 |
| extract | unavailable_native_import (11) | 11 |
| resolve | missing_extern_variable_btf (6); missing_extern_function_btf (1) | 7 |
| lower | opt: /workspaces/repository/.build/r-6dff-route/unified/units/units/11176.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1); opt: /workspaces/repository/.build/r-6dff-route/unified/units/units/11184.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1) | 2 |
| link | libbpf_call_relocation (1) | 1 |
| Pending substitution | Stock loaded; not yet substituted | 19 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| _raw_spin_lock | 26 | native_kfunc_permission |
| _raw_spin_lock_irqsave | 10 | native_kfunc_permission |
| kmem_cache_alloc_noprof | 10 | native_kfunc_permission |
| __static_call_return | 5 | unavailable_native_import |
| do_getname | 5 | native_kfunc_permission |

Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `results/m2-repin-dc7d-20261005.tar.gz/current/report/import-hubs.tsv`.

Native kfunc permission rejections: 306 load cases.

Stock-load checkpoint `cabdff8f5a6e`; raw `results/m2-repin-dc7d-20261005.tar.gz/current/report`. No completed KVM BusyBox oracle. Stock loads measured; substitution and execution are unmeasured.

Compared with `results/m2-repin-dc7d-20261005.tar.gz/producer-current/report`: compiler candidates 751 → 751 (gained 0, lost 0); stock loads 19 → 19 (+0); running not comparable; execution unmeasured in at least one report. Changed known first outcomes 66; roots pending comparison 0; raw `results/m2-repin-dc7d-20261005.tar.gz/current/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-repin-dc7d-20261005.tar.gz/current/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-repin-dc7d-20261005.tar.gz/current/report/summary.json`, `results/m2-repin-dc7d-20261005.tar.gz/current/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

### projection measured report

**End-to-end running: not yet measured.** Stock-load checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| load | native_kfunc_permission (305); other_verifier_or_interleaved (184); scalar_dereference (76); … | 722 |
| codegen | <inline asm>:1:2: error: invalid register/token name (54); call_argument_limit (38); bpf_stack_limit (21); … | 158 |
| entry | LLVM ERROR: publish_entry_nonstruct_pointer_result (26); native_btf_function_count_0 (16); native_argument_count (15); … | 67 |
| extract | unavailable_native_import (11) | 11 |
| resolve | missing_extern_variable_btf (5); missing_extern_function_btf (1) | 6 |
| lower | opt: /workspaces/repository/.build/r-6dff-route/unified/units/units/11176.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1); opt: /workspaces/repository/.build/r-6dff-route/unified/units/units/11184.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1) | 2 |
| link | libbpf_call_relocation (1) | 1 |
| Pending build | No compiler outcome yet | 6 |
| Pending substitution | Stock loaded; not yet substituted | 19 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| _raw_spin_lock | 26 | native_kfunc_permission |
| _raw_spin_lock_irqsave | 10 | native_kfunc_permission |
| kmem_cache_alloc_noprof | 10 | native_kfunc_permission |
| __static_call_return | 5 | unavailable_native_import |
| do_getname | 5 | native_kfunc_permission |

Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `results/m2-repin-dc7d-20261005.tar.gz.tar.gz/projection/report/import-hubs.tsv`.

Native kfunc permission rejections: 305 load cases.

Retained compiler table: 986 of 994 rows join this cohort; 8 outside it, 6 missing. This projection does not establish a fresh matching-image build.

Stock-load checkpoint `cabdff8f5a6e`; raw `results/m2-repin-dc7d-20261005.tar.gz.tar.gz/projection/report`. No completed KVM BusyBox oracle. Stock loads measured; substitution and execution are unmeasured.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-repin-dc7d-20261005.tar.gz.tar.gz/projection/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-repin-dc7d-20261005.tar.gz.tar.gz/projection/report/summary.json`, `results/m2-repin-dc7d-20261005.tar.gz.tar.gz/projection/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.

## M2 current-kernel re-pin dd9ff6c42 (2026-10-05)

Canonical inputs now select `/workspaces/canonical/20261005-dd9ff6c42/`:
1,009 exact executed functions /107,020 events, zero overruns/drops/unjoined,
20,960 matching IR definitions; four-vCPU KVM stock Linux7.1.8 /LLVM18.1.3.
Current kerneldd9ff6c42 includes BTF-word-sized checked contexts and L1
fault/lease/context/reference services. The same private committed0cb378f0
LLVM plugin and patched paholev1.31 produced image and retained optimized IR;
both native metadata links report scalar_declarations10. Later I0865 scalar
narrowing excluded. BTF9,454 VARs/ten DATASECs. Actual service/operation IDs,
image/map/IR/BTF/config/features/symbols/trace retained on PVC; prior992 archived.

Same751 cabd objects, frozen source994, stock KVM:19 admitted/seven resolve/
724 verifier-load/one libbpf relocation. Versus previousdc7:compiled0/admitted0,
identical names, zero changed first-failure outcomes. Resolve six missingVARs
and pcpu_block_refresh_hint FUNC; missing fault0. Leading load classes:native
permission306,other/interleaved185,scalar dereference76,container44,KOp33.
Hubs spin_lock26/irqsave10/kmem_cache_alloc10. No generated native-import
authority in minimal pin; this is compatibility,not intended-effect execution.

Canonical1009 projection:980/994 source rows,743 emitted/19 admitted,
14 excluded/29 missing; load717/codegen157/entry67/resolve6/extract11/lower2/
link1,pending build29/substitution19. Native permission301. No matching-source
rebuild. Latest completed running stays16/994,751 compiled/19 admitted,
17 exercised,3,818 calls,17 fallbacks excluded,stdout identical/divergence-1;
new-pin running/delta unmeasured. Arena compat isolates,not verifies.

Operational canonical manifest/table and R/I/S/P/U/Q/V/LK handoff updated;
0/82 removed Python paths present, none restored/copied/called. Completed raw
compressed, temporary guest copies and owned object hardlinks removed; one
active private kernel build, two jobs. Raw `results/m2-repin-dd9ff-20261005.tar.gz` contains complete
native build/trace/feature/load/report logs and frozen comparison inputs.

## M2 measures committed narrowed-scalar image metadata (2026-10-05)

Operational canonical inputs now select
`/workspaces/canonical/20261005-dd9ff6c42-0865d17a/`: same kernel dd9ff6c42,
private committed LLVM plugin 0865d17a, unchanged 0cb pahole v1.31 encoder.
Image and retained IR both report ten declarations / 58 narrowed definitions.
All image/IR/map/BTF/config/features/symbols/services/operation IDs stay on PVC.
Four-vCPU KVM trace: 1,027 exact functions / 109,731 calls, zero loss or
unjoined roots, 20,960 IR definitions. Previous 1,009 cohort archived by
cohort identity. Native BTF: 9,512 VARs / ten DATASECs. Both previously absent
vmap_zone_size and warn_setuid_and_fcaps_mixed.warned now have one-byte
VARs and real extents. Actual native observations are retained.

Same 751 cabd objects/source 994, four-vCPU/3GiB stock guest: 19 admitted /
five BTF-resolution / 726 verifier-load / one libbpf relocation. Identical
admission names; compiled/admitted 0/0 movement. Resolve 7→5, load 724→726:
find_vmap_area now fails native spin-lock permission; cap_bprm_creds_from_file
now fails the unsupported _printk variadic ABI. Four missing VARs and one
missing FUNC remain; missing fault/type-mismatch zero. Native permission 307,
other/interleaved 206, scalar dereference 76, container offset 44. Hubs spin
lock 27 / irqsave 10 / kmem cache alloc 10. There are 29 changed first outcomes:
two resolve→load, 27 load-class changes. Actual numeric operation IDs changed;
no permission/effect gain is inferred from cross-image old-ID loads.

New-cohort projection: 991/994 source rows, 750 emitted / 19 admitted,
three excluded / 36 missing; load 725 / codegen 160 / entry 68 / resolve five /
extract eleven / lower two / link one / pending build 36 / substitution 19.
This is not a matching-source rebuild. Later P/LK/I landings and R's active
round remain separate. Latest completed clean running remains 16/994,
751 compiled / 19 admitted / 17 exercised, 3,818 calls / 17 fallback calls,
stdout identical / divergence -1; new-pin composed count and delta unmeasured.
Arena compat isolates, not verifies. No M2 kernel/verifier/source edits.

Current inputs, STATUS and R/I/S/P/U/Q/V/LK handoff published. Removed Python
paths present 0/82, none restored/copied/called; only orchestration/reporting
Python used. One active owned kernel build reused, two jobs; completed raw
compressed and own guest/object copies retired. Raw `results/m2-repin-narrow-20261005.tar.gz`.

## M2 names observed verifier diagnostics (2026-10-05)

The owned generic report adapter now splits literal stock-verifier errors
for a non-function kernel BTF ID, recursive BPF call and the kernel-call
limit. It changes diagnostic labels only, preserves raw detail, leaves
extern BTF resolution separate and infers no stale-ID or permission cause.
All counts/stages are rechecked by replaying actual four-vCPU KVM logs.

Latest narrow-pin unchanged-object control remains 751 compiled / 19
admitted / five BTF-resolution / 726 verifier-load / one relocation. Within
load: native permission 307; BTF ID not a function 39; recursive calls 19;
kernel-call limit five; other/interleaved 206→143. 63 labels change, no
first stage or admission names change. Canonical1027 projection remains
750 emitted / 19 admitted, three excluded / 36 missing; other 205→142.
No matching-source build or composed execution on that pin is inferred.

Completed6d/cabd replay remains 16/994 clean running, 751 compiled / 19
admitted and bound / 17 exercised / 3,818 compiled calls; 17 fallbacks and
two uncalled bindings excluded; stdout identical / divergence -1. Its
21 recursion and five call-limit failures now have explicit classes;
other 180→154, all stage counts and admission names unchanged. Reporting
movement compiled/admitted/clean running 0/0/0;53 host reporting tests pass.
No new guest claimed. Arena compat isolates,not verifies. Canonical pin
`/workspaces/canonical/20261005-dd9ff6c42-0865d17a/` remains current; R's
new frozen round is still preparing. Removed Python paths present0/82,
none restored/copied/called; no product code generation in Python.

Raw `results/m2-verifier-clusters-20261005.tar.gz` contains source logs, frozen
build/cohort/cut inputs and paired before/after reports. One active private
M2 kernel build retained; no rebuild needed, completed evidence compressed.

## M2 measures the complete-array pin and completed dd9 oracle (2026-10-05)

Lane I's committed complete assembly-array metadata (`498d8caf`) publishes
`/workspaces/canonical/20261005-dd9ff-i-arrays/`: current committed kernel
dd9ff6c42 with L1 fault/lease/context services, matching image/optimized IR/
map/BTF/config, lossless four-vCPU KVM trace, **1,062 roots /119,085 events**.
9,517 native VARs /ten DATASECs /zero overlaps; full native BTF passes stock
BTF_LOAD. M2 reuses that completed pin, avoiding another native build.

The generic report adapter now labels stock logs whose only retained tail
is a BPF instruction as instruction_at_verifier_log_end. It preserves the
literal diagnostic, first stage and every outcome; it infers no rejection
cause from the opcode. Existing specific failures take priority. Two real
atomic/store log tails extend the normalization test;53 reporting tests pass.
Replay of the old6d/cabd composed oracle changes145 previously-other labels,
other154→9, with compiled/admitted/clean running and all stages unchanged:
751/19/16,17 exercised,3,818 compiled calls,17 fallbacks,divergence-1.

R's new frozen compiler eb543980 completes source1,009 on its instrumented
dd9 native image. Independently replayed actual stock/composed logs give
**16 clean running**,761 compiled /18 admitted and bound /17 exercised /
2,099 compiled calls. One uncalled binding and the function with17 sigaction
fallback calls receive no running credit. BusyBox stdout identical, first
divergence-1; no executed-call denominator measured. Stages:load736/codegen164/
entry70/running16/extract11/lower3/resolve7/workload2. Leading classes: native
permission249/container124/instruction-at-end116/scalar74; hubs spinlock24/
kmemcache10/irqsave8. Against prior994 cohort: compiled+10/admitted-1/clean0;
compiler, native image and cohort changed together, no isolated gain inferred.

After final admission retries, M2 froze all761 object bytes and loaded them
on the array pin in real four-vCPU/3GiB KVM, QEMU0 and complete guest end:
18 admitted /three BTF-resolution /740 verifier-load, no pending or ELF-open.
Admission names match R exactly. Five missing VAR first failures clear:
vmap_zone_size (three roots), narrowed warned and assembly init_top_pgt;
pcpu_block_refresh_hint is newly exposed as a missing FUNC. Remaining missing
VARs:__end_rodata,__per_cpu_start. Fault-service missing failures0.
Native permission238/container119/instruction-at-end110/scalar68/KOperation48/
other8. Paired compiled/admitted0/0, resolve7→3/load736→740. Authority and
numeric KOperation IDs differ between native variants; unchanged-object loads
are compatibility evidence, not intended-effect or composed execution proof.

Projection onto current1,062 selects997/1,009 retained roots:752 emitted /
18 admitted,12 excluded /65 missing. Stages:load731/codegen162/entry69/
extract11/lower3/resolve3/pending build65/substitute18; permission235,
container117/instruction-at-end109; hubs spinlock23/kmemcache9/irqsave6.
Full missing/excluded lists retained; no fresh matching-source build inferred.
Current-pin end-to-end running remains unmeasured. R/I/S/P/U/Q/V/LK handoff
updated; the next round must rebuild against actual current services and IDs.
Arena compat isolates, not verifies. Removed product Python paths0/82,
none restored/copied/called. No M2 kernel/verifier/source-generation changes.

Raw `results/m2-array-pin-round-20261005.tar.gz` retains native identities,
commands, immutable input tables, full old/new stock/composed wire logs,
per-function stages, clusters, hubs and reporting comparisons. One owned
active native build retained; completed guest/object copies retired,
completed raw compressed; images and large IR stay only on PVC.

## M2 keeps compiler failure clusters stable across rounds (2026-10-05)

The measurement adapter now groups three observed classes that were split
by incidental process addresses, root names or temporary unit paths:
llvm_stack_trace_tail (six codegen roots), dynamic_stack_allocation (three
codegen roots), invalid_no_cfi_record (three lower roots). The literal reason
and first stage remain unchanged in every per-function row. A stack-trace
tail provides no inferred LLVM crash cause; specific diagnostics still get
their own classes. Python only parses captured diagnostic reports, never
source/IR or ELF, and generates no product code.

54 host reporting regressions pass. Independent replay of the frozen dd9
completed stock/composed guests and current array-image stock guest preserves
all per-root outcomes, stage totals, admissions, call counts and oracle results.
Latest completed result remains16/1,009 clean running:761 compiled /18
admitted and bound /17 exercised /2,099 compiled calls /17 fallback calls;
BusyBox output identical, first divergence-1, call share unmeasured. Current
same-object array-pin control remains761/18 with resolve3/verifier-load740.
Canonical1,062 projection remains752/18,65 missing/12 excluded, permission235.
Reporting-only compiled/admitted/clean-running delta0/0/0. No new guest claimed.

The kernel remains dd9ff6c42 and the complete-array canonical path is unchanged.
Lane I's new full canonical unified round is building its instrumented native
image; no future result inferred. R/I/S/P/U/Q/V/LK handoff remains published.
Removed product Python paths0/82, none restored/copied/called. One owned M2
native build retained; no duplicate build or VM, completed evidence compressed.
Arena compat isolates,not verifies. Raw results/m2-stable-clusters-20261005.tar.gz
retains frozen canonical/source inputs, original stock/composed wire logs,
before/after reports, commands, classifier counts and row-preservation checks.

## M2 retires obsolete census entry points (2026-10-05)

A read-only dependency audit found retained M2 census entry points still
reaching deleted product helpers: load-frozen.py imported normalize_map_exports
and executed a whole-kernel Python driver from git history; run-current.sh
called that loader and run-committed-driver.py. The three clean, unused legacy
entry files are deleted, along with the obsolete mocked-launcher test. No
deleted generator was restored/copied/called, and no historical driver ran.
The remaining saved-table frontier report test passes;54 unified report tests
pass. Current KOperation documentation and R/I/S/P/U/Q/V/LK handoff point to
the committed C++ real-entry pipeline and runtime/run_native_round.py.

Current kernel remains dd9ff6c42 with dirty concurrent L1 work excluded. The
complete-array canonical pin remains1,062 roots/119,085 events; no redundant
image build or trace is needed. I's fresh matching cohort native image build
has finished; its full compile/stock/composed round continues. No unfinished
round earns execution credit. Latest completed oracle remains16/1,009 clean,
761 compiled/18 admitted,17 exercised/2,099 calls,17 counted fallback calls,
identical BusyBox output/divergence-1. Current same-object array-pin load remains
761/18,resolve3/verifier-load740. Removing obsolete entry points has measured
compiled/admitted/composed movement0/0/0; no new KVM execution is claimed.

Raw results/m2-retire-census-20261005.tar.gz retains the dependency audit,
tests, canonical manifest, restored-path snapshot0/82 and cited latest results.
One active owned kernel build remains; completed own evidence compressed,
large images/IR only on PVC. Arena compat isolates,not verifies.

## M2 repins current publication-retry kernel (2026-10-05)

The kernel advanced to committed636e0e8a3 (S's direct-slot retry serialized
with publication). M2 refreshes its existing private Kbuild from that commit
using two jobs, without touching the kernel submodule or verifier. The new
pin `/workspaces/canonical/20261005-636e0e8a3/` retains image,optimized linked
IR,map,ELF/BTF/config,System.map,actual features/symbols/service and operation
IDs,libbpf,trace,manifest and cohort. A matching four-vCPU KVM BusyBox trace
joins **990 functions /107,309 events**,zero unmatched/loss,to20,960 IR
definitions. Earlier1,062 cohort is archived; I/R's frozen rounds stay named.

Image and retained-IR links use one private committed498d8caf LLVM native
metadata plugin:10 scalar declarations/122 aggregate declarations/58 narrowed
definitions. The private patched paholev1.31 encoder includes retained
libdwarves dependencies; both encoder and LLVM snapshots also stay on PVC.
Native BTF remains9,517 VARs/ten DATASECs. No full-BTF BTF_LOAD fixture was
run separately on this pin; its actual boot/feature/stock-load guests are the
execution evidence. Services fault32986,typed enter/exit38749/38754,context
export/free38733/38734,pointer result32987;service/operation tables equal the
preceding array image. Future instrumented variants still need actual IDs.

The refresh harness now selects libraries beside an explicitly supplied
pahole. This addresses the observed old-R encoder executable resolving
pre-array-completion libdwarves from another directory. Host ldd confirms
all three private library paths. This round's native link used the equivalent
relocatable private wrapper; subsequent refreshes can supply the binary.
No Python source/IR/ELF generation or post-codegen repair is introduced.

All761 final eb543980 objects are recovered from R's validated binary archive,
with no deleted Python restored, and stock-loaded in four-vCPU/3GiB KVM:
**18 admitted /three BTF-resolution /740 verifier-load**,all761 cases complete,
QEMU0/guest end. Every source1,009 outcome is identical to preceding array
control;compiled761→761/admitted18→18,resolve3→3/load740→740,fault-missing0.
Remaining VARs __end_rodata/__per_cpu_start and FUNC pcpu_block_refresh_hint.
Largest classes permission238/container119/instruction-at-end110/scalar68/
KOperation48. This minimal image contains no generated native authority table.

Canonical990 projection joins985/1,009 source rows:741 emitted/18 admitted,
24 excluded/five missing;stages load720/codegen161/entry69/extract11/lower3/
resolve3/pending build5/substitute18. Permission232;hubs spinlock23/kmemcache9/
irqsave6. Full missing/excluded names retained. No fresh matching-source build,
binding or composition inferred. Latest composed remains16/1,009 on R's
frozen dd9 variant:761/18,17 exercised/2,099 calls/17 fallbacks,stdout identical,
divergence-1,share unknown. Supporting compiled/admitted movement0/0;new-pin
composed movement unmeasured. Arena compat isolates,not verifies.

54 reporting tests pass. R/I/S/P/U/Q/V/LK current input/encoder handoff and
canonical STATUS updated. Removed product Python paths0/82,none restored or
called. Raw `results/m2-repin-636e-20261005.tar.gz` retains native commands,
dependency diagnosis,trace/feature/load logs,inputs,per-root clusters/hubs and
comparison. One active owned kernel build reused;completed guest/object copies
retired,raw compressed;large images/IR only on persistent PVC.

## 2026-10-05 — retain the default compiler table on the current pin

The current636e pin lacked the unified runner's default p-source-table.tsv;
R/I had explicit overrides into an older pin. Retained that image-independent
rule input byte-for-byte on the current PVC and published compiler_rule_table.
measure-pin inherits it on subsequent repins; unified preparation follows the
manifest unless explicitly overridden. Two path tests pass; an actual current
manifest default resolves to the retained file and freezes990 cohort rows.
Latest cited KVM result is unchanged:761 emitted/18 admitted/three resolve/
740 verifier-load; clean running16/1009 on the previous completed R variant.
Compiled/admitted/running movement0/0/0. Current matching-source preparation
started with committed C++d3d7c33a, metadata498d8caf and retained encoder; raw
results/m2-unified-636e-20261005 remains in progress, with no new execution claim.
Prior completed evidence:results/m2-repin-636e-20261005.tar.gz. No removed
Python generator restored/copied/called; no source/IR text interpretation.

## 2026-10-05 — completed array comparisons and archive-aware measurement

R/I/S/P/U/Q/V/LK: the canonical selection remains990 roots on636e above.
R's frozen1,062-root array comparison completed:791 compiled/21 admitted and
bound/18 exercised and clean running,2,739 calls,zero fallbacks,three uncalled
bindings. BusyBox output identical,divergence-1;call share unknown. The paired
I round was791/19/16 on exactly the same cohort and byte-identical native
image:compiled/admitted/clean movement0/+2/+2. Machine.cpp,asm_lifter.h,
btf_types.cpp and loops.cpp differ;no individual pass gets isolated credit.

M2 froze every final R object from the completed binary archive and reloaded
all791 on the current636e canonical image in four-vCPU/3GiB KVM:21 admitted,
three BTF-resolution,767 verifier-load,all cases complete,QEMU0. Missing fault
failures0;VARs __end_rodata/__per_cpu_start,FUNC pcpu_block_refresh_hint remain.
Native permission249/container122/instruction at end113/scalar68/KOperation50.
Admission names match R. This reload installs no bindings and supplies no new
current-pin running count. I's same-image control admitted19/791,resolve3/load769.

Projection onto current990:988 rows selected,74 excluded,two missing,
745 emitted/20 admitted;load722/codegen161/entry68/extract11/lower3/resolve3/
pending build2/substitution20. Hubs spinlock23/kmemcache9/irqsave6;permission233.
Full names/outcomes retained. No fresh matching-source result inferred.

freeze-unified-round.py handles the observed race in which R retired its live
result directory during M2's copy. It reads completed report archives and
copies only final binary objects,streaming each object archive once. No deleted
generator or source/IR parser. Actual791-object KVM reload validates this path.
Raw results/m2-r-array-control-20261005.tar.gz and
results/m2-i-array-control-20261005.tar.gz retain the independent reports,
original stock/composed logs,commands and paired outcomes. Completed temporary
guests/objects removed;old M2 Kbuild/source retired(~2.4GB),R encoder libraries
retained. Current990 unified native build succeeded and component compilation
continues under .build/m2-unified-636e;actual compiler freeze isd3d7c33a.


## 2026-10-05 — repin pointer-return storage kernel09ec

R/I/S/P/U/Q/V/LK: use `/workspaces/canonical/20261005-09ec4fd40/`, committed
kernel09ec4fd40f614adb65cbc81cbcaf1ebb00695c9d, stock Linux7.1.8,
LLVM18.1.3. **1,008 exact executed roots /107,116 events**, lossless
four-vCPU/2GiB KVM trace,zero unmatched/drop/overrun. Image,matching optimized
linked IR,full linker map,ELF/BTF/config,System.map,features,symbols,services,
operation IDs,cohort andcompiler table are persistent on PVC. Previous990
cohort is archived;the in-progress636e/990 round keeps its frozen identity.

This pin includes S's pointer-return storage binding with the published role,
and current fault/lease/context services. Source was recreated from the
committed kernel after retiring the completed Kbuild;retained config copied,
build run at two jobs. Image/IR metadata agree:ten scalar declarations,122
aggregate declarations,58 narrowed definitions. Native BTF9,517 VARs/ten
DATASECs. No M2 kernel/verifier changes or deleted Python generator used.

Use retained498d8caf metadata and native-encoder/pahole wrapper with its
libdwarves dependencies. Actual service IDs:fault32985,typed enter/exit
38748/38753,context export/free38732/38733,pointer result32986. These differ
from636e;read actual IDs and addresses from each instrumented variant.
Minimal canonical image has no generated native tracing-import authority.

All791 unchanged final R49127d63 objects on source1,062 loaded in complete
four-vCPU/3GiB KVM:21 admitted,three BTF-resolution,767 verifier-load,QEMU0.
Missing fault failures0;VARs __end_rodata/__per_cpu_start and FUNC
pcpu_block_refresh_hint remain. Native permission249/container122/instruction
at end113/scalar68/KOperation50. Admission names match636e exactly;compiled/
admitted change0/0,16 first-reason details changed. No new-pin composition.

New1,008 projection:996 selected/66 excluded/12 missing,752 emitted/19 admitted;
load730/codegen162/entry68/extract11/lower3/resolve3/pending build12/substitute19.
Permission235;hubs spinlock23/kmemcache9/irqsave6. Full scopes and names retained;
this is not a matching-source rebuild. Latest completed clean running18/1,062
remains R's frozen array comparison(791 compiled/21 admitted/bound,18 exercised,
2,739 calls,zero fallbacks,identical output,divergence-1,share unknown).

Raw results/m2-repin-09ec-20261005.tar.gz retains actual build/trace/feature/load
commands and logs,input snapshots,per-root outcomes and paired control. The
refresh orchestrator now bootstraps retired sources/config rather than relying
on a retained Kbuild tree. Two default-input path tests pass. Temporary completed
objects/guests retired,evidence compressed,images/IR only on PVC. Current990
component compilation continues under .build/m2-unified-636e as a comparison.
Next:prepare the1,008 cohort with the latest committed C++ proof recipe and
compose every admission together. Arena compat isolates,not verifies.


## 2026-10-05: 9ac current-L1 repin and resumed full 990-root oracle

# Current canonical input handoff: 9acfc86b3 / current L1 context and aggregate entry

R/I/S/P/U/Q/V/LK: use `/workspaces/canonical/20261005-9acfc86b3/`, committed
kernel9acfc86b37cb0380423dd839b034a4c34e3bdbe9,stock Linux7.1.8,
LLVM18.1.3. **981 exact executed roots /105,863 events**, lossless
four-vCPU/2GiB KVM;CPU events24,727/7,379/48,031/25,726,zero unmatched/drop/overrun.
Image,matching optimized linked IR,full native linker map,ELF/BTF/config,
System.map,features,symbols,services,operation IDs,cohort,compiler table and
encoder dependencies are persistent on PVC. Previous1,008 cohort archived.
Image SHA85214f724cd247f6d1e7665d8f42b52f6cd7faf15d18febbee9b6833ca157dae.

Current fault/lease/pointer-return binding/aggregate entry and context support
are included. Generated context wrapper definitions/IDs are accepted by Kbuild;
the minimal pin has no cohort-specific generated tracing authority or wrappers.
Build an instrumented variant from the frozen recipe for composition. Source
was refreshed from committed git at two jobs;no M2 kernel/verifier change.
Image and retained IR metadata agree:ten scalar declarations,122 aggregate
declarations,58 narrowed definitions. Native BTF9,517 VARs/ten DATASECs,
375 DECL_TAGs/20,538 FUNCs. Retained metadata498d8caf and encoder dependencies.
Actual service IDs:fault32986,typed enter/exit38861/38866,context export/free
38845/38846,pointer result32987;read each instrumented variant's own IDs/addresses.

## Latest completed end-to-end oracle (frozen comparison)

The interrupted990-root M2 round is complete:compilerd3d7c33a/kernel636e,
763 built/21 admitted and bound together/20 clean running,4,606 compiled calls,
zero fallbacks. BusyBox output identical,divergence-1;both guests QEMU0 and all
cases complete. tracefs_d_revalidate is the sole uncalled binding. Counts
include control/background calls;call share and native import calls unmeasured.
First stages:load719/codegen144/entry69/extract11/lower3/resolve23/workload1.
Permission244/container119/instruction at log end117/scalar71. First native
hubs:_raw_spin_lock25,kmem_cache_alloc_noprof10,irqsave8;static-call import5.
Resolve prototype mismatches21 concentrate on acpi_thermal_zone_device_hot12,
bad_inode_permission4,bad_inode_set_acl3,anon_inode_setattr1,bad_inode_getattr1.
Two missing VARs remain. These diagnostic callees are typed-dispatch imports,
not evidence those native bodies ran during BusyBox.

Previous completed headline18/1,062 →20/990;compiled791→763/admitted21→21.
Among988 common roots,clean kernfs_active/reusable_anon_vma gained,no clean
loss. Source cohort/native image/C++ recipe changed;no isolated pass credit.
Resume orchestration retained764 completed rows unchanged and built226 remaining
roots through the recorded frozen recipe. Native Kbuild and completed C++
builds were reused;admission and composition consumed the same emitted objects.

## Current-pin unchanged-object controls

All763 final current M2 objects loaded in four-vCPU/3GiB KVM:22 admitted,
24 BTF-resolution,717 verifier-load,QEMU0/all763 cases/F_GUEST_END. Missing
fault names0. Resolve21 prototype mismatches/two missing VARs/one missing FUNC;
missing names __end_rodata/__per_cpu_start/pcpu_block_refresh_hint. First
classes:permission232/container114/instruction at end111/scalar65. Same objects
on the frozen instrumented image admitted21:choose_new_asid now clears the
unsupported aggregate return. Compiled delta0/admitted+1;no new-pin composition.
All791 final R49127d63 objects were also reloaded:22 admitted/three resolve/766
verifier-load,versus21/three/767 on09ec. Same admission gain;23 raw per-root first
outcomes changed. Actual completed guest evidence,not inferred L1 compatibility.

Current981 projection from M2 selects981/990,excludes9,missing0;755 emitted,
21 admitted. Load710/codegen143/entry69/resolve24/extract11/lower3/substitution21;
permission231,hubs spinlock23/kmemcache9/irqsave6. Excluded:do_softirq,
ksoftirqd_should_run,kvfree_rcu_cb,put_cred_rcu,rcu_accelerate_cbs_unlocked,
rcu_free_slab,rcu_segcblist_extract_done_cbs,tlb_remove_table_rcu,wakeup_preempt_fair.
This is an unchanged-object projection,not a matching-source rebuild.
R-object projection selects979/1,062,excludes83,missing2;737 emitted/20 admitted.
The missing names and complete per-root outcomes are retained in its report.

Raw results/m2-repin-9acf-20261005.tar.gz retains actual build/IR/map/trace/
feature and both stock controls,commands,frozen inputs,paired outcomes and asset
verification. results/m2-unified-636e-20261005.tar.gz retains actual full frozen
admission/composed guests,compiler rows/diagnostics/recipe,resume and counters.
Final763 objects are compressed in .build/m2-unified-636e/unified/objects.tar.gz.
Actual composed native inputs are retained under the preceding PVC pin's
unified-d3d7c33a/;completed cut bitcode and native Kbuild intermediates retired.
Temporary control objects/guests removed. Large IR/images remain outside results.
No removed generators restored/copied/called(0/82);Python only orchestrates and
reports. Two default-path tests pass;actual full resume and all KVM guests verify
this step. Next:prepare this981 cohort with current committed C++ proof landings
and compose every admission together. Arena compat isolates,not verifies.


## 2026-10-06: a402 re-pin, completed provider comparison and bounded reload


R/I/S/P/U/Q/V/LK: use **`/workspaces/canonical/20261005-a40256544/`**.
Committed kernel `a402565446f4d06a38165f0a8487f0b2f9a56fc5`, stock Linux7.1.8,
LLVM18.1.3. Built Oct5 and measured Oct6; the directory retains its build date.
**1,017 exact executed roots /106,409 events**, four-vCPU/2GiB real KVM;
CPU events25,975/11,513/7,386/61,535,zero unmatched/drop/overrun.
Image SHA86433a18a36d065125d4c1dc6d4c0b177e49e8edf08737e6ed70d3e4bb9173f0.
The published canonical.json/table and all twelve referenced asset hashes were
checked against PVC bytes. Previous981 cohort is archived in cohorts/.

The pin retains image,optimized linked IR,full native linker map,ELF/BTF/config,
System.map,actual features,native symbols,BTF functions,service/operation IDs,
cohort,compiler table,libbpf and encoder dependencies. Native BTF contains9,517
VARs/ten DATASECs/20,539 FUNCs/376 DECL_TAGs. Metadata plugin498d8caf retains
ten scalar declarations,122 aggregate declarations and58 narrowed definitions.
Current fault/lease/context/pointer-result/aggregate-entry and two-register
integer result services are included. Actual IDs:fault32989,typed enter38866,
exit38871,context export38850/free38851,pointer result32990. Read each composed
variant's own IDs and addresses. The minimal pin has no cohort-specific native
import authority/context wrappers; generate the instrumented variant from the
frozen C++ recipe for composition. No M2 submodule/verifier changes.

## Current-pin reload and canonical projection

All764 latest completed R objects were recovered unchanged from its final
object archive; producer compiler1b1817c1/source990/kernel636e. Full stock reload
on a402 gives **24 admitted /three BTF-resolution /737 verifier-load**.
Resolution:__end_rodata/__per_cpu_start missingVAR;pcpu_block_refresh_hint
missingFUNC. Fault-name failures0. Permission232/container114/instruction at
verifier-log end112/scalar dereference65;kernel BTF ID not FUNC39. The latter
is a real frozen-object/current-image incompatibility,not permission success.
The locked four-vCPU/2GiB run reaches F_GUEST_END,QEMU0,all764 cases;it matches
the earlier3GiB run on every first outcome. No composition on a402 is claimed.

Projection onto current1,017 selects986 source roots,excludes4 and leaves31
unbuilt. It gives761 emitted/23 admitted:load735/codegen143/entry69/resolve3/
extract11/lower2/pending_build31/pending_substitute23. Native permission231;
hubs:_raw_spin_lock23,kmem_cache_alloc_noprof10,irqsave6,static-call import5.
This reuses final objects;it is not a matching-source rebuild. Excluded roots:
do_softirq,ksoftirqd_should_run,rcu_accelerate_cbs_unlocked,rcu_watching_snap_save.
Full missing names and outcomes are in bounded/projection/summary.json and TSV.
Rebuild using current canonical.json and linked-ir.bc before claiming a current
cohort compiled/admitted/composed result.

## Latest completed composed oracle and paired movement

Independent replay of R's recorded final990 round:764 compiled/23 admitted
and bound together/**21 clean running**,5,242 compiled calls,zero fallbacks,
BusyBox output identical,divergence-1. Both actual guest logs complete/QEMU0.
Uncalled is_mergeable_anon_vma/tracefs_d_revalidate are excluded from running.
Compared against completed M2 d3d7c33a round on identical990 cohort/native image
SHAae10764a05ba4f7217dfed3beefbe6d4ad6782f4418b9cb4aa1a4e36d945638c:
compiled763→764(+alloc_pid),admitted21→23,clean20→21. Twenty-seven first outcomes
change;no pending comparison. Clean can_vma_merge_left/right gained while
is_mergeable_anon_vma became uncalled. Compiler recipe bundle differs;do not
attribute the whole gain to one pass. Source-body proof is required in every
admission;recorded composition consumes those same objects,not test probes.
Call share/native-import call totals remain unmeasured.
First stages:load739/codegen144/entry69/extract11/lower2/resolve2/workload2.
Leading load failures:permission244/container119/instruction-at-end118/scalar71.
Hubs:spinlock25/kmemcache11/irqsave8/static-call5. Arena compat isolates,not verifies.

## Reporting fix, memory limits and retained evidence

Import-hub reporting now recognizes prototype-incompatibility diagnostics.
Actual old M2 replay restores21 lost hub roots:acpi_thermal_zone_device_hot12,
bad_inode_permission4,bad_inode_set_acl3,anon_inode_setattr1,bad_inode_getattr1.
Compiler/admission/running delta from the reporting change is0/0/0;55 tests pass.
Removed generator snapshot0/82;no deleted Python restored,copied or called.
Only archived data/logs were recovered after restart,never generator files.

Future M2 native build and both link replays hold shared
/workspaces/.agent-state/locks/kernel-build.lock;make jobs must be1–4.
All M2 KVM launchers and feature capture hold shared kvm.lock with≤2GiB RAM.
The bounded stock reload verifies this envelope with the actual saved argv;
the original native build,feature capture and initial stock reload preceded
the new memory rules. No retrospective locked-build claim is made.
Only one active private Kbuild variant remains;final objects and completed
raw output are compressed,guest/current-object copies retired. Native assets
remain on PVC,large code/image data are absent from raw results.

Raw `results/m2-repin-a402-20261006.tar.gz` contains native build/LTO/map logs,
trace/cohort,features,producer inputs and stock/composed guest logs,paired
outcomes,initial and bounded reloads,tests and asset verification. Its recovered
Oct5 inputs are documented in continuation.json;partial Oct5 archive remains.
Next:matching1,017 rebuild through current C++ pipeline and all-admissions
composed KVM under the shared locks. Checkpoint/projection is not running.


## 2026-10-06: repair frozen unified compiler preparation

The current committed recipe080f2d11 stopped before cohort compilation because
prepare_unified.py omitted component_link/parameter_debug.h,used by the ABI
pass and subprogram metadata,and btf_storage_types.h,used by the BTF pass.
The orchestration now copies those exact committed headers,including the
relative locations required by its flattened translation units. Conditional
copies retain support for older recipes which predate those includes. No
source or IR is interpreted or rewritten by Python.

Actual full preparation now succeeds through all C++ shared plugins,native
identity tools,splitter and authority tool;two existing pin-input diagnostics
pass. The initial compiler diagnostics and exact commands are retained under
results/m2-unified-a402-20261006/. Source pin remains1017/a402;compiler080f2d11
and native metadata498d8caf are frozen. No function-level compiled/admitted/
running gain is assigned to successful tool preparation. Latest completed
oracle remains764/23/21;latest current-pin stock control764/24/three BTF-
resolution/737 verifier-load. The matching-source full native round is active
with two BPF workers,shared build/KVM locks and2GiB guests;prior23 admission
names are provider hints only,not old source/objects.


## 2026-10-06 — c850 persistent pin and durable pin worker

Reused the one active private Kbuild variant to refresh committed kernel
c850dcfc0ae0d7b8fd99dda80897db45b29bb5e2 with native metadata498d8caf.
Build and both link replays hold shared kernel-build.lock,make jobs2. Image,
optimized IR,full matching linker map,ELF/BTF/config remain on PVC at
/workspaces/canonical/20261006-c850dcfc0/. Real four-vCPU/2GiB trace and
feature guests hold shared kvm.lock. Lossless exact join:992 functions /
106,859 events,CPU69,689/8,748/7,586/20,836,zero unmatched/drop/overrun.
Image SHAaf42ee9a2eb1ce0f47de0d82f51c7af3ca5b1224a5927b5d6192319a88172cf0.
All12 manifest asset hashes and992 canonical rows checked. Previous1017/a402
cohort archived. Current fault/lease/context/two-register services retained.

The prior full1017/a402 worker disappeared while queued with no exit marker;
cause unestablished,no function compilation or new guest claim. Its actual
preparation diagnostics and interruption record are preserved in
results/m2-unified-a402-20261006.tar.gz;unused own build removed. New small
run-pin-round.py orchestrates recorded argv arrays with persistent phase
PIDs/exit codes and resumes completed phases. Actual detached worker outlived
the tool session;native and measurement both exit0. Host failure/resume check
records7 then0 and skips the completed phase. It produces no source/IR/code.

R's final764 object archive is unavailable;retained M2d3d7c33a/source990 final
763 real-entry objects were recovered from the cold own archive. Full stock
KVM on c850:22 admitted/24 BTF-resolution/717 verifier-load,763 complete cases,
F_GUEST_END,QEMU0,zero console recovery. Missing component_fault0. Resolve:
21 prototype-incompatible externs,two missing VAR,one missing FUNC. Largest
load:permission232/container114/scalar65;terminal instruction diagnostics111
are not fully classified. Old numeric kernel BTF ID not FUNC38 is retained
as incompatibility,not success. Current992 projection selects982 source rows,
excludes8,missing10:757 emitted/21 admitted;load712/codegen143/entry68/
resolve24/extract11/lower3/pending_build10/pending_substitute21. This projection
is not a current-source rebuild. Hubs:spinlock23/acpi thermal prototype12/
kmemcache9/irqsave6. Removed Python filesystem snapshot0/82;none restored,
copied or invoked. No M2 submodule/verifier/gitlink mutation.

Paired same763 objects on9ac→c850:763→763 compiled,22→22 admitted;49 first
outcomes change,no pending comparisons. Previous a402764/24 uses R's different
recipe,so24→22 is not kernel regression evidence. New composition remains
unmeasured;latest completed clean running21/990,compiler1b1817c1/kernel636e,
764 emitted/23 admitted+bound,5,242 compiled calls,zero fallbacks,identical
BusyBox output/divergence-1,two uncalled excluded. This pin/orchestration round
adds no running credit. R/I/S/P/U/Q/V/LK handoff is REPIN.md.
Raw results/m2-repin-c850-20261006.tar.gz retains actual commands/native links,
trace/features/stock failures/reports/phase and paired evidence. Large native
assets remain on PVC;completed guest/object copies retired;one active own
kernel build. Arena compat provides isolation,not verification.


## 2026-10-06 — current-cohort recipe and native linker thread limit

Fresh992/c850 round is frozen at C++4b8b168e,metadata498d8caf. All18 compiler
tools prepared;native ABI974 declared/18 unavailable BTF. Bootstrap and final
native authority/context definitions match on the first image attempt. The
existing owned Kbuild/source directories are reused via private symlinks,
not duplicated. Native make uses4 jobs;BPF compile uses2 workers. Callback
identities5232 resolved,69 addresses refreshed against generated native BTF,
zero unavailable. No prior BPF objects reused;function build is still active
at results/m2-unified-c850-20261006/,not a completed set/admission/oracle.

The linker wrapper now defaults to --threads=4,matching the coordinator's
memory rule. Initial native LTO already started before the fix and was
observed with17 threads;that limitation is retained in linker-thread-limit.json.
A subsequent five-thread process sample was from S's build,not M2 verification.
M2's actual final-link replay through the new wrapper exits0 and its System.map
matches the retained native image exactly;sh syntax check also exits0. New
variant image SHA45921f40df156573e8299f4c3b81ba141231c668b97e2c9bfb32758405a2e13d.
Image/ELF/BTF/config/System.map/linker.map and generated import/context inputs
are on PVC at /workspaces/canonical/20261006-c850dcfc0/unified-4b8b168e/.
The matching source IR stays at the minimal pin's linked-ir.bc. No new KVM
result or count gain is assigned to preparation,partial compilation or the
thread-limit fix. Latest complete stock control remains763/22/24 resolution/
717 verifier-load;latest completed clean composed remains21/990. Subsequent
U/V/I landings are outside this frozen C++ recipe. Removed-path snapshot0/82.
## 4b8b168ea50b

**End-to-end running: 21/992**

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| load | native_kfunc_permission (256); instruction_at_verifier_log_end (118); typed_container_offset (118); … | 746 |
| codegen | <inline asm>:1:2: error: invalid register/token name (39); call_argument_limit (37); bpf_stack_limit (22); … | 145 |
| entry | LLVM ERROR: publish_entry_nonstruct_pointer_result (26); native_btf_function_count_0 (18); native_argument_count (15); … | 65 |
| extract | unavailable_native_import (11) | 11 |
| lower | invalid_no_cfi_record (3) | 3 |
| workload | not_exercised (1) | 1 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| _raw_spin_lock | 25 | native_kfunc_permission |
| kmem_cache_alloc_noprof | 11 | native_kfunc_permission |
| _raw_spin_lock_irqsave | 8 | native_kfunc_permission |
| __alloc_frozen_pages_noprof | 5 | native_kfunc_permission |
| asm_exc_alignment_check | 5 | unavailable_native_import |

Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `results/m2-unified-c850-20261006/report/import-hubs.tsv`.

Native kfunc permission rejections: 256 load cases.

Round `4b8b168ea50b`; raw `results/m2-unified-c850-20261006/report`. Substituted 22, exercised 21, compiled calls 4973; executed-call share unmeasured (no trace denominator); fallbacks 0; first divergence -1. Workload oracle passed.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-c850-20261006/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-unified-c850-20261006/report/summary.json`, `results/m2-unified-c850-20261006/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.



## 2026-10-06 — first completed matching992 unified baseline

Frozen C++4b8b168ea50b,stock Linux7.1.8/c850dcfc0,LLVM18.1.3:
768 compiled/22 admitted+loaded+bound together/**21 clean running of992**.
All22 admitted exact objects were substituted;tracefs_d_revalidate had
zero compiled calls and is excluded. Compiled calls4,973/fallbacks0;
BusyBox stdout identical,first divergence-1. Call share unmeasured:no
same-run trace denominator;guest counters include the measurement interval.
Both locked four-vCPU/2GiB KVM guests exit0,F_GUEST_END,no recovered console
frames;all768 stock load cases parsed. Missing component_fault0;
BTF-resolution failures0. Verifier/load746:permission256,container118,
terminal instruction118 (cause incompletely classified),scalar dereference74;
full classes per root in report/. Other first stages:codegen145,entry65,
extract11,lower3,workload1. Leading hubs:_raw_spin_lock25,
kmem_cache_alloc_noprof11,_raw_spin_lock_irqsave8,
__alloc_frozen_pages_noprof5. Every root has one first outcome;hubs may overlap.

The instrumented image/native ELF/BTF/config/map and generated authority
inputs remain on PVC /workspaces/canonical/20261006-c850dcfc0/unified-4b8b168e/;
source matching IR/cohort remain in the minimal pin. Native authority
converged on first image. Final native link replay with thread limit4
matches System.map;initial LTO used17 threads before that verified fix.
All later compiler/kernel landings are outside this frozen round.

Reporting now explicitly retains fallback count,zero BTF-resolution and
admission-to-running gap each completed round. Regression covers an
admitted but uncalled root:headline0/2,gap1,resolution0,zero fallbacks;
56 host report tests pass (diagnostics,not execution). Replayed the full
actual guest logs through the updated reporter:21/992 unchanged. Removed
Python snapshot0/82;none restored/copied/called.

First full matching992 baseline. Previous990/R1b764/23/21 gives nominal
compiled+4/admitted-1/running+0,but cohort,image,recipe and provider hints
changed;no isolated gain assigned. Earlier992 projection757/21 had ten
unbuilt roots and is not a comparable complete baseline. Raw archived at
results/m2-unified-c850-20261006.tar.gz;exact768 final objects retained as
.build/m2-unified-c850/unified/objects.tar.gz. Completed3.1GiB extracted
bitcode retired,one active owned Kbuild retained. Arena compat isolates,
not verifies. Next round must freeze the newly landed kernel/compiler.


## 2026-10-06 — latest L1 re-pin6531fb1b5,1,006-root cohort

Persistent pin /workspaces/canonical/20261006-6531fb1b5/ retains matching
image/optimized linked IR/accurate linker map/native ELF/BTF/config plus
System.map,trace/features,symbols,services/KOperation IDs and frozen native
encoder/plugin dependencies. Linux7.1.8/6531fb1b5,LLVM18.1.3,metadata498d8caf.
Image SHA78022a1d0a3e053fdbf2e5e2dfcb3e77e7bba8416b62164cbdc75596077ccf89.
Lossless four-vCPU/2GiB KVM trace:1,006 roots/106,793 events,CPU
25,266/57,500/7,345/16,682;zero unmatched/drop/overrun. All12 asset hashes
and1,006 exact rows verified;previous992/c850 archived. Native/measure0;
map replay matches System.map. Kernel build/LTO under shared lock,make2,
link workers4;real five-thread M2 linker sample includes its main thread.
This verifies the earlier thread cap against the actual new pin. KVM
under shared lock at2GiB;one owned Kbuild reused,no submodule changes.

Unchanged current768 exact objects/source992/C++4b8b168e on minimal pin:
22 admitted/1 BTF-resolution/745 verifier-load;768 complete cases,QEMU0,
F_GUEST_END,no console recovery,missing component_fault0. Missing native
pcpu_block_refresh_hint blocks pcpu_block_update_hint_alloc. Load permission
241/container113/scalar67/terminal instruction111/BTF ID not FUNC35;
KOperation permission17. First terminal instruction diagnosis is incomplete.
Same768 objects compared with previous instrumented c850 image:compiled
768→768/admitted22→22,72 first outcomes change,zero pending comparisons;
composed movement unmeasured. Authority/context wrappers differ between
minimal and generated images;no isolated import-registration gain claimed.

New1,006 projection selects979/992,excludes13,missing27;758 emitted/22
admitted. load735/codegen145/entry62/extract11/lower3/resolve1,pending_build27,
pending_substitution22;permission239. Hubs:_raw_spin_lock23,
kmem_cache_alloc_noprof10,_raw_spin_lock_irqsave6. Full per-root first failure
and excluded/missing lists are retained. Projection is not a fresh rebuild.
Latest completed running remains21/992,768 compiled/22 admitted/gap1,4,973
calls/zero fallbacks/identical stdout/-1 divergence;no new composition claim.

Fixed observed publication lag:canonical.json/table advanced to1,006 while
STATUS still named992 until manually updated. repin-cohort now publishes
the input paragraph with the input files and preserves measured execution;
57 host report tests pass,including new-input/old-execution regression.
Actual new manifest used through the helper;resulting STATUS names1,006
inputs and21/992 previous execution. Reporting changes counts by0/0/0.
Removed-Python snapshot0/82;none restored/copied/called. Raw compressed as
results/m2-repin-6531-20261006.tar.gz;completed temporary objects and guest
copies retired. Large assets remain PVC. Next:current C++ new1,006 full
unified build and all-admitted composition. Arena compat isolates,not verifies.


## 2026-10-06 — consume the fresh production round once complete

R is already preparing the same published1,006/6531 cohort with C++db39f5fc
and native metadata498d8caf. M2 reuses that production pipeline instead of
starting another kernel/function build. The detached M2 consumer snapshots
the requested cohort immediately,waits for producer round-summary.json,
then freezes exact objects and raw stock/composed logs,then replays the
existing canonical reporter with those frozen inputs. Own objects stay
under .build,raw under results/m2-unified-6531-follow-20261006/.

run-pin-round.py now accepts an optional producer completion marker and
records waiting/completed state before it executes phases. A real host
subprocess fixture leaves the marker absent,observes no phase execution,
then publishes the marker and observes phase exit0 and completed waiting
state. This is orchestration evidence,not KVM execution. Latest measured
stock control remains768 emitted/22 admitted/1 resolution/745 load on6531;
latest completed running21/992. Counts changed0/0/0. No new1,006 composition
claim until the producer's actual KVM evidence is replayed. No deleted
Python restored or called;no product generation/source or IR regex added.
## db39f5fc3171

**End-to-end running: 21/1006**

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| load | native_kfunc_permission (234); typed_container_offset (120); scalar_dereference (76); … | 768 |
| codegen | call_argument_limit (38); <inline asm>:1:2: error: invalid register/token name (28); bpf_stack_limit (22); … | 137 |
| entry | LLVM ERROR: publish_entry_nonstruct_pointer_result (26); native_btf_function_count_0 (18); native_argument_count (14); … | 64 |
| extract | unavailable_native_import (11) | 11 |
| lower | invalid_no_cfi_record (3); LLVM ERROR: Broken module found, compilation aborted! (1) | 4 |
| workload | not_exercised (1) | 1 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| kmem_cache_alloc_noprof | 11 | native_kfunc_permission |
| _raw_spin_lock_irqsave | 7 | native_kfunc_permission |
| __alloc_frozen_pages_noprof | 5 | native_kfunc_permission |
| asm_exc_alignment_check | 5 | unavailable_native_import |
| crng_make_state | 4 | native_kfunc_permission |

Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `/workspaces/repository/results/m2-unified-6531-follow-20261006/report/import-hubs.tsv`.

Native kfunc permission rejections: 234 load cases.

Round `db39f5fc3171`; raw `/workspaces/repository/results/m2-unified-6531-follow-20261006/report`. Substituted 22, exercised 21, compiled calls 4805; executed-call share unmeasured (no trace denominator); fallbacks 0; first divergence -1. Workload oracle passed. Admission-to-running gap 1.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-6531-follow-20261006.tar.gz (report/python/restored.tsv)`.
Full classes and per-function outcomes: `results/m2-unified-6531-follow-20261006.tar.gz (report/summary.json)`, `results/m2-unified-6531-follow-20261006.tar.gz (report/end-to-end.tsv)`.
Arena compat provides isolation, not verification.


### 2026-10-06: complete1,006-cohort production measurement and cold retention

Frozen C++db39f5fc/current6531 L1 on the1,006 matching-source cohort:
790 compiled/22 stock admitted and bound together/21 clean running;
4,805 compiled calls,zero fallbacks,identical BusyBox stdout,divergence-1.
Uncalled tracefs_d_revalidate is excluded,gap1. Counters include background
and control;no executed-call share is assigned. Both actual R production
KVMs use four CPUs/2GiB under kvm.lock,exit0/F_GUEST_END. M2 consumes the
completed pipeline without an extra build or guest. All790 cases parsed;
no console recovery or pending verdict;BTF resolution0/missing fault0.
First stages load768/codegen137/entry64/extract11/lower4/workload1.
Permission234/container120/scalar76 dominate load. Store75/atomic44 terminal
instruction groups do not establish a precise cause. Hubs kmemcache11,
irqsave7,frozenpages5. Every first outcome and import hub is in the raw report.

Compared with previous992/c850/4b 768/22/21,the nominal change is+22/0/0;
cohort,image and compiler recipe changed together,no isolated credit.
Shared979 names:compiled758→768,running21→21;215 first outcomes differ;
old-only13/new-only27 names recorded. First complete1,006 baseline.

Actual generated native image is retained at
/workspaces/canonical/20261006-6531fb1b5/unified-db39f5fc/;
SHA f248441b52a08157a1e35a3b71d771d5e106ed5cc3c0fa2a0db0ed0f7a1277f4,
matching both actual guest image hashes. It retains native ELF/BTF/config,
System.map,accurate linker.map,authority/context inputs and runtime metadata.
Final-link replay holds kernel-build.lock and matches System.map. Source IR
and canonical cohort remain in the parent source pin. Frozen compiler is
retained under .build/m2-unified-6531/compiler (6.1MiB).

freeze-unified-round.py now retains every emitted C++ program-entry JSON:
run_unified_load.py requires its function role for cold composition,which
was absent from the old snapshot. The changed helper was run on this real
completed pipeline;all790 reports parse and contain their root's role.
Exact790 copied object bytes also match production. Cold table/object paths,
stock table,entry-role JSONs and cut TSVs are retained under
.build/m2-unified-6531/. Objects and own raw directory are compressed and
fully CRC-read before retiring expanded copies. Actual raw:
results/m2-unified-6531-follow-20261006.tar.gz. Deleted-Python snapshot0/82;
no removed generator restored or called. No kernel/verifier/gitlink changes.
Next largest end-to-end cluster:native permission234. Arena compat isolates,
not verifies. Header/recipe changes afterdb39 are outside this round.

### 2026-10-06: queued committed8e9 recipe on the same1,006 cohort

The committed kernel remains6531,so the published source pin is current.
Latest completed db39 baseline is790/22/21;no new execution claim yet.
The new8e9 recipe includes intervening committed compiler changes;U's
separate active read-only splitter is an experimental recipe. M2 launches
one full committed recipe using .build/m2-current-compiler and
.build/m2-current-round/native,an alias to its single existing
.build/m2-canonical-de109 kernel tree. No second owned Kbuild directory.
Obsolete own pahole build/source and old metadata build outputs retired;
completed own raw/object results remain compressed. Disk86% before launch.
All18 committed C++ tools prepare successfully;the actual1,006 cohort equals
the captured source cohort. Build/KVM locks and four-worker/2GiB bounds apply.

prepare-unified-round.py records prepare/round/report commands,captures the
published cohort before compilation and uses that snapshot for reporting.
It maps the minimal builder's build directory to the production driver's
kernel-build name with an alias,not another copy. A host regression changes
the published cohort after scheduling;captured rows and both phase inputs
remain original. The active real prepared1,006 rows also match. New code
only orchestrates;it emits no C/IR/ELF. Latest count movement from this
scheduling step is compiled0/admitted0/running0;actual new result pending
under results/m2-unified-8e9a-20261006/. A reporting-only consumer waits for
round-summary.json and consumes the actual KVM evidence,without repeating
a build or guest. Later landings are outside8e9.
## 8e9a023f1a1d

**End-to-end running: 21/1006**

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| load | native_kfunc_permission (234); typed_container_offset (120); scalar_dereference (76); … | 768 |
| codegen | call_argument_limit (39); <inline asm>:1:2: error: invalid register/token name (28); bpf_stack_limit (20); … | 137 |
| entry | LLVM ERROR: publish_entry_nonstruct_pointer_result (26); native_btf_function_count_0 (18); native_argument_count (14); … | 64 |
| extract | unavailable_native_import (11) | 11 |
| lower | invalid_no_cfi_record (3); LLVM ERROR: Broken module found, compilation aborted! (1) | 4 |
| workload | not_exercised (1) | 1 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| kmem_cache_alloc_noprof | 11 | native_kfunc_permission |
| _raw_spin_lock_irqsave | 7 | native_kfunc_permission |
| __alloc_frozen_pages_noprof | 5 | native_kfunc_permission |
| asm_exc_alignment_check | 5 | unavailable_native_import |
| crng_make_state | 4 | native_kfunc_permission |

Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `/workspaces/repository/results/m2-unified-8e9a-20261006/report/import-hubs.tsv`.

Native kfunc permission rejections: 234 load cases.

Round `8e9a023f1a1d`; raw `/workspaces/repository/results/m2-unified-8e9a-20261006/report`. Substituted 22, exercised 21, compiled calls 3378; executed-call share unmeasured (no trace denominator); fallbacks 0; first divergence -1. Workload oracle passed. Admission-to-running gap 1.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `/workspaces/repository/results/m2-unified-8e9a-20261006/report/python/restored.tsv`.
Full classes and per-function outcomes: `/workspaces/repository/results/m2-unified-8e9a-20261006/report/summary.json`, `/workspaces/repository/results/m2-unified-8e9a-20261006/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.


### Completed8e9 full round on the matching1,006 cohort

C++8e9a023f/kernel6531fb1b5:compiled790,stock admitted22,composed and
exercised21;compiled calls3,378,fallbacks0,stdout equality true,divergence-1.
The same1,006 names as db39 produce identical compiled/admitted/running sets
and first stages:load768,codegen137,entry64,extract11,lower4,workload1,
running21. Count movement compiled0/admitted0/running0;native permission
234→234,BTF resolution0→0. Sixty raw first-failure strings differ,including
volatile addresses and scratch paths;these do not show sixty functions
progressing. Argument-limit38→39,stack-limit21→20;no isolated pass credit
from the combined landings. Gap1 is uncalled tracefs_d_revalidate.

Both stock and composed KVMs used four vCPUs/2GiB,held the shared KVM lock,
exit0,F_GUEST_END,identical imageSHA42956de470dcd83fa3b653055d539b3cfdbef20a8bb4204a63e8ce6fc29da6b2.
All790 stock cases parsed with no console recovery;missingfault0. The largest
precise rejection cluster is native permission234,then container offset120
and scalar76. Terminal store75/atomic44 groups describe log endings,not
precise causes. Top permission hubs:kmem_cache_alloc_noprof11,irqsave7,
__alloc_frozen_pages_noprof5. Removed Python filesystem snapshot0/82.

Actual native variant:image/ELF/BTF/config/System.map/checked linker map,
authority/context metadata at /workspaces/canonical/20261006-6531fb1b5/
unified-8e9a023f/. Final ELF map replay matched the retained production
System.map. Source IR/cohort remain in the parent pin. One reused owned
kernel tree,no second Kbuild output. Scheduler preparation/reporting uses
the cohort captured before preparation;all18 frozen tools prepared.
Cold exact790 objects/entry reports/compiler/cohort: .build/m2-unified-8e9a/.
Completed expanded units/objects/function scratch retired after archive
comparison/readback. The unused1.89GB cut IR archive is retired too;source
IR remains pinned on PVC,and the212,318,053-byte exact object archive and
790 C++ entry-role reports remain cold for replay. Raw results/m2-unified-8e9a-20261006.tar.gz contains
commands,both actual guest logs,per-function outcomes and comparison.
Call share remains unmeasured because compiled counters include background
and control without a same-run trace denominator. Arena compat isolates,
not verifies. Next:measure later committed recipes;no new pass developed
by M2.

Retention completion:raw archive24,081,927 bytes,35,626 files fully
read through gzip CRC;790 objects212,318,053 bytes and997 cut files read
back too. Cut archive retired after readback. Expanded own raw retired;
shared disk86%/18GiB free after cleanup.

### e8e943776 refresh scheduling and source-marker repair

The committed kernel advanced after the6531/8e9 measurement. M2 refreshes
source image/IR/BTF/map/config and retraces into the PVC path
/workspaces/canonical/20261006-e8e943776/,using frozen C++5d58047e and its
encoder. One owned Kbuild tree reused;four make jobs;shared build/KVM locks.
The exact790 old objects will be reloaded for a frozen-object diagnostic,
not claimed as new-cohort composition. New matching cohort/execution pending;
latest measured790 compiled/22 admitted/21 running on1,006/6531/8e9.

refresh-pin.py previously advanced gitlink.txt alone,leaving the unified
builder's kernel-revision.txt at the previous source revision. Both markers
now advance only after committed source extraction. Actual owned snapshot
refresh checks three changed files against git show e8e943776 and both
markers agree. Host snapshot preparation only;no new guest result or count
gain is attributed. Raw results/m2-repin-e8e943-20261006/source-refresh-check.json
retains before/after markers and changed paths. No submodule modification.

### Published e8e943776 source pin and unchanged-object load

New canonical1,020 roots/108,149 events,CPU49,547/9,411/7,680/41,511,
zero unmatched/drop/overrun. Actual four-vCPU/2GiB trace and stock guests
exit0;all790 old cases parsed,no console recovery. Matching committed
source e8e943776,LLVM18.1.3,native metadata5d58047e,stock Linux7.1.8.
Image SHAdb1d4103fd6e6ec95e713549db470b9585e8a7bbe59b4d40d073b3a14773d070;
IR SHA4b35b72cf30b6b993812d1c7426668648b535a3e55d622f740aa3cfd622ffd55. Image/IR/map/ELF/BTF/config
and compiler/encoder dependencies at /workspaces/canonical/20261006-e8e943776/.
Final map replay matches System.map. Fault32990,typed enter38868/exit38873
present in BTF;the actual source L1 includes current fault and lease services.

Exact prior790 objects reloaded unchanged:22 admitted/105 first BTF failures/
663 verifier loads. Missing fault0;missing generated lock imports raw_spin_lock
91,raw_spin_lock_irq13,pcpu_block_refresh_hint1. Minimal source pin lacks
cohort-generated wrappers;old numeric IDs/addresses are not a composed
variant. Permission206/container111/scalar63,terminal store67/atomic35 are
load clusters;terminal groups do not identify exact causes. Twenty-two
admitted unchanged;permission234→206 preempted by resolution failures,not
a measured isolated registration gain. Composition unmeasured on this
diagnostic. Old1,006 table selects982,excludes24 and leaves38 new functions
unbuilt;projection768 emitted/22 admitted/100 resolve/646 load is not the
new matching baseline. Per-function names and clusters remain raw.

Canonical publication archived the previous1,006 table;STATUS input paragraph
and REPIN handoff identify1,020/e8e. Fresh unified C++5d58047e full round
started after completed pin/old load;all18 tools prepared,actual1,020 rows
match published cohort. One reused M2 Kbuild tree;shared locks and four
workers/CPUs/2GiB bounds. Latest completed running count remains21/1,006
on6531/8e9 with790/22 compiled/admitted (+0/+0/+0 so far);new matching
execution pending. Raw results/m2-repin-e8e943-20261006.tar.gz and active
results/m2-unified-e8e-5d580-20261006/. Removed Python snapshot0/82.
Arena compat isolates,not verifies.

Pin/control retention:79 raw files/11,810,124 bytes fully CRC-read and
compared with expanded originals. All twelve canonical asset hashes agree.
Expanded pin raw/790 control objects/completed guest scratch retired;
active full-round consumer log relocated into its own active result directory.

## 5d58047e028a

**End-to-end running: 23/1020**

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| load | native_kfunc_permission (286); scalar_dereference (95); store_at_verifier_log_end (91); … | 801 |
| codegen | bpf_stack_limit (29); <inline asm>:1:2: error: invalid register/token name (28); register_constraint_output:{cx} (14); … | 115 |
| entry | LLVM ERROR: publish_entry_nonstruct_pointer_result (26); native_btf_function_count_0 (18); native_argument_count (16); … | 66 |
| extract | unavailable_native_import (11) | 11 |
| lower | invalid_no_cfi_record (2); LLVM ERROR: Broken module found, compilation aborted! (1) | 3 |
| workload | not_exercised (1) | 1 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| _raw_spin_lock_irqsave | 13 | native_kfunc_permission |
| kmem_cache_alloc_noprof | 12 | native_kfunc_permission |
| __alloc_frozen_pages_noprof | 5 | native_kfunc_permission |
| asm_exc_alignment_check | 5 | unavailable_native_import |
| crng_make_state | 4 | native_kfunc_permission |

Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `results/m2-unified-e8e-5d580-20261006.tar.gz (report/import-hubs.tsv)`.

Native kfunc permission rejections: 286 load cases.

Round `5d58047e028a`; raw `results/m2-unified-e8e-5d580-20261006.tar.gz (report)`. Substituted 24, exercised 23, compiled calls 5608; executed-call share unmeasured (no trace denominator); fallbacks 0; first divergence -1. Workload oracle passed. Admission-to-running gap 1.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-e8e-5d580-20261006.tar.gz (report/python/restored.tsv)`.
Full classes and per-function outcomes: `results/m2-unified-e8e-5d580-20261006.tar.gz (report/summary.json)`, `results/m2-unified-e8e-5d580-20261006.tar.gz (report/end-to-end.tsv)`.
Arena compat provides isolation, not verification.


# Completed matching e8e measurement: 23/1,020

R/I/S/P/U/Q/V/LK: source pin **/workspaces/canonical/20261006-e8e943776/**
and canonical 1,020-root table are ready. Use the actual production variant
**/workspaces/canonical/20261006-e8e943776/unified-5d58047e/** for the exact current objects. It retains
image,ELF,BTF,config,System.map,checked linker map and generated authority/context
inputs. Source linked IR is the parent pin's linked-ir.bc. Use the variant's
own BTF IDs and addresses. Frozen C++5d58047e028a00dc76715ef379a2cbd8d7be1961;
committed kernel e8e943776a60cbf3c402f19d73f0c13d13ad3fb0,stock Linux7.1.8,
LLVM18.1.3,image SHAd7f5ac6dc266dac18220aa35b6faeb1b498530d456d9532e4c146adb699d2da9.

**825 compiled /24 stock admitted,reloaded,published,bound together /23 running**.
BusyBox stdout equals native;5,608 compiled calls,zero fallback,divergence-1.
Gap 1 is uncalled tracefs_d_revalidate. Call share remains unmeasured:background/
control counters have no matching executed-call denominator. Both actual
four-vCPU/2GiB KVMs exit0,F_GUEST_END;all 825 stock cases parsed,no console recovery.
BTF-resolution 0,missing component_fault 0. First failures:load801/codegen115/
entry66/extract11/lower3/workload1. Permission 286,scalar 95,container 44 lead loads;
store 91/atomic 56 are terminal log groups,not precise causes. First-failure hubs:
_raw_spin_lock_irqsave13,kmem_cache_alloc_noprof12,__alloc_frozen_pages_noprof5.

Previous 1,006/6531/8e9 → 1,020/e8e/5d nominal changes:+35 compiled,+2 admitted,
+2 running. Kernel,cohort and recipe changed jointly; no isolated pass gain.
Shared 982 names:compiled 768→793,admitted 22→23,running 21→22. Twenty-four old
names excluded,38 new;136 shared first outcomes changed. New running:
arch_scale_freq_tick (shared),hrtimer_active (new). Full names/comparison raw.

Raw **results/m2-unified-e8e-5d580-20261006.tar.gz**:36,151 files/25,227,267 bytes,
compared with expanded originals and fully CRC-read before expanded retirement.
Cold exact 825 objects/C++ entry-role reports/frozen compiler/canonical inputs
and cut tables: **.build/m2-unified-e8e-5d580/**. Object archive225,921,619 bytes,
825 files read back. Cut archive2,089,012,663 bytes/1,011 files read back then
retired;source IR stays pinned. One active M2 Kbuild tree remains
.build/m2-canonical-de109/build. Shared build/KVM locks,four workers,2GiB guests.
Removed Python snapshot 0/82;none restored or called. Python orchestrates/reports.
Arena compat isolates,not verifies. Later landings are outside frozen 5d.
## 5bc8fbaec711

**End-to-end running: 23/1020**

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| load | native_kfunc_permission (293); scalar_dereference (97); store_at_verifier_log_end (93); … | 813 |
| codegen | bpf_stack_limit (31); <inline asm>:1:2: error: invalid register/token name (28); register_constraint_output:{cx} (14); … | 101 |
| entry | LLVM ERROR: publish_entry_nonstruct_pointer_result (26); native_btf_function_count_0 (18); native_argument_count (16); … | 66 |
| extract | unavailable_native_import (11) | 11 |
| lower | invalid_no_cfi_record (2); LLVM ERROR: Broken module found, compilation aborted! (1) | 3 |
| workload | not_exercised (3) | 3 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| _raw_spin_lock_irqsave | 13 | native_kfunc_permission |
| kmem_cache_alloc_noprof | 12 | native_kfunc_permission |
| __alloc_frozen_pages_noprof | 5 | native_kfunc_permission |
| asm_exc_alignment_check | 5 | unavailable_native_import |
| crng_make_state | 4 | native_kfunc_permission |

Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `results/m2-unified-e8e-5bc8-20261006.tar.gz (report)/import-hubs.tsv`.

Native kfunc permission rejections: 293 load cases.

Round `5bc8fbaec711`; raw `results/m2-unified-e8e-5bc8-20261006.tar.gz (report)`. Substituted 26, exercised 23, compiled calls 5296; executed-call share unmeasured (no trace denominator); fallbacks 0; first divergence -1. Workload oracle passed. Admission-to-running gap 3.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-e8e-5bc8-20261006.tar.gz (report)/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-unified-e8e-5bc8-20261006.tar.gz (report)/summary.json`, `results/m2-unified-e8e-5bc8-20261006.tar.gz (report)/end-to-end.tsv`.
Arena compat provides isolation, not verification.


## Same-cohort 5bc round retention and comparison

R/I/S/P/U/Q/V/LK: canonical source/table remain
**/workspaces/canonical/20261006-e8e943776/**, 1,020 roots/108,149 events.
Actual matching production image and native authority metadata:
**/workspaces/canonical/20261006-e8e943776/unified-5d58047e/**.
It retains image/ELF/BTF/config/System.map/checked map; linked IR is in the parent.
Kernel e8e943776, stock Linux7.1.8/LLVM18.1.3; image SHA
`d7f5ac6dc266dac18220aa35b6faeb1b498530d456d9532e4c146adb699d2da9`.

Frozen C++ **5bc8fbaec7119abf94b4d91239f1aa1e0ae0b846** plus admitted-name
provider hints: **839 compiled/26 stock admitted and bound together/23 running**.
BusyBox output equals native;5,296 compiled calls,zero fallback,divergence-1.
Same cohort/image versus5d:compiled+14,admitted+2,running0. Compiler and provider
hints changed jointly;51 first outcomes changed. New admissions/running:
can_vma_merge_left/right. Unexercised:is_mergeable_anon_vma,kernfs_active,
tracefs_d_revalidate;gap3. Call share unmeasured (background/control scope).

First stages:load813/codegen101/entry66/extract11/lower3/workload3.
BTF resolution0,missing component_fault0. Load leaders:permission293,scalar97,
container44;store93/atomic57 are log endings,not precise causes. Permission hubs:
_raw_spin_lock_irqsave13,kmem_cache_alloc_noprof12,__alloc_frozen_pages_noprof5.
Both actual four-vCPU/2GiB KVMs exit0,F_GUEST_END;all839 stock and26 composed
cases parsed,no console recovery. R ran the single real-entry round;M2 consumed
its exact completed artifacts and real guest logs,without another build/guest.

Raw **results/m2-unified-e8e-5bc8-20261006.tar.gz**:888 files/2,872,168 bytes,
compared and fully read back. Cold **.build/m2-unified-e8e-5bc8/** retains839
exact ELF files,839 C++ entry-role reports,frozen compiler,canonical inputs and
cut tables. Completed object archive232,785,240 bytes,839 members CRC-read;
hard-linked from the producer,no expanded object copies. This retention change
moves no counts. Source IR/image stay on PVC;one active M2 Kbuild variant.
Removed Python0/82;none restored/called. Python orchestrates/reports only.
Arena compat isolates,not verifies. Later commits are outside frozen5bc.
Next:measure next landing;native permission293 is the largest precise cluster.

# New canonical input handoff: 2d3e88d9f /1,012 roots

R/I/S/P/U/Q/V/LK: use **/workspaces/canonical/20261006-2d3e88d9f/**.
The canonical.json/table now publish **1,012 functions/107,384 trace events**
from committed kernel2d3e88d9fb7725029ffa85e56a6374b204d77a57.
Stock Linux7.1.8/LLVM18.1.3; lossless four-vCPU/2GiB KVM trace,
CPU56,848/25,511/7,618/17,407; zero unmatched/drop/overrun.
Image,linked IR,checked final map,ELF/BTF,config,System.map,trace/features,
matching native symbols/BTF functions,KOperation IDs,libbpf/compiler table,
encoder and native metadata plugin retained on PVC. All twelve manifest
assets match;ten refreshed source files match the committed snapshot.
Shared uncommitted kernel changes were not used or changed by M2.

Fault/lease services are present:services.tsv has component_fault32993,
typed enter38871/exit38876,context export38854/free38855,pointer result32994.
Previous1,020/e8e cohort is under cohorts/1020-20261006-e8e943776/.

## Unchanged-object diagnostic (not a new baseline)

The exact previous839 e8e/5bc ELF files were loaded directly from their
retained archive: **25 admitted/107 BTF resolution/707 verifier loads**.
All839 cases parsed;QEMU0,F_GUEST_END,recovery[]. Missing component_fault0.
All107 missing externs are generated lock wrappers absent from this minimal
image:acquire__raw_spin_lock93,acquire__raw_spin_lock_irq14.
Compared with the previous actual variant's26 admissions,hrtimer_active now
fails native readonly access. Other admissions unchanged;no composed claim.
Permission260/scalar82/container40 lead loads;store84/atomic47 are incomplete
log-end groups. The old table projection joins1,008 names,excludes12 and
has4 new unbuilt roots;831 emitted/25 admitted/105 first resolution failures.
This projection does not establish a fresh matching-image build.

Raw **results/m2-repin-2d3e88d-20261006.tar.gz**:86 files/12,032,107 bytes,
compared and fully read back. It retains the initial SameFileError diagnosis;
measure-pin now skips copying an already-retained library onto itself.
Reload copies unchanged ELF bytes from the completed archive directly into
guest staging;no second expanded archive. No generator or ELF repair.
Python restoration0/82;arena compat isolates,not verifies.

## Matching unified round in progress

Frozen C++3206638dcbc0d9df33a1fd5560e020b30b8b494e,previous26 admission
names as provider hints;fresh code and stock admission for every new root.
Raw **results/m2-unified-2d3e88d-3206-20261006/**. One owned Kbuild variant
.build/m2-canonical-de109/build,shared build/KVM locks,≤4 workers/2GiB guests.
First fresh baseline and composed counts remain pending. Latest completed
headline is23/1,020 on e8e;previous cohort is historical,not new-pin evidence.

### U contracts in canonical preparation

Added --argument-write-contracts to runtime/prepare_unified.py and the M2
preparation wrapper. Actual frozen3206638d SDK preparation succeeds and records
argument_write_contracts=true; C++ alone derives/emits the contracts. Restarted
the waiting round before extraction, retaining its earlier phase state.
Authority bootstrap is queued under the shared kernel-build lock. The running
job remains results/m2-unified-2d3e88d-3206-20261006/, with all objects checked
in their real form and accepted objects composed together. No fresh counts yet.
Latest completed running remains23/1,020 on e8e; new1,012 cohort baseline
pending. The completed new-pin diagnostic remains839 old objects/25 admissions/
107 resolution/707 verifier failures,zero missing component_fault.
Existing preparation regression test passes (1 case); no new test or gate.

### Preserve the completed headline during a re-pin checkpoint

The current STATUS headline labels23/1,020 as the previous e8e cohort. The
checkpoint reporter recognized only its older headline spelling and replaced
this measured result with "not yet measured". Reproduced that failure with the
actual current headline; the generic reporter now retains either spelling and
its cohort qualifier. All58 host reporting tests pass. Raw before/after output:
results/m2-unified-2d3e88d-3206-20261006/checkpoint-headline-{before,after}.log.
This reporting correction changes no compiled/admitted/running count:
latest completed839/26/23 on1,020/e8e;1,012/2d fresh baseline remains queued.
Removed Python filesystem snapshot is0/82. No new KVM execution is claimed.

### Coordinator resource-policy replacement

Removed M2's global trace/reload/composition KVM locks, four-worker preparation
ceiling and forced linker thread count. Guest memory is configurable again
(default3GiB); preparation uses available CPUs without a worker ceiling.
Native refresh locks only build/.output.lock, shared with the runtime builder
and snapshot reader, to protect the same mutable output. Independent outputs
pass the host exclusion/independence diagnostic; shell syntax and existing
preparation1/report58 host tests pass. No stock-verifier semantics changed.

The previous active driver/bootstrap PIDs were absent with exit:null records.
Preserved the interrupted phase state/logs; restarted the same3206638d recipe
on1,012/2d with16 workers, U contracts and previous26 admission-name hints.
Bootstrap cut is now running without a global queue; fresh composition pending.

Real four-vCPU/3GiB KVM reload of the same839 e8e/5bc objects on minimal2d:
25 admitted/107 BTF-resolution/707 verifier failures,zero missing fault.
First failure permission260/scalar82/container40;all107 BTF failures name
generated spin-lock wrappers93+14. Broad/interleaved249 is not a precise cause.
All839 cases parsed,QEMU0,F_GUEST_END,recovery[]/pending[]. Versus the identical
queued2GiB control:admission delta0 and zero first-outcome changes.
Raw results/m2-unified-2d3e88d-3206-20261006/serialization-removal/reload.tar.gz,
15 files/4,689,311 bytes,compared and fully read back; guest staging removed.
Removed Python0/82. This diagnostic does not establish composition.
Latest completed end-to-end remains839 compiled/26 admitted/23 running on
previous1,020/e8e;resource-policy changes move measured counts0/0/0.

## 2026-10-06: idiom census for design before rollout

At coordinator phase commit b186a217, the unfinished 3206638d broad round
was stopped; driver/bootstrap PIDs were already absent. Partial state,
interruption logs and the completed unchanged-object control are retained
in results/m2-unified-2d3e88d-3206-20261006.tar.gz (76 files compared with
originals before removing the expanded directory). Retired own incomplete
.build/m2-current-round (2.9GiB) and .build/m2-current-compiler scratch;
active Kbuild variant and persistent pins remain.

Added tools/componentizer/idioms/census.cpp: a read-only LLVM18 module pass
on the original matching-image IR. It records instruction/source evidence,
API and inline scopes, allocator result stores/returns/receiving calls,
loop ScalarEvolution results and direct-native-call effect classes. No
lowering, authority, kernel or verifier change. Nested type fixtures caught
and corrected layout-wide overcounting; only types along the actual GEP
path classify list/reference access. Census returns PreservedAnalyses::all().

All1,012 current canonical definitions measured; latest real KVM outcomes
from previous1,020/e8e/5bc join1,008 names, exclude12, leave four unmeasured.
The projected first stages are load805/codegen99/entry65/extract11/lower2,
workload3/running23. This is a cross-cohort name projection, not a new run.
Own-body candidate counts: field writes541/per-CPU460/lock release274 and
acquire258/loops lacking constant bounds264/list-tree260/container122/
references113. Allocation74, direct result flows67 roots, field/global
escape candidates28. Native calls with possible writes873.

First-failure associations330/367 (89.9%);37 disagreements explicitly listed,
438 unclassified (including incomplete store/atomic log ends). Permission
checks require the exact denied callee,282/290 supported. The greedy model
requires each rejected root's entire observed candidate set: first bundle
{field writes,native possible writes,per-CPU} covers105 roots; next bundle
adds263, cumulative368/791 eligible roots. These are coverage rankings,
not predicted verifier admissions; unknown idioms and other obligations remain.

Published experiments/m2-busybox-set/IDIOMS.md with every rejected-root set,
allocation sinks, per-idiom counts, mismatch table and cumulative greedy table.
Raw results/m2-idiom-census-20261006.tar.gz preserves structured evidence and
recorded real KVM outcomes. Host18 idiom fixtures, unchanged normalized IR
and four coverage/log-comparison tests pass. Removed Python0/82; Python
only builds/invokes the C++ analysis and joins/renders structured reports.
Latest actual compiled/admitted/running remain839/26/23 on previous cohort,
measured delta0/0/0. No new KVM execution or broad rollout was attempted.

## 2026-10-06: census of stored integer pointer tags

Continuation of de8da77e; current1,012/2d pin and latest completed e8e/5bc
KVM outcomes unchanged. Inspection of original unlock_page,
anon_pipe_put_page and page_cache_pipe_buf_release IR found a census miss:
compound-head tags are tested in a loaded integer, subtracted, then selected
with a fallback address and converted by inttoptr. No ptrtoint ancestor
exists for the initial tag test. Added a read-only integer-address SSA walk
to the census, excluding select predicates, GEP indexes and shared constants.
No lowering/runtime/kernel/verifier change and no rollout.

Full current-source census:1,012 definitions,1,008 joined names,four unmeasured,
805 projected load rejections. Stored-pointer candidates59->99 (+40 roots);
load-rejected tag candidates40->70. First-failure associations330->336/367
(91.6%);disagreements37->31,unclassified438. Newly supported:anon_pipe_put_page,
finish_fault,page_cache_pipe_buf_confirm,page_cache_pipe_buf_release,
put_arg_page,unlock_page. Remaining pointer-math disagreements3 are retained.
These are structural associations, not proof of blocker exhaustiveness.

Greedy first {field writes,native possible writes,per-CPU} bundle105->104;
the next lock/list/loop/indirect bundle263->257,cumulative368->361.
The larger candidate sets reduce conditional coverage: design priority
changes, not measured admissions. Later reference+tag bundle covers60 more.
23 host fixtures, unchanged normalized IR and four report tests pass.

Raw results/m2-idiom-pointer-flows-20261006.tar.gz retains comparison.json,
full census/join/greedy JSON, copied recorded KVM outcomes, test logs and a
14KiB stripped review of three original bodies. Large extracted bitcode
scratch was removed; matching image/IR remain on PVC. Removed Python0/82.
Latest complete end-to-end remains839 emitted/26 admitted/23 running on
previous1,020/e8e;change0/0/0. No fresh whole-cohort KVM run is claimed.

## 2026-10-06: census of assembly memory outputs and global writes

Continuation of03192afa; no current canonical or completed KVM outcome change.
The census had omitted field writes expressed as inline-assembly indirect
outputs and scalar-global destinations. Added measurement using LLVM's
InlineAsm::ParseConstraints and ConstraintInfo::hasArg: register outputs do
not consume call arguments; indirect outputs name their destination operand.
Input-only operands and memory clobbers alone establish no destination;
direct stack outputs remain excluded. Explicit IR stores/atomics/memintrinsics
and assembly outputs now record struct fields or scalar/global storage.
Global destinations include per-CPU variables, notably __preempt_count.
No compiler lowering, runtime, kernel or verifier change.

Full1,012 current definitions measured;1,008 old KVM outcomes joined by name,
four unmeasured current roots,805 projected load rejections. Field-write
roots541->597 (+56);global-write roots224,including154 load rejections.
264 roots have additional recorded write idioms. Native mutation effects,
other idiom categories and actual KVM first stages remain unchanged.
First-failure associations336->339/367 (92.4%);disagreements31->28,
unclassified438. Newly supported:calc_global_load (avenrun stores),
irq_enter_rcu (__preempt_count output),try_release_thread_stack_to_cache
(__preempt_count/cached_stacks outputs). All17 readonly-write diagnoses now
have a write/escape/native-mutation candidate; this is association,not a
proof of cause or authority.

Greedy ranking first handles{field writes,native possible writes},covering65
recorded sets;then per-CPU adds25,total90. The next13-idiom bundle adds276,
total366/792 eligible sets. The expanded sets require more designs;coverage
is conditional,not predicted admissions. IDIOMS.md lists every rejected set.
29 host fixtures and unchanged normalized IR pass;four report tests pass.
The initial invalid fixture constraint ordering was corrected and its host
diagnosis is retained. Raw results/m2-idiom-memory-outputs-20261006.tar.gz
retains full census/join/greedy/comparison JSON, recorded KVM outcomes and
source/test logs. Removed Python0/82;Python only orchestration/reports/tests.
Latest whole-cohort KVM remains839 emitted/26 admitted/23 running on previous
1,020/e8e;delta0/0/0. No broad rollout or new KVM execution was attempted.

## 2026-10-06: file, page/folio and namespace reference census

Continuation of8a6a710a. The API census omitted kernel file_ref_* and
__file_ref_* helpers, page/folio counter operations and namespace reference
and active-reference helpers. Original kernel header definitions confirm
these are count reads/initialization/get/put primitives; none of that alone
establishes acquired ownership, successful acquisition or verifier lifetime.
Added only those families to the read-only C++ census. Ordinary atomic
counters remain excluded. LLVM IR and all compilation/runtime semantics
remain unchanged; no rollout or per-message compiler fix.

Full current1,012 definitions measured;1,008 latest completed e8e/5bc KVM
outcomes joined by name,four current roots unmeasured,805 load rejections.
Own-body reference counts113->131 (+18),including109 projected load rejects;
native reference effects25->66 (+41),including53 projected load rejects.
55 root idiom sets change. Newly captured roots include__file_ref_put,
__ns_ref_active_get,__ns_ref_active_put,folios_put_refs and try_grab_folio.
All other idiom counts and KVM first-stage outcomes remain unchanged.

First-failure associations remain339/367 (92.4%),28 disagreements and438
unclassified. Incomplete atomic/store logs are not assigned to references
from the function name. Greedy first{field writes,native possible writes}
coverage65->63;adding per-CPU reaches88 (previous90). The next bundle differs
and includes RCU/reference requirements;its cumulative445 is not comparable
to the old366 bundle as an admission gain. These are conditional set-coverage
rankings,not predicted stock admissions. IDIOMS.md retains all rejected sets.

33 host fixtures and unchanged normalized IR pass;four report tests pass.
Raw results/m2-idiom-reference-families-20261006.tar.gz retains complete
census/join/greedy/comparison data,recorded KVM outcomes,source/test logs.
Removed Python0/82. README example uses a new result name per measurement,
so rerunning the current analysis does not reuse a cited historical raw name.
Latest completed whole-cohort KVM remains839 emitted/26 admitted/23 running
on previous1,020/e8e;delta0/0/0. No new KVM execution or rollout was attempted.

## 2026-10-06: inlined native-callee API effect census

Continuation of 954a6f43. Root-body idioms used inlined debug scopes, but
native-call classifications inspected only callee names and immediate API
calls. The read-only C++ pass now also includes API scopes in that native
callee's own body. It does not traverse another callee's body, infer an
executed operation, establish a paired region, or grant native-call authority.
No compilation, runtime, verifier or scope-pairing semantics changed.

Full current 1,012 definitions measured; latest completed KVM outcomes join
1,008 by name, four remain unmeasured, 805 projected load rejections. Native
effect counts change: RCU61->305, references66->180, list/tree20->210,
interrupt state0->181, free182->199, acquire490->498, release502->511,
per-CPU60->63, user copies27->40. 518 root sets gain only native-effect labels;
all own-body idioms and recorded KVM outcomes are unchanged. Raw examples
retain matching callee-body instruction/source sites: folio_batch_move_lru
RCU, __free_frozen_pages page references, get_page_from_freelist list use,
and the IRQ-save/restore spin primitives' interrupt-state scopes.

First-failure association stays339/367 (92.4%),28 disagreements,438
unclassified. Greedy first {field writes,native possible writes} coverage
63->43 with16 first-failure-supported roots. The next21-idiom added bundle
covers404 more,447 cumulative; its differing requirements prevent comparison
as an admission gain. Native-body idioms may be provided by an authorized
native effect contract; these observed candidate sets are not an exhaustive
list of blocking obligations or predicted verifier admissions.

38 fixtures and unchanged normalized IR pass;four report tests pass. The
initial fixture expected read_only for a volatile load, whereas LLVM's
mayWriteToMemory conservatively reports may_write; corrected only that test
expectation and retained the diagnosis. Fixtures include inlined reference
and RCU API effects and a negative non-transitive propagation check.
Raw results/m2-idiom-native-scopes-20261006.tar.gz retains census,join,greedy,
comparison,real-source examples,recorded KVM outcomes and source/test logs.
Deleted Python paths present0/82. Latest completed whole-cohort KVM remains
839 emitted/26 admitted/23 running on previous1,020/e8e;delta0/0/0.
No new KVM run, broad rollout or per-message compiler fix was attempted.

## 2026-10-06: distinguish value flow from conditions and indexes

Continuation of18bde08e. In the read-only census, ptrtoint ancestry followed
all select operands, including its condition. Allocation-result tracing also
followed select conditions and GEP indexes, incorrectly treating unrelated
selected pointers or indexed bases as values carrying the allocation result.
The C++ measurement now follows select values only and a GEP's pointer base
only; LLVM IR and component compilation remain unchanged.

Five regression fixtures include three reproduced false positives under the
previous plugin: pointer-derived conditions selecting integer flags, an
allocation-derived condition selecting existing pointers, and an allocation
address used only as an unrelated GEP index. Corrected measurements exclude
those ancestry/sink labels. Positive selected-pointer and allocation-value
store fixtures still identify tagging and the actual field sink. The initial
failing test and before/after structured fixture census are retained.

Full current1,012 definitions measured,1,008 prior KVM outcomes joined by
name,four unmeasured,805 projected load rejections. No current-cohort idiom
set, allocation sink, greedy coverage or first-stage outcome changes.
First-failure association remains339/367 (92.4%),28 disagreements,438
unclassified. Greedy first {field writes,native possible writes} covers43;
the next21-idiom added bundle reaches447/792 eligible observed sets.
This is conditional coverage,not predicted admissions.

43 fixtures and unchanged normalized IR pass;four report tests pass.
Raw results/m2-idiom-value-flow-20261006.tar.gz retains full census/join/greedy,
comparison,recorded KVM outcomes,source snapshots and regression/test logs.
Removed Python0/82. Latest completed whole-cohort KVM remains839 emitted/
26 admitted/23 running on previous1,020/e8e;delta0/0/0. No new KVM run,
rollout, lowering or verifier change was attempted.
