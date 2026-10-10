# p-stack-calls-20261006.tar.gz

Recorded 2026-10-10 from `results/p-stack-calls-20261006.tar.gz`. Run date 2026-10-06 (name); lane P; stored allocation 210,038,784 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-rounds.md](../../../docs/history/2026-10-10-p-planner-rounds.md):

> The six CALL roots move from SP-constraint codegen failures to native-BTF
> resolution. `alloc_pid` also moves from an LLVM18 `Invalid no_cfi record`
> reader failure to compilation; this incidental reader outcome is reported
> separately from the six opcode fixes. No previously compiled root regresses.
> `sched_balance_softirq` now passes its CALL and stops at caller-held CLI/STI.
> `switch_mm_irqs_off` retains its SP constraint failure and belongs to Q.
>
> Raw: `results/p-stack-calls-20261006.tar.gz` (completed run archive).
>
> <a id="stack-calls-compiler-rule"></a>
> ## Compiler rule

Recorded command/input/tool observations:

- `p-stack-calls-20261006/composed/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Tue Oct  6 12:11:06 UTC 2026
- `p-stack-calls-20261006/composed/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Tue Oct  6 12:11:06 UTC 2026
- `p-stack-calls-20261006/stock/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Tue Oct  6 12:11:06 UTC 2026

Observed results (source statements, including failed attempts):

- `p-stack-calls-20261006/baseline-build.tsv`: counts.reason.error: invalid operand in inline asm: 'shrl $$12,${0:k}=4
- `p-stack-calls-20261006/baseline-build.tsv`: counts.reason.<inline asm>:1:2: error: invalid register/token name=28
- `p-stack-calls-20261006/final-config.json`: whole_steps[0].passes=ebpfos-indirect-candidates,ebpfos-module-asm-return,verify
- `p-stack-calls-20261006/final-config.json`: pre_entry_steps[0].passes=ebpfos-btf-types,verify
- `p-stack-calls-20261006/final-config.json`: steps[0].passes=p-loop-iterators,p-loop-steps,verify
- `p-stack-calls-20261006/build.tsv`: counts.reason.error: <unknown>:0:0: in function vfs_parse_fs_qstr void (ptr, ptr, ptr, ptr): unsupported dynamic stack allocation=1
- `p-stack-calls-20261006/build.tsv`: counts.reason.error: kernel-src/mm/mmap.c:1230:8: in function vm_brk_flags void (i64, i64, i1, ptr): 0x6340d40e2c40: i64 = GlobalAddress<ptr @do_vmi_munmap> 0, kernel-src/mm/mmap.c:1230:8 too many arguments=1
- `p-stack-calls-20261006/build.tsv`: counts.reason.error: kernel-src/mm/util.c:581:9: in function vm_mmap_pgoff void (ptr): 0x5711b3f47180: i64 = GlobalAddress<ptr @do_mmap> 0, kernel-src/mm/util.c:581:9 too many arguments=1

The extract contains 67,171 observation/field/table rows from 1272 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 9,543 regular files and read 5,408 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- p-stack-calls-20261006/reproduction/final-split/context-pairs.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-stack-calls-20261006/cached-koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-stack-calls-20261006/cached-koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-stack-calls-20261006/discarded/cohort/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-stack-calls-20261006/discarded/cohort/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [p-stack-calls-20261006.tar.gz.001.csv](p-stack-calls-20261006.tar.gz.001.csv), [p-stack-calls-20261006.tar.gz.002.csv](p-stack-calls-20261006.tar.gz.002.csv), [p-stack-calls-20261006.tar.gz.003.csv](p-stack-calls-20261006.tar.gz.003.csv), [p-stack-calls-20261006.tar.gz.004.csv](p-stack-calls-20261006.tar.gz.004.csv), [p-stack-calls-20261006.tar.gz.005.csv](p-stack-calls-20261006.tar.gz.005.csv), [p-stack-calls-20261006.tar.gz.006.csv](p-stack-calls-20261006.tar.gz.006.csv), [p-stack-calls-20261006.tar.gz.007.csv](p-stack-calls-20261006.tar.gz.007.csv), [p-stack-calls-20261006.tar.gz.008.csv](p-stack-calls-20261006.tar.gz.008.csv), [p-stack-calls-20261006.tar.gz.009.csv](p-stack-calls-20261006.tar.gz.009.csv).
