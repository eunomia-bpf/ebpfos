# m3-busybox-rematch-20261003.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m3-busybox-rematch-20261003.tar.gz`. Run date 2026-10-03 (name); lane M3; stored allocation 8,822,784 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/m3-busybox-set/STATUS.md](../../../docs/history/toolchain-before-end-state/m3-busybox-set/STATUS.md):

> - Native-import `.maps` repair removes an unnecessary `llvm.used` marker. Paired four-vCPU diagnostic-cut slice: **10/16 BPF, 3/16 admitted (+0/+0)**; six objects now reach the verifier instead of failing libbpf map parsing. Committed-closure baseline is **4/16, 3/16**. Raw `results/m3-slice-cut-{control-full,mapfix-full}-20261004/`; details `MAP-SECTION.md`. The diagnostic cut is uncommitted; next is a committed-cut rerun. No composed path claim.
> - Pipe-write slice: removed the `runtime_const_shift_right_32` import after a matching-image four-vCPU KVM probe showed libbpf cannot resolve its static `d_hash_shift` symbol (no BTF VAR). Complete pinned-image four-vCPU rerun: **4/16 BPF, 3/16 stock-verifier admitted, +0/+0** versus the prior candidate; `fdget` correctly returns to `___d_drop` as its first stop. Raw `results/m3-runtime-shift-ksym-20261003/guest.log` and `results/m3-slice-runtime-shift-corrected-20261003/`. The earlier 200,000-input native differential established arithmetic equivalence only. Next: `switch_mm_irqs_off` needs U alternatives and Q CR3 effects. Synthetic-entry admission is not composed execution.
> - Pipe-write slice: the existing generic per-CPU store path now handles 32-bit `movl` on a typed, aligned native per-CPU global. `__queue_work` IR verifies; `ksys_write` preflight moves from `__queue_work` to `switch_mm_irqs_off`. Same matching-image four-vCPU KVM slice remains **4/16 BPF, 3/16 stock-verifier admitted**, change **+0/+0**. Raw `results/m3-slice-write32-20261003/slice/`. Next: `switch_mm_irqs_off` after the P instruction lifter and U section pass land. Synthetic-entry admission is not composed execution.
> - Pipe-write slice: generic 16-bit per-CPU OR effect (`kernel` `f15c7bfeb`) advances `ksys_write` preflight from `raise_softirq` to `__queue_work`. Same matching-image four-vCPU KVM slice: **4/16 BPF, 3/16 stock-verifier admitted**, change **+0/+0**. Kernel service object and LLVM import verify; full new-image link is blocked by another lane's unfinished function-route signature. Raw `results/m3-slice-or16-20261003/slice/`; details `SLICE-OR16.md`. Next: rerun on P/U lifter/section landing, then work through `__queue_work`. No composed claim.
> - Pipe-write slice: pointer-valued `runtime_const_ptr` import advances `ksys_write` preflight from `file_free` to `raise_softirq`; complete same-image four-vCPU KVM rerun remains **4/16 BPF, 3/16 stock-verifier admitted**. Focused `file_free` BPF emits but fails libbpf open on an unrelated native global. Raw `results/m3-slice-runtime-20261003/{slice,focused}/`; detail `SLICE-RUNTIME-POINTER.md`. Next: generic per-CPU 16-bit OR instruction in the planned lifter, then rerun slice. These are synthetic-entry loads, not composed execution.
> - Current: generic runtime-length `memcpy`/`memset` lowering in `arena_abi_pass.cpp` gives **236→239/993 BPF objects, 74→76/993 stock-verifier admissions** in a same-image six-guest four-vCPU KVM pair. The direct path-function gain is +3 objects and +1 admission; unrelated closure differences account for the other observed admission. Raw `results/m3-dynmemory-20261003/{control-full,full-final}/`; details `DYNAMIC-MEMORY.md`. Next: generic pointer provenance for `prepend_name`; `prepend_path` needs static-call BTF identity and `d_path` still has indirect-call assembly. Synthetic admission is not live execution.
> - Works: generic unsigned 64-by-32 wide-product shift lowering in `tools/componentizer/arena_abi_pass.cpp` emits six more BPF objects on the matching 993-function set: **213→219 compiled, 59→59 stock-verifier admitted**. Both arms loaded in real four-vCPU KVM on image SHA-256 `1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`; raw `results/m3-wide-pelt-20261003/{control-full,candidate-full}/`; details `WIDE-MUL-SHIFT.md`. The six new objects fail libbpf's lookup of `__SCT__tp_func_pelt_*` external BTF before verifier admission. Next: generic tracepoint callback identity binding, then rerun verifier; synthe [context excerpt ends]

Recorded command/input/tool observations:

- `m3-busybox-rematch-20261003/identity-focus/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 08:32:03 UTC 2026
- `m3-busybox-rematch-20261003/identity-focus/work/4456/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m3-busybox-rematch-20261003/identity-focus/work/4456/abi.bc -o /workspaces/repository/results/m3-busybox-rematch-20261003/identity-focus/objects/4456.o
- `m3-busybox-rematch-20261003/callorder-align-focus/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 08:32:03 UTC 2026
- `m3-busybox-rematch-20261003/callorder-align-focus/work/11520/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m3-busybox-rematch-20261003/callorder-align-focus/work/11520/abi.bc -o /workspaces/repository/results/m3-busybox-rematch-20261003/callorder-align-focus/objects/11520.o
- `m3-busybox-rematch-20261003/callorder-align-focus/work/11496/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m3-busybox-rematch-20261003/callorder-align-focus/work/11496/abi.bc -o /workspaces/repository/results/m3-busybox-rematch-20261003/callorder-align-focus/objects/11496.o
- `m3-busybox-rematch-20261003/missing-run/work/18219/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m3-busybox-rematch-20261003/missing-run/work/18219/abi.bc -o /workspaces/repository/results/m3-busybox-rematch-20261003/missing-run/objects/18219.o
- `m3-busybox-rematch-20261003/callorder-focus/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 08:32:03 UTC 2026
- `m3-busybox-rematch-20261003/callorder-focus/work/11520/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m3-busybox-rematch-20261003/callorder-focus/work/11520/abi.bc -o /workspaces/repository/results/m3-busybox-rematch-20261003/callorder-focus/objects/11520.o

Observed results (source statements, including failed attempts):

- `m3-busybox-rematch-20261003/identity-focus/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `m3-busybox-rematch-20261003/identity-focus/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `m3-busybox-rematch-20261003/identity-focus/guests/0/guest.log`: libbpf: Error in probe_ldimm64_full_range_off(): Program unexpectedly failed with message: .
- `m3-busybox-rematch-20261003/identity-focus/guests/0/guest.log`: PROGRAM f_probe_entry FAIL fd=-2
- `m3-busybox-rematch-20261003/identity-focus/guests/0/qemu-exit-code.txt`: 0
- `m3-busybox-rematch-20261003/identity-focus/guests/0/guest.log`: Command line: console=ttyS0 init=/init panic=-1
- `m3-busybox-rematch-20261003/identity-focus/guests/0/guest.log`: Kernel command line: console=ttyS0 init=/init panic=-1
- `m3-busybox-rematch-20261003/control/coverage.tsv`: counts.first_failure.libbpf_open_failed=1
- `m3-busybox-rematch-20261003/control/coverage.tsv`: numeric.internal_calls.count=986
- `m3-busybox-rematch-20261003/control/coverage.tsv`: numeric.donor_calls.count=986
- `m3-busybox-rematch-20261003/control/coverage.tsv`: numeric.indirect_calls.count=986
- `m3-busybox-rematch-20261003/control/sources.json`: pass_revision=c23c4ae8701ac7c834b83dae4f3f89f50a4de8e4
- `m3-busybox-rematch-20261003/prejoin.md`: | Subsystem | Executed | Exact join | BPF compiled | Guest verified | Unmatched | Ambiguous |

The extract contains 90,026 observation/field/table rows from 43 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 331 regular files and read 260 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- m3-busybox-rematch-20261003/identity-focus/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-busybox-rematch-20261003/identity-focus/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-busybox-rematch-20261003/identity-focus/patterns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-busybox-rematch-20261003/callorder-align-focus/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-busybox-rematch-20261003/callorder-align-focus/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-busybox-rematch-20261003/callorder-align-focus/patterns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-busybox-rematch-20261003/trace/trace.txt: 13398705 bytes of text not read
- m3-busybox-rematch-20261003/trace/executed-functions.tsv: no unambiguous named header; cells retained by position, column meanings need review

18 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [m3-busybox-rematch-20261003.tar.gz.key-001.csv](m3-busybox-rematch-20261003.tar.gz.key-001.csv), [m3-busybox-rematch-20261003.tar.gz.key-002.csv](m3-busybox-rematch-20261003.tar.gz.key-002.csv), [m3-busybox-rematch-20261003.tar.gz.key-003.csv](m3-busybox-rematch-20261003.tar.gz.key-003.csv), [m3-busybox-rematch-20261003.tar.gz.key-004.csv](m3-busybox-rematch-20261003.tar.gz.key-004.csv), [m3-busybox-rematch-20261003.tar.gz.key-005.csv](m3-busybox-rematch-20261003.tar.gz.key-005.csv), [m3-busybox-rematch-20261003.tar.gz.key-006.csv](m3-busybox-rematch-20261003.tar.gz.key-006.csv), [m3-busybox-rematch-20261003.tar.gz.key-007.csv](m3-busybox-rematch-20261003.tar.gz.key-007.csv), [m3-busybox-rematch-20261003.tar.gz.key-008.csv](m3-busybox-rematch-20261003.tar.gz.key-008.csv), [m3-busybox-rematch-20261003.tar.gz.key-009.csv](m3-busybox-rematch-20261003.tar.gz.key-009.csv), [m3-busybox-rematch-20261003.tar.gz.key-010.csv](m3-busybox-rematch-20261003.tar.gz.key-010.csv).
