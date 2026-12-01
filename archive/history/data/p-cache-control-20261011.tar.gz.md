# p-cache-control-20261011.tar.gz

Recorded 2026-10-10 from `results/p-cache-control-20261011.tar.gz`. Run date 2026-10-11 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/BATCH.md](../../../experiments/p-asm-files/BATCH.md):

> Cache-control CSV cites
> `results/p-cache-control-20261011.tar.gz`
> (expanded `results/p-cache-control-20261011/`). LLVM 18.1.3; WK `002309` stages,
> only three named canonical originals, no whole-image batch. The old lifter
> refuses all three opcodes. Two original global roots pass stock checking;
> the third stops in libbpf before checking its body. No original body executes.
> Matching product BTF/image for WK: `.build/p-cache-control-20261011/image/`,
> kernel `094d11884` plus the two cache descriptors; image SHA-256
> `1c95974881b69fe2389fea86999cff4221d8141ef55d0f936f85e828c21e1554`.
> The privileged family oracle is built only into its separate native image;
> the product image excludes that test entry. Verifier budgets are unchanged.
> Failed host assertions and snapshot restoration attempts remain raw. Completed
> WK has no P-owned regression; the core user-access context remains open.
> After publication, 2,430,164,992 allocated bytes of this build’s intermediates
> were retired; the matching image, BTF, configuration and two plugins remain.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-cache-control-20261011/baseline-and-link.log`: {'function': '__cpa_flush_all', 'compiled': False, 'stage': 'assembly-requirements', 'message': 'error: unlowered x86 assembly: opcode=WBINVD; memory instruction requires its lowering: WBINVD in __cpa_flush_all at line 1744340'}
- `p-cache-control-20261011/baseline-and-link.log`: {'function': '__wbinvd', 'compiled': False, 'stage': 'assembly-requirements', 'message': 'error: unlowered x86 assembly: opcode=WBINVD; memory instruction requires its lowering: WBINVD in __wbinvd at line 2045009'}
- `p-cache-control-20261011/baseline-and-link.log`: {'function': '__wbnoinvd', 'compiled': False, 'stage': 'assembly-requirements', 'message': 'error: unlowered x86 assembly: opcode=WBNOINVD; memory instruction requires its lowering: WBNOINVD in __wbnoinvd at line 2149644380'}
- `p-cache-control-20261011/scoped-verdicts.json`: 15804.own_body_verdict=admitted
- `p-cache-control-20261011/units-build.log`: /workspaces/repository/.build/p-cache-control-20261011/compiler/tools/componentizer/whole_kernel/../idioms/../btf_image.h:4:10: fatal error: 'bpf/btf.h' file not found
- `p-cache-control-20261011/units-build.log`: 1 error generated.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 160 regular files and read 108 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-cache-control-20261011.tar.gz.001.csv](p-cache-control-20261011.tar.gz.001.csv).
