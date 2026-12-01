# lk-component-linker-20261004.tar.gz

Recorded 2026-10-10 from `results/lk-component-linker-20261004.tar.gz`. Run date 2026-10-04 (name); workstream LK; stored allocation 1,433,600 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/STATUS.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/STATUS.md):

> Raw: `results/lk-component-linker-20261004/multi-entry-final-timing/`
> (`console.log`, `summary.json`, entry layouts, compiler and image identities).
> The image is the diagnostic timing image described below, not S's image; these
> costs cannot be compared directly with S's **13.4–14.1 ns** linked path or
> **141–149 ns** native boundary. Verifier times: scalar diagnostic 2,144 us, copy
> entries 7,067 / 2,837 us, stub entries 2,472 / 2,348 us, export 451 us. Export
> load wall time is 945,340 ns, separate from pure verification time. Samples use
> 1,024 calls, 33 samples per entry, first three discarded; outliers reach 31.44
> ns/call. The earlier generic-stub run has copy medians 2.480 / 2.764 and dynamic
> medians 3.086 / 3.086 (`multi-entry-generic-stubs-timing/`); entry variation and
> shared-host scheduling limit the precision of this placement comparison.

Recorded command/input/tool observations:

- `lk-component-linker-20261004/timing-final/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `lk-component-linker-20261004/multi-entry-host-stubs.log`: !29 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !30, splitDebugInlining: false, nameTableKind: None)
- `lk-component-linker-20261004/pinned-contract/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `lk-component-linker-20261004/timing-final/console.log`: libbpf: prog 'lk_export': BPF program load failed: -EINVAL
- `lk-component-linker-20261004/timing-final/console.log`: libbpf: prog 'lk_export': failed to load: -EINVAL
- `lk-component-linker-20261004/timing-final/console.log`: stack depth 0+0+0+0
- `lk-component-linker-20261004/timing-final/console.log`: processed 31 insns (limit 1000000) max_states_per_insn 0 total_states 3 peak_states 3 mark_read 0
- `lk-component-linker-20261004/timing-final/console.log`: stack depth 0+0
- `lk-component-linker-20261004/multi-entry-cohort-run.log`: {"canonicalized_mov32": 1, "composed": "not_run", "entry_mode": "one_entry_per_member", "linked_admission": "not_run", "linked_codegen": "pass", "members": ["native_send_call_func_single_ipi", "native_smp_send_reschedule"], "object": "/workspaces/repository/.build/lk-component-linker/census/component.o", "per_function_admitted": 2, "per_function_compiled": 2, "scope": "explicit scalar subset, not a complete M3 component"}
- `lk-component-linker-20261004.tar.gz:artifact-counts`: regular_files=291
- `lk-component-linker-20261004.tar.gz:artifact-counts`: member_bytes=21583901

The extract contains 30,772 observation/field/table rows from 66 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 291 regular files and read 260 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [lk-component-linker-20261004.tar.gz.001.csv](lk-component-linker-20261004.tar.gz.001.csv), [lk-component-linker-20261004.tar.gz.002.csv](lk-component-linker-20261004.tar.gz.002.csv), [lk-component-linker-20261004.tar.gz.003.csv](lk-component-linker-20261004.tar.gz.003.csv), [lk-component-linker-20261004.tar.gz.004.csv](lk-component-linker-20261004.tar.gz.004.csv).
