# p-atomicxor8-20261003.tar.gz

Recorded 2026-10-10 from `results/p-atomicxor8-20261003.tar.gz`. Run date 2026-10-03 (name); lane P; stored allocation 149,729,280 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-set-999-cohort.md](../../../docs/history/m2-busybox-set-999-cohort.md):

> **One cohort:** 999 exact-joined BusyBox-executed functions, 107,108 traced calls. The 4-vCPU KVM image SHA-256 is `65dcb7cd92d23fc92fd259ba1cb888f390c5dded187fde2adc1e973afc388d80`; matching linked IR SHA-256 is `6711fdb806cada815cbcc36441cfd07128a445c75a3a8328a47993f7d574b726`. Linux 7.1.8 `515e6c58c`, Clang/LLVM 18.1.3. The fixed names and image/IR identities are in canonical-executed.tsv and canonical.json; trace: `results/p-atomicxor8-20261003/trace/trace.txt`. The older 993-function cohort is not comparable.

From [docs/history/m2-busybox-set-rounds-before-closure-cut.md](../../../docs/history/m2-busybox-set-rounds-before-closure-cut.md):

> **One cohort:** 999 distinct BusyBox-executed functions, 107,108 traced calls, all exact function joins to the linked IR from the **same** 4-vCPU KVM guest image. The preserved table is `canonical-executed.tsv`; `canonical.json` fixes the image and IR SHA-256 values. Trace: `results/p-atomicxor8-20261003/trace/trace.txt`; image: `/tmp/p-atomicxor8-20261003/build/arch/x86/boot/bzImage`; IR: `/tmp/p-atomicxor8-20261003/vmlinux-save.o.0.4.opt.bc`. Linux 7.1.8 at `515e6c58c`, Clang/LLVM 18.1.3. `canonical.py` checks both image and IR bytes before a run.

Recorded command/input/tool observations:

- `p-atomicxor8-20261003/pilot/control-shared/work/10954/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-atomicxor8-20261003/pilot/control-shared/work/10954/irq.bc -o /workspaces/repository/results/p-atomicxor8-20261003/pilot/control-shared/objects/10954.o
- `p-atomicxor8-20261003/pilot/control-shared/work/10954/codegen-asm.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=asm /workspaces/repository/results/p-atomicxor8-20261003/pilot/control-shared/work/10954/irq.bc -o /workspaces/repository/results/p-atomicxor8-20261003/pilot/control-shared/work/10954/codegen.s
- `p-atomicxor8-20261003/pilot/candidate-shared/work/10954/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-atomicxor8-20261003/pilot/candidate-shared/work/10954/irq.bc -o /workspaces/repository/results/p-atomicxor8-20261003/pilot/candidate-shared/objects/10954.o
- `p-atomicxor8-20261003/full/control-shared/guests/0/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `p-atomicxor8-20261003/full/control-shared/work/12314/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-atomicxor8-20261003/full/control-shared/work/12314/irq.bc -o /workspaces/repository/results/p-atomicxor8-20261003/full/control-shared/objects/12314.o
- `p-atomicxor8-20261003/full/control-shared/work/12314/codegen-asm.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=asm /workspaces/repository/results/p-atomicxor8-20261003/full/control-shared/work/12314/irq.bc -o /workspaces/repository/results/p-atomicxor8-20261003/full/control-shared/work/12314/codegen.s
- `p-atomicxor8-20261003/full/control-shared/work/12227/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-atomicxor8-20261003/full/control-shared/work/12227/irq.bc -o /workspaces/repository/results/p-atomicxor8-20261003/full/control-shared/objects/12227.o
- `p-atomicxor8-20261003/full/control-shared/work/3551/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-atomicxor8-20261003/full/control-shared/work/3551/irq.bc -o /workspaces/repository/results/p-atomicxor8-20261003/full/control-shared/objects/3551.o

Observed results (source statements, including failed attempts):

- `p-atomicxor8-20261003/pilot/control-shared/work/10954/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `p-atomicxor8-20261003/pilot/control-shared/work/10954/codegen-asm.log`: error: kernel-src/arch/x86/include/asm/bitops.h:75:3: in function folio_wake_bit void (ptr, i32): unsupported atomic operation, please use 32/64 bit version
- `p-atomicxor8-20261003/pilot/control-shared/work/10954/codegen-asm.log`: LLVM ERROR: Cannot select: 0x5ad78df8ea20: i32,ch = AtomicLoadAnd<(load store seq_cst (s8) on %ir.0)> 0x5ad78d7db530, 0x5ad78df8f200, Constant:i32<127>, kernel-src/arch/x86/include/asm/bitops.h:75:3 @[ kernel-src/include/asm-generic/bitops/instrumented-atomic.h:42:2 @[ kernel-src/include/linux/page-flags.h:546:1 @[ kernel-src/mm/filemap.c:1208:3 ] ] ]
- `p-atomicxor8-20261003/pilot/control-shared/coverage.tsv`: counts.first_failure.backend_select=1
- `p-atomicxor8-20261003/pilot/control-shared/work/10954/codegen.log`: 1.	Running pass 'Function Pass Manager' on module '/workspaces/repository/results/p-atomicxor8-20261003/pilot/control-shared/work/10954/irq.bc'.
- `p-atomicxor8-20261003/pilot/control-shared/work/10954/codegen.log`: 2.	Running pass 'BPF Assembly Printer' on function '@__wake_up_common'
- `p-atomicxor8-20261003/pilot/control-shared/work/10954/codegen-asm.log`: 1.	Running pass 'Function Pass Manager' on module '/workspaces/repository/results/p-atomicxor8-20261003/pilot/control-shared/work/10954/irq.bc'.
- `p-atomicxor8-20261003/full/candidate-shared/coverage.tsv`: numeric.indirect_calls.count=999
- `p-atomicxor8-20261003/full/paired.log`: DONE control-shared compiled= 226 verified= 78
- `p-atomicxor8-20261003/full/paired.log`: DONE candidate-shared compiled= 237 verified= 78
- `p-atomicxor8-20261003/trace/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-atomicxor8-20261003/trace/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `p-atomicxor8-20261003/trace/trace-run.log`: BUSYBOX_TRACE_PASS /workspaces/repository/results/p-atomicxor8-20261003/trace

The extract contains 234,413 observation/field/table rows from 201 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 11,363 regular files and read 10,353 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- p-atomicxor8-20261003/pilot/control-shared/work/10954/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-atomicxor8-20261003/pilot/candidate-shared/work/10954/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-atomicxor8-20261003/full/koperation-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-atomicxor8-20261003/full/control-shared/guests/1/guest.log: 3216474 bytes of text not read
- p-atomicxor8-20261003/full/control-shared/guests/2/guest.log: 2698151 bytes of text not read
- p-atomicxor8-20261003/full/control-shared/work/12314/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-atomicxor8-20261003/full/control-shared/work/3162/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-atomicxor8-20261003/full/control-shared/work/11533/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

190 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [p-atomicxor8-20261003.tar.gz.001.csv](p-atomicxor8-20261003.tar.gz.001.csv), [p-atomicxor8-20261003.tar.gz.002.csv](p-atomicxor8-20261003.tar.gz.002.csv), [p-atomicxor8-20261003.tar.gz.003.csv](p-atomicxor8-20261003.tar.gz.003.csv), [p-atomicxor8-20261003.tar.gz.004.csv](p-atomicxor8-20261003.tar.gz.004.csv), [p-atomicxor8-20261003.tar.gz.005.csv](p-atomicxor8-20261003.tar.gz.005.csv), [p-atomicxor8-20261003.tar.gz.006.csv](p-atomicxor8-20261003.tar.gz.006.csv), [p-atomicxor8-20261003.tar.gz.007.csv](p-atomicxor8-20261003.tar.gz.007.csv), [p-atomicxor8-20261003.tar.gz.008.csv](p-atomicxor8-20261003.tar.gz.008.csv), [p-atomicxor8-20261003.tar.gz.009.csv](p-atomicxor8-20261003.tar.gz.009.csv), [p-atomicxor8-20261003.tar.gz.010.csv](p-atomicxor8-20261003.tar.gz.010.csv), [p-atomicxor8-20261003.tar.gz.011.csv](p-atomicxor8-20261003.tar.gz.011.csv), [p-atomicxor8-20261003.tar.gz.012.csv](p-atomicxor8-20261003.tar.gz.012.csv), [p-atomicxor8-20261003.tar.gz.013.csv](p-atomicxor8-20261003.tar.gz.013.csv), [p-atomicxor8-20261003.tar.gz.014.csv](p-atomicxor8-20261003.tar.gz.014.csv), [p-atomicxor8-20261003.tar.gz.015.csv](p-atomicxor8-20261003.tar.gz.015.csv), [p-atomicxor8-20261003.tar.gz.016.csv](p-atomicxor8-20261003.tar.gz.016.csv), [p-atomicxor8-20261003.tar.gz.017.csv](p-atomicxor8-20261003.tar.gz.017.csv), [p-atomicxor8-20261003.tar.gz.018.csv](p-atomicxor8-20261003.tar.gz.018.csv), [p-atomicxor8-20261003.tar.gz.019.csv](p-atomicxor8-20261003.tar.gz.019.csv), [p-atomicxor8-20261003.tar.gz.020.csv](p-atomicxor8-20261003.tar.gz.020.csv), [p-atomicxor8-20261003.tar.gz.021.csv](p-atomicxor8-20261003.tar.gz.021.csv), [p-atomicxor8-20261003.tar.gz.022.csv](p-atomicxor8-20261003.tar.gz.022.csv), [p-atomicxor8-20261003.tar.gz.023.csv](p-atomicxor8-20261003.tar.gz.023.csv), [p-atomicxor8-20261003.tar.gz.024.csv](p-atomicxor8-20261003.tar.gz.024.csv), [p-atomicxor8-20261003.tar.gz.025.csv](p-atomicxor8-20261003.tar.gz.025.csv), [p-atomicxor8-20261003.tar.gz.026.csv](p-atomicxor8-20261003.tar.gz.026.csv).
