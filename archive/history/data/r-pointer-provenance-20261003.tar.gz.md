# r-pointer-provenance-20261003.tar.gz

Recorded 2026-10-10 from `results/r-pointer-provenance-20261003.tar.gz`. Run date 2026-10-03 (name); workstream R; stored allocation 1,359,872 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/pointer-provenance-retry.md](../../../docs/history/runtime-before-end-state/pointer-provenance-retry.md):

> Control: `results/s-busybox-pointer-fields-20261003/candidate-shared/coverage.tsv`.
> Retry: `results/r-pointer-provenance-20261003/candidate/coverage.tsv`.
> The raw retry recipe, selected names, compiler logs, KOperation IDs, and
> guest log are under `results/r-pointer-provenance-20261003/`. Both arms use
> the same linked Clang/LLVM 18.1.3 IR and Linux 7.1.8 image, SHA-256
> `1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
> The retry guest used real KVM with four CPUs and 3 GiB RAM, recorded 90/90
> case ends and `F_GUEST_END`, and QEMU exited 0. As in the control, the guest
> exit helper could not use `ioperm`, so the runner's expected debug-exit code
> 1 was absent after all load cases completed. Results use each case's actual
> loader and verifier status. Generated assembly, ELF objects and guest image
> were removed after the run to conserve shared disk.

Recorded command/input/tool observations:

- `r-pointer-provenance-20261003/candidate/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `r-pointer-provenance-20261003/candidate/work/12217/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-pointer-provenance-20261003/candidate/work/12217/abi.bc -o /workspaces/repository/results/r-pointer-provenance-20261003/candidate/objects/12217.o
- `r-pointer-provenance-20261003/candidate/work/12741/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-pointer-provenance-20261003/candidate/work/12741/abi.bc -o /workspaces/repository/results/r-pointer-provenance-20261003/candidate/objects/12741.o

Observed results (source statements, including failed attempts):

- `r-pointer-provenance-20261003/candidate/guests/0/guest.log`: libbpf: object '747__unit__clos': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `r-pointer-provenance-20261003/candidate/guests/0/guest.log`: libbpf: Error in probe_ldimm64_full_range_off(): Program unexpectedly failed with message: .
- `r-pointer-provenance-20261003/stream/functions.tsv`: rows=20800
- `r-pointer-provenance-20261003/stream/functions.tsv`: numeric.internal_calls.count=20800
- `r-pointer-provenance-20261003/stream/functions.tsv`: numeric.donor_calls.count=20800
- `r-pointer-provenance-20261003.tar.gz:artifact-counts`: regular_files=1291
- `r-pointer-provenance-20261003.tar.gz:artifact-counts`: member_bytes=9579635
- `r-pointer-provenance-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=2

The extract contains 3,768 observation/field/table rows from 5 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,291 regular files and read 1,286 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [r-pointer-provenance-20261003.tar.gz.001.csv](r-pointer-provenance-20261003.tar.gz.001.csv).
