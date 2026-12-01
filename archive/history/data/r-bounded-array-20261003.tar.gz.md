# r-bounded-array-20261003.tar.gz

Recorded 2026-10-10 from `results/r-bounded-array-20261003.tar.gz`. Run date 2026-10-03 (name); workstream R; stored allocation 1,605,632 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/bounded-array-graph-metric.md](../../../docs/history/runtime-before-end-state/bounded-array-graph-metric.md):

> Raw coverage, delta, and compressed guest logs:
> `results/r-bounded-array-20261003/`. All six real four-vCPU KVM guests reached
> `F_GUEST_END`, exited 0, and used the same bzImage SHA-256
> `1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
> The verifier is stock Linux 7.1.8; compilation used Clang/LLVM 18.1.3.
> The admitted case reports `PROGRAM f_probe_entry PASS` and `LOAD_RESULT 0`.
> Host graph tests verify the source body remains intact and an out-of-bounds
> array index falls back. Arena compat isolation is not verification.

Recorded command/input/tool observations:

- `r-bounded-array-20261003/control-shared/guests/0/guest.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `r-bounded-array-20261003/control-shared/guests/1/guest.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `r-bounded-array-20261003/control-shared/guests/2/guest.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026

Observed results (source statements, including failed attempts):

- `r-bounded-array-20261003/control-shared/guests/0/guest.log.gz`: libbpf: failed to find BTF for extern 'phys_base': -2
- `r-bounded-array-20261003/control-shared/guests/0/guest.log.gz`: OPEN_FAIL -2
- `r-bounded-array-20261003/control-shared/guests/0/qemu-exit-code.txt`: 0
- `r-bounded-array-20261003/control-shared/guests/0/guest.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-bounded-array-20261003/control-shared/guests/0/guest.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `r-bounded-array-20261003/compile-and-load.log`: DONE candidate-shared compiled= 220 verified= 69
- `r-bounded-array-20261003.tar.gz:artifact-counts`: regular_files=35
- `r-bounded-array-20261003.tar.gz:artifact-counts`: member_bytes=2298241

The extract contains 43,025 observation/field/table rows from 12 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 35 regular files and read 29 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [r-bounded-array-20261003.tar.gz.001.csv](r-bounded-array-20261003.tar.gz.001.csv), [r-bounded-array-20261003.tar.gz.002.csv](r-bounded-array-20261003.tar.gz.002.csv), [r-bounded-array-20261003.tar.gz.003.csv](r-bounded-array-20261003.tar.gz.003.csv), [r-bounded-array-20261003.tar.gz.004.csv](r-bounded-array-20261003.tar.gz.004.csv), [r-bounded-array-20261003.tar.gz.005.csv](r-bounded-array-20261003.tar.gz.005.csv).
