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

