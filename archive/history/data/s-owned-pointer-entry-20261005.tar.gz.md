# s-owned-pointer-entry-20261005.tar.gz

Recorded 2026-10-10 from `results/s-owned-pointer-entry-20261005.tar.gz`. Run date 2026-10-05 (name); workstream S; stored allocation 290,816 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/README.md](../../../docs/history/runtime-before-end-state/README.md):

> L1 retains the captured reference under the invocation's epoch lease. It
> releases an overwritten result, omitted capture, abandoned step result or
> faulted result through the map's existing destructor, before ending the
> lease. Only fault-free typed exit transfers the final reference to the native
> caller. The legacy context-only call API rejects referenced channels because
> it cannot commit that separate fault status. Four-vCPU KVM proof-of-execution:
> `results/s-owned-pointer-entry-20261005/run-d/`, 39 positive fixture loads,
> 6,000 logical owned-result calls and held-reference drain/rebind/rollback,
> with balanced task `usage` and `rcu_users` counters. This is a bounded check,
> not a proof over all interleavings.

Recorded command/input/tool observations:

- `s-owned-pointer-entry-20261005/run-d/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #59 SMP PREEMPT Mon Oct  5 09:06:43 UTC 2026
- `s-owned-pointer-entry-20261005/run-d/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `s-owned-pointer-entry-20261005/run-b/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #57 SMP PREEMPT Mon Oct  5 08:54:26 UTC 2026

Observed results (source statements, including failed attempts):

- `s-owned-pointer-entry-20261005/run-d/console.log`: S_SLOT_CENSUS btf=guest total=1031 accepted=976 missing=18 rejected=37
- `s-owned-pointer-entry-20261005/run-d/console.log`: S_SLOT_CENSUS btf=canonical total=1031 accepted=976 missing=18 rejected=37
- `s-owned-pointer-entry-20261005/run-d/pointer-return-wrong.disassembly.txt`: 0000000000000040:  R_BPF_64_64	ebpfos_result
- `s-owned-pointer-entry-20261005/run-d/pointer-return-wrong.disassembly.txt`: 0000000000000070:  R_BPF_64_64	ebpfos_result
- `s-owned-pointer-entry-20261005/run-d/pointer-return-wrong.disassembly.txt`: 0000000000000088:  R_BPF_64_32	bpf_ebpfos_component_pointer_result
- `s-owned-pointer-entry-20261005/run-c/owned-return.disassembly.txt`: 00000000000000e8:  R_BPF_64_32	bpf_ebpfos_component_pointer_result
- `s-owned-pointer-entry-20261005.tar.gz:artifact-counts`: regular_files=213
- `s-owned-pointer-entry-20261005.tar.gz:artifact-counts`: member_bytes=1762261

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 213 regular files and read 185 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- s-owned-pointer-entry-20261005/run-d/compiler-slot-validation.json: JSON parsing failed; preserved diagnostic lines only
- s-owned-pointer-entry-20261005/run-b/compiler-slot-validation.json: JSON parsing failed; preserved diagnostic lines only
- s-owned-pointer-entry-20261005/run-a/compiler-slot-validation.json: JSON parsing failed; preserved diagnostic lines only
- s-owned-pointer-entry-20261005/run-c/compiler-slot-validation.json: JSON parsing failed; preserved diagnostic lines only

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [s-owned-pointer-entry-20261005.tar.gz.001.csv](s-owned-pointer-entry-20261005.tar.gz.001.csv), [s-owned-pointer-entry-20261005.tar.gz.002.csv](s-owned-pointer-entry-20261005.tar.gz.002.csv), [s-owned-pointer-entry-20261005.tar.gz.003.csv](s-owned-pointer-entry-20261005.tar.gz.003.csv), [s-owned-pointer-entry-20261005.tar.gz.004.csv](s-owned-pointer-entry-20261005.tar.gz.004.csv), [s-owned-pointer-entry-20261005.tar.gz.005.csv](s-owned-pointer-entry-20261005.tar.gz.005.csv), [s-owned-pointer-entry-20261005.tar.gz.006.csv](s-owned-pointer-entry-20261005.tar.gz.006.csv), [s-owned-pointer-entry-20261005.tar.gz.007.csv](s-owned-pointer-entry-20261005.tar.gz.007.csv).
