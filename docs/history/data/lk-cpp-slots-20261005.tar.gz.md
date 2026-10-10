# lk-cpp-slots-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-cpp-slots-20261005.tar.gz`. Run date 2026-10-05 (name); lane LK; stored allocation 61,440 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> Four-vCPU KVM on unchanged S #43 image: 2 active/6 cumulative programs, 3 admitted/
> executed fixture members (3 global/0 static), duplication 4/3; initial verifier
> 299 us, all epochs 849 us. Two-role bundle publication, stale rejection,
> replacement and rollback pass. **Program identities/grants are single-use:**
> exporter epoch reloads the immutable object before sealing; native slot callers
> retain their handle. Raw `results/lk-cpp-slots-20261005/kvm-reload/`, with the
> preceding refusals retained. HPET medians 18.44 ns native / 34.66 ns owned L1 /
> 34.49 ns borrowed L1 include body and clock amortization, not pure call costs.
> BusyBox composed gain zero; contract-call lowering and full linked cohort remain
> open. No removed generator was restored or called.

Recorded command/input/tool observations:

- `lk-cpp-slots-20261005/kvm-final/console.log`: Booting from ROM...
Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #43 SMP PREEMPT Mon Oct  5 04:44:33 UTC 2026
- `lk-cpp-slots-20261005/kvm-final/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `lk-cpp-slots-20261005/kvm-reload/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #43 SMP PREEMPT Mon Oct  5 04:44:33 UTC 2026

Observed results (source statements, including failed attempts):

- `lk-cpp-slots-20261005/kvm-final/console.log`: LK_SLOT_FAIL publish errno=114
- `lk-cpp-slots-20261005/kvm-epochs/console.log`: LK_SLOT_FAIL fresh seal errno=114
- `lk-cpp-slots-20261005/kvm-final/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `lk-cpp-slots-20261005/kvm-final/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `lk-cpp-slots-20261005/kvm-final/console.log`: processed 15 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `lk-cpp-slots-20261005.tar.gz:artifact-counts`: member_bytes=268123
- `lk-cpp-slots-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=4
- `lk-cpp-slots-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 187 regular files and read 171 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- lk-cpp-slots-20261005/unit-regression/addresses.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [lk-cpp-slots-20261005.tar.gz.001.csv](lk-cpp-slots-20261005.tar.gz.001.csv).
