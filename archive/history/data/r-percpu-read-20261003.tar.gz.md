# r-percpu-read-20261003.tar.gz

Recorded 2026-10-10 from `results/r-percpu-read-20261003.tar.gz`. Run date 2026-10-03 (name); workstream R; stored allocation 12,288 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/percpu-read-metric.md](../../../docs/history/runtime-before-end-state/percpu-read-metric.md):

> Raw coverage and guest output: `results/r-percpu-read-20261003/first17/`
> and `results/r-percpu-read-20261003/extra12/`. Both guests recorded four
> CPUs, `F_GUEST_END`, QEMU exit 0, Linux 7.1.8's stock verifier, and the
> matching image SHA-256
> `1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
> Clang/LLVM is Ubuntu 18.1.3. The existing image and one linked IR file were
> reused; intermediate IR and guest initramfs stayed outside `results/`.
> These synthetic-entry probes did not execute compiled BusyBox calls.

Recorded command/input/tool observations:

- `r-percpu-read-20261003/extra12/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `r-percpu-read-20261003/first17/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026

Observed results (source statements, including failed attempts):

- `r-percpu-read-20261003/extra12/guests/0/guest.log`: libbpf: failed to find BTF for extern '__SCT__tp_func_mm_lru_activate': -2
- `r-percpu-read-20261003/extra12/guests/0/guest.log`: OPEN_FAIL -2
- `r-percpu-read-20261003/extra12/guests/0/qemu-exit-code.txt`: 0
- `r-percpu-read-20261003/extra12/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-percpu-read-20261003/extra12/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `r-percpu-read-20261003/first17/coverage.tsv`: numeric.indirect_calls.count=17
- `r-percpu-read-20261003.tar.gz:artifact-counts`: regular_files=14
- `r-percpu-read-20261003.tar.gz:artifact-counts`: member_bytes=50836

The extract contains 714 observation/field/table rows from 5 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 14 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [r-percpu-read-20261003.tar.gz.001.csv](r-percpu-read-20261003.tar.gz.001.csv).
