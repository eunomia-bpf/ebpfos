# proto-migration-access-handoff-20261011-02.tar.gz

Recorded 2026-10-10 from `results/proto-migration-access-handoff-20261011-02.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/runtime/migration-access-handoff/analysis.md](../../../experiments/proto/archive/runtime/migration-access-handoff/analysis.md):

> Final raw is `results/proto-migration-access-handoff-20261011-02/`.
> The C body is compiled by Ubuntu Clang 18.1.3 at O2, with BPF `-mcpu=v3`;
> the same body is compiled natively and run in a separate Linux KVM guest.
> The C++ controller links the existing canonical static libbpf archive in place.
> The runner reuses the committed
> transport, archives its exact source and reads the
> existing `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` in place.
> Image SHA256 is
> `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
> Linux reports `7.1.8-00269-gb809cfaaf37b-dirty`, build #63 PREEMPT_DYNAMIC,
> GCC 13.3.0 and GNU ld 2.42. QEMU 8.2.2 uses KVM, host CPU, four CPUs and
> 1,024 MiB RAM. All source entries execute on guest CPU 1 and record that CPU.
> The image contains project services; these fixtures use ordinary TC/map/atomic
> verifier and JIT paths. This is not a claim of a pristine image or eBPF kernel boot.

Recorded command/input/tool observations:

- `proto-migration-access-handoff-20261011-02/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-migration-access-handoff-20261011-02/compiled/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `proto-migration-access-handoff-20261011-02/native/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-migration-access-handoff-20261011-02/extraction-observation.txt.gz`: First extractor invocation returned exit status 0; 128 final trials / 1536 stage rows match; first native count-check error retained.
- `proto-migration-access-handoff-20261011-02/commit.log.gz`: create mode 100644 experiments/proto/archive/runtime/migration-access-handoff/summary.csv
- `proto-migration-access-handoff-20261011-02/compiled/base-1-14-verifier.log.gz`: processed 348 insns (limit 1000000) max_states_per_insn 2 total_states 23 peak_states 23 mark_read 0
- `proto-migration-access-handoff-20261011-02/native/kernel.log.gz`: [    1.511413] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-migration-access-handoff-20261011-02/native/kernel.log.gz`: [    1.533785] busybox (67) used greatest stack depth: 13848 bytes left
- `proto-migration-access-handoff-20261011-02/native/kernel.log.gz`: [    1.560067] busybox (71) used greatest stack depth: 13808 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 446 regular files and read 296 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-migration-access-handoff-20261011-02/publication-bases.json.gz: scalar bases.docs/implementation.md too large for a key-data record
- proto-migration-access-handoff-20261011-02/publication-bases.json.gz: scalar oldrow too large for a key-data record
- proto-migration-access-handoff-20261011-02/publication-bases.json.gz: scalar newrow too large for a key-data record
- proto-migration-access-handoff-20261011-02/compiled/base-1-7-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-access-handoff-20261011-02/compiled/base-0-15-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-access-handoff-20261011-02/compiled/base-1-9-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-access-handoff-20261011-02/compiled/base-2-15-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-access-handoff-20261011-02/compiled/base-3-7-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

135 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [proto-migration-access-handoff-20261011-02.tar.gz.001.csv](proto-migration-access-handoff-20261011-02.tar.gz.001.csv).
