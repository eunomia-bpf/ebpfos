# px3-nofault-store-prefix-20261010-02.tar.gz

Recorded 2026-10-10 from `results/px3-nofault-store-prefix-20261010-02.tar.gz`. Run date 2026-10-10 (name); workstream PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/native-abi/nofault-store-prefix/README.md](../../../experiments/proto/archive/native-abi/nofault-store-prefix/README.md):

> Raw and analysis: `results/px3-nofault-store-prefix-20261010-01/` is a host-only
> failed module build, with commands and compressed build log. An attempted
> private core-function call referenced unexported `__x86_indirect_thunk_nt_rax`
> at modpost; it never reached KVM or registered a probe. The successful
> `results/px3-nofault-store-prefix-20261010-02/` uses the local copy body above
> and retains compressed build/module/disassembly, serial, verifier logs, own
> objects, admitted bytecode/JIT and JIT disassembly. Key CSV
> analyzes both runs: one build-failure row, 1,200 native/compiled case rows with
> full native/helper destination snapshots, admission/size records and final
> verdict (1,227 records, 211,118 bytes). Both raw directories remain retained.

Recorded command/input/tool observations:

- `px3-nofault-store-prefix-20261010-02/linux-console.log.gz`: Booting from ROM...[    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-nofault-store-prefix-20261010-02/build.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `px3-nofault-store-prefix-20261010-02/guest-logs.tar.gz:kernel.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-nofault-store-prefix-20261010-02/linux-console.log.gz`: libbpf: prog 'component': BPF program load failed: -EACCES
- `px3-nofault-store-prefix-20261010-02/linux-console.log.gz`: libbpf: prog 'component': failed to load: -EACCES
- `px3-nofault-store-prefix-20261010-02/linux-console.log.gz`: libbpf: failed to load object '/typed-store.o'
- `px3-nofault-store-prefix-20261010-02/guest-logs.tar.gz:write-24.log`: processed 202 insns (limit 1000000) max_states_per_insn 1 total_states 11 peak_states 11 mark_read 0
- `px3-nofault-store-prefix-20261010-02/guest-logs.tar.gz:write-4.log`: processed 202 insns (limit 1000000) max_states_per_insn 1 total_states 11 peak_states 11 mark_read 0
- `px3-nofault-store-prefix-20261010-02/guest-logs.tar.gz:write-8.log`: processed 202 insns (limit 1000000) max_states_per_insn 1 total_states 11 peak_states 11 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 48 regular files and read 28 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- px3-nofault-store-prefix-20261010-02/measurements.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [px3-nofault-store-prefix-20261010-02.tar.gz.001.csv](px3-nofault-store-prefix-20261010-02.tar.gz.001.csv), [px3-nofault-store-prefix-20261010-02.tar.gz.002.csv](px3-nofault-store-prefix-20261010-02.tar.gz.002.csv), [px3-nofault-store-prefix-20261010-02.tar.gz.003.csv](px3-nofault-store-prefix-20261010-02.tar.gz.003.csv).
