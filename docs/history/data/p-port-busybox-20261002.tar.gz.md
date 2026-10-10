# p-port-busybox-20261002.tar.gz

Recorded 2026-10-10 from `results/p-port-busybox-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 188,428,288 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/p-planner/io-port/STATUS.md](../../../experiments/p-planner/io-port/STATUS.md):

> - Works: the exact x86 `inb`/`outb` 8-bit inline-asm forms lower to generic L1 port-I/O kfuncs. Generated declarations carry `.ksyms` BTF metadata, and the guest resolves both kfuncs.
> - Raw evidence: `results/p-port-busybox-20261002/` (ignored), especially `control/coverage.tsv`, `port-btf-paired/coverage.tsv`, and `port-btf-paired/guests/0/guest.log`.
> - Image: SHA-256 `9ca0983c1b0fda29c4252b4d64e6e145103fe359f84e12026ff20e687251364a`, with matching whole-kernel IR in `/tmp/p-port-lto-20261002/lto-vmlinux.o.0.4.opt.bc`. BusyBox KVM trace selected 1,030 exact IR functions, with zero trace drops or overruns.
> - Compiler: Clang/LLVM 18.1.3. Both arms used the same image, IR, selected functions, kernel BTF IDs, and saved compiler pass snapshot. Only the two port-form table rows differed.
> - Control: **109/1,030 BPF compiled; 15/1,030 stock-verifier admitted**. Port rule: **111/1,030 BPF compiled; 15/1,030 admitted**. The only changed functions are `io_serial_in` and `io_serial_out`, both newly compiled.
> - The two BPF objects resolve their kfuncs in the real four-vCPU KVM guest, then the stock verifier rejects a null device-structure dereference supplied by the synthetic entry probe. Their verified count remains zero. This load test does not execute their port-I/O calls; it makes no live-execution claim. Arena isolation is not verification.
> - Next: carry a verifier-typed device handle into the entry contract for these serial functions; preserve the stock verifier's invalid-access rejection until that contract exists.

Recorded command/input/tool observations:

- `p-port-busybox-20261002/port-btf-paired/guests/0/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Fri Oct  2 21:18:35 UTC 2026
- `p-port-busybox-20261002/port-btf-paired/work/6345/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-port-busybox-20261002/port-btf-paired/work/6345/abi.bc -o /workspaces/repository/results/p-port-busybox-20261002/port-btf-paired/objects/6345.o
- `p-port-busybox-20261002/port-btf-paired/work/13408/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-port-busybox-20261002/port-btf-paired/work/13408/abi.bc -o /workspaces/repository/results/p-port-busybox-20261002/port-btf-paired/objects/13408.o

Observed results (source statements, including failed attempts):

- `p-port-busybox-20261002/control-frontier/executed-frontier.tsv`: counts.baseline_failure.=1030
- `p-port-busybox-20261002/comparison.tsv`: counts.control_first_failure.unmapped_x86_operation=2
- `p-port-busybox-20261002/whole-forms.tsv`: rows=52536
- `p-port-busybox-20261002/whole-forms.tsv`: counts.kind.module_asm=15424
- `p-port-busybox-20261002/whole-forms.tsv`: counts.kind.asm=32501
- `p-port-busybox-20261002.tar.gz:artifact-counts`: member_bytes=1435906570
- `p-port-busybox-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=10
- `p-port-busybox-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=440

The extract contains 52,019 observation/field/table rows from 79 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 3,516 regular files and read 2,733 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- p-port-busybox-20261002/effect-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-port-busybox-20261002.tar.gz.001.csv](p-port-busybox-20261002.tar.gz.001.csv), [p-port-busybox-20261002.tar.gz.002.csv](p-port-busybox-20261002.tar.gz.002.csv), [p-port-busybox-20261002.tar.gz.003.csv](p-port-busybox-20261002.tar.gz.003.csv), [p-port-busybox-20261002.tar.gz.004.csv](p-port-busybox-20261002.tar.gz.004.csv), [p-port-busybox-20261002.tar.gz.005.csv](p-port-busybox-20261002.tar.gz.005.csv), [p-port-busybox-20261002.tar.gz.006.csv](p-port-busybox-20261002.tar.gz.006.csv), [p-port-busybox-20261002.tar.gz.header-audit.csv](p-port-busybox-20261002.tar.gz.header-audit.csv).
