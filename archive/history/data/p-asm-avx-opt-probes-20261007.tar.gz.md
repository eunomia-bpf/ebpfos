# p-asm-avx-opt-probes-20261007.tar.gz

Recorded 2026-10-10 from `results/p-asm-avx-opt-probes-20261007.tar.gz`. Run date 2026-10-07 (name); workstream P; stored allocation 192,512 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/idioms/constant-pointer-offsets.md](../../../docs/idioms/constant-pointer-offsets.md):

> Assembly lifting represents machine registers as integers. LLVM consequently
> sees read-only table loads through `inttoptr(ptrtoint(table) + offset)` and
> does not fold them even after an exact-count loop is unrolled. The observed
> AVX permutation pilot then spills beyond the stock BPF 512-byte stack limit.
> Raw controls are in `results/p-asm-avx-opt-probes-20261007/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-asm-avx-opt-probes-20261007/avx-folded-pilot.log`: raise RuntimeError(f'{mode} failed; see {path}')
- `p-asm-avx-opt-probes-20261007/avx-folded-pilot.log`: RuntimeError: native failed; see /workspaces/repository/results/p-asm-blake-avx-folded-20261007/native-kvm.log
- `p-asm-avx-opt-probes-20261007/avx-pilot.log`: subprocess.CalledProcessError: Command '['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', '/workspaces/repository/.build/p-asm-blake-avx-tables/final.bc', '-o', '/workspaces/repository/.build/p-asm-blake-avx-tables/closure.o']' returned non-zero exit status 1.
- `p-asm-avx-opt-probes-20261007.tar.gz:artifact-counts`: regular_files=22
- `p-asm-avx-opt-probes-20261007.tar.gz:artifact-counts`: member_bytes=1602170
- `p-asm-avx-opt-probes-20261007.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=2

The extract contains 29 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 22 regular files and read 14 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-asm-avx-opt-probes-20261007.tar.gz.001.csv](p-asm-avx-opt-probes-20261007.tar.gz.001.csv).
