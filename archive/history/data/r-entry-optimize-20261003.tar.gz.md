# r-entry-optimize-20261003.tar.gz

Recorded 2026-10-10 from `results/r-entry-optimize-20261003.tar.gz`. Run date 2026-10-03 (name); workstream R; stored allocation 1,822,720 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/entry-optimize-metric.md](../../../docs/history/runtime-before-end-state/entry-optimize-metric.md):

> Control and candidate used the same linked IR, KOperation table, plugins, and
> Linux 7.1.8 image, SHA-256
> `1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
> Clang/LLVM was Ubuntu 18.1.3. Six real 4-vCPU, 3-GiB KVM guest batches ended
> with `F_GUEST_END`. Compact raw coverage, compiler logs, guest output, and
> exact input hashes are in `results/r-entry-optimize-20261003/full/`.

Recorded command/input/tool observations:

- `r-entry-optimize-20261003/full/candidate/guest-1.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `r-entry-optimize-20261003/full/candidate/guest-0.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `r-entry-optimize-20261003/full/candidate/guest-2.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026

Observed results (source statements, including failed attempts):

- `r-entry-optimize-20261003/full/candidate/run.log`: candidate 844 109 __mod_zone_page_state codegen_failed
- `r-entry-optimize-20261003/full/candidate/guest-1.log.gz`: libbpf: object '6452__unit__clo': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `r-entry-optimize-20261003/full/manifest.json`: counts.control.selected=993
- `r-entry-optimize-20261003/full/manifest.json`: counts.control.compiled=231
- `r-entry-optimize-20261003/full/manifest.json`: counts.control.verified=76
- `r-entry-optimize-20261003/full/control/guest-2.log.gz`: processed 91 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `r-entry-optimize-20261003.tar.gz:artifact-counts`: regular_files=15
- `r-entry-optimize-20261003.tar.gz:artifact-counts`: member_bytes=2534822

The extract contains 41,329 observation/field/table rows from 6 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 15 regular files and read 14 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [r-entry-optimize-20261003.tar.gz.001.csv](r-entry-optimize-20261003.tar.gz.001.csv), [r-entry-optimize-20261003.tar.gz.002.csv](r-entry-optimize-20261003.tar.gz.002.csv), [r-entry-optimize-20261003.tar.gz.003.csv](r-entry-optimize-20261003.tar.gz.003.csv), [r-entry-optimize-20261003.tar.gz.004.csv](r-entry-optimize-20261003.tar.gz.004.csv), [r-entry-optimize-20261003.tar.gz.005.csv](r-entry-optimize-20261003.tar.gz.005.csv).
