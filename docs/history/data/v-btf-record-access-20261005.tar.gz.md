# v-btf-record-access-20261005.tar.gz

Recorded 2026-10-10 from `results/v-btf-record-access-20261005.tar.gz`. Run date 2026-10-05 (name); lane V; stored allocation 220,758,016 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Raw: `results/v-btf-record-access-20261005.tar.gz`. The cited focused
> `14716-control.bc` and `14716-candidate.bc` preserve the actual codegen inputs;
> read-only LLVM/libbpf diagnoses locate the lost call contract. Full source IR
> and images stay outside results. Original emitted objects are referenced by
> their recorded hashes in `results/v-btf-intrinsic-params-20261005.tar.gz`.
> Python only orchestrates compilers/KVM and reads results.

Recorded command/input/tool observations:

- `v-btf-record-access-20261005/composed/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 15:32:17 UTC 2026
- `v-btf-record-access-20261005/composed/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 15:32:17 UTC 2026
- `v-btf-record-access-20261005/full/4346-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/v-btf-record-access/modules/functions/4346/10.bc -o /workspaces/repository/.build/v-btf-record-access/modules/objects/4346.o

Observed results (source statements, including failed attempts):

- `v-btf-record-access-20261005/composed/guest-wire.log`: COMPOSED_RESULT substituted=20 exercised=18 compiled_calls=4306 fallbacks=17 first_divergence=-1
- `v-btf-record-access-20261005/composed/guest.log`: COMPOSED_RESULT substituted=20 exercised=18 compiled_calls=4306 fallbacks=17 first_divergence=-1
- `v-btf-record-access-20261005/composed/guest-wire.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `v-btf-record-access-20261005/composed/guest-wire.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `v-btf-record-access-20261005/composed/guest-wire.log`: PROGRAM ebpfos_program PASS fd=8
- `v-btf-record-access-20261005/original-load/build.tsv`: counts.reason.error: kernel-src/fs/exec.c:1060:3: in function unshare_sighand void (ptr, ptr): A call to built-in function 'memcpy' is not supported.=1
- `v-btf-record-access-20261005/original-load/build.tsv`: counts.reason.error: kernel-src/mm/mmap.c:1230:8: in function vm_brk_flags void (i64, i64, i1, ptr): 0x5817a8d50080: i64 = GlobalAddress<ptr @do_vmi_munmap> 0, kernel-src/mm/mmap.c:1230:8 too many arguments=1
- `v-btf-record-access-20261005/original-load/build.tsv`: counts.reason.error: <unknown>:0:0: in function ebpfos_function_entry ptr (ptr, ptr, ptr, i64, i64, ptr): stack arguments are not supported=1

The extract contains 182,457 observation/field/table rows from 2049 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 36,186 regular files and read 18,656 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- v-btf-record-access-20261005/candidate-focus/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-btf-record-access-20261005/candidate-focus/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-btf-record-access-20261005/runtime-noreturn-flags.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-btf-record-access-20261005/layout-control/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-btf-record-access-20261005/layout-control/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-btf-record-access-20261005/full/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-btf-record-access-20261005/full/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-btf-record-access-20261005/name-to-int-scopes.tsv: 11 rows disagree with the table header

19 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [v-btf-record-access-20261005.tar.gz.001.csv](v-btf-record-access-20261005.tar.gz.001.csv), [v-btf-record-access-20261005.tar.gz.002.csv](v-btf-record-access-20261005.tar.gz.002.csv), [v-btf-record-access-20261005.tar.gz.003.csv](v-btf-record-access-20261005.tar.gz.003.csv), [v-btf-record-access-20261005.tar.gz.004.csv](v-btf-record-access-20261005.tar.gz.004.csv), [v-btf-record-access-20261005.tar.gz.005.csv](v-btf-record-access-20261005.tar.gz.005.csv), [v-btf-record-access-20261005.tar.gz.006.csv](v-btf-record-access-20261005.tar.gz.006.csv), [v-btf-record-access-20261005.tar.gz.007.csv](v-btf-record-access-20261005.tar.gz.007.csv), [v-btf-record-access-20261005.tar.gz.008.csv](v-btf-record-access-20261005.tar.gz.008.csv), [v-btf-record-access-20261005.tar.gz.009.csv](v-btf-record-access-20261005.tar.gz.009.csv), [v-btf-record-access-20261005.tar.gz.010.csv](v-btf-record-access-20261005.tar.gz.010.csv), [v-btf-record-access-20261005.tar.gz.011.csv](v-btf-record-access-20261005.tar.gz.011.csv), [v-btf-record-access-20261005.tar.gz.012.csv](v-btf-record-access-20261005.tar.gz.012.csv), [v-btf-record-access-20261005.tar.gz.013.csv](v-btf-record-access-20261005.tar.gz.013.csv), [v-btf-record-access-20261005.tar.gz.014.csv](v-btf-record-access-20261005.tar.gz.014.csv), [v-btf-record-access-20261005.tar.gz.015.csv](v-btf-record-access-20261005.tar.gz.015.csv), [v-btf-record-access-20261005.tar.gz.016.csv](v-btf-record-access-20261005.tar.gz.016.csv), [v-btf-record-access-20261005.tar.gz.017.csv](v-btf-record-access-20261005.tar.gz.017.csv), [v-btf-record-access-20261005.tar.gz.018.csv](v-btf-record-access-20261005.tar.gz.018.csv), [v-btf-record-access-20261005.tar.gz.019.csv](v-btf-record-access-20261005.tar.gz.019.csv), [v-btf-record-access-20261005.tar.gz.020.csv](v-btf-record-access-20261005.tar.gz.020.csv), [v-btf-record-access-20261005.tar.gz.021.csv](v-btf-record-access-20261005.tar.gz.021.csv), [v-btf-record-access-20261005.tar.gz.022.csv](v-btf-record-access-20261005.tar.gz.022.csv), [v-btf-record-access-20261005.tar.gz.023.csv](v-btf-record-access-20261005.tar.gz.023.csv), [v-btf-record-access-20261005.tar.gz.024.csv](v-btf-record-access-20261005.tar.gz.024.csv), [v-btf-record-access-20261005.tar.gz.025.csv](v-btf-record-access-20261005.tar.gz.025.csv), [v-btf-record-access-20261005.tar.gz.026.csv](v-btf-record-access-20261005.tar.gz.026.csv), [v-btf-record-access-20261005.tar.gz.027.csv](v-btf-record-access-20261005.tar.gz.027.csv).
