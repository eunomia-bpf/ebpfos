# u-busybox-cmpxchg8-20261003.tar.gz

Recorded 2026-10-10 from `results/u-busybox-cmpxchg8-20261003.tar.gz`. Run date 2026-10-03 (name); workstream U; stored allocation 165,765,120 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> The set is the same 993 BusyBox-executed functions from
> `results/u-busybox-cmpxchg8-20261003/trace/executed-functions.tsv`, image SHA-256
> `1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`, and
> linked IR `/tmp/u-busybox-ipi-20261003/cmpxchg8-vmlinux.o.0.4.opt.bc`.
> Both arms freeze root base `8dfd30c0`, context `0c03b248`, machine imports
> `c434c50b`, ABI `8f6cd71e`, and target inlining `90eb351a`. The F/P/U,
> pruning, map, arena and operation-table inputs remain from the existing
> `3a0298ea` experiment stack. Both additionally use the committed standard
> entry O2 rule (`8291905f`, defaulted in `174d7f7d`), with its codegen fallback;
> the orchestration source is frozen at `8dfd30c0`. Clang/LLVM is Ubuntu 18.1.3
> and the guest is Linux 7.1.8 with the stock verifier and unchanged
> 1,000,000-instruction complexity limit.

Recorded command/input/tool observations:

- `u-busybox-cmpxchg8-20261003/probe2/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `u-busybox-cmpxchg8-20261003/probe2/work/11358/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-cmpxchg8-20261003/probe2/work/11358/abi.bc -o /workspaces/repository/results/u-busybox-cmpxchg8-20261003/probe2/objects/11358.o
- `u-busybox-cmpxchg8-20261003/candidate/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026

Observed results (source statements, including failed attempts):

- `u-busybox-cmpxchg8-20261003/probe2/guests/0/guest.log`: libbpf: object '11358__unit__cl': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `u-busybox-cmpxchg8-20261003/probe2/guests/0/guest.log`: libbpf: Error in probe_ldimm64_full_range_off(): Program unexpectedly failed with message: .
- `u-busybox-cmpxchg8-20261003/whole-forms.tsv`: rows=52639
- `u-busybox-cmpxchg8-20261003/whole-forms.tsv`: counts.kind.module_asm=15511
- `u-busybox-cmpxchg8-20261003/whole-forms.tsv`: counts.kind.asm=32515
- `u-busybox-cmpxchg8-20261003.tar.gz:artifact-counts`: member_bytes=411661228
- `u-busybox-cmpxchg8-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=28
- `u-busybox-cmpxchg8-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=632

The extract contains 159,985 observation/field/table rows from 268 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 8,298 regular files and read 7,512 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-busybox-cmpxchg8-20261003.tar.gz.001.csv](u-busybox-cmpxchg8-20261003.tar.gz.001.csv), [u-busybox-cmpxchg8-20261003.tar.gz.002.csv](u-busybox-cmpxchg8-20261003.tar.gz.002.csv), [u-busybox-cmpxchg8-20261003.tar.gz.003.csv](u-busybox-cmpxchg8-20261003.tar.gz.003.csv), [u-busybox-cmpxchg8-20261003.tar.gz.004.csv](u-busybox-cmpxchg8-20261003.tar.gz.004.csv), [u-busybox-cmpxchg8-20261003.tar.gz.005.csv](u-busybox-cmpxchg8-20261003.tar.gz.005.csv), [u-busybox-cmpxchg8-20261003.tar.gz.006.csv](u-busybox-cmpxchg8-20261003.tar.gz.006.csv), [u-busybox-cmpxchg8-20261003.tar.gz.007.csv](u-busybox-cmpxchg8-20261003.tar.gz.007.csv), [u-busybox-cmpxchg8-20261003.tar.gz.008.csv](u-busybox-cmpxchg8-20261003.tar.gz.008.csv), [u-busybox-cmpxchg8-20261003.tar.gz.009.csv](u-busybox-cmpxchg8-20261003.tar.gz.009.csv), [u-busybox-cmpxchg8-20261003.tar.gz.010.csv](u-busybox-cmpxchg8-20261003.tar.gz.010.csv), [u-busybox-cmpxchg8-20261003.tar.gz.011.csv](u-busybox-cmpxchg8-20261003.tar.gz.011.csv), [u-busybox-cmpxchg8-20261003.tar.gz.012.csv](u-busybox-cmpxchg8-20261003.tar.gz.012.csv), [u-busybox-cmpxchg8-20261003.tar.gz.013.csv](u-busybox-cmpxchg8-20261003.tar.gz.013.csv), [u-busybox-cmpxchg8-20261003.tar.gz.014.csv](u-busybox-cmpxchg8-20261003.tar.gz.014.csv), [u-busybox-cmpxchg8-20261003.tar.gz.015.csv](u-busybox-cmpxchg8-20261003.tar.gz.015.csv), [u-busybox-cmpxchg8-20261003.tar.gz.016.csv](u-busybox-cmpxchg8-20261003.tar.gz.016.csv), [u-busybox-cmpxchg8-20261003.tar.gz.017.csv](u-busybox-cmpxchg8-20261003.tar.gz.017.csv).
