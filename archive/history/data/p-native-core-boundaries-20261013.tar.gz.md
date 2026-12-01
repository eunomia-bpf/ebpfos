# p-native-core-boundaries-20261013.tar.gz

Recorded 2026-10-10 from `results/p-native-core-boundaries-20261013.tar.gz`. Run date 2026-10-13 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-core-boundaries-20261013.md](../../../experiments/p-asm-files/native-core-boundaries-20261013.md):

> Before selection, WK `140427Z` ranks `__show_regs`, `do_arch_prctl_64` and both preemption thunks at **841 overlapping BusyBox closures each**; P-owned admission losses: 0. Six original boundaries are added together: the debug getter, CPU-local add/sub/decrement-test and both `.S` thunks. **207 declared / 150 registered / 57 unavailable**, listed with actual prototypes in the key CSV.
> Two scoped callers gain ten checked native sites (16→26), with one compilation gain and no loss. `do_arch_prctl_64` still needs the inline call's register ABI; `__show_regs` retains ordinary `_printk`, `show_iret_regs` and `do_trace_read_msr` dependencies. V/SC: registration does not turn the assembly RSP output into the original thunk's `void()` C return. No new lifting, KOperation, verifier rule, native-entry execution or caller admission is claimed.
> WK next-boundary image `.build/p-native-core-boundaries-20261013/image`, SHA `278cb70f36ce`; kernel `555968c86f`. Compressed raw `results/p-native-core-boundaries-20261013/` retains bulk selection/failure list, configured source replay, both caller arms, exact BTF readback and the owned 240-second KVM registration boot (power-off/reclaimed). WK alone measures the containing full-run effect.

Recorded command/input/tool observations:

- `p-native-core-boundaries-20261013/registration/initcalls.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `p-native-core-boundaries-20261013/registration/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `p-native-core-boundaries-20261013/after-original-dis.log.gz`: !53 = distinct !DICompileUnit(language: DW_LANG_C11, file: !54, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !55, retainedTypes: !1018, globals: !7754, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `p-native-core-boundaries-20261013/bulk-selection.log.gz`: "status": "failed"
- `p-native-core-boundaries-20261013/bulk-selection.log.gz`: "failed": 57
- `p-native-core-boundaries-20261013/registration/initcalls.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-native-core-boundaries-20261013/registration/initcalls.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `p-native-core-boundaries-20261013/registration/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-native-core-boundaries-20261013/selection.json.gz`: entries[205].status=existing
- `p-native-core-boundaries-20261013/selection.json.gz`: entries[206].status=existing
- `p-native-core-boundaries-20261013/selection.json.gz`: failed=57

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 118 regular files and read 92 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-core-boundaries-20261013.tar.gz.001.csv](p-native-core-boundaries-20261013.tar.gz.001.csv).
