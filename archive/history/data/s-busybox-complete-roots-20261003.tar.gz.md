# s-busybox-complete-roots-20261003.tar.gz

Recorded 2026-10-10 from `results/s-busybox-complete-roots-20261003.tar.gz`. Run date 2026-10-03 (name); workstream S; stored allocation 252,059,648 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> The preceding R result was 221/65. This control is 222/65 and retains all
> of its admitted IDs. Shared codegen differences are two additional objects
> (`_raw_read_lock`, `get_fs_type`) and one missing object
> (`___task_rq_lock`); all three stop before admission. The shared difference
> is not credited to argument selection. The paired mode itself is +0/+3.
>
> Raw final run: `results/s-busybox-complete-roots-20261003/`:
>
> - `control-shared/coverage.tsv`, `candidate-shared/coverage.tsv`,
>   `paired-counts.json`, and `newly-admitted.tsv` record the full set.
> - Each arm loads all 222 objects afresh in three real four-vCPU KVM guests
>   (`-enable-kvm -cpu host -smp 4`). All six logs record four CPUs,
>   `F_GUEST_END`, QEMU exit 0 and the matching image hash. Guest logs and
>   `initramfs.cpio.gz` retain raw outcomes and actual load inputs.
> - `control-pilot` / `candidate-pilot` record the focused **6/3 → 6/6** pair.
>   `paired-shared.py`, `run-driver.py`, `root-candidate.cpp` and
>   `koperation-ids.tsv` retain the replay recipe; the plugin is
>   `.build/s-busybox-pointer-fields/root-complete.so`.
> - Intermediate IR and finished unpacked guest inputs are removed; assembly
>   diagnostics are compressed. Large kernel images and linked IR remain
>   outside results. The minimal guest's unsupported final `ioperm` causes
>   init to panic after the completed census. The shared runner expects
>   debug-exit status 1 and returns 1. These are loader results, not shutdown
>   or compiled-body execution claims; timeouts are not admissions.

Recorded command/input/tool observations:

- `s-busybox-complete-roots-20261003/control-shared/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `s-busybox-complete-roots-20261003/control-shared/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `s-busybox-complete-roots-20261003/control-shared/guests/2/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026

Observed results (source statements, including failed attempts):

- `s-busybox-complete-roots-20261003/newly-admitted.tsv`: counts.control_failure.verifier_invalid_access=3
- `s-busybox-complete-roots-20261003/control-shared/coverage-original-parser.tsv`: counts.first_failure.unmapped_x86_operation=724
- `s-busybox-complete-roots-20261003/koperation-ids.tsv`: rows=9
- `s-busybox-complete-roots-20261003/newly-admitted.tsv`: rows=3
- `s-busybox-complete-roots-20261003/cli-help.txt`: --retry-incomplete    on resume, retry cases from a failed guest batch
- `s-busybox-complete-roots-20261003.tar.gz:artifact-counts`: regular_files=8308
- `s-busybox-complete-roots-20261003.tar.gz:artifact-counts`: member_bytes=279538928

The extract contains 89,038 observation/field/table rows from 116 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 8,308 regular files and read 7,792 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [s-busybox-complete-roots-20261003.tar.gz.001.csv](s-busybox-complete-roots-20261003.tar.gz.001.csv), [s-busybox-complete-roots-20261003.tar.gz.002.csv](s-busybox-complete-roots-20261003.tar.gz.002.csv), [s-busybox-complete-roots-20261003.tar.gz.003.csv](s-busybox-complete-roots-20261003.tar.gz.003.csv), [s-busybox-complete-roots-20261003.tar.gz.004.csv](s-busybox-complete-roots-20261003.tar.gz.004.csv), [s-busybox-complete-roots-20261003.tar.gz.005.csv](s-busybox-complete-roots-20261003.tar.gz.005.csv), [s-busybox-complete-roots-20261003.tar.gz.006.csv](s-busybox-complete-roots-20261003.tar.gz.006.csv), [s-busybox-complete-roots-20261003.tar.gz.007.csv](s-busybox-complete-roots-20261003.tar.gz.007.csv), [s-busybox-complete-roots-20261003.tar.gz.008.csv](s-busybox-complete-roots-20261003.tar.gz.008.csv), [s-busybox-complete-roots-20261003.tar.gz.009.csv](s-busybox-complete-roots-20261003.tar.gz.009.csv), [s-busybox-complete-roots-20261003.tar.gz.010.csv](s-busybox-complete-roots-20261003.tar.gz.010.csv), [s-busybox-complete-roots-20261003.tar.gz.011.csv](s-busybox-complete-roots-20261003.tar.gz.011.csv).
