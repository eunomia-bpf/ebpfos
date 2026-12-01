# s-entry-fault-propagation-20261005.tar.gz

Recorded 2026-10-10 from `results/s-entry-fault-propagation-20261005.tar.gz`. Run date 2026-10-05 (name); workstream S; stored allocation 249,856 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/README.md](../../../docs/history/runtime-before-end-state/README.md):

> Kernel `5ed9fab6c` propagates context-entry rejection into the matching active
> lease's fault status. A context stub from another program, or a context stub
> called under a direct-global-export lease, returns only an unwind placeholder
> and makes typed exit report `-EPROTOTYPE`; it preserves any earlier fault.
> An unrelated BPF run cannot fault an interrupted lease. Use the address
> returned by enter with that same currently active lease. A parent address
> becomes usable again after its nested child exits; do not call it under the
> child's lease. This fixes the observed zero-result/zero-fault rejection, not
> general safe replay after effects. The native binding recipe below is unchanged.
> The isolated S image retains 216-byte opaque storage and passes 300 rejection
> checks, 200 parent calls and 300 fresh-lease calls in real four-vCPU KVM:
> `results/s-entry-fault-propagation-20261005/fault-only/`.

Recorded command/input/tool observations:

- `s-entry-fault-propagation-20261005/fault-only/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #63 SMP PREEMPT Mon Oct  5 10:21:39 UTC 2026
- `s-entry-fault-propagation-20261005/fault-only/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `s-entry-fault-propagation-20261005/before/console.log`: Booting from ROM...
Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #61 SMP PREEMPT Mon Oct  5 10:11:19 UTC 2026

Observed results (source statements, including failed attempts):

- `s-entry-fault-propagation-20261005/fault-only/console.log`: S_SLOT_CENSUS btf=guest total=1031 accepted=976 missing=18 rejected=37
- `s-entry-fault-propagation-20261005/fault-only/console.log`: S_SLOT_CENSUS btf=canonical total=1031 accepted=976 missing=18 rejected=37
- `s-entry-fault-propagation-20261005/fault-only/pointer-return-wrong.disassembly.txt`: 0000000000000040:  R_BPF_64_64	ebpfos_result
- `s-entry-fault-propagation-20261005/fault-only/pointer-return-wrong.disassembly.txt`: 0000000000000070:  R_BPF_64_64	ebpfos_result
- `s-entry-fault-propagation-20261005/fault-only/pointer-return-wrong.disassembly.txt`: 0000000000000088:  R_BPF_64_32	bpf_ebpfos_component_pointer_result
- `s-entry-fault-propagation-20261005/timing/console.log`: S_SLOT_TIMING_PASS failures=0 fallbacks=0 active=0 attach_links_on_entry=0
- `s-entry-fault-propagation-20261005.tar.gz:artifact-counts`: regular_files=172
- `s-entry-fault-propagation-20261005.tar.gz:artifact-counts`: member_bytes=1505115

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 172 regular files and read 151 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- s-entry-fault-propagation-20261005/fault-only/compiler-slot-validation.json: JSON parsing failed; preserved diagnostic lines only
- s-entry-fault-propagation-20261005/before/compiler-slot-validation.json: JSON parsing failed; preserved diagnostic lines only
- s-entry-fault-propagation-20261005/after/compiler-slot-validation.json: JSON parsing failed; preserved diagnostic lines only

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [s-entry-fault-propagation-20261005.tar.gz.001.csv](s-entry-fault-propagation-20261005.tar.gz.001.csv), [s-entry-fault-propagation-20261005.tar.gz.002.csv](s-entry-fault-propagation-20261005.tar.gz.002.csv), [s-entry-fault-propagation-20261005.tar.gz.003.csv](s-entry-fault-propagation-20261005.tar.gz.003.csv), [s-entry-fault-propagation-20261005.tar.gz.004.csv](s-entry-fault-propagation-20261005.tar.gz.004.csv), [s-entry-fault-propagation-20261005.tar.gz.005.csv](s-entry-fault-propagation-20261005.tar.gz.005.csv), [s-entry-fault-propagation-20261005.tar.gz.006.csv](s-entry-fault-propagation-20261005.tar.gz.006.csv).
