# u-percpu-union-storage-20261011.tar.gz

Recorded 2026-10-10 from `results/u-percpu-union-storage-20261011.tar.gz`. Run date 2026-10-11 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/percpu-union-storage-20261011.md](../../archive/experiments/u-imports/percpu-union-storage-20261011.md):

> # U: padded scalar union storage
>
> Raw: `results/u-percpu-union-storage-20261011/` (compressed, retained). Checks, verifier messages and identities. WK alone measures full-image admission; no full run was launched here.
>
> | Rule | Functions newly admitted | Differential test |
> |---|---|---|
> | Exact scalar union alternative plus contiguous byte tail | 0 measured; `__lapic_update_tsc_freq` newly compiles, then KVM open stops at missing `clockevents_update_freq`; containing WK pending | Existing GS read family: 16 verifier cases pass (5 admit/11 reject), 3,072/3,072 records match separate native Linux |

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-percpu-union-storage-20261011/focused/replay-fixed.log.gz`: APIC {'apic.json': '{"rc":-2,"errno":2,"stage":"open","load_instructions":0,"global_functions":0}\n', 'apic.verifier': '', 'libbpf.log': "libbpf: elf: skipping unrecognized data section(24) .eh_frame\nlibbpf: elf: skipping relo section(25) .rel.eh_frame for section(24) .eh_frame\nlibbpf: failed to find BTF for extern 'clockevents_update_freq' [44] section: -2\n"}
- `u-percpu-union-storage-20261011/focused/baseline-logs/2000/assembly-requirements.gz`: error: unlowered x86 assembly: segmented opcode=MOV64rm; typed CPU/context storage binding required in __lapic_update_tsc_freq at line 2160750402
- `u-percpu-union-storage-20261011/focused/replay-fixed.log.gz`: OPERAND case=read admitted=1 errno=0 executed=1 global=0
- `u-percpu-union-storage-20261011/focused/replay-fixed.log.gz`: OPERAND case=update admitted=1 errno=0 executed=0 global=0
- `u-percpu-union-storage-20261011/read-candidate/control.log.gz`: OPERAND case=offset_argument admitted=0 errno=13 executed=0 global=1
- `u-percpu-union-storage-20261011/read-candidate/control.log.gz`: OPERAND case=global_chain admitted=1 errno=0 executed=1 global=1
- `u-percpu-union-storage-20261011/read-lower.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/u-cpu-core-reads/products/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/.build/u-cpu-core-reads/products/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/.build/u-cpu-core-reads/read-source.bc", "-o", "/workspaces/repository/.build/u-cpu-core-reads/read-lowered.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 140 regular files and read 59 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-percpu-union-storage-20261011.tar.gz.001.csv](u-percpu-union-storage-20261011.tar.gz.001.csv).
