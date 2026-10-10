# q-kop-post-cr3-20261003.tar.gz

Recorded 2026-10-10 from `results/q-kop-post-cr3-20261003.tar.gz`. Run date 2026-10-03 (name); lane Q; stored allocation 4,268,032 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> The bound `MOV64rc` CR3 read has a typed proof service and the exact MC
> `mov %cr3,%rax` bytes (`0f20d8`). Kernel `5e8b63ac0` built image SHA256
> `cba9dda95ca475ddfd27ab5266eb23e0a254fb98036694f78f1b47ad02ab2e97`.
> The stock verifier admitted a program that calls the KOperation and its read
> service. The JIT contained the bound native sequence once, and both results
> matched for 16 runs on each of four vCPUs. Raw output is
> `results/p-kop-opcodes/read-cr3-kvm/guest.log`. The recipe binds CR3 and RAX
> specifically; writes and other control registers remain unhandled.
> The exact 999-function rerun at parent `46f410b0`, including the concrete
> encoding check, used the same pinned matching image, IR, bindings, and flags.
> Three four-vCPU KVM guest batches completed with 260 BPF codegen passes and
> 95 ordinary stock-verifier admissions, unchanged from `5b3bdc36`. Raw
> output is `results/q-kop-post-cr3-20261003/` and
> `results/p-kop-opcodes/canonical-post-cr3.log`. That pinned image predates
> the CR3 KOperation, and P does not yet lower the source CR3 read to it, so
> the attributable verified-function gain is zero. The six dead-entry retries
> and composed BusyBox execution were not rerun.

Recorded command/input/tool observations:

- `q-kop-post-cr3-20261003/guests/0/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `q-kop-post-cr3-20261003/guests/2/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `q-kop-post-cr3-20261003/work/12314/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/q-kop-post-cr3-20261003/work/12314/optimized.bc -o /workspaces/repository/results/q-kop-post-cr3-20261003/objects/12314.o
- `q-kop-post-cr3-20261003/work/12314/codegen-unoptimized.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/q-kop-post-cr3-20261003/work/12314/inline.bc -o /workspaces/repository/results/q-kop-post-cr3-20261003/objects/12314.o
- `q-kop-post-cr3-20261003/work/3551/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/q-kop-post-cr3-20261003/work/3551/optimized.bc -o /workspaces/repository/results/q-kop-post-cr3-20261003/objects/3551.o
- `q-kop-post-cr3-20261003/work/6345/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/q-kop-post-cr3-20261003/work/6345/optimized.bc -o /workspaces/repository/results/q-kop-post-cr3-20261003/objects/6345.o
- `q-kop-post-cr3-20261003/work/3162/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/q-kop-post-cr3-20261003/work/3162/optimized.bc -o /workspaces/repository/results/q-kop-post-cr3-20261003/objects/3162.o
- `q-kop-post-cr3-20261003/work/13470/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/q-kop-post-cr3-20261003/work/13470/optimized.bc -o /workspaces/repository/results/q-kop-post-cr3-20261003/objects/13470.o

Observed results (source statements, including failed attempts):

- `q-kop-post-cr3-20261003/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `q-kop-post-cr3-20261003/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `q-kop-post-cr3-20261003/guests/0/guest.log`: OPEN_FAIL -2
- `q-kop-post-cr3-20261003/guests/0/guest.log`: libbpf: Error in probe_ldimm64_full_range_off(): Program unexpectedly failed with message: .
- `q-kop-post-cr3-20261003/inventory/functions.tsv`: numeric.internal_calls.count=20802
- `q-kop-post-cr3-20261003/inventory/functions.tsv`: numeric.donor_calls.count=20802
- `q-kop-post-cr3-20261003/inventory/functions.tsv`: numeric.indirect_calls.count=20802
- `q-kop-post-cr3-20261003/guests/0/qemu-exit-code.txt`: 0
- `q-kop-post-cr3-20261003/guests/0/guest.log`: Command line: console=ttyS0 init=/init panic=-1
- `q-kop-post-cr3-20261003/guests/0/guest.log`: Kernel command line: console=ttyS0 init=/init panic=-1
- `q-kop-post-cr3-20261003/machine-table.tsv`: counts.kind.asm=572
- `q-kop-post-cr3-20261003/machine-table.tsv`: counts.kind.intrinsic=2
- `q-kop-post-cr3-20261003/machine-table.tsv`: counts.kind.module_asm=384
- `q-kop-post-cr3-20261003/machine-table.tsv`: counts.call_kind.call=563
- `q-kop-post-cr3-20261003/machine-table.tsv`: counts.call_kind.callbr=11
- `q-kop-post-cr3-20261003/machine-table.tsv`: counts.call_kind.module=384

The extract contains 127,989 observation/field/table rows from 74 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 5,470 regular files and read 5,442 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- q-kop-post-cr3-20261003/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-post-cr3-20261003/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-post-cr3-20261003/guests/1/guest.log: 3701956 bytes of text not read
- q-kop-post-cr3-20261003/work/12314/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-post-cr3-20261003/work/4792/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-post-cr3-20261003/work/4795/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-post-cr3-20261003/work/2512/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-post-cr3-20261003/work/4761/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

67 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [q-kop-post-cr3-20261003.tar.gz.001.csv](q-kop-post-cr3-20261003.tar.gz.001.csv), [q-kop-post-cr3-20261003.tar.gz.002.csv](q-kop-post-cr3-20261003.tar.gz.002.csv), [q-kop-post-cr3-20261003.tar.gz.003.csv](q-kop-post-cr3-20261003.tar.gz.003.csv), [q-kop-post-cr3-20261003.tar.gz.004.csv](q-kop-post-cr3-20261003.tar.gz.004.csv), [q-kop-post-cr3-20261003.tar.gz.005.csv](q-kop-post-cr3-20261003.tar.gz.005.csv), [q-kop-post-cr3-20261003.tar.gz.006.csv](q-kop-post-cr3-20261003.tar.gz.006.csv), [q-kop-post-cr3-20261003.tar.gz.007.csv](q-kop-post-cr3-20261003.tar.gz.007.csv), [q-kop-post-cr3-20261003.tar.gz.008.csv](q-kop-post-cr3-20261003.tar.gz.008.csv), [q-kop-post-cr3-20261003.tar.gz.009.csv](q-kop-post-cr3-20261003.tar.gz.009.csv), [q-kop-post-cr3-20261003.tar.gz.010.csv](q-kop-post-cr3-20261003.tar.gz.010.csv), [q-kop-post-cr3-20261003.tar.gz.011.csv](q-kop-post-cr3-20261003.tar.gz.011.csv), [q-kop-post-cr3-20261003.tar.gz.012.csv](q-kop-post-cr3-20261003.tar.gz.012.csv), [q-kop-post-cr3-20261003.tar.gz.013.csv](q-kop-post-cr3-20261003.tar.gz.013.csv).
