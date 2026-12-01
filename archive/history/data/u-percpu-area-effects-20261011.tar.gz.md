# u-percpu-area-effects-20261011.tar.gz

Recorded 2026-10-10 from `results/u-percpu-area-effects-20261011.tar.gz`. Run date 2026-10-11 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/percpu-area-effects-20261011.md](../../archive/experiments/u-imports/percpu-area-effects-20261011.md):

> Raw **`results/u-percpu-area-effects-20261011/`** retains every attempt;
> stage ledger cites each subdirectory.
> `first/` duplicated old/new descriptor registrations: 60 required positives
> failed. `registration/`'s real initcall trace shows `arithmetic_register=-7`
> (`E2BIG`). Registering only the inventory's ABI restores 77 correct verdicts,
> without raising capacity. `repaired-registration/` also matches 5,120 records.

Recorded command/input/tool observations:

- `u-percpu-area-effects-20261011/registration/registration-serial.log.gz`: Booting from ROM...
Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #16 SMP PREEMPT Sun Oct 11 09:14:55 UTC 2026
- `u-percpu-area-effects-20261011/registration/dmesg.txt.gz`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #16 SMP PREEMPT Sun Oct 11 09:14:55 UTC 2026
- `u-percpu-area-effects-20261011/repaired-registration/artifacts/u-percpu-area-effects/registration-serial.log.gz`: Booting from ROM...
Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #16 SMP PREEMPT Sun Oct 11 09:14:55 UTC 2026

Observed results (source statements, including failed attempts):

- `u-percpu-area-effects-20261011/repaired-registration/artifacts/u-percpu-area-effects/build-all.log.gz`: 5044 _raw_spin_trylock assembly-requirements error: unlowered x86 assembly: opcode=CALL64pcrel32; call requires a linked scalar C register ABI in _raw_spin_trylock at line 2149889717
- `u-percpu-area-effects-20261011/repaired-registration/artifacts/u-percpu-area-effects/build-all.log.gz`: 11053 copy_from_kernel_nofault assembly-requirements error: unlowered x86 assembly: function reads incoming state not bound by its caller ABI: unbound.register.8 in copy_from_kernel_nofault
- `u-percpu-area-effects-20261011/slot-checked/matrix.txt.gz`: CPU_CASE name=area_scalar_read admitted=1 errno=0 instructions=7 executed=0
- `u-percpu-area-effects-20261011/slot-checked/matrix.txt.gz`: CPU_CASE name=area_scalar_write admitted=1 errno=0 instructions=7 executed=0
- `u-percpu-area-effects-20261011/slot-checked/matrix.txt.gz`: CPU_CASE name=area_missing_authority admitted=0 errno=13 instructions=7 executed=0
- `u-percpu-area-effects-20261011/final/artifacts/u-percpu-area-effects/build-final.log.gz`: 11053 copy_from_kernel_nofault assembly-requirements error: unlowered x86 assembly: function reads incoming state not bound by its caller ABI: unbound.register.8 in copy_from_kernel_nofault
- `u-percpu-area-effects-20261011/final/artifacts/build-final.log.gz`: 5044 _raw_spin_trylock assembly-requirements error: unlowered x86 assembly: opcode=CALL64pcrel32; call requires a linked scalar C register ABI in _raw_spin_trylock at line 2149889717
- `u-percpu-area-effects-20261011/final/artifacts/build-final.log.gz`: 11053 copy_from_kernel_nofault assembly-requirements error: unlowered x86 assembly: function reads incoming state not bound by its caller ABI: unbound.register.8 in copy_from_kernel_nofault

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,296 regular files and read 314 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- u-percpu-area-effects-20261011/slot-checked/obligations.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review
- u-percpu-area-effects-20261011/slot-final/obligations.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review
- u-percpu-area-effects-20261011/final/sources/kernel_tools_bpf_resolve_btfids_field-obligations.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [u-percpu-area-effects-20261011.tar.gz.001.csv](u-percpu-area-effects-20261011.tar.gz.001.csv).
