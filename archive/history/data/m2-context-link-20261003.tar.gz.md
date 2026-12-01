# m2-context-link-20261003.tar.gz

Recorded 2026-10-10 from `results/m2-context-link-20261003.tar.gz`. Run date 2026-10-03 (name); workstream M2; stored allocation 43,839,488 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/net/BUSYBOX-ABI-MEMORY.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/net/BUSYBOX-ABI-MEMORY.md):

> Raw paired coverage, compiler logs, emitted objects, and three completed
> four-vCPU KVM guest logs (100, 100, 52 cases; QEMU exit 0 each):
> `results/m2-context-link-20261003/full/` and
> `results/m2-memory-20261003/full/`. The selected coverage and objects are in
> `results/m2-memory-20261003/merged/`; the preceding BTF-selected set is in
> `results/m2-btf-retry-20261003/merged/`. Both arms use Ubuntu clang/LLVM
> 18.1.3 and Linux 7.1.8 from image SHA-256
> `1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
> The selected set combines individually KVM-checked objects; it was not
> reloaded as a single batch. These are synthetic-entry admission results,
> not composed BusyBox execution. Arena compatibility provides isolation, not
> verification.

Recorded command/input/tool observations:

- `m2-context-link-20261003/full/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `m2-context-link-20261003/full/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `m2-context-link-20261003/full/guests/2/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-context-link-20261003/full/guests/0/guest.log`: libbpf: failed to find BTF for extern 'phys_base': -2
- `m2-context-link-20261003/full/guests/0/guest.log`: OPEN_FAIL -2
- `m2-context-link-20261003/full/whole-forms.tsv`: rows=52639
- `m2-context-link-20261003/full/whole-forms.tsv`: counts.kind.module_asm=15511
- `m2-context-link-20261003/full/whole-forms.tsv`: counts.kind.asm=32515
- `m2-context-link-20261003.tar.gz:artifact-counts`: member_bytes=226839161
- `m2-context-link-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=9
- `m2-context-link-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=252

The extract contains 36,677 observation/field/table rows from 39 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 4,937 regular files and read 4,647 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m2-context-link-20261003.tar.gz.001.csv](m2-context-link-20261003.tar.gz.001.csv), [m2-context-link-20261003.tar.gz.002.csv](m2-context-link-20261003.tar.gz.002.csv), [m2-context-link-20261003.tar.gz.003.csv](m2-context-link-20261003.tar.gz.003.csv), [m2-context-link-20261003.tar.gz.004.csv](m2-context-link-20261003.tar.gz.004.csv).
