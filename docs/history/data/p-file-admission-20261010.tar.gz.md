# p-file-admission-20261010.tar.gz

Recorded 2026-10-10 from `results/p-file-admission-20261010.tar.gz`. Run date 2026-10-10 (name); lane P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/BATCH.md](../../../experiments/p-asm-files/BATCH.md):

> File admission CSV, raw
> `results/p-file-admission-20261010.tar.gz` (expanded run
> `results/p-file-admission-20261010/`): only the ten definitions added by the
> configured all-120 run were compiled with frozen WK `162136` stages and
> the same coherent MC plugins. Stock KVM uses the retained canonical-config
> L1 `070ca0e24` image/BTF/library above; limits unchanged. No original IR
> body or whole-image batch was run. The four caller-qualified copy bodies,
> `copy_to_nontemporal` and `csum_partial_copy_generic` stop at an unsized
> reference prototype before body verification (V). `rep_movs_alternative`
> and `rep_stos_alternative` need a physical return ABI for their tuples of
> register outputs (V); the decoder and lifter have completed those bodies.
> No P-owned admission regression appears in the latest completed WK replay.
> Existing MSR family evidence:
> RDMSR,
> WRMSR,
> default recovery.
> These representative tests do not execute the two original register-array
> functions or establish whole-image admission gains.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-file-admission-20261010/compile/39/codegen.gz`: error: /workspaces/repository/kernel/arch/x86/lib/clear_page_64.S:46:0: in function rep_stos_alternative { i64, ptr } (i32, i64, ptr): aggregate returns are not supported
- `p-file-admission-20261010/compile/38/codegen.gz`: error: /workspaces/repository/kernel/arch/x86/lib/copy_user_64.S:36:0: in function rep_movs_alternative { i64, ptr, ptr } (i64, ptr, ptr): aggregate returns are not supported
- `p-file-admission-20261010/compile/0/assembly-requirements.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/p-file-admission-20261010/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/.build/p-file-admission-20261010/lower-0/types.bc", "-o", "/workspaces/repository/.build/p-file-admission-20261010/lower-0/assembly-requirements.bc"], "rc": 0}
- `p-file-admission-20261010/compile/0/assembly.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/p-file-admission-20261010/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/.build/p-file-admission-20261010/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/.build/p-file-admission-20261010/lower-0/idioms.bc", "-o", "/workspaces/repository/.build/p-file-admission-20261010/lower-0/assembly.bc"], "rc": 0}
- `p-file-admission-20261010/compile/0/optimize.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/p-file-admission-20261010/assembly.so", "-load-pass-plugin=/workspaces/repository/.build/p-file-admission-20261010/memory.so", "-load-pass-plugin=/workspaces/repository/.build/p-file-admission-20261010/bounds.so", "-load-pass-plugin=/workspaces/repository/.build/p-file-admission-20261010/cttz.so", "-load-pass-plugin=/workspaces/repository/.build/p-file-admission-20261010/returns.so", "-load-pass-plugin=/workspaces/repository/.build/p-file-admission-20261010/induction.so", "-load-pass-plugin=/workspaces/repository/.build/p-file-admission-20261010/loop-counts.so", "-
- `p-file-admission-20261010/check.log`: "compiler_message": "error: /workspaces/repository/kernel/arch/x86/lib/copy_user_64.S:36:0: in function rep_movs_alternative { i64, ptr, ptr } (i64, ptr, ptr): aggregate returns are not supported",
- `p-file-admission-20261010/check.log`: "admitted": false
- `p-file-admission-20261010/check.log`: "compiler_message": "error: /workspaces/repository/kernel/arch/x86/lib/clear_page_64.S:46:0: in function rep_stos_alternative { i64, ptr } (i32, i64, ptr): aggregate returns are not supported",

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 133 regular files and read 75 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-file-admission-20261010.tar.gz.001.csv](p-file-admission-20261010.tar.gz.001.csv).
