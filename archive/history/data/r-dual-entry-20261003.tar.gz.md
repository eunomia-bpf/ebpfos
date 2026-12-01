# r-dual-entry-20261003.tar.gz

Recorded 2026-10-10 from `results/r-dual-entry-20261003.tar.gz`. Run date 2026-10-03 (name); workstream R; stored allocation 21,340,160 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/dual-entry-metric.md](../../../docs/history/runtime-before-end-state/dual-entry-metric.md):

> Both arms use the same 993-function selection, linked IR, and Linux 7.1.8
> image SHA-256 `1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
> The compiler is Ubuntu Clang/LLVM 18.1.3. The retry uses the control's
> machine lowering and the generic F entry and prune passes in this commit.
> The 69 objects were loaded in a real KVM guest with four CPUs and 3 GiB RAM.
> Its log ends with all 69 `F_CASE_END` records and `F_GUEST_END`; QEMU exited
> 0. Raw coverage, compiler logs, frozen recipe, selected names, and guest log
> are under `results/r-dual-entry-20261003/invalid-access-69/` and its
> `../driver/` directory. Generated assembly and disposable guest images were
> removed after verification to conserve disk.

Recorded command/input/tool observations:

- `r-dual-entry-20261003/invalid-access-69/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `r-dual-entry-20261003/invalid-access-69/work/12217/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-dual-entry-20261003/invalid-access-69/work/12217/abi.bc -o /workspaces/repository/results/r-dual-entry-20261003/invalid-access-69/objects/12217.o
- `r-dual-entry-20261003/invalid-access-69/work/12741/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-dual-entry-20261003/invalid-access-69/work/12741/abi.bc -o /workspaces/repository/results/r-dual-entry-20261003/invalid-access-69/objects/12741.o

Observed results (source statements, including failed attempts):

- `r-dual-entry-20261003/invalid-access-69/guests/0/guest.log`: libbpf: object '2936__unit__clo': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `r-dual-entry-20261003/invalid-access-69/guests/0/guest.log`: libbpf: Error in probe_ldimm64_full_range_off(): Program unexpectedly failed with message: .
- `r-dual-entry-20261003/invalid-access-69/inventory/functions.tsv`: rows=20800
- `r-dual-entry-20261003/invalid-access-69/inventory/functions.tsv`: numeric.internal_calls.count=20800
- `r-dual-entry-20261003/invalid-access-69/inventory/functions.tsv`: numeric.donor_calls.count=20800
- `r-dual-entry-20261003.tar.gz:artifact-counts`: member_bytes=65252803
- `r-dual-entry-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=14
- `r-dual-entry-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=76

The extract contains 28,448 observation/field/table rows from 15 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,275 regular files and read 1,131 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [r-dual-entry-20261003.tar.gz.001.csv](r-dual-entry-20261003.tar.gz.001.csv), [r-dual-entry-20261003.tar.gz.002.csv](r-dual-entry-20261003.tar.gz.002.csv), [r-dual-entry-20261003.tar.gz.003.csv](r-dual-entry-20261003.tar.gz.003.csv), [r-dual-entry-20261003.tar.gz.004.csv](r-dual-entry-20261003.tar.gz.004.csv).
