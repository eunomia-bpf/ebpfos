# s-typed-lease-20261005.tar.gz

Recorded 2026-10-10 from `results/s-typed-lease-20261005.tar.gz`. Run date 2026-10-05 (name); workstream S; stored allocation 61,440 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/i-indirect/typed-entry/README.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/i-indirect/typed-entry/README.md):

> L1 kernel `de109b8a1` implements the agreed enter/exit lease and fault channel
> in runtime/README.md.
> S's independent KVM lease tests are in `results/s-typed-lease-20261005/`.
> I's compiler-emitted canonical PELT check is
> `results/i-typed-slot-20261005/native-kvm/console.log`:

Recorded command/input/tool observations:

- `s-typed-lease-20261005/run-a/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #54 SMP PREEMPT Mon Oct  5 07:57:23 UTC 2026
- `s-typed-lease-20261005/run-a/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `s-typed-lease-20261005/run-a/console.log`: S_SLOT_CENSUS btf=guest total=1031 accepted=976 missing=18 rejected=37
- `s-typed-lease-20261005/run-a/console.log`: S_SLOT_CENSUS btf=canonical total=1031 accepted=976 missing=18 rejected=37
- `s-typed-lease-20261005/run-a/pointer-return-wrong.disassembly.txt`: 0000000000000040:  R_BPF_64_64	ebpfos_result
- `s-typed-lease-20261005/run-a/pointer-return-wrong.disassembly.txt`: 0000000000000070:  R_BPF_64_64	ebpfos_result
- `s-typed-lease-20261005/run-a/pointer-return-wrong.disassembly.txt`: 0000000000000088:  R_BPF_64_32	bpf_ebpfos_component_pointer_result
- `s-typed-lease-20261005/run-a/image-build.log`: Kernel: arch/x86/boot/bzImage is ready  (#54)
- `s-typed-lease-20261005.tar.gz:artifact-counts`: regular_files=40
- `s-typed-lease-20261005.tar.gz:artifact-counts`: member_bytes=379761

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 40 regular files and read 37 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- s-typed-lease-20261005/run-a/compiler-slot-validation.json: JSON parsing failed; preserved diagnostic lines only

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [s-typed-lease-20261005.tar.gz.001.csv](s-typed-lease-20261005.tar.gz.001.csv), [s-typed-lease-20261005.tar.gz.002.csv](s-typed-lease-20261005.tar.gz.002.csv).
