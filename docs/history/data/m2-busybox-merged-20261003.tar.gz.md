# m2-busybox-merged-20261003.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m2-busybox-merged-20261003.tar.gz`. Run date 2026-10-03 (name); lane M2; stored allocation 53,215,232 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/m2-native-field-routes/composed-oracle.md](../../../docs/history/toolchain-before-end-state/m2-native-field-routes/composed-oracle.md):

> The latest prior matching-image set has **163/1,021 BPF objects and 52/1,021 stock-verifier admissions** in results/m2-busybox-merged-20261003/full/coverage.tsv. This run changes those full-set counts by **+0 compiled / +0 verified**: it tests execution through lane R's function route. The full-set trace and LTO IR came from the earlier image; the route image adds generated stubs, so its four real-argument loads are a separate result, not a new 1,021-function census.

From [docs/history/toolchain-before-end-state/m3-busybox-set/STATUS.md](../../../docs/history/toolchain-before-end-state/m3-busybox-set/STATUS.md):

> - Native-import `.maps` repair removes an unnecessary `llvm.used` marker. Paired four-vCPU diagnostic-cut slice: **10/16 BPF, 3/16 admitted (+0/+0)**; six objects now reach the verifier instead of failing libbpf map parsing. Committed-closure baseline is **4/16, 3/16**. Raw `results/m3-slice-cut-{control-full,mapfix-full}-20261004/`; details `MAP-SECTION.md`. The diagnostic cut is uncommitted; next is a committed-cut rerun. No composed path claim.
> - Pipe-write slice: removed the `runtime_const_shift_right_32` import after a matching-image four-vCPU KVM probe showed libbpf cannot resolve its static `d_hash_shift` symbol (no BTF VAR). Complete pinned-image four-vCPU rerun: **4/16 BPF, 3/16 stock-verifier admitted, +0/+0** versus the prior candidate; `fdget` correctly returns to `___d_drop` as its first stop. Raw `results/m3-runtime-shift-ksym-20261003/guest.log` and `results/m3-slice-runtime-shift-corrected-20261003/`. The earlier 200,000-input native differential established arithmetic equivalence only. Next: `switch_mm_irqs_off` needs U alternatives and Q CR3 effects. Synthetic-entry admission is not composed execution.
> - Pipe-write slice: the existing generic per-CPU store path now handles 32-bit `movl` on a typed, aligned native per-CPU global. `__queue_work` IR verifies; `ksys_write` preflight moves from `__queue_work` to `switch_mm_irqs_off`. Same matching-image four-vCPU KVM slice remains **4/16 BPF, 3/16 stock-verifier admitted**, change **+0/+0**. Raw `results/m3-slice-write32-20261003/slice/`. Next: `switch_mm_irqs_off` after the P instruction lifter and U section pass land. Synthetic-entry admission is not composed execution.
> - Pipe-write slice: generic 16-bit per-CPU OR effect (`kernel` `f15c7bfeb`) advances `ksys_write` preflight from `raise_softirq` to `__queue_work`. Same matching-image four-vCPU KVM slice: **4/16 BPF, 3/16 stock-verifier admitted**, change **+0/+0**. Kernel service object and LLVM import verify; full new-image link is blocked by another lane's unfinished function-route signature. Raw `results/m3-slice-or16-20261003/slice/`; details `SLICE-OR16.md`. Next: rerun on P/U lifter/section landing, then work through `__queue_work`. No composed claim.
> - Pipe-write slice: pointer-valued `runtime_const_ptr` import advances `ksys_write` preflight from `file_free` to `raise_softirq`; complete same-image four-vCPU KVM rerun remains **4/16 BPF, 3/16 stock-verifier admitted**. Focused `file_free` BPF emits but fails libbpf open on an unrelated native global. Raw `results/m3-slice-runtime-20261003/{slice,focused}/`; detail `SLICE-RUNTIME-POINTER.md`. Next: generic per-CPU 16-bit OR instruction in the planned lifter, then rerun slice. These are synthetic-entry loads, not composed execution.
> - Current: generic runtime-length `memcpy`/`memset` lowering in `arena_abi_pass.cpp` gives **236→239/993 BPF objects, 74→76/993 stock-verifier admissions** in a same-image six-guest four-vCPU KVM pair. The direct path-function gain is +3 objects and +1 admission; unrelated closure differences account for the other observed admission. Raw `results/m3-dynmemory-20261003/{control-full,full-final}/`; details `DYNAMIC-MEMORY.md`. Next: generic pointer provenance for `prepend_name`; `prepend_path` needs static-call BTF identity and `d_path` still has indirect-call assembly. Synthetic admission is not live execution.
> - Works: generic unsigned 64-by-32 wide-product shift lowering in `tools/componentizer/arena_abi_pass.cpp` emits six more BPF objects on the matching 993-function set: **213→219 compiled, 59→59 stock-verifier admitted**. Both arms loaded in real four-vCPU KVM on image SHA-256 `1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`; raw `results/m3-wide-pelt-20261003/{control-full,candidate-full}/`; details `WIDE-MUL-SHIFT.md`. The six new objects fail libbpf's lookup of `__SCT__tp_func_pelt_*` external BTF before verifier admission. Next: generic tracepoint callback identity binding, then rerun verifier; synthe [context excerpt ends]

Recorded command/input/tool observations:

- `m2-busybox-merged-20261003/full/work/14351/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-merged-20261003/full/work/14351/abi.bc -o /workspaces/repository/results/m2-busybox-merged-20261003/full/objects/14351.o
- `m2-busybox-merged-20261003/full/work/3551/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-merged-20261003/full/work/3551/abi.bc -o /workspaces/repository/results/m2-busybox-merged-20261003/full/objects/3551.o
- `m2-busybox-merged-20261003/full/work/6345/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-merged-20261003/full/work/6345/abi.bc -o /workspaces/repository/results/m2-busybox-merged-20261003/full/objects/6345.o
- `m2-busybox-merged-20261003/full/work/3162/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-merged-20261003/full/work/3162/abi.bc -o /workspaces/repository/results/m2-busybox-merged-20261003/full/objects/3162.o
- `m2-busybox-merged-20261003/full/work/14314/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-merged-20261003/full/work/14314/abi.bc -o /workspaces/repository/results/m2-busybox-merged-20261003/full/objects/14314.o
- `m2-busybox-merged-20261003/full/work/11507/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-merged-20261003/full/work/11507/abi.bc -o /workspaces/repository/results/m2-busybox-merged-20261003/full/objects/11507.o
- `m2-busybox-merged-20261003/full/work/3404/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-merged-20261003/full/work/3404/abi.bc -o /workspaces/repository/results/m2-busybox-merged-20261003/full/objects/3404.o
- `m2-busybox-merged-20261003/full/work/12813/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-merged-20261003/full/work/12813/abi.bc -o /workspaces/repository/results/m2-busybox-merged-20261003/full/objects/12813.o

Observed results (source statements, including failed attempts):

- `m2-busybox-merged-20261003/full/work/14351/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `m2-busybox-merged-20261003/full/work/14351/codegen-asm.log`: <inline asm>:1:2: error: invalid register/token name
- `m2-busybox-merged-20261003/full/work/3551/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `m2-busybox-merged-20261003/full/work/6345/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `m2-busybox-merged-20261003/full/inventory/functions.tsv`: numeric.internal_calls.count=20774
- `m2-busybox-merged-20261003/full/inventory/functions.tsv`: numeric.donor_calls.count=20774
- `m2-busybox-merged-20261003/full/inventory/functions.tsv`: numeric.indirect_calls.count=20774
- `m2-busybox-merged-20261003/full/guests/0/qemu-exit-code.txt`: 0
- `m2-busybox-merged-20261003/full/guests/1/qemu-exit-code.txt`: 0
- `m2-busybox-merged-20261003/retry/guests/0/guest.log`: libbpf: Error in probe_ldimm64_full_range_off(): Program unexpectedly failed with message: .
- `m2-busybox-merged-20261003/retry/guests/0/guest.log`: processed 9 insns (limit 1000000) max_states_per_insn 0 total_states 1 peak_states 1 mark_read 0
- `m2-busybox-merged-20261003/retry/guests/0/guest.log`: PROGRAM f_probe_entry PASS fd=6
- `m2-busybox-merged-20261003/retry/guests/0/guest.log`: LOAD_RESULT 0
- `m2-busybox-merged-20261003/retry/guests/0/guest.log`: processed 7 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `m2-busybox-merged-20261003/retry/guests/0/guest.log`: Kernel panic - not syncing: Attempted to kill init! exitcode=0x00000100

The extract contains 17,322 observation/field/table rows from 122 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 4,206 regular files and read 3,817 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- m2-busybox-merged-20261003/full/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-busybox-merged-20261003/full/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-busybox-merged-20261003/full/guests/0/guest.log: 3743221 bytes of text not read
- m2-busybox-merged-20261003/full/guests/1/guest.log: 2164521 bytes of text not read
- m2-busybox-merged-20261003/full/work/14351/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-busybox-merged-20261003/full/work/12813/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-busybox-merged-20261003/full/work/13442/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-busybox-merged-20261003/full/work/12456/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

116 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [m2-busybox-merged-20261003.tar.gz.key-001.csv](m2-busybox-merged-20261003.tar.gz.key-001.csv), [m2-busybox-merged-20261003.tar.gz.key-002.csv](m2-busybox-merged-20261003.tar.gz.key-002.csv).
